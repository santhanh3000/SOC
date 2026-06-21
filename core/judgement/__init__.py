"""Judgement providers: the optional, resilient AI layer over the deterministic core.

``import core.judgement`` stays free of DB imports; the per-tenant registry (which reads config
from the database) is imported directly from ``core.judgement.registry`` where needed.
"""

from __future__ import annotations

from .base import (
    DataDestination,
    JudgementProvider,
    ProviderError,
    ProviderInvalidOutput,
    ProviderTimeout,
    ProviderUnavailable,
    ResidencyViolation,
)
from .claude import ClaudeProvider
from .null import NullProvider
from .resilient import CircuitBreaker, EnrichmentOutcome, ResilienceConfig, ResilientProvider

__all__ = [
    "CircuitBreaker",
    "ClaudeProvider",
    "DataDestination",
    "EnrichmentOutcome",
    "JudgementProvider",
    "NullProvider",
    "ProviderError",
    "ProviderInvalidOutput",
    "ProviderTimeout",
    "ProviderUnavailable",
    "ResidencyViolation",
    "ResilienceConfig",
    "ResilientProvider",
]
