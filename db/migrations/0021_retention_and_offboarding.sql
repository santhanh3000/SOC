-- 0021_retention_and_offboarding.sql — data governance: per-tenant retention + audited offboarding.
--
-- Two compliance controls that were previously missing (ISO 27001 A.5.34 privacy / A.8.10 data
-- deletion; ISO 42001 data-governance; GDPR Art.5(1)(e) storage limitation + Art.17 erasure):
--
--   1. tenant_data_retention — a per-tenant retention window for OPERATIONAL data (cases/alerts/
--      reports/recommendations/response actions/exposure history). NULL/absent row = retain
--      indefinitely (the safe default: never auto-delete unless a policy is set). Enforced by a
--      scheduled job (core.scheduler) that purges rows older than the window.
--
--   2. tenants.deleted_at — a tombstone for audited offboarding ("delete my data"). The purge
--      removes ALL of a tenant's substantive/PII-bearing data, but DELIBERATELY RETAINS the
--      immutable audit_log (the who/what/when trail — including the deletion event itself — is the
--      exact evidence an auditor requires, and it is secret-free by construction). The tenants row
--      is kept as a tombstone so the retained audit rows keep their FK integrity; the tenant is
--      marked deleted, not physically removed.
--
-- What is DELETED vs RETAINED on offboarding is defined in code (db.repository.TENANT_DATA_TABLES)
-- and asserted by tests/test_retention_offboarding.py. Retention shares the same per-tenant,
-- RLS-scoped delete path, so a purge can only ever touch the one tenant's own rows.

alter table tenants add column if not exists deleted_at timestamptz;

create table if not exists tenant_data_retention (
    tenant_id      text primary key references tenants (id),
    retention_days integer not null check (retention_days >= 1),
    updated_at     timestamptz not null default now(),
    updated_by     text
);

-- Same ENABLE+FORCE RLS idiom as the other per-tenant config tables (0020): the app.current_tenant
-- GUC (set by tenant_transaction) scopes every read/write; operators get an additive SELECT policy.
alter table tenant_data_retention enable row level security;
alter table tenant_data_retention force  row level security;
create policy tenant_isolation_tenant_data_retention on tenant_data_retention
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));
create policy operator_read_tenant_data_retention on tenant_data_retention
    for select using (current_setting('app.is_operator', true) = 'on');
