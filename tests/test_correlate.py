from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from core.schema import Alert, Entity, EntityType, Severity
from core.triage.correlate import CorrelationConfig, correlate, dedup_key

_BASE = datetime(2026, 5, 22, 12, 0, tzinfo=UTC)


def _alert(sid, *, title="alert", source="src", entities=(), created=_BASE, tenant="tenant-a"):
    return Alert(
        tenant_id=tenant,
        source=source,
        source_alert_id=sid,
        title=title,
        severity=Severity.medium,
        created_at=created,
        entities=list(entities),
    )


def test_identical_alerts_share_dedup_key_and_collapse():
    host = [Entity(type=EntityType.host, value="h1")]
    a = _alert("A", title="brute force", entities=host)
    b = _alert("B", title="brute force", entities=host)
    assert dedup_key(a) == dedup_key(b)
    groups = correlate([a, b])
    assert len(groups) == 1
    assert len(groups[0]) == 2


def test_related_alerts_correlate_on_shared_entity():
    a = _alert("A", title="alert one", entities=[Entity(type=EntityType.host, value="h9")])
    b = _alert(
        "B",
        title="alert two",
        entities=[Entity(type=EntityType.host, value="h9")],
        created=_BASE + timedelta(minutes=30),
    )
    assert dedup_key(a) != dedup_key(b)  # different titles -> not identical
    groups = correlate([a, b])
    assert len(groups) == 1 and len(groups[0]) == 2


def test_unrelated_alerts_stay_separate():
    a = _alert("A", title="one", entities=[Entity(type=EntityType.host, value="h1")])
    b = _alert("B", title="two", entities=[Entity(type=EntityType.ip, value="9.9.9.9")])
    assert len(correlate([a, b])) == 2


def test_time_window_edge_keeps_far_apart_alerts_separate():
    cfg = CorrelationConfig(window=timedelta(minutes=30), dedup_bucket=timedelta(minutes=10))
    ip = [Entity(type=EntityType.ip, value="9.9.9.9")]
    a = _alert("A", title="one", entities=ip, created=_BASE)
    b = _alert("B", title="two", entities=ip, created=_BASE + timedelta(minutes=60))
    assert len(correlate([a, b], cfg)) == 2  # 60min apart > 30min window


def test_correlate_rejects_mixed_tenants():
    with pytest.raises(ValueError, match="single tenant"):
        correlate([_alert("A", tenant="tenant-a"), _alert("B", tenant="tenant-b")])
