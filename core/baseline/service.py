"""Baseline service: learn from the events feed, score deviation, expose context. Per-tenant, DB.

Strictly tenant-scoped: events fetched in a replay run are attributed to the tenant being learned,
profiles are stored per tenant under RLS, and deviation/context only ever read one tenant's data.
Deterministic — no LLM.
"""

from __future__ import annotations

import logging
from datetime import datetime

from core.baseline.deviation import activity_from_alerts, evaluate
from core.baseline.learn import apply_decay, build_profiles
from core.baseline.profiles import EntityProfile
from core.normalize.events import normalize_event
from core.schema import Alert, DeviationResult, EntityType

logger = logging.getLogger(__name__)


def _default_connectors() -> list:
    from connectors.aws_securityhub import AwsSecurityHubConnector
    from connectors.sentinel import SentinelConnector

    return [SentinelConnector.from_settings(), AwsSecurityHubConnector.from_settings()]


def _merge(existing: EntityProfile, new: EntityProfile) -> EntityProfile:
    for attr in ("countries", "asns", "ips", "hours", "services"):
        target = getattr(existing, attr)
        for key, weight in getattr(new, attr).items():
            target[key] = target.get(key, 0.0) + weight
    existing.event_count += new.event_count
    if new.first_seen and (existing.first_seen is None or new.first_seen < existing.first_seen):
        existing.first_seen = new.first_seen
    if new.last_seen and (existing.last_seen is None or new.last_seen > existing.last_seen):
        existing.last_seen = new.last_seen
    return existing


def learn_baseline(
    tenant_id: str,
    *,
    since: datetime | None = None,
    connectors: list | None = None,
    decay: float = 1.0,
) -> int:
    """Pull the supporting-events feed, update this tenant's profiles, persist. Returns count."""
    from db.repository import get_profile, record_audit, save_profile

    connectors = connectors if connectors is not None else _default_connectors()
    events = []
    for connector in connectors:
        # One source's failure (live feed not implemented, down) must not abort the whole baseline
        # learn — skip it and learn from the sources that ARE available (LAUNCH_REVIEW GAP-03).
        try:
            raw_events = list(connector.fetch_events(since=since))
        except Exception as exc:
            logger.warning(
                "events feed %s unavailable for %s baseline: %s; continuing without it",
                connector.source,
                tenant_id,
                exc,
            )
            continue
        for raw in raw_events:
            event = normalize_event(raw, source=connector.source, tenant_id=tenant_id)
            if event is not None:
                events.append(event)

    fresh = build_profiles(events)
    for new_profile in fresh.values():
        existing = get_profile(tenant_id, new_profile.entity_type, new_profile.entity)
        if existing is not None:
            if decay != 1.0:
                apply_decay(existing, decay)  # incremental decay so baselines track change
            save_profile(_merge(existing, new_profile))
        else:
            save_profile(new_profile)

    record_audit(
        tenant_id,
        actor="baseline",
        action="baseline_learned",
        detail={"profiles": len(fresh), "events": len(events)},
    )
    logger.info("baseline for %s: %d events -> %d profiles", tenant_id, len(events), len(fresh))
    return len(fresh)


def deviation_for_case(tenant_id: str, alerts: list[Alert]) -> DeviationResult | None:
    """Compute the baseline deviation for a case's primary entity, or None if no baseline."""
    from db.repository import get_profile

    activity = activity_from_alerts(alerts)
    if activity is None:
        return None
    profile = get_profile(tenant_id, activity.entity_type, activity.entity)
    if profile is None:
        return None
    return evaluate(profile, activity)


def get_baseline_context(tenant_id: str, entity_type: EntityType, entity: str) -> dict | None:
    """Return baseline context for an entity (for Phase 4 investigation). Access is audited."""
    from db.repository import get_profile, record_audit

    profile = get_profile(tenant_id, entity_type, entity)
    record_audit(tenant_id, actor="baseline", action="baseline_context_read", target=entity)
    if profile is None:
        return None
    return {
        "entity": profile.entity,
        "entity_type": profile.entity_type.value,
        "maturity": round(profile.maturity(), 3),
        "event_count": profile.event_count,
        "first_seen": profile.first_seen,
        "last_seen": profile.last_seen,
        "countries": sorted(profile.countries),
        "asns": sorted(profile.asns),
        "ips_seen": len(profile.ips),
        "active_hours": sorted(profile.hours),
        "services": sorted(profile.services),
    }
