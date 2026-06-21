from __future__ import annotations

from datetime import UTC, datetime

from core.schema import Alert, DeviationResult, DeviationSignal, Entity, EntityType, Severity
from core.triage.engine import build_cases
from core.triage.features import compute_features
from core.triage.scoring import score_case


def _alert(*, sev=Severity.medium) -> Alert:
    return Alert(
        tenant_id="t1",
        source="azure_sentinel",
        source_alert_id="A-1",
        title="Suspicious sign-in",
        severity=sev,
        created_at=datetime(2026, 5, 1, 3, 0, tzinfo=UTC),
        entities=[Entity(type=EntityType.account, value="jdoe")],
    )


def _high_deviation() -> DeviationResult:
    return DeviationResult(
        entity_type=EntityType.account,
        entity="jdoe",
        score=0.9,
        confidence=1.0,
        weighted_score=0.9,
        breakdown=[DeviationSignal(feature="country", observed="BR", abnormal=True, reason="new")],
    )


def test_deviation_raises_score_and_appears_in_breakdown():
    features = compute_features([_alert(sev=Severity.medium)])
    base_score, _ = score_case(features)
    raised_score, breakdown = score_case(features, deviation=_high_deviation())
    assert raised_score > base_score
    assert any(c.rule_id == "baseline_deviation" for c in breakdown)


def test_deviation_never_mints_a_standalone_case():
    # No alerts -> no cases, regardless of any deviation. Deviation only amplifies (not alerts).
    assert build_cases([], deviation_for=lambda _group: _high_deviation()) == []


def test_build_cases_applies_deviation_to_the_case():
    cases = build_cases([_alert()], deviation_for=lambda _group: _high_deviation())
    assert len(cases) == 1
    rule_ids = {c.rule_id for c in cases[0].triage.score_breakdown}
    assert "baseline_deviation" in rule_ids
