"""Per-tenant connector credential store: validate, encrypt, persist, load (A4 / REMEDIATE).

A client's connector secrets live HERE — keyed by tenant, encrypted at rest, never in code, SQL,
logs, or API responses (CLAUDE.md §7). Each tenant's ingest uses its OWN credentials, so a
connector only ever reaches that tenant's environment/region (residency-respecting). Storage and
retrieval are tenant-scoped through RLS in the repository layer; this module owns validation and
the encrypt/decrypt boundary, so plaintext secrets exist only transiently in memory.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from core.config import Settings
from core.secrets.crypto import CredentialCipher, cipher_from_settings, fingerprint
from db import repository

# Required secret fields per connector source. Onboarding must supply exactly these (extras are
# dropped, missing ones rejected) so a half-configured connector never reaches live mode.
REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "azure_sentinel": (
        "azure_tenant_id",
        "azure_client_id",
        "azure_client_secret",
        "log_analytics_workspace_id",
    ),
    "aws_securityhub": (
        "aws_client_role_arn",
        "aws_external_id",
    ),
}
# Optional fields kept if supplied (e.g. AWS regions — part of residency).
OPTIONAL_FIELDS: dict[str, tuple[str, ...]] = {
    "azure_sentinel": (),
    "aws_securityhub": ("aws_regions",),
}

SUPPORTED_SOURCES: tuple[str, ...] = tuple(REQUIRED_FIELDS)


class CredentialValidationError(ValueError):
    """The submitted credential payload is missing required fields or names an unknown source."""


@dataclass(frozen=True)
class CredentialMeta:
    """Non-secret metadata about a stored credential (safe to return/log)."""

    tenant_id: str
    source: str
    residency: str
    key_fields: list[str]
    fingerprint: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


def validate_payload(source: str, payload: dict[str, str]) -> dict[str, str]:
    """Return a cleaned credential dict for ``source``, or raise CredentialValidationError."""
    if source not in REQUIRED_FIELDS:
        raise CredentialValidationError(
            f"Unknown connector source '{source}'. Supported: {', '.join(SUPPORTED_SOURCES)}."
        )
    cleaned: dict[str, str] = {}
    missing: list[str] = []
    for field in REQUIRED_FIELDS[source]:
        value = payload.get(field)
        if value is None or str(value).strip() == "":
            missing.append(field)
        else:
            cleaned[field] = str(value).strip()
    if missing:
        raise CredentialValidationError(
            f"Missing required field(s) for {source}: {', '.join(missing)}."
        )
    for field in OPTIONAL_FIELDS.get(source, ()):
        value = payload.get(field)
        if value is not None and str(value).strip() != "":
            cleaned[field] = str(value).strip()
    return cleaned


def store_credentials(
    tenant_id: str,
    source: str,
    payload: dict[str, str],
    *,
    residency: str = "unspecified",
    settings: Settings | None = None,
    cipher: CredentialCipher | None = None,
) -> CredentialMeta:
    """Validate, encrypt, and persist a tenant's connector credentials. Returns masked metadata."""
    cleaned = validate_payload(source, payload)
    cipher = cipher or cipher_from_settings(settings)
    token = cipher.encrypt(cleaned)
    row = repository.upsert_connector_credentials(
        tenant_id,
        source,
        ciphertext=token,
        residency=residency,
        key_fields=sorted(cleaned),
        fingerprint=fingerprint(token),
    )
    return _meta_from_row(tenant_id, row)


def load_credentials(
    tenant_id: str,
    source: str,
    *,
    settings: Settings | None = None,
    cipher: CredentialCipher | None = None,
) -> dict[str, str] | None:
    """Return a tenant's decrypted connector credentials, or None if none are stored."""
    row = repository.get_connector_credentials(tenant_id, source)
    if row is None:
        return None
    cipher = cipher or cipher_from_settings(settings)
    return cipher.decrypt(row["ciphertext"])


def list_credential_meta(tenant_id: str) -> list[CredentialMeta]:
    """Return masked metadata for every connector configured for a tenant (no secrets)."""
    return [
        _meta_from_row(tenant_id, row) for row in repository.list_connector_credentials(tenant_id)
    ]


def _meta_from_row(tenant_id: str, row: dict) -> CredentialMeta:
    return CredentialMeta(
        tenant_id=tenant_id,
        source=row["source"],
        residency=row.get("residency", "unspecified"),
        key_fields=list(row.get("key_fields") or []),
        fingerprint=row.get("fingerprint", ""),
        created_at=row.get("created_at"),
        updated_at=row.get("updated_at"),
    )
