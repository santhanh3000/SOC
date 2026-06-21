"""Demo sign-in flow + isolation through a login-issued token (AUTH_UX.md).

The demo-login endpoint is the offline stand-in for Supabase Auth (email+password+MFA). These tests
prove: the flow works (password → MFA → token), bad creds/codes are rejected with clean errors, the
endpoint is disabled outside demo mode, and — crucially — a token obtained via login carries the
right role/tenant and still cannot cross tenants (authz + RLS unchanged).
"""

from __future__ import annotations

import pytest

from api.demo_auth import DEMO_MFA_CODE, DEMO_PASSWORD
from core.config import get_settings

pytestmark = pytest.mark.db


@pytest.fixture
def demo_mode(monkeypatch):
    monkeypatch.setenv("AUTH_DEMO_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _login(api_client, email, password=DEMO_PASSWORD, code=None):
    body = {"email": email, "password": password}
    if code is not None:
        body["code"] = code
    return api_client.post("/v1/auth/demo-login", json=body)


def test_client_logs_in_without_mfa_and_gets_scoped_token(demo_mode, api_client):
    res = _login(api_client, "analyst@acme.demo")
    assert res.status_code == 200
    body = res.json()
    assert body["access_token"] and body["role"] == "client" and body["tenant_id"] == "acme-corp"


def test_operator_login_requires_mfa_then_succeeds(demo_mode, api_client):
    step1 = _login(api_client, "operator@owlsoc.demo")
    assert step1.status_code == 200 and step1.json()["mfa_required"] is True
    assert step1.json()["access_token"] is None  # no token until MFA passes
    step2 = _login(api_client, "operator@owlsoc.demo", code=DEMO_MFA_CODE)
    assert step2.status_code == 200 and step2.json()["role"] == "operator"
    assert step2.json()["access_token"]


def test_wrong_password_rejected(demo_mode, api_client):
    assert _login(api_client, "analyst@acme.demo", password="nope").status_code == 401


def test_wrong_mfa_code_rejected(demo_mode, api_client):
    assert _login(api_client, "operator@owlsoc.demo", code="000000").status_code == 401


def test_unknown_email_rejected(demo_mode, api_client):
    assert _login(api_client, "intruder@evil.test").status_code == 401


def test_demo_login_disabled_outside_demo_mode(api_client, api_auth):
    # api_auth sets the JWT secret but NOT demo mode → the endpoint must not exist.
    get_settings.cache_clear()
    res = api_client.post(
        "/v1/auth/demo-login", json={"email": "analyst@acme.demo", "password": DEMO_PASSWORD}
    )
    assert res.status_code == 404


def test_login_issued_token_cannot_cross_tenants(demo_mode, api_client, db, seed_tenants):
    # A client token obtained via the login flow is scoped to acme-corp and still cannot reach
    # tenant-b — authorization + RLS are unchanged by the new identity mechanism.
    import psycopg

    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into tenants (id, name) values ('acme-corp', 'Acme') on conflict do nothing"
        )

    token = _login(api_client, "analyst@acme.demo").json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    # Own tenant: allowed.
    assert api_client.get("/v1/cases", headers=headers).status_code == 200
    # Another tenant by query: forbidden at the authz layer.
    assert (
        api_client.get("/v1/cases", params={"tenant_id": "tenant-b"}, headers=headers).status_code
        == 403
    )
    # Operator-only route: forbidden for a client.
    assert api_client.get("/v1/tenants", headers=headers).status_code == 403
