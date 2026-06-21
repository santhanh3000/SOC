"""A4: operator tenant-onboarding API — create tenant, store creds, provision users.

End-to-end proof that a second tenant is onboardable entirely through the API (no code/SQL):
credentials are stored encrypted and never surfaced, every change is audited without leaking the
secret, the flow is operator-only, and it fails closed without an encryption key.
"""

from __future__ import annotations

import psycopg
import pytest

from core.config import get_settings

SECRET = "super-secret-value-xyz"
SENTINEL_CREDS = {
    "azure_tenant_id": "tid-123",
    "azure_client_id": "cid-456",
    "azure_client_secret": SECRET,
    "log_analytics_workspace_id": "ws-789",
}


def _op(auth_headers) -> dict[str, str]:
    return auth_headers(role="operator", subject="op-1")


@pytest.mark.db
def test_operator_onboards_second_tenant_end_to_end(
    db: str, api_client, auth_headers, connector_secret_key: str
) -> None:
    h = _op(auth_headers)

    # 1) create a brand-new tenant — no code edits, no manual SQL
    r = api_client.post(
        "/v1/tenants", json={"tenant_id": "globex-2", "name": "Globex II"}, headers=h
    )
    assert r.status_code == 201, r.text
    assert r.json()["id"] == "globex-2"

    # 2) store its OWN connector credentials (encrypted at rest)
    r = api_client.put(
        "/v1/tenants/globex-2/connectors/azure_sentinel/credentials",
        json={"residency": "uk", "credentials": SENTINEL_CREDS},
        headers=h,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert SECRET not in r.text  # masked — never the secret value
    assert body["configured"] is True
    assert body["residency"] == "uk"
    assert set(body["key_fields"]) == set(SENTINEL_CREDS)  # NAMES only
    assert body["fingerprint"]

    # 3) set its judgement provider (reuses the existing endpoint)
    assert (
        api_client.put(
            "/v1/tenants/globex-2/provider", json={"provider": "none"}, headers=h
        ).status_code
        == 200
    )

    # 4) provision a client user (email normalised)
    r = api_client.post(
        "/v1/tenants/globex-2/users",
        json={"email": "Analyst@Globex2.example", "role": "client"},
        headers=h,
    )
    assert r.status_code == 201, r.text
    assert r.json()["email"] == "analyst@globex2.example"

    # 5) connectors list back, masked
    r = api_client.get("/v1/tenants/globex-2/connectors", headers=h)
    assert r.status_code == 200
    assert SECRET not in r.text
    assert [c["source"] for c in r.json()] == ["azure_sentinel"]

    # 6) connector health now reports the tenant as configured (live), from its own creds
    r = api_client.get("/v1/connectors/health?tenant_id=globex-2", headers=h)
    assert r.status_code == 200
    health = {c["source"]: c for c in r.json()["connectors"]}
    assert health["azure_sentinel"]["configured"] is True


@pytest.mark.db
def test_credential_write_is_audited_without_secret(
    db: str, api_client, auth_headers, connector_secret_key: str
) -> None:
    h = _op(auth_headers)
    api_client.post("/v1/tenants", json={"tenant_id": "globex-2", "name": "G"}, headers=h)
    api_client.put(
        "/v1/tenants/globex-2/connectors/azure_sentinel/credentials",
        json={"credentials": SENTINEL_CREDS},
        headers=h,
    )
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "select target, detail::text from audit_log "
            "where tenant_id='globex-2' and action='connector_credentials_updated'"
        )
        rows = cur.fetchall()
    assert rows, "expected an audit row for the credential write"
    target, detail_text = rows[0]
    assert target == "azure_sentinel"
    assert SECRET not in detail_text  # the secret VALUE is never audited
    assert "azure_client_secret" in detail_text  # the field NAME is fine to record


