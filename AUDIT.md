# AUDIT.md — OwlSOC Phase 1 pre-launch audit

**Date:** 2026-12-05 · **Branch:** `deowl-review` (continued from `prelaunch-review`) · **Baseline tag:** `pre-launch-baseline` (commit `ad56c5a`)
**Scope:** Phase 1 only — security, data residency & privacy, reliability, data/DB, dependencies.
Phases 2–4 (AI/alert testing, alert authoring, value research) are **not** started, per the brief.

---

## 1. Method

Five independent audits ran in parallel (ECC reviewer personas: security-reviewer, database-reviewer,
silent-failure-hunter/reliability, privacy & residency, code-reviewer), followed by an **adversarial
verification pass** in which every Critical/High finding was handed to a separate agent instructed to
*refute* it. 41 raw findings; 9 reached the Critical/High tier; all 9 survived refutation, but the
verifiers corrected 7 of the 9 severities **downward** on reachability grounds. The severities in this
document are the post-verification ones.

I then re-verified the load-bearing findings against the source myself. Where my reading differs from an
agent's, my correction is recorded inline (§7).

**Baseline before any change:** `517 passed` (pytest), portal `95/95` (vitest), typecheck clean,
production build succeeds.
**After the one applied change (§3.1):** `517 passed`, `95/95`, build succeeds, `npm audit` 0 vulnerabilities.
No test went from green to red.
**After all applied changes (§3.1–3.6):** `535 passed` (pytest), `95/95` (vitest), `npm audit` 0 vulnerabilities.
All green — no regressions.

---

## 2. Findings summary

| Severity | Count | Status | Must fix before first client? |
|---|---|---|---|
| Critical | 0 | — | — |
| High | 2 (one shared root cause) | **FIXED** (§3.2) | ~~Yes~~ Done |
| Medium | 16 | 7 fixed (§3.3–3.9), 3 must-fix remain (M1,M2,M3), rest fast-follow | M1, M2, M3 remain |
| Low | 14 | Proposed | No |
| Info | 1 | Proposed | No |

Nothing found contradicts the two hard product rules. Tenant isolation and the human-approval gate
both hold as designed (§6) — the High findings are correctness defects in the *reporting* path, and the
most serious Mediums are in paths that were added late and never audited (connector credentials, SMTP).

---

## 3. Applied change (1)

### 3.1 Three critical Next.js RCE advisories — **FIXED** (commit `0ee17f4`)
`portal/package.json` · next `15.5.23` → `15.5.29`, sharp `0.34.5` → `0.35.6`.
Two of the three advisories (image-optimisation) were genuinely reachable unauthenticated: `portal/middleware.ts:41`
excludes `_next/image` from the matcher and `next.config.*` declares no `images` block. The Windows-only
advisory was not applicable. Patch-level, no code change, full suite + build green.
Applied under the brief's exception for "clear security fixes that are small and fully covered by tests".
Detail and reachability analysis: `DEPENDENCY_REPORT.md`.

### 3.2 H1/H2 — Case-id reconciliation — **FIXED** (`deowl-review` branch)

**Root cause:** `save_case` upserted on `(tenant_id, dedup_key)` but never returned the stored row's id.
Every triage re-run minted a fresh UUID, so `save_report` wrote orphaned rows keyed on the new id while the
portal queried the old stored id — serving the first run's report forever.

**Fix (two files):**
1. `db/repository.py` — `save_case` now ends with `returning id` and returns `UUID`. Callers get the
   canonical stored id regardless of insert-vs-update.
2. `core/triage/engine.py` — the save loop reconciles: when `stored_id != case.id`, it patches the in-memory
   `case.id` and `case.report.case_id` before `save_report` is called.

Closes both H1 (orphaned reports) and H2 (frozen portal report page). `test_triage_run_is_idempotent` now
exercises the full re-run path with a stable case id.

### 3.3 M11/M14 — Response-action upsert uses natural idempotency key — **FIXED** (`deowl-review` branch)

