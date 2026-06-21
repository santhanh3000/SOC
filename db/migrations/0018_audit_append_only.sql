-- 0018_audit_append_only.sql — make the audit log immutable at the DATABASE level (DEOWL_REVIEW
-- COMP-02). Until now append-only was implied SOLELY by the absence of an UPDATE/DELETE RLS policy
-- — which a future migration could silently remove, and which a superuser/BYPASSRLS connection
-- ignores entirely. A row-level BEFORE UPDATE OR DELETE trigger RAISEs for every row, so the audit
-- trail cannot be tampered with even under a privileged connection. REVOKE is defence-in-depth.
--
-- Note: the trigger is row-level, so it does NOT fire on TRUNCATE (intended — full-table lifecycle
-- ops like the test harness reset remain possible; per-row tampering does not).

revoke update, delete on audit_log from public;

create or replace function owlsoc_audit_log_is_append_only() returns trigger
language plpgsql as $$
begin
    raise exception 'audit_log is append-only: % is not permitted', tg_op
        using errcode = 'insufficient_privilege';
end;
$$;

drop trigger if exists audit_log_append_only on audit_log;
create trigger audit_log_append_only
    before update or delete on audit_log
    for each row execute function owlsoc_audit_log_is_append_only();
