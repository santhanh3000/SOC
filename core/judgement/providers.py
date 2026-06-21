"""Additional judgement providers behind the Phase 2b seam (Phase 8, CLAUDE.md §2, §7).

These slot in behind the existing ``JudgementProvider`` interface with **no pipeline changes** — the
per-tenant toggle (Phase 6) now has real targets. Each declares its own ``data_destination`` so the
registry's residency check binds a tenant to exactly one place its data may go (a Microsoft-only
tenant can never reach Anthropic, a no-egress tenant can never reach any cloud, etc.).

They reuse ClaudeProvider's grounded, injection-safe parsing and structured output, and inherit the
2b resilience wrapper (timeout / retry / circuit-breaker / degrade-to-Null) unchanged. Only the
identity (``name`` / ``data_destination``) and the live network call differ; the live calls are
documented sketches that are never exercised in tests (the injectable ``complete`` / ``agent_step``
seams are used instead).
"""

from __future__ import annotations

from core.judgement.base import DataDestination, ProviderUnavailable
from core.judgement.claude import ClaudeProvider


class AzureOpenAIProvider(ClaudeProvider):
    """A model hosted in the client's OWN Azure tenant. For Microsoft-aligned clients."""

    name = "azure_openai"
    data_destination = DataDestination.azure_tenant

    def _call_anthropic(self, system: str, user: str) -> str:  # pragma: no cover - live path
        raise ProviderUnavailable("Azure OpenAI live path is not enabled in this build")

    def _anthropic_agent_step(self, case_block, tool_specs, history):  # pragma: no cover
        raise ProviderUnavailable("Azure OpenAI live path is not enabled in this build")


class SecurityCopilotProvider(ClaudeProvider):
    """Microsoft Security Copilot. For Microsoft-locked clients (data stays in Microsoft)."""

    name = "security_copilot"
    data_destination = DataDestination.microsoft_copilot

    def _call_anthropic(self, system: str, user: str) -> str:  # pragma: no cover - live path
        raise ProviderUnavailable("Security Copilot live path is not enabled in this build")

    def _anthropic_agent_step(self, case_block, tool_specs, history):  # pragma: no cover
        raise ProviderUnavailable("Security Copilot live path is not enabled in this build")


class SelfHostedProvider(ClaudeProvider):
    """An open-weights model on our/your own infra — maximum independence, no third-party egress."""

    name = "self_hosted"
    data_destination = DataDestination.self_hosted

    def _call_anthropic(self, system: str, user: str) -> str:  # pragma: no cover - live path
        raise ProviderUnavailable("self-hosted live path is not enabled in this build")

    def _anthropic_agent_step(self, case_block, tool_specs, history):  # pragma: no cover
        raise ProviderUnavailable("self-hosted live path is not enabled in this build")
