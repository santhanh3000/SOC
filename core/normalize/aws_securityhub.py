"""Map an AWS Security Hub (ASFF) finding into the canonical Alert (CLAUDE.md §6).

ASFF is AWS's aggregation format: GuardDuty, Inspector, Macie, and others feed Security Hub in
this one shape, so a single mapper covers many detectors. Pivot data is preserved: the finding
``Id`` becomes ``source_alert_id`` and the originating product (GuardDuty/Inspector/...) becomes
``source_product`` so we never lose which detector fired (PHASE-01B). The full finding is kept
under ``raw``.

All finding content is treated as untrusted data, never as instructions (CLAUDE.md §7).
"""

from __future__ import annotations

import ipaddress
import logging
import re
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

SOURCE = "aws_securityhub"

_SEVERITY_LABEL_MAP = {
    "informational": Severity.informational,
    "low": Severity.low,
    "medium": Severity.medium,
    "high": Severity.high,
    "critical": Severity.critical,
}

_WORKFLOW_STATUS_MAP = {
    "new": AlertStatus.new,
    "notified": AlertStatus.in_progress,
    "resolved": AlertStatus.resolved,
    "suppressed": AlertStatus.suppressed,
}

_MITRE_TECHNIQUE_RE = re.compile(r"\bT\d{4}(?:\.\d{3})?\b")


class AwsSecurityHubNormalizer:
    """Normalizer for AWS Security Hub ASFF findings."""

    source = SOURCE

    def normalize(self, raw: dict[str, Any], *, tenant_id: str) -> Alert:
        finding_id = raw.get("Id")
        if not finding_id:
            raise NormalizationError("ASFF finding is missing Id")

        entities, indicators = _parse_resources(raw.get("Resources"))
        _extend_unique(indicators, _parse_network_iocs(raw))
        return Alert(
            tenant_id=tenant_id,
            source=SOURCE,
            source_alert_id=str(finding_id),
            source_product=_product(raw),
            title=str(raw.get("Title") or "Untitled Security Hub finding"),
            description=raw.get("Description"),
            severity=_map_severity(raw.get("Severity")),
            status=_map_status(raw),
            created_at=_parse_time(raw),
            entities=entities,
            indicators=indicators,
            attack_techniques=_parse_techniques(raw),
            raw=raw,
        )


def _product(raw: dict[str, Any]) -> str | None:
    name = raw.get("ProductName")
    if name:
        return str(name)
    arn = raw.get("ProductArn")
    if arn:
        return str(arn).rstrip("/").split("/")[-1] or None
    return None


def _map_severity(severity: Any) -> Severity:
    if isinstance(severity, dict):
        label = severity.get("Label")
        if label:
            return _SEVERITY_LABEL_MAP.get(str(label).strip().lower(), Severity.medium)
        return _severity_from_normalized(severity.get("Normalized"))
    return Severity.medium


def _severity_from_normalized(value: Any) -> Severity:
    try:
        score = int(value)
    except (TypeError, ValueError):
        return Severity.medium
    if score == 0:
        return Severity.informational
    if score < 40:
        return Severity.low
    if score < 70:
        return Severity.medium
    if score < 90:
        return Severity.high
    return Severity.critical


def _map_status(raw: dict[str, Any]) -> AlertStatus:
    workflow = raw.get("Workflow")
    status = workflow.get("Status") if isinstance(workflow, dict) else None
    if not status:
        return AlertStatus.new
    return _WORKFLOW_STATUS_MAP.get(str(status).strip().lower(), AlertStatus.new)


def _parse_time(raw: dict[str, Any]) -> datetime | None:
    for field in ("CreatedAt", "FirstObservedAt", "UpdatedAt"):
        value = raw.get(field)
        if value:
            try:
                return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            except ValueError:
                continue
    return None


