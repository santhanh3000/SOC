"""Canonical schema — the single source of truth for data shapes (CLAUDE.md §6)."""

from __future__ import annotations

from .alert import Alert
from .asset import Asset, AssetExposure
from .case import (
    Case,
    CaseFeedback,
    EvidenceCitation,
    EvidenceItem,
    Investigation,
    InvestigationTimelineEvent,
    RecommendedAction,
    Report,
    ScoreContribution,
    SourceRef,
    TimelineEvent,
    TriageVerdict,
)
from .common import AttackTechnique, Entity, Indicator, utcnow
from .enums import (
    AlertStatus,
    AssetType,
    CaseStatus,
    EntityType,
    ExposureSource,
    IndicatorType,
    InternetFacing,
    Priority,
    ReportSource,
    Severity,
    VerdictSource,
)
from .event import DeviationResult, DeviationSignal, Event
from .recommend import (
    EvidenceRef,
    Recommendation,
    RecommendationKind,
    RecommendationSource,
    RecommendationStatus,
)

__all__ = [
    "Alert",
    "AlertStatus",
    "Asset",
    "AssetExposure",
    "AssetType",
    "AttackTechnique",
    "Case",
    "CaseFeedback",
    "CaseStatus",
    "DeviationResult",
    "DeviationSignal",
    "Entity",
    "EntityType",
    "Event",
    "EvidenceCitation",
    "EvidenceItem",
    "EvidenceRef",
    "ExposureSource",
    "Indicator",
    "IndicatorType",
    "InternetFacing",
    "Investigation",
    "InvestigationTimelineEvent",
    "Priority",
    "Recommendation",
    "RecommendationKind",
    "RecommendationSource",
    "RecommendationStatus",
    "Report",
    "ReportSource",
    "RecommendedAction",
    "ScoreContribution",
    "Severity",
    "SourceRef",
    "TimelineEvent",
    "TriageVerdict",
    "VerdictSource",
    "utcnow",
]
