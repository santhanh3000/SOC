"""Replay-mode end-to-end for baselining: event fixtures -> profiles -> deviation raises a case.

Deterministic, no network, no LLM.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from core.baseline.service import get_baseline_context, learn_baseline
from core.config import get_settings
from core.schema import Alert, Entity, EntityType, Indicator, IndicatorType, Severity
from core.triage.engine import triage_run
from db.repository import get_profile, save_alert

pytestmark = pytest.mark.db


@pytest.fixture
def replay_mode(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_learn_baseline_builds_mature_profile(db, seed_tenants, replay_mode):
    learned = learn_baseline("tenant-a")
    assert learned >= 1

    profile = get_profile("tenant-a", EntityType.account, "jdoe@contoso.com")
    assert profile is not None
    assert profile.maturity() == 1.0  # 11 sign-in fixtures >= MATURE_EVENTS
    assert "DE" in profile.countries


def test_entity_profiles_are_tenant_isolated(db, seed_tenants, replay_mode):
    learn_baseline("tenant-a")
    # tenant-b never learned -> cannot see tenant-a's behavioural profile (RLS + scoping)
    assert get_profile("tenant-b", EntityType.account, "jdoe@contoso.com") is None


def test_deviating_alert_elevates_case_score(db, seed_tenants, replay_mode):
    learn_baseline("tenant-a")  # jdoe's normal: country DE, business hours, known IPs

    # A sign-in for jdoe from a new country, new IP, off-hours -> should deviate strongly.
    save_alert(
        Alert(
            tenant_id="tenant-a",
            source="azure_sentinel",
            source_alert_id="DEV-1",
            title="Suspicious sign-in",
            severity=Severity.medium,
            created_at=datetime(2026, 5, 20, 3, 0, tzinfo=UTC),
            entities=[
                Entity(type=EntityType.account, value="jdoe@contoso.com"),
                Entity(
                    type=EntityType.ip,
                    value="45.45.45.45",
                    attributes={"country": "BR", "asn": "99999"},
                ),
            ],
            indicators=[Indicator(type=IndicatorType.ipv4, value="45.45.45.45")],
        )
    )

    cases = triage_run("tenant-a")
    case = next(c for c in cases if c.source_refs[0].source_alert_id == "DEV-1")
    rule_ids = {c.rule_id for c in case.triage.score_breakdown}
    assert "baseline_deviation" in rule_ids  # deviation amplified the deterministic score


def test_baseline_context_is_available_for_investigation(db, seed_tenants, replay_mode):
    learn_baseline("tenant-a")
    context = get_baseline_context("tenant-a", EntityType.account, "jdoe@contoso.com")
    assert context is not None
    assert "DE" in context["countries"]
    assert context["maturity"] == 1.0
