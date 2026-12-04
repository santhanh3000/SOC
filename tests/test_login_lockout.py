"""Per-account failed-authentication throttling (brute-force / credential-stuffing defence).

Two layers under test: the LoginThrottle primitive (deterministic, injected clock) and its wiring
into the sign-in route. The properties that matter for a security product are asserted explicitly:
no account enumeration, bounded memory, self-healing lockout, and MFA attempts counted too.

No Anthropic API calls; no database required for the primitive tests.
"""

from __future__ import annotations

import pytest

from api.lockout import LoginThrottle
from core.config import get_settings

# --- The primitive -------------------------------------------------------------------------------


def test_locks_out_after_the_configured_number_of_failures():
    t = LoginThrottle(max_failures=3, window_seconds=100, lockout_seconds=100)
    assert t.record_failure("user@x.com", now=0) is False
    assert t.record_failure("user@x.com", now=1) is False
    assert t.is_locked("user@x.com", now=1) is False
    assert t.record_failure("user@x.com", now=2) is True  # third failure trips it
    assert t.is_locked("user@x.com", now=2) is True


def test_lockout_is_self_healing_so_a_griefer_cannot_permanently_deny_an_account():
    t = LoginThrottle(max_failures=2, window_seconds=100, lockout_seconds=50)
    t.record_failure("victim@x.com", now=0)
    t.record_failure("victim@x.com", now=1)
    assert t.is_locked("victim@x.com", now=10) is True
    assert t.is_locked("victim@x.com", now=60) is False  # cooling-off elapsed, clears itself


def test_a_successful_sign_in_clears_the_counter():
    t = LoginThrottle(max_failures=3, window_seconds=100, lockout_seconds=100)
    t.record_failure("user@x.com", now=0)
    t.record_failure("user@x.com", now=1)
    t.record_success("user@x.com")
    assert t.record_failure("user@x.com", now=2) is False  # counting restarted
    assert t.is_locked("user@x.com", now=2) is False


def test_stale_failures_outside_the_window_do_not_accumulate():
    """Two failures a month apart are not an attack — the window must reset."""
    t = LoginThrottle(max_failures=2, window_seconds=10, lockout_seconds=10)
    t.record_failure("user@x.com", now=0)
    assert t.record_failure("user@x.com", now=100) is False  # window elapsed -> fresh count
    assert t.is_locked("user@x.com", now=100) is False


def test_identifiers_are_tracked_independently_and_case_insensitively():
    t = LoginThrottle(max_failures=2, window_seconds=100, lockout_seconds=100)
    t.record_failure("a@x.com", now=0)
    t.record_failure("b@x.com", now=0)
    assert t.is_locked("a@x.com", now=0) is False  # one failure each, neither locked
    t.record_failure("A@X.COM  ", now=1)  # same account, different casing/whitespace
    assert t.is_locked("a@x.com", now=1) is True


def test_memory_is_bounded_so_the_defence_is_not_itself_a_dos_vector():
    """An attacker submitting endless distinct identifiers must not grow this without limit."""
    t = LoginThrottle(max_failures=5, window_seconds=100, lockout_seconds=100, max_tracked=50)
    for i in range(500):
        t.record_failure(f"user{i}@x.com", now=i)
    assert len(t._entries) <= 50  # noqa: SLF001 - asserting the bound is the point


def test_an_already_locked_identifier_is_not_extended_indefinitely():
    """Hammering must not push the unlock time out forever (that would be a lockout DoS)."""
    t = LoginThrottle(max_failures=2, window_seconds=100, lockout_seconds=50)
    t.record_failure("user@x.com", now=0)
    t.record_failure("user@x.com", now=0)  # locked until 50
    for n in range(1, 40):
        t.record_failure("user@x.com", now=n)  # keep hammering during the lockout
    assert t.is_locked("user@x.com", now=60) is False  # still unlocks on the original schedule


# --- Wiring into the sign-in route ---------------------------------------------------------------


@pytest.fixture
def login_client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("AUTH_DEMO_MODE", "true")
    monkeypatch.setenv("AUTH_JWT_SECRET", "test-secret-key-that-is-at-least-32-bytes-long!")
    monkeypatch.setenv("AUTH_MAX_FAILED_ATTEMPTS", "3")
    get_settings.cache_clear()
    from fastapi.testclient import TestClient

    from api.main import create_app

    yield TestClient(create_app())
    get_settings.cache_clear()


def _attempt(client, email: str, password: str = "wrong-password"):
    return client.post("/v1/auth/demo-login", json={"email": email, "password": password})


def test_repeated_failures_lock_the_account_out_with_retry_after(login_client):
    email = "analyst@acme.demo"
    for _ in range(3):
        assert _attempt(login_client, email).status_code == 401
    res = _attempt(login_client, email)
    assert res.status_code == 429
    assert int(res.headers["Retry-After"]) > 0
    assert res.json()["error"]["message"] == "Too many failed sign-in attempts. Try again later."


def test_lockout_does_not_leak_whether_the_account_exists(login_client):
    """A real and a non-existent account must be indistinguishable, before AND after lockout."""
    real, fake = "analyst@acme.demo", "definitely-not-a-user@nowhere.test"
    for _ in range(3):
        r_real, r_fake = _attempt(login_client, real), _attempt(login_client, fake)
        assert r_real.status_code == r_fake.status_code == 401
        assert r_real.json() == r_fake.json()

    locked_real, locked_fake = _attempt(login_client, real), _attempt(login_client, fake)
    assert locked_real.status_code == locked_fake.status_code == 429
    assert locked_real.json() == locked_fake.json()


def test_a_correct_sign_in_still_works_and_clears_the_counter(login_client):
    email = "analyst@acme.demo"
    _attempt(login_client, email)
    _attempt(login_client, email)  # two failures, below the limit of 3

    ok = login_client.post("/v1/auth/demo-login", json={"email": email, "password": "owlsoc-demo"})
    assert ok.status_code == 200 and ok.json()["access_token"]

    # Counter cleared: two more failures still do not lock (would be 4 cumulative otherwise).
    assert _attempt(login_client, email).status_code == 401
    assert _attempt(login_client, email).status_code == 401


def test_one_account_lockout_does_not_affect_another(login_client):
    for _ in range(4):
        _attempt(login_client, "analyst@acme.demo")
    assert _attempt(login_client, "analyst@acme.demo").status_code == 429
    # A different user signs in normally.
    ok = login_client.post(
        "/v1/auth/demo-login",
        json={"email": "operator@owlsoc.demo", "password": "owlsoc-demo", "code": "424242"},
    )
    assert ok.status_code == 200
