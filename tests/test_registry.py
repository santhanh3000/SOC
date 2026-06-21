from __future__ import annotations

from core.judgement import ClaudeProvider, DataDestination, NullProvider
from core.judgement.registry import TenantProviderConfig, resolve_provider


def test_unconfigured_tenant_defaults_to_null():
    provider = resolve_provider("t1", config=TenantProviderConfig(tenant_id="t1"))
    assert isinstance(provider, NullProvider)


def test_claude_resolves_when_destination_allowed():
    config = TenantProviderConfig(
        tenant_id="t1",
        provider="claude",
        allowed_destinations=frozenset({DataDestination.none, DataDestination.anthropic_api}),
    )
    assert isinstance(resolve_provider("t1", config=config), ClaudeProvider)


def test_residency_violation_blocks_and_audits():
    events: list[tuple[str, dict]] = []
    config = TenantProviderConfig(
        tenant_id="t1",
        provider="claude",  # wants anthropic_api...
        allowed_destinations=frozenset({DataDestination.none}),  # ...but only none is allowed
    )
    provider = resolve_provider("t1", config=config, audit=lambda a, d: events.append((a, d)))
    assert isinstance(provider, NullProvider)  # blocked -> safe fallback, no data leaves
    assert any(action == "residency_blocked" for action, _ in events)
