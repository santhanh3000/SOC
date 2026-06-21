"""FIX_INVESTIGATION: forced final synthesis + retry-once + safe grounded-partial fallback.

When the agentic loop bounds out while still calling tools (the model never synthesised) or the
synthesis won't parse, the LIVE path forces one no-tools synthesis and retries once, then falls back
to a grounded partial — so investigations ATTACH with evidence, never crash, never fabricate.
"""

from __future__ import annotations

import json

from core.investigate.engine import run_agentic_loop
from core.investigate.tools import ToolBox
from core.investigate.types import AgentStep, InvestigationBounds, ToolCall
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


def _toolbox() -> ToolBox:
    events = [
        {
            "TimeGenerated": "2026-05-01T03:00:00Z",
            "UserPrincipalName": "jdoe",
            "IPAddress": "9.9.9.9",
        }
    ]
    return ToolBox(tenant_id="t1", connectors_factory=lambda: [_FakeConnector(events)])


def _always_tool_calls(*, case_block, tool_specs, history):
    # Never emits a final answer — forces the loop to bound out (the diagnostic's failure mode).
    return AgentStep(tool_calls=[ToolCall("1", "query_related_events", {"entity": "jdoe"})])


_BOUNDS = InvestigationBounds(max_iterations=2, max_tool_calls=5, max_seconds=10)
_VALID_SYNTHESIS = json.dumps(
    {
        "timeline": [
            {
                "timestamp": "2026-05-01T03:00:00Z",
                "entity": "jdoe",
                "what": "sign-in from new IP",
                "evidence_ref": "E1",
            }
        ],
        "root_cause_hypothesis": "account compromise",
        "attack_techniques": [{"technique_id": "T1078", "technique_name": "Valid Accounts"}],
        "confidence": 0.6,
        "unresolved_questions": [],
    }
)


def test_forced_synthesis_attaches_timeline_when_loop_never_synthesises() -> None:
    calls: list[bool] = []

    def synth(case_block, tool_specs, history, *, corrective=False):
        calls.append(corrective)
        return _VALID_SYNTHESIS

    inv = run_agentic_loop(_always_tool_calls, _case(), _toolbox(), _BOUNDS, synthesize=synth)

    assert calls == [False]  # synthesis forced exactly once, no corrective needed
    assert inv.evidence_chain  # tool evidence was retrieved during the loop
    assert [e.what for e in inv.timeline] == ["sign-in from new IP"]  # grounded timeline attached
    assert inv.root_cause_hypothesis == "account compromise"


def test_retry_once_then_grounded_partial_when_synthesis_unparseable() -> None:
    attempts: list[bool] = []

    def synth(case_block, tool_specs, history, *, corrective=False):
        attempts.append(corrective)
        return "not json at all"  # never parses

    inv = run_agentic_loop(_always_tool_calls, _case(), _toolbox(), _BOUNDS, synthesize=synth)

    assert attempts == [False, True]  # forced once, then retried once
    assert inv is not None  # safe-degrade to a grounded partial — NOT None, NOT a crash
    assert inv.timeline == []  # no fabricated timeline
    assert inv.evidence_chain  # the grounded tool evidence is preserved


def test_retry_recovers_when_second_synthesis_parses() -> None:
    attempts: list[bool] = []

    def synth(case_block, tool_specs, history, *, corrective=False):
        attempts.append(corrective)
        return _VALID_SYNTHESIS if corrective else "oops, not json"

    inv = run_agentic_loop(_always_tool_calls, _case(), _toolbox(), _BOUNDS, synthesize=synth)

    assert attempts == [False, True]
    assert [e.what for e in inv.timeline] == ["sign-in from new IP"]  # recovered on the retry


def test_large_synthesis_payload_parses_and_attaches() -> None:
    # A realistic, LARGE investigation JSON (the thing 1024 tokens used to truncate) must parse.
    big = json.dumps(
        {
            "timeline": [
                {
                    "timestamp": "2026-05-01T03:00:00Z",
                    "entity": "jdoe",
                    "what": f"event {i}",
                    "evidence_ref": "E1",
                }
                for i in range(40)
            ],
            "root_cause_hypothesis": "account compromise " * 40,
            "alternative_hypotheses": ["alternative hypothesis " * 10 for _ in range(5)],
            "attack_techniques": [{"technique_id": "T1078", "technique_name": "Valid Accounts"}],
            "confidence": 0.7,
            "unresolved_questions": ["open question " * 10 for _ in range(5)],
        }
    )

    def synth(case_block, tool_specs, history, *, corrective=False):
        return big

    inv = run_agentic_loop(_always_tool_calls, _case(), _toolbox(), _BOUNDS, synthesize=synth)

    assert len(inv.timeline) == 40  # every grounded event attached, nothing dropped
    assert inv.evidence_chain
