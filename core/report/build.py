"""Deterministic analyst-report builder (Phase 5, Axis 1) — a full Report from case data alone.

No LLM is involved here. Every field is derived from the Case, its TriageVerdict, and (when
present) its Investigation. This is what guarantees a structured, analyst-grade report exists for
every case even with AI disabled (CLAUDE.md §2). A provider may later refine ONLY the narrative
prose through the resilient seam (``report_for_case``); it can never change the facts (§10).

The report preserves pivot data — source finding/alert IDs and raw indicators — in its evidence
and timeline, so a client analyst can jump straight back into their own Sentinel/AWS console (§10).
"""

from __future__ import annotations

from core.judgement.base import DataDestination
from core.report.mitre import technique_label, technique_name
from core.schema import (
    AttackTechnique,
    Case,
    EvidenceItem,
    InvestigationTimelineEvent,
    RecommendedAction,
    Report,
    ReportSource,
)


def build_report(case: Case) -> Report:
    """Assemble the deterministic Report for a case. Pure function — no I/O, no LLM."""
    triage = case.triage
    investigation = case.investigation

    severity = case.severity or (triage.severity if triage else None)
    priority = case.priority or (triage.priority if triage else None)
    confidence = _first_not_none(
        investigation.confidence if investigation else None,
        triage.confidence if triage else None,
        case.confidence,
    )
    confidence_rationale = _first_not_none(
        investigation.confidence_rationale if investigation else None,
        triage.confidence_rationale if triage else None,
    )
    blast_radius = _first_not_none(
        investigation.blast_radius if investigation else None,
        triage.blast_radius if triage else None,
    )
    affected_entities = _affected_entities(case)
    techniques = _merge_techniques(case)
    evidence = _evidence(case)
    timeline = _timeline(case, evidence)
    actions = _recommended_actions(case)
    unresolved = list(investigation.unresolved_questions) if investigation else []

    return Report(
        case_id=case.id,
        tenant_id=case.tenant_id,
        report_source=ReportSource.deterministic,
        degraded=False,
        severity=severity,
        priority=priority,
        confidence=confidence,
        confidence_rationale=confidence_rationale,
        blast_radius=blast_radius,
        affected_entities=affected_entities,
        attack_techniques=techniques,
        evidence=evidence,
        timeline=timeline,
        recommended_actions=actions,
        unresolved_questions=unresolved,
        executive_summary=_executive_summary(
            case, severity, priority, confidence, blast_radius, affected_entities
        ),
        technical_summary=_technical_summary(case, techniques, evidence, unresolved),
    )


def report_for_case(case: Case, *, provider=None, emit: object = None) -> Report:
    """Build the deterministic report, then optionally refine its narrative via ``provider``.

    The deterministic report is always the floor. If a provider is supplied and AI-enabled, it may
    rewrite ONLY the narrative prose; on any failure the resilient provider returns None and we
    keep the deterministic report, flagged ``degraded`` so the portal shows enrichment did not
    complete (CLAUDE.md §2). With no provider (or the no-LLM tier) the deterministic report is the
    product, unflagged.
    """
    emit_fn = emit if callable(emit) else (lambda action, detail: None)
    deterministic = build_report(case)
    if provider is None:
        return deterministic
    if getattr(provider, "data_destination", DataDestination.none) == DataDestination.none:
        return deterministic
    enriched = provider.write_report(case, report=deterministic)
    if enriched is None:
        emit_fn("report_degraded", {"case_id": str(case.id)})
        return deterministic.model_copy(update={"degraded": True})
    return enriched


def _first_not_none[T](*values: T | None) -> T | None:
    for value in values:
        if value is not None:
            return value
    return None


def _affected_entities(case: Case) -> list[str]:
    investigation = case.investigation
    if investigation and investigation.affected_entities:
        return list(investigation.affected_entities)
    if case.triage and case.triage.affected_entities:
        return list(case.triage.affected_entities)
    return [entity.value for entity in case.entities]


def _merge_techniques(case: Case) -> list[AttackTechnique]:
    sources: list[list[AttackTechnique]] = [case.attack_techniques]
    if case.investigation:
        sources.append(case.investigation.attack_techniques)
    if case.triage:
        sources.append(case.triage.attack_techniques)
    seen: set[str] = set()
    out: list[AttackTechnique] = []
    for group in sources:
        for technique in group:
            if technique.technique_id not in seen:
                seen.add(technique.technique_id)
                # Backfill the canonical MITRE name when missing (deterministic/no-LLM tier) so a
                # technique is always NAMED, not just coded — factual labelling, never a new fact.
                if not technique.technique_name:
                    name = technique_name(technique.technique_id)
                    if name:
                        technique = technique.model_copy(update={"technique_name": name})
                out.append(technique)
    return out


