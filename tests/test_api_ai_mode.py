"""Client-safe AI on/off + the HARD residency safeguard (DASHBOARD_FINISH §1, CLAUDE.md §7, §10).

A client may switch AI investigation on/off for their OWN tenant, but:
  * the client-facing payload exposes only an on/off boolean + a capability tier — NEVER a provider
    or model name;
  * switching on can ONLY restore the provider the OPERATOR configured (never defaulting to Claude,
    never letting the client choose/change/reset/reveal it);
  * a wrong data destination is impossible by construction — the active provider's destination is
    always inside the operator-set allowed set.

These tests prove all of the above against the real API + DB.
"""

from __future__ import annotations

import pytest

from core.judgement.base import DataDestination
from core.judgement.registry import load_tenant_config, resolve_provider
from db.repository import fetch_audit

pytestmark = pytest.mark.db

# Any of these appearing in a client-facing AI response would leak the provider/model identity.
_PROVIDER_LEAK_TOKENS = (
    "claude",
    "anthropic",
    "azure",
    "openai",
    "copilot",
    "microsoft",
    "self_hosted",
    "self-hosted",
    "sonnet",
    "gpt",
    "model",
    "provider",
)


def _assert_no_provider_leak(text: str) -> None:
    low = text.lower()
    leaked = [tok for tok in _PROVIDER_LEAK_TOKENS if tok in low]
    assert not leaked, f"client AI payload leaked provider/model identity: {leaked} in {text!r}"


