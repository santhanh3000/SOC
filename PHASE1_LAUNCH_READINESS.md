# Phase 1 launch-readiness checklist

**Date:** 2026-12-05 · Branch `prelaunch-review` · Baseline `pre-launch-baseline` (`ad56c5a`)
Companions: `AUDIT.md` (findings), `REGIONAL_READINESS.md` (regions), `DEPENDENCY_REPORT.md` (dependencies).

> Named `PHASE1_LAUNCH_READINESS.md` rather than `LAUNCH_CHECKLIST.md` because the latter already exists in
> the baseline and is untouched by this review.

---

## Test results — before and after

| Suite | Baseline (`ad56c5a`) | After the applied change | Verdict |
|---|---|---|---|
| `pytest` (engine/API/DB) | 517 passed | **517 passed** | No change |
| Portal `vitest` | 95/95 | **95/95** | No change |
| `tsc` typecheck | clean | clean | No change |
| Portal production build | succeeds | succeeds | No change |
| `npm audit` (prod) | 3 critical | **0 vulnerabilities** | Improved |
| `pip-audit` | no actionable advisories with prerequisites met | unchanged | — |

No test went from passing to failing. One change was applied (the Next.js patch); the suite was re-run after it.

**AI eval results: not produced.** The AI/alert evaluation is Phase 2, which the brief defers until this audit
is reviewed. `EVAL_REPORT.md` and `LLM_EVAL_REPORT.md` in the repo are pre-existing and were not re-run.

---

## Must fix before the first client

| # | Item | Why it gates launch | Ref |
|---|---|---|---|
| 1 | **Case-id reconciliation** — reuse the stored case id instead of minting a new one per run | The portal serves the *first* run's report forever while the case list shows current severity. The investigation report is the product's primary deliverable, and it is stale by the second triage run. Also breaks the per-case report version history that CLAUDE.md §7 treats as a compliance feature. | `AUDIT.md` H1/H2 |
| 2 | **Pin the hosting region** in `render.yaml` + Supabase, and confirm what the live deployment is actually on | Render cannot change a service's region after creation — fixing this later means recreating services and migrating live client security data. There is also **no UK region**, so any UK-residency claim is currently false. | `REGIONAL_READINESS.md` §2 |
| 3 | **Remove the connector credential fallback to global env** | The one defect that can cross tenants: a second tenant without its own credentials ingests the first client's alerts *labelled as its own*. RLS then faithfully serves them to the wrong client. | `AUDIT.md` M1 |
| 4 | **Restrict `known_providers()` to Anthropic** and correct the two client-facing docs | Prevents an untrue statement in a client security review: the in-region AI options are stubs that silently degrade to the deterministic tier while the client is billed for AI. | `REGIONAL_READINESS.md` §3 |
| 5 | **Honour `deleted_at`** in the scheduler fleet; reject auth for tombstoned tenants | GDPR erasure is not durable — the next scheduler tick recreates data for a tenant that asked to be deleted. | `AUDIT.md` M3 |

Items 1, 3 and 5 are code fixes of modest size. Item 2 is a decision plus a deploy. Item 4 is an allowlist
narrowing plus a docs correction.

## Fix before enabling the relevant feature

| # | Item | Gate it belongs to | Ref |
|---|---|---|---|
| 6 | SMTP STARTTLS certificate + hostname verification | Before the email channel is enabled for anyone. Off by default today (`email_enabled=false`), which is what keeps it off the must-fix list. | `AUDIT.md` M2 |
| 7 | Retention enforcement enabled in the blueprint, **or** the API reporting `enforcement_enabled: false` | Before any contractual retention term is agreed. Currently a client can be told "deleted after 90 days" and retained indefinitely. | `AUDIT.md` M5 |
| 8 | Threat-intel egress given its own destination gate | Before any TI client is wired. Latent today. | `AUDIT.md` Info |
| 9 | Audit-log retention made technically possible (monthly partitions + DROP PARTITION) | Before a storage-limitation commitment. The 0018 immutability trigger blocks per-row DELETE for every role by design. | `AUDIT.md` M4 |

## Strongly recommended, not blocking

| # | Item | Ref |
|---|---|---|
| 10 | Stop presenting an unread connector feed as "no related events" — return `sources_unavailable` and push an entry into `unresolved_questions` | `AUDIT.md` M8 |
| 11 | Flag a degraded investigation on the case so the portal can show "investigation unavailable" instead of a bare Critical case | M10 |
| 12 | Apply `window_hours` to the events query (currently validated then ignored; the live Sentinel query runs with no `since`) | M9 |
| 13 | Fix the `save_response_action` conflict target so the idempotency key actually applies | M11 |
| 14 | Page the triage input / add an untriaged watermark — alerts beyond the newest 1000 are silently never triaged | M15 |
| 15 | Node 20 base image → Node 24 (`portal/Dockerfile:7,19`) — Node 20 is EOL as of 30 Apr 2026 | `DEPENDENCY_REPORT.md` |
| 16 | Add the partial index for the connector-health aggregate; batch the per-alert audit writes | M12, M13 |
| 17 | Fix the access-review actor join (currently reports every user as never active) | M16 |
| 18 | Add single-user deprovisioning | M7 |
| 19 | Source IP on access audit rows; row ids on list reads | L7 |
| 20 | PyJWT 2.10.1 → 2.15.1 (advisory prerequisites currently unmet; hygiene) | `DEPENDENCY_REPORT.md` |

## Verified sound — no action needed

- No containment action can execute without a named human. Two executor callers only; the autonomous path is
  fail-closed at 8 rails behind a master switch that is off in both `core/config.py` and `.env.example`.
- Approval gate enforces separation of duties (recommender ≠ approver, no AI approver, second confirmation
  for irreversible actions).
- Tenant isolation: all 25 client-reachable routes resolve tenant centrally; RLS enabled **and** forced;
  short-lived `SET LOCAL` transactions clear operator GUCs. No SQLi, no unescaped report HTML.
- Prompt injection cannot move tenant scope or redirect tool use: allowlisted toolset, `tenant_id` injected
  from case context and stripped from model arguments, untrusted content fenced with the delimiter escaped.
- Investigation timeout layering is correctly ordered (120s inner bound under a 150s outer guard).
- Audit log is immutable at the database level (REVOKE + BEFORE UPDATE/DELETE trigger).
- 0 known-vulnerable production dependencies after the applied patch.

## Deliberately out of scope in this pass

Phases 2–4 per the brief: AI/alert testing with sample alerts, multi-language/timezone/date-format handling,
`ai-regression-testing` cases, learning-phase documentation (Phase 2); alert authoring, Sigma, MITRE mapping,
non-UK connectors (Phase 3); framework/value research — NIST CSF 2.0, ISO 27001, SOC 2, CIS, Cyber Essentials,
NIS2, Essential Eight (Phase 4). None started.

---

## Rollback

`git reset --hard pre-launch-baseline` returns the working tree to the pre-review state. Every change in this
review is a separate commit on `prelaunch-review`; nothing was pushed, nothing was deployed, no migration was
run, and no Supabase schema was touched.
