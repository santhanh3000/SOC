-- 0009_response.sql — Phase 8: human-gated containment actions + per-tenant write grants.
--
-- response_actions are recommendations that execute ONLY after explicit human approval (the gate is
-- enforced in code). The row is tenant-isolated by RLS (enabled AND forced), with the same operator
-- cross-tenant READ policy as other tables (migration 0008). Every decision/execution is also
-- recorded in the immutable audit_log.
--
-- response_grants is operator-managed configuration (like tenant_provider_config / tenants): which
-- write scopes a tenant has opted into, per action type. DEFAULT DENY — a tenant with no row (or
-- granted=false) can have actions recommended and approved, but they can never execute.

create table if not exists response_actions (
    id             uuid primary key default gen_random_uuid(),
    tenant_id      text not null references tenants (id),
    case_id        uuid not null,
    type           text not null,
    target_entity  text not null,
    source         text,
    params         jsonb not null default '{}'::jsonb,
    reversible     boolean not null default true,
    status         text not null default 'pending_approval',
    recommended_by text not null default 'engine:deterministic',
    requested_at   timestamptz not null default now(),
    decided_by     text,            -- the HUMAN principal who approved/rejected (never the AI)
    decided_at     timestamptz,
    executed_at    timestamptz,
    result         jsonb,
    reason         text,
    created_at     timestamptz not null default now(),
    unique (tenant_id, case_id, type, target_entity)   -- idempotent re-recommendation
);
create index if not exists response_actions_case_idx on response_actions (tenant_id, case_id);

alter table response_actions enable row level security;
alter table response_actions force  row level security;

create policy tenant_isolation_response_actions on response_actions
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

create policy operator_read_response_actions on response_actions
    for select
    using (current_setting('app.is_operator', true) = 'on');

-- Per-tenant, per-action-type write grant. Operator-managed config; default deny.
create table if not exists response_grants (
    tenant_id   text not null references tenants (id),
    action_type text not null,
    granted     boolean not null default false,
    updated_at  timestamptz not null default now(),
    primary key (tenant_id, action_type)
);
