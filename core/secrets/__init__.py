"""Secrets handling for the platform: per-tenant connector credential encryption (A4).

Connector secrets (a client's Sentinel app-registration secret, their AWS role + external ID, ...)
are the crown jewels — with them we can read a client's security telemetry. They are encrypted at
rest, keyed by tenant, and never stored, logged, or returned in plaintext (CLAUDE.md §7).
"""

from __future__ import annotations

from core.secrets.credentials import (
    SUPPORTED_SOURCES,
    CredentialMeta,
    CredentialValidationError,
    list_credential_meta,
    load_credentials,
    store_credentials,
    validate_payload,
)
from core.secrets.crypto import (
    CredentialCipher,
    CredentialDecryptionError,
    CredentialEncryptionUnavailable,
    cipher_from_settings,
    generate_key,
)

__all__ = [
    "SUPPORTED_SOURCES",
    "CredentialCipher",
    "CredentialDecryptionError",
    "CredentialEncryptionUnavailable",
    "CredentialMeta",
    "CredentialValidationError",
    "cipher_from_settings",
    "generate_key",
    "list_credential_meta",
    "load_credentials",
    "store_credentials",
    "validate_payload",
]
