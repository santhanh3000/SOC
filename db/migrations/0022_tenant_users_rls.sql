-- 0022_tenant_users_rls.sql — RLS backstop on the tenant membership registry.
--
-- `tenant_users` (who may act in which tenant, at which role) was the last tenant-scoped table with
-- NO row-level security: isolation rested solely on the app layer scoping each query by tenant_id.
-- No present exploit — but it is exactly the table an auditor probes, and it governs authorisation.
--
-- Why this needs three policies rather than the two used in 0020:
--
--   `find_tenant_user(email)` resolves a user's tenant + role at SIGN-IN — BEFORE any tenant context
--   exists. That is why `tenant_sso_config` was excluded from RLS in 0020 entirely. Excluding this
--   table too would leave the gap open; reusing the OPERATOR grant would be wrong (db/session.py
--   documents that operator context must never be reachable from unauthenticated input).
--
--   So the pre-auth path gets its OWN single-purpose grant: `app.auth_lookup`, which is SELECT-only
--   and — because a policy is per-table — confers no visibility on any other table. It is strictly
--   narrower than the operator GUC: it can read the membership registry to resolve an identity, and
--   nothing else. Set only by db.session.auth_lookup_transaction(), used by exactly one function.

alter table tenant_users enable row level security;
alter table tenant_users force  row level security;

-- Normal per-tenant access (reads AND writes) — the same idiom as every other tenant table.
create policy tenant_isolation_tenant_users on tenant_users
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

-- Operator cross-tenant visibility: SELECT only, exactly as migration 0008/0020.
create policy operator_read_tenant_users on tenant_users
    for select using (current_setting('app.is_operator', true) = 'on');

-- Pre-auth identity resolution at sign-in: SELECT only, this table only, nothing else.
create policy auth_lookup_tenant_users on tenant_users
    for select using (current_setting('app.auth_lookup', true) = 'on');
