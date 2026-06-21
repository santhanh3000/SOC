-- 0012_assets.sql — DASHBOARD-S2: per-tenant asset inventory + internet-facing exposure (read-only).
--
-- OwlSOC learns the client's ESTATE (devices/servers) and which assets are internet-facing, from the
-- Microsoft Defender stack. This is sensitive data — a client's whole attack surface — so it is
-- tenant-isolated with RLS exactly like every other tenant table (CLAUDE.md §7), and read-only:
-- nothing acts on an asset in this stage.
--
-- `assets` holds CURRENT state (one row per tenant+source+source_asset_id, overwritten on refresh).
-- The full canonical Asset lives in `asset` jsonb; a few columns are denormalised for filtering and
-- freshness. `asset_exposure_history` is an append-only trail of exposure changes, so OwlSOC can show
-- "newly internet-facing since X" (exactly the change a SOC should flag) and prove provenance.
--
-- Tenant isolation is sacred: RLS is ENABLEd and FORCEd (even the table owner is confined to one
-- tenant). An additional operator SELECT policy mirrors migration 0008 for cross-tenant read.

create table if not exists assets (
    id                       uuid primary key default gen_random_uuid(),
    tenant_id                text not null references tenants (id),
    source                   text not null,          -- e.g. "microsoft_defender" (pivot)
    source_asset_id          text not null,          -- Defender machine id / EASM asset id (pivot)
    name                     text not null,
    asset_type               text not null default 'unknown',
    internet_facing          text not null default 'unknown',   -- yes | no | unknown (denormalised)
    exposure_source          text not null default 'unavailable',-- provenance of the exposure value
    observed_at              timestamptz not null default now(), -- last refresh (freshness stamp)
    first_internet_facing_at timestamptz,            -- when first seen internet-facing ("newly")
    asset                    jsonb not null,         -- full canonical Asset (source of truth)
    created_at               timestamptz not null default now(),
    unique (tenant_id, source, source_asset_id)
);
create index if not exists assets_tenant_idx on assets (tenant_id);
create index if not exists assets_tenant_exposure_idx on assets (tenant_id, internet_facing);

alter table assets enable row level security;
alter table assets force  row level security;

create policy tenant_isolation_assets on assets
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

create policy operator_read_assets on assets
    for select
    using (current_setting('app.is_operator', true) = 'on');

-- Append-only exposure history: one row each time an asset's internet-facing state changes, so the
-- "newly exposed since X" claim is evidenced and the provenance trail is preserved.
create table if not exists asset_exposure_history (
    id              uuid primary key default gen_random_uuid(),
    tenant_id       text not null references tenants (id),
    source          text not null,
    source_asset_id text not null,
    internet_facing text not null,                   -- the new state at this transition
    exposure_source text not null,                   -- which posture tool asserted it
    observed_at     timestamptz,                     -- when the source observed it
    detail          jsonb not null default '{}',
    recorded_at     timestamptz not null default now()
);
create index if not exists asset_exposure_history_idx
    on asset_exposure_history (tenant_id, source, source_asset_id, recorded_at desc);

alter table asset_exposure_history enable row level security;
alter table asset_exposure_history force  row level security;

create policy tenant_isolation_asset_history on asset_exposure_history
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

create policy operator_read_asset_history on asset_exposure_history
    for select
    using (current_setting('app.is_operator', true) = 'on');
