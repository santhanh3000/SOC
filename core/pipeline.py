"""Ingestion orchestration: compose connector -> normalizer -> persistence for any source.

``ingest`` is source-neutral — it takes any :class:`~connectors.base.Connector` and
:class:`~core.normalize.base.Normalizer` and never branches on source type. Per-source helpers
just supply the right pair, so adding a new source must not touch this layer
(CLAUDE.md §3 / PHASE-01B). Each alert gets an audit record, and one bad alert never aborts the
run (CLAUDE.md §7).
"""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass
from datetime import datetime

from connectors.aws_securityhub import AwsSecurityHubConnector
from connectors.base import Connector
from connectors.health import classify_connector_error
from connectors.health import record_attempt as record_connector_attempt
from connectors.sentinel import SentinelConnector
from core.config import Settings, get_settings
from core.normalize.aws_securityhub import AwsSecurityHubNormalizer
from core.normalize.base import NormalizationError, Normalizer
from core.normalize.sentinel import SentinelNormalizer
from core.secrets.credentials import load_credentials
from db.repository import record_audit, save_alert
from db.session import DatabaseUnavailable

logger = logging.getLogger(__name__)


def build_sentinel_connector(tenant_id: str, settings: Settings | None = None) -> Connector:
    """Resolve the Sentinel connector for a tenant: replay, else its OWN stored creds, else env.

    Live ingestion uses the tenant's OWN encrypted credentials (A4) so each tenant is read with its
    own least-privilege access and stays within its own residency. Replay short-circuits (no creds);
    a tenant without stored creds falls back to global env for the legacy single-tenant path.
    """
    settings = settings or get_settings()
    if settings.replay_mode:
        return SentinelConnector.from_settings(settings)
    creds = load_credentials(tenant_id, SentinelConnector.source, settings=settings)
    if creds is not None:
        return SentinelConnector.from_credentials(creds)
    return SentinelConnector.from_settings(settings)


def build_aws_connector(tenant_id: str, settings: Settings | None = None) -> Connector:
    """Resolve the AWS connector for a tenant (same per-tenant credential rule as above)."""
    settings = settings or get_settings()
    if settings.replay_mode:
        return AwsSecurityHubConnector.from_settings(settings)
    creds = load_credentials(tenant_id, AwsSecurityHubConnector.source, settings=settings)
    if creds is not None:
        return AwsSecurityHubConnector.from_credentials(creds)
    return AwsSecurityHubConnector.from_settings(settings)


@dataclass
class IngestResult:
    source: str
    saved: int
    skipped: int
    healthy: bool = True  # False when the connector pull itself failed (source marked unhealthy)
    error: str | None = None


def _record_source_failure(tenant_id: str, source: str, exc: BaseException) -> str:
    """Mark a source unhealthy after a connector-level failure (best-effort); return the label."""
    throttled, message = classify_connector_error(exc)
    record_connector_attempt(tenant_id, source, ok=False, throttled=throttled, error=message)
    logger.error("connector %s pull failed for %s: %s", source, tenant_id, message)
    try:
        record_audit(
            tenant_id,
            actor=f"connector:{source}",
            action="connector_pull_failed",
            target=source,
            detail={"error": message, "throttled": throttled},
        )
    except Exception:  # pragma: no cover - audit is best-effort here; the failure is already logged
        logger.exception("could not audit connector failure for %s/%s", tenant_id, source)
    return message


