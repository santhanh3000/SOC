"""Shared value objects and helpers for the canonical models."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from .enums import EntityType, IndicatorType


def utcnow() -> datetime:
    """Timezone-aware UTC now — the default timestamp for ingested records."""
    return datetime.now(UTC)


class Entity(BaseModel):
    """An asset, identity, or other actor referenced by an alert (CLAUDE.md §6)."""

    type: EntityType
    value: str
    name: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)


class Indicator(BaseModel):
    """An indicator of compromise (IOC) with a type and value."""

    type: IndicatorType
    value: str
    attributes: dict[str, Any] = Field(default_factory=dict)


class AttackTechnique(BaseModel):
    """A MITRE ATT&CK technique mapping, populated during triage/investigation."""

    technique_id: str  # e.g. "T1059.001"
    technique_name: str | None = None
    tactic: str | None = None
