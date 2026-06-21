from __future__ import annotations

from datetime import UTC, datetime

import pytest

from core.schema import Alert, CaseStatus, Severity
from core.triage.engine import build_cases
from db.repository import get_cases, save_case

pytestmark = pytest.mark.db


def _case_for(tenant: str):
    alert = Alert(
        tenant_id=tenant,
        source="azure_sentinel",
        source_alert_id=f"{tenant}-1",
        title="Test alert",
        severity=Severity.high,
        created_at=datetime(2026, 5, 22, 12, 0, tzinfo=UTC),
    )
    return build_cases([alert])[0]


def test_save_and_get_case_roundtrip(seed_tenants):
    save_case(_case_for("tenant-a"))
    cases = get_cases("tenant-a")
    assert len(cases) == 1
    case = cases[0]
    assert case.status is CaseStatus.needs_confirmation
    assert case.severity is Severity.high
    assert case.triage is not None and case.triage.score == 50.0
    assert case.source_refs[0].source_alert_id == "tenant-a-1"  # pivot data persisted


def test_case_upsert_is_idempotent(seed_tenants):
    case = _case_for("tenant-a")
    save_case(case)
    save_case(case)  # same dedup_key
    assert len(get_cases("tenant-a")) == 1


def test_case_rls_isolation(seed_tenants):
    save_case(_case_for("tenant-a"))
    save_case(_case_for("tenant-b"))
    assert {c.tenant_id for c in get_cases("tenant-a")} == {"tenant-a"}
    assert {c.tenant_id for c in get_cases("tenant-b")} == {"tenant-b"}
