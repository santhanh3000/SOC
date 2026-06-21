"""A4: per-tenant connector credential store — encryption, persistence, tenant isolation.

These prove the security properties the REMEDIATE phase requires: connector secrets are encrypted
at rest, never reconstructable without the key, isolated per tenant by RLS, and used per-tenant at
ingest time so each tenant is read with its OWN least-privilege credentials.
"""

from __future__ import annotations

import psycopg
import pytest

from core.config import get_settings
from core.secrets import credentials as creds_mod
from core.secrets.crypto import (
    CredentialCipher,
    CredentialDecryptionError,
    CredentialEncryptionUnavailable,
    cipher_from_settings,
    generate_key,
)

SECRET = "super-secret-value-xyz"
SENTINEL_CREDS = {
    "azure_tenant_id": "tid-123",
    "azure_client_id": "cid-456",
    "azure_client_secret": SECRET,
    "log_analytics_workspace_id": "ws-789",
}


# --- Crypto (no DB) ----------------------------------------------------------------------------


def test_cipher_round_trip_hides_plaintext() -> None:
    cipher = CredentialCipher.from_keys([generate_key()])
    token = cipher.encrypt(SENTINEL_CREDS)
    assert cipher.decrypt(token) == SENTINEL_CREDS
    # The secret value (and even the field names) must not appear in the ciphertext.
    assert SECRET.encode() not in token
    assert b"azure_client_secret" not in token


def test_cipher_rejects_tampered_ciphertext() -> None:
    cipher = CredentialCipher.from_keys([generate_key()])
    token = bytearray(cipher.encrypt(SENTINEL_CREDS))
    token[-1] ^= 0x01  # flip a bit -> authentication tag fails
    with pytest.raises(CredentialDecryptionError):
        cipher.decrypt(bytes(token))


def test_cipher_wrong_key_cannot_decrypt() -> None:
    issuer = CredentialCipher.from_keys([generate_key()])
    attacker = CredentialCipher.from_keys([generate_key()])
    token = issuer.encrypt(SENTINEL_CREDS)
    with pytest.raises(CredentialDecryptionError):
        attacker.decrypt(token)


def test_cipher_key_rotation_decrypts_old_encrypts_with_new() -> None:
    old, new = generate_key(), generate_key()
    legacy = CredentialCipher.from_keys([old]).encrypt(SENTINEL_CREDS)
    rotated = CredentialCipher.from_keys([new, old])  # new is primary, old still decrypts
    assert rotated.decrypt(legacy) == SENTINEL_CREDS
    fresh = rotated.encrypt(SENTINEL_CREDS)
    with pytest.raises(CredentialDecryptionError):
        CredentialCipher.from_keys([old]).decrypt(fresh)  # new ciphertext needs the new key


def test_cipher_fails_closed_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CONNECTOR_SECRET_KEY", raising=False)
    get_settings.cache_clear()
    with pytest.raises(CredentialEncryptionUnavailable):
        cipher_from_settings()
    get_settings.cache_clear()


def test_validate_payload_enforces_required_fields_and_drops_extras() -> None:
    with pytest.raises(creds_mod.CredentialValidationError):
        creds_mod.validate_payload("azure_sentinel", {"azure_tenant_id": "t"})  # missing 3
    with pytest.raises(creds_mod.CredentialValidationError):
        creds_mod.validate_payload("unknown_source", SENTINEL_CREDS)
    cleaned = creds_mod.validate_payload("azure_sentinel", {**SENTINEL_CREDS, "junk": "x"})
    assert cleaned == SENTINEL_CREDS  # extras dropped


# --- Store + load + isolation (DB) -------------------------------------------------------------


@pytest.fixture
def two_tenants(db: str) -> tuple[str, str]:
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("insert into tenants (id, name) values ('tenant-a','A'),('tenant-b','B')")
    return ("tenant-a", "tenant-b")


@pytest.mark.db
def test_store_and_load_round_trip(
    db: str, two_tenants: tuple[str, str], connector_secret_key: str
) -> None:
    a, _ = two_tenants
    meta = creds_mod.store_credentials(a, "azure_sentinel", SENTINEL_CREDS, residency="uk")
    assert meta.source == "azure_sentinel"
    assert meta.residency == "uk"
    assert meta.key_fields == sorted(SENTINEL_CREDS)  # NAMES only
    assert meta.fingerprint
    assert creds_mod.load_credentials(a, "azure_sentinel") == SENTINEL_CREDS


@pytest.mark.db
def test_ciphertext_at_rest_does_not_contain_secret(
    db: str, two_tenants: tuple[str, str], connector_secret_key: str
) -> None:
    a, _ = two_tenants
    creds_mod.store_credentials(a, "azure_sentinel", SENTINEL_CREDS)
    with psycopg.connect(db, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("select ciphertext from connector_credentials where tenant_id=%s", (a,))
        (blob,) = cur.fetchone()
    raw = bytes(blob)
    assert SECRET.encode() not in raw
    assert b"azure_client_secret" not in raw


@pytest.mark.db
def test_credentials_are_tenant_isolated(
    db: str, two_tenants: tuple[str, str], connector_secret_key: str
) -> None:
    a, b = two_tenants
    creds_mod.store_credentials(a, "azure_sentinel", SENTINEL_CREDS)
    # Tenant B cannot read tenant A's credentials (RLS enforces it under the least-priv role).
    assert creds_mod.load_credentials(b, "azure_sentinel") is None
    assert creds_mod.list_credential_meta(b) == []
    assert {m.source for m in creds_mod.list_credential_meta(a)} == {"azure_sentinel"}


@pytest.mark.db
def test_build_connector_uses_per_tenant_credentials(
    db: str,
    two_tenants: tuple[str, str],
    connector_secret_key: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each tenant's connector is built from its OWN stored creds (per-tenant ingest)."""
    from core import pipeline

    a, b = two_tenants
    creds_mod.store_credentials(
        a, "azure_sentinel", {**SENTINEL_CREDS, "log_analytics_workspace_id": "WS-A"}
    )
    creds_mod.store_credentials(
        b,
        "azure_sentinel",
        {**SENTINEL_CREDS, "log_analytics_workspace_id": "WS-B", "azure_client_secret": "secret-b"},
    )

    captured: dict[str, str] = {}

    class FakeClient:
        def __init__(self, **kwargs: str) -> None:
            captured.update(kwargs)

    monkeypatch.setattr("connectors.sentinel.connector.LogAnalyticsClient", FakeClient)
    monkeypatch.setenv("REPLAY_MODE", "false")
    get_settings.cache_clear()

    pipeline.build_sentinel_connector(a)
    assert captured["workspace_id"] == "WS-A"
    pipeline.build_sentinel_connector(b)
    assert captured["workspace_id"] == "WS-B"
    assert captured["client_secret"] == "secret-b"  # tenant B's distinct secret, not tenant A's
    get_settings.cache_clear()