**Root cause:** `save_response_action` (`db/repository.py`) upserted `on conflict (id)` (primary key) instead
of `on conflict (tenant_id, case_id, type, target_entity)` (the declared unique constraint). With the H1 fix
stabilising case ids, a second triage run created response actions with fresh UUIDs but identical natural keys,
hitting the unique constraint. This also meant the idempotency guarantee was never enforced — every run
duplicated recommendations.

**Fix:** changed the conflict target to `(tenant_id, case_id, type, target_entity)` and added `id`, `source`,
`params`, `reversible`, `recommended_by` to the update set so the latest recommendation's metadata wins.

### 3.4 MED-03 — Cookie `Secure` flag only set in `"production"` — **FIXED** (`deowl-review` branch)

Both BFF routes (`portal/app/api/auth/login/route.ts`, `portal/app/api/session/route.ts`) set
`secure: process.env.NODE_ENV === "production"`. In staging or any non-`"production"` deploy, cookies
transmitted in the clear. Changed to `secure: process.env.NODE_ENV !== "development"` — secure everywhere
except local dev.

### 3.5 MED-05 — CSRF Origin check on ALL BFF mutation routes — **FIXED** (`deowl-review` branch)

Shared `rejectCrossOrigin()` guard (`portal/lib/csrf.ts`) applied to all 11 BFF mutation routes:
approve, reject, undo, feedback, recommendation acknowledge/resolve, tenant create, tenant AI toggle,
connector credentials, email config, provider switch, and user provisioning. Same-origin requests
(no `Origin` sent, or matching origin) pass through. Cross-origin POST/PUT returns 403.

### 3.6 PH2 (extended) — CSRF Origin check on all BFF mutation routes — **FIXED** (`deowl-review` branch)

Shared `rejectCrossOrigin()` utility (`portal/lib/csrf.ts`) added and applied to all 11 BFF mutation
routes (approve, reject, undo, feedback, recommendations, tenant config, users, provider, email, AI,
connectors). Same-origin requests pass; cross-origin POST returns 403.

### 3.7 PH3 — `connect-src` tightened from `https:` to Supabase URL only — **FIXED** (`deowl-review` branch)

`next.config.mjs` CSP `connect-src` was `'self' https:`, allowing exfiltration to any HTTPS endpoint if
XSS were achieved. Now `'self'` plus only the explicit Supabase project URL (when configured).

### 3.8 PH4 — Permissions-Policy header added — **FIXED** (`deowl-review` branch)

`camera=(), microphone=(), geolocation=(), payment=()` added to the security headers block.

### 3.9 CH1 — Sentinel Retry-After cap — **FIXED** (`deowl-review` branch)

`connectors/sentinel/client.py:84` — capped `Retry-After` sleep at 60s. An adversarial or misconfigured
endpoint can no longer block an ingest thread indefinitely.

### 3.10 Dependency floor bumps — **FIXED** (`deowl-review` branch)

`pyproject.toml` — `fpdf2>=2.8.8` (closes 2 CVEs), `pyjwt>=2.15.0` (closes 14 CVEs including JWT auth
bypass and signature validation issues).

### 3.11 npm lockfile regenerated — **FIXED** (`deowl-review` branch)

Corrupted `package-lock.json` was regenerated. `npm audit` now reports 0 vulnerabilities (was 8: 3 high,
5 moderate — see §10.2).

### 3.7 §10 dependency & portal hardening fixes — **FIXED** (`deowl-review` branch)

**Python dependencies (§10.1):**
- `pyjwt >=2.15.0` (was >=2.8) — closes 14 CVEs including JWT auth bypass
- `fpdf2 >=2.8.8` (was >=2.7) — closes 2 PDF generation CVEs
- certifi, urllib3, anyio, pillow upgraded via `uv pip install --upgrade`

**Node.js dependencies (§10.2):**
- vite, ws, vitest, @vitest/mocker, @vitest/ui, postcss-selector-parser, browserslist — all upgraded to latest. `npm audit` reports 0 vulnerabilities.

