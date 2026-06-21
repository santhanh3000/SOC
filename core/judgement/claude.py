"""ClaudeProvider — calibrated, evidence-grounded, analyst-grade triage enrichment (Phase 2c).

This is still *triage*: the model reasons only over what is already in the case (alerts +
deterministic score). It does NOT call tools or pull external evidence — that is Phase 4.

Quality bar: a verdict is only useful if the IT team can trust it, so calibration and honesty
matter more than sounding clever. The model is told that "uncertain / needs investigation" is a
good answer when evidence is thin, and every material claim must cite real case data.

Resilience (timeout / retry / circuit-breaker / degrade-to-deterministic) is inherited from the
Phase 2b ResilientProvider wrapper — none of it is reimplemented here. Invalid or ungrounded
output raises ProviderInvalidOutput, which the wrapper degrades to the deterministic verdict.

Injection safety (CLAUDE.md §7, NON-NEGOTIABLE): the trusted task, schema, and few-shot examples
live in the system prompt; all case/alert-derived content is wrapped in a delimited
``<untrusted_alert_data>`` block declared to be data, never instructions. Alert content never
influences control flow or provider selection. The ``complete`` seam is injectable so tests run
with no API key and no network.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass

from core.investigate.types import AgentStep, InvestigationBounds, ToolCall, ToolSpec
from core.judgement.base import (
    DataDestination,
    ProviderError,
    ProviderInvalidOutput,
    ProviderTimeout,
    ProviderUnavailable,
)
from core.judgement.prompts import (
    INVESTIGATION_SYSTEM,
    RECOMMEND_SYSTEM,
    REPORT_SYSTEM,
    SYSTEM_PROMPT,
    fence_untrusted,
)
from core.schema import (
    AttackTechnique,
    Case,
    EvidenceCitation,
    Investigation,
    Priority,
    Recommendation,
    RecommendationSource,
    RecommendedAction,
    Report,
    ReportSource,
    Severity,
    TriageVerdict,
    VerdictSource,
)

logger = logging.getLogger(__name__)

_TECHNIQUE_RE = re.compile(r"^T\d{4}(?:\.\d{3})?$")

CompleteFn = Callable[[str, str], str]
AgentStepFn = Callable[..., AgentStep]


@dataclass(frozen=True)
class UsageRecord:
    """One Anthropic call's token usage — recorded only when the live SDK path is used."""

    kind: str  # "complete" (triage/report enrichment) or "agent_step" (investigation loop)
    input_tokens: int
    output_tokens: int
    model: str


