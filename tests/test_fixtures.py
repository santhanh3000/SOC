from __future__ import annotations

from core.schema import Alert
from fixtures import load_alert_fixtures


def test_fixtures_load_as_canonical_alerts():
    alerts = load_alert_fixtures()
    assert alerts, "expected at least one canned alert"
    assert all(isinstance(a, Alert) for a in alerts)


def test_fixtures_preserve_pivot_data():
    for alert in load_alert_fixtures():
        assert alert.source_alert_id, "source_alert_id is the pivot key back to the origin tool"
        assert alert.raw, "raw payload must be retained as evidence"


def test_fixtures_cover_multiple_sources():
    sources = {a.source for a in load_alert_fixtures()}
    assert {"azure_sentinel", "aws_security_hub"} <= sources
