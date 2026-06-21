"""The JudgementProvider interface, provider metadata, and typed failures.

Phase 2b promotes the Phase 2a stub into a real, per-tenant, fault-tolerant seam. The pipeline
depends only on this interface; concrete providers live in sibling modules and are wrapped by the
resilience layer so a provider problem can never drop, delay, or suppress an alert (CLAUDE.md §2).
No AI SDK is imported here.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol, runtime_checkable

from core.schema import Case, Investigation, Recommendation, Report, TriageVerdict


class DataDestination(StrEnum):
    """Where a provider sends data — the basis for residency enforcement (CLAUDE.md §7)."""

    none = "none"  # nothing leaves the deterministic engine
    anthropic_api = "anthropic_api"
    azure_tenant = "azure_tenant"  # the client's OWN Azure tenant (Azure OpenAI)
    microsoft_copilot = "microsoft_copilot"  # Microsoft Security Copilot
    self_hosted = "self_hosted"  # open-weights model on our/your infra — no third-party egress
    email_relay = "email_relay"  # outbound email to a third-party SMTP/transactional relay


class ProviderError(RuntimeError):
    """Base class for provider failures the resilience layer degrades on."""


class ProviderUnavailable(ProviderError):
    """The provider could not be reached or is not configured."""


class ProviderTimeout(ProviderError):
    """The provider did not respond within the allotted time."""


class ProviderInvalidOutput(ProviderError):
    """The provider returned output that failed schema validation."""


class ResidencyViolation(ProviderError):
    """A provider's data destination is not permitted for the tenant."""


@runtime_checkable
class JudgementProvider(Protocol):
    """Optional AI judgement over the deterministic Axis-1 result (CLAUDE.md §2)."""

    name: str
    data_destination: DataDestination

    def triage_enrich(self, case: Case) -> TriageVerdict:
        """Confirm/adjust the case's triage verdict. May raise a ProviderError."""
        ...

    def investigate(self, case: Case, *, toolbox=None, bounds=None) -> Investigation | None:
        """Run a tenant-scoped agentic investigation (Phase 4). None = not investigated."""
        ...

    def write_report(self, case: Case, *, report: Report | None = None) -> Report | None:
        """Refine the narrative of an already-built deterministic ``report`` (Phase 5).

        Returns the enriched report, or None to signal "not enriched" so the caller keeps the
        deterministic report. The resilience layer degrades to None on any failure.
        """
        ...

    def refine_recommendations(
        self, recommendations: list[Recommendation]
    ) -> list[Recommendation] | None:
        """Refine ONLY the wording of already-evidenced recommendations (DASHBOARD-S3).

        May rewrite title/why/action prose; never invents recommendations, evidence, counts, or
        priorities. Returns the refined list, or None to keep the deterministic wording. The
        resilience layer degrades to None on any failure.
        """
        ...
