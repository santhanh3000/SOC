"""Database outage resilience (OPERATIONAL_HARDENING §2) — proven with SIMULATED failures.

No real database is taken down: the single ``_raw_connect`` seam is patched to raise transient
psycopg errors so we can assert bounded retry, fail-fast circuit behaviour, typed errors, and a
non-raising health probe — with NO API calls and (mostly) no DB.
"""

from __future__ import annotations

import psycopg
import pytest

import db.session as session
from core.config import get_settings
from db.session import DatabaseUnavailable, check_health, connect


@pytest.fixture(autouse=True)
def _fast_db_resilience(monkeypatch):
    # Make retries instant and the circuit trip quickly, so the simulated-failure tests are fast
    # and deterministic. Reset the process circuit + settings cache around every test.
    monkeypatch.setenv("DB_BACKOFF_BASE", "0")
    monkeypatch.setenv("DB_MAX_RETRIES", "2")
    monkeypatch.setenv("DB_FAILURE_THRESHOLD", "2")
    get_settings.cache_clear()
    session.reset_db_breaker()
    yield
    get_settings.cache_clear()
    session.reset_db_breaker()


def test_connect_retries_a_transient_blip_then_succeeds(monkeypatch):
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise psycopg.OperationalError("connection refused")
        return "live-connection"  # stand-in; we only assert it is returned

    monkeypatch.setattr(session, "_raw_connect", flaky)
    assert connect() == "live-connection"
    assert calls["n"] == 3  # failed twice, succeeded on the third (within max_retries=2)


def test_persistent_outage_raises_typed_DatabaseUnavailable(monkeypatch):
    def always_down():
        raise psycopg.OperationalError("server closed the connection unexpectedly")

    monkeypatch.setattr(session, "_raw_connect", always_down)
    with pytest.raises(DatabaseUnavailable):  # NOT a raw psycopg error
        connect()


def test_circuit_opens_and_then_fails_fast_without_hitting_the_db(monkeypatch):
    calls = {"n": 0}

    def always_down():
        calls["n"] += 1
        raise psycopg.OperationalError("down")

    monkeypatch.setattr(session, "_raw_connect", always_down)
    # Two exhausted connect() calls reach the failure threshold (2) and open the circuit...
    for _ in range(2):
        with pytest.raises(DatabaseUnavailable):
            connect()
    hits_before = calls["n"]
    # ...so the next call fails FAST (circuit open) without touching the DB at all — no pile-up.
    with pytest.raises(DatabaseUnavailable):
        connect()
    assert calls["n"] == hits_before  # _raw_connect was NOT called again


def test_config_error_is_not_retried_and_not_masked(monkeypatch):
    # A missing DSN is a misconfiguration, not an outage: it must surface immediately as a plain
    # RuntimeError, never be retried or relabelled "unavailable".
    calls = {"n": 0}

    def boom():
        calls["n"] += 1
        raise RuntimeError("DATABASE_URL is not configured.")

    monkeypatch.setattr(session, "_raw_connect", boom)
    with pytest.raises(RuntimeError) as exc:
        connect()
    assert not isinstance(exc.value, DatabaseUnavailable)
    assert calls["n"] == 1  # tried once, not retried


def test_check_health_reports_unreachable_without_raising(monkeypatch):
    def always_down():
        raise psycopg.OperationalError("down")

    monkeypatch.setattr(session, "_raw_connect", always_down)
    health = check_health()
    assert health.reachable is False
    assert health.error  # carries the reason
    assert health.latency_ms is None


@pytest.mark.db
def test_check_health_reachable_against_real_db(db):
    # With a live (ephemeral) DB, the probe is green with a measured latency and a closed circuit.
    health = check_health()
    assert health.reachable is True
    assert health.latency_ms is not None and health.latency_ms >= 0
    assert health.circuit == "closed"
