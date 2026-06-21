"""API surface for outbound-email config + ledger: scope, role, validation (TestClient, no network).

These exercise the /v1 endpoints through FastAPI's TestClient with minted JWTs — no real sends, no
Anthropic calls. They prove tenant scoping (a client cannot touch another tenant), that the
residency-sensitive fields are operator-only, input validation, and the channel-needs-a-recipient
guard.
"""

from __future__ import annotations

import psycopg


def _seed(db: str) -> None:
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into tenants (id, name) values ('tenant-a','Tenant A'),('tenant-b','Tenant B') "
            "on conflict do nothing"
        )


def test_client_sets_and_reads_own_email_config(db: str, api_client, auth_headers):
    _seed(db)
    headers = auth_headers(role="client", tenant_id="tenant-a")
    put = api_client.put(
        "/v1/tenants/tenant-a/email-config",
        headers=headers,
        json={
            "service_desk_email": "Desk@Acme.TEST",
            "service_desk_enabled": True,
            "severity_threshold": "medium",
        },
    )
    assert put.status_code == 200, put.text
    body = put.json()
    assert body["service_desk_email"] == "desk@acme.test"  # normalised
    assert body["service_desk_enabled"] is True
    assert body["severity_threshold"] == "medium"

    got = api_client.get("/v1/tenants/tenant-a/email-config", headers=headers)
    assert got.status_code == 200
    assert got.json()["service_desk_email"] == "desk@acme.test"


def test_client_cannot_touch_another_tenant(db: str, api_client, auth_headers):
    _seed(db)
    headers = auth_headers(role="client", tenant_id="tenant-a")
    # The path names tenant-b; resolve_tenant must forbid it for a tenant-a client.
    assert api_client.get("/v1/tenants/tenant-b/email-config", headers=headers).status_code == 403
    put = api_client.put(
        "/v1/tenants/tenant-b/email-config",
        headers=headers,
        json={"service_desk_email": "x@y.test", "service_desk_enabled": True},
    )
    assert put.status_code == 403


def test_residency_fields_are_operator_only(db: str, api_client, auth_headers):
    _seed(db)
    client = auth_headers(role="client", tenant_id="tenant-a")
    # A client tries to grant itself external egress + a live transport — both must be ignored.
    resp = api_client.put(
        "/v1/tenants/tenant-a/email-config",
        headers=client,
        json={
            "service_desk_email": "desk@acme.test",
            "service_desk_enabled": True,
            "transport": "smtp",
            "allow_external_egress": True,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["transport"] == "mock"  # client value ignored
    assert body["allow_external_egress"] is False  # client cannot grant egress
    assert body["residency_permitted"] is False

    # The operator CAN set them for the named tenant.
    operator = auth_headers(role="operator", subject="op-1")
    resp2 = api_client.put(
        "/v1/tenants/tenant-a/email-config",
        headers=operator,
        json={"transport": "smtp", "allow_external_egress": True},
    )
    assert resp2.status_code == 200
    body2 = resp2.json()
    assert body2["transport"] == "smtp"
    assert body2["allow_external_egress"] is True
    assert body2["residency_permitted"] is True


def test_validation_rejects_bad_address(db: str, api_client, auth_headers):
    _seed(db)
    headers = auth_headers(role="client", tenant_id="tenant-a")
    resp = api_client.put(
        "/v1/tenants/tenant-a/email-config",
        headers=headers,
        json={"service_desk_email": "not-an-email"},
    )
    assert resp.status_code == 400


def test_enabling_a_channel_requires_a_recipient(db: str, api_client, auth_headers):
    _seed(db)
    headers = auth_headers(role="client", tenant_id="tenant-a")
    resp = api_client.put(
        "/v1/tenants/tenant-a/email-config",
        headers=headers,
        json={"staff_enabled": True, "soc_staff_emails": []},
    )
    assert resp.status_code == 400


def test_email_ledger_is_tenant_scoped(db: str, api_client, auth_headers):
    _seed(db)
    from db import repository

    repository.claim_email_send(
        "tenant-a",
        "k1",
        channel="service_desk",
        recipient="desk@acme.test",
        severity="high",
        case_count=1,
    )
    a_headers = auth_headers(role="client", tenant_id="tenant-a")
    b_headers = auth_headers(role="client", tenant_id="tenant-b")
    a_page = api_client.get("/v1/tenants/tenant-a/email-ledger", headers=a_headers).json()
    b_page = api_client.get("/v1/tenants/tenant-b/email-ledger", headers=b_headers).json()
    assert a_page["total"] == 1 and len(a_page["items"]) == 1
    assert b_page["total"] == 0  # tenant-b sees none of tenant-a's ledger (RLS)


def test_email_config_change_is_audited_without_addresses(db: str, api_client, auth_headers):
    _seed(db)
    from db import repository

    headers = auth_headers(role="client", tenant_id="tenant-a")
    api_client.put(
        "/v1/tenants/tenant-a/email-config",
        headers=headers,
        json={"service_desk_email": "desk@acme.test", "service_desk_enabled": True},
    )
    audit = repository.fetch_audit("tenant-a")
    changed = [row for row in audit if row["action"] == "email_config_changed"]
    assert changed, "config change must be audited"
    blob = str(changed[0]["detail"])
    assert "desk@acme.test" not in blob  # the address is NEVER written to the audit log
    assert changed[0]["detail"]["service_desk_recipients"] == 1  # only a COUNT is recorded
