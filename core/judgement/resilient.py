"""Resilience layer: the "the SOC never goes down because of the LLM" guarantee, in code.

Wraps a JudgementProvider so any failure degrades to the deterministic verdict instead of
dropping, delaying, or suppressing the case. Implements a bounded timeout, bounded retry with
backoff, and a circuit breaker, and emits an audit/observability event for every outcome
(CLAUDE.md §7). On degradation it returns the deterministic verdict and flags the case
``degraded`` — it never drops the alert and never defaults to benign.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass

from core.judgement.base import (
    JudgementProvider,
    ProviderError,
    ProviderInvalidOutput,
    ProviderTimeout,
    ProviderUnavailable,
)
from core.judgement.null import NullProvider
from core.resilience import CircuitBreaker, CircuitState, TimeoutExceeded
from core.resilience import call_with_timeout as _guarded_call
from core.schema import Case, Recommendation, Report, TriageVerdict

# CircuitBreaker / CircuitState now live in core.resilience (shared with the DB + connector layers);
# re-exported here so every existing import path (and the judgement package __init__) is unchanged.
__all__ = [
    "CircuitBreaker",
    "CircuitState",
    "EnrichmentOutcome",
    "ResilienceConfig",
    "ResilientProvider",
]

logger = logging.getLogger(__name__)

EventSink = Callable[[str, dict], None]


@dataclass(frozen=True)
class ResilienceConfig:
    timeout_seconds: float = 20.0
    # The agentic investigation runs ONCE under this single generous ceiling (no retry). It is
    # already internally bounded (InvestigationBounds: iterations, tool calls, wall-clock + the
    # provider's per-call timeout), so it must comfortably exceed that envelope — the loop (~30s) +
    # forced synthesis + one parse-retry — without the single-call retry that caused overlapping
    # investigations to starve each other (FIX_INVESTIGATION).
    investigation_timeout_seconds: float = 150.0
    max_retries: int = 2  # additional attempts after the first
    backoff_base: float = 0.05
    failure_threshold: int = 3  # consecutive failed enrichments before the circuit opens
    recovery_seconds: float = 30.0


@dataclass
class EnrichmentOutcome:
    verdict: TriageVerdict
    degraded: bool
    provider: str


def _call_with_timeout[T](fn: Callable[[], T], timeout: float | None) -> T:
    """Guard a provider call with a wall-clock timeout, mapping it to the provider's typed error.

    Delegates to the shared :func:`core.resilience.call_with_timeout` (same ThreadPoolExecutor
    mechanism the DB/connector layers use) and re-raises its generic timeout as ``ProviderTimeout``
    so the existing retry/degrade classification is unchanged. Kept as a module symbol because the
    eval diagnostics import it.
    """
    try:
        return _guarded_call(fn, timeout)
    except TimeoutExceeded as exc:
        raise ProviderTimeout(f"provider call exceeded {timeout}s") from exc


class ResilientProvider:
    """Wraps a primary provider; degrades to ``fallback`` (NullProvider) on any failure."""

    def __init__(
        self,
        primary: JudgementProvider,
        *,
        tenant_id: str,
        fallback: JudgementProvider | None = None,
        config: ResilienceConfig | None = None,
        breaker: CircuitBreaker | None = None,
        on_event: EventSink | None = None,
    ) -> None:
        self._primary = primary
        self._fallback = fallback or NullProvider()
        self._config = config or ResilienceConfig()
        self._breaker = breaker or CircuitBreaker(
            failure_threshold=self._config.failure_threshold,
            recovery_seconds=self._config.recovery_seconds,
        )
        self._tenant_id = tenant_id
        self._on_event = on_event
        self.name = primary.name
        self.data_destination = primary.data_destination

    # JudgementProvider interface -------------------------------------------------
    def triage_enrich(self, case: Case) -> TriageVerdict:
        return self.enrich(case).verdict

    def investigate(self, case: Case, *, toolbox=None, bounds=None):
        """Run the agentic investigation resiliently; degrade to None (skip) on any failure."""
        if not self._breaker.allow():
            self._emit("investigation_skipped", {"reason": "circuit_open"})
            return None
        try:
            # The agentic investigation is ALREADY internally bounded (InvestigationBounds:
            # iterations, tool calls, wall-clock) and every API call carries the provider's own
            # timeout — so it runs ONCE under a single generous ceiling, NOT the single-call
            # timeout+retry. Retrying would abandon the slow thread and spawn overlapping
            # investigations that starve each other past the timeout — the FIX_INVESTIGATION
            # root cause. A provider error still degrades to None (the deterministic floor).
            result = _call_with_timeout(
                lambda: self._primary.investigate(case, toolbox=toolbox, bounds=bounds),
                self._config.investigation_timeout_seconds,
            )
        except ProviderError as exc:
            if self._breaker.record_failure():
                self._emit("circuit_opened", {"failures": self._breaker.failures})
            self._emit("investigation_degraded", {"reason": type(exc).__name__})
            return None
        self._breaker.record_success()
        return result

    def write_report(self, case: Case, *, report: Report | None = None) -> Report | None:
        """Refine the report narrative resiliently; degrade to None (keep deterministic) on any
        failure, so a provider problem never blocks or corrupts the report (CLAUDE.md §2)."""
        if not self._breaker.allow():
            self._emit("report_skipped", {"reason": "circuit_open"})
            return None
        try:
            result = self._attempt(lambda: self._primary.write_report(case, report=report))
        except ProviderError as exc:
            if self._breaker.record_failure():
                self._emit("circuit_opened", {"failures": self._breaker.failures})
            self._emit("report_degraded", {"reason": type(exc).__name__})
            return None
        self._breaker.record_success()
        return result

    def refine_recommendations(
        self, recommendations: list[Recommendation]
    ) -> list[Recommendation] | None:
        """Refine recommendation wording resiliently; degrade to None (keep deterministic) on any
        failure, so a provider problem never blocks or corrupts the advice (CLAUDE.md §2)."""
        if not self._breaker.allow():
            self._emit("recommend_refine_skipped", {"reason": "circuit_open"})
            return None
        refine = getattr(self._primary, "refine_recommendations", None)
        if refine is None:
            return None
        try:
            result = self._attempt(lambda: refine(recommendations))
        except ProviderError as exc:
            if self._breaker.record_failure():
                self._emit("circuit_opened", {"failures": self._breaker.failures})
            self._emit("recommend_refine_degraded", {"reason": type(exc).__name__})
            return None
        self._breaker.record_success()
        return result

    # Resilient enrichment --------------------------------------------------------
    def enrich(self, case: Case) -> EnrichmentOutcome:
        if not self._breaker.allow():
            self._emit("degraded", {"reason": "circuit_open"})
            return self._degrade(case)
        start = time.monotonic()
        try:
            verdict = self._attempt(lambda: self._primary.triage_enrich(case))
        except ProviderError as exc:
            if self._breaker.record_failure():
                self._emit("circuit_opened", {"failures": self._breaker.failures})
            self._emit("degraded", {"reason": type(exc).__name__, "error": str(exc)})
            return self._degrade(case)
        was_half_open = self._breaker.state is CircuitState.half_open
        self._breaker.record_success()
        if was_half_open:
            self._emit("circuit_closed", {})
        self._emit("provider_succeeded", {"ms": round((time.monotonic() - start) * 1000)})
        return EnrichmentOutcome(verdict=verdict, degraded=False, provider=self._primary.name)

    def _attempt[T](self, call: Callable[[], T]) -> T:
        attempts = self._config.max_retries + 1
        for attempt in range(1, attempts + 1):
            try:
                return _call_with_timeout(call, self._config.timeout_seconds)
            except ProviderInvalidOutput:
                raise  # not transient — degrade immediately
            except (ProviderTimeout, ProviderUnavailable) as exc:
                self._emit("provider_attempt_failed", {"attempt": attempt, "error": str(exc)})
                if attempt >= attempts:
                    raise
                self._emit("provider_retry", {"attempt": attempt})
                time.sleep(self._config.backoff_base * (2 ** (attempt - 1)))
        raise ProviderUnavailable(
            "retries exhausted"
        )  # pragma: no cover - loop always returns/raises

    def _degrade(self, case: Case) -> EnrichmentOutcome:
        verdict = self._fallback.triage_enrich(case)
        return EnrichmentOutcome(verdict=verdict, degraded=True, provider=self._fallback.name)

    def _emit(self, action: str, detail: dict) -> None:
        logger.info(
            "judgement %s tenant=%s provider=%s %s",
            action,
            self._tenant_id,
            self._primary.name,
            detail,
        )
        if self._on_event is not None:
            self._on_event(action, {"provider": self._primary.name, **detail})