class ClaudeProvider:
    name = "claude"
    data_destination = DataDestination.anthropic_api

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str = "claude-3-5-sonnet-latest",
        # The investigation synthesis generates a large JSON (up to max_tokens=4096), which can take
        # well over 30s to produce — so the per-call timeout must accommodate it or every deep
        # investigation times out and degrades to None (FIX_INVESTIGATION). Enrich/report calls are
        # small and additionally capped by the resilience layer's own (shorter) timeout.
        timeout: float = 90.0,
        complete: CompleteFn | None = None,
        agent_step: AgentStepFn | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._complete: CompleteFn = complete or self._call_anthropic
        self._agent_step_fn = agent_step
        # Token usage from real SDK calls (empty when tests inject the `complete`/`agent_step`
        # seams). Harnesses drain it via :meth:`take_usage` after each case so cost can be billed
        # per investigation.
        self._usage: list[UsageRecord] = []
        # Warnings when usage could not be captured cleanly — a missing/odd usage object must be a
        # visible finding, never a silent £0.00 that corrupts the eval's cost-per-case number.
        self._usage_warnings: list[str] = []

    @property
    def model(self) -> str:
        """The Anthropic model id this provider is calling — needed for cost pricing."""
        return self._model

    def take_usage(self) -> list[UsageRecord]:
        """Return and clear accumulated token-usage records (per-case cost accounting)."""
        records, self._usage = self._usage, []
        return records

    def take_usage_warnings(self) -> list[str]:
        """Return and clear usage-capture warnings (so the harness can flag suspect-cost cases)."""
        warnings, self._usage_warnings = self._usage_warnings, []
        return warnings

    def _record_usage(self, response: object, kind: str) -> None:
        """Capture usage from an Anthropic ``Message`` response. Never raises, never silently 0s."""
        record, warning = _usage_from_response(response, self._model, kind)
        if warning is not None:
            logger.warning("usage capture: %s", warning)
            self._usage_warnings.append(warning)
        if record is not None:
            self._usage.append(record)

    def triage_enrich(self, case: Case) -> TriageVerdict:
        if case.triage is None:
            raise ProviderInvalidOutput("case has no deterministic verdict to enrich")
        raw = self._complete(SYSTEM_PROMPT, _build_untrusted_block(case))
        return _verdict_from_response(raw, case.triage, case)

    def investigate(self, case: Case, *, toolbox=None, bounds=None) -> Investigation | None:
        if toolbox is None:
            return None
        from core.investigate.engine import run_agentic_loop

        return run_agentic_loop(
            self.agent_step,
            case,
            toolbox,
            bounds or InvestigationBounds(),
            synthesize=self._synthesize_final,
        )

    def agent_step(
        self, *, case_block: str, tool_specs: list[ToolSpec], history: list
    ) -> AgentStep:
        if self._agent_step_fn is not None:
            return self._agent_step_fn(
                case_block=case_block, tool_specs=tool_specs, history=history
            )
        return self._anthropic_agent_step(case_block, tool_specs, history)  # pragma: no cover

    def _anthropic_agent_step(  # pragma: no cover - network
        self, case_block: str, tool_specs: list[ToolSpec], history: list
    ) -> AgentStep:
        if not self._api_key:
            raise ProviderUnavailable("ANTHROPIC_API_KEY is not configured")
        try:
            import anthropic
        except ModuleNotFoundError as exc:
            raise ProviderUnavailable("anthropic SDK is not installed") from exc
        client = anthropic.Anthropic(api_key=self._api_key, timeout=self._timeout)
        tools = [
            {"name": s.name, "description": s.description, "input_schema": s.input_schema}
            for s in tool_specs
        ]
        try:
            response = client.messages.create(
                model=self._model,
                # Headroom for the final synthesis JSON (timeline + root-cause + techniques + ...);
                # 1024 truncated it -> failed to parse -> silent degrade (FIX_INVESTIGATION).
                max_tokens=4096,
                system=INVESTIGATION_SYSTEM,
                tools=tools,
                messages=_history_to_messages(case_block, history),
            )
        except ProviderError:
            raise
        except Exception as exc:  # any SDK/network error → a typed error the seam degrades on
            raise _map_provider_error(exc) from exc
        # Parsing is OUTSIDE the try so a ProviderInvalidOutput (malformed response) propagates
        # unmapped — the resilience layer degrades on it without retrying.
        self._record_usage(response, "agent_step")
        return _response_to_step(response)

    def _synthesize_final(  # pragma: no cover - network
        self,
        case_block: str,
        tool_specs: list[ToolSpec],
        history: list,
        *,
        corrective: bool = False,
    ) -> str | None:
        """Force a final no-tools synthesis turn — the model must emit the investigation JSON.

        Tools stay DECLARED (so the tool_use/tool_result history validates) but ``tool_choice`` is
        ``none``, so the model cannot call another tool and must produce the structured answer.
        Used when the loop bounded out without synthesizing, and to retry once on invalid output.
        """
        if not self._api_key:
            raise ProviderUnavailable("ANTHROPIC_API_KEY is not configured")
        try:
            import anthropic
        except ModuleNotFoundError as exc:
            raise ProviderUnavailable("anthropic SDK is not installed") from exc
        client = anthropic.Anthropic(api_key=self._api_key, timeout=self._timeout)
        tools = [
            {"name": s.name, "description": s.description, "input_schema": s.input_schema}
            for s in tool_specs
        ]
        messages = _history_to_messages(case_block, history)
        if corrective:
            messages = [
                *messages,
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "Your previous reply was not the required JSON. Respond NOW with "
                                "ONLY the single JSON investigation object from the system prompt "
                                "— no tool calls, no prose."
                            ),
                        }
                    ],
                },
            ]
        try:
            response = client.messages.create(
                model=self._model,
                max_tokens=4096,
                system=INVESTIGATION_SYSTEM,
                tools=tools,
                tool_choice={"type": "none"},  # declare tools (history validates) but force text
                messages=messages,
            )
        except ProviderError:
            raise
        except Exception as exc:
            raise _map_provider_error(exc) from exc
        self._record_usage(response, "synthesis")
        return _response_to_step(response).final_text

    def write_report(self, case: Case, *, report: Report | None = None) -> Report:
        """Refine ONLY the narrative of the deterministic ``report``; never its facts (Phase 5).

        Every factual field is copied verbatim from the deterministic report, so a hallucination
        can change wording but can never introduce a fact, entity, technique, or evidence item
        (CLAUDE.md §10). Invalid model output raises ProviderInvalidOutput, which the resilience
        wrapper degrades to the deterministic report.
        """
        if report is None:
            from core.report.build import build_report

            report = build_report(case)
        raw = self._complete(REPORT_SYSTEM, _build_report_block(report))
        return _enrich_report_narrative(raw, report)

    def refine_recommendations(self, recommendations: list[Recommendation]) -> list[Recommendation]:
        """Refine ONLY the wording of already-evidenced recommendations; never the facts (S3).

        Evidence, counts, priority and risk score are copied verbatim from the input, so a
        hallucination can change phrasing but can never introduce a recommendation or a fact. The
        model may only rewrite the title/why/action prose, keyed by recommendation id. Invalid
        output raises ProviderInvalidOutput, which the resilience wrapper degrades to the
        deterministic wording.
        """
        if not recommendations:
            return []
        raw = self._complete(RECOMMEND_SYSTEM, _build_recommendations_block(recommendations))
        return _refine_recommendation_phrasings(raw, recommendations)

    def _call_anthropic(self, system: str, user: str) -> str:  # pragma: no cover - network
        if not self._api_key:
            raise ProviderUnavailable("ANTHROPIC_API_KEY is not configured")
        try:
            import anthropic
        except ModuleNotFoundError as exc:
            raise ProviderUnavailable("anthropic SDK is not installed") from exc
        client = anthropic.Anthropic(api_key=self._api_key, timeout=self._timeout)
        try:
            response = client.messages.create(
                model=self._model,
                max_tokens=1024,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
        except ProviderError:
            raise
        except Exception as exc:  # any SDK/network error → a typed error the seam degrades on
            raise _map_provider_error(exc) from exc
        self._record_usage(response, "complete")
        return _text_from_response(response)


def _build_untrusted_block(case: Case) -> str:
    deterministic = case.triage
    payload = {
        "title": case.title,
        "deterministic": {
            "severity": deterministic.severity.value if deterministic else None,
            "priority": deterministic.priority.value if deterministic else None,
            "score": deterministic.score if deterministic else None,
            "rules_fired": (
                [c.rule_id for c in deterministic.score_breakdown] if deterministic else []
            ),
        },
        "sources": sorted({ref.source for ref in case.source_refs}),
        "source_alert_ids": [ref.source_alert_id for ref in case.source_refs],
        "entities": [
            {"type": e.type.value, "value": e.value, "name": e.name} for e in case.entities
        ],
        "indicators": [{"type": i.type.value, "value": i.value} for i in case.indicators],
    }
    return fence_untrusted("untrusted_alert_data", payload)


def _build_report_block(report: Report) -> str:
    """The deterministic report's facts, handed to the model as data to write prose ABOUT."""
    payload = {
        "severity": report.severity.value if report.severity else None,
        "priority": report.priority.value if report.priority else None,
        "confidence": report.confidence,
        "confidence_rationale": report.confidence_rationale,
        "blast_radius": report.blast_radius,
        "affected_entities": report.affected_entities,
        "attack_techniques": [t.technique_id for t in report.attack_techniques],
        "evidence": [e.summary for e in report.evidence],
        "timeline": [e.what for e in report.timeline],
        "recommended_actions": [a.action for a in report.recommended_actions],
        "unresolved_questions": report.unresolved_questions,
        "current_executive_summary": report.executive_summary,
        "current_technical_summary": report.technical_summary,
    }
    return fence_untrusted("untrusted_case_facts", payload)


def _enrich_report_narrative(raw: str, base: Report) -> Report:
    """Apply the model's prose to ``base``, keeping ALL facts from the deterministic report."""
    data = _loads_object(raw)
    return base.model_copy(
        update={
            "report_source": ReportSource.llm_enriched,
            "degraded": False,
            "executive_summary": _opt_str(data.get("executive_summary")) or base.executive_summary,
            "technical_summary": _opt_str(data.get("technical_summary")) or base.technical_summary,
            # Only rationales (prose) may change; the set of actions is fixed by the deterministic
            # report, so the model can never add, drop, or alter a recommended action.
            "recommended_actions": _merge_action_rationales(
                base.recommended_actions, data.get("recommended_actions")
            ),
        }
    )


def _build_recommendations_block(recs: list[Recommendation]) -> str:
    """The evidenced recommendations handed to the model as data to RE-WORD (never to invent)."""
    payload = {
        "recommendations": [
            {
                "id": str(r.id),
                "kind": r.kind,
                "priority": r.priority.value,
                "evidence": [e.label for e in r.evidence],
                "current_title": r.title,
                "current_why_it_matters": r.why_it_matters,
                "current_recommended_action": r.recommended_action,
            }
            for r in recs
        ]
    }
    return fence_untrusted("untrusted_recommendation_facts", payload)


def _refine_recommendation_phrasings(raw: str, base: list[Recommendation]) -> list[Recommendation]:
    """Apply the model's prose to each recommendation BY ID, keeping every fact from the input.

    Only title/why/action prose may change. Recommendations the model omits keep their
    deterministic wording; ids the model invents are ignored — it can never add or drop a
    recommendation, evidence item, count, or priority.
    """
    data = _loads_object(raw)
    items = data.get("recommendations")
    if not isinstance(items, list):
        raise ProviderInvalidOutput("recommendation refinement missing 'recommendations' list")
    prose_by_id: dict[str, dict] = {}
    for item in items:
        if isinstance(item, dict) and item.get("id"):
            prose_by_id[str(item["id"])] = item
    out: list[Recommendation] = []
    for rec in base:
        prose = prose_by_id.get(str(rec.id))
        if not prose:
            out.append(rec)  # not refined → keep deterministic wording
            continue
        out.append(
            rec.model_copy(
                update={
                    "title": _opt_str(prose.get("title")) or rec.title,
                    "why_it_matters": _opt_str(prose.get("why_it_matters")) or rec.why_it_matters,
                    "recommended_action": (
                        _opt_str(prose.get("recommended_action")) or rec.recommended_action
                    ),
                    "source": RecommendationSource.llm_enriched,
                }
            )
        )
    return out


def _merge_action_rationales(
    base_actions: list[RecommendedAction], raw_actions: object
) -> list[RecommendedAction]:
    if not isinstance(raw_actions, list):
        return base_actions
    rationale_by_action: dict[str, str] = {}
    for item in raw_actions:
        if not isinstance(item, dict):
            continue
        action = str(item.get("action", "")).strip()
        rationale = str(item.get("rationale", "")).strip()
        if action and rationale:
            rationale_by_action[action] = rationale
    return [
        (
            action.model_copy(update={"rationale": rationale_by_action[action.action]})
            if action.action in rationale_by_action
            else action
        )
        for action in base_actions
    ]


# Minimum length for a token to count as citable evidence. Below this, a token is too low-entropy
# to ground a claim (a 1-2 char value matches almost anything). The bare source NAME is excluded
# entirely (below) because it is present in EVERY case and would let any claim "cite the source".
_MIN_CITABLE_LEN = 3


def _citable_facts(case: Case) -> set[str]:
    """The discrete data points a claim may cite — specific values actually present in the case.

    PRELAUNCH A2: the bare source *name* (e.g. ``azure_sentinel``) is NOT citable on its own — it is
    present in every case, so counting it as evidence let a fabricated verdict pass the grounding
    gate by merely naming the source. Only the specific finding id, the paired ``source:alert_id``,
    indicators, and entity values/names ground a claim.
    """
    facts: set[str] = set()
    for indicator in case.indicators:
        facts.add(indicator.value.strip().lower())
    for ref in case.source_refs:
        facts.add(ref.source_alert_id.strip().lower())
        # The paired form grounds a claim that cites the specific finding (not just the vendor).
        facts.add(f"{ref.source}:{ref.source_alert_id}".strip().lower())
    for entity in case.entities:
        facts.add(entity.value.strip().lower())
        if entity.name:
            facts.add(entity.name.strip().lower())
    return {fact for fact in facts if len(fact) >= _MIN_CITABLE_LEN}


def _token_cited(evidence_lower: str, fact: str) -> bool:
    """True if ``fact`` appears in ``evidence_lower`` as a whole token (boundary-delimited).

    PRELAUNCH A2: a substring match let "admin" ground a claim inside "administrator" and let the
    source name match anywhere. We require the match to be bordered by non-alphanumerics (or string
    edges), so ``203.0.113.5`` still matches inside ``203.0.113.5:443`` but ``admin`` does not match
    inside ``administrator``.
    """
    start = 0
    while True:
        idx = evidence_lower.find(fact, start)
        if idx == -1:
            return False
        before = evidence_lower[idx - 1] if idx > 0 else ""
        after = evidence_lower[idx + len(fact)] if idx + len(fact) < len(evidence_lower) else ""
        if not before.isalnum() and not after.isalnum():
            return True
        start = idx + 1


def _evidence_is_grounded(evidence: str, citable: set[str]) -> bool:
    """A claim's free-text evidence is grounded iff it cites a citable fact as a whole token."""
    low = evidence.lower()
    return any(_token_cited(low, fact) for fact in citable)


def _verdict_from_response(raw: str, deterministic: TriageVerdict, case: Case) -> TriageVerdict:
    data = _loads_object(raw)
    citable = _citable_facts(case)
    entity_values = {e.value.strip().lower() for e in case.entities}

    citations = _grounded_citations(data.get("evidence_citations"), citable)
    is_true_positive = _parse_bool_or_none(data.get("is_true_positive"))
    # A definitive verdict (true OR false) must rest on grounded evidence; uncertainty need not.
    if is_true_positive is not None and not citations:
        raise ProviderInvalidOutput("definitive verdict has no grounded evidence citation")

    return deterministic.model_copy(
        update={
            "verdict_source": VerdictSource.llm_enriched,
            "severity": _parse_severity(data),
            "priority": _parse_priority(data, deterministic.priority),
            "is_true_positive": is_true_positive,
            "confidence": _parse_confidence(data.get("confidence")),
            "confidence_rationale": _opt_str(data.get("confidence_rationale")),
            "blast_radius": _opt_str(data.get("blast_radius")),
            "affected_entities": _grounded_entities(data.get("affected_entities"), entity_values),
            "attack_techniques": _parse_techniques(data.get("attack_techniques")),
            "evidence_citations": citations,
            "summary": _opt_str(data.get("summary")) or deterministic.summary,
            "recommended_next_steps": _str_list(data.get("recommended_next_steps"))
            or deterministic.recommended_next_steps,
        }
    )


def _loads_object(raw: str) -> dict:
    text = raw.strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ProviderInvalidOutput("model did not return JSON") from None
        try:
            parsed = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise ProviderInvalidOutput(f"model JSON did not parse: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ProviderInvalidOutput("model JSON was not an object")
    return parsed


def _parse_severity(data: dict) -> Severity:
    try:
        return Severity(str(data["severity"]).strip().lower())
    except KeyError as exc:
        raise ProviderInvalidOutput("model output missing 'severity'") from exc
    except ValueError as exc:
        raise ProviderInvalidOutput(f"invalid severity: {data.get('severity')!r}") from exc


def _parse_priority(data: dict, fallback: Priority) -> Priority:
    raw = data.get("priority")
    if raw is None:
        return fallback
    try:
        return Priority(str(raw).strip().upper())
    except ValueError as exc:
        raise ProviderInvalidOutput(f"invalid priority: {raw!r}") from exc


def _parse_bool_or_none(value: object) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    raise ProviderInvalidOutput("is_true_positive must be true, false, or null")


def _parse_confidence(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ProviderInvalidOutput("confidence must be a number 0..1")
    return max(0.0, min(1.0, float(value)))


def _opt_str(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ProviderInvalidOutput("expected a string field")
    return value.strip() or None


def _str_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _grounded_citations(value: object, citable: set[str]) -> list[EvidenceCitation]:
    if not isinstance(value, list):
        return []
    grounded: list[EvidenceCitation] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        claim = str(item.get("claim", "")).strip()
        evidence = str(item.get("evidence", "")).strip()
        if not claim or not evidence:
            continue
        if _evidence_is_grounded(evidence, citable):
            grounded.append(EvidenceCitation(claim=claim, evidence=evidence))
        else:
            logger.warning("dropping ungrounded citation: %r", evidence)
    return grounded


def _grounded_entities(value: object, entity_values: set[str]) -> list[str]:
    if not isinstance(value, list):
        return []
    # Only distinctive (len>=3) entity values can ground an affected-entity claim, and the match
    # must be whole-token (PRELAUNCH A2) so a short value can't match inside an unrelated word.
    citable = {v for v in entity_values if len(v) >= _MIN_CITABLE_LEN}
    grounded: list[str] = []
    for item in value:
        text = str(item).strip()
        if text and _evidence_is_grounded(text, citable):
            grounded.append(text)
    return grounded


def _parse_techniques(value: object) -> list[AttackTechnique]:
    if not isinstance(value, list):
        return []
    techniques: list[AttackTechnique] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        technique_id = str(item.get("technique_id", "")).strip().upper()
        if _TECHNIQUE_RE.match(technique_id):  # ignore anything that is not a real ATT&CK id
            name = item.get("technique_name")
            techniques.append(
                AttackTechnique(
                    technique_id=technique_id,
                    technique_name=str(name).strip() if name else None,
                )
            )
    return techniques


def _history_to_messages(case_block: str, history: list) -> list[dict]:
    """Rebuild an Anthropic tool-use conversation from our trusted transcript (live path).

    Pure (operates on our own ``ToolExchange`` objects, not API output) so it is unit-tested with
    no network. ``json.dumps(..., default=str)`` keeps a non-serialisable tool result from crashing
    the request build.
    """
    messages: list[dict] = [{"role": "user", "content": [{"type": "text", "text": case_block}]}]
    for exchange in history:
        messages.append(
            {
                "role": "assistant",
                "content": [
                    {
                        "type": "tool_use",
                        "id": exchange.call.id,
                        "name": exchange.call.name,
                        "input": exchange.call.arguments,
                    }
                ],
            }
        )
        messages.append(
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": exchange.call.id,
                        "content": json.dumps(exchange.result, default=str),
                    }
                ],
            }
        )
    return messages


def _safe_int(value: object) -> int | None:
    """Coerce a token count defensively; None if it isn't a clean non-negative integer."""
    if isinstance(value, bool):  # bool is an int subclass — reject it explicitly
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float):
        return int(value) if value >= 0 else None
    if isinstance(value, str):
        try:
            parsed = int(value.strip())
        except ValueError:
            return None
        return parsed if parsed >= 0 else None
    return None


