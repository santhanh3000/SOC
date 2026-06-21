"""Operator-authed pipeline triggers on /v1 (Phase 6): ingest + triage, audited, role-gated.

The shared-secret placeholder routes are gone; triggers are now operator-only JWT routes. Pipeline
internals are mocked so these need no connectors/network — but they run against the DB so the audit
write is exercised for real.
"""

from __future__ import annotations

import pytest

from core import pipeline
from core.triage import engine as triage_engine
from db.repository import fetch_audit

pytestmark = pytest.mark.db


def test_ingest_requires_auth(api_client, seed_tenants):
    assert api_client.post("/v1/ingest/sentinel", json={"tenant_id": "tenant-a"}).status_code == 401


def test_client_cannot_trigger_ingest(api_client, seed_tenants, auth_headers):
    response = api_client.post(
        "/v1/ingest/sentinel",
        json={"tenant_id": "tenant-a"},
        headers=auth_headers(role="client", tenant_id="tenant-a"),
    )
    assert response.status_code == 403


def test_operator_triggers_ingest_and_it_is_audited(
    api_client, seed_tenants, auth_headers, monkeypatch
):
    def fake_ingest(tenant_id, *, since=None, connector=None):
        return pipeline.IngestResult(source="azure_sentinel", saved=3, skipped=1)

    monkeypatch.setattr(pipeline, "ingest_sentinel", fake_ingest)
    response = api_client.post(
        "/v1/ingest/sentinel",
        json={"tenant_id": "tenant-a"},
        headers=auth_headers(role="operator", subject="op-1"),
    )
    assert response.status_code == 200
    assert response.json() == {"source": "azure_sentinel", "saved": 3, "skipped": 1}

    actions = [row["action"] for row in fetch_audit("tenant-a")]
    assert "ingest_triggered" in actions


def test_operator_triggers_triage(api_client, seed_tenants, auth_headers, monkeypatch):
    monkeypatch.setattr(triage_engine, "triage_run", lambda tenant_id, **kw: [])
    response = api_client.post(
        "/v1/triage/run",
        json={"tenant_id": "tenant-a"},
        headers=auth_headers(role="operator"),
    )
    assert response.status_code == 200
    assert response.json() == {"tenant_id": "tenant-a", "cases": 0}
