"""Self-health surface accuracy (OPERATIONAL_HARDENING §3) — healthy and simulated-failure states.

A degraded subsystem must show as degraded, not green. The DB outage is the patched ``_raw_connect``
seam; connector/alert state is written directly. No API calls.
"""

from __future__ import annotations

import psycopg
import pytest

import db.session as session
from core.config import get_settings
from core.health import system_health
from db.repository import raise_operator_alert, record_connector_attempt

pytestmark = pytest.mark.db


@pytest.fixture(autouse=True)
def _reset_db_circuit():
    session.reset_db_breaker()
    yield
    session.reset_db_breaker()


def test_system_health_is_green_when_everything_is_healthy(db, seed_tenants):
    health = system_health()
    assert health["database"]["status"] == "ok"
    assert health["database"]["reachable"] is True
    # scheduler is disabled by default (never-run is not penalised), no connectors recorded, no
    # alerts → the whole surface rolls up to ok.
    assert health["status"] == "ok"


def test_db_outage_shows_degraded_not_green(db, seed_tenants, monkeypatch):
    # Fail fast so the simulated outage is quick + deterministic.
    monkeypatch.setenv("DB_FAILURE_THRESHOLD", "1")
    monkeypatch.setenv("DB_MAX_RETRIES", "0")
    monkeypatch.setenv("DB_BACKOFF_BASE", "0")
    get_settings.cache_clear()
    session.reset_db_breaker()
    monkeypatch.setattr(
        session, "_raw_connect", lambda: (_ for _ in ()).throw(psycopg.OperationalError("down"))
    )
    health = system_health()
    assert health["database"]["status"] == "down"
    assert health["database"]["reachable"] is False
    assert health["status"] == "down"  # the worst subsystem dominates the roll-up


def test_unhealthy_connector_and_open_alert_are_surfaced(db, seed_tenants):
    record_connector_attempt("tenant-a", "azure_sentinel", ok=False, error="connection refused")
    raise_operator_alert(
        "connector_down",
        severity="critical",
        tenant_id="tenant-a",
        source="azure_sentinel",
        summary="Sentinel down for tenant-a",
    )
    health = system_health()
    assert any(u["source"] == "azure_sentinel" for u in health["connectors"]["unhealthy"])
    assert any(a["kind"] == "connector_down" for a in health["open_alerts"])
    assert health["status"] in ("degraded", "down")  # not green while a critical alert is open
