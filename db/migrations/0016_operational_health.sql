-- 0016_operational_health.sql — OPERATIONAL_HARDENING: the observability substrate so a silent
-- failure becomes a visible, actionable signal (for a SOC, silent failure is the worst failure).
--
--   connector_health  — per-tenant, per-source liveness: is this tenant's Sentinel/AWS pull
--                       healthy, throttled, down, or unconfigured, when did it last succeed, and how
--                       many times has it failed in a row. Tenant data → RLS-isolated exactly like
--                       every other tenant table (a tenant sees only its own; operators read all).
--   scheduler_runs    — operational metadata for the background scheduler: one row per job run
--                       (ingest / baseline / assets) with status + per-tenant success/failure counts
--                       and timing, so "is the scheduler running and when did each job last run" is
--                       answerable. Service-level (a run spans tenants) → operator-only, no RLS.
--   operator_alerts   — OwlSOC's own health alerts (connector down, scheduler failing, DB errors).
--                       De-duplicated while open (bump occurrences, don't spam). Service-level →
--                       operator-only, no RLS. Reached only from operator-gated routes + the
--                       trusted scheduler process (CLAUDE.md §7).

-- --- Per-tenant connector health (RLS-isolated) ------------------------------------------------
create table if not exists connector_health (
    tenant_id            text not null references tenants (id),
    source               text not null,                 -- azure_sentinel | aws_securityhub | ...
    status               text not null default 'unconfigured', -- healthy|throttled|down|unconfigured
    consecutive_failures int  not null default 0,
    last_attempt_at      timestamptz,
    last_success_at      timestamptz,
    last_error           text,
    updated_at           timestamptz not null default now(),
    primary key (tenant_id, source)
);
create index if not exists connector_health_status_idx on connector_health (status);

alter table connector_health enable row level security;
alter table connector_health force  row level security;

create policy tenant_isolation_connector_health on connector_health
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

create policy operator_read_connector_health on connector_health
    for select
    using (current_setting('app.is_operator', true) = 'on');

-- --- Scheduler run history (operator-only operational metadata, no RLS) -------------------------
create table if not exists scheduler_runs (
    id            uuid primary key default gen_random_uuid(),
    job           text not null,                          -- ingest | baseline | assets
    status        text not null,                          -- ok|partial|failed|skipped_overlap
    started_at    timestamptz not null,
    finished_at   timestamptz,
    tenants_total int  not null default 0,
    tenants_ok    int  not null default 0,
    tenants_failed int not null default 0,
    error         text,
    detail        jsonb not null default '{}'::jsonb
);
create index if not exists scheduler_runs_job_started_idx on scheduler_runs (job, started_at desc);

-- --- Operator alerts: OwlSOC's own failures, de-duplicated while open (no RLS) -------------------
create table if not exists operator_alerts (
    id            uuid primary key default gen_random_uuid(),
    kind          text not null,            -- connector_down | scheduler_failing | db_unavailable | ...
    tenant_id     text,                     -- nullable: some alerts are fleet-wide
    source        text,                     -- nullable: e.g. the connector source
    severity      text not null default 'warning', -- warning | critical
    status        text not null default 'open',    -- open | resolved
    summary       text not null,
    detail        jsonb not null default '{}'::jsonb,
    occurrences   int  not null default 1,
    first_seen_at timestamptz not null default now(),
    last_seen_at  timestamptz not null default now(),
    resolved_at   timestamptz
);
-- One OPEN alert per (kind, tenant, source); re-raising bumps occurrences instead of spamming rows.
create unique index if not exists operator_alerts_open_idx
    on operator_alerts (kind, coalesce(tenant_id, ''), coalesce(source, ''))
    where status = 'open';
create index if not exists operator_alerts_status_idx on operator_alerts (status, last_seen_at desc);
