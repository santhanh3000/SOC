"""In-process per-principal rate limiting (Phase 6 hardening basics, CLAUDE.md §7).

A fixed-window counter keyed by principal. This is defence-in-depth against runaway/abusive
callers, not a WAF or a distributed limiter — for multi-process deployments put a real limiter
(or an API gateway) in front. The limiter lives on ``app.state`` so each app instance is isolated
(important for tests).
"""

from __future__ import annotations

import time


class RateLimiter:
    def __init__(self, *, limit_per_minute: int, window_seconds: float = 60.0) -> None:
        self._limit = max(1, limit_per_minute)
        self._window = window_seconds
        self._buckets: dict[str, tuple[float, int]] = {}

    def allow(self, key: str, *, now: float | None = None) -> bool:
        """Record a request for ``key`` and return whether it is within budget."""
        now = time.monotonic() if now is None else now
        start, count = self._buckets.get(key, (now, 0))
        if now - start >= self._window:  # window elapsed -> reset
            start, count = now, 0
        count += 1
        self._buckets[key] = (start, count)
        return count <= self._limit

    def reset(self) -> None:
        self._buckets.clear()
