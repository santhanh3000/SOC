"""Composed FastAPI request dependencies: authenticate, rate-limit, then authorize.

Every ``/v1`` route depends on one of these, so authn + per-principal rate limiting + role checks
are applied uniformly and server-side (CLAUDE.md §7, §10).
"""

from __future__ import annotations

from fastapi import Depends, Request, status

from api.auth import AuthError, Principal, Role, current_principal


def rate_limited_principal(
    request: Request, principal: Principal = Depends(current_principal)
) -> Principal:
    """Authenticated caller, subject to the per-principal rate limit (429 when exceeded)."""
    limiter = getattr(request.app.state, "rate_limiter", None)
    if limiter is not None and not limiter.allow(principal.subject):
        raise AuthError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded.",
        )
    return principal


def rate_limited_anonymous(request: Request) -> None:
    """Per-client-IP rate limit for the few PRE-AUTH endpoints (demo-login, SSO discovery).

    These run before any principal exists, so the authenticated limiter cannot key them — without
    this they would be unthrottled credential-guessing / enumeration surfaces (LAUNCH_REVIEW
    SEC-RL-01). Keyed by client IP, sharing the same fixed-window limiter.
    """
    limiter = getattr(request.app.state, "rate_limiter", None)
    client_ip = request.client.host if request.client else "unknown"
    if limiter is not None and not limiter.allow(f"anon:{client_ip}"):
        raise AuthError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded.",
        )


def operator_principal(
    principal: Principal = Depends(rate_limited_principal),
) -> Principal:
    """Require the operator role (cross-tenant + admin). 403 for clients (defence-in-depth)."""
    if principal.role is not Role.operator:
        raise AuthError(status_code=status.HTTP_403_FORBIDDEN, detail="Operator role required.")
    return principal


# Roles permitted to decide on a containment action. Read-only clients are excluded; the gate
# re-checks this independently (defence-in-depth, CLAUDE.md §8).
_APPROVER_ROLES = frozenset({Role.operator, Role.client_approver})


def approver_principal(
    principal: Principal = Depends(rate_limited_principal),
) -> Principal:
    """Require a role allowed to approve/reject actions (operator or client_approver)."""
    if principal.role not in _APPROVER_ROLES:
        raise AuthError(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Approver role required (read-only users cannot decide on actions).",
        )
    return principal


# Exporting the audit log is a privileged compliance action: the full who/what/when record of a
# tenant leaves the platform as a file. It is restricted to elevated roles — an internal operator
# (per named tenant) or a client's senior/approver role for their OWN tenant — never every read-only
# client user (CLAUDE.md §7, §10). Tenant scoping is still enforced by resolve_tenant + RLS on top.
_AUDIT_EXPORT_ROLES = frozenset({Role.operator, Role.client_approver})


def audit_export_principal(
    principal: Principal = Depends(rate_limited_principal),
) -> Principal:
    """Require a role permitted to export the audit log (operator or client_approver)."""
    if principal.role not in _AUDIT_EXPORT_ROLES:
        raise AuthError(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Audit-log export requires an operator or approver role.",
        )
    return principal
