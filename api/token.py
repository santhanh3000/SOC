"""Dev/ops CLI to mint a signed API token (CLAUDE.md §7 — never a verification bypass).

Uses the same ``AUTH_JWT_SECRET`` the API verifies with, so tokens minted here are ordinary,
fully-verified principals. In production, tokens come from your identity provider (e.g. Supabase);
this exists for local development and operator service tokens.

    AUTH_JWT_SECRET=... python -m api.token --role operator --subject ops
    AUTH_JWT_SECRET=... python -m api.token --role client --tenant tenant-demo --subject alice
"""

from __future__ import annotations

import argparse

from api.auth import Role, mint_token


def _main(argv: list[str] | None = None) -> int:  # pragma: no cover - thin CLI wrapper
    parser = argparse.ArgumentParser(description="Mint a signed API JWT.")
    parser.add_argument("--role", required=True, choices=[r.value for r in Role])
    parser.add_argument("--subject", required=True, help="principal id (token 'sub')")
    parser.add_argument("--tenant", default=None, help="tenant_id (required for the client role)")
    parser.add_argument("--ttl", type=int, default=None, help="lifetime in seconds")
    args = parser.parse_args(argv)
    if args.role == Role.client.value and not args.tenant:
        parser.error("client tokens require --tenant")
    print(
        mint_token(
            subject=args.subject,
            role=args.role,
            tenant_id=args.tenant,
            ttl_seconds=args.ttl,
        )
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(_main())
