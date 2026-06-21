-- 0007_reports.sql — Phase 5: structured analyst reports, RLS-isolated and versioned per case.
--
-- Every case can produce a Report (CLAUDE.md §10). Reports are immutable, versioned snapshots:
-- re-running the pipeline appends a new version rather than overwriting, so the history of what
-- the SOC told the client is preserved (a compliance property, like the audit log). The full
-- structured Report lives in `report` jsonb; a few columns are denormalised for indexing/filtering.
--
-- Tenant isolation is sacred: RLS is ENABLEd and FORCEd, so even the table owner is confined to
-- one tenant. case_id is intentionally NOT a foreign key to cases.id — cases are upserted on
-- (tenant_id, dedup_key) and keep their original id across re-ingest, so the in-memory case id
-- can differ from the stored one; tenant scoping is enforced by RLS, not by the FK.

create table if not exists reports (
    id            uuid primary key default gen_random_uuid(),
    tenant_id     text not null references tenants (id),
    case_id       uuid not null,
    version       integer not null,
    report_source text not null default 'deterministic',
    degraded      boolean not null default false,
    generated_at  timestamptz not null default now(),
    report        jsonb not null,                 -- full structured Report
    created_at    timestamptz not null default now(),
    unique (tenant_id, case_id, version)          -- monotonic versions per case
);
create index if not exists reports_tenant_case_idx on reports (tenant_id, case_id, version desc);

alter table reports enable row level security;
alter table reports force  row level security;

create policy tenant_isolation_reports on reports
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

-- The latest report is also cached on the case for cheap single-read access by the portal.
alter table cases add column if not exists report jsonb;
