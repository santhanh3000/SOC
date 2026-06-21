"""Compute deterministic features for a correlated group of alerts (the input to scoring).

These are plain, inspectable facts about a case — no model, no network. Scoring rules read them.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass

from core.schema import Alert, Entity, EntityType, IndicatorType, Severity
from core.triage.correlate import primary_entity

_SEVERITY_RANK = {
    Severity.informational: 0,
    Severity.low: 1,
    Severity.medium: 2,
    Severity.high: 3,
    Severity.critical: 4,
}

# Substrings that mark an account/identity as privileged. Data, not logic — easy to extend.
PRIVILEGED_MARKERS = ("admin", "administrator", "root", "domain admin", "superuser", "sudo")

# Entity-attribute keys/values that mark an asset as business-critical.
CRITICAL_ASSET_KEYS = ("criticality", "business_criticality", "critical")
CRITICAL_ASSET_VALUES = ("high", "critical")


@dataclass
class CaseFeatures:
    tenant_id: str
    primary_alert: Alert
    primary_entity: Entity | None
    alert_count: int
    sources: set[str]
    max_severity: Severity
    entity_types: set[EntityType]
    indicator_types: set[IndicatorType]
    has_privileged_identity: bool
    has_critical_asset: bool
    has_external_ip: bool


def _is_external_ip(value: str) -> bool:
    try:
        return ipaddress.ip_address(value).is_global
    except ValueError:
        return False


def _is_privileged(entity: Entity) -> bool:
    if entity.type not in (EntityType.account, EntityType.identity):
        return False
    haystacks = [entity.value.lower()] + ([entity.name.lower()] if entity.name else [])
    return any(marker in haystack for haystack in haystacks for marker in PRIVILEGED_MARKERS)


def _is_critical_asset(entity: Entity) -> bool:
    for key in CRITICAL_ASSET_KEYS:
        raw = entity.attributes.get(key)
        if raw is True:
            return True
        if isinstance(raw, str) and raw.strip().lower() in CRITICAL_ASSET_VALUES:
            return True
    return False


def _max_severity(alerts: list[Alert]) -> Severity:
    return max((a.severity for a in alerts), key=lambda s: _SEVERITY_RANK[s])


def _primary_alert(alerts: list[Alert]) -> Alert:
    # Highest source severity, then earliest, then stable by source_alert_id.
    return sorted(
        alerts,
        key=lambda a: (
            -_SEVERITY_RANK[a.severity],
            a.created_at or a.received_at,
            a.source_alert_id,
        ),
    )[0]


def compute_features(alerts: list[Alert]) -> CaseFeatures:
    if not alerts:
        raise ValueError("compute_features requires at least one alert")
    entities = [entity for alert in alerts for entity in alert.entities]
    indicators = [indicator for alert in alerts for indicator in alert.indicators]
    primary = _primary_alert(alerts)
    return CaseFeatures(
        tenant_id=alerts[0].tenant_id,
        primary_alert=primary,
        primary_entity=primary_entity(primary),
        alert_count=len(alerts),
        sources={a.source for a in alerts},
        max_severity=_max_severity(alerts),
        entity_types={e.type for e in entities},
        indicator_types={i.type for i in indicators},
        has_privileged_identity=any(_is_privileged(e) for e in entities),
        has_critical_asset=any(_is_critical_asset(e) for e in entities),
        has_external_ip=any(
            i.type in (IndicatorType.ipv4, IndicatorType.ipv6) and _is_external_ip(i.value)
            for i in indicators
        ),
    )
