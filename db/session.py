"""Postgres connection helpers (psycopg) with per-transaction tenant scoping.

Tenant isolation is enforced in the database via RLS (CLAUDE.md §7). All data access goes
through :func:`tenant_transaction`, which opens a transaction, optionally drops to a
least-privilege role (``DB_SESSION_ROLE``), and sets ``app.current_tenant`` so the RLS policies
in ``db/migrations`` confine every statement to a single tenant. These settings are
transaction-local (``SET LOCAL``), so they reset automatically on commit or rollback.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from core.config import get_settings
from core.resilience import CircuitBreaker, CircuitState, RetryPolicy, retry_call

logger = logging.getLogger(__name__)

# Transient connection-level failures worth retrying: the DB is briefly unreachable, restarting,
# out of connections, or the socket dropped. A programming/SQL error is NOT in here — it is not an
# outage and must surface immediately, not be retried.
_TRANSIENT_DB_ERRORS = (psycopg.OperationalError, psycopg.InterfaceError)


class DatabaseUnavailable(RuntimeError):
    """The database could not be reached after bounded retries, or its circuit is open.

    Raised instead of letting a raw psycopg error crash the pipeline, so callers degrade/queue/
    surface deliberately (OPERATIONAL_HARDENING). It is NOT raised for config or SQL errors —
    those are bugs, not outages, and propagate unchanged.
    """


def get_dsn() -> str:
    """Return the Postgres DSN, or raise if persistence is not configured."""
    settings = get_settings()
    if settings.database_url is None:
        raise RuntimeError("DATABASE_URL is not configured.")
    return settings.database_url.get_secret_value()


# Process-wide circuit breaker over connection establishment. A hard-down DB trips it after N
# consecutive failures so every subsequent call fails FAST (no retry pile-up) until a recovery
# probe succeeds. Lazily built from settings; resettable for tests.
_db_breaker: CircuitBreaker | None = None


def _breaker() -> CircuitBreaker:
    global _db_breaker
    if _db_breaker is None:
        settings = get_settings()
        _db_breaker = CircuitBreaker(
            failure_threshold=settings.db_failure_threshold,
            recovery_seconds=settings.db_recovery_seconds,
        )
    return _db_breaker


def reset_db_breaker() -> None:
    """Test hook: clear the cached DB circuit breaker so each test starts from a closed circuit."""
    global _db_breaker
    _db_breaker = None


def _raw_connect() -> psycopg.Connection:
    """The unguarded psycopg connect — the single seam tests patch to simulate an outage.

    ``prepare_threshold=None`` disables server-side auto-prepared statements so connections are
    safe through a transaction-mode pooler (Supabase pgbouncer port 6543), where prepared
    statements break across pooled backends (LAUNCH_REVIEW DEPLOY-04). Connections here are
    short-lived (open/execute/close), so prepared statements bought nothing anyway.
    """
    settings = get_settings()
    return psycopg.connect(
        get_dsn(),
        row_factory=dict_row,
        connect_timeout=settings.db_connect_timeout,
        prepare_threshold=None,
    )


def connect() -> psycopg.Connection:
    """Open a psycopg connection (dict rows) with bounded retry + a circuit breaker.

    A transient connection failure is retried with exponential backoff; a persistently-down DB
    opens the circuit and subsequent calls fail fast with :class:`DatabaseUnavailable`. On success
    the circuit resets. The caller still owns the transaction lifecycle. Config errors (no DSN) and
    SQL errors are NOT retried — only connection-level transients.
    """
    breaker = _breaker()
    if not breaker.allow():
        raise DatabaseUnavailable("database circuit open — failing fast to avoid retry pile-up")
    settings = get_settings()
    policy = RetryPolicy(
        max_retries=settings.db_max_retries,
        backoff_base=settings.db_backoff_base,
        max_backoff=settings.db_max_backoff,
    )
    try:
        conn = retry_call(
            _raw_connect,
            policy=policy,
            retry_on=_TRANSIENT_DB_ERRORS,
            on_attempt=lambda action, detail: logger.warning("db connect %s %s", action, detail),
        )
    except _TRANSIENT_DB_ERRORS as exc:
        if breaker.record_failure():
            logger.error(
                "database circuit OPENED after %d consecutive connection failures", breaker.failures
            )
        raise DatabaseUnavailable(f"database unreachable: {type(exc).__name__}") from exc
    was_recovering = breaker.state is not CircuitState.closed
    breaker.record_success()
    if was_recovering:
        logger.info("database connection recovered — circuit closed")
    return conn


@dataclass(frozen=True)
class DbHealth:
    reachable: bool
    latency_ms: float | None
    circuit: str
    error: str | None = None


def check_health() -> DbHealth:
    """Liveness probe for the DB subsystem: is it reachable, how fast, and the circuit state.

    Read-only (`select 1`), never mutates, never raises — a failure is reported as
    ``reachable=False`` with the error string and the current circuit state, so the health surface
    can show "degraded", not crash.
    """
    breaker = _breaker()
    start = time.monotonic()
    try:
        conn = connect()
        try:
            with conn.cursor() as cur:
                cur.execute("select 1 as ok")
                cur.fetchone()
        finally:
            conn.close()
    except (DatabaseUnavailable, psycopg.Error, RuntimeError) as exc:
        return DbHealth(
            reachable=False, latency_ms=None, circuit=breaker.state.value, error=str(exc)
        )
    return DbHealth(
        reachable=True,
        latency_ms=round((time.monotonic() - start) * 1000, 1),
        circuit=breaker.state.value,
    )


def effective_role_is_privileged() -> tuple[bool, str]:
    """Whether the DB role that runs TENANT-scoped queries is a superuser or has BYPASSRLS — either
    of which silently defeats RLS tenant isolation (DEOWL_REVIEW COMP-01/COMP-04).

    Applies ``DB_SESSION_ROLE`` exactly as :func:`tenant_transaction` does, then inspects the
    effective role. Read-only (rolls back). The startup guard uses this to refuse to serve, or warn,
    when the deployment is misconfigured. Returns ``(is_privileged, role_name)``.
    """
    settings = get_settings()
    conn = connect()
    try:
        with conn.cursor() as cur:
            if settings.db_session_role:
                cur.execute(
                    sql.SQL("set local role {}").format(sql.Identifier(settings.db_session_role))
                )
            cur.execute(
                "select current_user as role, "
                "current_setting('is_superuser') = 'on' as super, "
                "rolbypassrls from pg_roles where rolname = current_user"
            )
            row = cur.fetchone()
        conn.rollback()
    finally:
        conn.close()
    if row is None:
        return False, "unknown"
    privileged = bool(row.get("super")) or bool(row.get("rolbypassrls"))
    return privileged, str(row.get("role"))


@contextmanager
def tenant_transaction(tenant_id: str) -> Iterator[psycopg.Cursor]:
    """Yield a cursor inside a transaction scoped to ``tenant_id`` via RLS."""
    settings = get_settings()
    conn = connect()
    try:
        with conn.cursor() as cur:
            if settings.db_session_role:
                cur.execute(
                    sql.SQL("set local role {}").format(sql.Identifier(settings.db_session_role))
                )
            # SET does not take bind parameters; set_config(..., is_local=true) is the
            # transaction-scoped equivalent of SET LOCAL and accepts a parameter safely.
            cur.execute("select set_config('app.current_tenant', %s, true)", (tenant_id,))
            # Explicitly clear the operator bypass: a tenant-scoped transaction is never operator
            # context, so the operator RLS policy (migration 0008) must not engage (CLAUDE.md §7).
            cur.execute("select set_config('app.is_operator', 'off', true)")
            # Likewise the pre-auth sign-in grant (migration 0022) — never active in normal access.
            cur.execute("select set_config('app.auth_lookup', 'off', true)")
            yield cur
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


@contextmanager
def operator_transaction() -> Iterator[psycopg.Cursor]:
    """Yield a cursor with cross-tenant READ visibility for internal operators only.

    Sets the ``app.is_operator`` GUC that the operator RLS policies (migration 0008) recognise,
    granting SELECT across all tenants. The API opens this ONLY for a verified operator principal;
    it must never be reachable from client input (CLAUDE.md §7, §10). No tenant is set, so the
    per-tenant policies match nothing and only the operator policy applies. Writes are intentionally
    not enabled here — operators mutate one tenant at a time through ``tenant_transaction``.
    """
    settings = get_settings()
    conn = connect()
    try:
        with conn.cursor() as cur:
            if settings.db_session_role:
                cur.execute(
                    sql.SQL("set local role {}").format(sql.Identifier(settings.db_session_role))
                )
            cur.execute("select set_config('app.is_operator', 'on', true)")
            # The pre-auth sign-in grant (migration 0022) is a separate, narrower path — never
            # combined with operator context.
            cur.execute("select set_config('app.auth_lookup', 'off', true)")
            yield cur
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


@contextmanager
def auth_lookup_transaction() -> Iterator[psycopg.Cursor]:
    """Yield a cursor that may ONLY resolve an identity from the membership registry, pre-auth.

    Sign-in has to answer "which tenant and role does this email belong to?" *before* a tenant
    context exists — so it cannot use :func:`tenant_transaction`, and it must NOT use
    :func:`operator_transaction` (that grant is for verified operators only and confers cross-tenant
    SELECT on everything).

    This sets one single-purpose GUC, ``app.auth_lookup``, which migration 0022 recognises on
    ``tenant_users`` and nowhere else. Because an RLS policy is per-table, this context can read the
    membership registry to resolve an identity and has no visibility of cases, alerts, reports,
    credentials, or any other tenant data. Tenant + operator contexts are explicitly cleared.

    Used by exactly one repository function (``find_tenant_user``). Do not widen this.
    """
    settings = get_settings()
    conn = connect()
    try:
        with conn.cursor() as cur:
            if settings.db_session_role:
                cur.execute(
                    sql.SQL("set local role {}").format(sql.Identifier(settings.db_session_role))
                )
            cur.execute("select set_config('app.auth_lookup', 'on', true)")
            cur.execute("select set_config('app.is_operator', 'off', true)")
            cur.execute("select set_config('app.current_tenant', '', true)")
            yield cur
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()
