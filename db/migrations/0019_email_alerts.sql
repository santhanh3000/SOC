-- 0019_email_alerts.sql — Outbound email alerts (service desk + SOC staff).
--
-- When an investigation completes and the case meets the tenant's severity threshold, OwlSOC can
-- email the finding to the client's own intake addresses so it lands in their existing workflow
-- (an ITSM/service-desk queue and/or their SOC staff). Two tables:
--
--  * `tenant_email_config` — per-tenant recipients, the severity threshold, per-channel on/off, the
--    transport, and the storm-protection caps. It holds the tenant's OWN intake addresses (who
--    receives their security findings), which is sensitive, and it is CLIENT-accessible (a client
--    sets it in their settings). So — unlike the operator-only config tables (tenant_provider_config,
--    autonomy_grants) — it is tenant-isolated with RLS exactly like `connector_credentials`
--    (CLAUDE.md §7): a tenant reads/writes only its OWN row; one tenant's recipients are never
--    visible to another. Operators get cross-tenant SELECT.
--
--  * `email_send_ledger` — one row per send attempt (or digest), tenant-scoped runtime data with
--    RLS. It is the basis for (a) IDEMPOTENCY: a unique (tenant_id, idempotency_key) means the same
--    case-report version is never emailed to the same recipient twice, even on retry; (b) the
--    per-tenant RATE LIMIT / DIGEST window (count recent sends); and (c) operator troubleshooting.
--    `recipient` is the tenant's own configured address and stays in this RLS-isolated table — it is
--    never written to the audit log (the audit records channel/recipient-type/outcome only).
create table if not exists tenant_email_config (
    tenant_id            text primary key references tenants (id),
    service_desk_email   text,                            -- ITSM intake address (creates a ticket)
    service_desk_enabled boolean not null default false,  -- per-channel on/off (default OFF)
    soc_staff_emails     jsonb not null default '[]'::jsonb,  -- list of SOC/security staff addresses
    staff_enabled        boolean not null default false,  -- per-channel on/off (default OFF)
    severity_threshold   text not null default 'high',    -- min severity that triggers an email
    transport            text not null default 'mock',    -- mock | smtp (declares a data destination)
    -- Residency (CLAUDE.md §7): outbound email to a third-party relay is data egress. It is
    -- DEFAULT-DENY and operator-granted per tenant, stored here (not on the AI provider's residency
    -- set) so it is self-contained and can never be silently revoked by an unrelated AI change. The
    -- dispatcher refuses to send via an external relay unless this is true.
    allow_external_egress boolean not null default false,
    max_emails_per_hour  integer not null default 20,     -- per-tenant cap — never email-bomb a client
    digest_threshold     integer not null default 5,      -- > this many qualifying cases/window -> digest
    version              integer not null default 1,
    created_at           timestamptz not null default now(),
    updated_at           timestamptz not null default now()
);

alter table tenant_email_config enable row level security;
alter table tenant_email_config force  row level security;

create policy tenant_isolation_tenant_email_config on tenant_email_config
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

create policy operator_read_tenant_email_config on tenant_email_config
    for select
    using (current_setting('app.is_operator', true) = 'on');

create table if not exists email_send_ledger (
    id               uuid primary key default gen_random_uuid(),
    tenant_id        text not null references tenants (id),
    idempotency_key  text not null,                       -- report-version + channel + recipient
    channel          text not null,                       -- service_desk | soc_staff
    recipient        text not null,                       -- the tenant's OWN configured address
    severity         text,                                -- max severity in the batch
    case_count       integer not null default 1,          -- 1 for a single case, N for a digest
    status           text not null,                       -- sent | failed | blocked | digested
    attempts         integer not null default 0,
    error            text,                                -- non-secret failure reason (no body/PII)
    created_at       timestamptz not null default now(),
    sent_at          timestamptz,
    unique (tenant_id, idempotency_key)
);

create index if not exists email_send_ledger_tenant_time_idx
    on email_send_ledger (tenant_id, created_at desc);

alter table email_send_ledger enable row level security;
alter table email_send_ledger force  row level security;

create policy tenant_isolation_email_send_ledger on email_send_ledger
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

create policy operator_read_email_send_ledger on email_send_ledger
    for select
    using (current_setting('app.is_operator', true) = 'on');
