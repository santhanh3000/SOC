# Commercial tiers — canonical capability mapping

This is the **single source of truth** for what each commercial tier (Standalone / Core /
Compliance) advertises, and exactly which of those lines is a **built product capability**, a
**service we deliver by hand**, or **deliberately not claimed yet**. The marketing site
(`owlsoc.com` pricing page + Service/Offer structured data) must match this file line-for-line.

> **Important:** the product does **not** enforce commercial tiers in code. The only tier the
> software knows about is the *capability* tier — `ai_assisted` vs `standard` (the per-tenant AI
> toggle, `api/schemas.py` / `portal/lib/types.ts`). Commercial tiers are **packaging + service
> levels we sell and deliver**, not entitlement flags. Every "product" line below maps to a real
> capability that exists today; service lines are promises a solo founder can honour now.

Legend: **[product]** built & shipped · **[service]** delivered by a human · **[not claimed]**
removed from all copy until built.

## Standalone — £495/mo per environment
- AI investigation on every alert **[product]** (AI tier; `core/judgement`, `core/report`)
- Plain-language verdict + calibrated confidence **[product]** (AI tier)
- Evidence-linked timelines **[product]** (`core/report`, source/pivot IDs)
- MITRE ATT&CK mapping **[product]**
- Read-only client portal **[product]** (`portal/`)
- Per-case email alerts — analyst + service-desk variants, with digest batching **[product]**
  (`core/email/` — `compose_case_email`, `compose_digest_email`, severity threshold, rate cap)
- Email support **[service]**

## Core — £1,495/mo per environment (everything in Standalone, plus)
- Multi-environment / multi-tenant **[product]** (operator view + per-tenant RLS)
- Per-environment baseline-deviation signals **[product]** (`core/baseline`)
- Recommended actions with human approval **[product]** (`core/respond`, `portal/components/actions-panel`)
- One-click approvals in product **[product]**
- Full audit trail + undo on every reversible action **[product]** (per-case action trail;
  `record_audit`; undo for reversible actions)
- Priority email support · next-business-day response **[service]**

## Compliance — £2,995/mo per environment (everything in Core, plus)
- Exportable case reports incl. PDF, for SOC 2 / ISO 27001 / GDPR evidence **[product]**
  (`core/report/render` + `portal/app/api/cases/[id]/report-pdf` — client-facing PDF export)
- Monthly executive review, compiled from your cases **[service]** (compiled by hand from the
  real per-case `executive_summary` fields — **not** automated)
- Direct founder access for security & procurement questions **[service]**

## Removed / reworded (do NOT re-add to any surface until true)
- ~~"Slack / Teams alerts + workflows"~~ — only **email** notifications are built; Teams is not
  referenced anywhere in the code and there is no workflow engine. Removed from Core.
- ~~"Audit-evidence packs (SOC 2 / ISO 27001 / GDPR)"~~ — no packaged "evidence pack" feature
  exists. Reworded to the truth: exportable case reports support the customer's own evidence needs.
- ~~"Executive monthly investigation report"~~ (implied automation) → reworded to a hand-compiled
  **service**.
- ~~"Regulatory-grade audit log export"~~ — the system-wide audit log is **operator-only**
  (`api/routes.py`: "config/admin/trigger/audit routes are operator-only"); client-scoped audit
  access was deliberately deferred. Claim removed; the client-facing evidence artefact is the
  case-report PDF export above.
- ~~"Custom log retention up to 7 years"~~ — no retention-configuration feature exists. Removed.
- ~~"Dedicated security architect (quarterly) · 24/7 escalation"~~ → "Direct founder access +
  scheduled review calls" (what a solo founder can truly deliver).

## Recommended follow-up (not built here)
A **tenant-scoped, access-controlled, audited audit-log export** would make a true
"audit log export" Compliance claim. It is **larger than it looks**: the audit log is currently
operator-only, so it requires adding client-scoped audit access (RLS + auth + the data-exposure
review the team deferred for good reason), then an export endpoint + portal UI + tests. Scope it
as its own change; only then add the claim back to this file and the website.
