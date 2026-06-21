from __future__ import annotations

import pytest

from connectors.aws_securityhub import AwsSecurityHubConnector
from core.normalize.aws_securityhub import AwsSecurityHubNormalizer
from core.normalize.base import NormalizationError
from core.schema import EntityType, IndicatorType, Severity

NORM = AwsSecurityHubNormalizer()


def _fixtures_by_title() -> dict[str, dict]:
    raws = list(AwsSecurityHubConnector(replay=True).fetch_new_alerts())
    return {raw["Title"]: raw for raw in raws}


def test_normalizes_every_fixture():
    raws = list(AwsSecurityHubConnector(replay=True).fetch_new_alerts())
    assert len(raws) == 3
    for raw in raws:
        alert = NORM.normalize(raw, tenant_id="t1")
        assert alert.source == "aws_securityhub"
        assert alert.source_alert_id == raw["Id"]  # finding ARN is the pivot key
        assert alert.source_product  # which detector fired is captured
        assert alert.raw == raw


def test_guardduty_ec2_entities_and_remote_ioc():
    alert = NORM.normalize(
        _fixtures_by_title()["SSH brute force attacks against i-0a1b2c3d4e5f."], tenant_id="t1"
    )
    assert alert.severity is Severity.high
    assert alert.source_product == "GuardDuty"
    assert any(e.type is EntityType.host for e in alert.entities)
    # remote attacker IP lifted from GuardDuty ProductFields
    assert any(
        i.type is IndicatorType.ipv4 and i.value == "198.51.100.42" for i in alert.indicators
    )


def test_iam_credential_exposure_maps_identity_and_account():
    alert = NORM.normalize(
        _fixtures_by_title()["Credentials for IAM user alice exfiltrated and used externally."],
        tenant_id="t1",
    )
    assert alert.severity is Severity.critical
    assert any(e.type is EntityType.account and e.value == "alice" for e in alert.entities)
    assert any(e.type is EntityType.identity for e in alert.entities)
    assert any(i.value == "203.0.113.9" for i in alert.indicators)


def test_s3_public_access_bucket_entity_and_product():
    alert = NORM.normalize(
        _fixtures_by_title()["S3 bucket should prohibit public read access"], tenant_id="t1"
    )
    assert alert.severity is Severity.medium
    assert alert.source_product == "Security Hub"
    assert any(
        e.type is EntityType.asset and e.value.endswith("acme-customer-exports")
        for e in alert.entities
    )


def test_severity_falls_back_to_normalized_score():
    raw = {"Id": "x", "Title": "t", "Severity": {"Normalized": 95}}
    assert NORM.normalize(raw, tenant_id="t1").severity is Severity.critical


def test_missing_id_raises():
    with pytest.raises(NormalizationError):
        NORM.normalize({"Title": "no id"}, tenant_id="t1")
