-- 0015: Separate the operator-configured AI provider IDENTITY from the ACTIVE provider, so a client
-- can switch AI investigation on/off WITHOUT ever choosing, changing, resetting, or revealing which
-- provider runs (CLAUDE.md §7 data residency). This is the storage half of the residency safeguard.
--
--   ai_provider  — the operator-configured AI identity. The residency SOURCE OF TRUTH. Written ONLY
--                  by the operator provider admin. Preserved when AI is switched off, so switching
--                  it back on restores the SAME provider (never silently defaulting to Claude).
--   provider     — the ACTIVE provider the pipeline uses now: == ai_provider when AI is on, 'none'
--                  when off. A client on/off toggle moves this between {ai_provider, none} and
--                  NOTHING else, so a client can never redirect data to a different destination.
--
-- allowed_destinations stays keyed to ai_provider (operator-set), so the active provider's
-- destination is always within the allowed set — wrong-destination is impossible by construction,
-- not merely unlikely.

alter table tenant_provider_config
    add column if not exists ai_provider text not null default 'none';

-- Backfill: a tenant already on a real provider keeps it as its configured AI identity, so an
-- operator (or, later, a client) turning AI off then on restores that exact provider.
update tenant_provider_config
    set ai_provider = provider
    where provider <> 'none' and ai_provider = 'none';
