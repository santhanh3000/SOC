"""Forward-only migration runner.

Applies the ``*.sql`` files in ``db/migrations`` in lexical order, recording each in a
``schema_migrations`` table so re-runs are idempotent. Run this as a sufficiently-privileged
role (the schema owner); the application itself uses the least-privilege role configured in
``db.session`` (CLAUDE.md §7).
"""

from __future__ import annotations

import logging
from pathlib import Path

import psycopg

from db.session import get_dsn

logger = logging.getLogger(__name__)

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def apply_migrations(dsn: str | None = None) -> list[str]:
    """Apply any pending migrations. Returns the list of versions applied this run."""
    dsn = dsn or get_dsn()
    applied: list[str] = []
    # prepare_threshold=None: safe through a transaction-mode pooler (Supabase pgbouncer 6543),
    # where server-side prepared statements break across pooled backends (LAUNCH_REVIEW DEPLOY-04).
    # Migrations run once per deploy; prepared statements buy nothing here.
    with psycopg.connect(dsn, prepare_threshold=None) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "create table if not exists schema_migrations ("
                " version text primary key,"
                " applied_at timestamptz not null default now())"
            )
        conn.commit()
        with conn.cursor() as cur:
            cur.execute("select version from schema_migrations")
            done = {row[0] for row in cur.fetchall()}
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            version = path.name
            if version in done:
                continue
            logger.info("applying migration %s", version)
            with conn.cursor() as cur:
                cur.execute(path.read_text(encoding="utf-8"))
                cur.execute("insert into schema_migrations (version) values (%s)", (version,))
            conn.commit()
            applied.append(version)
    return applied


if __name__ == "__main__":  # pragma: no cover - thin CLI wrapper
    logging.basicConfig(level=logging.INFO)
    versions = apply_migrations()
    print(f"applied {len(versions)} migration(s): {', '.join(versions) or 'none'}")