@pytest.mark.db
def test_onboarding_endpoints_are_operator_only(
    db: str, api_client, auth_headers, connector_secret_key: str
) -> None:
    op = _op(auth_headers)
    api_client.post("/v1/tenants", json={"tenant_id": "globex-2", "name": "G"}, headers=op)
    client = auth_headers(role="client", tenant_id="globex-2", subject="user-x")
    assert (
        api_client.post(
            "/v1/tenants", json={"tenant_id": "x", "name": "x"}, headers=client
        ).status_code
        == 403
    )
    assert (
        api_client.put(
            "/v1/tenants/globex-2/connectors/azure_sentinel/credentials",
            json={"credentials": SENTINEL_CREDS},
            headers=client,
        ).status_code
        == 403
    )
    assert api_client.get("/v1/tenants/globex-2/connectors", headers=client).status_code == 403
    assert (
        api_client.post(
            "/v1/tenants/globex-2/users",
            json={"email": "a@b.com", "role": "client"},
            headers=client,
        ).status_code
        == 403
    )


@pytest.mark.db
def test_credential_store_fails_closed_without_key(
    db: str, api_client, auth_headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CONNECTOR_SECRET_KEY", raising=False)
    get_settings.cache_clear()
    h = _op(auth_headers)
    api_client.post("/v1/tenants", json={"tenant_id": "globex-2", "name": "G"}, headers=h)
    r = api_client.put(
        "/v1/tenants/globex-2/connectors/azure_sentinel/credentials",
        json={"credentials": SENTINEL_CREDS},
        headers=h,
    )
    assert r.status_code == 503, r.text
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("select count(*) from connector_credentials where tenant_id='globex-2'")
        (n,) = cur.fetchone()
    assert n == 0  # nothing stored — never plaintext
    get_settings.cache_clear()


@pytest.mark.db
def test_onboarding_validation(
    db: str, api_client, auth_headers, connector_secret_key: str
) -> None:
    h = _op(auth_headers)
    assert (
        api_client.post(
            "/v1/tenants", json={"tenant_id": "Bad ID!", "name": "x"}, headers=h
        ).status_code
        == 400
    )
    assert (
        api_client.post(
            "/v1/tenants", json={"tenant_id": "globex-2", "name": "G"}, headers=h
        ).status_code
        == 201
    )
    assert (
        api_client.post(
            "/v1/tenants", json={"tenant_id": "globex-2", "name": "G"}, headers=h
        ).status_code
        == 409
    )
    assert (
        api_client.put(
            "/v1/tenants/globex-2/connectors/bogus/credentials",
            json={"credentials": {}},
            headers=h,
        ).status_code
        == 400
    )
    r = api_client.put(
        "/v1/tenants/globex-2/connectors/azure_sentinel/credentials",
        json={"credentials": {"azure_tenant_id": "t"}},
        headers=h,
    )
    assert r.status_code == 400
    assert "Missing required" in r.json()["error"]["message"]
    assert (
        api_client.put(
            "/v1/tenants/nope/connectors/azure_sentinel/credentials",
            json={"credentials": SENTINEL_CREDS},
            headers=h,
        ).status_code
        == 404
    )
    assert (
        api_client.post(
            "/v1/tenants/globex-2/users",
            json={"email": "a@b.com", "role": "operator"},
            headers=h,
        ).status_code
        == 400
    )


@pytest.mark.db
def test_provisioned_user_can_demo_login_scoped_to_tenant(
    db: str, api_client, auth_headers, connector_secret_key: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from api.demo_auth import DEMO_PASSWORD

    monkeypatch.setenv("AUTH_DEMO_MODE", "true")
    get_settings.cache_clear()
    h = _op(auth_headers)
    api_client.post("/v1/tenants", json={"tenant_id": "globex-2", "name": "G"}, headers=h)
    api_client.post(
        "/v1/tenants/globex-2/users",
        json={"email": "analyst@g2.example", "role": "client"},
        headers=h,
    )
    # A provisioned client (no MFA) signs in with the shared demo password, scoped to its tenant.
    r = api_client.post(
        "/v1/auth/demo-login", json={"email": "analyst@g2.example", "password": DEMO_PASSWORD}
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["tenant_id"] == "globex-2"
    assert body["role"] == "client"
    assert body["access_token"]
    # An unknown email is still rejected (no fallback leakage).
    assert (
        api_client.post(
            "/v1/auth/demo-login",
            json={"email": "nobody@nowhere.example", "password": DEMO_PASSWORD},
        ).status_code
        == 401
    )
    get_settings.cache_clear()