def _usage_from_response(
    response: object, model: str, kind: str
) -> tuple[UsageRecord | None, str | None]:
    """Extract token usage defensively. Returns ``(record, warning)``.

    ``record`` is None only when the response exposes no ``usage`` object at all. When usage exists
    but a token field is missing/unparseable we still record what we can AND return a warning, so a
    bad-usage call is a visible finding — never a silent £0.00 that corrupts the cost-per-case
    number (DERISK_LIVE_PATHS §1).
    """
    usage = getattr(response, "usage", None)
    if usage is None:
        return None, f"{kind}: response exposed no usage object — cost NOT captured for this call"
    raw_in = getattr(usage, "input_tokens", None)
    raw_out = getattr(usage, "output_tokens", None)
    in_tok = _safe_int(raw_in)
    out_tok = _safe_int(raw_out)
    warning: str | None = None
    if in_tok is None or out_tok is None:
        warning = (
            f"{kind}: usage tokens missing/unparseable (input={raw_in!r}, output={raw_out!r}) — "
            "recorded as 0; cost may be UNDERSTATED for this call"
        )
    record = UsageRecord(
        kind=kind, input_tokens=in_tok or 0, output_tokens=out_tok or 0, model=model
    )
    return record, warning


# Anthropic SDK error class names that are transient/retryable (network blip, throttle, 5xx).
# Matched by NAME (+ status_code) so this is testable with stub exceptions and resilient to SDK
# version differences. Everything else (auth/permission/bad-request) is a non-retryable config
# problem mapped to ProviderUnavailable.
_TRANSIENT_ERROR_NAMES = frozenset(
    {"APITimeoutError", "APIConnectionError", "RateLimitError", "InternalServerError"}
)


