"""Per-tenant behavioural profiles ("normal") — compact and explainable, no ML (CLAUDE.md §2).

A profile is a set of weighted seen-sets / histograms for one entity's features. Weights are
plain floats (counts, decayed over time), so a profile is trivially inspectable.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from core.schema import EntityType

# Event weight at which a profile is treated as fully mature (confidence 1.0). Below it,
# deviations are down-weighted so a new tenant is not flagged for everything (cold-start).
MATURE_EVENTS = 10.0


class EntityProfile(BaseModel):
    """What is normal for one entity in one tenant. Feature maps are value -> decayed weight."""

    tenant_id: str
    entity_type: EntityType
    entity: str
    event_count: float = 0.0
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    countries: dict[str, float] = Field(default_factory=dict)
    asns: dict[str, float] = Field(default_factory=dict)
    ips: dict[str, float] = Field(default_factory=dict)
    hours: dict[str, float] = Field(default_factory=dict)  # "0".."23"
    services: dict[str, float] = Field(default_factory=dict)

    def maturity(self) -> float:
        """0..1 confidence in this baseline, from how much has been observed."""
        return min(1.0, self.event_count / MATURE_EVENTS)


def profile_key(tenant_id: str, entity_type: EntityType, entity: str) -> tuple[str, str, str]:
    return (tenant_id, entity_type.value, entity)
