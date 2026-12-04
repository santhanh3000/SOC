"""Audit-log export: tenant isolation, access control, self-auditing, integrity, format, scale.

All via the FastAPI TestClient + ephemeral DB — no network, no Anthropic calls. These are the tests
that make the Compliance-tier "audit log export" claim honest.
"""

from __future__ import annotations

import csv
import io
import json

import psycopg

from core import audit_export
from db import repository


def _seed(db: str) -> None:
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into tenants (id, name) values ('tenant-a','Tenant A'),('tenant-b','Tenant B') "
            "on conflict do nothing"
        )


def _body(resp) -> str:
    return b"".join(resp.iter_bytes()).decode("utf-8")


# --- Formatter unit tests (no DB) ---------------------------------------------------------------


def test_csv_formatter_emits_only_export_fields_and_valid_csv():
    from datetime import UTC, datetime

    rows = [
        {
            "id": 7,  # internal — must NOT appear in output
            "occurred_at": datetime(2026, 6, 1, 12, 0, tzinfo=UTC),
            "actor": "client:alice",
            "action": "case_read",
            "target": "case-1",
            "detail": {"role": "client", "outcome": "ok"},
        }
    ]
    text = "".join(audit_export.to_csv(rows))
    parsed = list(csv.reader(io.StringIO(text)))
    assert parsed[0] == list(audit_export.EXPORT_FIELDS)  # header, no 'id'
    assert "7" not in text.split("\n")[0]  # internal id never in header
    assert parsed[1][1] == "client:alice"
    assert json.loads(parsed[1][4]) == {"outcome": "ok", "role": "client"}  # detail round-trips


def test_csv_export_neutralises_spreadsheet_formula_injection():
    from datetime import UTC, datetime

    # An untrusted vendor alert id (CLAUDE.md §7) reaches the audit `target`. A leading =+-@
    # executes as a formula when the .csv is opened in Excel/Sheets — it must be neutralised
    # (prefixed with ') while JSON, which no spreadsheet interprets, stays byte-faithful.
    payload = "=cmd|'/c calc'!A1"
    rows = [
        {
            "occurred_at": datetime(2026, 6, 1, 12, 0, tzinfo=UTC),
            "actor": "@evil",
            "action": "alert_ingested",  # normal value — must be left unchanged
            "target": payload,
            "detail": {"k": "v"},
        }
    ]
    parsed = list(csv.reader(io.StringIO("".join(audit_export.to_csv(rows)))))
    assert parsed[1][3] == "'" + payload  # target formula neutralised, value preserved
    assert parsed[1][1] == "'@evil"  # actor formula-lead neutralised
    assert parsed[1][2] == "alert_ingested"  # normal cell untouched
    # JSON export is not a spreadsheet target — it must remain exactly the stored value.
    j = json.loads("".join(audit_export.to_json(rows)))
    assert j[0]["target"] == payload and j[0]["actor"] == "@evil"


def test_json_formatter_is_a_valid_array_without_internal_id():
    from datetime import UTC, datetime

    rows = [
        {
            "id": 1,
            "occurred_at": datetime(2026, 6, 1, tzinfo=UTC),
            "actor": "a",
            "action": "x",
            "target": None,
            "detail": {},
        },
        {
            "id": 2,
            "occurred_at": datetime(2026, 6, 2, tzinfo=UTC),
            "actor": "b",
            "action": "y",
            "target": "t",
            "detail": {"k": 1},
        },
    ]
    parsed = json.loads("".join(audit_export.to_json(rows)))
    assert isinstance(parsed, list) and len(parsed) == 2
    assert set(parsed[0]) == set(audit_export.EXPORT_FIELDS)  # exactly the export fields, no 'id'
    assert parsed[1]["detail"] == {"k": 1}


# --- API endpoint tests -------------------------------------------------------------------------


def test_export_is_tenant_scoped_no_cross_tenant(db: str, api_client, auth_headers):
    _seed(db)
    repository.record_audit("tenant-a", actor="system", action="alpha_event", detail={"n": 1})
    repository.record_audit("tenant-b", actor="system", action="bravo_secret_event", detail={})

    # tenant-a approver exports — sees only tenant-a, never tenant-b's event.
    a = auth_headers(role="client_approver", tenant_id="tenant-a")
    resp = api_client.get("/v1/audit/export?format=json", headers=a)
    assert resp.status_code == 200
    body = _body(resp)
    assert "alpha_event" in body
    assert "bravo_secret_event" not in body  # cross-tenant row never exported

    # A client-approver naming ANOTHER tenant is refused (resolve_tenant 403).
    assert api_client.get("/v1/audit/export?tenant_id=tenant-b", headers=a).status_code == 403


