"""Normalize raw supporting-telemetry records into the canonical Event (Phase 3).

Defensive: an unparseable record returns ``None`` and is skipped, never crashing a baseline run.
All input is untrusted data (CLAUDE.md §7). Only the few features we baseline are extracted; the
rest of each record is discarded (cost + privacy).
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from core.schema import EntityType, Event

logger = logging.getLogger(__name__)


def normalize_event(raw: dict[str, Any], *, source: str, tenant_id: str) -> Event | None:
    try:
        if source == "azure_sentinel":
            return _sentinel_signin(raw, tenant_id)
        if source == "aws_securityhub":
            return _aws_event(raw, tenant_id)
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        logger.warning("skipping unparseable %s event: %s", source, exc)
    return None


def _ts(value: Any) -> datetime:
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _opt(value: Any) -> str | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    return text or None


def _sentinel_signin(raw: dict[str, Any], tenant_id: str) -> Event | None:
    actor = raw.get("UserPrincipalName") or raw.get("Account")
    occurred = raw.get("TimeGenerated") or raw.get("StartTime")
    if not actor or not occurred:
        return None
    return Event(
        tenant_id=tenant_id,
        source="azure_sentinel",
        event_type="signin",
        occurred_at=_ts(occurred),
        actor_type=EntityType.account,
        actor=str(actor),
        country=_opt(raw.get("Location")),
        asn=_opt(raw.get("AutonomousSystemNumber")),
        ip=_opt(raw.get("IPAddress")),
        service=_opt(raw.get("AppDisplayName")),
    )


def _aws_event(raw: dict[str, Any], tenant_id: str) -> Event | None:
    identity = raw.get("userIdentity") or {}
    actor = identity.get("userName") or identity.get("arn")
    occurred = raw.get("eventTime")
    if not actor or not occurred:
        return None
    return Event(
        tenant_id=tenant_id,
        source="aws_securityhub",
        event_type="resource_access",
        occurred_at=_ts(occurred),
        actor_type=EntityType.identity,
        actor=str(actor),
        ip=_opt(raw.get("sourceIPAddress")),
        service=_opt(raw.get("eventName")) or _opt(raw.get("awsRegion")),
    )
