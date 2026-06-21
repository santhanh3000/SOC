"""Provider report enrichment (Phase 5): refines narrative ONLY, never facts, degrades safely."""

from __future__ import annotations

import json
from uuid import uuid4

from core.judgement import (
    ClaudeProvider,
    NullProvider,
    ProviderUnavailable,
    ResilienceConfig,
    ResilientProvider,
)
from core.report.build import build_report, report_for_case
from core.schema import (
    AttackTechnique,
    Case,
    Entity,
    EntityType,
    Indicator,
    IndicatorType,
    Priority,
    ReportSource,
    Severity,
    SourceRef,
    TriageVerdict,
)


def _case() -> Case:
    return Case(
        tenant_id="tenant-a",
        title="Suspicious sign-in for jdoe",
        severity=Severity.high,
        priority=Priority.p2,
        alert_ids=[uuid4()],
        source_refs=[SourceRef(source="azure_sentinel", source_alert_id="alert-1")],
        entities=[Entity(type=EntityType.account, value="jdoe@contoso.com")],
        indicators=[Indicator(type=IndicatorType.ipv4, value="203.0.113.5")],
        attack_techniques=[AttackTechnique(technique_id="T1078", technique_name="Valid Accounts")],
        triage=TriageVerdict(
            severity=Severity.high,
            priority=Priority.p2,
            score=12.0,
            dedup_key="dk-1",
            confidence=0.4,
            recommended_next_steps=["Review jdoe@contoso.com sign-in history.", "Check MFA."],
        ),
    )


_REPORT_RESPONSE = json.dumps(
    {
        "executive_summary": "Refined exec summary for jdoe@contoso.com.",
        "technical_summary": "Refined technical summary referencing alert-1.",
        "recommended_actions": [
            {
                "action": "Review jdoe@contoso.com sign-in history.",
                "rationale": "Confirm whether the sign-in was the genuine user.",
            },
            # An action the deterministic report never proposed — must be ignored, never added.
            {"action": "Wipe the laptop", "rationale": "should be dropped"},
        ],
    }
)


def test_enrichment_changes_narrative_but_never_facts():
    base = build_report(_case())
    provider = ClaudeProvider(complete=lambda system, user: _REPORT_RESPONSE)

    enriched = provider.write_report(_case(), report=base)

    # Narrative was refined; provenance flips to llm_enriched.
    assert enriched.report_source is ReportSource.llm_enriched
    assert enriched.executive_summary == "Refined exec summary for jdoe@contoso.com."
    assert enriched.technical_summary == "Refined technical summary referencing alert-1."

    # Every FACT is identical to the deterministic report — enrichment cannot introduce any.
    assert enriched.severity == base.severity
    assert enriched.priority == base.priority
    assert enriched.confidence == base.confidence
    assert enriched.affected_entities == base.affected_entities
    assert enriched.attack_techniques == base.attack_techniques
    assert enriched.evidence == base.evidence
    assert enriched.timeline == base.timeline

    # The set of recommended actions is fixed; only the rationale (prose) may change, and a
    # model-invented action ("Wipe the laptop") is never added.
    assert [a.action for a in enriched.recommended_actions] == [
        a.action for a in base.recommended_actions
    ]
    assert enriched.recommended_actions[0].rationale == (
        "Confirm whether the sign-in was the genuine user."
    )
    assert all(a.action != "Wipe the laptop" for a in enriched.recommended_actions)


def test_report_for_case_without_provider_is_deterministic():
    report = report_for_case(_case(), provider=None)
    assert report.report_source is ReportSource.deterministic
    assert report.degraded is False


def test_report_for_case_with_null_provider_is_deterministic_not_degraded():
    provider = ResilientProvider(NullProvider(), tenant_id="tenant-a")
    report = report_for_case(_case(), provider=provider)
    # The no-LLM tier does not attempt enrichment, so this is the product, not a degraded fallback.
    assert report.report_source is ReportSource.deterministic
    assert report.degraded is False


def test_report_enrichment_degrades_to_deterministic_on_provider_failure():
    def boom(system: str, user: str) -> str:
        raise ProviderUnavailable("provider down")

    provider = ResilientProvider(
        ClaudeProvider(complete=boom),
        tenant_id="tenant-a",
        config=ResilienceConfig(timeout_seconds=0.0, backoff_base=0.0),
    )
    report = report_for_case(_case(), provider=provider)

    # Provider failure never blocks or corrupts the report: we keep the deterministic one, flagged.
    assert report.report_source is ReportSource.deterministic
    assert report.degraded is True
    assert report.executive_summary  # still a complete report
