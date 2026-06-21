"""Replay-mode end-to-end: ingest Sentinel + AWS fixtures, then deterministically triage them.

No network, no API key — the deterministic tier genuinely cannot call out.
"""

from __future__ import annotations

import pytest

from core.config import get_settings
from core.pipeline import ingest_aws_securityhub, ingest_sentinel
from core.schema import CaseStatus, VerdictSource
from core.triage.engine import triage_run
from db.repository import get_cases

pytestmark = pytest.mark.db


@pytest.fixture
def replay_mode(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_ingest_then_triage_produces_structured_cases(db, seed_tenants, replay_mode):
    ingest_sentinel("tenant-a")
    ingest_aws_securityhub("tenant-a")

    cases = triage_run("tenant-a")
    assert len(cases) == 6  # 6 distinct fixture alerts -> 6 cases (none correlate)

    persisted = get_cases("tenant-a", limit=100)
    assert len(persisted) == 6
    for case in persisted:
        assert case.status is CaseStatus.needs_confirmation  # routed to the IT team
        assert case.triage is not None
        assert case.triage.verdict_source is VerdictSource.deterministic
        assert case.triage.score_breakdown  # fully explainable
        assert case.source_refs  # pivot data preserved (§10)


def test_triage_run_is_idempotent(db, seed_tenants, replay_mode):
    ingest_sentinel("tenant-a")
    triage_run("tenant-a")
    triage_run("tenant-a")
    assert len(get_cases("tenant-a", limit=100)) == 3  # 3 Sentinel fixtures, not duplicated
