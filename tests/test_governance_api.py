"""The data-governance API surface: retention config, access review, AI-decision export, and the
destructive tenant-offboarding endpoint.

These are the routes a compliance auditor exercises, so the tests assert the CONTROLS as much as the
happy path: role-gating, tenant scoping (a client can never reach another tenant), the typed second
confirmation on the destructive path, and that every one of them is audited. No API calls.
"""

from __future__ import annotations

import psycopg
import pytest

from db import repository


@pytest.fixture
def client(api_auth, db):
    from fastapi.testclient import TestClient

    from api.main import create_app

    return TestClient(create_app())


@pytest.fixture
def tenants(db, seed_tenants):
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into tenant_users (tenant_id, email, role) values "
            "('tenant-a', 'analyst@acme.com', 'client'), "
            "('tenant-b', 'other@globex.com', 'client')"
        )
    return seed_tenants


# --- Retention configuration ---------------------------------------------------------------------


def test_operator_can_set_and_read_a_retention_policy(client, tenants, auth_headers):
    op = auth_headers(role="operator")
    res = client.put("/v1/tenants/tenant-a/retention", json={"retention_days": 90}, headers=op)
    assert res.status_code == 200 and res.json()["retention_days"] == 90

    got = client.get("/v1/tenants/tenant-a/retention", headers=op)
    assert got.json() == {"tenant_id": "tenant-a", "retention_days": 90}
    assert any(a["action"] == "retention_policy_set" for a in repository.fetch_audit("tenant-a"))


def test_no_retention_policy_means_retain_indefinitely(client, tenants, auth_headers):
    res = client.get("/v1/tenants/tenant-a/retention", headers=auth_headers(role="operator"))
    assert res.json()["retention_days"] is None  # the safe default: never auto-delete


def test_a_client_cannot_set_a_retention_policy(client, tenants, auth_headers):
    """Retention causes deletion — it is operator-managed, not client-settable."""
    res = client.put(
        "/v1/tenants/tenant-a/retention",
        json={"retention_days": 1},
        headers=auth_headers(role="client", tenant_id="tenant-a"),
    )
    assert res.status_code == 403


def test_a_client_cannot_read_another_tenants_retention(client, tenants, auth_headers):
    res = client.get(
        "/v1/tenants/tenant-b/retention",
        headers=auth_headers(role="client", tenant_id="tenant-a"),
    )
    assert res.status_code == 403


def test_retention_days_are_bounded(client, tenants, auth_headers):
    op = auth_headers(role="operator")
    assert (
        client.put(
            "/v1/tenants/tenant-a/retention", json={"retention_days": 0}, headers=op
        ).status_code
        == 422
    )
    assert (
        client.put(
            "/v1/tenants/tenant-a/retention", json={"retention_days": 99999}, headers=op
        ).status_code
        == 422
    )


# --- Access review -------------------------------------------------------------------------------


def test_access_review_is_tenant_scoped_and_audited(client, tenants, auth_headers):
    res = client.get("/v1/tenants/tenant-a/access-review", headers=auth_headers(role="operator"))
    assert res.status_code == 200
    emails = {row["email"] for row in res.json()}
    assert emails == {"analyst@acme.com"}  # tenant-b's member is not visible
    assert any(a["action"] == "access_review_exported" for a in repository.fetch_audit("tenant-a"))


def test_a_read_only_client_cannot_pull_the_access_review(client, tenants, auth_headers):
    """Gated like the audit export: operator/approver only, not every client user."""
    res = client.get(
        "/v1/tenants/tenant-a/access-review",
        headers=auth_headers(role="client", tenant_id="tenant-a"),
    )
    assert res.status_code == 403


# --- AI decision records -------------------------------------------------------------------------


def test_ai_decision_export_streams_and_is_audited(client, tenants, auth_headers):
    res = client.get(
        "/v1/tenants/tenant-a/ai-decisions/export", headers=auth_headers(role="operator")
    )
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/json")
    assert "owlsoc-ai-decisions-tenant-a" in res.headers["content-disposition"]
    assert any(a["action"] == "ai_decisions_exported" for a in repository.fetch_audit("tenant-a"))


def test_ai_decision_export_rejects_a_bad_format(client, tenants, auth_headers):
    res = client.get(
        "/v1/tenants/tenant-a/ai-decisions/export?format=pdf",
        headers=auth_headers(role="operator"),
    )
    assert res.status_code == 400


def test_a_client_cannot_export_another_tenants_ai_decisions(client, tenants, auth_headers):
    res = client.get(
        "/v1/tenants/tenant-b/ai-decisions/export",
        headers=auth_headers(role="client_approver", tenant_id="tenant-a"),
    )
    assert res.status_code == 403


# --- Offboarding (destructive) -------------------------------------------------------------------


def _seed_case(db, tenant, dedup):
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into cases (tenant_id, dedup_key, title, status) "
            "values (%s, %s, 'case', 'needs_confirmation')",
            (tenant, dedup),
        )


def test_offboarding_purges_data_but_retains_the_audit_trail(client, tenants, db, auth_headers):
    _seed_case(db, "tenant-a", "dk-a")
    _seed_case(db, "tenant-b", "dk-b")
    repository.record_audit("tenant-a", actor="x", action="pre_existing", target="t")

    res = client.request(
        "DELETE",
        "/v1/tenants/tenant-a",
        json={"confirm_tenant_id": "tenant-a", "reason": "contract ended"},
        headers=auth_headers(role="operator"),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["audit_retained"] is True and body["tenant_id"] == "tenant-a"

    assert sum(repository.count_tenant_data_rows("tenant-a").values()) == 0
    actions = {a["action"] for a in repository.fetch_audit("tenant-a", limit=50)}
    assert {"pre_existing", "tenant_offboarded"} <= actions  # the evidence survives
    assert repository.count_tenant_data_rows("tenant-b")["cases"] == 1  # untouched


def test_offboarding_requires_the_typed_confirmation(client, tenants, db, auth_headers):
    _seed_case(db, "tenant-a", "dk-a")
    res = client.request(
        "DELETE",
        "/v1/tenants/tenant-a",
        json={"confirm_tenant_id": "tenant-WRONG"},
        headers=auth_headers(role="operator"),
    )
    assert res.status_code == 400
    assert repository.count_tenant_data_rows("tenant-a")["cases"] == 1  # nothing deleted


def test_a_client_cannot_offboard_anyone_including_itself(client, tenants, db, auth_headers):
    _seed_case(db, "tenant-a", "dk-a")
    for role in ("client", "client_approver"):
        res = client.request(
            "DELETE",
            "/v1/tenants/tenant-a",
            json={"confirm_tenant_id": "tenant-a"},
            headers=auth_headers(role=role, tenant_id="tenant-a"),
        )
        assert res.status_code == 403
    assert repository.count_tenant_data_rows("tenant-a")["cases"] == 1


def test_offboarding_an_unknown_tenant_is_a_404(client, tenants, auth_headers):
    res = client.request(
        "DELETE",
        "/v1/tenants/no-such-tenant",
        json={"confirm_tenant_id": "no-such-tenant"},
        headers=auth_headers(role="operator"),
    )
    assert res.status_code == 404
