from __future__ import annotations

import pytest

from core.config import get_settings
from core.pipeline import ingest_sentinel
from db.repository import fetch_audit, get_alerts

pytestmark = pytest.mark.db


@pytest.fixture
def replay_mode(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_replay_ingest_persists_canonical_alerts(db, seed_tenants, replay_mode):
    result = ingest_sentinel("tenant-a")
    assert (result.saved, result.skipped) == (3, 0)

    alerts = get_alerts("tenant-a")
    assert len(alerts) == 3
    assert all(a.source == "azure_sentinel" for a in alerts)
    # pivot data survived ingest -> normalize -> persist -> reload
    assert all(a.source_alert_id for a in alerts)
    assert any(a.source_query for a in alerts)

    ingested = [a for a in fetch_audit("tenant-a") if a["action"] == "alert_ingested"]
    assert len(ingested) == 3


def test_replay_ingest_is_idempotent(db, seed_tenants, replay_mode):
    ingest_sentinel("tenant-a")
    ingest_sentinel("tenant-a")
    assert len(get_alerts("tenant-a")) == 3


def test_ingest_isolates_to_requested_tenant(db, seed_tenants, replay_mode):
    ingest_sentinel("tenant-a")
    assert len(get_alerts("tenant-a")) == 3
    assert get_alerts("tenant-b") == []
