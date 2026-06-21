"""Self-health aggregation (OPERATIONAL_HARDENING §3): OwlSOC knows when OwlSOC is sick.

Reports the real liveness of the key subsystems — DB reachable, the scheduler running with its last
run per job (and whether any job is stale/failed), connector health across tenants, and the open
operator alerts — so a silent failure becomes a visible, actionable signal. Every probe is
read-only and non-raising: a probe that itself fails is reported as ``unknown``/degraded, never
crashes the health endpoint. No paid API call is ever made here.
"""

from __future__ import annotations

from datetime import datetime

from core.config import get_settings
from core.schema import utcnow

# Subsystem statuses, worst-first, so an overall roll-up is just "the worst non-ok".
_RANK = {"down": 3, "failed": 3, "stale": 2, "degraded": 2, "unknown": 1, "never_run": 1, "ok": 0}


def _worst(statuses: list[str]) -> str:
    return max(statuses, key=lambda s: _RANK.get(s, 0)) if statuses else "ok"


def db_health() -> dict:
    """Liveness of the database subsystem."""
    from db.session import check_health

    health = check_health()
    return {
        "status": "ok" if health.reachable else "down",
        "reachable": health.reachable,
        "latency_ms": health.latency_ms,
        "circuit": health.circuit,
        "error": health.error,
    }


def scheduler_health(*, now: datetime | None = None) -> dict:
    """Is the scheduler running, and is each job recent + succeeding?

    A job is ``stale`` if its last run is older than twice its interval, ``failed`` if its last run
    failed, ``never_run`` if there is no record (a problem only when the scheduler is enabled).
    """
    from db.repository import latest_scheduler_runs

    settings = get_settings()
    now = now or utcnow()
    intervals = {
        "ingest": settings.ingest_interval_seconds,
        "baseline": settings.baseline_interval_seconds,
        "assets": settings.asset_interval_seconds,
    }
    try:
        runs = {row["job"]: row for row in latest_scheduler_runs()}
    except Exception as exc:  # pragma: no cover - defensive
        return {
            "enabled": settings.scheduler_enabled,
            "status": "unknown",
            "error": str(exc),
            "jobs": [],
        }

    jobs = []
    for job, interval in intervals.items():
        row = runs.get(job)
        if row is None:
            status = "never_run" if settings.scheduler_enabled else "ok"
            jobs.append({"job": job, "status": status, "last_run_at": None, "last_status": None})
            continue
        last = row.get("finished_at") or row.get("started_at")
        stale = False
        try:
            if last is not None:
                stale = (now - last).total_seconds() > max(interval * 2, 60)
        except Exception:  # pragma: no cover - tz/None safety
            stale = False
        run_status = row.get("status")
        if run_status == "failed":
            status = "failed"
        elif stale and settings.scheduler_enabled:
            status = "stale"
        elif run_status == "partial":
            status = "degraded"
        else:
            status = "ok"
        jobs.append(
            {
                "job": job,
                "status": status,
                "last_run_at": last.isoformat() if isinstance(last, datetime) else None,
                "last_status": run_status,
                "tenants_failed": row.get("tenants_failed"),
            }
        )
    overall = _worst([j["status"] for j in jobs])
    return {"enabled": settings.scheduler_enabled, "status": overall, "jobs": jobs}


def connectors_health() -> dict:
    """Connector health across ALL tenants (operator view) — the cross-tenant ingestion picture."""
    from db.repository import get_all_connector_health

    try:
        rows = get_all_connector_health()
    except Exception as exc:  # pragma: no cover - defensive
        return {"status": "unknown", "error": str(exc), "unhealthy": [], "total": 0}
    unhealthy = [
        {
            "tenant_id": r["tenant_id"],
            "source": r["source"],
            "status": r["status"],
            "consecutive_failures": r["consecutive_failures"],
            "last_success_at": (
                r["last_success_at"].isoformat() if r.get("last_success_at") else None
            ),
        }
        for r in rows
        if r["status"] in ("down", "throttled")
    ]
    status = "degraded" if any(u["status"] == "down" for u in unhealthy) else "ok"
    return {"status": status, "total": len(rows), "unhealthy": unhealthy}


def open_alerts() -> list[dict]:
    """The currently-open operator alerts (OwlSOC's own failures)."""
    from db.repository import list_operator_alerts

    try:
        rows = list_operator_alerts(status="open")
    except Exception:  # pragma: no cover - defensive
        return []
    return [
        {
            "kind": r["kind"],
            "tenant_id": r["tenant_id"],
            "source": r["source"],
            "severity": r["severity"],
            "summary": r["summary"],
            "occurrences": r["occurrences"],
            "last_seen_at": r["last_seen_at"].isoformat() if r.get("last_seen_at") else None,
        }
        for r in rows
    ]


def system_health(*, now: datetime | None = None) -> dict:
    """The full operator self-health surface + an overall roll-up status."""
    database = db_health()
    scheduler = scheduler_health(now=now)
    connectors = connectors_health()
    alerts = open_alerts()
    has_critical_alert = any(a["severity"] == "critical" for a in alerts)
    overall = _worst(
        [
            database["status"],
            scheduler["status"],
            connectors["status"],
            "degraded" if has_critical_alert else "ok",
        ]
    )
    return {
        "status": overall,
        "generated_at": (now or utcnow()).isoformat(),
        # Surfaced so the operator dashboard can show an unmissable "demo / replay data" marker —
        # fixture data must never pass silently as live client telemetry (LAUNCH_REVIEW GAP-07).
        "replay_mode": get_settings().replay_mode,
        "database": database,
        "scheduler": scheduler,
        "connectors": connectors,
        "open_alerts": alerts,
    }
