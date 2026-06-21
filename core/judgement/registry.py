"""Per-tenant judgement provider resolution + data-residency enforcement (CLAUDE.md §5, §7).

The pipeline never imports a concrete provider; it asks :func:`resolve_provider` for a tenant's
provider. An unconfigured tenant defaults to ``none`` (NullProvider) — safe by default. Before a
provider is returned, its ``data_destination`` is checked against the tenant's allowed set; a
mismatch is audited and degraded to NullProvider so no data leaves to a disallowed destination.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field

from core.config import get_settings
from core.judgement.base import DataDestination, JudgementProvider
from core.judgement.claude import ClaudeProvider
from core.judgement.null import NullProvider

logger = logging.getLogger(__name__)

EventSink = Callable[[str, dict], None]


@dataclass(frozen=True)
class TenantProviderConfig:
    tenant_id: str
    provider: str = (
        "none"  # ACTIVE provider the pipeline uses now (== ai_provider when on, else none)
    )
    ai_provider: str = "none"  # operator-configured AI identity; the residency source-of-truth
    allowed_destinations: frozenset[DataDestination] = field(
        default_factory=lambda: frozenset({DataDestination.none})
    )
    timeout_seconds: float = 20.0


def _build_none() -> JudgementProvider:
    return NullProvider()


def _build_claude() -> JudgementProvider:
    settings = get_settings()
    api_key = settings.anthropic_api_key.get_secret_value() if settings.anthropic_api_key else None
    return ClaudeProvider(api_key=api_key, model=settings.anthropic_model)


def _build_azure_openai() -> JudgementProvider:
    from core.judgement.providers import AzureOpenAIProvider

    return AzureOpenAIProvider()


def _build_security_copilot() -> JudgementProvider:
    from core.judgement.providers import SecurityCopilotProvider

    return SecurityCopilotProvider()


def _build_self_hosted() -> JudgementProvider:
    from core.judgement.providers import SelfHostedProvider

    return SelfHostedProvider()


_BUILDERS: dict[str, Callable[[], JudgementProvider]] = {
    "none": _build_none,
    "claude": _build_claude,
    "azure_openai": _build_azure_openai,
    "security_copilot": _build_security_copilot,
    "self_hosted": _build_self_hosted,
}

# The data destination each provider implies — the basis for the residency a tenant inherits when
# an operator selects it (CLAUDE.md §7). Kept here so the registry is the single source of truth.
_PROVIDER_DESTINATIONS: dict[str, DataDestination] = {
    "none": DataDestination.none,
    "claude": DataDestination.anthropic_api,
    "azure_openai": DataDestination.azure_tenant,
    "security_copilot": DataDestination.microsoft_copilot,
    "self_hosted": DataDestination.self_hosted,
}


def known_providers() -> list[str]:
    """The providers an operator may select (the admin API validates against this)."""
    return sorted(_BUILDERS)


def destination_for(provider: str) -> DataDestination:
    """The data destination a provider sends to (defaults to ``none`` for unknown providers)."""
    return _PROVIDER_DESTINATIONS.get(provider, DataDestination.none)


def load_tenant_config(tenant_id: str) -> TenantProviderConfig:
    """Read a tenant's provider config from the DB, defaulting to ``none`` if unset."""
    from db.repository import get_provider_config

    row = get_provider_config(tenant_id)
    if row is None:
        return TenantProviderConfig(tenant_id=tenant_id)
    destinations = frozenset(
        DataDestination(value) for value in (row.get("allowed_destinations") or ["none"])
    )
    return TenantProviderConfig(
        tenant_id=tenant_id,
        provider=row.get("provider") or "none",
        ai_provider=row.get("ai_provider") or "none",
        allowed_destinations=destinations,
        timeout_seconds=row.get("timeout_seconds") or 20.0,
    )


def resolve_provider(
    tenant_id: str,
    *,
    config: TenantProviderConfig | None = None,
    audit: EventSink | None = None,
) -> JudgementProvider:
    """Return the tenant's judgement provider, enforcing data residency. Defaults to none."""
    config = config or load_tenant_config(tenant_id)
    provider = _BUILDERS.get(config.provider, _build_none)()
    if provider.data_destination not in config.allowed_destinations:
        logger.error(
            "residency violation for %s: provider %s -> %s not in allowed %s; degrading to none",
            tenant_id,
            provider.name,
            provider.data_destination.value,
            sorted(d.value for d in config.allowed_destinations),
        )
        if audit is not None:
            audit(
                "residency_blocked",
                {
                    "provider": provider.name,
                    "destination": provider.data_destination.value,
                    "allowed": sorted(d.value for d in config.allowed_destinations),
                },
            )
        return NullProvider()
    return provider
