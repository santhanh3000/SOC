"""The bounded agentic investigation loop + grounding (Phase 4).

The model proposes tool calls; **our code** validates and executes them (read-only, tenant-scoped)
and feeds results back; the model concludes with a structured Investigation. The loop is hard-
bounded (iterations / tool calls / wall-clock) and returns a flagged partial rather than ever
looping unbounded. Every conclusion is grounded: timeline events must cite evidence actually
retrieved by a tool; uncited claims are dropped into ``unresolved_questions`` (CLAUDE.md §7).

Resilience (timeout / retry / circuit / degrade) is inherited from the Phase 2b ResilientProvider
that calls this — not reimplemented here. Invalid final output raises ProviderInvalidOutput, which
that wrapper degrades.
"""

from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import Callable
from datetime import datetime

from core.investigate.tools import ToolBox, ToolError
from core.investigate.types import AgentStep, InvestigationBounds, ToolExchange
from core.judgement.base import DataDestination, ProviderInvalidOutput
from core.schema import (
    AttackTechnique,
    Case,
    EvidenceItem,
    Investigation,
    InvestigationTimelineEvent,
)

logger = logging.getLogger(__name__)

_TECHNIQUE_RE = re.compile(r"^T\d{4}(?:\.\d{3})?$")

# (case_block, tool_specs, history) -> AgentStep
AgentStepFn = Callable[..., AgentStep]


def investigate_case(
    case: Case,
    *,
    provider,
    allow_egress: bool = False,
    threat_intel=None,
    bounds: InvestigationBounds | None = None,
    emit: Callable[[str, dict], None] | None = None,
) -> Investigation | None:
    """Run a tenant-scoped agentic investigation for a case via the resilient ``provider``.

    Axis 2 (optional): a ``none``/Null provider skips investigation and returns None.
    """
    emit = emit or (lambda action, detail: None)
    if getattr(provider, "data_destination", DataDestination.none) == DataDestination.none:
        return None  # no AI provider -> no agentic investigation
    toolbox = ToolBox(
        tenant_id=case.tenant_id,  # TRUSTED — from case context, never the model
        allow_egress=allow_egress,
        threat_intel=threat_intel,
        emit=emit,
    )
    return provider.investigate(case, toolbox=toolbox, bounds=bounds or InvestigationBounds())


def run_agentic_loop(
    agent_step: AgentStepFn,
    case: Case,
    toolbox: ToolBox,
    bounds: InvestigationBounds,
    *,
    emit: Callable[[str, dict], None] | None = None,
    synthesize: Callable[..., str | None] | None = None,
) -> Investigation:
    """Drive the bounded tool-use loop.

    If a ``synthesize`` callable is supplied (the live provider path), a loop that bounds out
    without a final answer gets ONE forced no-tools synthesis turn, and a final answer that won't
    parse is retried once — then both fall back to the grounded partial. Without ``synthesize``
    (stub callers) an unparseable final output still raises ProviderInvalidOutput so 2b degrades.
    """
    emit = emit or (lambda action, detail: None)
    case_block = _build_case_block(case)
    history: list[ToolExchange] = []
    evidence: list[EvidenceItem] = []
    started = time.monotonic()
    tool_calls = 0
    bounded = False
    final_text: str | None = None

    for _ in range(bounds.max_iterations):
        if time.monotonic() - started > bounds.max_seconds:
            bounded = True
            break
        step = agent_step(case_block=case_block, tool_specs=toolbox.specs(), history=history)
        if step.final_text is not None and not step.tool_calls:
            final_text = step.final_text
            break
        if not step.tool_calls:
            bounded = True  # no progress and no answer
            break
        for call in step.tool_calls:
            if tool_calls >= bounds.max_tool_calls:
                bounded = True
                break
            tool_calls += 1
            try:
                result = toolbox.execute(call.name, call.arguments)
            except ToolError as exc:
                # A malformed/disallowed call is reported back to the model, not fatal.
                history.append(ToolExchange(call=call, result={"error": str(exc)}))
                emit("investigation_tool_rejected", {"tool": call.name, "error": str(exc)})
                continue
            ref = f"E{len(evidence) + 1}"
            evidence.append(
                EvidenceItem(
                    ref=ref,
                    tool=call.name,
                    source_ref=result.get("source_ref"),
                    summary=_summarise(result),
                )
            )
            history.append(ToolExchange(call=call, result={**result, "evidence_ref": ref}))
            emit("investigation_tool_call", {"tool": call.name, "evidence_ref": ref})
        if bounded:
            break
    else:
        bounded = True

    # If the loop bounded out without a final synthesis (it kept calling tools), force ONE no-tools
    # synthesis turn so we don't return an empty-timeline partial — the model must now emit the
    # investigation JSON instead of another tool call (FIX_INVESTIGATION).
    if final_text is None and synthesize is not None:
        emit("investigation_synthesis_forced", {"tool_calls": tool_calls})
        final_text = synthesize(case_block, toolbox.specs(), history)

    if final_text is None:
        emit("investigation_bounded", {"tool_calls": tool_calls})
        return _partial_investigation(case, evidence)

    try:
        investigation = _parse_and_ground(final_text, case, evidence)
    except ProviderInvalidOutput:
        if synthesize is None:
            raise  # legacy seam: a stub caller lets the 2b layer degrade on invalid output
        # Retry the synthesis ONCE with a corrective instruction; if it STILL won't parse, fall back
        # to the grounded partial (tool evidence only, no fabricated timeline) — never crash, never
        # invent. The deterministic report stays the floor regardless.
        emit("investigation_synthesis_retry", {"tool_calls": tool_calls})
        retry_text = synthesize(case_block, toolbox.specs(), history, corrective=True)
        try:
            investigation = _parse_and_ground(retry_text or "", case, evidence)
        except ProviderInvalidOutput:
            emit("investigation_synthesis_unparsed", {"tool_calls": tool_calls})
            return _partial_investigation(case, evidence)
    investigation.bounded = investigation.bounded or bounded
    return investigation


