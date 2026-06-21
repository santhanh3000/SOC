"""Feedback loop (Phase 8, Part C): per-tenant, transparent, no cross-tenant learning."""

from __future__ import annotations

import pytest

from core.feedback import record_feedback
from core.schema import (
    Alert,
    Case,
    Entity,
    EntityType,
    Indicator,
    IndicatorType,
    Priority,
    Severity,
    TriageVerdict,
)
from core.triage.engine import triage_deterministic
from db.repository import get_case, get_confirmed_false_positive_keys, get_profile, save_case


def test_confirmed_false_positive_suppresses_score_transparently():
    # No DB: a confirmed-FP pattern re-triages far down the scale, shown in the breakdown.
    alert = Alert(
        tenant_id="t",
        source="azure_sentinel",
        source_alert_id="a1",
        title="x",
        severity=Severity.high,
    )
    normal = triage_deterministic([alert])
    suppressed = triage_deterministic([alert], suppressed=True)
    assert normal.severity is Severity.high
    assert suppressed.severity is not Severity.high  # dropped by the suppression
    assert any(c.rule_id == "confirmed_false_positive" for c in suppressed.score_breakdown)


def _seed_case(tenant: str, *, dedup_key: str = "dk-1") -> Case:
    case = Case(
        tenant_id=tenant,
        title="case",
        severity=Severity.high,
        priority=Priority.p2,
        entities=[Entity(type=EntityType.account, value="jdoe@contoso.com")],
        indicators=[Indicator(type=IndicatorType.ipv4, value="203.0.113.5")],
        triage=TriageVerdict(
            severity=Severity.high, priority=Priority.p2, score=50.0, dedup_key=dedup_key
        ),
    )
    save_case(case)
    return case


@pytest.mark.db
def test_record_feedback_persists_verdict_and_signal(db, seed_tenants):
    case = _seed_case("tenant-a")
    record_feedback("tenant-a", case.id, is_true_positive=False, submitted_by="ops")

    reloaded = get_case("tenant-a", case.id)
    assert reloaded.feedback is not None
    assert reloaded.feedback.is_true_positive is False
    assert get_confirmed_false_positive_keys("tenant-a") == {"dk-1"}


@pytest.mark.db
def test_benign_feedback_reinforces_the_baseline(db, seed_tenants):
    case = _seed_case("tenant-a")
    record_feedback("tenant-a", case.id, is_true_positive=False, submitted_by="ops")
    # The case's IoC is now folded into the entity baseline (lowers future deviation).
    profile = get_profile("tenant-a", EntityType.account, "jdoe@contoso.com")
    assert profile is not None
    assert "203.0.113.5" in profile.ips


@pytest.mark.db
def test_feedback_is_strictly_per_tenant(db, seed_tenants):
    case = _seed_case("tenant-a", dedup_key="shared-key")
    record_feedback("tenant-a", case.id, is_true_positive=False, submitted_by="ops")
    # tenant-b sees none of tenant-a's feedback — no cross-tenant learning (CLAUDE.md §7).
    assert get_confirmed_false_positive_keys("tenant-b") == set()
