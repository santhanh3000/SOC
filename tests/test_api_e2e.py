"""Replay-mode end-to-end THROUGH the authenticated API (Phase 6): fixtures -> pipeline -> portal.

Operator triggers ingest + triage; a client then fetches its own cases, report, alert, and
connector health — all scoped, typed, and paginated, with no network and no API key.
"""

from __future__ import annotations

import pytest

from core.config import get_settings

pytestmark = pytest.mark.db


@pytest.fixture
def replay(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _operator(auth_headers):
    return auth_headers(role="operator", subject="op-1")


def test_full_pipeline_through_the_api(replay, api_client, db, seed_tenants, auth_headers):
    op = _operator(auth_headers)
    # Operator runs the pipeline for tenant-a (real connectors in replay mode).
    assert (
        api_client.post(
            "/v1/ingest/sentinel", json={"tenant_id": "tenant-a"}, headers=op
        ).status_code
        == 200
    )
    assert (
        api_client.post("/v1/ingest/aws", json={"tenant_id": "tenant-a"}, headers=op).status_code
        == 200
    )
    triaged = api_client.post("/v1/triage/run", json={"tenant_id": "tenant-a"}, headers=op)
    assert triaged.status_code == 200
    assert triaged.json()["cases"] > 0

    client = auth_headers(role="client", tenant_id="tenant-a")

    # Cases list is paginated and typed (a summary, not a raw row).
    listed = api_client.get("/v1/cases", params={"limit": 1}, headers=client)
    assert listed.status_code == 200
    page = listed.json()
    assert page["limit"] == 1 and page["total"] >= 1 and len(page["items"]) == 1
    summary = page["items"][0]
    assert {"id", "title", "status", "severity", "priority", "created_at"} <= summary.keys()
    assert "dedup_key" not in summary  # internal triage field is not leaked into the summary

    case_id = summary["id"]

    # Case detail carries the structured triage verdict + pivot source refs.
    detail = api_client.get(f"/v1/cases/{case_id}", headers=client).json()
    assert detail["id"] == case_id
    assert detail["triage"] is not None
    assert detail["source_refs"]

    # Structured report + rendered views.
    report = api_client.get(f"/v1/cases/{case_id}/report", headers=client)
    assert report.status_code == 200
    assert report.json()["report_source"] == "deterministic"

    md = api_client.get(
        f"/v1/cases/{case_id}/report/render", params={"format": "markdown"}, headers=client
    )
    from core.brand import REPORT_HEADING

    assert md.status_code == 200 and md.text.startswith(f"# {REPORT_HEADING}")
    pdf = api_client.get(
        f"/v1/cases/{case_id}/report/render", params={"format": "pdf"}, headers=client
    )
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")

    # Underlying alert is reachable with its source/pivot id preserved.
    alert_id = detail["alert_ids"][0]
    alert = api_client.get(f"/v1/alerts/{alert_id}", headers=client)
    assert alert.status_code == 200
    assert alert.json()["source_alert_id"]

    # Connector health for the tenant.
    health = api_client.get("/v1/connectors/health", headers=client).json()
    sources = {c["source"] for c in health["connectors"]}
    assert sources == {"azure_sentinel", "aws_securityhub"}
    assert all(c["mode"] == "replay" and c["status"] == "ok" for c in health["connectors"])


def test_rate_limit_applies_per_principal(monkeypatch, db, seed_tenants, auth_headers):
    monkeypatch.setenv("AUTH_JWT_SECRET", "test-secret-key-that-is-at-least-32-bytes-long!")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "3")
    get_settings.cache_clear()
    from fastapi.testclient import TestClient

    from api.main import create_app

    client = TestClient(create_app())
    headers = auth_headers(role="client", tenant_id="tenant-a")
    statuses = [client.get("/v1/cases", headers=headers).status_code for _ in range(4)]
    assert statuses[:3] == [200, 200, 200]
    assert statuses[3] == 429  # budget exhausted for this principal
    get_settings.cache_clear()
