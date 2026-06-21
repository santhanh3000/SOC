from __future__ import annotations

import json
from datetime import UTC, datetime

from connectors.aws_securityhub import AwsSecurityHubConnector, build_findings_filter
from connectors.aws_securityhub.access import Boto3SecurityHubAccess


def test_replay_returns_all_fixtures():
    raws = list(AwsSecurityHubConnector(replay=True).fetch_new_alerts())
    assert len(raws) == 3
    assert all(isinstance(raw, dict) for raw in raws)


def test_replay_since_filter_excludes_older_findings():
    future = datetime(2030, 1, 1, tzinfo=UTC)
    assert list(AwsSecurityHubConnector(replay=True).fetch_new_alerts(since=future)) == []


def test_replay_skips_malformed_fixture(tmp_path):
    (tmp_path / "good.json").write_text(
        json.dumps({"Id": "G-1", "UpdatedAt": "2026-05-22T00:00:00Z"})
    )
    (tmp_path / "bad.json").write_text("{ not json")
    raws = list(AwsSecurityHubConnector(replay=True, fixtures_dir=tmp_path).fetch_new_alerts())
    assert [raw["Id"] for raw in raws] == ["G-1"]


def test_findings_filter_is_active_and_time_bounded():
    flt = build_findings_filter(datetime(2026, 5, 1, tzinfo=UTC))
    assert flt["RecordState"][0]["Value"] == "ACTIVE"
    assert "UpdatedAt" in flt


def test_boto3_access_assumes_role_with_external_id(monkeypatch):
    """The cross-account assume-role MUST send the external ID (confused-deputy defence)."""
    captured: dict = {}

    class FakePaginator:
        def paginate(self, **kwargs):
            captured["filters"] = kwargs.get("Filters")
            return iter([{"Findings": [{"Id": "F-1"}]}])

    class FakeSecurityHub:
        def get_paginator(self, _name):
            return FakePaginator()

    class FakeSts:
        def assume_role(self, **kwargs):
            captured["assume_role"] = kwargs
            return {
                "Credentials": {
                    "AccessKeyId": "AKIA",
                    "SecretAccessKey": "secret",
                    "SessionToken": "token",
                }
            }

    def fake_client(service, **_kwargs):
        return FakeSts() if service == "sts" else FakeSecurityHub()

    import boto3

    monkeypatch.setattr(boto3, "client", fake_client)
    access = Boto3SecurityHubAccess(
        role_arn="arn:aws:iam::999:role/aisoc-read",
        external_id="ext-secret-123",
        regions=["us-east-1"],
    )
    findings = list(access.get_findings(since=None))

    assert findings == [{"Id": "F-1"}]
    assert captured["assume_role"]["ExternalId"] == "ext-secret-123"
    assert captured["assume_role"]["RoleArn"].endswith("role/aisoc-read")
