"""Data-governance controls (0021): retention enforcement, audited offboarding, access review, and
AI-decision records. Proven against a real (ephemeral) Postgres with RLS FORCEd under the
least-privilege app role — NO Anthropic API calls. These are the runnable evidence behind the
CE / ISO 27001 / ISO 42001 control-posture claims in OWLSOC_COMPLIANCE_CONTROLS.md.

Seeding uses a direct (BYPASSRLS superuser) connection to plant rows with controlled tenant_ids +
timestamps; the repository functions under test run through tenant_transaction, so RLS is genuinely
enforced on the operations being verified.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import psycopg
from psycopg.types.json import Json

from db import repository


def _insert_case(dsn, tenant, *, created_at, dedup, triage=None):
    cid = uuid4()
    with psycopg.connect(dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into cases (id, tenant_id, dedup_key, title, status, severity, priority, "
            "score, created_at, updated_at, triage) values "
            "(%s, %s, %s, 'case', 'needs_confirmation', 'high', 'P1', 70, %s, %s, %s)",
            (cid, tenant, dedup, created_at, created_at, Json(triage) if triage else None),
        )
    return cid


def _insert_alert(dsn, tenant, *, received_at, sid):
    with psycopg.connect(dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into alerts (tenant_id, source, source_alert_id, title, severity, received_at) "
            "values (%s, 'azure_sentinel', %s, 'alert', 'high', %s)",
            (tenant, sid, received_at),
        )


# --- Retention -----------------------------------------------------------------------------------


def test_retention_purges_old_operational_data_and_is_tenant_scoped(db, seed_tenants):
    now = datetime.now(UTC)
    old, recent = now - timedelta(days=100), now - timedelta(days=5)
    _insert_case(db, "tenant-a", created_at=old, dedup="a-old")
    _insert_case(db, "tenant-a", created_at=recent, dedup="a-new")
    _insert_alert(db, "tenant-a", received_at=old, sid="a-old")
    _insert_alert(db, "tenant-a", received_at=recent, sid="a-new")
    _insert_case(db, "tenant-b", created_at=old, dedup="b-old")  # different tenant — must survive

    repository.set_retention_policy("tenant-a", 30, updated_by="operator:test")
    result = repository.enforce_retention("tenant-a")

    assert result["deleted"]["cases"] == 1
    assert result["deleted"]["alerts"] == 1
    assert repository.count_tenant_data_rows("tenant-a")["cases"] == 1  # recent kept
    assert repository.count_tenant_data_rows("tenant-b")["cases"] == 1  # tenant-scoped
    assert any(a["action"] == "retention_enforced" for a in repository.fetch_audit("tenant-a"))


def test_retention_is_a_noop_without_a_policy(db, seed_tenants):
    _insert_case(db, "tenant-a", created_at=datetime.now(UTC) - timedelta(days=999), dedup="x")
    result = repository.enforce_retention("tenant-a")
    assert result["skipped"] == "no_retention_policy"
    assert repository.count_tenant_data_rows("tenant-a")["cases"] == 1  # nothing deleted by default


# --- Audited offboarding (right-to-erasure vs audit immutability) ---------------------------------


def test_offboarding_purges_data_retains_audit_and_is_tenant_scoped(db, seed_tenants):
    now = datetime.now(UTC)
    _insert_case(db, "tenant-a", created_at=now, dedup="a1")
    _insert_alert(db, "tenant-a", received_at=now, sid="a1")
    _insert_case(db, "tenant-b", created_at=now, dedup="b1")
    repository.record_audit("tenant-a", actor="approver@acme", action="case_viewed", target="a1")

    result = repository.purge_tenant("tenant-a", actor="operator:test", reason="offboarding")

    assert result["audit_retained"] is True
    counts = repository.count_tenant_data_rows("tenant-a")
    assert sum(counts.values()) == 0, f"data remained after offboarding: {counts}"

    # The immutable audit log is RETAINED — incl. the earlier event AND the offboarding event.
    actions = {a["action"] for a in repository.fetch_audit("tenant-a", limit=50)}
    assert "tenant_offboarded" in actions
    assert "case_viewed" in actions

    # Tenant B is completely untouched (structural RLS scoping, not a WHERE clause we could forget).
    assert repository.count_tenant_data_rows("tenant-b")["cases"] == 1

    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("select deleted_at from tenants where id = 'tenant-a'")
        assert cur.fetchone()[0] is not None  # tombstoned
        cur.execute("select deleted_at from tenants where id = 'tenant-b'")
        assert cur.fetchone()[0] is None


def test_offboarding_cannot_delete_audit_rows_via_the_app_role(db, seed_tenants):
    repository.record_audit("tenant-a", actor="x", action="pre_existing_event", target="z")
    repository.purge_tenant("tenant-a", actor="operator:test")
    # audit_log is NOT in TENANT_DATA_TABLES, and the append-only trigger blocks deletion anyway.
    assert "audit_log" not in repository.TENANT_DATA_TABLES
    remaining = {a["action"] for a in repository.fetch_audit("tenant-a", limit=10)}
    assert {"pre_existing_event", "tenant_offboarded"} <= remaining


# --- Access review -------------------------------------------------------------------------------


def test_access_review_lists_members_roles_and_last_activity_tenant_scoped(db, seed_tenants):
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into tenant_users (tenant_id, email, role) values "
            "('tenant-a', 'analyst@acme', 'client'), "
            "('tenant-a', 'approver@acme', 'client_approver'), "
            "('tenant-b', 'other@globex', 'client')"
        )
    repository.record_audit("tenant-a", actor="approver@acme", action="action_approved", target="x")

    rows = repository.list_access_review("tenant-a")
    by_email = {r["email"]: r for r in rows}

    assert set(by_email) == {"analyst@acme", "approver@acme"}  # no tenant-b member leaks in
    assert by_email["approver@acme"]["role"] == "client_approver"
    assert by_email["approver@acme"]["last_activity_at"] is not None  # derived from audit
    assert by_email["analyst@acme"]["last_activity_at"] is None  # no activity yet


# --- AI decision records (ISO 42001 traceability) ------------------------------------------------


def test_ai_decision_records_capture_verdict_human_actions_and_feedback(db, seed_tenants):
    now = datetime.now(UTC)
    triage = {"verdict_source": "llm_enriched", "is_true_positive": True, "confidence": 0.82}
    cid = _insert_case(db, "tenant-a", created_at=now, dedup="dk1", triage=triage)
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into response_actions (tenant_id, case_id, type, target_entity, status, "
            "recommended_by, decided_by, decided_at) values "
            "('tenant-a', %s, 'revoke_session', 'admin@x', 'approved', 'engine:deterministic', "
            "'approver@acme', now())",
            (cid,),
        )
        cur.execute(
            "insert into feedback_signals (tenant_id, dedup_key, is_true_positive, submitted_by) "
            "values ('tenant-a', 'dk1', true, 'analyst@acme')"
        )
        cur.execute(
            "insert into cases (id, tenant_id, dedup_key, title, status, created_at, updated_at) "
            "values (%s, 'tenant-b', 'dkb', 'decoy', 'needs_confirmation', now(), now())",
            (uuid4(),),
        )

    records = list(repository.iter_ai_decision_records("tenant-a"))
    assert len(records) == 1  # tenant-scoped: the tenant-b case is not visible
    rec = records[0]
    assert rec["verdict_source"] == "llm_enriched"
    assert rec["ai_is_true_positive"] == "true"
    assert rec["ai_confidence"] == "0.82"
    assert len(rec["human_actions"]) == 1
    assert rec["human_actions"][0]["decided_by"] == "approver@acme"  # a HUMAN approved, not the AI
    assert len(rec["human_feedback"]) == 1
    assert rec["human_feedback"][0]["is_true_positive"] is True
    assert repository.count_ai_decision_records("tenant-a") == 1
