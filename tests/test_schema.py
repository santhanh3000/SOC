from __future__ import annotations

from datetime import datetime
from uuid import UUID

from core.schema import (
    Alert,
    AlertStatus,
    Case,
    CaseStatus,
    Entity,
    EntityType,
    Indicator,
    IndicatorType,
    Severity,
)


def test_alert_minimal_valid():
    alert = Alert(
        tenant_id="t1",
        source="azure_sentinel",
        source_alert_id="SIG-1",
        title="Suspicious sign-in",
        severity=Severity.high,
    )
    assert isinstance(alert.id, UUID)
    assert alert.status is AlertStatus.new
    assert alert.received_at.tzinfo is not None  # timezone-aware
    assert alert.entities == []


def test_alert_preserves_pivot_data_and_raw():
    raw = {"vendor": "Microsoft Sentinel", "SystemAlertId": "SIG-1"}
    alert = Alert(
        tenant_id="t1",
        source="azure_sentinel",
        source_alert_id="SIG-1",
        source_query="SecurityAlert | where AlertName == 'x'",
        title="Suspicious sign-in",
        severity=Severity.medium,
        entities=[Entity(type=EntityType.ip, value="203.0.113.42")],
        indicators=[Indicator(type=IndicatorType.ipv4, value="203.0.113.42")],
        raw=raw,
    )
    assert alert.source_alert_id == "SIG-1"
    assert alert.source_query.startswith("SecurityAlert")
    assert alert.raw == raw
    assert alert.entities[0].value == "203.0.113.42"
    assert alert.indicators[0].type is IndicatorType.ipv4


def test_case_groups_alerts_with_forward_fields_unset():
    case = Case(tenant_id="t1", title="Correlated sign-in case")
    assert case.status is CaseStatus.open
    assert case.alert_ids == []
    assert case.triage is None  # populated in Phase 2
    assert case.timeline == []  # populated in Phase 3
    assert isinstance(case.created_at, datetime)
