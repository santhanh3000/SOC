"""Phishing / malware IOC report with reversibility-marked, undo-able follow-ups (Phase 9 §5).

When an email is quarantined or a file flagged, OwlSOC produces a structured report: the IOCs
(sender, domain, URL, IP, hash) drawn from validated case data, plus the recommended follow-up
actions each marked with its reversibility + blast radius (so the client sees which are
auto-eligible and which need a human). Pure — derived from the case; no LLM, no new facts.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from core.respond.actions import ACTION_CATALOGUE, ActionType, recommend_actions
from core.schema import Case, IndicatorType


class IOCFollowUp(BaseModel):
    action_type: str
    target: str
    reversibility: str
    blast_radius: str
    autonomy_eligible: bool  # reversible + low blast → may be auto in auto_notify mode
    undo_available: bool


class IOCReport(BaseModel):
    case_id: str
    tenant_id: str
    senders: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    urls: list[str] = Field(default_factory=list)
    ips: list[str] = Field(default_factory=list)
    hashes: list[str] = Field(default_factory=list)
    follow_ups: list[IOCFollowUp] = Field(default_factory=list)


_IOC_BUCKETS = {
    IndicatorType.email: "senders",
    IndicatorType.domain: "domains",
    IndicatorType.url: "urls",
    IndicatorType.ipv4: "ips",
    IndicatorType.ipv6: "ips",
    IndicatorType.md5: "hashes",
    IndicatorType.sha1: "hashes",
    IndicatorType.sha256: "hashes",
}


def build_ioc_report(case: Case) -> IOCReport:
    """Assemble the IOC report + reversibility-marked follow-ups for a phishing/malware case."""
    buckets: dict[str, list[str]] = {
        "senders": [],
        "domains": [],
        "urls": [],
        "ips": [],
        "hashes": [],
    }
    for indicator in case.indicators:
        bucket = _IOC_BUCKETS.get(indicator.type)
        if bucket and indicator.value not in buckets[bucket]:
            buckets[bucket].append(indicator.value)

    follow_ups: list[IOCFollowUp] = []
    for action in recommend_actions(case):
        spec = ACTION_CATALOGUE[action.type]
        follow_ups.append(
            IOCFollowUp(
                action_type=action.type.value,
                target=action.target_entity,
                reversibility=spec.reversibility.value,
                blast_radius=spec.blast_radius.value,
                autonomy_eligible=spec.autonomy_eligible,
                # Reversible actions carry a connector undo path; non-reversible do not.
                undo_available=action.type is not ActionType.quarantine_file and spec.reversible,
            )
        )

    return IOCReport(
        case_id=str(case.id),
        tenant_id=case.tenant_id,
        follow_ups=follow_ups,
        **buckets,
    )
