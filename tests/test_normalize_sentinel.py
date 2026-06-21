from __future__ import annotations

import pytest

from connectors.sentinel import SentinelConnector
from core.normalize.sentinel import NormalizationError, SentinelNormalizer
from core.schema import IndicatorType, Severity

NORM = SentinelNormalizer()


def _fixtures_by_name() -> dict[str, dict]:
    raws = list(SentinelConnector(replay=True).fetch_new_alerts())
    return {raw["AlertName"]: raw for raw in raws}


def test_normalizes_every_fixture():
    raws = list(SentinelConnector(replay=True).fetch_new_alerts())
    assert len(raws) == 3
    for raw in raws:
        alert = NORM.normalize(raw, tenant_id="t1")
        assert alert.source == "azure_sentinel"
        assert alert.source_alert_id
        assert alert.raw == raw  # original payload retained as evidence


def test_extracts_entities_iocs_and_pivot_query():
    alert = NORM.normalize(
        _fixtures_by_name()["Suspicious sign-in from anonymizer IP"], tenant_id="t1"
    )
    assert alert.severity is Severity.high
    assert any(
        i.type is IndicatorType.ipv4 and i.value == "185.220.101.45" for i in alert.indicators
    )
    assert any(e.type.value == "account" and e.value == "jdoe@contoso.com" for e in alert.entities)
    # originating analytics-rule query preserved for analyst pivot (CLAUDE.md §10)
    assert alert.source_query and "SigninLogs" in alert.source_query
    assert [t.technique_id for t in alert.attack_techniques] == ["T1078.004"]


def test_maps_filehash_to_sha256_indicator():
    alert = NORM.normalize(_fixtures_by_name()["Malware detected: Mimikatz"], tenant_id="t1")
    assert any(i.type is IndicatorType.sha256 for i in alert.indicators)
    assert alert.status.value == "in_progress"


def test_ambiguous_tactics_are_not_paired():
    # impossible_travel has two tactics, so technique tactic should be left unset.
    alert = NORM.normalize(_fixtures_by_name()["Impossible travel activity"], tenant_id="t1")
    assert alert.attack_techniques[0].technique_id == "T1078"
    assert alert.attack_techniques[0].tactic is None
    assert sum(1 for i in alert.indicators if i.type is IndicatorType.ipv4) == 2


def test_entities_as_json_string_are_parsed():
    raw = {
        "SystemAlertId": "X-1",
        "AlertName": "stringified entities",
        "AlertSeverity": "Low",
        "Entities": '[{"Type": "ip", "Address": "8.8.8.8"}]',
    }
    alert = NORM.normalize(raw, tenant_id="t1")
    assert any(i.value == "8.8.8.8" for i in alert.indicators)


def test_unknown_severity_defaults_to_medium():
    raw = {"SystemAlertId": "X-2", "AlertName": "weird sev", "AlertSeverity": "bogus"}
    assert NORM.normalize(raw, tenant_id="t1").severity is Severity.medium


def test_missing_system_alert_id_raises():
    with pytest.raises(NormalizationError):
        NORM.normalize({"AlertName": "no id"}, tenant_id="t1")
