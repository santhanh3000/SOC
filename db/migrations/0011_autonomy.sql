-- 0011_autonomy.sql — Phase 9: graduated autonomous response (opt-in, reversible-first, rail-guarded).
--
-- Autonomy is OFF by default and undeployable until the eval calibration prerequisite is met (the
-- master switch lives in config, not here). This migration adds:
--   * two columns on response_actions to record an autonomous execution + its undo,
--   * autonomy_grants: the per-tenant, per-action-type client PRE-AUTHORISATION (the crux — no
--     autonomous capability exists until a grant in 'auto_notify' mode exists),
--   * critical_assets: the per-tenant list of assets OwlSOC may NEVER autonomously act on.
--
-- autonomy_grants and critical_assets are operator-managed configuration (reflecting a written
-- client decision), like tenant_provider_config / response_grants — keyed by tenant, no RLS; the
-- API enforces operator-only access and every change is audited + versioned.

alter table response_actions add column if not exists autonomous boolean not null default false;
alter table response_actions add column if not exists undone_at timestamptz;

create table if not exists autonomy_grants (
    tenant_id        text not null references tenants (id),
    action_type      text not null,
    mode             text not null default 'recommend',   -- 'recommend' | 'auto_notify'
    allow_disruptive boolean not null default false,      -- separate, higher-friction opt-in
    confidence_floor double precision,                    -- optional per-grant floor (higher only)
    authorized_by    text,                                -- the human who pre-authorised (contract)
    version          integer not null default 1,
    updated_at       timestamptz not null default now(),
    primary key (tenant_id, action_type)
);

create table if not exists critical_assets (
    tenant_id  text not null references tenants (id),
    asset      text not null,                             -- entity value OwlSOC must never auto-act on
    note       text,
    created_at timestamptz not null default now(),
    primary key (tenant_id, asset)
);
