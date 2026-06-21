"""Audit log API (Phase 6, CLAUDE.md §7): first-class, append-only, operator-queryable.

Operators see all tenants (or one when scoped); the log is append-only — there is no mutate route.
Clients cannot read the audit log at launch.
"""

from __future__ import annotations

import pytest

from db.repository import record_audit

pytestmark = pytest.mark.db


def test_operator_sees_all_tenants(api_client, db, seed_tenants, auth_headers):
    record_audit("tenant-a", actor="connector:x", action="a_event")
    record_audit("tenant-b", actor="connector:y", action="b_event")
    response = api_client.get("/v1/audit", headers=auth_headers(role="operator"))
    assert response.status_code == 200
    seen = {(item["tenant_id"], item["action"]) for item in response.json()["items"]}
    assert ("tenant-a", "a_event") in seen
    assert ("tenant-b", "b_event") in seen


def test_operator_can_scope_to_one_tenant(api_client, db, seed_tenants, auth_headers):
    record_audit("tenant-a", actor="x", action="a_event")
    record_audit("tenant-b", actor="y", action="b_event")
    response = api_client.get(
        "/v1/audit", params={"tenant_id": "tenant-a"}, headers=auth_headers(role="operator")
    )
    assert response.status_code == 200
    tenants = {item["tenant_id"] for item in response.json()["items"]}
    assert tenants == {"tenant-a"}


def test_audit_is_append_only_via_api(api_client, db, seed_tenants, auth_headers):
    headers = auth_headers(role="operator")
    # There is no mutate route — modifying audit through the API is impossible (method not allowed).
    assert api_client.put("/v1/audit", headers=headers).status_code == 405
    assert api_client.delete("/v1/audit", headers=headers).status_code == 405
    assert api_client.patch("/v1/audit", headers=headers).status_code == 405


def test_client_cannot_read_audit(api_client, db, seed_tenants, auth_headers):
    response = api_client.get(
        "/v1/audit", headers=auth_headers(role="client", tenant_id="tenant-a")
    )
    assert response.status_code == 403
