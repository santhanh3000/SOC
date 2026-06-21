# `core/secrets` — per-tenant connector credential store (A4)

A client's connector secrets (their Sentinel app-registration secret, their AWS cross-account role
+ external ID, …) are the crown jewels: with them OwlSOC can read that client's security telemetry.
This module is where those secrets live — **encrypted at rest, keyed by tenant, and never stored,
logged, or returned in plaintext** (CLAUDE.md §7).

This closes the pre-launch gap where connector credentials were single, global environment
variables: a real multi-tenant SOC needs each tenant's own least-privilege credentials, used only
for that tenant, within that tenant's residency.

## Pieces

| File | Responsibility |
|------|----------------|
| `crypto.py` | `CredentialCipher` — authenticated symmetric encryption (Fernet / `MultiFernet`) of a small credential dict. Key(s) from `CONNECTOR_SECRET_KEY`. Fails **closed** if unset. |
| `credentials.py` | Validate a source's required fields → encrypt → persist; load + decrypt; list masked metadata. |
| `db.repository` | The encrypted bytes in/out of Postgres, RLS-scoped (`connector_credentials` table). |

## Security properties (and the tests that prove them)

- **Encrypted at rest.** Plaintext never touches the DB; only Fernet ciphertext is stored.
  `test_ciphertext_at_rest_does_not_contain_secret` reads the raw `bytea` and asserts the secret is
  absent.
- **Tenant-isolated.** `connector_credentials` is RLS-enabled (`FORCE`) exactly like every tenant
  table. A tenant's ingest reads only its own row; an operator onboarding tenant B writes within
  B's scope. `test_credentials_are_tenant_isolated` proves a second tenant cannot read the first's.
- **Never surfaced.** The onboarding API returns only **masked metadata** (source, residency, the
  *names* of stored fields, a ciphertext fingerprint) — never the values. The audit log records the
  same metadata, never the secret. `test_credential_write_is_audited_without_secret` asserts this.
- **Fails closed.** With no `CONNECTOR_SECRET_KEY`, the store refuses to write — it never falls back
  to plaintext. `test_credential_store_fails_closed_without_key` asserts a `503` and zero rows.
- **Key rotation.** `MultiFernet` decrypts under any configured key and encrypts under the first, so
  a key can be retired after re-encryption. `test_cipher_key_rotation_*` covers it.
- **Tamper-evident.** Authenticated encryption rejects any modified ciphertext.

## Onboarding flow (operator-only, no code / no SQL)

```
POST   /v1/tenants                                              create the tenant
PUT    /v1/tenants/{id}/connectors/{source}/credentials        store its OWN connector secrets (encrypted)
PUT    /v1/tenants/{id}/provider                                set its Axis-2 judgement provider / residency
POST   /v1/tenants/{id}/users                                   provision a client user (client | client_approver)
GET    /v1/tenants/{id}/connectors                             list configured connectors (masked)
GET    /v1/tenants/{id}/users                                   list provisioned users
```

Connector credentials live **here**, on the operator's onboarding surface — **never** on the
client login screen. Client sign-in is Supabase Auth (the JWT carries `tenant_id`); `tenant_users`
is the operator's record of who is authorised (and the directory the offline demo sign-in resolves
against).

## Per-tenant ingest

`core.pipeline.build_sentinel_connector` / `build_aws_connector` resolve a tenant's connector:
**replay** (fixtures, no creds) → the tenant's **own stored credentials** → global-env fallback
(legacy single-tenant). So each tenant is read with its own credentials and stays in its own
region. `test_build_connector_uses_per_tenant_credentials` proves tenant A and tenant B get their
distinct workspaces/secrets.

## Generate a key

```
python -m core.secrets.crypto      # prints a fresh urlsafe-base64 Fernet key
```

Set it as `CONNECTOR_SECRET_KEY` (a secrets manager in production). Never commit a real key.
