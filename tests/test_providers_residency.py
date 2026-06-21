"""Additional providers honour their tenant's residency binding + inherit 2b resilience (Phase 8).

No DB, no network. Each provider declares a distinct ``data_destination``; the registry's residency
check binds a tenant to exactly one place its data may go (a Microsoft-only tenant can never reach
Anthropic, etc.). A wrong-destination provider degrades to the deterministic NullProvider.
"""

from __future__ import annotations

import pytest

from core.judgement import ResilienceConfig, ResilientProvider
from core.judgement.base import DataDestination, ProviderUnavailable
from core.judgement.providers import (
    AzureOpenAIProvider,
    SecurityCopilotProvider,
    SelfHostedProvider,
)
from core.judgement.registry import (
    TenantProviderConfig,
    destination_for,
    known_providers,
    resolve_provider,
)
from core.schema import Case, Priority, Severity, TriageVerdict


@pytest.mark.parametrize(
    "provider_name,destination,cls",
    [
        ("azure_openai", DataDestination.azure_tenant, AzureOpenAIProvider),
        ("security_copilot", DataDestination.microsoft_copilot, SecurityCopilotProvider),
        ("self_hosted", DataDestination.self_hosted, SelfHostedProvider),
    ],
)
def test_provider_resolves_when_residency_matches(provider_name, destination, cls):
    config = TenantProviderConfig(
        tenant_id="t",
        provider=provider_name,
        allowed_destinations=frozenset({DataDestination.none, destination}),
    )
    provider = resolve_provider("t", config=config)
    assert isinstance(provider, cls)
    assert provider.data_destination is destination
    assert provider_name in known_providers()
    assert destination_for(provider_name) is destination


def test_microsoft_only_tenant_never_reaches_anthropic():
    # A Security-Copilot-only tenant: a Claude (anthropic) provider must be blocked and degraded.
    config = TenantProviderConfig(
        tenant_id="t",
        provider="claude",
        allowed_destinations=frozenset({DataDestination.none, DataDestination.microsoft_copilot}),
    )
    provider = resolve_provider("t", config=config)
    assert provider.name == "none"  # residency violation -> degraded to NullProvider


def test_self_hosted_tenant_blocks_external_destinations():
    config = TenantProviderConfig(
        tenant_id="t",
        provider="azure_openai",  # azure_tenant destination, not allowed here
        allowed_destinations=frozenset({DataDestination.none, DataDestination.self_hosted}),
    )
    assert resolve_provider("t", config=config).name == "none"


def test_new_provider_inherits_2b_resilience():
    def boom(system: str, user: str) -> str:
        raise ProviderUnavailable("provider down")

    case = Case(
        tenant_id="t",
        title="x",
        triage=TriageVerdict(severity=Severity.high, priority=Priority.p2, score=50, dedup_key="d"),
    )
    resilient = ResilientProvider(
        AzureOpenAIProvider(complete=boom),
        tenant_id="t",
        config=ResilienceConfig(timeout_seconds=0.0, backoff_base=0.0),
    )
    outcome = resilient.enrich(case)
    assert outcome.degraded is True  # degrades to the deterministic verdict, never drops the case
