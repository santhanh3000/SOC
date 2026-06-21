"""The canonical Alert: every source normalizes into this one shape (CLAUDE.md §6)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from .common import AttackTechnique, Entity, Indicator, utcnow
from .enums import AlertStatus, Severity


class Alert(BaseModel):
    """A single normalized alert from any source.

    Pivot data is preserved so a client analyst can jump straight back into their own tool to
    verify or dig deeper (CLAUDE.md §10): ``source``, ``source_alert_id``, and — where the
    source exposes it — ``source_query``. ``raw`` retains the original payload as evidence.
    """

    id: UUID = Field(default_factory=uuid4)
    tenant_id: str

    # Pivot data back to the origin tool.
    source: str  # e.g. "azure_sentinel", "aws_security_hub"
    source_alert_id: str
    source_query: str | None = None  # originating detection query, when the source exposes it
    source_product: str | None = None  # detector/product that fired (e.g. GuardDuty)

    title: str
    description: str | None = None
    severity: Severity
    status: AlertStatus = AlertStatus.new

    created_at: datetime | None = None  # when the alert was created at the source
    received_at: datetime = Field(default_factory=utcnow)  # when we ingested it

    entities: list[Entity] = Field(default_factory=list)
    indicators: list[Indicator] = Field(default_factory=list)
    attack_techniques: list[AttackTechnique] = Field(default_factory=list)

    raw: dict[str, Any] = Field(default_factory=dict)  # original payload, retained for evidence
