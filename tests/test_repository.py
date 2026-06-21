from __future__ import annotations

import pytest

from core.schema import Alert, Entity, EntityType, Severity
from db.repository import get_alerts, save_alert

pytestmark = pytest.mark.db


def _alert(
    tenant: str, source_alert_id: str = "S-1", *, title: str = "Test alert", **kwargs
) -> Alert:
    return Alert(
        tenant_id=tenant,
        source="azure_sentinel",
        source_alert_id=source_alert_id,
        title=title,
        severity=Severity.high,
        **kwargs,
    )


def test_save_and_get_roundtrip(seed_tenants):
    save_alert(_alert("tenant-a", entities=[Entity(type=EntityType.ip, value="203.0.113.5")]))
    alerts = get_alerts("tenant-a")
    assert len(alerts) == 1
    stored = alerts[0]
    assert stored.source_alert_id == "S-1"
    assert stored.severity is Severity.high
    assert stored.entities[0].value == "203.0.113.5"  # jsonb round-trips into the model


def test_upsert_is_idempotent(seed_tenants):
    save_alert(_alert("tenant-a", title="first"))
    save_alert(_alert("tenant-a", title="second"))
    alerts = get_alerts("tenant-a")
    assert len(alerts) == 1
    assert alerts[0].title == "second"
