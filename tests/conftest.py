"""Shared pytest fixtures.

DB-backed tests connect to ``TEST_DATABASE_URL`` / ``DATABASE_URL`` if set, otherwise spin up an
ephemeral Postgres via ``pgserver`` so the suite runs anywhere with no docker. To make RLS
genuinely testable (a superuser bypasses RLS), the repository runs under a dedicated
NON-superuser role via ``DB_SESSION_ROLE``; tests that need a database skip cleanly if no
Postgres can be provisioned.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator

import psycopg
import pytest

from core.config import Settings, get_settings

APP_ROLE = "aisoc_app"


@pytest.fixture(autouse=True)
def _isolate_developer_dotenv(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Tests must never read a developer's local ``.env`` (e.g. the eval ANTHROPIC_API_KEY).

    A real ``.env`` at the repo root is auto-read by pydantic ``Settings``; that would feed tests a
    stray key/model and could even trigger network calls. Pin ``Settings`` to ignore ``env_file`` so
    the suite is hermetic — tests still set what they need via ``monkeypatch.setenv`` (os.environ,
    which takes priority anyway).
    """
    patched = dict(Settings.model_config)
    patched["env_file"] = None
    monkeypatch.setattr(Settings, "model_config", patched)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _prepare_database(dsn: str) -> None:
    from db.migrate import apply_migrations

    apply_migrations(dsn)
    with psycopg.connect(dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("select 1 from pg_roles where rolname = %s", (APP_ROLE,))
        if cur.fetchone() is None:
            cur.execute(f"create role {APP_ROLE} nosuperuser")
        cur.execute(f"grant usage on schema public to {APP_ROLE}")
        cur.execute(
            f"grant select, insert, update, delete on all tables in schema public to {APP_ROLE}"
        )
        cur.execute(f"grant usage, select on all sequences in schema public to {APP_ROLE}")


@pytest.fixture(scope="session")
def _database() -> Iterator[str]:
    external = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL")
    server = None
    if external:
        dsn = external
    else:
        try:
            import pgserver
        except ModuleNotFoundError:
            pytest.skip("no DATABASE_URL set and pgserver is not installed")
        datadir = tempfile.mkdtemp(prefix="aisoc-pg-")
        server = pgserver.get_server(datadir)
        dsn = server.get_uri()
    try:
        _prepare_database(dsn)
    except Exception as exc:  # pragma: no cover - environment dependent
        if server is not None:
            server.cleanup()
        pytest.skip(f"Postgres unavailable: {exc}")
    try:
        yield dsn
    finally:
        if server is not None:
            server.cleanup()


@pytest.fixture
def db(_database: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    """Point the app at the test database (least-privilege role) and start each test clean."""
    monkeypatch.setenv("DATABASE_URL", _database)
    monkeypatch.setenv("DB_SESSION_ROLE", APP_ROLE)
    get_settings.cache_clear()
    with psycopg.connect(_database, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "truncate alerts, audit_log, cases, assets, asset_exposure_history, "
            "recommendations, connector_credentials, tenant_users, connector_health, "
            "scheduler_runs, operator_alerts, tenant_sso_config, tenants "
            "restart identity cascade"
        )
    yield _database
    get_settings.cache_clear()


@pytest.fixture
def connector_secret_key(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    """Configure a per-tenant connector encryption key so the credential store works (A4)."""
    from core.secrets.crypto import generate_key

    key = generate_key()
    monkeypatch.setenv("CONNECTOR_SECRET_KEY", key)
    get_settings.cache_clear()
    yield key
    get_settings.cache_clear()


@pytest.fixture
def seed_tenants(db: str) -> list[str]:
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "insert into tenants (id, name) values "
            "('tenant-a', 'Tenant A'), ('tenant-b', 'Tenant B')"
        )
    return ["tenant-a", "tenant-b"]


# --- API auth fixtures (Phase 6) ---------------------------------------------------------------

# A 32+ byte secret keeps PyJWT's HS256 happy (and quiet) in tests.
API_JWT_SECRET = "test-secret-key-that-is-at-least-32-bytes-long!"


@pytest.fixture
def api_auth(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Configure the API's JWT secret so /v1 auth is operational under test."""
    monkeypatch.setenv("AUTH_JWT_SECRET", API_JWT_SECRET)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def auth_headers(api_auth: None):
    """Factory: build an Authorization header for a freshly-minted principal token."""
    from api.auth import mint_token

    def _headers(role: str = "client", tenant_id: str | None = None, subject: str = "user-1"):
        token = mint_token(subject=subject, role=role, tenant_id=tenant_id)
        return {"Authorization": f"Bearer {token}"}

    return _headers


@pytest.fixture
def api_client(api_auth: None):
    """A TestClient over a freshly-built app with auth configured."""
    from fastapi.testclient import TestClient

    from api.main import create_app

    return TestClient(create_app())
