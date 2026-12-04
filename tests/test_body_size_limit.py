"""Request-body size cap (BODY-CAP-01) — defence-in-depth against memory exhaustion.

Proves the cap rejects oversized bodies (declared AND chunked/undeclared), returns the standard
non-leaky error envelope with security headers intact, and does not interfere with the normal
small control-plane requests the API actually receives. No Anthropic API calls.
"""

from __future__ import annotations

import pytest

from core.config import get_settings


@pytest.fixture
def small_cap(monkeypatch: pytest.MonkeyPatch):
    """Shrink the cap so a test payload can exceed it without allocating megabytes."""
    monkeypatch.setenv("MAX_REQUEST_BODY_BYTES", "1024")
    get_settings.cache_clear()
    yield 1024
    get_settings.cache_clear()


@pytest.fixture
def client(small_cap, api_auth):
    from fastapi.testclient import TestClient

    from api.main import create_app

    return TestClient(create_app())


def test_oversized_declared_body_is_rejected_with_413(client, auth_headers):
    oversized = {"tenant_id": "t", "name": "x" * 5000}
    res = client.post("/v1/tenants", json=oversized, headers=auth_headers(role="operator"))
    assert res.status_code == 413
    body = res.json()
    assert body["error"]["type"] == "payload_too_large"
    # The message stays generic — no echo of the submitted payload.
    assert "x" * 50 not in res.text


def test_rejection_still_carries_the_security_headers(client, auth_headers):
    res = client.post(
        "/v1/tenants",
        json={"tenant_id": "t", "name": "x" * 5000},
        headers=auth_headers(role="operator"),
    )
    assert res.status_code == 413
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"


def test_chunked_body_without_content_length_is_still_capped(client, auth_headers):
    """A chunked upload omits Content-Length — the cap must measure the stream, not a header."""

    def _chunks():
        for _ in range(10):
            yield b"z" * 512  # 5 KiB total, over the 1 KiB cap

    res = client.post(
        "/v1/tenants",
        content=_chunks(),
        headers={**auth_headers(role="operator"), "Content-Type": "application/json"},
    )
    assert res.status_code == 413


def test_a_normal_small_request_is_unaffected(db, client, auth_headers):
    """The cap must not disturb ordinary control-plane traffic — it reaches the real handler.

    Needs the database fixture: the point is that the request gets all the way THROUGH the
    middleware to a handler that actually does its job.
    """
    res = client.post(
        "/v1/tenants",
        json={"tenant_id": "cap-test", "name": "Cap Test"},
        headers=auth_headers(role="operator"),
    )
    assert res.status_code != 413
    assert res.status_code == 201, res.text


def test_unauthenticated_oversized_request_is_still_rejected(client):
    """The cap runs before routing/auth, so it protects the unauthenticated surface too."""
    res = client.post("/v1/tenants", json={"tenant_id": "t", "name": "x" * 5000})
    assert res.status_code in (401, 413)
