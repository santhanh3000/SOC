from __future__ import annotations

from datetime import UTC, datetime

from core.baseline.learn import apply_decay, build_profiles, update_profile
from core.baseline.profiles import EntityProfile
from core.normalize.events import normalize_event
from core.schema import EntityType, Event


def _signin(*, actor="jdoe", country="DE", asn="3320", ip="1.1.1.1", hour=9, tenant="t1") -> Event:
    return Event(
        tenant_id=tenant,
        source="azure_sentinel",
        event_type="signin",
        occurred_at=datetime(2026, 4, 1, hour, 0, tzinfo=UTC),
        actor_type=EntityType.account,
        actor=actor,
        country=country,
        asn=asn,
        ip=ip,
    )


def test_normalize_sentinel_signin():
    raw = {
        "TimeGenerated": "2026-04-01T09:00:00Z",
        "UserPrincipalName": "jdoe@contoso.com",
        "Location": "DE",
        "AutonomousSystemNumber": 3320,
        "IPAddress": "203.0.113.10",
        "AppDisplayName": "Office 365",
    }
    event = normalize_event(raw, source="azure_sentinel", tenant_id="t1")
    assert event is not None
    assert event.actor == "jdoe@contoso.com" and event.actor_type is EntityType.account
    assert event.country == "DE" and event.asn == "3320" and event.ip == "203.0.113.10"
    assert event.occurred_at.hour == 9


def test_normalize_aws_event():
    raw = {
        "eventTime": "2026-04-01T10:00:00Z",
        "userIdentity": {"userName": "alice"},
        "sourceIPAddress": "198.51.100.5",
        "awsRegion": "us-east-1",
        "eventName": "GetObject",
    }
    event = normalize_event(raw, source="aws_securityhub", tenant_id="t1")
    assert event is not None
    assert event.actor == "alice" and event.actor_type is EntityType.identity
    assert event.ip == "198.51.100.5" and event.service == "GetObject"


def test_normalize_bad_record_is_skipped():
    assert normalize_event({"nonsense": 1}, source="azure_sentinel", tenant_id="t1") is None


def test_build_profiles_counts_features():
    profiles = build_profiles(
        [
            _signin(country="DE", hour=9),
            _signin(country="DE", hour=10),
            _signin(country="US", hour=9),
        ]
    )
    profile = profiles[("t1", "account", "jdoe")]
    assert profile.event_count == 3
    assert profile.countries == {"DE": 2.0, "US": 1.0}
    assert set(profile.hours) == {"9", "10"}


def test_cross_tenant_isolation_in_learning():
    profiles = build_profiles(
        [_signin(tenant="t1", country="DE"), _signin(tenant="t2", country="BR")]
    )
    assert profiles[("t1", "account", "jdoe")].countries == {"DE": 1.0}
    assert profiles[("t2", "account", "jdoe")].countries == {"BR": 1.0}
    # one tenant's behaviour never leaks into the other's profile
    assert "BR" not in profiles[("t1", "account", "jdoe")].countries


def test_decay_reduces_old_weight():
    profile = EntityProfile(tenant_id="t1", entity_type=EntityType.account, entity="jdoe")
    update_profile(profile, _signin(country="DE"))
    assert profile.countries["DE"] == 1.0
    apply_decay(profile, 0.5)
    assert profile.countries["DE"] == 0.5
    assert profile.event_count == 0.5


def test_maturity_rises_then_caps():
    profile = EntityProfile(tenant_id="t1", entity_type=EntityType.account, entity="jdoe")
    for _ in range(5):
        update_profile(profile, _signin())
    assert profile.maturity() == 0.5  # 5 / MATURE_EVENTS(10)
    for _ in range(10):
        update_profile(profile, _signin())
    assert profile.maturity() == 1.0  # capped
