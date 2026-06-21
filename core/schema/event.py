"""Lightweight canonical Event for baselining, plus deviation outputs (Phase 3).

Events are supporting telemetry (sign-ins, resource access) used to learn per-tenant "normal".
They are processed into profile features and discarded — never persisted in bulk (cost + privacy,
CLAUDE.md §7). Deviation outputs are structured (§10) so they can feed scoring and, later,
investigation context.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from .enums import EntityType


class Event(BaseModel):
    """A single supporting telemetry event about one entity (the actor we baseline)."""

    tenant_id: str
    source: str
    event_type: str  # e.g. "signin", "resource_access"
    occurred_at: datetime
    actor_type: EntityType
    actor: str
    country: str | None = None
    asn: str | None = None
    ip: str | None = None
    service: str | None = None


class DeviationSignal(BaseModel):
    """One feature's contribution to a deviation assessment — fully explainable."""

    feature: str  # country | asn | ip | hour | service | baseline
    observed: str
    abnormal: bool
    reason: str


class DeviationResult(BaseModel):
    """How abnormal an entity's new activity is vs its baseline. Structured, not opaque (§10)."""

    entity_type: EntityType
    entity: str
    score: float  # 0..1 raw abnormality
    confidence: float  # 0..1 from baseline maturity (cold-start gating)
    weighted_score: float  # score * confidence — what feeds the deterministic score
    breakdown: list[DeviationSignal] = Field(default_factory=list)

    def summary(self) -> str:
        abnormal = [f"{s.feature}={s.observed}" for s in self.breakdown if s.abnormal]
        return "; ".join(abnormal) if abnormal else "within baseline"
