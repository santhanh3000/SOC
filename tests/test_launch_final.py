"""Regression tests for the LAUNCH_FINAL fixes (Phase A/C). All offline — no paid calls."""

from __future__ import annotations

import logging

import pytest

from core.brand import PRODUCT_NAME, REPORT_HEADING
from core.config import get_settings
from core.monitoring import _scrub_event


# --- MON-LOCALS-01: stack-frame locals can never ship in a Sentry event ---------------------------
def test_sentry_event_frame_locals_are_stripped():
    event = {
        "exception": {
            "values": [
                {
                    "type": "RuntimeError",
                    "value": "boom",
                    "stacktrace": {
                        "frames": [
                            {
                                "function": "enrich",
                                "vars": {  # raw locals: secrets + tenant payloads live here
                                    "api_key": "sk-super-secret",
                                    "case": {"tenant_id": "tenant-a", "title": "sensitive"},
                                },
                            }
                        ]
                    },
                }
            ]
        }
    }
    out = _scrub_event(event, {})
    frames = out["exception"]["values"][0]["stacktrace"]["frames"]
    assert all("vars" not in f for f in frames)  # locals stripped outright
    assert "sk-super-secret" not in str(out) and "tenant-a" not in str(out)


def test_sentry_init_disables_local_variables(monkeypatch):
    import core.monitoring as monitoring

    captured: dict = {}
    monkeypatch.setattr("sentry_sdk.init", lambda **kw: captured.update(kw))
    monkeypatch.setenv("SENTRY_DSN", "https://key@o0.ingest.sentry.example/1")
    get_settings.cache_clear()
    monitoring._INITIALISED = False
    try:
        assert monitoring.init_monitoring(force=True) is True
        assert captured["include_local_variables"] is False  # MON-LOCALS-01 at the source
    finally:
        monkeypatch.delenv("SENTRY_DSN")
        get_settings.cache_clear()
        monitoring._INITIALISED = False


# --- RD-01: the replay_mode demo marker flows through every layer ---------------------------------
@pytest.mark.db
def test_system_health_reports_replay_mode(api_client, db, seed_tenants, auth_headers, monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    body = api_client.get("/v1/system/health", headers=auth_headers(role="operator")).json()
    assert body["replay_mode"] is True  # the portal renders the "demo · replay data" pill off this
    monkeypatch.setenv("REPLAY_MODE", "false")
    get_settings.cache_clear()
    body = api_client.get("/v1/system/health", headers=auth_headers(role="operator")).json()
    assert body["replay_mode"] is False


# --- E2E-02: in-SQL pagination on the operator registries actually pages -------------------------
@pytest.mark.db
def test_tenants_and_alerts_paginate_with_honest_totals(api_client, db, seed_tenants, auth_headers):
    from db.repository import raise_operator_alert

    op = auth_headers(role="operator")
    # tenants: two seeded; limit=1 pages with total=2
    first = api_client.get("/v1/tenants", params={"limit": 1, "offset": 0}, headers=op).json()
    second = api_client.get("/v1/tenants", params={"limit": 1, "offset": 1}, headers=op).json()
    assert first["total"] == 2 and second["total"] == 2
    assert len(first["items"]) == 1 and len(second["items"]) == 1
    assert first["items"][0]["id"] != second["items"][0]["id"]  # offset really advances

    # alerts: three distinct open alerts; limit=2/offset=2 returns the third with total=3
    for i in range(3):
        raise_operator_alert(f"kind_{i}", summary=f"alert {i}")
    page = api_client.get("/v1/system/alerts", params={"limit": 2, "offset": 2}, headers=op).json()
    assert page["total"] == 3 and len(page["items"]) == 1


# --- E2E-03: an unrecognised ENVIRONMENT value warns loudly --------------------------------------
def test_unrecognised_environment_warns(monkeypatch, caplog):
    from fastapi.testclient import TestClient

    from api.main import create_app

    for var in ("DATABASE_URL", "AUTH_DEMO_MODE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("ENVIRONMENT", "porduction")  # the typo the guard exists for
    get_settings.cache_clear()
    try:
        with caplog.at_level(logging.WARNING), TestClient(create_app()):
            pass
        assert any("not a recognised value" in r.message for r in caplog.records)
    finally:
        monkeypatch.delenv("ENVIRONMENT")
        get_settings.cache_clear()


# --- E2E-04: every seeded demo identity can sign in (incl. the approver) -------------------------
def test_approver_demo_account_logs_in(api_client, monkeypatch):
    monkeypatch.setenv("AUTH_DEMO_MODE", "true")
    get_settings.cache_clear()
    try:
        resp = api_client.post(
            "/v1/auth/demo-login",
            json={"email": "approver@acme.demo", "password": "owlsoc-demo"},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body.get("access_token") or body.get("mfa_required")  # signs in (or MFA step)
    finally:
        monkeypatch.delenv("AUTH_DEMO_MODE")
        get_settings.cache_clear()


# --- E2E-05: pin the literal brand so a bad PRODUCT_NAME edit fails the suite ---------------------
def test_brand_constants_pin_the_product_name():
    assert PRODUCT_NAME == "OwlSOC"
    assert REPORT_HEADING == "OwlSOC — Security Incident Report"