def _map_provider_error(exc: Exception) -> ProviderError:
    """Map any SDK/network exception to the typed error the resilience layer degrades on.

    Transient → ProviderTimeout (the seam retries with backoff); everything else →
    ProviderUnavailable. Duck-typed on class name + ``status_code`` so no real SDK exception object
    is needed to test it.
    """
    name = type(exc).__name__
    status = getattr(exc, "status_code", None)
    transient = (
        name in _TRANSIENT_ERROR_NAMES
        or status == 429
        or (isinstance(status, int) and status >= 500)
    )
    message = f"{name}: {exc}".strip()
    return ProviderTimeout(message) if transient else ProviderUnavailable(message)


def _text_from_response(response: object) -> str:
    """Concatenate text blocks from a real Anthropic message response, defensively.

    A surprising-but-valid response (no text blocks, extra block types) yields ""; a structurally
    broken one (content not iterable) raises ProviderInvalidOutput, which the seam degrades on.
    """
    content = getattr(response, "content", None)
    if content is None:
        return ""
    if not isinstance(content, (list, tuple)):
        raise ProviderInvalidOutput("Anthropic response.content was not a list")
    parts: list[str] = []
    for block in content:
        if getattr(block, "type", None) == "text":
            text = getattr(block, "text", None)
            if text:
                parts.append(str(text))
    return "".join(parts)