def _evidence(case: Case) -> list[EvidenceItem]:
    """Evidence from the investigation when present; otherwise synthesised pivot references.

    With no investigation the report still cites where every fact comes from — source findings and
    raw indicators — so a client analyst can verify it in their own tool (CLAUDE.md §10).
    """
    if case.investigation and case.investigation.evidence_chain:
        return list(case.investigation.evidence_chain)
    evidence: list[EvidenceItem] = []
    for index, ref in enumerate(case.source_refs, start=1):
        product = f"/{ref.source_product}" if ref.source_product else ""
        evidence.append(
            EvidenceItem(
                ref=f"S{index}",
                tool="source_alert",
                source_ref=f"{ref.source}:{ref.source_alert_id}",
                summary=f"Source finding {ref.source_alert_id} from {ref.source}{product}",
            )
        )
    for index, indicator in enumerate(case.indicators, start=1):
        evidence.append(
            EvidenceItem(
                ref=f"I{index}",
                tool="indicator",
                source_ref=f"{indicator.type.value}:{indicator.value}",
                summary=f"{indicator.type.value} indicator {indicator.value}",
            )
        )
    return evidence


def _timeline(case: Case, evidence: list[EvidenceItem]) -> list[InvestigationTimelineEvent]:
    if case.investigation and case.investigation.timeline:
        return list(case.investigation.timeline)
    # No investigation — synthesise a minimal, grounded timeline from the correlated source alerts.
    source_ref_to_evidence = {
        item.source_ref: item.ref for item in evidence if item.tool == "source_alert"
    }
    timeline: list[InvestigationTimelineEvent] = []
    for ref in case.source_refs:
        key = f"{ref.source}:{ref.source_alert_id}"
        timeline.append(
            InvestigationTimelineEvent(
                timestamp=case.created_at,
                what=f"Alert {ref.source_alert_id} ingested from {ref.source}",
                source_id=ref.source_alert_id,
                evidence_ref=source_ref_to_evidence.get(key),
            )
        )
    return timeline


def _recommended_actions(case: Case) -> list[RecommendedAction]:
    if case.recommended_actions:
        return list(case.recommended_actions)
    if case.triage and case.triage.recommended_next_steps:
        return [
            RecommendedAction(action=step, requires_approval=True)
            for step in case.triage.recommended_next_steps
        ]
    return []


def _as_sentence(text: str) -> str:
    text = text.strip()
    if text and text[-1] not in ".!?":
        text += "."
    return text


def _pct(confidence: float | None) -> str | None:
    return f"{round(confidence * 100)}%" if confidence is not None else None


def _executive_summary(
    case: Case,
    severity,
    priority,
    confidence: float | None,
    blast_radius: str | None,
    affected_entities: list[str],
) -> str:
    sev = severity.value if severity else "unknown-severity"
    pri = priority.value if priority else "unprioritised"
    conf = f" at {_pct(confidence)} confidence" if confidence is not None else ""
    parts = [
        _as_sentence(case.title),
        f"Triage classified this case as {sev} severity / {pri} priority{conf}.",
    ]
    is_tp = case.triage.is_true_positive if case.triage else None
    if is_tp is True:
        parts.append("Current assessment: likely a true positive warranting response.")
    elif is_tp is False:
        parts.append("Current assessment: likely a false positive.")
    else:
        parts.append(
            "True/false-positive determination is unconfirmed and awaiting analyst review."
        )
    if blast_radius:
        parts.append(f"Estimated blast radius: {_as_sentence(blast_radius)}")
    if affected_entities:
        shown = ", ".join(affected_entities[:5])
        more = f" (+{len(affected_entities) - 5} more)" if len(affected_entities) > 5 else ""
        parts.append(f"Entities implicated: {shown}{more}.")
    return " ".join(parts)


def _technical_summary(
    case: Case,
    techniques: list[AttackTechnique],
    evidence: list[EvidenceItem],
    unresolved: list[str],
) -> str:
    n_alerts = len(case.alert_ids) or len(case.source_refs)
    sources = ", ".join(sorted({ref.source for ref in case.source_refs})) or "an unknown source"
    parts = [f"This case correlates {n_alerts} alert(s) from {sources}."]
    finding_ids = [ref.source_alert_id for ref in case.source_refs]
    if finding_ids:
        shown = ", ".join(finding_ids[:10])
        parts.append(f"Source finding IDs (pivot back to the origin tool): {shown}.")
    investigation = case.investigation
    if investigation and investigation.root_cause_hypothesis:
        parts.append(f"Root-cause hypothesis: {_as_sentence(investigation.root_cause_hypothesis)}")
        if investigation.scope:
            parts.append(f"Scope: {_as_sentence(investigation.scope)}")
    else:
        parts.append(
            "No agentic investigation was attached; this is a triage-level assessment only."
        )
    if techniques:
        labelled = ", ".join(technique_label(t.technique_id, t.technique_name) for t in techniques)
        parts.append(f"Mapped MITRE ATT&CK techniques: {labelled}.")
    parts.append(f"{len(evidence)} evidence item(s) recorded.")
    if investigation and investigation.bounded:
        parts.append("The investigation hit a resource bound and returned a partial result.")
    if unresolved:
        parts.append(f"{len(unresolved)} open question(s) remain for analyst follow-up.")
    return " ".join(parts)
