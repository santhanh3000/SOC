"""Lightweight in-process scheduler so the things that must run on a cadence actually do
(OPERATIONAL_HARDENING §1) — no stale data, no distributed job system.

It runs three jobs per tenant on configurable intervals: ingestion (pull new alerts), baseline
refresh, and asset/exposure refresh. It is deliberately observable and resilient:

  * one tenant's failure NEVER stalls the others (each tenant is isolated);
  * a job that overruns its interval does NOT overlap with itself (a non-blocking per-job lock);
  * every run is recorded to ``scheduler_runs`` and a persistently-failing job raises an operator
    alert (silent staleness becomes a visible signal), auto-resolved when the job recovers;
  * the run loop survives any error (incl. a DB blip) and retries on the next tick.

It runs ONLY ingestion/refresh — it never triggers the paid LLM tier — and the clock/sleep are
injectable so the whole thing is tested deterministically with no real time and no API calls.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime

from core.config import Settings, get_settings
from core.schema import utcnow

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ScheduledJob:
    name: str
    run_for_tenant: Callable[[str], object]
    interval_seconds: float
    enabled: bool = True


@dataclass
class JobResult:
    job: str
    status: str  # ok | partial | failed | skipped_overlap
    started_at: datetime
    finished_at: datetime
    tenants_total: int = 0
    tenants_ok: int = 0
    tenants_failed: int = 0
    error: str | None = None
    failures: dict[str, str] = field(default_factory=dict)


class Scheduler:
    """Runs :class:`ScheduledJob`s on their cadence with per-tenant isolation + overlap protection.

    ``clock``/``now``/``sleep`` are injectable so tests advance time deterministically. ``persist``
    and the alert hooks are best-effort: observability failures never break a job run.
    """

    def __init__(
        self,
        jobs: Iterable[ScheduledJob],
        *,
        tenants_provider: Callable[[], Iterable[str]],
        clock: Callable[[], float] = time.monotonic,
        now: Callable[[], datetime] = utcnow,
        sleep: Callable[[float], None] = time.sleep,
        persist: bool = True,
        alert_after_failures: int = 2,
    ) -> None:
        self._jobs = list(jobs)
        self._tenants = tenants_provider
        self._clock = clock
        self._now = now
        self._sleep = sleep
        self._persist = persist
        self._alert_after = alert_after_failures
        self._last_start: dict[str, float] = {}
        self._locks: dict[str, threading.Lock] = {job.name: threading.Lock() for job in self._jobs}
        self._consecutive_failures: dict[str, int] = {}
        self._stop = threading.Event()

    # --- scheduling ---------------------------------------------------------------------------
    def due_jobs(self, now: float) -> list[ScheduledJob]:
        """The enabled jobs whose interval has elapsed since their last START (start-to-start, so a
        slow run does not immediately re-fire)."""
        due = []
        for job in self._jobs:
            if not job.enabled:
                continue
            last = self._last_start.get(job.name)
            if last is None or (now - last) >= job.interval_seconds:
                due.append(job)
        return due

    def run_job(self, job: ScheduledJob, *, now: float | None = None) -> JobResult:
        """Run one job across all tenants, isolating per-tenant failures and recording the outcome.

        If the previous run of this job is still in flight, this call is skipped (no destructive
        overlap) and recorded as ``skipped_overlap``.
        """
        now = self._clock() if now is None else now
        lock = self._locks[job.name]
        if not lock.acquire(blocking=False):
            logger.warning("scheduler job %s still running — skipping overlapping run", job.name)
            stamp = self._now()
            return self._finish(
                JobResult(
                    job=job.name, status="skipped_overlap", started_at=stamp, finished_at=stamp
                )
            )
        self._last_start[job.name] = now
        started = self._now()
        failures: dict[str, str] = {}
        tenants: list[str] = []
        try:
            try:
                tenants = list(self._tenants())
            except Exception as exc:
                # Can't even list tenants (e.g. DB down) — the whole run failed; surface it.
                logger.error("scheduler job %s could not list tenants: %s", job.name, exc)
                return self._finish(
                    JobResult(
                        job=job.name,
                        status="failed",
                        started_at=started,
                        finished_at=self._now(),
                        error=f"{type(exc).__name__}: {exc}",
                    )
                )
            for tenant in tenants:
                try:
                    job.run_for_tenant(tenant)
                except Exception as exc:
                    # One tenant's failure must not stall the others.
                    failures[tenant] = f"{type(exc).__name__}: {exc}"
                    logger.error("scheduler job %s failed for tenant %s: %s", job.name, tenant, exc)
        finally:
            lock.release()
        ok = len(tenants) - len(failures)
        status = "ok" if not failures else ("failed" if ok == 0 else "partial")
        return self._finish(
            JobResult(
                job=job.name,
                status=status,
                started_at=started,
                finished_at=self._now(),
                tenants_total=len(tenants),
                tenants_ok=ok,
                tenants_failed=len(failures),
                error="; ".join(f"{t}: {e}" for t, e in list(failures.items())[:5]) or None,
                failures=failures,
            )
        )

    def tick(self, *, now: float | None = None) -> list[JobResult]:
        """Run every job that is due right now."""
        now = self._clock() if now is None else now
        return [self.run_job(job, now=now) for job in self.due_jobs(now)]

    def run_forever(self, *, poll_seconds: float | None = None) -> None:  # pragma: no cover - loop
        poll = poll_seconds if poll_seconds is not None else get_settings().scheduler_poll_seconds
        logger.info("scheduler started; jobs=%s", [j.name for j in self._jobs])
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception:  # the loop must survive anything — a bad tick is logged, not fatal
                logger.exception("scheduler tick error")
            # Stop-aware wait: a SIGTERM (stop()) wakes this immediately instead of finishing the
            # poll sleep, so graceful shutdown fits comfortably inside a platform's grace window.
            self._stop.wait(timeout=poll)

    def stop(self) -> None:  # pragma: no cover - lifecycle
        self._stop.set()

    def status(self) -> dict:
        """In-process view of consecutive failures per job (the persisted runs are the cross-process
        source of truth the health endpoint reads)."""
        return {
            "jobs": [
                {
                    "name": job.name,
                    "enabled": job.enabled,
                    "interval_seconds": job.interval_seconds,
                    "consecutive_failures": self._consecutive_failures.get(job.name, 0),
                }
                for job in self._jobs
            ]
        }

    # --- observability (best-effort; never breaks a run) --------------------------------------
    def _finish(self, result: JobResult) -> JobResult:
        if result.status == "ok":
            self._consecutive_failures[result.job] = 0
        elif result.status in ("failed", "partial"):
            self._consecutive_failures[result.job] = (
                self._consecutive_failures.get(result.job, 0) + 1
            )
        self._persist_run(result)
        self._maybe_alert(result)
        return result

    def _persist_run(self, result: JobResult) -> None:
        if not self._persist:
            return
        try:
            from db.repository import record_scheduler_run

            record_scheduler_run(
                result.job,
                status=result.status,
                started_at=result.started_at,
                finished_at=result.finished_at,
                tenants_total=result.tenants_total,
                tenants_ok=result.tenants_ok,
                tenants_failed=result.tenants_failed,
                error=result.error,
                detail={"failures": result.failures},
            )
        except Exception:  # pragma: no cover - defensive
            logger.exception("failed to persist scheduler run for %s", result.job)

    def _maybe_alert(self, result: JobResult) -> None:
        if not self._persist:
            return
        try:
            from db.repository import raise_operator_alert, resolve_operator_alert

            fails = self._consecutive_failures.get(result.job, 0)
            if result.status == "ok":
                resolve_operator_alert("scheduler_failing", source=result.job)
            elif fails >= self._alert_after:
                raise_operator_alert(
                    "scheduler_failing",
                    severity="critical",
                    source=result.job,
                    summary=(
                        f"Scheduled job '{result.job}' has failed {fails} consecutive runs "
                        f"({result.tenants_failed}/{result.tenants_total} tenants failing)."
                    ),
                    detail={"consecutive_failures": fails, "last_status": result.status},
                )
        except Exception:  # pragma: no cover - defensive
            logger.exception("failed to raise/resolve scheduler alert for %s", result.job)


def _all_tenant_ids() -> list[str]:
    from db.repository import list_tenants

    return [row["id"] for row in list_tenants()]


def default_jobs(settings: Settings | None = None) -> list[ScheduledJob]:
    """The standard cadence jobs, wired to the existing pipeline entrypoints (no LLM tier)."""
    settings = settings or get_settings()

    def ingest_all_sources(tenant: str) -> None:
        from core.pipeline import ingest_aws_securityhub, ingest_sentinel

        ingest_sentinel(tenant)
        ingest_aws_securityhub(tenant)

    def refresh_baseline(tenant: str) -> None:
        from core.baseline.service import learn_baseline

        learn_baseline(tenant)

    def refresh_assets(tenant: str) -> None:
        from core.pipeline import refresh_microsoft_assets

        refresh_microsoft_assets(tenant)

    def enforce_retention(tenant: str) -> None:
        # Purge operational data past the tenant's retention window (no-op if none set). The audit
        # log is never touched. DELETES data, so the job is off by default (opt-in per deployment).
        from db.repository import enforce_retention as _enforce

        _enforce(tenant)

    return [
        ScheduledJob(
            "ingest",
            ingest_all_sources,
            settings.ingest_interval_seconds,
            settings.scheduler_ingest_enabled,
        ),
        ScheduledJob(
            "baseline",
            refresh_baseline,
            settings.baseline_interval_seconds,
            settings.scheduler_baseline_enabled,
        ),
        ScheduledJob(
            "assets",
            refresh_assets,
            settings.asset_interval_seconds,
            settings.scheduler_assets_enabled,
        ),
        ScheduledJob(
            "retention",
            enforce_retention,
            settings.retention_interval_seconds,
            settings.scheduler_retention_enabled,
        ),
    ]


def build_default_scheduler(settings: Settings | None = None) -> Scheduler:
    settings = settings or get_settings()
    return Scheduler(
        default_jobs(settings),
        tenants_provider=_all_tenant_ids,
        alert_after_failures=settings.scheduler_alert_after_failures,
    )


def main() -> int:  # pragma: no cover - thin process entrypoint
    import signal

    from core.monitoring import init_monitoring
    from core.observability import configure_logging

    configure_logging()
    settings = get_settings()
    init_monitoring(settings)  # no-op unless SENTRY_DSN is set; never raises
    if not settings.scheduler_enabled:
        logger.warning(
            "scheduler is disabled (SCHEDULER_ENABLED=false) — exiting. Enable it to run cadenced "
            "ingestion/refresh."
        )
        return 0
    scheduler = build_default_scheduler(settings)

    # Graceful shutdown for a managed platform (Railway/Render send SIGTERM on deploy/scale): stop
    # accepting ticks and let the in-flight job finish its per-job lock section, then exit 0 so the
    # platform doesn't flag the worker as crashed.
    def _stop(signum, frame):  # noqa: ARG001 - signal handler signature
        logger.info("received signal %s — shutting down scheduler gracefully", signum)
        scheduler.stop()

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    scheduler.run_forever()
    logger.info("scheduler stopped")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