def _parse_techniques(raw: dict[str, Any]) -> list[AttackTechnique]:
    # Base ASFF rarely carries MITRE technique IDs; capture any that appear in Types verbatim
    # rather than fabricating a mapping (Phase 3 enrichment can add more).
    techniques: list[AttackTechnique] = []
    seen: set[str] = set()
    for entry in raw.get("Types") or []:
        for match in _MITRE_TECHNIQUE_RE.findall(str(entry)):
            if match not in seen:
                seen.add(match)
                techniques.append(AttackTechnique(technique_id=match))
    return techniques


def _parse_resources(resources: Any) -> tuple[list[Entity], list[Indicator]]:
    entities: list[Entity] = []
    indicators: list[Indicator] = []
    if not isinstance(resources, list):
        return entities, indicators
    for resource in resources:
        if isinstance(resource, dict):
            _map_resource(resource, entities, indicators)
    return entities, indicators


def _map_resource(
    resource: dict[str, Any], entities: list[Entity], indicators: list[Indicator]
) -> None:
    rtype = str(resource.get("Type") or "")
    rid = resource.get("Id")
    details = resource.get("Details") if isinstance(resource.get("Details"), dict) else {}
    if rtype == "AwsEc2Instance":
        if rid:
            entities.append(Entity(type=EntityType.host, value=str(rid), name=rtype))
        ec2 = details.get("AwsEc2Instance") if isinstance(details, dict) else None
        for addr in (ec2 or {}).get("IpV4Addresses") or []:
            entities.append(Entity(type=EntityType.ip, value=str(addr)))
            indicators.append(Indicator(type=_ip_type(str(addr)), value=str(addr)))
    elif rtype in ("AwsIamUser", "AwsIamRole"):
        if rid:
            entities.append(Entity(type=EntityType.identity, value=str(rid), name=rtype))
    elif rtype == "AwsIamAccessKey":
        access_key = details.get("AwsIamAccessKey") if isinstance(details, dict) else None
        principal = (access_key or {}).get("PrincipalName") or (access_key or {}).get("UserName")
        value = principal or rid
        if value:
            entities.append(Entity(type=EntityType.account, value=str(value), name=rtype))
    elif rtype == "AwsS3Bucket":
        if rid:
            entities.append(Entity(type=EntityType.asset, value=str(rid), name=rtype))
    elif rid:
        # Preserve any other resource as a generic asset rather than dropping evidence.
        entities.append(Entity(type=EntityType.asset, value=str(rid), name=rtype))


def _parse_network_iocs(raw: dict[str, Any]) -> list[Indicator]:
    indicators: list[Indicator] = []
    seen: set[str] = set()

    def add_ip(value: Any) -> None:
        if value and str(value) not in seen:
            seen.add(str(value))
            indicators.append(Indicator(type=_ip_type(str(value)), value=str(value)))

    def add_domain(value: Any) -> None:
        if value and str(value) not in seen:
            seen.add(str(value))
            indicators.append(Indicator(type=IndicatorType.domain, value=str(value)))

    network = raw.get("Network") if isinstance(raw.get("Network"), dict) else {}
    add_ip(network.get("SourceIpV4"))
    add_ip(network.get("DestinationIpV4"))
    add_domain(network.get("SourceDomain"))
    add_domain(network.get("DestinationDomain"))

    # GuardDuty exposes the remote IP under dotted ProductFields keys.
    product_fields = raw.get("ProductFields")
    if isinstance(product_fields, dict):
        for key, value in product_fields.items():
            if isinstance(value, str) and key.lower().endswith("ipaddressv4"):
                add_ip(value)
    return indicators


def _extend_unique(target: list[Indicator], extra: list[Indicator]) -> None:
    existing = {(i.type, i.value) for i in target}
    for indicator in extra:
        key = (indicator.type, indicator.value)
        if key not in existing:
            existing.add(key)
            target.append(indicator)


def _ip_type(addr: str) -> IndicatorType:
    try:
        parsed = ipaddress.ip_address(addr)
    except ValueError:
        return IndicatorType.other
    return IndicatorType.ipv6 if isinstance(parsed, ipaddress.IPv6Address) else IndicatorType.ipv4
