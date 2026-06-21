"""Deploy-smoke tests (LAUNCH_REVIEW): the app boots from a fresh environment, fails CLOSED when
unconfigured, refuses unsafe production config, and its probes behave for a load balancer. All
local — no network, no DB (except patched seams), no paid API calls."""

from __future__ import annotations

import psycopg
import pytest

import db.session as session
from core.config import get_settings


@pytest.fixture
def fresh_env(monkeypatch):
    """A from-scratch environment: no secrets, no DB, no auth configured."""
    for var in (
        "DATABASE_URL",
        "AUTH_JWT_SECRET",
        "ANTHROPIC_API_KEY",
        "CONNECTOR_SECRET_KEY",
        "AUTH_DEMO_MODE",
        "ENVIRONMENT",
        "REPLAY_MODE",
        "SCHEDULER_ENABLED",
    ):
        monkeypatch.delenv(var, raising=False)
    get_settings.cache_clear()
    session.reset_db_breaker()
    yield monkeypatch
    get_settings.cache_clear()
    session.reset_db_breaker()


def test_app_boots_from_fresh_env_and_fails_closed(fresh_env):
    # With NOTHING configured the app must still build + serve liveness — and every /v1 route must
    # fail CLOSED (auth unconfigured -> 503, never anonymous access).
    from fastapi.testclient import TestClient

    from api.main import create_app

    with TestClient(create_app()) as client:  # context manager => the startup lifespan runs
        live = client.get("/health")
        assert live.status_code == 200 and live.json()["status"] == "ok"
        # No credentials -> 401; credentials but auth unconfigured -> 503. Both fail CLOSED:
        # an unconfigured deployment can never serve tenant data anonymously.
        assert client.get("/v1/cases").status_code == 401
        with_token = client.get("/v1/cases", headers={"Authorization": "Bearer some-token"})
        assert with_token.status_code == 503  # "Authentication is not configured."
        # The demo sign-in does not exist unless explicitly enabled.
        assert (
            client.post("/v1/auth/demo-login", json={"email": "x@y", "password": "p"}).status_code
            == 404
        )


def test_production_refuses_demo_auth_at_boot(fresh_env):
    fresh_env.setenv("ENVIRONMENT", "production")
    fresh_env.setenv("AUTH_DEMO_MODE", "true")
    get_settings.cache_clear()
    from fastapi.testclient import TestClient

    from api.main import create_app

    # Refused at startup — the app never serves a request with demo auth on in production.
    with pytest.raises(RuntimeError, match="AUTH_DEMO_MODE"), TestClient(create_app()):
        pass


def test_readiness_returns_503_when_db_is_down(fresh_env):
    # A load balancer must see 503 (route around) when the DB is unreachable — not a green probe.
    fresh_env.setenv("DATABASE_URL", "postgresql://app:pw@db.invalid:5432/owlsoc")
    fresh_env.setenv("DB_MAX_RETRIES", "0")
    fresh_env.setenv("DB_BACKOFF_BASE", "0")
    get_settings.cache_clear()
    session.reset_db_breaker()
    fresh_env.setattr(
        session, "_raw_connect", lambda: (_ for _ in ()).throw(psycopg.OperationalError("down"))
    )
    from fastapi.testclient import TestClient

    from api.main import create_app

    with TestClient(create_app()) as client:
        ready = client.get("/health/ready")
        assert ready.status_code == 503
        assert ready.json()["status"] == "degraded"
        assert ready.json()["database"]["reachable"] is False


def test_scheduler_worker_exits_cleanly_when_disabled(fresh_env):
    # The worker entrypoint must exit 0 (not crash, not spin) when SCHEDULER_ENABLED is false —
    # a fresh deploy without the flag must never strand a crash-looping worker.
    from core.scheduler import main

    assert main() == 0


def test_production_refuses_privileged_db_role_at_boot(fresh_env):
    # The RLS-bypass guard: production + a superuser/BYPASSRLS DB role => refuse to serve at all.
    fresh_env.setenv("ENVIRONMENT", "production")
    fresh_env.setenv("DATABASE_URL", "postgresql://postgres:pw@db.example:5432/owlsoc")
    get_settings.cache_clear()
    fresh_env.setattr(session, "effective_role_is_privileged", lambda: (True, "postgres"))
    from fastapi.testclient import TestClient

    from api.main import create_app

    with pytest.raises(RuntimeError, match="superuser/BYPASSRLS"), TestClient(create_app()):
        pass


def test_deferred_role_check_holds_readiness_at_503(fresh_env):
    # DEPLOY-02: when the DB is down AT BOOT the role check is deferred, not skipped. Once the DB
    # recovers, the readiness probe re-runs it — and a privileged role in production holds
    # readiness at 503 so the LB never routes traffic to an instance that would bypass RLS.
    fresh_env.setenv("ENVIRONMENT", "production")
    fresh_env.setenv("DATABASE_URL", "postgresql://postgres:pw@db.example:5432/owlsoc")
    get_settings.cache_clear()

    calls = {"n": 0}

    def role_check():
        calls["n"] += 1
        if calls["n"] == 1:  # boot: DB unreachable -> check deferred
            raise session.DatabaseUnavailable("down at boot")
        return (True, "postgres")  # recovered: the role turns out privileged

    fresh_env.setattr(session, "effective_role_is_privileged", role_check)
    fresh_env.setattr(
        session,
        "check_health",
        lambda: session.DbHealth(reachable=True, latency_ms=1.0, circuit="closed"),
    )
    from fastapi.testclient import TestClient

    from api.main import create_app

    with TestClient(create_app()) as client:  # boots fine — the check was deferred, not fatal
        ready = client.get("/health/ready")
        assert ready.status_code == 503
        assert ready.json()["status"] == "isolation_risk"


def test_pre_auth_endpoints_are_rate_limited_per_ip(fresh_env):
    # SEC-RL-01: the pre-auth endpoints (demo-login / SSO discovery) must be throttled per client
    # IP — an unauthenticated caller cannot hammer them unbounded.
    from fastapi.testclient import TestClient

    from api.main import create_app

    with TestClient(create_app()) as client:
        statuses = {
            client.post(
                "/v1/auth/demo-login", json={"email": "x@y.example", "password": "p"}
            ).status_code
            for _ in range(241)  # default budget is 240/min
        }
        assert 429 in statuses  # the throttle engaged
        assert 200 not in statuses  # and demo auth never succeeded (disabled => 404s before that)
