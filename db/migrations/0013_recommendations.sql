-- 0013_recommendations.sql — DASHBOARD-S3: evidence-grounded posture recommendations (advisory).
--
-- Per-tenant, evidence-cited posture recommendations derived from the tenant's OWN observed data
-- (cases, assets, baselines). Tenant-isolated with RLS exactly like every other tenant table
-- (CLAUDE.md §7) — a recommendation is NEVER derived from or visible across tenants. Read-only /
-- advisory: nothing here executes (acting stays the Phase 8/9 path).
--
-- The full canonical Recommendation (incl. its evidence citations) lives in `recommendation` jsonb;
-- a few columns are denormalised for filtering/ranking. `status` is the authoritative lifecycle
-- field (open -> acknowledged -> resolved); `dedup_key` keeps regeneration idempotent so a still-
-- evidenced finding updates rather than duplicates, preserving the client's acknowledge/resolve.

create table if not exists recommendations (
    id             uuid primary key default gen_random_uuid(),
    tenant_id      text not null references tenants (id),
    dedup_key      text not null,
    kind           text not null,
    priority       text not null,
    risk_score     double precision not null,
    status         text not null default 'open',          -- open | acknowledged | resolved
    source         text not null default 'deterministic', -- deterministic | llm_enriched (phrasing)
    recommendation jsonb not null,                         -- full canonical Recommendation
    data_as_of     timestamptz not null default now(),    -- freshness ("based on data as of")
    created_at     timestamptz not null default now(),
    updated_at     timestamptz not null default now(),
    unique (tenant_id, dedup_key)
);
create index if not exists recommendations_tenant_status_idx
    on recommendations (tenant_id, status);
create index if not exists recommendations_tenant_risk_idx
    on recommendations (tenant_id, risk_score desc);

alter table recommendations enable row level security;
alter table recommendations force  row level security;

create policy tenant_isolation_recommendations on recommendations
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

create policy operator_read_recommendations on recommendations
    for select
    using (current_setting('app.is_operator', true) = 'on');
