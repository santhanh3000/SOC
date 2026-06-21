"""Replay-mode end-to-end with a mocked enriching provider: both verdicts persisted, calibrated.

No API key, no network — the Claude provider's HTTP seam is replaced with a canned response.
"""

from __future__ import annotations

import pytest

from core.config import get_settings
from core.judgement import ClaudeProvider, ResilienceConfig, ResilientProvider
from core.pipeline import ingest_aws_securityhub, ingest_sentinel
from core.schema import VerdictSource
from core.triage.engine import triage_run
from db.repository import get_cases

pytestmark = pytest.mark.db

# An honest, uncertain verdict — valid for any case (null needs no citation), so one canned
# response works across all fixtures.
_CANNED = (
    '{"severity": "medium", "is_true_positive": null, "confidence": 0.5, '
    '"confidence_rationale": "Limited context at triage time.", '
    '"summary": "Plausible but inconclusive; needs investigation.", '
    '"recommended_next_steps": ["Review the originating alert."], "evidence_citations": []}'
)


@pytest.fixture
def replay_mode(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_enriched_run_persists_both_verdicts(db, seed_tenants, replay_mode):
    claude = ClaudeProvider(complete=lambda s, u: _CANNED)

    def resolve(tenant_id: str) -> ResilientProvider:
        return ResilientProvider(
            claude,
            tenant_id=tenant_id,
            config=ResilienceConfig(timeout_seconds=0.0, backoff_base=0.0),
        )

    ingest_sentinel("tenant-a")
    ingest_aws_securityhub("tenant-a")
    cases = triage_run("tenant-a", resolve=resolve)
    assert len(cases) == 6

    persisted = get_cases("tenant-a", limit=100)
    assert len(persisted) == 6
    for case in persisted:
        assert case.degraded is False
        # final verdict is LLM-enriched...
        assert case.triage.verdict_source is VerdictSource.llm_enriched
        assert case.triage.is_true_positive is None  # calibrated uncertainty survived persistence
        assert case.triage.confidence == 0.5
        # ...and the deterministic verdict is kept alongside it for comparison
        assert case.deterministic_triage is not None
        assert case.deterministic_triage.verdict_source is VerdictSource.deterministic
        assert case.deterministic_triage.score_breakdown
