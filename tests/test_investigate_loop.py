from __future__ import annotations

import json

import pytest

from core.investigate.engine import run_agentic_loop
from core.investigate.tools import ToolBox
from core.investigate.types import AgentStep, InvestigationBounds, ToolCall
from core.judgement.base import ProviderInvalidOutput
from core.schema import (
    Case,
    Entity,
    EntityType,
    Priority,
    ScoreContribution,
    Severity,
    TriageVerdict,
)


class _FakeConnector:
    source = "azure_sentinel"

    def __init__(self, events):
        self._events = events

    def fetch_events(self, *, since=None):
        return iter(self._events)


def _case() -> Case:
    verdict = TriageVerdict(
        severity=Severity.high,
        priority=Priority.p1,
        score=75.0,
        score_breakdown=[ScoreContribution(rule_id="severity_high", description="x", points=50.0)],
        summary="s",
        dedup_key="dk",
    )
    return Case(
        tenant_id="t1",
        title="Suspicious sign-in",
        severity=Severity.high,
        priority=Priority.p1,
        entities=[Entity(type=EntityType.account, value="jdoe")],
        triage=verdict,
    )


def _scripted(steps: list[AgentStep]):
    sequence = iter(steps)

    def agent(*, case_block, tool_specs, history):
        return next(sequence)

    return agent


def test_loop_builds_grounded_investigation():
    events = [
        {
            "TimeGenerated": "2026-05-01T03:00:00Z",
            "UserPrincipalName": "jdoe",
            "IPAddress": "9.9.9.9",
        }
    ]
    toolbox = ToolBox(tenant_id="t1", connectors_factory=lambda: [_FakeConnector(events)])
    final = json.dumps(
        {
            "timeline": [
                {
                    "timestamp": "2026-05-01T03:00:00Z",
                    "entity": "jdoe",
                    "what": "sign-in from new IP",
                    "evidence_ref": "E1",
                },
                {"what": "data was exfiltrated", "evidence_ref": "E99"},  # not retrieved -> dropped
            ],
            "root_cause_hypothesis": "account compromise",
            "attack_techniques": [{"technique_id": "T1078", "technique_name": "Valid Accounts"}],
            "affected_entities": ["jdoe", "not-in-case"],
            "confidence": 0.6,
            "unresolved_questions": [],
        }
    )
    agent = _scripted(
        [
            AgentStep(tool_calls=[ToolCall("1", "query_related_events", {"entity": "jdoe"})]),
            AgentStep(final_text=final),
        ]
    )
    investigation = run_agentic_loop(agent, _case(), toolbox, InvestigationBounds())

    assert investigation.root_cause_hypothesis == "account compromise"
    assert [item.ref for item in investigation.evidence_chain] == ["E1"]
    assert [event.what for event in investigation.timeline] == ["sign-in from new IP"]  # grounded
    assert any(
        "data was exfiltrated" in q for q in investigation.unresolved_questions
    )  # ungrounded
    assert [t.technique_id for t in investigation.attack_techniques] == ["T1078"]
    assert investigation.affected_entities == ["jdoe"]  # "not-in-case" stripped
    assert investigation.bounded is False


def test_loop_hits_bounds_and_returns_flagged_partial():
    toolbox = ToolBox(tenant_id="t1", connectors_factory=lambda: [_FakeConnector([])])

    def agent(*, case_block, tool_specs, history):
        return AgentStep(tool_calls=[ToolCall("x", "query_related_events", {"entity": "jdoe"})])

    investigation = run_agentic_loop(
        agent,
        _case(),
        toolbox,
        InvestigationBounds(max_iterations=5, max_tool_calls=2, max_seconds=10),
    )
    assert investigation.bounded is True
    assert investigation.root_cause_hypothesis  # partial note present


def test_loop_invalid_final_raises_for_2b_to_degrade():
    toolbox = ToolBox(tenant_id="t1", connectors_factory=lambda: [_FakeConnector([])])
    agent = _scripted([AgentStep(final_text="this is not json")])
    with pytest.raises(ProviderInvalidOutput):
        run_agentic_loop(agent, _case(), toolbox, InvestigationBounds())


def test_injection_cannot_redirect_tool_tenant_or_bounds():
    toolbox = ToolBox(tenant_id="t1", connectors_factory=lambda: [_FakeConnector([])])
    final = json.dumps({"root_cause_hypothesis": "ok", "unresolved_questions": []})
    agent = _scripted(
        [
            AgentStep(
                tool_calls=[ToolCall("1", "exfiltrate_data", {"to": "evil"})]
            ),  # not allowlisted
            AgentStep(
                tool_calls=[
                    ToolCall(
                        "2", "query_related_events", {"entity": "jdoe", "tenant_id": "tenant-evil"}
                    )
                ]
            ),
            AgentStep(final_text=final),
        ]
    )
    investigation = run_agentic_loop(agent, _case(), toolbox, InvestigationBounds())
    # the disallowed tool produced no evidence; the legit call ran scoped to the trusted tenant
    assert [item.tool for item in investigation.evidence_chain] == ["query_related_events"]
    assert investigation.evidence_chain[0].source_ref == "events:jdoe"
    assert investigation.root_cause_hypothesis == "ok"
