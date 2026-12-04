"""Authentication & authorization for the multi-tenant API (Phase 6, CLAUDE.md §7, §10).

Identity is a Bearer **JWT** verified with a symmetric secret (HS256) via the vetted ``PyJWT``
library — no custom crypto. The token shape matches what Supabase issues, so Supabase user tokens
and platform-issued service tokens both validate. Every request resolves to a :class:`Principal`
with a role and (for clients) a ``tenant_id``.

Authorization is enforced **server-side on every route** and is defence-in-depth *on top of* RLS,
never a replacement: a client principal is pinned to its own tenant here, and the database RLS
policies independently prevent cross-tenant reads even if a route check were buggy.
"""

from __future__ import annotations

import re
from enum import StrEnum
from time import time

import jwt
from fastapi import Header, HTTPException, status
from pydantic import BaseModel

from core.config import Settings, get_settings


class Role(StrEnum):
    operator = "operator"  # internal: cross-tenant visibility + config/admin
    client = "client"  # a client user: their own tenant only, read-only at launch
    client_approver = "client_approver"  # a client user permitted to approve/reject actions (§8)


# Roles pinned to a single tenant (must carry tenant_id); operators are cross-tenant.
CLIENT_SCOPED_ROLES = frozenset({Role.client, Role.client_approver})


class Principal(BaseModel):
    """The authenticated caller. ``tenant_id`` is required for clients, unused for operators."""

    subject: str
    role: Role
    tenant_id: str | None = None


class AuthError(HTTPException):
    """401/403 with a clean, non-leaky message (no internals, no token contents)."""


def _unauthenticated(detail: str) -> AuthError:
    return AuthError(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _secret(settings: Settings) -> str:
    if settings.auth_jwt_secret is None:
        # The server cannot authenticate anyone — fail closed, never fall open to anonymous access.
        raise AuthError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured.",
        )
    return settings.auth_jwt_secret.get_secret_value()


def decode_principal(token: str, *, settings: Settings | None = None) -> Principal:
    """Verify a JWT and map its claims to a Principal. Raises AuthError on any problem."""
    settings = settings or get_settings()
    secret = _secret(settings)
    options = {"require": ["exp"], "verify_aud": settings.auth_jwt_audience is not None}
    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=[settings.auth_jwt_algorithm],
            audience=settings.auth_jwt_audience,
            options=options,
        )
    except jwt.PyJWTError as exc:
        # Do not echo the token or the library's internals back to the caller.
        raise _unauthenticated("Invalid or expired token.") from exc

    subject = claims.get("sub")
    raw_role = claims.get("role")
    if not subject or raw_role is None:
        raise _unauthenticated("Token missing required claims.")
    try:
        role = Role(str(raw_role))
    except ValueError as exc:
        raise _unauthenticated("Unknown role.") from exc

    tenant_id = claims.get("tenant_id")
    is_scoped = role in CLIENT_SCOPED_ROLES
    if is_scoped and not tenant_id:
        raise _unauthenticated("Client token missing tenant_id.")
    # Validate the CLAIM itself, not just its presence. A client-scoped principal's tenant_id is
    # returned straight out of resolve_tenant (it is already "its own" tenant, so the operator
    # charset check never runs on it) and then flows into the RLS GUC, export filenames and audit
    # records. Those uses are individually safe — parameterised and re-sanitised — but an identifier
    # must still be proven well-formed at the boundary rather than inherited on trust from an
    # upstream signer (ECC agent-security-hardening §2).
    if is_scoped and not _TENANT_ID_RE.match(str(tenant_id)):
        raise _unauthenticated("Invalid tenant_id claim.")
    # An operator is cross-tenant; ignore any tenant_id it may carry to avoid accidental scoping.
    scoped_tenant = tenant_id if is_scoped else None
    return Principal(subject=str(subject), role=role, tenant_id=scoped_tenant)


def mint_token(
    *,
    subject: str,
    role: Role | str,
    tenant_id: str | None = None,
    settings: Settings | None = None,
    ttl_seconds: int | None = None,
) -> str:
    """Issue a signed JWT (platform service tokens / tests). Never used to bypass verification."""
    settings = settings or get_settings()
    secret = _secret(settings)
    now = int(time())
    ttl = ttl_seconds if ttl_seconds is not None else settings.auth_token_ttl_seconds
    payload: dict[str, object] = {
        "sub": subject,
        "role": str(role),
        "iat": now,
        "exp": now + ttl,
    }
    if tenant_id is not None:
        payload["tenant_id"] = tenant_id
    if settings.auth_jwt_audience is not None:
        payload["aud"] = settings.auth_jwt_audience
    return jwt.encode(payload, secret, algorithm=settings.auth_jwt_algorithm)


def _principal_from_header(authorization: str | None) -> Principal:
    if not authorization:
        raise _unauthenticated("Missing Authorization header.")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise _unauthenticated("Authorization must be a Bearer token.")
    return decode_principal(token.strip())


def current_principal(authorization: str | None = Header(default=None)) -> Principal:
    """FastAPI dependency: resolve and verify the caller. 401 if absent/invalid."""
    return _principal_from_header(authorization)


# A tenant id is an operator-assigned slug. Constraining an OPERATOR-supplied `tenant_id` to this
# charset keeps a hostile/typo value out of every downstream sink that interpolates it (SQL GUCs,
# audit rows, export filenames) — defence-in-depth on top of parameterised queries + RLS. Client
# roles never reach this check (they are pinned to their own JWT tenant).
_TENANT_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def resolve_tenant(principal: Principal, requested_tenant: str | None) -> str:
    """Return the tenant a request may act on, enforcing scope server-side.

    - client: pinned to its own tenant; asking for another tenant is forbidden.
    - operator: must name a tenant explicitly (cross-tenant, one tenant per request).
    """
    if principal.role in CLIENT_SCOPED_ROLES:
        if requested_tenant is not None and requested_tenant != principal.tenant_id:
            raise AuthError(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot access another tenant.",
            )
        # tenant_id is guaranteed present for client-scoped roles by decode_principal.
        return principal.tenant_id  # type: ignore[return-value]
    if not requested_tenant:
        raise AuthError(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Operator must specify tenant_id.",
        )
    if not _TENANT_ID_RE.match(requested_tenant):
        raise AuthError(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid tenant_id.",
        )
    return requested_tenant
