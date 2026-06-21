-- 0014_connector_credentials.sql — A4 / REMEDIATE: per-tenant connector credential store + the
-- operator's tenant-onboarding membership registry.
--
-- `connector_credentials` holds each tenant's connector secrets (Sentinel app-registration secret,
-- AWS role + external ID, ...) ENCRYPTED AT REST. The plaintext NEVER touches the database: the
-- application encrypts with a key from CONNECTOR_SECRET_KEY (a secrets manager) before insert, and
-- only `ciphertext` is stored. `key_fields` records the NAMES of the stored fields (never values)
-- and `fingerprint` is a non-reversible hash of the ciphertext for change-detection / masked
-- display. The table is tenant-isolated with RLS exactly like every other tenant table
-- (CLAUDE.md §7): a tenant's ingest reads only its OWN row; a stored secret is never visible across
-- tenants. Operators get cross-tenant SELECT (metadata + ciphertext only — decryption still needs
-- the key, which is not in the database).
create table if not exists connector_credentials (
    id          uuid primary key default gen_random_uuid(),
    tenant_id   text not null references tenants (id),
    source      text not null,                          -- azure_sentinel | aws_securityhub
    residency   text not null default 'unspecified',    -- recorded data-residency hint
    ciphertext  bytea not null,                          -- Fernet-encrypted JSON; plaintext NEVER stored
    key_fields  jsonb not null default '[]'::jsonb,      -- NAMES of stored fields (never values)
    fingerprint text not null default '',                -- sha256 prefix of ciphertext (change detection)
    created_at  timestamptz not null default now(),
    updated_at  timestamptz not null default now(),
    unique (tenant_id, source)
);

alter table connector_credentials enable row level security;
alter table connector_credentials force  row level security;

create policy tenant_isolation_connector_credentials on connector_credentials
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

create policy operator_read_connector_credentials on connector_credentials
    for select
    using (current_setting('app.is_operator', true) = 'on');

-- `tenant_users` is the operator-managed membership registry: which email may act as which role
-- within a tenant. It is CONFIG, not tenant runtime data — like `tenants` and
-- `tenant_provider_config` it carries no RLS, because it is read pre-authentication (cross-tenant)
-- by demo sign-in to resolve which tenant an email belongs to. It holds NO secrets: only an email,
-- a client role, and a tenant binding. Production identity is Supabase Auth (tenant_id in the JWT);
-- this registry is the operator's record of who is authorised, and the demo sign-in directory.
create table if not exists tenant_users (
    tenant_id   text not null references tenants (id),
    email       text not null,
    role        text not null,                           -- client | client_approver (NOT operator)
    created_at  timestamptz not null default now(),
    primary key (tenant_id, email)
);
create index if not exists tenant_users_email_idx on tenant_users (lower(email));
