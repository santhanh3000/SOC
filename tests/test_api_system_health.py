"""Operator self-health + alert API (OPERATIONAL_HARDENING §3): role-gated, accurate, resolvable."""

from __future__ import annotations

import pytest

import db.session as session
from db.repository import raise_operator_alert, record_connector_attempt

pytestmark = pytest.mark.db


@pytest.fixture(autouse=True)
def _reset_db_circuit():
    session.reset_db_breaker()
    yield
    session.reset_db_breaker()


def test_readiness_probe_is_ok_when_db_up(api_client, db):
    resp = api_client.get("/health/ready")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ready"
    assert resp.json()["database"]["reachable"] is True


def test_system_health_is_operator_only_and_structured(api_client, db, seed_tenants, auth_headers):
    # A client may NOT see cross-tenant operational health.
    forbidden = api_client.get(
        "/v1/system/health", headers=auth_headers(role="client", tenant_id="tenant-a")
    )
    assert forbidden.status_code == 403

    resp = api_client.get("/v1/system/health", headers=auth_headers(role="operator"))
    assert resp.status_code == 200
    body = resp.json()
    assert body["database"]["status"] == "ok"
    for key in ("status", "scheduler", "connectors", "open_alerts"):
        assert key in body


def test_alerts_list_resolve_and_role_gating(api_client, db, seed_tenants, auth_headers):
    raise_operator_alert(
        "connector_down",
        severity="critical",
        tenant_id="tenant-a",
        source="azure_sentinel",
        summary="down",
    )
    operator = auth_headers(role="operator")

    listed = api_client.get("/v1/system/alerts", headers=operator).json()
    assert listed["total"] >= 1
    assert any(a["kind"] == "connector_down" for a in listed["items"])

    # Clients cannot see operator alerts.
    assert (
        api_client.get(
            "/v1/system/alerts", headers=auth_headers(role="client", tenant_id="tenant-a")
        ).status_code
        == 403
    )

    resolved = api_client.post(
        "/v1/system/alerts/resolve",
        json={"kind": "connector_down", "tenant_id": "tenant-a", "source": "azure_sentinel"},
        headers=operator,
    )
    assert resolved.status_code == 200 and resolved.json()["resolved"] >= 1
    assert api_client.get("/v1/system/alerts", headers=operator).json()["total"] == 0


def test_connectors_health_reflects_a_real_down_source(api_client, db, seed_tenants, auth_headers):
    record_connector_attempt("tenant-a", "azure_sentinel", ok=False, error="connection refused")
    resp = api_client.get(
        "/v1/connectors/health",
        params={"tenant_id": "tenant-a"},
        headers=auth_headers(role="operator"),
    )
    assert resp.status_code == 200
    sentinel = next(c for c in resp.json()["connectors"] if c["source"] == "azure_sentinel")
    assert sentinel["status"] == "down"  # real observed health, not the config-only "ok"
    assert sentinel["consecutive_failures"] >= 1