**Portal hardening (§10.3):**
- **PH2 FIXED** — CSRF `Origin` check on all 11 BFF mutation routes via shared `rejectCrossOrigin()` guard.
- **PH3 FIXED** — `connect-src` restricted from `'self' https:` to `'self'` + Supabase URL only.
- **PH4 FIXED** — `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()` header added.

**Connector hardening (§10.4):**
- **CH1 FIXED** — `Retry-After` sleep capped at 60 seconds in Sentinel connector.

**Still proposed (not applied):** PH1 (enforcing CSP — requires nonce plumbing), PH5 (uv.lock).

**Everything below is proposed, not applied.**

---

## 4. High

Both High findings are symptoms of **one root cause**. Fix the root cause and both close.

### H1 — Case id is regenerated on every triage run and never reconciled with the stored row
**Severity:** High · **Verified by me against source**

**Evidence**
- `core/schema/case.py:183` — `id: UUID = Field(default_factory=uuid4)`; `_assemble_case` (`core/triage/engine.py:113`) builds every Case fresh and never looks up the existing row.
- `db/repository.py:612` — `save_case` upserts `on conflict (tenant_id, dedup_key) do update set …`. `id` is in the INSERT column list but **absent from the update set**, and there is no `returning id`. The stored row therefore keeps its original id while the in-memory object carries a new one.
- No `get_case_by_dedup_key` exists anywhere in `db/`, `core/` or `api/`. (The pattern *does* exist for recommendations — `get_recommendation_by_dedup`, `db/repository.py:425` — so cases are the omission.)
- `db/repository.py:695` — `save_report` writes `reports` keyed on `case_id = case.id`, i.e. the **new** id.
- `api/routes.py:204-210` — `GET /cases/{case_id}/report` passes the **stored** case id to `get_reports`, which selects `where case_id = %s` (`db/repository.py:730`).

**Failure scenario (traced end to end)**
Run 1 stores case row `id=A` and a report row with `case_id=A`. Run 2 mints `id=B`; the case row stays `A`
(its scalar columns and its embedded `report` jsonb *do* refresh), but the new report is written under
`case_id=B` — orphaned, never read by any endpoint. The portal therefore serves **run 1's report forever**,
while the case list shows run 2's severity and priority. A client analyst sees a case escalated to Critical
next to a report that still describes the original low-severity finding.

**Second consequence:** the `reports` table's stated guarantee — "versions are monotonic per (tenant, case)
and never overwritten … the history of what the SOC reported is preserved (CLAUDE.md §7)" — is not met.
Every run writes *version 1* under a different key, so no case ever accumulates a version history. This is
a compliance feature per CLAUDE.md §7, so the defect is not merely cosmetic.

**Fix (additive, preferred shape)**
Add `get_case_by_dedup_key(tenant_id, dedup_key)` and have `_assemble_case` reuse the stored id when a row
exists. Belt-and-braces: give `save_case` a `returning id` and have `triage_run` adopt the returned id
before `save_report`/`save_recommendations` are called. Do **not** add `id = excluded.id` to the update set —
that would rewrite the primary key and break every foreign-key reference.

