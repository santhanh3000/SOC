"""External error monitoring (LAUNCH_FINAL Phase A): config-gated, fail-open, secret-scrubbed.
No Sentry account and NO network — everything is asserted against the local hooks."""

from __future__ import annotations

import pytest

import core.monitoring as monitoring
from core.config import get_settings
from core.monitoring import _scrub_event, init_monitoring


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    get_settings.cache_clear()
    monitoring._INITIALISED = False
    yield monkeypatch
    get_settings.cache_clear()
    monitoring._INITIALISED = False


def test_monitoring_is_a_noop_without_a_dsn():
    # Dev/test/CI run with no DSN — init must do nothing and report inactive, never crash.
    assert init_monitoring(force=True) is False


def test_monitoring_initialises_when_dsn_set(_fresh, monkeypatch):
    captured = {}

    def fake_init(**kwargs):
        captured.update(kwargs)

    monkeypatch.setattr("sentry_sdk.init", fake_init)
    _fresh.setenv("SENTRY_DSN", "https://key@o0.ingest.sentry.example/1")
    get_settings.cache_clear()
    assert init_monitoring(force=True) is True
    assert captured["before_send"] is _scrub_event  # every event passes the redactor
    assert captured["send_default_pii"] is False
    assert captured["traces_sample_rate"] == 0.0


def test_scrubber_redacts_secrets_and_drops_request_payloads():
    event = {
        "exception": {"values": [{"type": "RuntimeError", "value": "auth_jwt_secret=oops123"}]},
        "message": "dsn postgresql://app:hunter2@db:5432/x failed",
        "request": {"headers": {"Authorization": "Bearer abc"}},
    }
    out = _scrub_event(event, {})
    assert "oops123" not in str(out)
    assert "hunter2" not in str(out)
    assert "request" not in out  # request bodies/headers never ship


@pytest.mark.db
def test_unhandled_500_raises_an_operator_alert(api_auth, db, seed_tenants, auth_headers):
    # An application exception must surface on the operator dashboard, not just in stdout.
    # TestClient re-raises server exceptions by default — disable that so the real catch-all
    # handler path (opaque 500 + operator alert) actually runs, exactly as in production.
    from fastapi.testclient import TestClient

    from api.main import create_app
    from db.repository import list_operator_alerts

    app = create_app()

    @app.get("/v1/_boom")  # test-only route that raises
    def _boom():
        raise RuntimeError("kaboom auth_jwt_secret=should-not-leak")

    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/v1/_boom", headers=auth_headers(role="operator"))
    assert resp.status_code == 500
    assert resp.json() == {"error": {"type": "internal_error", "message": "Internal server error."}}
    alerts = [a for a in list_operator_alerts() if a["kind"] == "app_exception"]
    assert alerts and alerts[0]["severity"] == "critical"
    assert "/v1/_boom" in (alerts[0]["source"] or "")
    assert "should-not-leak" not in alerts[0]["summary"]  # exception CONTENT never in the alert
