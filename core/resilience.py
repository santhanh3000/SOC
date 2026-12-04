"""Shared resilience primitives — the same guarantees the LLM provider already has, reusable for
the database and connector layers so OwlSOC degrades instead of crashing (OPERATIONAL_HARDENING).

These were proven first in :mod:`core.judgement.resilient` (the "the SOC never goes down because of
the LLM" layer); they are lifted here verbatim so the DB and connector layers inherit exactly the
same bounded-timeout / bounded-retry / circuit-breaker behaviour, for consistency. The judgement
module re-exports them, so every existing import path still works.

Nothing here makes a network call, a DB call, or an API call — it is pure control-flow plumbing.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from dataclasses import dataclass
from enum import StrEnum

logger = logging.getLogger(__name__)

EventSink = Callable[[str, dict], None]


class TimeoutExceeded(TimeoutError):
    """A guarded call exceeded its wall-clock budget (generic; layers map it to their own type)."""


def call_with_timeout[T](fn: Callable[[], T], timeout: float | None) -> T:
    """Run ``fn`` under a hard wall-clock ``timeout`` (seconds); ``None``/<=0 means no limit.

    Used so a single slow dependency (DB connect, connector fetch, provider call) cannot hang the
    pipeline. Raises :class:`TimeoutExceeded` if the budget is blown.

    CONTRACT — the timeout unblocks the CALLER, not ``fn``. Python cannot kill a thread, so on a
    timeout the worker keeps running until ``fn`` returns on its own; ``shutdown(wait=False)`` just
    stops waiting for it. This is safe ONLY because every guarded callable carries its OWN inner
    deadline (the Anthropic SDK's ``timeout``, ``connect_timeout``, connector HTTP timeouts), so the
    parked thread always drains shortly after. Any new caller MUST guard a self-bounding callable —
    do not wrap a truly-uncancellable blocking call here, or it will leak a thread per timeout.
    """
    if not timeout or timeout <= 0:
        return fn()
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(fn)
    try:
        return future.result(timeout=timeout)
    except FuturesTimeout as exc:
        raise TimeoutExceeded(f"call exceeded {timeout}s") from exc
    finally:
        executor.shutdown(wait=False)


class CircuitState(StrEnum):
    closed = "closed"
    open = "open"
    half_open = "half_open"


class CircuitBreaker:
    """Opens after N consecutive failures; half-opens after a recovery window to test recovery.

    A clock is injectable so tests advance time deterministically without sleeping.
    """

    def __init__(
        self,
        *,
        failure_threshold: int = 3,
        recovery_seconds: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._threshold = failure_threshold
        self._recovery = recovery_seconds
        self._clock = clock
        self.failures = 0
        self.state = CircuitState.closed
        self._opened_at: float | None = None

    def allow(self) -> bool:
        if self.state is CircuitState.open:
            if self._opened_at is not None and self._clock() - self._opened_at >= self._recovery:
                self.state = CircuitState.half_open
                return True
            return False
        return True

    def record_success(self) -> None:
        self.failures = 0
        self.state = CircuitState.closed
        self._opened_at = None

    def record_failure(self) -> bool:
        """Record a failed operation; return True if the circuit just transitioned to open."""
        self.failures += 1
        if self.state is CircuitState.half_open or self.failures >= self._threshold:
            newly_opened = self.state is not CircuitState.open
            self.state = CircuitState.open
            self._opened_at = self._clock()
            return newly_opened
        return False


@dataclass(frozen=True)
class RetryPolicy:
    """Bounded retry with exponential backoff. ``max_retries`` is the EXTRA attempts after the
    first (so total tries = max_retries + 1). ``timeout`` guards each individual attempt."""

    max_retries: int = 3
    backoff_base: float = 0.05
    max_backoff: float = 2.0
    timeout: float | None = None


def retry_call[T](
    fn: Callable[[], T],
    *,
    policy: RetryPolicy,
    retry_on: Iterable[type[BaseException]],
    on_attempt: EventSink | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Call ``fn`` with bounded retry + exponential backoff, retrying only ``retry_on`` errors.

    Non-listed exceptions propagate immediately (not transient). After the attempts are exhausted
    the last transient error is re-raised — the caller maps it to a typed "unavailable" + degrades.
    Each attempt is guarded by ``policy.timeout`` (if set); a timeout counts as a retryable failure
    when :class:`TimeoutExceeded` is in ``retry_on``.
    """
    retryable = tuple(retry_on)
    attempts = policy.max_retries + 1
    for attempt in range(1, attempts + 1):
        try:
            return call_with_timeout(fn, policy.timeout)
        except retryable as exc:
            if on_attempt is not None:
                on_attempt("attempt_failed", {"attempt": attempt, "error": str(exc)})
            if attempt >= attempts:
                raise
            delay = min(policy.backoff_base * (2 ** (attempt - 1)), policy.max_backoff)
            if on_attempt is not None:
                on_attempt("retry", {"attempt": attempt, "delay": round(delay, 4)})
            sleep(delay)
    raise RuntimeError("retry_call exhausted without returning")  # pragma: no cover
