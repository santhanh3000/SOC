"""AuthN/AuthZ on the /v1 API (Phase 6): no anonymous access, role gates, clean errors.

These assertions short-circuit in the auth dependency before any DB access, so they need no
database.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.auth import Role, mint_token
from api.main import create_app
from core.config import get_settings


def test_health_is_public(api_client):
    response = api_client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_missing_token_is_rejected(api_client):
    response = api_client.get("/v1/cases")
    assert response.status_code == 401
    body = response.json()
    assert body["error"]["type"] == "http_error"  # consistent envelope, no internals


def test_non_bearer_scheme_rejected(api_client):
    response = api_client.get("/v1/cases", headers={"Authorization": "Basic abc"})
    assert response.status_code == 401


def test_garbage_token_rejected(api_client):
    response = api_client.get("/v1/cases", headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401


def test_expired_token_rejected(api_client):
    # mint a token that is already expired
    token = mint_token(subject="u", role=Role.client, tenant_id="tenant-a", ttl_seconds=-10)
    response = api_client.get("/v1/cases", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_client_cannot_reach_operator_route(api_client, auth_headers):
    # /v1/tenants is operator-only; a client is rejected by role check before any DB access.
    response = api_client.get("/v1/tenants", headers=auth_headers(role="client", tenant_id="t-a"))
    assert response.status_code == 403
    assert response.json()["error"]["message"] == "Operator role required."


def test_client_token_requires_tenant(api_auth):
    # A client token with no tenant_id is structurally invalid and rejected.
    import pytest

    from api.auth import AuthError, decode_principal

    token = mint_token(subject="u", role=Role.client)  # no tenant_id
    with pytest.raises(AuthError) as exc:
        decode_principal(token)
    assert exc.value.status_code == 401


def test_unconfigured_secret_fails_closed(monkeypatch):
    monkeypatch.delenv("AUTH_JWT_SECRET", raising=False)
    get_settings.cache_clear()
    client = TestClient(create_app())
    # A token is present but the server has no secret configured -> 503, never anonymous access.
    response = client.get("/v1/cases", headers={"Authorization": "Bearer anything"})
    assert response.status_code == 503
    get_settings.cache_clear()


def test_security_headers_present(api_client):
    response = api_client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    # HSTS pins TLS for any direct browser hop (OWLSOC_SECURITY_AUDIT HDR-API-01).
    assert "max-age=" in response.headers["Strict-Transport-Security"]
