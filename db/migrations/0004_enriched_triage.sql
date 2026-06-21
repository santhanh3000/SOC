-- 0004_enriched_triage.sql — Phase 2c: richer case content + keep both verdicts.
--
-- entities is the deduped union of the member alerts' entities (pivot data the LLM can ground
-- against and the portal can link from). deterministic_triage keeps the Axis-1 verdict alongside
-- the final (possibly LLM-enriched) one so they can be compared and matched against the IT team's
-- eventual feedback. feedback stores that confirmation (Phase 7 wires the loop).

alter table cases add column if not exists entities jsonb not null default '[]'::jsonb;
alter table cases add column if not exists deterministic_triage jsonb;
alter table cases add column if not exists feedback jsonb;
