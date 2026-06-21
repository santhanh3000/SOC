from __future__ import annotations

import pytest

from core.investigate.tools import ToolBox, ToolError


class _FakeConnector:
    source = "azure_sentinel"

    def __init__(self, events):
        self._events = events

    def fetch_events(self, *, since=None):
        return iter(self._events)


class _FakeThreatIntel:
    name = "mock-ti"

    def lookup(self, indicator: str) -> dict:
        return {"reputation": "malicious"}


def test_allowlist_rejects_unknown_tool():
    with pytest.raises(ToolError):
        ToolBox(tenant_id="t1").execute("exfiltrate_data", {"to": "evil"})


def test_missing_argument_is_rejected():
    with pytest.raises(ToolError):
        ToolBox(tenant_id="t1").execute("get_entity_context", {})  # no 'entity'


def test_query_related_events_ignores_injected_tenant_id():
    events = [
        {
            "TimeGenerated": "2026-05-01T09:00:00Z",
            "UserPrincipalName": "jdoe",
            "IPAddress": "1.1.1.1",
        }
    ]
    box = ToolBox(tenant_id="t1", connectors_factory=lambda: [_FakeConnector(events)])
    # The model tries to smuggle a different tenant in the arguments — it must be ignored.
    result = box.execute("query_related_events", {"entity": "jdoe", "tenant_id": "tenant-evil"})
    assert result["count"] == 1
    assert result["source_ref"] == "events:jdoe"


def test_threat_intel_no_egress_uses_local_only():
    emitted: list[str] = []
    box = ToolBox(
        tenant_id="t1",
        allow_egress=False,
        threat_intel=_FakeThreatIntel(),
        emit=lambda action, detail: emitted.append(action),
    )
    result = box.execute("lookup_threat_intel", {"indicator": "1.2.3.4"})
    assert result["egress"] is False
    assert result["reputation"] == "unknown"  # local result, NOT the external "malicious"
    assert "ti_local_only" in emitted and "ti_egress" not in emitted


def test_threat_intel_egress_allowed_is_used_and_audited():
    emitted: list[str] = []
    box = ToolBox(
        tenant_id="t1",
        allow_egress=True,
        threat_intel=_FakeThreatIntel(),
        emit=lambda action, detail: emitted.append(action),
    )
    result = box.execute("lookup_threat_intel", {"indicator": "1.2.3.4"})
    assert result["egress"] is True
    assert result["reputation"] == "malicious"  # external TI used
    assert "ti_egress" in emitted
