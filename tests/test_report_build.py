"""Deterministic report builder (Phase 5, Axis 1): a full, grounded Report with no LLM."""

from __future__ import annotations

from uuid import uuid4

from core.report.build import build_report
from core.schema import (
    AttackTechnique,
    Case,
    Entity,
    EntityType,
    EvidenceItem,
    Indicator,
    IndicatorType,
    Investigation,
    InvestigationTimelineEvent,
    Priority,
    ReportSource,
    Severity,
    SourceRef,
    TriageVerdict,
)


def _triaged_case(**overrides) -> Case:
    triage = TriageVerdict(
        severity=Severity.high,
        priority=Priority.p2,
        score=12.0,
        dedup_key="dk-1",
        is_true_positive=None,
        confidence=0.4,
        confidence_rationale="A single new-ASN sign-in is not conclusive.",
        blast_radius="Account jdoe@contoso.com only.",
        affected_entities=["jdoe@contoso.com"],
        recommended_next_steps=[
            "Review jdoe@contoso.com sign-in history.",
            "Confirm MFA status for jdoe@contoso.com.",
        ],
        summary="Templated one-liner.",
    )
    case = Case(
        tenant_id="tenant-a",
        title="Suspicious sign-in for jdoe",
        severity=Severity.high,
        priority=Priority.p2,
        alert_ids=[uuid4()],
        source_refs=[
            SourceRef(
                source="azure_sentinel",
                source_alert_id="alert-1",
                source_product="Azure AD Identity Protection",
            )
        ],
        entities=[Entity(type=EntityType.account, value="jdoe@contoso.com")],
        indicators=[Indicator(type=IndicatorType.ipv4, value="203.0.113.5")],
        attack_techniques=[AttackTechnique(technique_id="T1078", technique_name="Valid Accounts")],
        triage=triage,
    )
    return case.model_copy(update=overrides)


def test_build_is_deterministic_and_grounded_without_investigation():
    report = build_report(_triaged_case())

    # No LLM: deterministic source, never flagged degraded by the builder itself.
    assert report.report_source is ReportSource.deterministic
    assert report.degraded is False

    # Facts copied straight from the case/verdict.
    assert report.severity is Severity.high
    assert report.priority is Priority.p2
    assert report.confidence == 0.4
    assert report.blast_radius == "Account jdoe@contoso.com only."
    assert report.affected_entities == ["jdoe@contoso.com"]
    assert [t.technique_id for t in report.attack_techniques] == ["T1078"]

    # With no investigation, evidence is synthesised from pivot data so the report still cites
    # exactly where a client analyst should look in their own tool.
    source_evidence = [e for e in report.evidence if e.tool == "source_alert"]
    indicator_evidence = [e for e in report.evidence if e.tool == "indicator"]
    assert source_evidence and source_evidence[0].source_ref == "azure_sentinel:alert-1"
    assert indicator_evidence and indicator_evidence[0].source_ref == "ipv4:203.0.113.5"

    # Synthesised timeline references the source alert and cites the synthesised evidence.
    assert report.timeline
    assert report.timeline[0].source_id == "alert-1"
    assert report.timeline[0].evidence_ref == source_evidence[0].ref

    # Recommended actions carried from triage; every one needs human approval (CLAUDE.md §7).
    assert [a.action for a in report.recommended_actions] == [
        "Review jdoe@contoso.com sign-in history.",
        "Confirm MFA status for jdoe@contoso.com.",
    ]
    assert all(a.requires_approval for a in report.recommended_actions)

    # Narrative is built from facts and surfaces honest uncertainty + the pivot id.
    assert "Suspicious sign-in for jdoe." in report.executive_summary
    assert "unconfirmed" in report.executive_summary
    assert "high severity / P2 priority" in report.executive_summary
    assert "alert-1" in report.technical_summary
    assert "triage-level assessment only" in report.technical_summary
    assert "T1078" in report.technical_summary


def test_build_prefers_investigation_facts_when_present():
    investigation = Investigation(
        timeline=[
            InvestigationTimelineEvent(
                what="Reviewed the entity baseline for jdoe@contoso.com.",
                entity="jdoe@contoso.com",
                evidence_ref="E1",
            )
        ],
        root_cause_hypothesis="Suspected account compromise",
        scope="Single identity",
        blast_radius="Lateral movement risk from jdoe@contoso.com.",
        affected_entities=["jdoe@contoso.com"],
        attack_techniques=[AttackTechnique(technique_id="T1110", technique_name="Brute Force")],
        evidence_chain=[
            EvidenceItem(
                ref="E1",
                tool="get_baseline_context",
                source_ref="baseline:jdoe@contoso.com",
                summary="baseline known for jdoe@contoso.com",
            )
        ],
        confidence=0.6,
        confidence_rationale="Corroborated by baseline deviation.",
        unresolved_questions=["Was MFA satisfied?"],
    )
    report = build_report(_triaged_case(investigation=investigation))

    # Investigation evidence/timeline are authoritative — used verbatim, not synthesised.
    assert report.evidence == investigation.evidence_chain
    assert report.timeline == investigation.timeline
    # Investigation confidence/blast-radius win over the triage values.
    assert report.confidence == 0.6
    assert report.blast_radius == "Lateral movement risk from jdoe@contoso.com."
    # Techniques merge case + investigation (deduplicated).
    assert {t.technique_id for t in report.attack_techniques} == {"T1078", "T1110"}
    assert report.unresolved_questions == ["Was MFA satisfied?"]
    # Narrative reflects the investigation root cause, not the triage-only fallback.
    assert "Suspected account compromise" in report.technical_summary
    assert "triage-level assessment only" not in report.technical_summary
