"""Connector health tracking + failure classification (OPERATIONAL_HARDENING §2).

A connector that is down, throttled (429), or erroring degrades gracefully: the source is marked
unhealthy, OTHER tenants/sources keep running, and after repeated failures an operator alert is
raised — so a connector that silently stops becomes a visible, actionable signal. It recovers
automatically: the next successful pull marks the source healthy again and resolves the alert.

This module records the OUTCOME of a pull and drives the alert. The bounded-retry/backoff primitive
lives in :mod:`core.resilience` (shared with the DB + LLM layers); the connector clients already
retry transient 429/5xx internally, so by the time a failure reaches here it has been given a fair
chance and the source genuinely needs flagging.
"""

from __future__ import annotations

import logging
from enum import StrEnum

logger = logging.getLogger(__name__)

# Consecutive failed pulls before escalating to an operator alert — not on the first transient blip.
CONNECTOR_ALERT_THRESHOLD = 3


class ConnectorStatus(StrEnum):
    healthy = "healthy"
    throttled = "throttled"
    down = "down"
    unconfigured = "unconfigured"


class ConnectorError(RuntimeError):
    """Base class for connector pull failures the ingest layer degrades on."""


class ConnectorUnavailable(ConnectorError):
    """The connector could not authenticate or reach the source (treated as ``down``)."""


class ConnectorThrottled(ConnectorError):
    """The source rate-limited us (429) — transient; the source stays usable, just backs off."""


_THROTTLE_MARKERS = ("429", "throttl", "rate limit", "ratelimit", "too many requests", "slow down")


def classify_connector_error(exc: BaseException) -> tuple[bool, str]:
    """Return ``(throttled, short_message)`` for a connector failure.

    Heuristic and intentionally conservative — the result only drives the health LABEL, never any
    control flow that could affect data routing. The message is shortened and stripped to its first
    line so no payload/PII rides along into the health store or an alert (CLAUDE.md §7).
    """
    if isinstance(exc, ConnectorThrottled):
        return True, str(exc) or "throttled"
    msg = str(exc)
    throttled = any(marker in msg.lower() for marker in _THROTTLE_MARKERS)
    short = f"{type(exc).__name__}: {msg.splitlines()[0][:200]}" if msg else type(exc).__name__
    return throttled, short


def record_attempt(
    tenant_id: str,
    source: str,
    *,
    ok: bool,
    throttled: bool = False,
    error: str | None = None,
    alert_threshold: int = CONNECTOR_ALERT_THRESHOLD,
) -> dict | None:
    """Record a pull outcome to ``connector_health`` and raise/resolve the operator alert.

    Observability must NEVER break ingestion: a failure to write the health record or the alert is
    logged and swallowed (the pull itself already resolved on its own terms). On success the source
    is marked healthy and any open ``connector_down`` alert is resolved (auto-recovery); on the
    Nth consecutive failure a critical operator alert is raised.
    """
    from db import repository

    try:
        row = repository.record_connector_attempt(
            tenant_id, source, ok=ok, throttled=throttled, error=error
        )
    except Exception:  # pragma: no cover - defensive: never let health-recording crash ingestion
        logger.exception("failed to record connector health for %s/%s", tenant_id, source)
        return None

    try:
        if ok:
            repository.resolve_operator_alert("connector_down", tenant_id=tenant_id, source=source)
        elif row and row.get("consecutive_failures", 0) >= alert_threshold:
            failures = row.get("consecutive_failures")
            repository.raise_operator_alert(
                "connector_down",
                severity="critical",
                tenant_id=tenant_id,
                source=source,
                summary=(
                    f"Connector {source} for tenant {tenant_id} has failed {failures} consecutive "
                    f"pulls ({row.get('status')}); ingestion for this source is stalled."
                ),
                detail={
                    "consecutive_failures": failures,
                    "status": row.get("status"),
                    "last_error": error,
                },
            )
    except Exception:  # pragma: no cover - defensive
        logger.exception("failed to raise/resolve connector alert for %s/%s", tenant_id, source)
    return row
