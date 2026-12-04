"""RLS backstop on the tenant membership registry (migration 0022).

`tenant_users` governs WHO may act in a tenant and at WHAT role, so it needs the same database-level
isolation as tenant data — but it is also read PRE-AUTH at sign-in, which is why it gets a third,
single-purpose policy. These tests prove all three paths behave, and — most importantly — that the
pre-auth grant is NARROW: it can resolve an identity and nothing else.

Real Postgres, RLS FORCEd, running as the least-privilege app role. No Anthropic API calls.
"""

from __future__ import annotations

import psycopg
import pytest

from db import repository
from db.session import auth_lookup_transaction, operator_transaction, tenant_transaction


@pytest.fixture
def members(db: str, seed_tenants: list[str]) -> None:
    repository.provision_tenant_user("tenant-a", "analyst@acme.com", "client")
    repository.provision_tenant_user("tenant-a", "approver@acme.com", "client_approver")
    repository.provision_tenant_user("tenant-b", "other@globex.com", "client")


def test_a_tenant_context_sees_only_its_own_members(members):
    assert {u["email"] for u in repository.list_tenant_users("tenant-a")} == {
        "analyst@acme.com",
        "approver@acme.com",
    }
    assert {u["email"] for u in repository.list_tenant_users("tenant-b")} == {"other@globex.com"}


def test_rls_blocks_a_cross_tenant_read_even_without_a_where_clause(members):
    """The DB backstop, not the query, is what confines this — so drop the WHERE clause entirely."""
    with tenant_transaction("tenant-a") as cur:
        cur.execute("select email from tenant_users")  # deliberately unscoped
        emails = {r["email"] for r in cur.fetchall()}
    assert emails == {"analyst@acme.com", "approver@acme.com"}
    assert "other@globex.com" not in emails


def test_rls_blocks_a_cross_tenant_write(members):
    """A tenant context cannot plant a member into another tenant (policy `with check`)."""
    with pytest.raises(psycopg.errors.Error), tenant_transaction("tenant-a") as cur:
        cur.execute(
            "insert into tenant_users (tenant_id, email, role) values (%s, %s, %s)",
            ("tenant-b", "attacker@evil.com", "client_approver"),
        )
    # tenant-b is untouched.
    assert {u["email"] for u in repository.list_tenant_users("tenant-b")} == {"other@globex.com"}


def test_operator_context_reads_across_tenants(members):
    with operator_transaction() as cur:
        cur.execute("select email from tenant_users")
        emails = {r["email"] for r in cur.fetchall()}
    assert {"analyst@acme.com", "other@globex.com"} <= emails


def test_signin_identity_resolution_still_works(members):
    """The pre-auth path must keep working — this is the sign-in lookup."""
    row = repository.find_tenant_user("approver@acme.com")
    assert row is not None
    assert row["tenant_id"] == "tenant-a" and row["role"] == "client_approver"
    assert repository.find_tenant_user("nobody@nowhere.com") is None


def test_the_preauth_grant_is_narrow_and_cannot_read_tenant_data(members, db):
    """The security property that makes the auth_lookup policy acceptable.

    It is SELECT-only on tenant_users. It must confer NO visibility on actual tenant data, so a
    compromised/misused pre-auth context cannot enumerate cases, alerts or credentials.
    """
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into cases (tenant_id, dedup_key, title, status) "
            "values ('tenant-a', 'dk-secret', 'confidential case', 'needs_confirmation')"
        )
        cur.execute(
            "insert into alerts (tenant_id, source, source_alert_id, title, severity) "
            "values ('tenant-a', 'azure_sentinel', 'a-secret', 'confidential alert', 'high')"
        )

    with auth_lookup_transaction() as cur:
        cur.execute("select count(*) as n from cases")
        assert cur.fetchone()["n"] == 0, "pre-auth grant must not expose cases"
        cur.execute("select count(*) as n from alerts")
        assert cur.fetchone()["n"] == 0, "pre-auth grant must not expose alerts"
        cur.execute("select count(*) as n from audit_log")
        assert cur.fetchone()["n"] == 0, "pre-auth grant must not expose the audit log"
        # ...but it CAN do its one job.
        cur.execute("select count(*) as n from tenant_users")
        assert cur.fetchone()["n"] == 3


def test_the_preauth_grant_is_read_only(members):
    """SELECT-only: the policy grants no INSERT/UPDATE/DELETE, so escalation via this path fails."""
    with pytest.raises(psycopg.errors.Error), auth_lookup_transaction() as cur:
        cur.execute(
            "insert into tenant_users (tenant_id, email, role) values (%s, %s, %s)",
            ("tenant-a", "escalate@evil.com", "client_approver"),
        )
