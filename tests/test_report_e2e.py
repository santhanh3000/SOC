"""Replay-mode end-to-end for reporting: triaged/investigated case -> structured report -> stored.

Also covers report persistence: versioning per case and tenant isolation (RLS). Mocked provider,
no API key, no network.
"""

from __future__ import annotations

import json
from uuid import uuid4

import pytest

from core.baseline.service import learn_baseline
from core.config import get_settings
from core.investigate.types import AgentStep, ToolCall
from core.judgement import ClaudeProvider, ResilienceConfig, ResilientProvider
from core.pipeline import ingest_aws_securityhub, ingest_sentinel
from core.schema import Report, ReportSource
from core.triage.engine import triage_run
from db.repository import get_cases, get_reports, save_report, set_provider_config

pytestmark = pytest.mark.db


@pytest.fixture
def replay_mode(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _scripted_agent(*, case_block, tool_specs, history):
    """Gather one piece of evidence, then conclude grounded on it."""
    if not history:
        body = case_block.split("<untrusted_alert_data>", 1)[1].rsplit(
            "</untrusted_alert_data>", 1
        )[0]
        entities = json.loads(body).get("entities") or []
        entity = entities[0]["value"] if entities else "unknown"
        return AgentStep(tool_calls=[ToolCall("1", "get_baseline_context", {"entity": entity})])
    return AgentStep(
        final_text=json.dumps(
            {
                "root_cause_hypothesis": "suspected account compromise",
                "timeline": [{"what": "reviewed the entity baseline", "evidence_ref": "E1"}],
                "affected_entities": [],
                "attack_techniques": [],
                "confidence": 0.5,
                "unresolved_questions": [],
            }
        )
    )


# One response valid for BOTH triage enrichment and report enrichment (each parser ignores the
# other's keys): triage reads severity/is_true_positive; the report reads the summaries.
_COMBINED_RESPONSE = json.dumps(
    {
        "severity": "high",
        "is_true_positive": None,
        "confidence": 0.5,
        "evidence_citations": [],
        "executive_summary": "AI-refined executive summary.",
        "technical_summary": "AI-refined technical summary.",
    }
)


def _claude_provider() -> ClaudeProvider:
    return ClaudeProvider(
        complete=lambda system, user: _COMBINED_RESPONSE,
        agent_step=_scripted_agent,
    )


def test_every_case_gets_a_report_and_high_priority_is_enriched(db, seed_tenants, replay_mode):
    set_provider_config(
        "tenant-a", provider="claude", allowed_destinations=["none", "anthropic_api"]
    )
    learn_baseline("tenant-a")
    ingest_sentinel("tenant-a")
    ingest_aws_securityhub("tenant-a")

    claude = _claude_provider()

    def resolve(tenant_id: str) -> ResilientProvider:
        return ResilientProvider(
            claude,
            tenant_id=tenant_id,
            config=ResilienceConfig(timeout_seconds=0.0, backoff_base=0.0),
        )

    cases = triage_run("tenant-a", resolve=resolve)
    assert cases

    # Every case gets a structured report — the deterministic floor is always present.
    assert all(case.report is not None for case in cases)
    # High-priority cases got their narrative AI-enriched.
    enriched = [c for c in cases if c.report.report_source is ReportSource.llm_enriched]
    assert enriched

    target = enriched[0]
    assert target.report.executive_summary == "AI-refined executive summary."
    assert target.report.evidence  # facts preserved from the deterministic build

    # Report survives persistence on the case...
    loaded = get_cases("tenant-a", limit=100)
    assert loaded and all(case.report is not None for case in loaded)

    # ...and is stored as a versioned snapshot in the reports table.
    versions = get_reports("tenant-a", target.id)
    assert versions
    assert versions[0].version == 1
    assert versions[0].case_id == target.id


def test_reports_are_versioned_and_tenant_isolated(db, seed_tenants):
    case_id = uuid4()
    v1 = save_report(Report(case_id=case_id, tenant_id="tenant-a", executive_summary="v1"))
    v2 = save_report(Report(case_id=case_id, tenant_id="tenant-a", executive_summary="v2"))
    assert (v1.version, v2.version) == (1, 2)

    versions = get_reports("tenant-a", case_id)
    assert [v.version for v in versions] == [2, 1]  # newest first, immutable history
    assert [v.executive_summary for v in versions] == ["v2", "v1"]

    # RLS: another tenant cannot read tenant-a's reports, even with the same case id.
    assert get_reports("tenant-b", case_id) == []
