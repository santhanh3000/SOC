-- 0003_judgement_layer.sql — Phase 2b: per-tenant judgement provider config + degraded flag.
--
-- tenant_provider_config is operator-managed configuration (like `tenants`), not tenant data, so
-- it carries no RLS. It records which judgement provider a tenant uses and which data
-- destinations are permitted for residency enforcement (CLAUDE.md §5, §7).

create table if not exists tenant_provider_config (
    tenant_id            text primary key references tenants (id),
    provider             text not null default 'none',
    allowed_destinations jsonb not null default '["none"]'::jsonb,
    timeout_seconds      double precision not null default 20.0,
    updated_at           timestamptz not null default now()
);

-- A case enters degraded mode when AI enrichment was attempted but failed and we fell back to the
-- deterministic verdict. The IT team sees this so they know the case is rules-only.
alter table cases add column if not exists degraded boolean not null default false;
