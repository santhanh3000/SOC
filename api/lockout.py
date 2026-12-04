"""Per-account failed-authentication throttling (brute-force / credential-stuffing defence).

The per-IP limiter (:mod:`api.ratelimit`) throttles a single noisy source, but it does not stop a
*distributed* guess against ONE account — a botnet spreading attempts across many IPs stays under
every per-IP budget. This adds the complementary control: a budget per **account identifier**,
regardless of where attempts come from (Cyber Essentials "user access control"; ISO 27001 A.8.5).

Design constraints that matter for a security product:

* **No account enumeration.** Attempts are tracked for *any* submitted identifier, whether or not it
  exists, and a locked identifier gets the same response shape either way — so "is this account
  locked?" never reveals "does this account exist?".
* **Bounded memory.** An attacker submitting endless distinct identifiers must not grow this
  structure without limit; it is capped and evicts the oldest entries, so the defence cannot become
  a memory-exhaustion vector itself.
* **Self-healing.** A lockout expires after a cooling-off window rather than requiring an admin to
  unlock, so a griefer cannot permanently deny a real user their account by burning attempts.
* **In-process, like the rate limiter.** Per-worker state; with multiple replicas the effective
  budget multiplies. It is defence-in-depth, NOT a substitute for the identity provider's own
  protection — see the note in ``docs/`` about production sign-in being Supabase Auth.
"""

from __future__ import annotations

import time
from collections import OrderedDict


class LoginThrottle:
    """Track failed attempts per identifier; lock the identifier out for a cooling-off window."""

    def __init__(
        self,
        *,
        max_failures: int = 5,
        window_seconds: float = 900.0,
        lockout_seconds: float = 900.0,
        max_tracked: int = 10_000,
    ) -> None:
        self._max_failures = max(1, max_failures)
        self._window = window_seconds
        self._lockout = lockout_seconds
        self._max_tracked = max(1, max_tracked)
        # identifier -> (first_failure_at, failure_count, locked_until)
        self._entries: OrderedDict[str, tuple[float, int, float]] = OrderedDict()

    @staticmethod
    def _key(identifier: str) -> str:
        return identifier.strip().lower()

    def _evict_if_needed(self) -> None:
        while len(self._entries) > self._max_tracked:
            self._entries.popitem(last=False)  # oldest first

    def is_locked(self, identifier: str, *, now: float | None = None) -> bool:
        """Whether this identifier is currently in its cooling-off window."""
        now = time.monotonic() if now is None else now
        entry = self._entries.get(self._key(identifier))
        if entry is None:
            return False
        _, _, locked_until = entry
        return locked_until > now

    def record_failure(self, identifier: str, *, now: float | None = None) -> bool:
        """Record a failed attempt. Returns True if this attempt caused a lockout.

        Tracked for any identifier — existent or not — so the structure of the response cannot be
        used to enumerate accounts.
        """
        now = time.monotonic() if now is None else now
        key = self._key(identifier)
        first_at, count, locked_until = self._entries.get(key, (now, 0, 0.0))

        if locked_until > now:  # already locked; keep it locked, don't extend indefinitely
            self._entries.move_to_end(key)
            return False
        if now - first_at >= self._window:  # stale window -> start a fresh one
            first_at, count = now, 0

        count += 1
        just_locked = count >= self._max_failures
        locked_until = now + self._lockout if just_locked else 0.0
        self._entries[key] = (first_at, count, locked_until)
        self._entries.move_to_end(key)
        self._evict_if_needed()
        return just_locked

    def record_success(self, identifier: str) -> None:
        """Clear the counter after a genuine sign-in."""
        self._entries.pop(self._key(identifier), None)

    def retry_after_seconds(self, identifier: str, *, now: float | None = None) -> int:
        """Seconds remaining on the lockout (0 if not locked) — for the Retry-After header."""
        now = time.monotonic() if now is None else now
        entry = self._entries.get(self._key(identifier))
        if entry is None:
            return 0
        _, _, locked_until = entry
        return max(0, int(round(locked_until - now)))

    def reset(self) -> None:
        self._entries.clear()
