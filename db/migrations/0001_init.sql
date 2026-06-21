-- 0001_init.sql — Phase 0 foundation schema.
--
-- Tenant isolation is sacred (CLAUDE.md §7). Every row carries tenant_id and Row-Level
-- Security is both ENABLEd and FORCEd, so even the table owner is subject to it. The
-- application scopes each request's transaction with:
--     SET LOCAL app.current_tenant = '<tenant_id>';
-- Policies compare tenant_id against current_setting('app.current_tenant', true), which is
-- NULL when unset — yielding a default-deny (no rows) rather than a cross-tenant leak.
--
-- NOTE: a live cross-tenant RLS test (proving tenant A cannot read tenant B) runs against a
-- real Postgres in a later phase; Phase 0 asserts only that these policies exist.
-- gen_random_uuid() is built into PostgreSQL 13+, so no extension is required.

-- Tenants -----------------------------------------------------------------
create table if not exists tenants (
    id          text primary key,
    name        text not null,
    created_at  timestamptz not null default now()
);

-- Alerts ------------------------------------------------------------------
create table if not exists alerts (
    id                uuid primary key default gen_random_uuid(),
    tenant_id         text not null references tenants (id),
    source            text not null,
    source_alert_id   text not null,
    source_query      text,
    title             text not null,
    description       text,
    severity          text not null,
    status            text not null default 'new',
    created_at        timestamptz,
    received_at       timestamptz not null default now(),
    entities          jsonb not null default '[]'::jsonb,
    indicators        jsonb not null default '[]'::jsonb,
    attack_techniques jsonb not null default '[]'::jsonb,
    raw               jsonb not null default '{}'::jsonb,  -- original vendor payload, kept as evidence
    unique (tenant_id, source, source_alert_id)            -- idempotent ingest
);
create index if not exists alerts_tenant_id_idx  on alerts (tenant_id);
create index if not exists alerts_source_idx      on alerts (source);
create index if not exists alerts_received_at_idx on alerts (received_at desc);

-- Cases -------------------------------------------------------------------
create table if not exists cases (
    id                uuid primary key default gen_random_uuid(),
    tenant_id         text not null references tenants (id),
    dedup_key         text not null,
    title             text not null,
    status            text not null default 'needs_confirmation',
    severity          text,
    priority          text,                       -- P1..P4
    score             double precision,
    created_at        timestamptz not null default now(),
    updated_at        timestamptz not null default now(),
    alert_ids         jsonb not null default '[]'::jsonb,
    source_refs       jsonb not null default '[]'::jsonb,   -- pivot back to origin tools
    indicators        jsonb not null default '[]'::jsonb,
    attack_techniques jsonb not null default '[]'::jsonb,
    triage            jsonb,                       -- full TriageVerdict incl. score_breakdown
    unique (tenant_id, dedup_key)                 -- idempotent triage re-runs
);
create index if not exists cases_tenant_priority_idx on cases (tenant_id, priority);
create index if not exists cases_tenant_created_idx  on cases (tenant_id, created_at desc);

-- Audit log (append-only; immutability hardened in Phase 5) ----------------
create table if not exists audit_log (
    id          bigint generated always as identity primary key,
    tenant_id   text not null references tenants (id),
    actor       text not null,        -- operator / client / system / connector
    action      text not null,        -- what happened
    target      text,                 -- what it acted on
    occurred_at timestamptz not null default now(),
    detail      jsonb not null default '{}'::jsonb
);
create index if not exists audit_log_tenant_time_idx on audit_log (tenant_id, occurred_at desc);

-- Row-Level Security ------------------------------------------------------
alter table alerts    enable row level security;
alter table alerts    force  row level security;
alter table cases     enable row level security;
alter table cases     force  row level security;
alter table audit_log enable row level security;
alter table audit_log force  row level security;

-- alerts: full tenant isolation
create policy tenant_isolation_alerts on alerts
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

-- cases: full tenant isolation
create policy tenant_isolation_cases on cases
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

-- audit_log: append-only — select + insert within tenant, no update/delete policy
create policy tenant_select_audit_log on audit_log
    for select
    using (tenant_id = current_setting('app.current_tenant', true));
create policy tenant_insert_audit_log on audit_log
    for insert
    with check (tenant_id = current_setting('app.current_tenant', true));
