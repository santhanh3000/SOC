-- 0010_feedback.sql — Phase 8: capture the IT team's verdict and feed it back, per-tenant.
--
-- The verdict itself lives on the case (cases.feedback, added in 0004). This table records the
-- signal in a queryable, per-tenant form so deterministic scoring can suppress confirmed false
-- positives on future runs. Learning is STRICTLY per-tenant — RLS isolates it and nothing here is
-- ever read across tenants (CLAUDE.md §7). No black-box ML: a signal is just a labelled dedup key.

create table if not exists feedback_signals (
    id               bigint generated always as identity primary key,
    tenant_id        text not null references tenants (id),
    dedup_key        text not null,
    is_true_positive boolean,
    submitted_by     text,
    note             text,
    submitted_at     timestamptz not null default now()
);
create index if not exists feedback_signals_tenant_idx on feedback_signals (tenant_id, dedup_key);

alter table feedback_signals enable row level security;
alter table feedback_signals force  row level security;

create policy tenant_isolation_feedback_signals on feedback_signals
    using (tenant_id = current_setting('app.current_tenant', true))
    with check (tenant_id = current_setting('app.current_tenant', true));

create policy operator_read_feedback_signals on feedback_signals
    for select
    using (current_setting('app.is_operator', true) = 'on');
