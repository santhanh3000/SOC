from __future__ import annotations

import pytest

from core.config import get_settings
from core.pipeline import ingest_aws_securityhub
from db.repository import fetch_audit, get_alerts

pytestmark = pytest.mark.db


@pytest.fixture
def replay_mode(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_replay_aws_ingest_persists_canonical_alerts(db, seed_tenants, replay_mode):
    result = ingest_aws_securityhub("tenant-a")
    assert (result.saved, result.skipped) == (3, 0)

    alerts = get_alerts("tenant-a")
    assert len(alerts) == 3
    assert all(a.source == "aws_securityhub" for a in alerts)
    assert all(a.source_product for a in alerts)  # detector preserved through persistence

    ingested = [a for a in fetch_audit("tenant-a") if a["action"] == "alert_ingested"]
    assert len(ingested) == 3


def test_replay_aws_ingest_is_idempotent(db, seed_tenants, replay_mode):
    ingest_aws_securityhub("tenant-a")
    ingest_aws_securityhub("tenant-a")
    assert len(get_alerts("tenant-a")) == 3
