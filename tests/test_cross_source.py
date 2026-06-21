"""Cross-source tests: Sentinel and AWS findings must coexist as uniform canonical rows."""

from __future__ import annotations

import pytest

from core.config import get_settings
from core.pipeline import ingest_aws_securityhub, ingest_sentinel
from db.repository import get_alerts

pytestmark = pytest.mark.db


@pytest.fixture
def replay_mode(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_sentinel_and_aws_coexist_as_uniform_rows(db, seed_tenants, replay_mode):
    ingest_sentinel("tenant-a")
    ingest_aws_securityhub("tenant-a")

    alerts = get_alerts("tenant-a", limit=100)
    assert len(alerts) == 6  # 3 Sentinel + 3 AWS
    # queried the same way, same model, regardless of origin
    assert {a.source for a in alerts} == {"azure_sentinel", "aws_securityhub"}
    assert all(a.tenant_id == "tenant-a" for a in alerts)
    assert all(a.source_alert_id for a in alerts)
    assert all(a.source_product for a in alerts)


def test_rls_isolation_holds_with_mixed_sources(db, seed_tenants, replay_mode):
    ingest_sentinel("tenant-a")
    ingest_aws_securityhub("tenant-b")

    assert {a.source for a in get_alerts("tenant-a")} == {"azure_sentinel"}
    assert {a.source for a in get_alerts("tenant-b")} == {"aws_securityhub"}
