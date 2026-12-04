-- 0020_config_table_rls.sql — RLS backstop on the per-tenant CONFIG tables.
--
-- These four tables govern SAFETY-SENSITIVE config — *when* OwlSOC may act (response_grants,
-- autonomy_grants), *which assets it must never touch* (critical_assets), and *which judgement
-- provider / residency applies* (tenant_provider_config). Until now isolation for them rested
-- SOLELY on the app layer (every repository read/write scopes by tenant_id). There was no present
-- exploit, but — unlike the FORCE-protected data tables — they lacked the database backstop. This
-- migration closes that last isolation gap (AUTHZ-CONFIG-RLS-01): the same ENABLE+FORCE RLS idiom
-- used for the data + email tables, so even a future app-layer mistake cannot cross tenants.
--
-- Their repository accessors are moved off the raw connect() onto tenant_transaction(tenant_id) in
-- the same change, so the app.current_tenant GUC these policies read is always set.
--
-- DELIBERATELY EXCLUDED: `tenant_sso_config`. It is read PRE-AUTH by find_sso_by_domain (SSO
-- discovery, before any tenant context exists); per-tenant RLS would break sign-in. The `tenants`
-- registry is likewise not tenant-scoped data and stays as-is.

-- response_grants — per-action write scope (default deny)
alter table response_grants enable row level security;
alter table response_grants force  row level security;
create policy tenant_isolation_response_grants on response_grants
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));
create policy operator_read_response_grants on response_grants
    for select using (current_setting('app.is_operator', true) = 'on');

-- autonomy_grants — per-action autonomous pre-authorisation (default recommend-only)
alter table autonomy_grants enable row level security;
alter table autonomy_grants force  row level security;
create policy tenant_isolation_autonomy_grants on autonomy_grants
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));
create policy operator_read_autonomy_grants on autonomy_grants
    for select using (current_setting('app.is_operator', true) = 'on');

-- critical_assets — assets OwlSOC may NEVER autonomously act on
alter table critical_assets enable row level security;
alter table critical_assets force  row level security;
create policy tenant_isolation_critical_assets on critical_assets
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));
create policy operator_read_critical_assets on critical_assets
    for select using (current_setting('app.is_operator', true) = 'on');

-- tenant_provider_config — active/AI provider identity + residency destinations
alter table tenant_provider_config enable row level security;
alter table tenant_provider_config force  row level security;
create policy tenant_isolation_tenant_provider_config on tenant_provider_config
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));
create policy operator_read_tenant_provider_config on tenant_provider_config
    for select using (current_setting('app.is_operator', true) = 'on');
