"""Canonical enumerations shared across the schema (CLAUDE.md §6).

Severity values follow the OCSF / common-SOC scale; statuses are deliberately small and
vendor-agnostic. Connectors map their native vocabularies into these.
"""

from __future__ import annotations

from enum import StrEnum


class Severity(StrEnum):
    informational = "informational"
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class AlertStatus(StrEnum):
    new = "new"
    in_progress = "in_progress"
    suppressed = "suppressed"
    resolved = "resolved"


class CaseStatus(StrEnum):
    new = "new"
    open = "open"
    triaged = "triaged"
    needs_confirmation = "needs_confirmation"  # triaged, awaiting the client IT team's verdict
    investigating = "investigating"
    escalated = "escalated"
    closed = "closed"


class EntityType(StrEnum):
    asset = "asset"
    identity = "identity"
    account = "account"
    host = "host"
    ip = "ip"
    domain = "domain"
    url = "url"
    file = "file"
    hash = "hash"
    process = "process"
    other = "other"


class IndicatorType(StrEnum):
    ipv4 = "ipv4"
    ipv6 = "ipv6"
    domain = "domain"
    url = "url"
    md5 = "md5"
    sha1 = "sha1"
    sha256 = "sha256"
    email = "email"
    other = "other"


class AssetType(StrEnum):
    """Kind of asset in the inventory (DASHBOARD-S2). Connectors map native device types here."""

    server = "server"
    workstation = "workstation"
    mobile = "mobile"
    network = "network"  # router/switch/firewall/appliance
    cloud = "cloud"  # cloud resource / VM
    other = "other"
    unknown = "unknown"


class InternetFacing(StrEnum):
    """Tri-state internet-facing status. ``unknown`` is a valid, honest value — OwlSOC reports what
    Microsoft's posture tooling says and never defaults to a confident ``no`` (DASHBOARD-S2)."""

    yes = "yes"
    no = "no"
    unknown = "unknown"


class ExposureSource(StrEnum):
    """Which posture tool asserted an exposure value — provenance for every exposure claim.

    Every internet-facing/exposure value is attributed to its source so a client analyst can verify
    it in the originating Microsoft console. ``unavailable`` means no posture data was present (the
    tenant may lack the licence/API) — reported honestly, never inferred (DASHBOARD-S2)."""

    defender_endpoint = "defender_endpoint"  # Microsoft Defender for Endpoint device/exposure data
    defender_easm = "defender_easm"  # Defender External Attack Surface Management (externally seen)
    unavailable = "unavailable"  # no posture data for this asset (licence/API absent)


class Priority(StrEnum):
    """Operational priority, derived from severity x blast-radius signals."""

    p1 = "P1"  # most urgent
    p2 = "P2"
    p3 = "P3"
    p4 = "P4"


class VerdictSource(StrEnum):
    """How a triage verdict was produced, so the UI can distinguish rules from AI."""

    deterministic = "deterministic"  # Phase 2 rules engine (no LLM)
    llm_enriched = "llm_enriched"  # Phase 2c


class ReportSource(StrEnum):
    """How a report's narrative was produced (the facts are always deterministic)."""

    deterministic = "deterministic"  # templated, no LLM
    llm_enriched = "llm_enriched"  # narrative refined by the provider (Phase 5)
