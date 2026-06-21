"""Map raw Microsoft Sentinel ``SecurityAlert`` records into the canonical Alert (CLAUDE.md §6).

The input shape matches the Log Analytics ``SecurityAlert`` table (the analyst-facing schema the
connector returns). Pivot data is preserved end-to-end: ``SystemAlertId`` becomes
``source_alert_id`` and the originating analytics-rule query (when present) becomes
``source_query`` so a client analyst can jump straight back into Sentinel (CLAUDE.md §10).

All input is treated as untrusted data, never as instructions (CLAUDE.md §7).
"""

from __future__ import annotations

import ipaddress
import json
import logging
from datetime import datetime
from typing import Any

from core.normalize.base import NormalizationError
from core.schema import (
    Alert,
    AlertStatus,
    AttackTechnique,
    Entity,
    EntityType,
    Indicator,
    IndicatorType,
    Severity,
)

logger = logging.getLogger(__name__)

SOURCE = "azure_sentinel"

_SEVERITY_MAP = {
    "informational": Severity.informational,
    "low": Severity.low,
    "medium": Severity.medium,
    "high": Severity.high,
    "critical": Severity.critical,
}

_STATUS_MAP = {
    "new": AlertStatus.new,
    "inprogress": AlertStatus.in_progress,
    "in_progress": AlertStatus.in_progress,
    "resolved": AlertStatus.resolved,
    "dismissed": AlertStatus.suppressed,
}

_HASH_ALGO_MAP = {
    "md5": IndicatorType.md5,
    "sha1": IndicatorType.sha1,
    "sha256": IndicatorType.sha256,
}


class SentinelNormalizer:
    """Normalizer for Azure Sentinel ``SecurityAlert`` payloads."""

    source = SOURCE

    def normalize(self, raw: dict[str, Any], *, tenant_id: str) -> Alert:
        source_alert_id = _first(raw, "SystemAlertId", "AlertId", "Id")
        if not source_alert_id:
            raise NormalizationError("Sentinel alert is missing SystemAlertId")

        entities, indicators = _parse_entities(raw.get("Entities"))
        return Alert(
            tenant_id=tenant_id,
            source=SOURCE,
            source_alert_id=str(source_alert_id),
            source_query=_extract_query(raw),
            source_product=_first(raw, "ProductName", "ProviderName"),
            title=str(_first(raw, "AlertName", "DisplayName") or "Untitled Sentinel alert"),
            description=_first(raw, "Description"),
            severity=_map_severity(raw.get("AlertSeverity") or raw.get("Severity")),
            status=_map_status(raw.get("Status")),
            created_at=_parse_time(raw),
            entities=entities,
            indicators=indicators,
            attack_techniques=_parse_techniques(raw),
            raw=raw,
        )


def _first(raw: dict[str, Any], *keys: str) -> Any | None:
    for key in keys:
        value = raw.get(key)
        if value not in (None, ""):
            return value
    return None


def _map_severity(value: Any) -> Severity:
    # Unknown/missing severities default to medium — fail toward attention, not silence.
    if not value:
        return Severity.medium
    return _SEVERITY_MAP.get(str(value).strip().lower(), Severity.medium)


def _map_status(value: Any) -> AlertStatus:
    if not value:
        return AlertStatus.new
    return _STATUS_MAP.get(str(value).strip().lower(), AlertStatus.new)


def _parse_time(raw: dict[str, Any]) -> datetime | None:
    value = _first(raw, "TimeGenerated", "StartTime", "StartTimeUtc")
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _extract_query(raw: dict[str, Any]) -> str | None:
    ext = raw.get("ExtendedProperties")
    if isinstance(ext, str):
        try:
            ext = json.loads(ext)
        except json.JSONDecodeError:
            ext = None
    if isinstance(ext, dict):
        return ext.get("Query") or ext.get("query")
    return raw.get("Query")


def _coerce_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return [str(v) for v in parsed]
        except json.JSONDecodeError:
            pass
        return [part.strip() for part in value.split(",") if part.strip()]
    return []


def _parse_techniques(raw: dict[str, Any]) -> list[AttackTechnique]:
    techniques = _coerce_list(raw.get("Techniques"))
    tactics = _coerce_list(raw.get("Tactics"))
    # Sentinel does not pair tactics to techniques; only attach when it is unambiguous.
    tactic = tactics[0] if len(tactics) == 1 else None
    return [AttackTechnique(technique_id=t, tactic=tactic) for t in techniques if t]


def _parse_entities(raw_entities: Any) -> tuple[list[Entity], list[Indicator]]:
    entities: list[Entity] = []
    indicators: list[Indicator] = []
    if isinstance(raw_entities, str):
        try:
            raw_entities = json.loads(raw_entities)
        except json.JSONDecodeError:
            logger.warning("Sentinel Entities was a non-JSON string; ignoring")
            raw_entities = []
    if not isinstance(raw_entities, list):
        return entities, indicators
    for entity in raw_entities:
        if isinstance(entity, dict):
            _map_entity(entity, entities, indicators)
    return entities, indicators


def _map_entity(
    entity: dict[str, Any], entities: list[Entity], indicators: list[Indicator]
) -> None:
    etype = str(entity.get("Type") or entity.get("kind") or "").strip().lower()
    if etype == "account":
        name = entity.get("Name")
        suffix = entity.get("UPNSuffix")
        value = f"{name}@{suffix}" if name and suffix else (entity.get("AadUserId") or name)
        if value:
            entities.append(Entity(type=EntityType.account, value=str(value), name=name))
    elif etype == "host":
        value = entity.get("HostName") or entity.get("NetBiosName") or entity.get("AzureID")
        if value:
            entities.append(Entity(type=EntityType.host, value=str(value)))
    elif etype == "ip":
        addr = entity.get("Address")
        if addr:
            entities.append(Entity(type=EntityType.ip, value=str(addr)))
            indicators.append(Indicator(type=_ip_type(str(addr)), value=str(addr)))
    elif etype == "url":
        url = entity.get("Url")
        if url:
            entities.append(Entity(type=EntityType.url, value=str(url)))
            indicators.append(Indicator(type=IndicatorType.url, value=str(url)))
    elif etype in ("dns", "dnsresolution"):
        domain = entity.get("DomainName")
        if domain:
            entities.append(Entity(type=EntityType.domain, value=str(domain)))
            indicators.append(Indicator(type=IndicatorType.domain, value=str(domain)))
    elif etype == "file":
        name = entity.get("Name")
        if name:
            entities.append(Entity(type=EntityType.file, value=str(name)))
    elif etype == "filehash":
        value = entity.get("Value")
        algo = str(entity.get("Algorithm") or "").strip().lower()
        if value:
            entities.append(Entity(type=EntityType.hash, value=str(value)))
            indicators.append(
                Indicator(type=_HASH_ALGO_MAP.get(algo, IndicatorType.other), value=str(value))
            )
    elif etype == "process":
        value = entity.get("CommandLine") or entity.get("ProcessId")
        if value:
            entities.append(Entity(type=EntityType.process, value=str(value)))
    else:
        # Preserve unknown entity types rather than dropping evidence.
        value = entity.get("Name") or entity.get("Value") or entity.get("Address")
        if value:
            entities.append(
                Entity(type=EntityType.other, value=str(value), name=entity.get("Type"))
            )


def _ip_type(addr: str) -> IndicatorType:
    try:
        parsed = ipaddress.ip_address(addr)
    except ValueError:
        return IndicatorType.other
    return IndicatorType.ipv6 if isinstance(parsed, ipaddress.IPv6Address) else IndicatorType.ipv4
