-- 0006_investigation.sql — Phase 4: attach the agentic investigation to a case.
--
-- The structured Investigation (timeline, root cause, scope, ATT&CK, evidence chain) is stored as
-- jsonb on the case. It is optional (Axis 2) — null when the tenant has no provider or the case
-- did not warrant investigation.

alter table cases add column if not exists investigation jsonb;
