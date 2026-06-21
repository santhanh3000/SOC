-- 0005_entity_profiles.sql — Phase 3: per-tenant behavioural baselines (effectively UEBA).
--
-- This is sensitive behavioural data: tenant-isolated by RLS (enabled AND forced), never used
-- cross-tenant, and treated with the same care as alert content (CLAUDE.md §7). The feature maps
-- (countries/asns/ips/hours/services) live in `profile` jsonb; we keep features, not raw events.

create table if not exists entity_profiles (
    tenant_id   text not null references tenants (id),
    entity_type text not null,
    entity      text not null,
    event_count double precision not null default 0,
    first_seen  timestamptz,
    last_seen   timestamptz,
    profile     jsonb not null default '{}'::jsonb,
    updated_at  timestamptz not null default now(),
    primary key (tenant_id, entity_type, entity)
);

alter table entity_profiles enable row level security;
alter table entity_profiles force  row level security;

create policy tenant_isolation_entity_profiles on entity_profiles
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));
