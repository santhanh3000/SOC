"""Azure Sentinel connector: read-only ingestion of SecurityAlert records.

In live mode it queries Log Analytics; in ``REPLAY_MODE`` it reads canned raw payloads from
``fixtures/sentinel`` so the whole pipeline runs with no external calls (CLAUDE.md §4). Either
way it yields *raw* vendor dicts — mapping to the canonical Alert is the normalizer's job, so
nothing downstream ever sees a Sentinel-shaped object.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from connectors.base import read_event_fixtures
from core.config import Settings, get_settings
from fixtures import SENTINEL_FIXTURES_DIR

from .client import LogAnalyticsClient

logger = logging.getLogger(__name__)

# Log Analytics column carrying the alert's generation time.
_TIME_FIELD = "TimeGenerated"


class SentinelConnector:
    """Read-only connector for Microsoft Sentinel (live Log Analytics or replay fixtures)."""

    source = "azure_sentinel"

    def __init__(
        self,
        *,
        replay: bool,
        client: LogAnalyticsClient | None = None,
        fixtures_dir: Path | None = None,
    ) -> None:
        self._replay = replay
        self._client = client
        self._fixtures_dir = fixtures_dir or SENTINEL_FIXTURES_DIR

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> SentinelConnector:
        """Build a connector from config: replay if REPLAY_MODE, else a live client."""
        settings = settings or get_settings()
        if settings.replay_mode:
            return cls(replay=True)
        missing = [
            name
            for name, value in {
                "AZURE_TENANT_ID": settings.azure_tenant_id,
                "AZURE_CLIENT_ID": settings.azure_client_id,
                "AZURE_CLIENT_SECRET": settings.azure_client_secret,
                "LOG_ANALYTICS_WORKSPACE_ID": settings.log_analytics_workspace_id,
            }.items()
            if not value
        ]
        if missing:
            raise RuntimeError("Sentinel live mode is missing config: " + ", ".join(missing))
        client = LogAnalyticsClient(
            tenant_id=settings.azure_tenant_id,
            client_id=settings.azure_client_id,
            client_secret=settings.azure_client_secret.get_secret_value(),
            workspace_id=settings.log_analytics_workspace_id,
        )
        return cls(replay=False, client=client)

    @classmethod
    def from_credentials(cls, creds: dict[str, str]) -> SentinelConnector:
        """Build a LIVE connector from a tenant's OWN stored credentials (A4, per-tenant ingest)."""
        required = (
            "azure_tenant_id",
            "azure_client_id",
            "azure_client_secret",
            "log_analytics_workspace_id",
        )
        missing = [name for name in required if not creds.get(name)]
        if missing:
            raise RuntimeError("Sentinel credentials missing: " + ", ".join(missing))
        client = LogAnalyticsClient(
            tenant_id=creds["azure_tenant_id"],
            client_id=creds["azure_client_id"],
            client_secret=creds["azure_client_secret"],
            workspace_id=creds["log_analytics_workspace_id"],
        )
        return cls(replay=False, client=client)

    def fetch_new_alerts(self, *, since: datetime | None = None) -> Iterator[dict[str, Any]]:
        """Yield raw Sentinel alert payloads created since ``since`` (or all available)."""
        if self._replay:
            yield from self._fetch_replay(since)
        else:
            yield from self._fetch_live(since)

    def _fetch_live(self, since: datetime | None) -> Iterator[dict[str, Any]]:
        assert self._client is not None  # guaranteed by from_settings in live mode
        kql = "SecurityAlert"
        if since is not None:
            kql += f" | where {_TIME_FIELD} >= datetime({since.astimezone().isoformat()})"
        kql += " | order by TimeGenerated asc"
        yield from self._client.query(kql)

    def _fetch_replay(self, since: datetime | None) -> Iterator[dict[str, Any]]:
        for path in sorted(self._fixtures_dir.glob("*.json")):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                # One malformed fixture must not crash ingestion (PHASE-01A).
                logger.warning("skipping unreadable Sentinel fixture %s: %s", path.name, exc)
                continue
            if since is not None and not _is_after(raw, since):
                continue
            yield raw

    def fetch_events(self, *, since: datetime | None = None) -> Iterator[dict[str, Any]]:
        """Yield raw supporting-telemetry (sign-in) records for baselining. Read-only."""
        if self._replay:
            yield from read_event_fixtures(self._fixtures_dir / "events")
        else:
            yield from self._fetch_live_events(since)

    def _fetch_live_events(
        self, since: datetime | None
    ) -> Iterator[dict[str, Any]]:  # pragma: no cover - network
        # Read-only KQL over the SigninLogs table. Needs the same Log Analytics Reader role and a
        # workspace where sign-in logs are collected — no additional write scope.
        assert self._client is not None
        kql = "SigninLogs"
        if since is not None:
            kql += f" | where TimeGenerated >= datetime({since.astimezone().isoformat()})"
        kql += (
            " | project TimeGenerated, UserPrincipalName, Location, "
            "AutonomousSystemNumber, IPAddress, AppDisplayName"
        )
        yield from self._client.query(kql)


def _is_after(raw: dict[str, Any], since: datetime) -> bool:
    value = raw.get(_TIME_FIELD)
    if not value:
        return True  # no timestamp -> don't filter it out
    try:
        timestamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return True
    # Compare aware-vs-aware: attach UTC to any naive side so a tz-naive `since` (or fixture
    # timestamp) can never raise a TypeError that silently aborts the whole ingest run (IB-01).
    if since.tzinfo is None:
        since = since.replace(tzinfo=UTC)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    return timestamp >= since
