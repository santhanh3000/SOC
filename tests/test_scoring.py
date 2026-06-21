from __future__ import annotations

from datetime import UTC, datetime

from core.schema import Alert, Entity, EntityType, Indicator, IndicatorType, Priority, Severity
from core.triage.features import compute_features
from core.triage.scoring import (
    build_next_steps,
    build_summary,
    priority_from,
    score_case,
    severity_from_score,
)

_T = datetime(2026, 5, 22, 12, 0, tzinfo=UTC)


def _alert(*, sev=Severity.medium, source="azure_sentinel", entities=(), indicators=(), sid="A"):
    return Alert(
        tenant_id="t1",
        source=source,
        source_alert_id=sid,
        title="Test alert",
        severity=sev,
        created_at=_T,
        entities=list(entities),
        indicators=list(indicators),
    )


def test_severity_rule_fires_and_contributes():
    features = compute_features([_alert(sev=Severity.high)])
    score, breakdown = score_case(features)
    assert score == 50.0
    assert {c.rule_id for c in breakdown} == {"severity_high"}
    # every contribution is explainable
    assert all(c.description and c.points for c in breakdown)


def test_privileged_identity_rule_fires():
    features = compute_features(
        [
            _alert(
                sev=Severity.medium, entities=[Entity(type=EntityType.account, value="admin@corp")]
            )
        ]
    )
    assert features.has_privileged_identity
    assert any(c.rule_id == "privileged_identity" for c in score_case(features)[1])


def test_external_vs_private_ip_detection():
    external = compute_features(
        [_alert(sev=Severity.low, indicators=[Indicator(type=IndicatorType.ipv4, value="8.8.8.8")])]
    )
    assert external.has_external_ip
    assert any(c.rule_id == "external_ip_indicator" for c in score_case(external)[1])

    private = compute_features(
        [
            _alert(
                sev=Severity.low, indicators=[Indicator(type=IndicatorType.ipv4, value="10.0.0.5")]
            )
        ]
    )
    assert not private.has_external_ip


def test_multi_alert_and_multi_source_rules():
    alerts = [
        _alert(sev=Severity.low, source="azure_sentinel", sid="A"),
        _alert(sev=Severity.low, source="aws_securityhub", sid="B"),
        _alert(sev=Severity.low, source="aws_securityhub", sid="C"),
    ]
    features = compute_features(alerts)
    fired = {c.rule_id for c in score_case(features)[1]}
    assert "multi_alert_correlation" in fired  # 3 alerts
    assert "multi_source_corroboration" in fired  # 2 sources


def test_score_to_severity_mapping():
    assert severity_from_score(80) is Severity.critical
    assert severity_from_score(50) is Severity.high
    assert severity_from_score(25) is Severity.medium
    assert severity_from_score(10) is Severity.low
    assert severity_from_score(0) is Severity.informational


def test_priority_escalates_with_blast_radius():
    plain = compute_features([_alert(sev=Severity.high)])
    assert priority_from(Severity.high, plain) is Priority.p2
    blast = compute_features(
        [
            _alert(
                sev=Severity.high, entities=[Entity(type=EntityType.account, value="administrator")]
            )
        ]
    )
    assert priority_from(Severity.high, blast) is Priority.p1


def test_summary_and_next_steps_are_templated():
    features = compute_features(
        [_alert(sev=Severity.high, entities=[Entity(type=EntityType.account, value="admin@corp")])]
    )
    summary = build_summary(features, Severity.high, Priority.p1)
    assert summary.startswith("High-severity case (P1)")
    assert "azure_sentinel" in summary  # source listed
    assert "privileged identity" in summary

    steps = build_next_steps(features)
    assert any("true or false positive" in step for step in steps)
    assert any("privileged" in step.lower() for step in steps)
