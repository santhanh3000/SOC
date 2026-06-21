from __future__ import annotations

import psycopg
import pytest

from core.schema import Alert, Severity
from db.repository import get_alerts, save_alert

pytestmark = pytest.mark.db

APP_ROLE = "aisoc_app"


def _alert(tenant: str, source_alert_id: str) -> Alert:
    return Alert(
        tenant_id=tenant,
        source="azure_sentinel",
        source_alert_id=source_alert_id,
        title="t",
        severity=Severity.high,
    )


def test_tenant_cannot_read_another_tenants_alerts(seed_tenants):
    save_alert(_alert("tenant-a", "A-1"))
    save_alert(_alert("tenant-b", "B-1"))
    assert {a.source_alert_id for a in get_alerts("tenant-a")} == {"A-1"}
    assert {a.source_alert_id for a in get_alerts("tenant-b")} == {"B-1"}


def test_missing_tenant_scope_denies_all(db, seed_tenants):
    """With RLS enforced and no app.current_tenant set, the policy matches no rows."""
    save_alert(_alert("tenant-a", "A-1"))
    with psycopg.connect(db) as conn, conn.cursor() as cur:
        cur.execute(f"set local role {APP_ROLE}")  # non-superuser -> RLS applies
        cur.execute("select count(*) from alerts")
        (count,) = cur.fetchone()
    assert count == 0
