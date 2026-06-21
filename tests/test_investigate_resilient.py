from __future__ import annotations

import time

from core.judgement import ProviderUnavailable, ResilienceConfig, ResilientProvider
from core.judgement.base import DataDestination
from core.judgement.resilient import CircuitBreaker
from core.schema import Case, Investigation, Priority, ScoreContribution, Severity, TriageVerdict

_FAST = ResilienceConfig(timeout_seconds=0.0, max_retries=0, backoff_base=0.0)


class _SlowInvestigator:
    """Investigates successfully, but takes longer than a single-call timeout would allow."""

    name = "claude"
    data_destination = DataDestination.anthropic_api

    def __init__(self, delay: float):
        self._delay = delay

    def triage_enrich(self, case):
        return case.triage

    def investigate(self, case, *, toolbox=None, bounds=None):
        time.sleep(self._delay)
        return Investigation(root_cause_hypothesis="account compromise")

    def write_report(self, case, *, report=None):
        return None


class _FailingInvestigator:
    name = "claude"
    data_destination = DataDestination.anthropic_api

    def __init__(self):
        self.investigate_calls = 0

    def triage_enrich(self, case):
        return case.triage

    def investigate(self, case, *, toolbox=None, bounds=None):
        self.investigate_calls += 1
        raise ProviderUnavailable("provider down")

    def write_report(self, case, *, report=None):
        return None


def _case() -> Case:
    return Case(
        tenant_id="t1",
        title="t",
        severity=Severity.high,
        priority=Priority.p1,
        triage=TriageVerdict(
            severity=Severity.high,
            priority=Priority.p1,
            score=50.0,
            score_breakdown=[
                ScoreContribution(rule_id="severity_high", description="x", points=50.0)
            ],
            summary="s",
            dedup_key="dk",
        ),
    )


def test_investigation_degrades_to_none_on_failure():
    primary = _FailingInvestigator()
    resilient = ResilientProvider(primary, tenant_id="t1", config=_FAST)
    assert resilient.investigate(_case(), toolbox=object(), bounds=None) is None
    assert primary.investigate_calls == 1  # attempted, then degraded (no investigation lost)


def test_investigation_skipped_when_circuit_open():
    primary = _FailingInvestigator()
    breaker = CircuitBreaker(failure_threshold=1)
    breaker.record_failure()  # trip the circuit
    resilient = ResilientProvider(primary, tenant_id="t1", config=_FAST, breaker=breaker)
    assert resilient.investigate(_case(), toolbox=object()) is None
    assert primary.investigate_calls == 0  # circuit open -> provider not called at all


def test_investigation_runs_under_its_own_ceiling_not_the_single_call_timeout():
    # The investigation takes longer than the short single-call timeout (used for enrich/report) but
    # well under its own ceiling — it must run to completion and ATTACH, not be killed and degraded
    # (FIX_INVESTIGATION). The short timeout_seconds must NOT apply to it.
    primary = _SlowInvestigator(delay=0.2)
    cfg = ResilienceConfig(
        timeout_seconds=0.01, investigation_timeout_seconds=5.0, max_retries=2, backoff_base=0.0
    )
    resilient = ResilientProvider(primary, tenant_id="t1", config=cfg)
    result = resilient.investigate(_case(), toolbox=object(), bounds=None)
    assert result is not None
    assert result.root_cause_hypothesis == "account compromise"


def test_investigation_is_not_retried():
    # A failing investigation degrades immediately and is NOT retried — retrying spawned overlapping
    # investigations that starved each other past the timeout (the FIX_INVESTIGATION root cause).
    primary = _FailingInvestigator()
    cfg = ResilienceConfig(investigation_timeout_seconds=5.0, max_retries=2, backoff_base=0.0)
    resilient = ResilientProvider(primary, tenant_id="t1", config=cfg)
    assert resilient.investigate(_case(), toolbox=object(), bounds=None) is None
    assert primary.investigate_calls == 1  # exactly one attempt despite max_retries=2
