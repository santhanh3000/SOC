"""Per-tenant email-alert configuration: recipients, severity threshold, channels, caps.

A small, typed view over the ``tenant_email_config`` row (RLS-isolated in the repository layer), the
way :class:`~core.judgement.registry.TenantProviderConfig` is for the provider row. The config is
default-deny: an unconfigured tenant gets no emails (both channels off, no recipients). Recipient
addresses are validated here so a malformed address never reaches a transport.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from core.schema import Severity

# Channel identifiers (also used as the audit/ledger ``channel`` and the recipient-TYPE in audit).
CHANNEL_SERVICE_DESK = "service_desk"
CHANNEL_STAFF = "soc_staff"

# Severity is an ordered scale (CLAUDE.md §6); a case triggers email when its severity is at or
# above the tenant's threshold. Ranked here so the comparison is explicit and testable.
_SEVERITY_RANK: dict[Severity, int] = {
    Severity.informational: 0,
    Severity.low: 1,
    Severity.medium: 2,
    Severity.high: 3,
    Severity.critical: 4,
}

# Pragmatic address validation: one @, a dotted domain, no spaces. Not RFC-5322-complete (that is a
# fool's errand) — enough to reject garbage before it reaches a transport. Length is bounded too.
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_EMAIL_LEN = 320
MAX_STAFF_RECIPIENTS = 25


class EmailConfigError(ValueError):
    """A submitted email-config value is invalid (bad address, threshold, or bounds)."""


def is_valid_email(address: str) -> bool:
    return bool(address) and len(address) <= MAX_EMAIL_LEN and bool(_EMAIL_RE.match(address))


def normalise_email(address: str) -> str:
    """Trim + lowercase an address, raising :class:`EmailConfigError` if it is not valid."""
    cleaned = (address or "").strip().lower()
    if not is_valid_email(cleaned):
        raise EmailConfigError(f"Invalid email address: {address!r}.")
    return cleaned


@dataclass(frozen=True)
class EmailConfig:
    """A tenant's outbound-email configuration. Default-deny (both channels off, no recipients)."""

    tenant_id: str
    service_desk_email: str | None = None
    service_desk_enabled: bool = False
    soc_staff_emails: tuple[str, ...] = ()
    staff_enabled: bool = False
    severity_threshold: Severity = Severity.high
    transport: str = "mock"
    allow_external_egress: bool = False  # residency: operator-granted, default-deny (CLAUDE.md §7)
    max_emails_per_hour: int = 20
    digest_threshold: int = 5

    def meets_threshold(self, severity: Severity | None) -> bool:
        """Whether a case of ``severity`` is at or above the tenant's notify threshold."""
        if severity is None:
            return False
        return _SEVERITY_RANK[severity] >= _SEVERITY_RANK[self.severity_threshold]

    def recipients_for(self, channel: str) -> tuple[str, ...]:
        """The enabled recipients for a channel — empty when the channel is off/unconfigured."""
        if channel == CHANNEL_SERVICE_DESK:
            if self.service_desk_enabled and self.service_desk_email:
                return (self.service_desk_email,)
            return ()
        if channel == CHANNEL_STAFF:
            return self.soc_staff_emails if self.staff_enabled else ()
        return ()

    @property
    def any_channel_on(self) -> bool:
        return bool(self.recipients_for(CHANNEL_SERVICE_DESK) or self.recipients_for(CHANNEL_STAFF))


def from_row(tenant_id: str, row: dict | None) -> EmailConfig:
    """Build an :class:`EmailConfig` from a repository row (or defaults when unset)."""
    if row is None:
        return EmailConfig(tenant_id=tenant_id)
    staff = tuple(str(addr) for addr in (row.get("soc_staff_emails") or []))
    return EmailConfig(
        tenant_id=tenant_id,
        service_desk_email=row.get("service_desk_email"),
        service_desk_enabled=bool(row.get("service_desk_enabled")),
        soc_staff_emails=staff,
        staff_enabled=bool(row.get("staff_enabled")),
        severity_threshold=Severity(row.get("severity_threshold") or "high"),
        transport=row.get("transport") or "mock",
        allow_external_egress=bool(row.get("allow_external_egress")),
        max_emails_per_hour=int(row.get("max_emails_per_hour") or 20),
        digest_threshold=int(row.get("digest_threshold") or 5),
    )


def validate_update(
    *,
    service_desk_email: str | None,
    soc_staff_emails: list[str] | None,
    severity_threshold: str | None,
    max_emails_per_hour: int | None,
    digest_threshold: int | None,
) -> dict:
    """Validate + normalise a config update, returning clean values ready for the repository.

    Raises :class:`EmailConfigError` on any bad input. Addresses are normalised + de-duplicated;
    the staff list is bounded; the threshold must be a known severity; the caps must be positive.
    """
    clean: dict = {}
    if service_desk_email is not None:
        cleaned = service_desk_email.strip()
        clean["service_desk_email"] = normalise_email(cleaned) if cleaned else None
    if soc_staff_emails is not None:
        if len(soc_staff_emails) > MAX_STAFF_RECIPIENTS:
            raise EmailConfigError(f"At most {MAX_STAFF_RECIPIENTS} SOC staff recipients.")
        seen: list[str] = []
        for addr in soc_staff_emails:
            normalised = normalise_email(addr)
            if normalised not in seen:
                seen.append(normalised)
        clean["soc_staff_emails"] = seen
    if severity_threshold is not None:
        try:
            clean["severity_threshold"] = Severity(severity_threshold).value
        except ValueError as exc:
            raise EmailConfigError(
                f"Unknown severity threshold {severity_threshold!r}; "
                f"choose one of: {', '.join(s.value for s in Severity)}."
            ) from exc
    if max_emails_per_hour is not None:
        if not 1 <= max_emails_per_hour <= 1000:
            raise EmailConfigError("max_emails_per_hour must be between 1 and 1000.")
        clean["max_emails_per_hour"] = max_emails_per_hour
    if digest_threshold is not None:
        if not 1 <= digest_threshold <= 1000:
            raise EmailConfigError("digest_threshold must be between 1 and 1000.")
        clean["digest_threshold"] = digest_threshold
    return clean
