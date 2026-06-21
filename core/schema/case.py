"""The canonical Case and its triage verdict — the structured output the portal consumes.

A Case groups correlated alerts and carries a TriageVerdict. In Phase 2 the verdict is produced
by deterministic rules (``verdict_source="deterministic"``); Phase 2c may enrich it via an LLM
(``verdict_source="llm_enriched"``). Everything here is typed, structured data (CLAUDE.md §10),
and pivot data — source alert/finding IDs and raw indicators — is carried onto the Case so the
portal can link straight back to the origin tool.

Timeline (Phase 3) and recommended_actions/report (Phase 4) remain forward-looking stubs.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from .common import AttackTechnique, Entity, Indicator, utcnow
from .enums import CaseStatus, Priority, ReportSource, Severity, VerdictSource


class ScoreContribution(BaseModel):
    """One rule's contribution to the deterministic triage score — fully explainable."""

    rule_id: str
    description: str
    points: float


class SourceRef(BaseModel):
    """Pivot reference back to a source alert/finding so the portal can link to the origin tool."""

    source: str
    source_alert_id: str
    source_product: str | None = None


class EvidenceCitation(BaseModel):
    """A material claim tied to specific case data — no claim is made without a basis (§7, §10)."""

    claim: str
    evidence: str  # an indicator value, source/finding ID, or entity already present in the case


class TriageVerdict(BaseModel):
    """The triage result for a case. Structured, not prose (CLAUDE.md §10).

    Deterministic verdicts populate severity/priority/score/breakdown/summary/next-steps. The
    LLM-enriched verdict (Phase 2c) additionally populates confidence, blast radius, affected
    entities, ATT&CK techniques, and evidence citations — every material claim grounded in case
    data, and ``is_true_positive`` left null when honestly uncertain.
    """

    verdict_source: VerdictSource = VerdictSource.deterministic
    severity: Severity
    priority: Priority
    score: float
    score_breakdown: list[ScoreContribution] = Field(default_factory=list)
    is_true_positive: bool | None = None

    # Enriched fields (Phase 2c). Empty/None for a deterministic verdict.
    confidence: float | None = None  # 0..1, calibrated
    confidence_rationale: str | None = None
    blast_radius: str | None = None
    affected_entities: list[str] = Field(default_factory=list)
    attack_techniques: list[AttackTechnique] = Field(default_factory=list)
    evidence_citations: list[EvidenceCitation] = Field(default_factory=list)

    summary: str = ""  # deterministic: templated one-liner; enriched: analyst paragraph
    recommended_next_steps: list[str] = Field(default_factory=list)
    dedup_key: str


class TimelineEvent(BaseModel):
    """One chronological event in an investigation. Populated by Phase 3.

    ``source_ref`` preserves pivot data (finding/alert/query id) so the portal can point a
    client analyst at the exact record in their own tool (CLAUDE.md §10).
    """

    timestamp: datetime
    description: str
    source_ref: str | None = None


class RecommendedAction(BaseModel):
    """A recommended response. Execution is gated by human approval (CLAUDE.md §7, Phase 7)."""

    action: str
    rationale: str | None = None
    requires_approval: bool = True


class EvidenceItem(BaseModel):
    """One piece of evidence actually retrieved by a tool — every claim must cite these (§7)."""

    ref: str  # stable id (e.g. "E1") referenced by timeline events / techniques
    tool: str
    source_ref: str | None = None  # tenant-scoped pivot back to the origin record
    summary: str


class InvestigationTimelineEvent(BaseModel):
    """One chronological step in the investigation, grounded in retrieved evidence."""

    timestamp: datetime | None = None
    entity: str | None = None
    what: str
    source_id: str | None = None  # pivot to the source record
    evidence_ref: str | None = None  # must point at an EvidenceItem.ref in the evidence_chain


