"""Authenticated encryption for per-tenant connector credentials (A4 / REMEDIATE).

Wraps the vetted ``cryptography`` Fernet primitive (AES-128-CBC + HMAC-SHA256, with an IV and a
timestamp) — no bespoke crypto (CLAUDE.md §7). ``MultiFernet`` provides key rotation: the first key
encrypts; any configured key may decrypt, so an old key can be retired after re-encryption.

The key(s) come from ``CONNECTOR_SECRET_KEY`` (a secrets manager in production), NEVER from code.
Without a key the cipher refuses to operate — the store fails CLOSED rather than persisting
plaintext. Plaintext credentials exist only transiently in memory at encrypt/decrypt time and are
never logged.

Generate a key:  ``python -m core.secrets.crypto``
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from core.config import Settings, get_settings

__all__ = [
    "CredentialCipher",
    "CredentialDecryptionError",
    "CredentialEncryptionUnavailable",
    "cipher_from_settings",
    "fingerprint",
    "generate_key",
]


class CredentialEncryptionUnavailable(RuntimeError):
    """No encryption key is configured — the store must fail closed, never persist plaintext."""


class CredentialDecryptionError(RuntimeError):
    """A ciphertext could not be decrypted (wrong key, tampering, or corruption)."""


def generate_key() -> str:
    """Return a fresh urlsafe-base64 Fernet key (for ``.env`` / onboarding bootstrap)."""
    return Fernet.generate_key().decode("ascii")


@dataclass(frozen=True)
class CredentialCipher:
    """Encrypt/decrypt small credential dicts with authenticated symmetric encryption."""

    _fernet: MultiFernet

    @classmethod
    def from_keys(cls, keys: list[str]) -> CredentialCipher:
        """Build a cipher from one or more Fernet keys (first encrypts, all decrypt)."""
        cleaned = [key.strip() for key in keys if key and key.strip()]
        if not cleaned:
            raise CredentialEncryptionUnavailable(
                "No connector encryption key configured (CONNECTOR_SECRET_KEY)."
            )
        try:
            fernets = [Fernet(key.encode("ascii")) for key in cleaned]
        except (ValueError, TypeError) as exc:
            raise CredentialEncryptionUnavailable(
                "CONNECTOR_SECRET_KEY is not a valid Fernet key (urlsafe-base64, 32 bytes)."
            ) from exc
        return cls(_fernet=MultiFernet(fernets))

    def encrypt(self, payload: dict[str, str]) -> bytes:
        """Serialize and encrypt a credential dict to an opaque token (stored as ``bytea``)."""
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return self._fernet.encrypt(raw)

    def decrypt(self, token: bytes) -> dict[str, str]:
        """Decrypt a token back to its credential dict. Raises on wrong key / tampering."""
        try:
            raw = self._fernet.decrypt(bytes(token))
        except InvalidToken as exc:
            raise CredentialDecryptionError(
                "Credential ciphertext could not be decrypted."
            ) from exc
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise CredentialDecryptionError("Decrypted credential payload was not an object.")
        return {str(key): str(value) for key, value in data.items()}


def _keys_from_settings(settings: Settings) -> list[str]:
    if settings.connector_secret_key is None:
        return []
    # One env var may carry several comma-separated keys for rotation (first encrypts, all decrypt).
    return settings.connector_secret_key.get_secret_value().split(",")


def cipher_from_settings(settings: Settings | None = None) -> CredentialCipher:
    """Build the process cipher from ``CONNECTOR_SECRET_KEY``. Raises if unset (fail closed)."""
    settings = settings or get_settings()
    return CredentialCipher.from_keys(_keys_from_settings(settings))


def fingerprint(token: bytes) -> str:
    """A short, non-reversible fingerprint of a ciphertext (change detection / masked display)."""
    return hashlib.sha256(bytes(token)).hexdigest()[:16]


if __name__ == "__main__":  # pragma: no cover - tiny key-gen helper
    print(generate_key())
