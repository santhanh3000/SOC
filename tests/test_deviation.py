from __future__ import annotations

from datetime import UTC, datetime

from core.baseline.deviation import Activity, activity_from_alerts, evaluate
from core.baseline.profiles import EntityProfile
from core.schema import Alert, Entity, EntityType, Severity


def _mature_profile() -> EntityProfile:
    return EntityProfile(
        tenant_id="t1",
        entity_type=EntityType.account,
        entity="jdoe",
        event_count=20.0,
        countries={"DE": 20.0},
        asns={"3320": 20.0},
        ips={"1.1.1.1": 20.0},
        hours={str(h): 2.0 for h in range(8, 18)},
    )


def test_known_normal_activity_scores_zero():
    result = evaluate(
        _mature_profile(),
        Activity(EntityType.account, "jdoe", country="DE", asn="3320", ip="1.1.1.1", hour=9),
    )
    assert result.score == 0.0
    assert all(not signal.abnormal for signal in result.breakdown)


def test_clear_anomaly_scores_high_with_breakdown():
    result = evaluate(
        _mature_profile(),
        Activity(EntityType.account, "jdoe", country="BR", asn="99999", ip="9.9.9.9", hour=3),
    )
    assert result.score > 0.7
    abnormal = {s.feature for s in result.breakdown if s.abnormal}
    assert {"country", "asn", "ip", "hour"} <= abnormal
    assert result.confidence == 1.0  # mature baseline
    assert result.weighted_score == result.score


def test_cold_start_downweights_deviation():
    immature = EntityProfile(
        tenant_id="t1",
        entity_type=EntityType.account,
        entity="jdoe",
        event_count=2.0,
        countries={"DE": 2.0},
    )
    result = evaluate(immature, Activity(EntityType.account, "jdoe", country="BR"))
    assert result.score > 0  # country is abnormal
    assert result.confidence == 0.2  # 2 / MATURE_EVENTS(10)
    assert result.weighted_score < result.score  # immaturity down-weights it
    assert any("immature" in signal.reason for signal in result.breakdown)


def test_activity_extracted_from_alert():
    alert = Alert(
        tenant_id="t1",
        source="azure_sentinel",
        source_alert_id="A-1",
        title="Suspicious sign-in",
        severity=Severity.high,
        created_at=datetime(2026, 5, 1, 3, 0, tzinfo=UTC),
        entities=[
            Entity(type=EntityType.account, value="jdoe"),
            Entity(
                type=EntityType.ip, value="9.9.9.9", attributes={"country": "BR", "asn": "99999"}
            ),
        ],
    )
    activity = activity_from_alerts([alert])
    assert activity is not None
    assert activity.entity == "jdoe" and activity.entity_type is EntityType.account
    assert activity.country == "BR" and activity.asn == "99999" and activity.ip == "9.9.9.9"
    assert activity.hour == 3
