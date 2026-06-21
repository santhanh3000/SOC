from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest

from connectors.sentinel import LogAnalyticsClient, SentinelAuthError, SentinelConnector


def test_replay_returns_all_fixtures():
    raws = list(SentinelConnector(replay=True).fetch_new_alerts())
    assert len(raws) == 3
    assert all(isinstance(raw, dict) for raw in raws)


def test_replay_since_filter_excludes_older_alerts():
    future = datetime(2030, 1, 1, tzinfo=UTC)
    assert list(SentinelConnector(replay=True).fetch_new_alerts(since=future)) == []


def test_replay_skips_malformed_fixture(tmp_path):
    (tmp_path / "good.json").write_text(
        json.dumps({"SystemAlertId": "G-1", "TimeGenerated": "2026-05-22T00:00:00Z"})
    )
    (tmp_path / "bad.json").write_text("{ this is not json")
    connector = SentinelConnector(replay=True, fixtures_dir=tmp_path)
    raws = list(connector.fetch_new_alerts())
    assert len(raws) == 1
    assert raws[0]["SystemAlertId"] == "G-1"


def test_live_auth_failure_raises_sentinel_auth_error():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "invalid_client"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    la_client = LogAnalyticsClient(
        tenant_id="t", client_id="c", client_secret="s", workspace_id="w", client=client
    )
    with pytest.raises(SentinelAuthError):
        la_client.query("SecurityAlert")


def test_live_query_parses_rows():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "tok"})
        return httpx.Response(
            200,
            json={
                "tables": [
                    {
                        "name": "PrimaryResult",
                        "columns": [{"name": "SystemAlertId"}, {"name": "AlertName"}],
                        "rows": [["S-1", "Test alert"]],
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    la_client = LogAnalyticsClient(
        tenant_id="t", client_id="c", client_secret="s", workspace_id="w", client=client
    )
    rows = la_client.query("SecurityAlert")
    assert rows == [{"SystemAlertId": "S-1", "AlertName": "Test alert"}]