def _build_case_block(case: Case) -> str:
    payload = {
        "title": case.title,
        "severity": case.severity.value if case.severity else None,
        "priority": case.priority.value if case.priority else None,
        "sources": [{"source": r.source, "id": r.source_alert_id} for r in case.source_refs],
        "entities": [{"type": e.type.value, "value": e.value} for e in case.entities],
        "indicators": [{"type": i.type.value, "value": i.value} for i in case.indicators],
        "deterministic_summary": case.triage.summary if case.triage else None,
    }
    # Escape < / > so untrusted case content can't forge the closing delimiter (PRELAUNCH A3).
    from core.judgement.prompts import fence_untrusted

    return fence_untrusted("untrusted_alert_data", payload)


def _summarise(result: dict) -> str:
    tool = str(result.get("tool", "tool"))
    if "count" in result:
        return f"{tool}: {result['count']} records"
    if "known" in result:
        return f"{tool}: known={result['known']}"
    if "reputation" in result:
        return f"{tool}: reputation={result['reputation']}"
    return tool


def _partial_investigation(case: Case, evidence: list[EvidenceItem]) -> Investigation:
    return Investigation(
        evidence_chain=evidence,
        root_cause_hypothesis="Investigation incomplete — bound reached before a conclusion.",
        unresolved_questions=["Investigation hit a resource bound; a human should continue it."],
        bounded=True,
    )


def _parse_and_ground(final_text: str, case: Case, evidence: list[EvidenceItem]) -> Investigation:
    data = _loads_object(final_text)
    refs = {item.ref for item in evidence}
    unresolved = _str_list(data.get("unresolved_questions"))

    timeline: list[InvestigationTimelineEvent] = []
    for raw_event in data.get("timeline") or []:
        if not isinstance(raw_event, dict):
            continue
        what = str(raw_event.get("what", "")).strip()
        if not what:
            continue
        evidence_ref = raw_event.get("evidence_ref")
        if evidence_ref in refs:  # grounded: cites evidence actually retrieved
            timeline.append(
                InvestigationTimelineEvent(
                    timestamp=_parse_ts(raw_event.get("timestamp")),
                    entity=_opt(raw_event.get("entity")),
                    what=what,
                    source_id=_opt(raw_event.get("source_id")),
                    evidence_ref=evidence_ref,
                )
            )
        else:  # ungrounded claim -> not asserted as fact
            unresolved.append(f"unverified claim (no retrieved evidence): {what}")

    entity_values = {entity.value.strip().lower() for entity in case.entities}
    return Investigation(
        timeline=timeline,
        root_cause_hypothesis=_opt(data.get("root_cause_hypothesis")),
        alternative_hypotheses=_str_list(data.get("alternative_hypotheses")),
        scope=_opt(data.get("scope")),
        blast_radius=_opt(data.get("blast_radius")),
        affected_entities=_grounded_entities(data.get("affected_entities"), entity_values),
        attack_techniques=_parse_techniques(data.get("attack_techniques")),
        evidence_chain=evidence,  # authoritative — exactly what tools returned
        confidence=_parse_confidence(data.get("confidence")),
        confidence_rationale=_opt(data.get("confidence_rationale")),
        unresolved_questions=unresolved,
    )


def _loads_object(raw: str) -> dict:
    text = raw.strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ProviderInvalidOutput("investigation did not return JSON") from None
        try:
            parsed = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise ProviderInvalidOutput(f"investigation JSON did not parse: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ProviderInvalidOutput("investigation JSON was not an object")
    return parsed


def _opt(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _str_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _parse_confidence(value: object) -> float | None:
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return max(0.0, min(1.0, float(value)))


def _parse_ts(value: object) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _token_in(text: str, fact: str) -> bool:
    """Whole-token boundary match (A2): ``admin`` must not match inside ``administrator``."""
    start = 0
    while True:
        idx = text.find(fact, start)
        if idx == -1:
            return False
        before = text[idx - 1] if idx > 0 else ""
        after = text[idx + len(fact)] if idx + len(fact) < len(text) else ""
        if not before.isalnum() and not after.isalnum():
            return True
        start = idx + 1


def _grounded_entities(value: object, entity_values: set[str]) -> list[str]:
    if not isinstance(value, list):
        return []
    # Whole-token match against distinctive (len>=3) known entity values, so the model can't claim a
    # fabricated affected-entity that merely contains a short known substring (PRELAUNCH A2).
    known = {v for v in entity_values if len(v) >= 3}
    grounded = []
    for item in value:
        text = str(item).strip().lower()
        if text and any(_token_in(text, fact) for fact in known):
            grounded.append(str(item).strip())
    return grounded


def _parse_techniques(value: object) -> list[AttackTechnique]:
    if not isinstance(value, list):
        return []
    techniques: list[AttackTechnique] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        technique_id = str(item.get("technique_id", "")).strip().upper()
        if _TECHNIQUE_RE.match(technique_id):
            name = item.get("technique_name")
            techniques.append(
                AttackTechnique(
                    technique_id=technique_id,
                    technique_name=str(name).strip() if name else None,
                )
            )
    return techniques
