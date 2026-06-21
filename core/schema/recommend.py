"""Canonical posture-recommendation model (DASHBOARD-S3).

The governing rule is **evidence-or-nothing**: OwlSOC recommends only what its own observed data
evidences, and every recommendation cites the specific finding (cases/assets/counts, with pivot IDs)
that motivated it. That rule is enforced in the *shape* — a :class:`Recommendation` with no evidence
cannot be constructed (a model validator rejects it), so an ungrounded recommendation is impossible
by design, not just by convention.

Recommendations are **advice, not guarantees**, and **read-only**: nothing here executes (acting
stays the Phase 8 human-gated / Phase 9 autonomy path). Each carries freshness (data as-of) and a
lifecycle status the client can advance (acknowledge / resolve).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator

from .common import utcnow
from .enums import Priority


class RecommendationKind:
    """Stable ids for the evidenced weaknesses OwlSOC can detect (data, not an enum, so adding a
    detector needs no schema change). Each maps to a detector in ``core/recommend``."""

    exposed_asset = "exposed_asset"  # an internet-facing asset that has generated cases
    noisy_source = "noisy_source"  # a rule/source producing many low-value (confirmed-FP) alerts
    unprotected_identity = "unprotected_identity"  # recurring sign-in/auth gaps on accounts
    recurring_entity = "recurring_entity"  # one entity recurring across many cases
    coverage_gap = "coverage_gap"  # a connector not delivering data (monitoring blind spot)


class RecommendationStatus:
    open = "open"
    acknowledged = "acknowledged"
    resolved = "resolved"


class RecommendationSource:
    deterministic = "deterministic"  # templated from the evidence (no LLM)
    llm_enriched = "llm_enriched"  # wording refined by the provider; evidence unchanged


class EvidenceRef(BaseModel):
    """One citation behind a recommendation — the specific observed thing that motivated it.

    ``ref_type``/``ref_id`` let the portal deep-link (a case page, an asset page); ``pivot`` is the
    raw id an analyst uses to verify in the origin tool (a source finding id, ``source:asset_id``).
    """

    ref_type: str  # "case" | "asset" | "source" | "metric"
    ref_id: str | None = None  # the case/asset UUID (for deep-linking), when applicable
    label: str  # human label, e.g. the case title or asset name
    pivot: str | None = None  # raw pivot id (source_alert_id, source:source_asset_id), if any
    detail: str | None = None


class Recommendation(BaseModel):
    """An evidence-grounded, prioritised posture recommendation for one tenant.

    Invariant: ``evidence`` is non-empty. A recommendation with no citable evidence is rejected at
    construction — the engine must emit nothing rather than pad with generic advice (DASHBOARD-S3).
    """

    id: UUID = Field(default_factory=uuid4)
    tenant_id: str
    kind: str  # one of RecommendationKind.*
    dedup_key: str  # stable per (tenant, finding) so regeneration updates rather than duplicates

    title: str
    why_it_matters: str
    recommended_action: str

    priority: Priority  # derived from evidenced impact x exposure (not a vibe)
    risk_score: float  # the transparent ranking number
    ranking_rationale: str  # which evidence drove the priority — explainable, like triage scoring

    evidence: list[EvidenceRef] = Field(default_factory=list)

    source: str = RecommendationSource.deterministic  # phrasing provenance
    status: str = RecommendationStatus.open
    data_as_of: datetime = Field(default_factory=utcnow)  # freshness — "based on data as of"
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    @model_validator(mode="after")
    def _require_evidence(self) -> Recommendation:
        if not self.evidence:
            raise ValueError(
                "a recommendation must cite at least one piece of observed evidence "
                "(evidence-or-nothing — generic advice is forbidden, DASHBOARD-S3)"
            )
        return self
