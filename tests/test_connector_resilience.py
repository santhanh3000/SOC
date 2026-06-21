"""Connector outage resilience (OPERATIONAL_HARDENING §2) — proven with SIMULATED failures.

A down/throttled connector is marked unhealthy, other tenants/sources keep running, an operator
alert is raised after repeated failures and auto-resolved on recovery, and retries never duplicate
alerts. A systemic DB outage aborts the run loudly. No real connector and NO API calls — the
connector is a fake whose fetch raises, and the DB outage is the patched ``_raw_connect`` seam.
"""

from __future__ import annotations

import psycopg
import pytest

import db.session as session
from connectors.health import ConnectorThrottled, ConnectorUnavailable
from core.config import get_settings
from core.normalize.sentinel import SentinelNormalizer
from core.pipeline import ingest, ingest_sentinel
from db.repository import (
    get_alerts,
    get_connector_health,
    list_operator_alerts,
)
from db.session import DatabaseUnavailable

pytestmark = pytest.mark.db

SOURCE = "azure_sentinel"


@pytest.fixture
def replay(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _reset_db_circuit():
    # The systemic-outage test trips the process-wide DB circuit; reset around every test so it can
    # never leak into another test.
    session.reset_db_breaker()
    yield
    session.reset_db_breaker()


class FakeConnector:
    """A connector whose pull either yields canned alerts or raises a chosen error."""

    def __init__(self, *, source=SOURCE, alerts=None, error=None):
        self.source = source
        self._alerts = alerts or []
        self._error = error

    def fetch_new_alerts(self, *, since=None):
        if self._error is not None:
            raise self._error
        return list(self._alerts)


def _health(tenant: str, source: str = SOURCE) -> dict | None:
    return next((r for r in get_connector_health(tenant) if r["source"] == source), None)


def test_down_connector_marks_source_unhealthy_without_crashing(db, seed_tenants):
    result = ingest(
        "tenant-a",
        connector=FakeConnector(error=ConnectorUnavailable("connection refused")),
        normalizer=SentinelNormalizer(),
    )
    assert result.healthy is False  # degraded, not crashed
    assert result.saved == 0 and result.error
    row = _health("tenant-a")
    assert row is not None and row["status"] == "down"
    assert row["consecutive_failures"] >= 1


def test_throttled_connector_is_classified_throttled(db, seed_tenants):
    ingest(
        "tenant-a",
        connector=FakeConnector(error=RuntimeError("Log Analytics query failed (HTTP 429).")),
        normalizer=SentinelNormalizer(),
    )
    row = _health("tenant-a")
    assert row is not None and row["status"] == "throttled"


def test_one_tenants_outage_does_not_stop_another(db, seed_tenants, replay):
    # tenant-a's connector is down...
    bad = ingest(
        "tenant-a",
        connector=FakeConnector(error=ConnectorUnavailable("down")),
        normalizer=SentinelNormalizer(),
    )
    assert bad.healthy is False
    # ...tenant-b still ingests normally from replay fixtures.
    good = ingest_sentinel("tenant-b")
    assert good.healthy is True and good.saved > 0
    assert len(get_alerts("tenant-b")) > 0
    assert _health("tenant-b")["status"] == "healthy"


def test_alert_raised_after_threshold_then_resolved_on_recovery(db, seed_tenants, replay):
    down = FakeConnector(error=ConnectorThrottled("429 too many requests"))
    for _ in range(3):  # CONNECTOR_ALERT_THRESHOLD
        ingest("tenant-a", connector=down, normalizer=SentinelNormalizer())
    open_alerts = list_operator_alerts(status="open")
    connector_alerts = [
        a for a in open_alerts if a["kind"] == "connector_down" and a["tenant_id"] == "tenant-a"
    ]
    assert connector_alerts, "a connector_down alert should be raised after repeated failures"
    assert connector_alerts[0]["severity"] == "critical"

    # The source recovers: a successful pull marks it healthy AND auto-resolves the alert.
    recovered = ingest_sentinel("tenant-a")
    assert recovered.healthy is True
    assert _health("tenant-a")["status"] == "healthy"
    still_open = [
        a
        for a in list_operator_alerts(status="open")
        if a["kind"] == "connector_down" and a["tenant_id"] == "tenant-a"
    ]
    assert not still_open, "the connector_down alert should auto-resolve once the source recovers"


def test_reingest_is_idempotent_no_duplicate_alerts(db, seed_tenants, replay):
    first = ingest_sentinel("tenant-a")
    count_after_first = len(get_alerts("tenant-a", limit=500))
    ingest_sentinel("tenant-a")  # simulate a retry of the same window
    count_after_second = len(get_alerts("tenant-a", limit=500))
    assert first.saved > 0
    assert count_after_first == count_after_second  # upsert on source_alert_id — no duplicates


def test_systemic_db_outage_aborts_the_run_loudly(db, seed_tenants, replay, monkeypatch):
    # Once fixtures are pulled, every persist hits a down DB → the run aborts with the typed error
    # rather than silently skipping the whole batch.
    monkeypatch.setattr(
        session, "_raw_connect", lambda: (_ for _ in ()).throw(psycopg.OperationalError("db down"))
    )
    with pytest.raises(DatabaseUnavailable):
        ingest_sentinel("tenant-a")
