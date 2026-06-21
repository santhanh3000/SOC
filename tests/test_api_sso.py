"""Enterprise SSO config + the SSO sign-in identity path (DEOWL_REVIEW §4).

OwlSOC wraps Supabase Auth — no custom SSO exists to test against a live IdP. What IS testable
(and what matters) is proven with no external calls:
  * the per-tenant SSO policy is operator-managed, validated, and operator-only;
  * the pre-auth discovery endpoint leaks no tenant identity;
  * an SSO-issued identity (a JWT carrying role + tenant_id, exactly what Supabase issues after an
    IdP login) resolves through the EXISTING authz layer to the right tenant, and STILL cannot reach
    another tenant — isolation holds unchanged under the new sign-in path.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.db


def test_operator_sets_and_reads_sso_config(api_client, db, seed_tenants, auth_headers):
    op = auth_headers(role="operator")
    resp = api_client.put(
        "/v1/tenants/tenant-a/sso",
        json={
            "sso_required": True,
            "provider": "entra",
            "idp_domain": "acme.com",
            "sso_satisfies_mfa": True,
        },
        headers=op,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["provider"] == "entra" and body["sso_required"] is True
    assert body["idp_domain"] == "acme.com"
    # round-trips on read
    got = api_client.get("/v1/tenants/tenant-a/sso", headers=op).json()
    assert got == body


def test_sso_provider_and_domain_are_validated(api_client, db, seed_tenants, auth_headers):
    op = auth_headers(role="operator")
    # unknown provider rejected
    assert (
        api_client.put(
            "/v1/tenants/tenant-a/sso", json={"provider": "okta-custom"}, headers=op
        ).status_code
        == 400
    )
    # a real provider requires a valid domain
    assert (
        api_client.put(
            "/v1/tenants/tenant-a/sso",
            json={"provider": "google", "idp_domain": "not a domain"},
            headers=op,
        ).status_code
        == 400
    )


def test_a_domain_cannot_map_to_two_tenants(api_client, db, seed_tenants, auth_headers):
    op = auth_headers(role="operator")
    api_client.put(
        "/v1/tenants/tenant-a/sso",
        json={"provider": "entra", "idp_domain": "shared.com"},
        headers=op,
    )
    conflict = api_client.put(
        "/v1/tenants/tenant-b/sso",
        json={"provider": "entra", "idp_domain": "shared.com"},
        headers=op,
    )
    assert conflict.status_code == 409


def test_sso_config_is_operator_only(api_client, db, seed_tenants, auth_headers):
    client = auth_headers(role="client", tenant_id="tenant-a")
    assert api_client.get("/v1/tenants/tenant-a/sso", headers=client).status_code == 403
    assert (
        api_client.put(
            "/v1/tenants/tenant-a/sso",
            json={"provider": "entra", "idp_domain": "acme.com"},
            headers=client,
        ).status_code
        == 403
    )


def test_pre_auth_discovery_is_minimal_and_leaks_no_tenant(
    api_client, db, seed_tenants, auth_headers
):
    api_client.put(
        "/v1/tenants/tenant-a/sso",
        json={"sso_required": True, "provider": "entra", "idp_domain": "acme.com"},
        headers=auth_headers(role="operator"),
    )
    # No auth required (it runs before sign-in).
    found = api_client.get("/v1/auth/sso", params={"email": "alice@acme.com"})
    assert found.status_code == 200
    body = found.json()
    assert body == {"sso_required": True, "provider": "entra"}  # NO tenant_id, NO domain echo
    assert "tenant_id" not in body and "idp_domain" not in body
    # an unknown domain reveals nothing
    unknown = api_client.get("/v1/auth/sso", params={"email": "bob@unknown.example"}).json()
    assert unknown == {"sso_required": False, "provider": "none"}


def test_sso_issued_identity_resolves_to_its_tenant_and_cannot_cross_tenants(
    api_client, db, seed_tenants, auth_headers
):
    # An SSO login yields a JWT with role + tenant_id — identical in shape to the password path —
    # so it flows through the SAME authz layer. Simulate that issued identity:
    sso_client = auth_headers(role="client", tenant_id="tenant-a")
    # It can read its OWN tenant...
    assert api_client.get("/v1/cases", headers=sso_client).status_code == 200
    # ...and is BLOCKED from another tenant (isolation holds under the SSO sign-in path).
    assert (
        api_client.get(
            "/v1/cases", params={"tenant_id": "tenant-b"}, headers=sso_client
        ).status_code
        == 403
    )
    # ...and cannot reach operator-only config.
    assert api_client.get("/v1/tenants/tenant-a/sso", headers=sso_client).status_code == 403


def test_mfa_policy_flag_round_trips(api_client, db, seed_tenants, auth_headers):
    op = auth_headers(role="operator")
    # IdP MFA satisfies policy (no second TOTP) — the portal reads this to skip the local MFA step.
    body = api_client.put(
        "/v1/tenants/tenant-a/sso",
        json={"provider": "entra", "idp_domain": "acme.com", "sso_satisfies_mfa": False},
        headers=op,
    ).json()
    assert body["sso_satisfies_mfa"] is False