class Investigation(BaseModel):
    """Structured investigation output (Phase 4): grounded in retrieved evidence (§7, §10)."""

    timeline: list[InvestigationTimelineEvent] = Field(default_factory=list)
    root_cause_hypothesis: str | None = None
    alternative_hypotheses: list[str] = Field(default_factory=list)
    scope: str | None = None
    blast_radius: str | None = None
    affected_entities: list[str] = Field(default_factory=list)
    attack_techniques: list[AttackTechnique] = Field(default_factory=list)
    evidence_chain: list[EvidenceItem] = Field(default_factory=list)
    confidence: float | None = None
    confidence_rationale: str | None = None
    unresolved_questions: list[str] = Field(default_factory=list)
    bounded: bool = False  # true if the agentic loop hit a bound and returned a partial result


class Report(BaseModel):
    """Analyst-grade report for a case — structured first, prose derived from it (CLAUDE.md §10).

    The report is always producible from case data alone (``report_source="deterministic"``).
    A provider may refine the *narrative* (executive/technical summaries, action rationales)
    via the resilient seam (``report_source="llm_enriched"``); it may never introduce a fact,
    entity, technique, or evidence item that the deterministic report did not already contain.
    Every factual field is copied from the case/investigation so the portal — and a client
    analyst pivoting back to Sentinel/AWS — sees the same grounded facts regardless of source.
    """

    case_id: UUID
    tenant_id: str
    version: int = 1  # monotonic per (tenant, case); set at persistence time
    generated_at: datetime = Field(default_factory=utcnow)
    report_source: ReportSource = ReportSource.deterministic
    # True if narrative enrichment was attempted but failed and we kept the deterministic text.
    degraded: bool = False

    # Narrative (the only thing a provider may rewrite). Always populated deterministically first.
    executive_summary: str = ""
    technical_summary: str = ""

    # Facts — copied from the case/investigation; never authored by the LLM.
    severity: Severity | None = None
    priority: Priority | None = None
    confidence: float | None = None
    confidence_rationale: str | None = None
    timeline: list[InvestigationTimelineEvent] = Field(default_factory=list)
    affected_entities: list[str] = Field(default_factory=list)
    blast_radius: str | None = None
    attack_techniques: list[AttackTechnique] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    recommended_actions: list[RecommendedAction] = Field(default_factory=list)
    unresolved_questions: list[str] = Field(default_factory=list)


class CaseFeedback(BaseModel):
    """The IT team's eventual true/false-positive verdict on a case (Phase 7 wires the loop).

    Stored so a later learning loop can compare it against what the engine/LLM predicted.
    """

    is_true_positive: bool | None = None
    note: str | None = None
    submitted_by: str | None = None
    submitted_at: datetime | None = None


class Case(BaseModel):
    """A correlated group of alerts and the triage built on top of them."""

    id: UUID = Field(default_factory=uuid4)
    tenant_id: str
    title: str
    status: CaseStatus = CaseStatus.open

    severity: Severity | None = None
    priority: Priority | None = None
    confidence: float | None = None  # 0..1 (reserved for AI-enriched verdicts)

    alert_ids: list[UUID] = Field(default_factory=list)  # member alerts
    # Pivot data carried from the alerts so the portal can link back to the origin tool (§10).
    source_refs: list[SourceRef] = Field(default_factory=list)
    entities: list[Entity] = Field(default_factory=list)
    indicators: list[Indicator] = Field(default_factory=list)
    attack_techniques: list[AttackTechnique] = Field(default_factory=list)

    triage: TriageVerdict | None = None  # final verdict (deterministic, or LLM-enriched in 2c)
    # The Axis-1 verdict, kept alongside the final one so the two can be compared and matched
    # against the IT team's eventual feedback (Phase 2c / later learning loop).
    deterministic_triage: TriageVerdict | None = None
    investigation: Investigation | None = None  # Phase 4 (agentic, read-only tools)
    report: Report | None = None  # Phase 5 (structured analyst report; latest version)
    feedback: CaseFeedback | None = None  # the IT team's TP/FP confirmation (Phase 7)
    # True if AI enrichment was attempted but failed and we fell back to the deterministic
    # verdict — surfaced to the IT team so degraded mode is visible (CLAUDE.md §2, Phase 2b).
    degraded: bool = False
    timeline: list[TimelineEvent] = Field(default_factory=list)  # Phase 3
    summary: str | None = None  # Phase 4
    recommended_actions: list[RecommendedAction] = Field(default_factory=list)  # Phase 4

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
