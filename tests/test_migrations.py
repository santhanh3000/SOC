from __future__ import annotations

from pathlib import Path

MIGRATION = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0001_init.sql"

# Tables that hold tenant data and must be isolated by RLS (CLAUDE.md §7).
TENANT_TABLES = ("alerts", "cases", "audit_log")


def test_rls_enabled_and_forced_on_every_tenant_table():
    sql = " ".join(MIGRATION.read_text(encoding="utf-8").lower().split())
    for table in TENANT_TABLES:
        assert f"alter table {table} enable row level security" in sql
        assert f"alter table {table} force row level security" in sql


def test_tenant_isolation_uses_per_request_setting():
    sql = MIGRATION.read_text(encoding="utf-8").lower()
    assert "tenant_id" in sql
    assert "current_setting('app.current_tenant'" in sql


def test_alerts_table_matches_canonical_contract():
    sql = " ".join(MIGRATION.read_text(encoding="utf-8").lower().split())
    assert "tenant_id text not null" in sql  # every row carries a tenant (CLAUDE.md §7)
    assert "raw jsonb" in sql  # original vendor payload retained as evidence
    assert "unique (tenant_id, source, source_alert_id)" in sql  # idempotent ingest
