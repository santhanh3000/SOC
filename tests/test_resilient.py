from __future__ import annotations

import time

from core.judgement import (
    ProviderInvalidOutput,
    ProviderUnavailable,
    ResilienceConfig,
    ResilientProvider,
)
from core.judgement.base import DataDestination
from core.judgement.resilient import CircuitBreaker, CircuitState
from core.schema import (
    Alert,
    Case,
    Priority,
    ScoreContribution,
    Severity,
    TriageVerdict,
    VerdictSource,
)

# Fast config: timeout disabled (inline calls), no backoff delay.
FAST = ResilienceConfig(timeout_seconds=0.0, max_retries=2, backoff_base=0.0, failure_threshold=3)


def _deterministic() -> TriageVerdict:
    return TriageVerdict(
        severity=Severity.high,
        priority=Priority.p2,
        score=50.0,
        score_breakdown=[ScoreContribution(rule_id="severity_high", description="x", points=50.0)],
        summary="det",
        recommended_next_steps=[],
        dedup_key="dk",
    )


def _enriched() -> TriageVerdict:
    return _deterministic().model_copy(update={"verdict_source": VerdictSource.llm_enriched})


def _case() -> Case:
    return Case(tenant_id="t1", title="t", severity=Severity.high, triage=_deterministic())


class StubProvider:
    name = "claude"
    data_destination = DataDestination.anthropic_api

    def __init__(self, *, fail_times=0, exc=ProviderUnavailable, sleep=0.0):
        self.calls = 0
        self._fail_times = fail_times
        self._exc = exc
        self._sleep = sleep

    def triage_enrich(self, case: Case) -> TriageVerdict:
        self.calls += 1
        if self._sleep:
            time.sleep(self._sleep)
        if self.calls <= self._fail_times:
            raise self._exc("boom")
        return _enriched()

    def investigate(self, case, *, toolbox=None, bounds=None):  # pragma: no cover - unused here
        return None

    def write_report(self, case, *, report=None):  # pragma: no cover - unused here
        return None


def test_success_returns_enriched_not_degraded():
    primary = StubProvider(fail_times=0)
    outcome = ResilientProvider(primary, tenant_id="t1", config=FAST).enrich(_case())
    assert outcome.degraded is False
    assert outcome.verdict.verdict_source is VerdictSource.llm_enriched
    assert primary.calls == 1


def test_retries_then_succeeds():
    primary = StubProvider(fail_times=2, exc=ProviderUnavailable)
    outcome = ResilientProvider(primary, tenant_id="t1", config=FAST).enrich(_case())
    assert outcome.degraded is False
    assert primary.calls == 3  # 1 initial + 2 retries


def test_exhausted_retries_degrade_to_deterministic():
    primary = StubProvider(fail_times=99, exc=ProviderUnavailable)
    case = _case()
    outcome = ResilientProvider(primary, tenant_id="t1", config=FAST).enrich(case)
    assert outcome.degraded is True
    assert outcome.verdict is case.triage  # deterministic verdict, unchanged
    assert outcome.verdict.verdict_source is VerdictSource.deterministic
    assert primary.calls == 3


def test_invalid_output_degrades_without_retry():
    primary = StubProvider(fail_times=99, exc=ProviderInvalidOutput)
    outcome = ResilientProvider(primary, tenant_id="t1", config=FAST).enrich(_case())
    assert outcome.degraded is True
    assert primary.calls == 1  # invalid output is not retried


def test_slow_provider_is_bounded_and_degrades():
    primary = StubProvider(fail_times=0, sleep=0.3)
    config = ResilienceConfig(timeout_seconds=0.02, max_retries=0, backoff_base=0.0)
    outcome = ResilientProvider(primary, tenant_id="t1", config=config).enrich(_case())
    assert outcome.degraded is True  # hung call bounded by timeout, never freezes


def test_circuit_breaker_opens_then_recovers():
    fake_time = [0.0]
    breaker = CircuitBreaker(failure_threshold=2, recovery_seconds=5.0, clock=lambda: fake_time[0])
    primary = StubProvider(fail_times=2, exc=ProviderUnavailable)  # calls 1-2 fail, then succeed
    config = ResilienceConfig(timeout_seconds=0.0, max_retries=0, backoff_base=0.0)
    resilient = ResilientProvider(primary, tenant_id="t1", config=config, breaker=breaker)
    case = _case()

    assert resilient.enrich(case).degraded is True  # failure 1
    assert resilient.enrich(case).degraded is True  # failure 2 -> opens
    assert breaker.state is CircuitState.open
    calls_when_open = primary.calls

    # circuit open: provider is not called, immediate degrade
    assert resilient.enrich(case).degraded is True
    assert primary.calls == calls_when_open

    # after the recovery window: half-open, provider retried, now succeeds -> closed
    fake_time[0] = 10.0
    outcome = resilient.enrich(case)
    assert outcome.degraded is False
    assert breaker.state is CircuitState.closed


def test_build_cases_applies_enriched_verdict():
    from core.judgement.claude import ClaudeProvider
    from core.triage.engine import build_cases

    claude = ClaudeProvider(
        complete=lambda s, u: (
            '{"severity": "critical", "is_true_positive": true, '
            '"evidence_citations": [{"claim": "finding", "evidence": "A-1"}]}'
        )
    )

    def resolve(tenant_id: str) -> ResilientProvider:
        return ResilientProvider(claude, tenant_id=tenant_id, config=FAST)

    alert = Alert(
        tenant_id="t1",
        source="azure_sentinel",
        source_alert_id="A-1",
        title="t",
        severity=Severity.high,
    )
    case = build_cases([alert], resolve=resolve)[0]
    assert case.degraded is False
    assert case.triage.verdict_source is VerdictSource.llm_enriched
    assert case.severity is Severity.critical  # case severity follows the enriched verdict