def test_ai_mode_defaults_off_and_not_configurable(api_client, db, seed_tenants, auth_headers):
    # A tenant with no provider configured: AI is off, the standard tier, and not switchable on.
    resp = api_client.get(
        "/v1/tenants/tenant-a/ai", headers=auth_headers(role="client", tenant_id="tenant-a")
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body == {
        "tenant_id": "tenant-a",
        "enabled": False,
        "tier": "standard",
        "configurable": False,
    }
    _assert_no_provider_leak(resp.text)


def test_client_cannot_enable_when_operator_configured_nothing(
    api_client, db, seed_tenants, auth_headers
):
    # No operator-configured provider -> enabling is refused (never fabricates a destination).
    resp = api_client.put(
        "/v1/tenants/tenant-a/ai",
        json={"enabled": True},
        headers=auth_headers(role="client", tenant_id="tenant-a"),
    )
    assert resp.status_code == 409
    # Still off, still nothing configured.
    assert load_tenant_config("tenant-a").provider == "none"


def test_client_toggle_off_then_on_restores_operator_provider_never_claude(
    api_client, db, seed_tenants, auth_headers
):
    """The core safeguard: a NON-Claude operator provider, switched off then on by the CLIENT,
    restores the SAME provider — it must never reset to Claude or any other destination."""
    op = auth_headers(role="operator")
    # Operator configures a non-Claude provider (Azure OpenAI -> azure_tenant residency).
    api_client.put("/v1/tenants/tenant-a/provider", json={"provider": "azure_openai"}, headers=op)
    assert resolve_provider("tenant-a").data_destination is DataDestination.azure_tenant

    client = auth_headers(role="client", tenant_id="tenant-a")
    # Client switches AI OFF.
    off = api_client.put("/v1/tenants/tenant-a/ai", json={"enabled": False}, headers=client)
    assert off.status_code == 200
    assert off.json()["enabled"] is False
    assert load_tenant_config("tenant-a").provider == "none"  # active is off...
    assert load_tenant_config("tenant-a").ai_provider == "azure_openai"  # ...but identity preserved
    # Off means no data leaves anywhere.
    assert resolve_provider("tenant-a").data_destination is DataDestination.none

    # Client switches AI ON again.
    on = api_client.put("/v1/tenants/tenant-a/ai", json={"enabled": True}, headers=client)
    assert on.status_code == 200
    assert on.json()["enabled"] is True
    # The SAME operator provider is restored — NOT Claude, NOT anything else.
    restored = resolve_provider("tenant-a")
    assert restored.data_destination is DataDestination.azure_tenant
    assert restored.data_destination is not DataDestination.anthropic_api
    assert load_tenant_config("tenant-a").provider == "azure_openai"


def test_client_cannot_change_or_choose_provider_via_extra_fields(
    api_client, db, seed_tenants, auth_headers
):
    # Operator configures Azure. A client crafting a body with provider/model fields must NOT be
    # able to redirect the destination — the schema accepts only `enabled`; extra fields ignored.
    api_client.put(
        "/v1/tenants/tenant-a/provider",
        json={"provider": "azure_openai"},
        headers=auth_headers(role="operator"),
    )
    client = auth_headers(role="client", tenant_id="tenant-a")
    resp = api_client.put(
        "/v1/tenants/tenant-a/ai",
        json={
            "enabled": True,
            "provider": "claude",
            "ai_provider": "claude",
            "data_destination": "anthropic_api",
        },
        headers=client,
    )
    assert resp.status_code == 200
    # The destination is still Azure — the injected "claude" was ignored entirely.
    assert resolve_provider("tenant-a").data_destination is DataDestination.azure_tenant
    assert load_tenant_config("tenant-a").provider == "azure_openai"


def test_client_ai_payload_never_exposes_provider_or_model(
    api_client, db, seed_tenants, auth_headers
):
    # Even with AI ON behind a named provider, the client GET/PUT payloads carry no provider id.
    api_client.put(
        "/v1/tenants/tenant-a/provider",
        json={"provider": "azure_openai"},
        headers=auth_headers(role="operator"),
    )
    client = auth_headers(role="client", tenant_id="tenant-a")
    get_resp = api_client.get("/v1/tenants/tenant-a/ai", headers=client)
    assert get_resp.json()["enabled"] is True
    _assert_no_provider_leak(get_resp.text)
    put_resp = api_client.put("/v1/tenants/tenant-a/ai", json={"enabled": False}, headers=client)
    _assert_no_provider_leak(put_resp.text)


def test_client_cannot_read_or_toggle_another_tenant(api_client, db, seed_tenants, auth_headers):
    # Tenant isolation: a tenant-a client may not see or change tenant-b's AI mode.
    client_a = auth_headers(role="client", tenant_id="tenant-a")
    assert api_client.get("/v1/tenants/tenant-b/ai", headers=client_a).status_code == 403
    assert (
        api_client.put(
            "/v1/tenants/tenant-b/ai", json={"enabled": True}, headers=client_a
        ).status_code
        == 403
    )


def test_client_cannot_reach_operator_provider_admin(api_client, db, seed_tenants, auth_headers):
    # The provider IDENTITY surface stays operator-only — a client can never read which one runs.
    client = auth_headers(role="client", tenant_id="tenant-a")
    assert api_client.get("/v1/tenants/tenant-a/provider", headers=client).status_code == 403
    assert (
        api_client.put(
            "/v1/tenants/tenant-a/provider", json={"provider": "claude"}, headers=client
        ).status_code
        == 403
    )


def test_operator_can_drive_ai_mode_for_named_tenant(api_client, db, seed_tenants, auth_headers):
    op = auth_headers(role="operator")
    api_client.put("/v1/tenants/tenant-a/provider", json={"provider": "claude"}, headers=op)
    # Operator turns AI off for the named tenant, then back on — identity preserved throughout.
    assert (
        api_client.put("/v1/tenants/tenant-a/ai", json={"enabled": False}, headers=op).json()[
            "enabled"
        ]
        is False
    )
    assert resolve_provider("tenant-a").data_destination is DataDestination.none
    assert (
        api_client.put("/v1/tenants/tenant-a/ai", json={"enabled": True}, headers=op).json()[
            "enabled"
        ]
        is True
    )
    assert resolve_provider("tenant-a").data_destination is DataDestination.anthropic_api


def test_ai_mode_change_audited_without_provider_name(api_client, db, seed_tenants, auth_headers):
    api_client.put(
        "/v1/tenants/tenant-a/provider",
        json={"provider": "azure_openai"},
        headers=auth_headers(role="operator"),
    )
    client = auth_headers(role="client", tenant_id="tenant-a")
    api_client.put("/v1/tenants/tenant-a/ai", json={"enabled": False}, headers=client)
    changes = [r for r in fetch_audit("tenant-a") if r["action"] == "ai_mode_changed"]
    assert changes
    detail = changes[0]["detail"]
    assert detail["enabled"] is False and detail["tier"] == "standard"  # on/off + tier only
    assert "provider" not in detail and "ai_provider" not in detail  # never the identity
    _assert_no_provider_leak(str(detail))


def test_wrong_destination_impossible_after_enable(api_client, db, seed_tenants, auth_headers):
    # Whatever the configured identity, after a client enable the active provider's destination is
    # ALWAYS within the tenant's allowed set — never a destination the operator didn't allow.
    for provider, destination in (
        ("azure_openai", DataDestination.azure_tenant),
        ("security_copilot", DataDestination.microsoft_copilot),
        ("self_hosted", DataDestination.self_hosted),
        ("claude", DataDestination.anthropic_api),
    ):
        api_client.put(
            "/v1/tenants/tenant-a/provider",
            json={"provider": provider},
            headers=auth_headers(role="operator"),
        )
        client = auth_headers(role="client", tenant_id="tenant-a")
        api_client.put("/v1/tenants/tenant-a/ai", json={"enabled": True}, headers=client)
        config = load_tenant_config("tenant-a")
        resolved = resolve_provider("tenant-a", config=config)
        assert resolved.data_destination is destination
        assert resolved.data_destination in config.allowed_destinations