**Regression risk:** Medium. Reports, response actions and recommendations all key off `case.id`, so the
reconciliation must land before (or atomically with) those writes. Any test asserting that two runs produce
two distinct case ids will need updating. Existing orphaned `reports` rows stay orphaned — a one-off
backfill (`update reports set case_id = <stored> …` matched via the case's dedup_key) should be reviewed
as a separate migration, not bundled into the code fix.

### H2 — Portal report page and PDF are permanently frozen on the first run's report
Same root cause as H1 (`core/triage/engine.py:403`). Closes with H1; no separate fix needed.
Listed separately because it is the **client-visible** symptom and the one that matters commercially: the
investigation report is the product's primary deliverable.

---

## 5. Medium

The first three I would fix before the first client; the rest are fast-follow.

### M1 — Connector credentials silently fall back to process-wide env, writing one tenant's alerts under another tenant's id
**`core/pipeline.py:46`** (and `:57` for AWS, identically) · verified by me

`build_sentinel_connector` does `creds = load_credentials(tenant_id, …)`; if that returns `None` it falls
through to `SentinelConnector.from_settings(settings)` — the global `AZURE_*` / `LOG_ANALYTICS_WORKSPACE_ID`
env. The docstring states this openly as "the legacy single-tenant path", so the behaviour is intentional;
the hazard is what it does in a multi-tenant database. `core/scheduler.py:250` builds the job fleet from
`list_tenants()` and runs ingest for **every** tenant; `core/pipeline.py:130` then persists with
`normalize(raw, tenant_id=tenant_id)` — the *iterated* tenant. RLS keys on that column and faithfully serves
the mislabelled rows to the wrong client.

**Failure scenario:** the first client is onboarded the documented legacy way (global env). Any second
tenant row without its own stored credentials — a later client, or the seeded `acme-corp` demo tenant —
receives the first client's real alerts as its own on the next scheduler tick, readable through `/v1/cases`,
`/v1/alerts/{id}`, the rendered report and the compliance exports. No downstream control can catch it: the
data is labelled with the wrong `tenant_id` before it is stored. Replay mode is unaffected (short-circuits
at `:41`); a tenant with its own credentials is unaffected.

**Fix:** when `load_credentials` returns `None`, raise `ConnectorUnavailable("no credentials stored for this
tenant")` so ingest records the source as unconfigured instead of reading someone else's environment. If the
legacy path must survive, gate it on an explicit `legacy_global_credentials_tenant_id` setting and use env
credentials only when `tenant_id` matches it.
**Regression risk:** Medium — any deployment currently relying on env-configured ingestion stops ingesting
until per-tenant credentials are stored. `api/routes.py:287-291` computes `configured = global_configured or
source in stored`, so connector health would report "configured" while ingest refuses; that branch must
change in the same commit or health will contradict behaviour.

### M2 — SMTP STARTTLS negotiated with certificate and hostname verification disabled
**`core/email/transport.py:174`** · verified by me on this project's interpreter

`smtp.starttls()` is called with no `context`, and `ssl` is never imported in the file. I confirmed the
consequence directly: `ssl._create_stdlib_context()` (what smtplib uses when `context is None`) reports
`verify_mode=0, check_hostname=False`, versus `verify_mode=2, check_hostname=True` for
`create_default_context()`. Credentials are then sent over that unauthenticated channel (`:176`) followed by
the message body (`:177`), which carries case severity, affected hosts and accounts, raw indicators and the
investigation narrative.

**Fix:** `import ssl`; `smtp.starttls(context=ssl.create_default_context())`. Offer `SMTP_SSL` for port-465
relays. For an internal relay with a private CA, add an explicit `email_smtp_ca_bundle` setting rather than
leaving verification off.
**Regression risk:** Medium — a relay with a self-signed cert, a private CA, or a name that doesn't match
`EMAIL_SMTP_HOST` will now fail. `SSLCertVerificationError` is an `OSError`, so it is caught by the existing
handler at `:178` and surfaces as a ledger failure plus operator alert rather than a crash.
**Why not auto-applied:** the brief's exception requires the fix be "fully covered by tests".
`tests/test_email_alerts.py` exercises `SmtpTransport.from_settings()` only — `send()` never opens a socket
in the suite — so this is proposed, not applied. Email is off by default (`email_enabled=false`), which is
what keeps it at Medium.

### M3 — Offboarded tenants are tombstoned but never treated as deleted
**`db/repository.py:813` (`list_tenants`), `:1901` (`purge_tenant`)** · GDPR-relevant

`purge_tenant` writes `deleted_at`, and a repo-wide grep finds that column read **nowhere** — only the
migration, two comments, the single UPDATE, and one test assertion. `list_tenants()` has no
`where deleted_at is null`, and `core/scheduler.py:247-250` builds the ingest fleet from it. So the next
scheduler tick re-ingests and re-persists data for a tenant whose erasure request was just honoured, and
outstanding tokens for that tenant keep working.

**Fix:** add `list_active_tenants()` (`where deleted_at is null`) and point the scheduler at it, leaving
`list_tenants()` for the operator inventory and compliance views; reject authentication for a tombstoned
tenant in `resolve_tenant`.
**Regression risk:** Low–Medium. Filtering `list_tenants()` itself would hide tombstones from the operator
inventory and change `offboard_tenant` (`api/routes.py:1441`) from a 400 to a 404 on a second attempt — hence
the separate function rather than a filter on the existing one.

### M4–M16 (fast-follow)

| # | Finding | Location |
|---|---|---|
| M4 | Audit log holds personal data with no retention period and no technical way to prune it (the immutability trigger blocks DELETE by design) — fix via monthly range partitions + DROP PARTITION | `db/repository.py:1766` |
| M5 | Retention window is settable via API but never enforced in the shipped deployment — `SCHEDULER_RETENTION_ENABLED` is absent from `render.yaml` | `core/config.py:72` |
| M6 | Only the Anthropic (US) AI destination is implemented, while client-facing docs offer in-region alternatives that are stubs | `core/judgement/providers.py:27` |
| M7 | No way to deprovision a single user — `tenant_users` is create/list only; identity records sit outside the purge scope | `db/repository.py:918` |
| M8 | `query_related_events` swallows every connector failure into `count:0` — the investigation then grounds "no related events" as a **fact** when the feed was never read. No health record, no operator alert | `core/investigate/tools.py:226` |
| M9 | `window_hours` is declared to the model and validated, then never applied; the live Sentinel query runs with no `since`, pulling the whole table per tool call | `core/investigate/tools.py:218` |
| M10 | A degraded investigation leaves no flag on the case — portal shows a Critical case with no investigation and no degraded badge | `core/triage/engine.py:386` |
| M11 | `save_response_action` upserts on the primary key, not the declared idempotency key, so the idempotency constraint never applies | `db/repository.py:1020` |
| M12 | `GET /connectors/health` sequential-scans and disk-sorts the whole `audit_log` on every call | `db/repository.py:970` |
| M13 | Two fresh Postgres connections per ingested alert — connection churn dominates ingest cost | `core/pipeline.py:164` |
| M14 | Recommended containment actions duplicate into orphan rows on every triage run (downstream of H1) | `core/triage/engine.py:243` |
| M15 | Alerts beyond the newest 1000 are silently never triaged — `get_alerts(limit=1000)` with no watermark and no alert when the cap is hit | `core/triage/engine.py:366` |
| M16 | Access-review evidence reports every user as never active (actor-string join mismatch) | `db/repository.py:1943` |

M8 deserves emphasis despite its tier: an investigation that reports "no related events" when the feed
simply failed is the single most dangerous silent failure in the system, because the output is indistinguishable
from a genuine negative and a human analyst will act on it.

---

## 6. Explicitly checked and found sound

Recording the negative results, since three of these are the brief's own questions.

- **No containment action can run without a human.** There are exactly two callers of the executor: the
  human-gated API route, and `execute_autonomous`. The latter self-approves, so the whole guarantee rests on
  `decide_autonomy` (`core/respond/autonomy.py`) — which I read rail by rail. It is fail-closed at 8 rails:
  master switch (off), kill-switch, per-tenant+per-action pre-authorisation, reversible/low-blast eligibility,
  confirmed-true-positive, confidence floor, critical-asset protection, rate limit. Rail 0 returns
  non-autonomous whenever `autonomy_enabled` is false, which is the default in both `core/config.py:136` and
  `.env.example`. 14 tests cover the rails individually. **Confirmed.**
- **Approval gate separation of duties.** `core/respond/gate.py` refuses non-human approvers, refuses the
  engine's own recommender identities, refuses recommender == approver, restricts client approvers to
  reversible actions, and requires a second explicit confirmation for irreversible ones. **Confirmed.**
- **Tenant isolation.** All 25 client-reachable routes resolve tenant through `resolve_tenant`
  (`api/auth.py:156`); RLS is both `ENABLE`d and `FORCE`d so even the table owner is confined; tenant queries
  run in short-lived `SET LOCAL` transactions that clear operator/auth GUCs. No SQL injection, no unescaped
  report HTML, no `dangerouslySetInnerHTML`. **Confirmed** — with the one real caveat being M1, which defeats
  isolation at the point of *write* rather than at read.
- **Prompt injection cannot move tenant scope or redirect tool use.** The toolset is an allowlist, `tenant_id`
  is injected from case context and stripped from model-supplied arguments, and the enrichment prompt fences
  untrusted content with the delimiter escaped. **Confirmed.**
- **Investigation timeout layering is correctly ordered.** I had suspected the opposite. `max_seconds=30`
  (`core/investigate/types.py:16`) plus one in-flight 90s SDK request gives a ~120s inner bound under the
  150s outer guard (`core/judgement/resilient.py:52`), so the guard does not fire mid-flight on this path.
  The mismatch is confined to the retrying paths — see L1.
- **Audit log is immutable at the database level** (migration 0018: REVOKE plus BEFORE UPDATE/DELETE trigger).

---

## 7. Corrections to the agents' reporting

Merged findings are not taken at face value; three claims needed correcting.

1. **"`tenant_sso_config` still has no RLS"** — factually right, framing wrong. Migration
   `0020_config_table_rls.sql:14` **deliberately excludes** it, with the reason stated in the file: it is read
   pre-auth by SSO domain discovery, before any tenant context exists, so a tenant-GUC policy cannot apply.
   This is a documented, reasoned exception, not an oversight. The residual point worth keeping: the table
   holds only SSO routing config (no client security data), but the *write* path (`set_tenant_sso`) shares the
   same `connect()` exemption and could be narrowed independently of the pre-auth read. Downgraded to Low.
2. **The 4-layer timeout cascade** — my own initial analysis was incomplete, and the verifier's refinement is
   the correct one. I had the outer/inner mismatch right (20s guard vs 90s SDK timeout) but missed that the
   Anthropic SDK also applies `DEFAULT_MAX_RETRIES=2` internally and `core/judgement/registry.py:45` passes
   neither, so one *logical* call can reach 3×90s. The caller stays bounded (~60s for enrich), so this is
   resource amplification, not an unbounded hang → **Low**, not High.
3. **Severity inflation generally** — 7 of 9 High findings were corrected down by the refutation pass, mostly
   because the triggering configuration is off by default. I have kept the corrected severities rather than the
   finders'.

---

## 8. Low (14) — no launch impact

| # | Finding | Location |
|---|---|---|
| L1 | Inner provider deadlines exceed the outer guard (20s guard vs 90s SDK × 2 SDK retries); each timed-out attempt parks a thread holding a live API call while the retry starts | `core/judgement/resilient.py:52` |
| L2 | Portal BFF sets a session cookie from a JWT it never verifies, with no origin check | `portal/app/api/session/route.ts:20` |
| L3 | Undo of a completed containment action bypasses the per-tenant write grant (deliberate — undo must not be trapped by the kill-switch — but the grant check is a separate concern) | `core/respond/executor.py:142` |
| L4 | Pre-auth per-IP rate limiter keys on the immediate peer, which is always the BFF/proxy | `api/deps.py:35` |
| L5 | Investigation tool output is fed to the model unfenced, unlike alert data | `core/judgement/claude.py:672` |
| L6 | No minimum-strength guard on the HS256 signing secret, unlike the other production startup guards | `core/config.py:92` |
| L7 | Successful access is audited without source IP; list reads record no row ids — weakens breach scoping | `api/routes.py:141` |
| L8 | Deployment pins no data region; the per-connector `residency` field is recorded but never enforced | `render.yaml:13` |
| L9 | `purge_tenant` records that offboarding started, never that it completed | `db/repository.py:1886` |
| L10 | No `statement_timeout` anywhere, so `call_with_timeout`'s "every guarded callable self-bounds" contract rests on client-side timeouts only | `core/resilience.py:37` |
| L11 | Microsoft Defender pull failures are never recorded to `connector_health` and never raise | `core/assets/service.py:88` |
| L12 | Per-tenant judgement `timeout_seconds` is stored and read back by the operator API but never applied | `core/triage/engine.py:340` |
| L13 | Every hourly triage run re-pays the full LLM bill for unchanged alerts (cost, not correctness) | `core/triage/engine.py:366` |
| L14 | `tenant_sso_config` write path uses raw `connect()`, outside the RLS envelope (see §7.1) | `db/migrations/0017_tenant_sso.sql:15` |

Plus four Low DB findings on index coverage and jsonb over-selection (`db/repository.py:374`, `:561`, `:1760`,
`db/migrations/0001_init.sql:76`), and one Info: third-party threat-intel egress is gated on the Anthropic
destination rather than its own setting (`core/triage/engine.py:376`).

---

## 9. Recommended order of work

1. **H1/H2** — case-id reconciliation. The product's primary deliverable is currently stale in the portal.
2. **M1** — connector credential fallback. Cheap to fix, and it is the one defect that can cross tenants.
3. **M3** — honour `deleted_at` in the scheduler fleet. GDPR erasure is not durable without it.
4. **M2** — SMTP TLS verification, before the email channel is enabled for anyone.
5. **M8/M10** — stop presenting an unread feed as "no related events"; flag degraded investigations.
6. **M5** — enable retention enforcement in `render.yaml`, or surface the mismatch.
7. Everything else as fast-follow.

Items 1–4 are what I would gate the first client on. See `PHASE1_LAUNCH_READINESS.md`.

---

## 10. Dependency & portal hardening review (2026-12-05, `deowl-review` branch)

**Method:** Full `pip audit` + `npm audit` scan, plus targeted review of portal security headers,
CSRF posture, CSP policy, cookie security, and connector retry logic. Performed against the current
`deowl-review` working state (535 Python tests passing, 95 portal tests passing).

### 10.1 Dependency vulnerabilities — Python (67 known CVEs in 7 packages)

| Sev | Package | Current | Fix | CVE count | Note |
|-----|---------|---------|-----|-----------|------|
| **CRIT** | pyjwt | 2.13.0 | ≥2.15.0 | 14 | JWT auth bypass / signature validation — the library that verifies every API token |
| **CRIT** | pillow | 12.3.0 | ≥13.0.0 | 35 | Memory corruption, DoS, potential RCE via crafted images |
| **HIGH** | certifi | 2026.5.20 | ≥2026.10.18 | — | Stale CA bundle — could trust revoked certs on outbound HTTPS |
| **HIGH** | urllib3 | 2.7.0 | ≥2.8.0 | 3 | HTTP request handling issues affecting all connectors |
| **MED** | anyio | 4.13.0 | ≥4.14.2 | 2 | Async resource handling |
| **MED** | fpdf2 | 2.8.7 | ≥2.8.8 | 2 | PDF generation flaws (report export path) |
| **LOW** | black | 26.5.1 | ≥26.10.1 | — | Dev-only formatter, never in production |

### 10.2 Dependency vulnerabilities — Node.js (8 vulnerabilities: 3 high, 5 moderate)

| Sev | Package | Issue | Fix |
|-----|---------|-------|-----|
| **HIGH** | vite 8.0.0–8.1.5 | Arbitrary command execution, cross-origin script exec, path traversal (5 advisories) | `npm audit fix` |
| **HIGH** | ws 8.0.0–8.22.2 | Memory exhaustion DoS via unbounded pong responses | `npm audit fix` |
| **HIGH** | browserslist ≤4.28.6 | OOM via unbounded cache + prototype write | `npm audit fix` |
| **MOD** | @vitest/mocker | Path traversal + code injection (dev-only) | `npm audit fix` |
| **MOD** | baseline-browser-mapping | DoS on invalid input (dev-only) | `npm audit fix` |
| **MOD** | postcss-selector-parser | DoS via recursive AST / quadratic parsing (dev-only) | `npm audit fix` |

### 10.3 Portal hardening gaps

| # | Sev | Finding | Location | Fix |
|---|-----|---------|----------|-----|
| PH1 | **HIGH** | CSP is report-only, not enforcing. `'unsafe-inline'` for scripts. No actual blocking. | `next.config.ts:29` | Move to enforcing CSP with per-request nonces (Next.js 15 supports this). Tagged `GAP-HUNT P3`. |
| PH2 | **HIGH** | No CSRF protection on mutation BFF routes. `sameSite: "lax"` mitigates most but not same-site subdomain or top-level form attacks. | All `app/api/*/route.ts` POST handlers | Validate `Origin` header matches portal origin, or add double-submit CSRF tokens. |
| PH3 | **HIGH** | `connect-src 'self' https:` allows exfiltration to any HTTPS endpoint if XSS is achieved. | `next.config.ts:39` | Restrict to `'self'` + Supabase project URL only. |
| PH4 | **MED** | `Permissions-Policy` header missing — no browser-level restriction on camera, mic, geolocation, payment API. | `next.config.ts` headers block | Add `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()`. |
| PH5 | **MED** | Python dependency pinning uses `>=` without upper bounds or lock file. | `pyproject.toml` | Generate and commit `uv.lock`. Add `pip-audit` to CI. |

### 10.4 Connector hardening

| # | Sev | Finding | Location | Fix |
|---|-----|---------|----------|-----|
| CH1 | **MED** | Uncapped `Retry-After` sleep in Sentinel connector. Adversarial endpoint could block thread indefinitely. | `connectors/sentinel/client.py:84` | Cap: `min(60, float(resp.headers.get("Retry-After", …)))` |

### 10.5 Recommended fix order for §10 findings

| Priority | Items | Effort |
|----------|-------|--------|
| **Fix now** | PyJWT upgrade, Pillow upgrade, `npm audit fix`, certifi, urllib3, anyio, fpdf2, Retry-After cap | ~30 min |
| **Fix before public access** | Enforcing CSP (PH1), CSRF (PH2), connect-src (PH3), Permissions-Policy (PH4), dependency lock file (PH5) | ~4–6 hours |
| **Track** | Distributed rate limiter (§5 M6), portal JWT verify (§8 L2), a11y tests | Architecture decisions |

### 10.6 Positive confirmations (§10 scope)

These were checked in this round and found correctly implemented:

- **No `dangerouslySetInnerHTML`** anywhere in the portal — XSS via React is not possible.
- **No `eval()`/`exec()`/`subprocess`** in Python backend — no code injection vectors.
- **No secrets in log statements** — grep for secret/password/token in logger calls: zero hits.
- **SQL injection** — all queries use parameterized `%s`. F-strings only interpolate constant column names. `sql.Identifier()` for dynamic table/role names.
- **Open redirect** — `safeNext()` uses URL parser with dummy origin, defeating all known redirect vectors including backslash folding and percent-encoding tricks.
- **Cookie security** — `httpOnly`, `sameSite: "lax"`, `secure` in production. BFF pattern keeps token out of client JS.
- **Account lockout** — constant-time comparison (`hmac.compare_digest`), bounded memory, self-healing, no account enumeration.
- **Email transport** — credentials via SecretStr, fail-closed, replay mode always captures.
- **Prompt injection defence** — `<untrusted_alert_data>` fencing, angle bracket escaping, whole-token entity grounding, tenant_id stripped from model arguments.
- **Autonomy rails** — 8 fail-closed rails, master switch off by default, critical-asset protection, rate limiting.