def _response_to_step(response: object) -> AgentStep:
    """Map a real Anthropic message response to our internal AgentStep, defensively.

    Handles: missing/None content, multi-block responses, unknown (forward-compatible) block types,
    and tool_use blocks. A malformed tool_use (missing id/name, non-mapping input) or non-list
    content raises ProviderInvalidOutput — the resilience layer degrades on it without retrying.
    """
    content = getattr(response, "content", None)
    if content is None:
        content = []
    if not isinstance(content, (list, tuple)):
        raise ProviderInvalidOutput("Anthropic response.content was not a list")
    tool_calls: list[ToolCall] = []
    text_parts: list[str] = []
    for block in content:
        kind = getattr(block, "type", None)
        if kind == "tool_use":
            name = getattr(block, "name", None)
            block_id = getattr(block, "id", None)
            if not name or not block_id:
                raise ProviderInvalidOutput("tool_use block missing id/name")
            raw_input = getattr(block, "input", None)
            try:
                arguments = dict(raw_input) if raw_input else {}
            except (TypeError, ValueError) as exc:
                raise ProviderInvalidOutput("tool_use block input was not a mapping") from exc
            tool_calls.append(ToolCall(id=str(block_id), name=str(name), arguments=arguments))
        elif kind == "text":
            text = getattr(block, "text", None)
            if text:
                text_parts.append(str(text))
        # Unknown block types are ignored on purpose (forward-compatible with new API block kinds).
    if tool_calls:
        return AgentStep(tool_calls=tool_calls)
    return AgentStep(final_text="".join(text_parts))
