"""Replay-mode end-to-end for investigation: triaged case -> agentic investigation -> attached.

Mocked provider (scripted agent) + mocked tools — no API key, no network.
"""

from __future__ import annotations

import json

import pytest

from core.baseline.service import learn_baseline
from core.config import get_settings
from core.investigate.tools import ToolBox
from core.investigate.types import AgentStep, ToolCall
from core.judgement import ClaudeProvider, ResilienceConfig, ResilientProvider
from core.pipeline import ingest_aws_securityhub, ingest_sentinel
from core.triage.engine import triage_run
from db.repository import get_cases, set_provider_config

pytestmark = pytest.mark.db


@pytest.fixture
def replay_mode(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _scripted_agent(*, case_block, tool_specs, history):
    """A tiny agent: gather one piece of evidence, then conclude (grounded on it)."""
    if not history:
        body = case_block.split("<untrusted_alert_data>", 1)[1].rsplit(
            "</untrusted_alert_data>", 1
        )[0]
        entities = json.loads(body).get("entities") or []
        entity = entities[0]["value"] if entities else "unknown"
        return AgentStep(tool_calls=[ToolCall("1", "get_baseline_context", {"entity": entity})])
    final = json.dumps(
        {
            "root_cause_hypothesis": "suspected account compromise",
            "timeline": [{"what": "reviewed the entity baseline", "evidence_ref": "E1"}],
            "affected_entities": [],
            "attack_techniques": [],
            "confidence": 0.5,
            "unresolved_questions": [],
        }
    )
    return AgentStep(final_text=final)


_ENRICH_RESPONSE = '{"severity": "high", "is_true_positive": null, "evidence_citations": []}'


def _claude_provider() -> ClaudeProvider:
    return ClaudeProvider(
        complete=lambda system, user: _ENRICH_RESPONSE,
        agent_step=_scripted_agent,
    )


def test_tools_are_hard_tenant_scoped(db, seed_tenants, replay_mode):
    learn_baseline("tenant-a")  # a jdoe baseline exists ONLY for tenant-a
    box_a = ToolBox(tenant_id="tenant-a")
    box_b = ToolBox(tenant_id="tenant-b")

    assert box_a.execute("get_entity_context", {"entity": "jdoe@contoso.com"})["known"] is True
    assert box_b.execute("get_entity_context", {"entity": "jdoe@contoso.com"})["known"] is False
    # injecting tenant-a into tenant-b's toolbox cannot cross the boundary (RLS-backed)
    sneaky = box_b.execute(
        "get_entity_context", {"entity": "jdoe@contoso.com", "tenant_id": "tenant-a"}
    )
    assert sneaky["known"] is False


def test_investigation_attached_and_persisted(db, seed_tenants, replay_mode):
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
    investigated = [c for c in cases if c.investigation is not None]
    assert investigated  # at least one P1/P2 case warranted investigation

    investigation = investigated[0].investigation
    assert investigation.evidence_chain  # evidence was actually retrieved by a tool
    assert investigation.root_cause_hypothesis
    assert investigation.timeline[0].evidence_ref == "E1"  # grounded

    # survives persistence
    assert any(c.investigation is not None for c in get_cases("tenant-a", limit=100))
