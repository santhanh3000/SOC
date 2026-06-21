"""AWS Security Hub connector: read-only ingestion of ASFF findings.

Live mode assumes a cross-account role and pages GetFindings; ``REPLAY_MODE`` reads canned ASFF
payloads from ``fixtures/aws_securityhub``. The interface is identical to every other connector
(``fetch_new_alerts``), so the orchestrator never branches on source (CLAUDE.md §3 / PHASE-01B).
It yields *raw* ASFF dicts — mapping to the canonical Alert is the normalizer's job.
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
from fixtures import AWS_SECURITYHUB_FIXTURES_DIR

from .access import Boto3SecurityHubAccess, SecurityHubAccess

logger = logging.getLogger(__name__)

# ASFF timestamps used for replay-mode "since" filtering (newest-meaningful first).
_TIME_FIELDS = ("UpdatedAt", "CreatedAt")


class AwsSecurityHubConnector:
    """Read-only connector for AWS Security Hub (live cross-account, or replay fixtures)."""

    source = "aws_securityhub"

    def __init__(
        self,
        *,
        replay: bool,
        access: SecurityHubAccess | None = None,
        fixtures_dir: Path | None = None,
    ) -> None:
        self._replay = replay
        self._access = access
        self._fixtures_dir = fixtures_dir or AWS_SECURITYHUB_FIXTURES_DIR

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> AwsSecurityHubConnector:
        """Build a connector from config: replay if REPLAY_MODE, else cross-account live access."""
        settings = settings or get_settings()
        if settings.replay_mode:
            return cls(replay=True)
        missing = [
            name
            for name, value in {
                "AWS_CLIENT_ROLE_ARN": settings.aws_client_role_arn,
                "AWS_EXTERNAL_ID": settings.aws_external_id,
            }.items()
            if not value
        ]
        if missing:
            raise RuntimeError(
                "AWS Security Hub live mode is missing config: " + ", ".join(missing)
            )
        access = Boto3SecurityHubAccess(
            role_arn=settings.aws_client_role_arn,
            external_id=settings.aws_external_id.get_secret_value(),
            regions=settings.aws_region_list,
        )
        return cls(replay=False, access=access)

    @classmethod
    def from_credentials(cls, creds: dict[str, str]) -> AwsSecurityHubConnector:
        """Build a LIVE connector from a tenant's OWN stored credentials (A4, per-tenant ingest)."""
        missing = [
            name for name in ("aws_client_role_arn", "aws_external_id") if not creds.get(name)
        ]
        if missing:
            raise RuntimeError("AWS Security Hub credentials missing: " + ", ".join(missing))
        regions = creds.get("aws_regions", "us-east-1")
        region_list = [region.strip() for region in regions.split(",") if region.strip()]
        access = Boto3SecurityHubAccess(
            role_arn=creds["aws_client_role_arn"],
            external_id=creds["aws_external_id"],
            regions=region_list or ["us-east-1"],
        )
        return cls(replay=False, access=access)

    def fetch_new_alerts(self, *, since: datetime | None = None) -> Iterator[dict[str, Any]]:
        """Yield raw ASFF findings created/updated since ``since`` (or all available)."""
        if self._replay:
            yield from self._fetch_replay(since)
        else:
            assert self._access is not None  # guaranteed by from_settings in live mode
            yield from self._access.get_findings(since=since)

    def _fetch_replay(self, since: datetime | None) -> Iterator[dict[str, Any]]:
        for path in sorted(self._fixtures_dir.glob("*.json")):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                # One malformed fixture must not crash ingestion (PHASE-01B).
                logger.warning("skipping unreadable ASFF fixture %s: %s", path.name, exc)
                continue
            if since is not None and not _is_after(raw, since):
                continue
            yield raw

    def fetch_events(self, *, since: datetime | None = None) -> Iterator[dict[str, Any]]:
        """Yield raw supporting-telemetry records for baselining. Read-only (replay only today)."""
        if self._replay:
            yield from read_event_fixtures(self._fixtures_dir / "events")
        else:  # pragma: no cover - live CloudTrail feed is a future phase
            raise NotImplementedError(
                "AWS supporting-events feed (CloudTrail) is not implemented for live mode yet"
            )


def _is_after(raw: dict[str, Any], since: datetime) -> bool:
    if since.tzinfo is None:
        since = since.replace(tzinfo=UTC)  # normalize so aware-vs-naive never raises (IB-01)
    for field in _TIME_FIELDS:
        value = raw.get(field)
        if not value:
            continue
        try:
            timestamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (ValueError, TypeError):
            continue
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=UTC)
        return timestamp >= since
    return True  # no usable timestamp -> don't filter it out