def test_export_access_control_read_only_client_denied(db: str, api_client, auth_headers):
    _seed(db)
    repository.record_audit("tenant-a", actor="system", action="x", detail={})
    # Plain read-only client cannot export (not every user) -> 403.
    client = auth_headers(role="client", tenant_id="tenant-a")
    assert api_client.get("/v1/audit/export", headers=client).status_code == 403
    # Operator must name a tenant (no cross-tenant export) -> 400 without one.
    operator = auth_headers(role="operator", subject="op-1")
    assert api_client.get("/v1/audit/export", headers=operator).status_code == 400
    assert (
        api_client.get("/v1/audit/export?tenant_id=tenant-a", headers=operator).status_code == 200
    )
    # Unauthenticated -> 401.
    assert api_client.get("/v1/audit/export").status_code == 401


def test_export_is_itself_audited(db: str, api_client, auth_headers):
    _seed(db)
    repository.record_audit("tenant-a", actor="system", action="x", detail={})
    a = auth_headers(role="client_approver", tenant_id="tenant-a", subject="alice")
    resp = api_client.get("/v1/audit/export?format=csv", headers=a)
    assert resp.status_code == 200
    _body(resp)  # drain
    audit = repository.fetch_audit("tenant-a")
    exported = [r for r in audit if r["action"] == "audit_log_exported"]
    assert exported, "the export action must itself be audited"
    detail = exported[0]["detail"]
    assert detail["format"] == "csv" and "rows" in detail and "end" in detail
    assert "alice" in exported[0]["actor"]  # who exported is recorded


def test_export_reflects_log_without_leaking_secrets(db: str, api_client, auth_headers):
    _seed(db)
    # Audit content is metadata only; prove the export carries the real rows and nothing sensitive.
    for i in range(3):
        repository.record_audit(
            "tenant-a", actor="client:alice", action=f"event_{i}", detail={"i": i}
        )
    a = auth_headers(role="client_approver", tenant_id="tenant-a")
    body = _body(api_client.get("/v1/audit/export?format=csv", headers=a))
    for i in range(3):
        assert f"event_{i}" in body
    for forbidden in ("BEGIN PRIVATE KEY", "sk-ant-", "AKIA", "password="):
        assert forbidden not in body


def test_export_date_range_filter(db: str, api_client, auth_headers):
    _seed(db)
    # Backdate one row to 2020; a 2026 row is "now".
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into audit_log (tenant_id, actor, action, occurred_at) "
            "values ('tenant-a','system','old_event','2020-01-01T00:00:00Z')"
        )
    repository.record_audit("tenant-a", actor="system", action="recent_event", detail={})
    a = auth_headers(role="client_approver", tenant_id="tenant-a")
    body = _body(api_client.get("/v1/audit/export?format=json&start=2025-01-01", headers=a))
    assert "recent_event" in body
    assert "old_event" not in body  # filtered out by the start date


def test_export_large_range_streams_without_crashing(db: str, api_client, auth_headers):
    _seed(db)
    # More rows than the keyset batch (1000) to exercise multi-page streaming.
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.executemany(
            "insert into audit_log (tenant_id, actor, action) values ('tenant-a','system',%s)",
            [(f"evt_{i}",) for i in range(2500)],
        )
    a = auth_headers(role="client_approver", tenant_id="tenant-a")
    rows = json.loads(_body(api_client.get("/v1/audit/export?format=json", headers=a)))
    actions = {r["action"] for r in rows}
    assert "evt_0" in actions and "evt_2499" in actions  # first + last page present
    assert len([r for r in rows if r["action"].startswith("evt_")]) == 2500  # nothing dropped


def test_export_does_not_mutate_the_log(db: str, api_client, auth_headers):
    _seed(db)
    for i in range(5):
        repository.record_audit("tenant-a", actor="system", action=f"e{i}", detail={})
    before = repository.count_audit("tenant-a")
    a = auth_headers(role="client_approver", tenant_id="tenant-a")
    _body(api_client.get("/v1/audit/export?format=csv", headers=a))
    after = repository.count_audit("tenant-a")
    # Export adds exactly ONE row (its own audit event) and mutates nothing else.
    assert after == before + 1
