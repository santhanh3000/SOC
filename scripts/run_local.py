"""Stand up OwlSOC end-to-end locally: Postgres + API + portal, seeded with demo data.

One command — `make demo` or `uv run python -m scripts.run_local` — brings up:
  * an ephemeral local Postgres (via ``pgserver`` — no Docker needed),
  * the FastAPI app (Phase 6) on http://127.0.0.1:8000,
  * the Next.js portal (Phase 7) on http://127.0.0.1:3000,
seeded with the labelled eval cases as two demo tenants, in the deterministic tier (no API key, no
network). It prints the URL + the operator/client logins, then runs until Ctrl-C.

This is a developer/founder convenience tool — not shipped, not imported by the package.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PORTAL_DIR = REPO / "portal"
APP_ROLE = "aisoc_app"
# A FIXED demo secret so the printed tokens verify against the API. NOT a production secret — it
# only ever guards a local, fixture-seeded database (≥32 bytes for HS256).
DEMO_JWT_SECRET = "owlsoc-local-demo-secret-not-for-production-use!!"
# A FIXED demo Fernet key so per-tenant connector credentials (A4) can be stored/read in the local
# stack. NOT a production key — generate a real one with `python -m core.secrets.crypto` and keep it
# in a secrets manager. Fixed (not random-per-boot) so creds stored in one run decrypt in the next.
DEMO_CONNECTOR_SECRET_KEY = "2E7KTGAR27hv-t4DRAn-uXaQjkv5lxbhhXycSBzZAl0="  # noqa: S105 - demo key
API_PORT = 8000
PORTAL_PORT = 3000


def _prepare_database(dsn: str) -> None:
    """Migrate + create the least-privilege app role (mirrors tests/conftest so RLS is real)."""
    import psycopg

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


def _wait_for(url: str, *, timeout: float = 60.0, label: str = "service") -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:  # noqa: S310 - localhost only
                if resp.status < 500:
                    return True
        except Exception:
            time.sleep(0.5)
    print(f"  ! {label} did not become reachable at {url} within {timeout:.0f}s")
    return False


def _banner(counts: dict[str, int]) -> None:
    from api.demo_auth import DEMO_MFA_CODE, DEMO_PASSWORD

    line = "=" * 78
    print(f"\n{line}\n  OwlSOC is running locally\n{line}")
    print(f"  Portal:  http://127.0.0.1:{PORTAL_PORT}")
    print(f"  API:     http://127.0.0.1:{API_PORT}   (health: /health, docs: /docs)")
    print("\n  Seeded demo data (deterministic tier — no API key used):")
    for tenant_id, n in counts.items():
        print(f"    - {tenant_id}: {n} cases")
    print("\n  Sign in at the portal with EMAIL + PASSWORD (+ MFA code where required).")
    print("  DEMO sign-in (offline; production uses Supabase Auth):")
    print(f"    password for all demo accounts: {DEMO_PASSWORD}")
    print(f"    MFA code (simulated):           {DEMO_MFA_CODE}\n")
    print("  OPERATOR (cross-tenant + provider toggle + approvals; MFA required):")
    print("    operator@owlsoc.demo")
    print("  CLIENT (read-only, scoped to acme-corp):")
    print("    analyst@acme.demo")
    print("  CLIENT APPROVER (acme-corp, can approve/reject; MFA required):")
    print("    approver@acme.demo\n")
    print("  See VIEWING_GUIDE.md for the click tour. Press Ctrl-C to stop.\n" + line + "\n")


def main() -> int:
    try:
        import pgserver
    except ModuleNotFoundError:
        print("pgserver is required: uv pip install -e '.[dev]'")
        return 1

    npm = shutil.which("npm")
    node_modules = PORTAL_DIR / "node_modules"

    datadir = tempfile.mkdtemp(prefix="owlsoc-local-pg-")
    server = pgserver.get_server(datadir)
    dsn = server.get_uri()
    procs: list[subprocess.Popen] = []
    try:
        print("• provisioning database (migrate + least-privilege role)…")
        _prepare_database(dsn)

        # The orchestrator process needs the same env the API will use, to seed the demo data.
        # AUTH_DEMO_MODE enables the offline email+password+MFA sign-in (no Supabase reachable);
        # production sets a real NEXT_PUBLIC_SUPABASE_URL/ANON_KEY instead and leaves this false.
        env_overrides = {
            "DATABASE_URL": dsn,
            "DB_SESSION_ROLE": APP_ROLE,
            "AUTH_JWT_SECRET": DEMO_JWT_SECRET,
            "CONNECTOR_SECRET_KEY": DEMO_CONNECTOR_SECRET_KEY,
            "REPLAY_MODE": "true",
            "AUTH_DEMO_MODE": "true",
        }
        os.environ.update(env_overrides)
        from core.config import get_settings

        get_settings.cache_clear()

        print("• seeding demo data (eval cases → acme-corp + globex, deterministic pipeline)…")
        from scripts.seed_demo import seed

        counts = seed()

        print(f"• starting API on :{API_PORT}…")
        api_env = {**os.environ, **env_overrides}
        procs.append(
            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "api.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(API_PORT),
                ],
                cwd=str(REPO),
                env=api_env,
            )
        )
        if not _wait_for(f"http://127.0.0.1:{API_PORT}/health", label="API"):
            raise RuntimeError("API failed to start")

        if npm and node_modules.exists():
            print(f"• starting portal on :{PORTAL_PORT} (first compile can take ~20s)…")
            portal_env = {
                **os.environ,
                "API_BASE_URL": f"http://127.0.0.1:{API_PORT}",
                "PORT": str(PORTAL_PORT),
            }
            procs.append(subprocess.Popen([npm, "run", "dev"], cwd=str(PORTAL_DIR), env=portal_env))
            _wait_for(f"http://127.0.0.1:{PORTAL_PORT}/login", timeout=90, label="portal")
        else:
            print(
                "  ! portal not started (need `npm` + `portal/node_modules`; run `npm install` "
                "in portal/). The API is up; the founder runbook is in VIEWING_GUIDE.md."
            )

        _banner(counts)
        # Block until interrupted.
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n• shutting down…")
    finally:
        for proc in procs:
            proc.terminate()
        for proc in procs:
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        server.cleanup()
        shutil.rmtree(datadir, ignore_errors=True)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