def ingest(
    tenant_id: str,
    *,
    connector: Connector,
    normalizer: Normalizer,
    since: datetime | None = None,
) -> IngestResult:
    """Run fetch -> normalize -> persist for one source, source-neutrally.

    Resilient: a connector that is down/throttled marks the source unhealthy and returns a
    ``healthy=False`` result instead of crashing — so other sources/tenants keep running and the
    failure surfaces in health + an operator alert. A systemic DB outage (DatabaseUnavailable)
    aborts THIS run loudly rather than spinning through the whole batch. A single malformed record
    is still isolated and skipped (the proven per-alert behaviour, unchanged).
    """
    actor = f"connector:{connector.source}"
    saved = skipped = 0
    try:
        # Materialise the pull so a connector-level failure (auth/throttle/down) is caught HERE and
        # classified, rather than surfacing mid-loop. The per-record isolation below is unchanged.
        raw_alerts = list(connector.fetch_new_alerts(since=since))
    except DatabaseUnavailable:
        raise
    except Exception as exc:
        message = _record_source_failure(tenant_id, connector.source, exc)
        return IngestResult(
            source=connector.source, saved=0, skipped=0, healthy=False, error=message
        )
    for raw in raw_alerts:
        # One bad record must never abort the run (CLAUDE.md §7). A connector may yield a non-dict
        # (e.g. a fixture saved as a top-level JSON array, or a scalar) — skip it defensively
        # rather than letting normalize() raise an AttributeError that drops the whole batch.
        if not isinstance(raw, dict):
            skipped += 1
            logger.warning("skipping non-dict %s payload: %r", connector.source, type(raw).__name__)
            record_audit(
                tenant_id,
                actor=actor,
                action="alert_skipped_malformed",
                target="unknown",
                detail={"reason": f"expected object, got {type(raw).__name__}"},
            )
            continue
        try:
            alert = normalizer.normalize(raw, tenant_id=tenant_id)
        except NormalizationError as exc:
            skipped += 1
            logger.warning("skipping unnormalizable %s payload: %s", connector.source, exc)
            record_audit(
                tenant_id,
                actor=actor,
                action="alert_normalize_failed",
                target=exc.source_ref or "unknown",
                detail={"error": str(exc)},
            )
            continue
        try:
            save_alert(alert)
        except DatabaseUnavailable:
            # A systemic DB outage is NOT one-bad-alert: abort this run loudly so the scheduler
            # records it failed + raises an alert, instead of spinning the whole batch into skips.
            raise
        except Exception as exc:
            # Isolate one bad alert (malformed/oversized/etc.); the run continues for the rest.
            skipped += 1
            logger.exception(
                "failed to persist %s alert %s", connector.source, alert.source_alert_id
            )
            record_audit(
                tenant_id,
                actor=actor,
                action="alert_ingest_failed",
                target=alert.source_alert_id,
                detail={"error": str(exc)},
            )
            continue
        saved += 1
        record_audit(tenant_id, actor=actor, action="alert_ingested", target=alert.source_alert_id)
    # The pull completed: mark the source healthy and clear any open connector_down alert
    # (auto-recovery). Best-effort — health bookkeeping never fails the run.
    record_connector_attempt(tenant_id, connector.source, ok=True)
    logger.info(
        "%s ingest for %s: saved=%d skipped=%d", connector.source, tenant_id, saved, skipped
    )
    return IngestResult(source=connector.source, saved=saved, skipped=skipped, healthy=True)


def ingest_sentinel(
    tenant_id: str, *, since: datetime | None = None, connector: Connector | None = None
) -> IngestResult:
    """Ingest Azure Sentinel alerts for ``tenant_id``."""
    return ingest(
        tenant_id,
        connector=connector or build_sentinel_connector(tenant_id),
        normalizer=SentinelNormalizer(),
        since=since,
    )


def ingest_aws_securityhub(
    tenant_id: str, *, since: datetime | None = None, connector: Connector | None = None
) -> IngestResult:
    """Ingest AWS Security Hub findings for ``tenant_id``."""
    return ingest(
        tenant_id,
        connector=connector or build_aws_connector(tenant_id),
        normalizer=AwsSecurityHubNormalizer(),
        since=since,
    )


def refresh_microsoft_assets(tenant_id: str, *, connector=None):
    """Refresh the tenant's asset inventory + exposure from Microsoft Defender (DASHBOARD-S2).

    Thin wrapper over :func:`core.assets.service.refresh_assets` so asset maintenance sits beside
    the alert ingestors. Asset/exposure is *state*: this is meant to run on a schedule (and on
    demand) so the picture stays current. Read-only — nothing acts on an asset here.
    """
    from core.assets.service import refresh_assets

    return refresh_assets(tenant_id, connector=connector)


_INGESTORS = {"sentinel": ingest_sentinel, "aws": ingest_aws_securityhub}


def _main(argv: list[str] | None = None) -> int:  # pragma: no cover - thin CLI wrapper
    parser = argparse.ArgumentParser(description="Run an ingestion pipeline for a tenant.")
    parser.add_argument("--source", default="sentinel", choices=sorted(_INGESTORS))
    parser.add_argument("--tenant", required=True, help="tenant_id to ingest for")
    parser.add_argument("--since", default=None, help="ISO-8601 lower bound on alert time")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    since = datetime.fromisoformat(args.since) if args.since else None
    result = _INGESTORS[args.source](args.tenant, since=since)
    print(f"{result.source}: saved={result.saved} skipped={result.skipped}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(_main())
