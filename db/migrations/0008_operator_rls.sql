-- 0008_operator_rls.sql — Phase 6: operator cross-tenant READ via RLS (not an app-layer bypass).
--
-- Clients are hard-isolated by the per-tenant policies from earlier migrations. Internal operators
-- legitimately need cross-tenant visibility (e.g. the all-tenant audit view). We grant that at the
-- RLS layer itself — the enforcement layer — rather than bypassing RLS in application code.
--
-- Each tenant-scoped table gets an ADDITIONAL permissive policy that allows SELECT only when the
-- transaction-local GUC `app.is_operator` is 'on'. The API sets that GUC ONLY for a verified
-- operator principal (see db.session.operator_transaction); a client transaction never sets it, so
-- current_setting('app.is_operator', true) is NULL for clients and this policy matches no rows —
-- client isolation is unchanged. The bypass is SELECT-only: operators write to one tenant at a
-- time through the normal tenant context (writes still satisfy the per-tenant WITH CHECK).
--
-- Note: `tenants` and `tenant_provider_config` are operator-managed configuration (no RLS), so
-- they need no operator policy here.

create policy operator_read_alerts on alerts
    for select
    using (current_setting('app.is_operator', true) = 'on');

create policy operator_read_cases on cases
    for select
    using (current_setting('app.is_operator', true) = 'on');

create policy operator_read_entity_profiles on entity_profiles
    for select
    using (current_setting('app.is_operator', true) = 'on');

create policy operator_read_reports on reports
    for select
    using (current_setting('app.is_operator', true) = 'on');

create policy operator_read_audit_log on audit_log
    for select
    using (current_setting('app.is_operator', true) = 'on');
