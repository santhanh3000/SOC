"""Hardening fixes from the adversarial review (DEOWL_REVIEW). All proven with mocks/static checks
and (for the DB-level controls) the ephemeral test database — NO paid API calls."""

from __future__ import annotations

import logging
import sys
from datetime import datetime

import psycopg
import pytest
from pydantic import ValidationError

from api.schemas import AutonomyGrantUpdate, FeedbackRequest, IngestRequest
from connectors.aws_securityhub.connector import _is_after as aws_is_after
from connectors.sentinel.connector import _is_after as sentinel_is_after
from core.observability import RedactingFormatter, redact
from core.report.mitre import technique_label, technique_name


# --- IB-01: timezone-naive `since` ----------------------------------------------------------------
def test_ingest_request_coerces_naive_since_to_utc():
    req = IngestRequest(tenant_id="t", since="2020-01-01T00:00:00")  # naive ISO string
    assert req.since is not None and req.since.tzinfo is not None


def test_connector_is_after_never_raises_on_naive_since():
    # An aware fixture timestamp vs a naive `since` used to raise an uncaught TypeError that aborted
    # the whole ingest run. Both connectors must now compare cleanly and return a bool.
    assert (
        sentinel_is_after({"TimeGenerated": "2024-01-01T00:00:00Z"}, datetime(2020, 1, 1)) is True
    )
    assert (
        sentinel_is_after({"TimeGenerated": "2019-01-01T00:00:00Z"}, datetime(2020, 1, 1)) is False
    )
    assert aws_is_after({"CreatedAt": "2024-01-01T00:00:00Z"}, datetime(2020, 1, 1)) is True


# --- IB-02 / IB-03: input bounds ------------------------------------------------------------------
def test_feedback_note_is_length_capped():
    FeedbackRequest(note="x" * 8000)  # at the cap is fine
    with pytest.raises(ValidationError):
        FeedbackRequest(note="x" * 8001)


def test_confidence_floor_must_be_in_range():
    AutonomyGrantUpdate(action_type="disable_user", confidence_floor=0.9)  # in range
    with pytest.raises(ValidationError):
        AutonomyGrantUpdate(action_type="disable_user", confidence_floor=5.0)
    with pytest.raises(ValidationError):
        AutonomyGrantUpdate(action_type="disable_user", confidence_floor=-0.5)


# --- ERR-SEC-01/02: redaction ---------------------------------------------------------------------
def test_redaction_covers_project_secret_names_and_dsn_passwords():
    assert "supersecret" not in redact("auth_jwt_secret=supersecret")
    assert "abc123" not in redact("connector_secret_key=abc123")
    assert "key-xyz" not in redact("anthropic_api_key=key-xyz")
    assert "ext-id" not in redact("aws_external_id: ext-id")
    dsn = "postgresql://app_user:hunter2@db.internal:5432/owlsoc"
    assert "hunter2" not in redact(dsn) and "[REDACTED]" in redact(dsn)
    # ordinary text untouched
    assert redact("ingest saved=5 skipped=0") == "ingest saved=5 skipped=0"


def test_redacting_formatter_scrubs_the_traceback():
    formatter = RedactingFormatter("%(message)s")
    try:
        raise ValueError("auth_jwt_secret=leaked-in-exception")
    except ValueError:
        record = logging.LogRecord("n", logging.ERROR, "f", 1, "boom", None, sys.exc_info())
    out = formatter.format(record)
    assert "leaked-in-exception" not in out  # the secret in the traceback is scrubbed


# --- AC-01: ATT&CK technique naming ---------------------------------------------------------------
def test_technique_label_names_techniques_without_fabricating():
    assert technique_label("T1110") == "T1110 — Brute Force"
    assert technique_label("T1110.001").startswith("T1110.001 — Brute Force")  # sub-technique
    assert technique_label("T1078", "Custom Name") == "T1078 — Custom Name"  # supplied name wins
    assert technique_label("T9999") == "T9999"  # unknown -> bare id, never a fabricated name
    assert technique_name("T1078") == "Valid Accounts"
    assert technique_name("T9999") is None


# --- COMP-02: audit log is append-only at the DB level --------------------------------------------
@pytest.mark.db
def test_audit_log_is_tamper_proof_even_under_a_privileged_connection(db, seed_tenants):
    from db.repository import record_audit
    from db.session import connect

    record_audit("tenant-a", actor="op", action="test_event", target="x")
    # A privileged (superuser/BYPASSRLS) connection bypasses RLS — the TRIGGER is what makes the
    # audit trail immutable. Both UPDATE and DELETE must RAISE.
    for statement in ("update audit_log set action = 'tampered'", "delete from audit_log"):
        conn = connect()
        try:
            with conn.cursor() as cur, pytest.raises(psycopg.errors.InsufficientPrivilege):
                cur.execute(statement)
            conn.rollback()
        finally:
            conn.close()


# --- COMP-04: the DB role used for tenant queries is not privileged -------------------------------
@pytest.mark.db
def test_effective_db_role_is_not_superuser_or_bypassrls(db):
    from db.session import effective_role_is_privileged

    privileged, role = effective_role_is_privileged()
    assert privileged is False  # the least-privilege app role — RLS isolation cannot be bypassed
    assert role  # a concrete role name was resolved
