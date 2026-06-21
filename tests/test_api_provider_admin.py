"""Per-tenant judgement-provider admin (Phase 6, CLAUDE.md §2, §7).

Operator-only. Setting a provider updates the tenant's allowed residency, drives
``resolve_provider`` with no redeploy, and is audited (old -> new). Clients are forbidden.
"""

from __future__ import annotations

import pytest

from core.judgement.registry import resolve_provider
from db.repository import fetch_audit

pytestmark = pytest.mark.db


def test_default_provider_is_none(api_client, db, seed_tenants, auth_headers):
    response = api_client.get(
        "/v1/tenants/tenant-a/provider", headers=auth_headers(role="operator")
    )
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "none"
    assert body["data_destination"] == "none"
    assert body["allowed_destinations"] == ["none"]


def test_operator_sets_provider_updates_residency_and_resolution(
    api_client, db, seed_tenants, auth_headers
):
    headers = auth_headers(role="operator", subject="op-1")
    response = api_client.put(
        "/v1/tenants/tenant-a/provider", json={"provider": "claude"}, headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "claude"
    assert body["data_destination"] == "anthropic_api"
    # Residency now permits the Anthropic destination (plus always-safe local 'none').
    assert set(body["allowed_destinations"]) == {"none", "anthropic_api"}

    # The registry reflects the change with no redeploy: resolve_provider now returns Claude.
    assert resolve_provider("tenant-a").name == "claude"

    # And the change is audited (who/old->new).
    changes = [r for r in fetch_audit("tenant-a") if r["action"] == "provider_config_changed"]
    assert changes
    assert changes[0]["detail"]["old_provider"] == "none"
    assert changes[0]["detail"]["new_provider"] == "claude"
    assert changes[0]["actor"] == "operator:op-1"


def test_setting_back_to_none_tightens_residency(api_client, db, seed_tenants, auth_headers):
    headers = auth_headers(role="operator")
    api_client.put("/v1/tenants/tenant-a/provider", json={"provider": "claude"}, headers=headers)
    api_client.put("/v1/tenants/tenant-a/provider", json={"provider": "none"}, headers=headers)
    # Back to the standalone tier: no external destination allowed, resolver returns NullProvider.
    assert resolve_provider("tenant-a").name == "none"


def test_unknown_provider_rejected(api_client, db, seed_tenants, auth_headers):
    response = api_client.put(
        "/v1/tenants/tenant-a/provider",
        json={"provider": "skynet"},
        headers=auth_headers(role="operator"),
    )
    assert response.status_code == 400


def test_provider_admin_is_operator_only(api_client, db, seed_tenants, auth_headers):
    client_headers = auth_headers(role="client", tenant_id="tenant-a")
    assert (
        api_client.get("/v1/tenants/tenant-a/provider", headers=client_headers).status_code == 403
    )
    assert (
        api_client.put(
            "/v1/tenants/tenant-a/provider", json={"provider": "claude"}, headers=client_headers
        ).status_code
        == 403
    )


def test_set_provider_unknown_tenant_404(api_client, db, seed_tenants, auth_headers):
    response = api_client.put(
        "/v1/tenants/ghost/provider",
        json={"provider": "claude"},
        headers=auth_headers(role="operator"),
    )
    assert response.status_code == 404
