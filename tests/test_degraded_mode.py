"""The headline guarantee: a provider outage cannot drop, delay, or suppress an alert.

With Claude configured but unavailable (no API key, no network), every fixture alert must still
become a scored, persisted Case flagged ``degraded`` — none dropped, none defaulted to benign.
"""

from __future__ import annotations

import pytest

from core.config import get_settings
from core.pipeline import ingest_aws_securityhub, ingest_sentinel
from core.schema import VerdictSource
from core.triage.engine import triage_run
from db.repository import fetch_audit, get_cases, set_provider_config

pytestmark = pytest.mark.db


@pytest.fixture
def replay_no_key(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)  # the provider will be unavailable
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_provider_down_still_produces_all_cases_flagged_degraded(db, seed_tenants, replay_no_key):
    set_provider_config(
        "tenant-a", provider="claude", allowed_destinations=["none", "anthropic_api"]
    )
    ingest_sentinel("tenant-a")
    ingest_aws_securityhub("tenant-a")

    cases = triage_run("tenant-a")
    assert len(cases) == 6  # nothing dropped

    persisted = get_cases("tenant-a", limit=100)
    assert len(persisted) == 6
    for case in persisted:
        assert case.degraded is True  # provider down -> degraded mode, visible to the IT team
        assert case.triage.verdict_source is VerdictSource.deterministic
        assert case.triage.is_true_positive is None  # NEVER defaulted to benign
        assert case.triage.score_breakdown  # still fully scored

    actions = {row["action"] for row in fetch_audit("tenant-a", limit=500)}
    assert "degraded" in actions  # degradation recorded for compliance/uptime proof


def test_rls_holds_with_mixed_provider_configs(db, seed_tenants, replay_no_key):
    set_provider_config(
        "tenant-a", provider="claude", allowed_destinations=["none", "anthropic_api"]
    )
    set_provider_config("tenant-b", provider="none", allowed_destinations=["none"])
    ingest_sentinel("tenant-a")
    ingest_sentinel("tenant-b")
    triage_run("tenant-a")
    triage_run("tenant-b")

    a_cases = get_cases("tenant-a")
    b_cases = get_cases("tenant-b")
    assert {c.tenant_id for c in a_cases} == {"tenant-a"}
    assert {c.tenant_id for c in b_cases} == {"tenant-b"}
    assert all(c.degraded for c in a_cases)  # claude unavailable -> degraded
    assert not any(c.degraded for c in b_cases)  # none -> not degraded
