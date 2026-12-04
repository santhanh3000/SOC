"""FastAPI app factory for the multi-tenant AI SOC API (Phase 6).

The engine is now a secured, versioned service (CLAUDE.md §10): a public ``/health`` probe plus the
authenticated ``/v1`` surface the portal consumes. Authn (JWT), per-principal rate limiting,
role-based authz, a first-class audit log, and end-to-end RLS are all wired here and enforced on
every ``/v1`` route. No business logic lives in this layer — it exposes and secures Phases 1–5.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from api.errors import (
    install_body_size_limit,
    install_error_handlers,
    install_security_headers,
)
from api.lockout import LoginThrottle
from api.ratelimit import RateLimiter
from api.routes import router
from core.brand import SERVICE_NAME, SERVICE_VERSION
from core.config import get_settings
from core.observability import configure_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def _lifespan(app: FastAPI):
    # Startup self-check (DEOWL_REVIEW COMP-04): refuse to serve tenant data through a DB role that
    # is superuser/BYPASSRLS — which would silently defeat RLS tenant isolation. In production this
    # fails closed (refuses to boot); elsewhere it logs a CRITICAL so a misconfig is loud, not
    # silent. The cheapest guard that turns the COMP-01/COMP-02 misconfiguration from invisible
    # data exposure into a refused start.
    settings = get_settings()
    # The production guards key off is_production — an unrecognised ENVIRONMENT value silently
    # reads as non-production, so make a typo loud (LAUNCH_REVIEW GAP-06 residual).
    if settings.environment.strip().lower() not in ("dev", "test", "staging", "production", "prod"):
        logger.warning(
            "ENVIRONMENT=%r is not a recognised value (dev/test/staging/production) — "
            "production fail-closed guards are INACTIVE under this value",
            settings.environment,
        )
    # Production config self-checks (LAUNCH_REVIEW): a deployment with ENVIRONMENT=production must
    # never run the simulated demo sign-in (it mints real tokens against a DOCUMENTED password) —
    # fail closed rather than serve. Replay mode in production is loud but not fatal: an invited
    # demo deployment may run on fixtures deliberately; a real client tenant must not.
    if settings.is_production:
        if settings.auth_demo_mode:
            raise RuntimeError(
                "refusing to start: AUTH_DEMO_MODE=true in production. Demo sign-in is for the "
                "offline click-tour only — production sign-in is Supabase Auth (+SSO)."
            )
        if settings.replay_mode:
            logger.critical(
                "REPLAY_MODE=true in production — connectors serve canned fixtures, not live "
                "client data. Acceptable only for an invited demo; set REPLAY_MODE=false for "
                "real tenants."
            )
    app.state.db_role_check_pending = False
    if settings.database_url is not None:
        try:
            from db.session import DatabaseUnavailable, effective_role_is_privileged

            privileged, role = effective_role_is_privileged()
            if privileged:
                msg = (
                    f"DB role '{role}' is superuser/BYPASSRLS — tenant RLS isolation would be "
                    "bypassed. Set DB_SESSION_ROLE to a NOSUPERUSER NOBYPASSRLS application role."
                )
                if settings.is_production:
                    raise RuntimeError(f"refusing to start: {msg}")
                logger.critical("ISOLATION RISK: %s", msg)
        except DatabaseUnavailable:
            # Couldn't verify at boot — don't skip the check silently (LAUNCH_REVIEW DEPLOY-02):
            # the readiness probe re-runs it on the first successful DB contact and, in
            # production, holds readiness at 503 if the role turns out to be privileged.
            app.state.db_role_check_pending = True
            logger.warning(
                "database unreachable at startup; the DB-role isolation check is deferred to the "
                "readiness probe"
            )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings)  # wire the (previously dead) log level + secret redaction
    from core.monitoring import init_monitoring

    init_monitoring(settings)  # no-op unless SENTRY_DSN is set; never raises
    # Interactive API docs (Swagger/ReDoc/openapi.json) enumerate the entire surface to anonymous
    # callers — useful in dev, needless exposure in production (GAP-HUNT DOCS-EXPOSURE-01). Served
    # only outside production; in production these paths 404 like any unknown route.
    _docs = (
        {"docs_url": None, "redoc_url": None, "openapi_url": None} if settings.is_production else {}
    )
    app = FastAPI(title=SERVICE_NAME, version=SERVICE_VERSION, lifespan=_lifespan, **_docs)
    app.state.rate_limiter = RateLimiter(limit_per_minute=settings.rate_limit_per_minute)
    # Per-ACCOUNT failed-auth budget. Complements the per-IP limiter above: that one stops a noisy
    # source, this one stops a distributed guess against a single account (CE user access control).
    app.state.login_throttle = LoginThrottle(
        max_failures=settings.auth_max_failed_attempts,
        window_seconds=settings.auth_failed_attempt_window_seconds,
        lockout_seconds=settings.auth_lockout_seconds,
    )

    install_security_headers(app)
    install_body_size_limit(app, settings.max_request_body_bytes)
    install_error_handlers(app)

    @app.get("/health")
    def health() -> dict[str, object]:
        # Liveness: is the process up? Shallow + public on purpose (for load balancers). Subsystem
        # liveness is the readiness probe below + the operator-only /v1/system/health surface.
        return {
            "status": "ok",
            "environment": settings.environment,
            "replay_mode": settings.replay_mode,
        }

    @app.get("/health/ready")
    def ready() -> JSONResponse:
        # Readiness: can the process actually serve? Checks the DB is reachable (the one hard
        # dependency). 503 when degraded so an orchestrator/load-balancer routes around it. Public +
        # shallow — no tenant data, just up/down + latency.
        from db.session import DatabaseUnavailable, check_health

        db = check_health()
        body: dict[str, object] = {
            "status": "ready" if db.reachable else "degraded",
            "database": {
                "reachable": db.reachable,
                "latency_ms": db.latency_ms,
                "circuit": db.circuit,
            },
        }
        # Deferred DB-role isolation check (DEPLOY-02): if the boot-time check was skipped because
        # the DB was down, run it on the first reachable probe. A privileged role in production
        # holds readiness at 503 — the LB never routes traffic to an instance that would serve
        # tenant data without RLS.
        if db.reachable and getattr(app.state, "db_role_check_pending", False):
            try:
                from db.session import effective_role_is_privileged

                privileged, role = effective_role_is_privileged()
                if privileged:
                    logger.critical(
                        "ISOLATION RISK (deferred check): DB role '%s' is superuser/BYPASSRLS",
                        role,
                    )
                    if settings.is_production:
                        body["status"] = "isolation_risk"
                        return JSONResponse(body, status_code=503)
                app.state.db_role_check_pending = False
            except DatabaseUnavailable:  # pragma: no cover - raced a fresh outage; retry next probe
                pass
        return JSONResponse(body, status_code=200 if db.reachable else 503)

    app.include_router(router)
    return app


app = create_app()
