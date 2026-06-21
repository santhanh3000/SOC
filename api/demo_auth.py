"""DEMO-ONLY sign-in directory + verifier (AUTH_UX.md).

⚠️  NOT PRODUCTION AUTH.  Production sign-in is **Supabase Auth** (email + password + TOTP MFA) —
this module is a tiny, clearly-fenced stand-in that exists ONLY so the offline click-tour has a
real email+password+MFA *form* when no Supabase project is reachable (this sandbox has no Docker/
CLI/project). Reachable ONLY when ``settings.auth_demo_mode`` is True, which production never sets.

It does NOT reimplement an auth system: there is no user store, no password database, no token
rotation — just a fixed, documented set of demo identities and a constant-time comparison
(``hmac.compare_digest``) of the submitted password / simulated MFA code, after which the EXISTING
``api.auth.mint_token`` issues the same session JWT the API already verifies. The MFA step is
simulated (a fixed per-account code) and labelled as such.
"""

from __future__ import annotations

import hmac
from dataclasses import dataclass

from api.auth import Role

# A documented, shared demo password + MFA code so the founder can sign in during the click-tour.
# These are NOT secrets (they ship in the repo and are printed by run_local). They only ever unlock
# the seeded demo identities, and only when auth_demo_mode is on.
DEMO_PASSWORD = "owlsoc-demo"  # noqa: S105 - documented demo credential, not a real secret
DEMO_MFA_CODE = "424242"  # simulated MFA; production uses real Supabase TOTP


@dataclass(frozen=True)
class DemoAccount:
    email: str
    role: Role
    tenant_id: str | None
    mfa_required: bool


# The three demo identities — the same role/tenant shape as real Supabase accounts would carry.
DEMO_ACCOUNTS: dict[str, DemoAccount] = {
    "operator@owlsoc.demo": DemoAccount(
        "operator@owlsoc.demo", Role.operator, None, mfa_required=True
    ),
    "analyst@acme.demo": DemoAccount(
        "analyst@acme.demo", Role.client, "acme-corp", mfa_required=False
    ),
    "approver@acme.demo": DemoAccount(
        "approver@acme.demo", Role.client_approver, "acme-corp", mfa_required=True
    ),
}


def lookup(email: str) -> DemoAccount | None:
    return DEMO_ACCOUNTS.get(email.strip().lower())


def password_ok(password: str) -> bool:
    return hmac.compare_digest(password, DEMO_PASSWORD)


def mfa_ok(code: str) -> bool:
    return hmac.compare_digest(code.strip(), DEMO_MFA_CODE)
