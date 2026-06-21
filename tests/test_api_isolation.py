"""Cross-tenant isolation through the API (Phase 6 headline, CLAUDE.md §7, §10).

A client for tenant A must not reach tenant B's cases/reports/alerts via ANY endpoint — blocked
both by server-side authorization AND, independently, by Postgres RLS underneath. Operators get
explicit cross-tenant access only when they name the tenant.
"""

from __future__ import annotations

import pytest

from core.schema import Alert, Case, Report, Severity
from db.repository import save_alert, save_case, save_report
from db.session import operator_transaction, tenant_transaction

pytestmark = pytest.mark.db


def _seed_tenant(tenant: str) -> dict:
    alert = Alert(
        tenant_id=tenant,
        source="azure_sentinel",
        source_alert_id=f"{tenant}-A1",
        title=f"{tenant} alert",
        severity=Severity.high,
    )
    save_alert(alert)
    case = Case(tenant_id=tenant, title=f"{tenant} case", severity=Severity.high)
    save_case(case)
    report = save_report(Report(case_id=case.id, tenant_id=tenant, executive_summary=f"{tenant}"))
    return {"alert_id": alert.id, "case_id": case.id, "report_version": report.version}


def test_client_sees_only_own_tenant_cases(api_client, db, seed_tenants, auth_headers):
    _seed_tenant("tenant-a")
    _seed_tenant("tenant-b")
    headers = auth_headers(role="client", tenant_id="tenant-a")

    response = api_client.get("/v1/cases", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert all(item["title"] == "tenant-a case" for item in body["items"])


def test_client_cannot_request_another_tenant_via_query(api_client, db, seed_tenants, auth_headers):
    _seed_tenant("tenant-b")
    headers = auth_headers(role="client", tenant_id="tenant-a")
    # Authz layer: explicitly asking for another tenant is forbidden.
    response = api_client.get("/v1/cases", params={"tenant_id": "tenant-b"}, headers=headers)
    assert response.status_code == 403


def test_client_cannot_read_another_tenants_records_by_id(
    api_client, db, seed_tenants, auth_headers
):
    b = _seed_tenant("tenant-b")
    headers = auth_headers(role="client", tenant_id="tenant-a")
    # RLS layer: even guessing tenant B's ids, a client-A request is scoped to A and finds nothing.
    assert api_client.get(f"/v1/cases/{b['case_id']}", headers=headers).status_code == 404
    assert api_client.get(f"/v1/cases/{b['case_id']}/report", headers=headers).status_code == 404
    assert api_client.get(f"/v1/alerts/{b['alert_id']}", headers=headers).status_code == 404


def test_operator_can_read_a_named_tenant(api_client, db, seed_tenants, auth_headers):
    b = _seed_tenant("tenant-b")
    headers = auth_headers(role="operator")
    # Operator must name the tenant (no implicit scope)...
    assert api_client.get("/v1/cases", headers=headers).status_code == 400
    # ...and with it, gets that tenant's data.
    response = api_client.get(
        f"/v1/cases/{b['case_id']}", params={"tenant_id": "tenant-b"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["title"] == "tenant-b case"


def test_rls_layer_enforces_isolation_independently(db, seed_tenants):
    """Below the app: a tenant context sees only its own rows; the operator context sees all."""
    _seed_tenant("tenant-a")
    _seed_tenant("tenant-b")

    with tenant_transaction("tenant-a") as cur:
        cur.execute("select count(*) as n from cases")
        assert cur.fetchone()["n"] == 1  # RLS confines tenant A to its single case

    with operator_transaction() as cur:
        cur.execute("select count(*) as n from cases")
        assert cur.fetchone()["n"] == 2  # operator policy grants cross-tenant read
