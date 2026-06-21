# PRELAUNCH_REVIEW.md — DeOwl full adversarial pre-launch review

Date: 2026-06-02 · Method: 8 distinct adversarial role passes (read-only, file+line-verified) +
objective tooling + a separate adjudication pass. Every claim below is backed by a file+line or a
runnable command; unverifiable claims are marked `UNVERIFIED`; items that need the human's paid key
or a live environment are marked **HUMAN-MUST-RUN** and were **not** run or simulated.

---

## 1. Executive summary

**Overall readiness: NOT launch-ready for a first paying client — but the gap is operational +
one dependency upgrade + one paid-eval, not a broken core.** The security core is genuinely strong:
tenant isolation (RLS on all 10 tenant tables incl. the new asset/recommendation surfaces), the
human approval gate, "AI can never approve", autonomy-off-and-fail-closed, residency/egress, and
injection separation are all real and well-tested. No cross-tenant read/write, no SQLi/SSRF/path
traversal, no hardcoded secrets, no secret-in-log/prompt leak were found.

The blockers are: **(1) a known-vulnerable Next.js**, **(2) DeOwl is effectively single-tenant at
ingestion** (no per-tenant connector credential store, no onboarding path), **(3) nothing runs on a
schedule and there is no self-health observability / DB-outage resilience**, and **(4) verdict
quality / calibration / cost is unprovable without the human's paid LLM eval.**

### Counts (adjudicated)
| Severity | Security | Gaps (missing) | Total |
| --- | --- | --- | --- |
| Critical | 1 (Next.js) | 2 (per-tenant connectors, onboarding) | 3 |
| High | 1 (grounding bypass) | 1 (no scheduler) | 2 |
| Medium | 1 (delimiter breakout) + 2 ✅fixed | 3 (observability, DB outage, connector outage) | 6 |
| Low | ~7 | ~6 | ~13 |
| Info | ~4 | — | ~4 |

**Fixed in this pass (low-risk clear wins, all verified):** 4 backend/test hardening fixes + 1
portal auth fix + 8 UI/accessibility wins (details in §3, §5). Suite after fixes: **313 Python +
69 portal tests green; black/ruff/tsc clean; pip-audit clean.**

### Top must-fix before first client
1. **DEP-01 — upgrade Next.js** (1 critical + 1 high CVE incl. HTTP request smuggling & SSRF). Breaking; needs a re-test pass. *Proposed, not auto-applied.*
2. **INJ-F2 — tighten the LLM grounding gate** (a fabricated verdict can pass it via a substring match on the ever-present source name). Affects paid-tier verdict trust. *Proposed with a ready diff.*
3. **G-01 / G-02 — per-tenant connector credentials + a tenant-onboarding path.** Without these DeOwl cannot connect a second real client without code/SQL.
4. **HUMAN-MUST-RUN — the paid LLM eval ladder** (verdict quality/calibration/cost) and a **live walkthrough**. Launch readiness is not confirmable until these run.

### Biggest missing pieces
Per-tenant connector credential store (G-01), tenant onboarding (G-02), a scheduler (G-03),
self-health observability (G-06: `log_level` is dead, `/health` is shallow, no metrics), and
DB/connector-outage resilience (G-07/G-08) — the LLM provider got a full resilience layer; the DB
and connectors did not.

### Top UI improvements (implemented this pass)
Route-level loading skeleton (every screen was a blank page while fetching), removed internal "Axis
2" jargon, human-readable provider names, accessibility on the exposure/skip-link/login-status
surfaces, and the **client_approver** role now works in the portal at all (was fully locked out).

---

## 2. Security findings

Legend: ✅ FIXED this pass · 🔵 PROPOSED (security-/behaviour-sensitive — diff/plan, human approves).
Roles: INJ = Injection Adversary, TI = Tenant-Isolation Breaker, AZ = AuthN/AuthZ Breaker,
SEC = Secrets/Egress, ACT = Action/Autonomy Safety, BND = Boundary Fuzzer, DEP = Dependency.

### CRITICAL

**DEP-01 · Next.js 14.2.35 ships 7 known vulnerabilities (1 critical, 1 high) · 🔵 PROPOSE**
- Proof: `cd portal && npm audit` → "7 vulnerabilities (5 moderate, 1 high, 1 critical)"; advisories incl. **HTTP request smuggling in rewrites** (GHSA-ggv3-7p47-pfv8), **SSRF via WebSocket upgrades** (GHSA-c4j6-fc7j-m34r), cache-poisoning (×3), App-Router XSS (GHSA-ffhc-5mcf-pf4q), DoS (×3); plus `postcss <8.5.10` (moderate). `npm audit fix --force` selects `next@16.2.7` (breaking).
- Impact: this is a security product; shipping a request-smuggling/SSRF-vulnerable edge is unacceptable for a first client even though the portal is a thin read-mostly consumer.
- Remediation (do NOT `--force` blindly): pin to the latest patched Next in a supported line, run `npm install`, then `npm run typecheck && npm test && npm run build` and a manual click-through; only then commit. Re-run `npm audit` to confirm 0 high/critical. This is the prior `F-02` finding recurring as the pinned version aged — add `npm audit` to CI to catch the next drift.

### HIGH

**INJ-F2 · Grounding gate is satisfied by a substring match on low-entropy tokens · 🔵 PROPOSE**
- File:line: `core/judgement/claude.py:495` (`any(fact in evidence.lower() for fact in citable)`), citable set includes the bare `source` at `:380`; the definitive-verdict gate that depends on it at `:396-397`. Same substring pattern in `core/investigate/engine.py:259`.
- Proof (runnable, reproduced by the role): a fabricated claim whose `evidence` is just `"per azure_sentinel correlation"` passes `_grounded_citations` because `azure_sentinel` (the source name) is present in *every* case's citable set →
  `python -c "from core.judgement.claude import _citable_facts,_grounded_citations; ..."` returns `True`.
- Impact: the grounding check is the backstop that stops a *definitive* `is_true_positive` verdict resting on nothing real (CLAUDE.md §10). A hallucinating or prompt-injected model can emit a confident, false verdict with citations that look grounded. (Bounded: the resilient layer still degrades malformed output to deterministic, and this only affects the paid LLM tier.)
- Remediation (ready): require the cited evidence to contain a citable fact as a **whole token** (word-boundary), and **exclude the bare `source` name** from `_citable_facts` (require it paired with a `source_alert_id`). Add negative tests: (a) evidence == source name is rejected; (b) substring-only overlap is rejected. Estimated < 20 LOC + 2 tests. *Not auto-applied — it changes the grounding security control.*

**G-01 · No per-tenant connector credential store — ingestion is architecturally single-tenant · 🔵 PROPOSE (roadmap)**
- File:line: `core/pipeline.py:90,102` call `SentinelConnector.from_settings()` / `AwsSecurityHubConnector.from_settings()` with **no tenant**; `core/config.py:39-42,84-86` hold one global `azure_*`/`aws_*`; `db/migrations/0001_init.sql:15-19` `tenants` has no connector-config columns; `grep connector_cred|encrypt.*token` → nothing.
- Impact: DeOwl cannot connect a *second* real client's Sentinel/AWS without code/env changes. Multi-tenant **isolation** is real (RLS), but multi-tenant **ingestion** is not built. CLAUDE.md §4 ("per-tenant config moves to a config store in Phase 5") and §7 ("client tokens stored encrypted at rest") describe it; neither shipped.
- Remediation: a `connector_configs` table (per-tenant, secrets encrypted at rest), thread `tenant_id` into `from_settings`/`ingest_*`. A phase of its own; the top onboarding blocker.

**G-02 · No tenant-onboarding path (script/SQL only) · 🔵 PROPOSE**
- File:line: the only tenant creation is `scripts/seed_demo.py:110-120` (raw `INSERT into tenants`); `grep "@router.(post|put)"` of `api/routes.py` shows no `POST /tenants`.
- Impact: onboarding a client requires running a script or hand-writing SQL as a DB superuser.
- Remediation: operator-only `POST /v1/tenants` (+ connector enrolment) with audit; small-medium once G-01 exists.

### MEDIUM

**INJ-F1 · Untrusted content can forge the closing `</untrusted_*>` delimiter · 🔵 PROPOSE**
- File:line: `core/judgement/claude.py:251-252, 272-273, 310-311` and `core/investigate/engine.py:143` — `json.dumps` does not escape `<` `>` `/`, so hostile alert/asset text containing the literal closing tag injects a second delimiter.
- Proof: `_build_untrusted_block(case_with_hostile_title).count("</untrusted_alert_data>") == 2`.
- Impact: weakens (does not break) the "everything in the tags is DATA" containment control. Downstream parsers still prevent fact substitution (INJ-SOLID), so Medium not High.
- Remediation: escape `<`/`>` in the serialized block (`json.dumps(...).replace("<","\\u003c").replace(">","\\u003e")`) or use a per-call nonce delimiter; add a test asserting the closing-tag count is exactly 1 for hostile input.

**AUTHZ-01 · Portal could not represent `client_approver` → the role was locked out of the entire portal · ✅ FIXED**
- File:line (was): `portal/lib/types.ts:5`, `portal/lib/jwt.ts:33` rejected any role but operator/client, so a `client_approver` session resolved to `null` → redirect to /login, while `cases/[id]/page.tsx:17` gated the approve UI on a role that could never load.
- Fix: added `client_approver` to the `Role` union and decoded it as tenant-scoped (`portal/lib/jwt.ts`), with a role-aware shell badge (`components/shell.tsx`). Tests: `portal/tests/jwt.test.ts` (resolves scoped; rejected without tenant). Fails-closed previously (no escalation); now the API-authorised role can actually use the portal.

**BND-F1 · A non-dict connector record aborted the whole ingest batch · ✅ FIXED**
- File:line (was): `core/pipeline.py:45` caught only `NormalizationError`; a non-dict `raw` (e.g. a valid ASFF export saved as a top-level JSON array, or a scalar fixture) → `AttributeError` in `normalize` → the entire batch dropped, violating CLAUDE.md §7 ("one bad alert never aborts the run").
- Fix: `core/pipeline.py` now skips + audits a non-dict record and continues; `core/normalize/microsoft_assets.py` `to_asset`/`_parse_exposure` guard non-dicts. Tests: `tests/test_prelaunch_hardening.py` (the record AFTER the bad one is still saved).

**G-03 · No scheduler — ingest/triage/asset-refresh/recommendations never run automatically · 🔵 PROPOSE**
- File:line: `grep -ri "schedul|cron|celery|apscheduler"` → only comments; every entry point is a manual operator POST (`api/routes.py:585/600/615/391/439`). `LIVE_SHAKEDOWN.md:71` punts scheduling to the operator ("cron or a loop"). `core/schema/asset.py:55` + `core/assets/service.py` say asset/exposure "must refresh on a schedule" — nothing does.
- Impact: out of the box DeOwl is inert; S2 exposure + S3 recommendations silently go stale (they are *state*).
- Remediation: a scheduler (APScheduler / systemd-timer / cron) calling a per-tenant "run pipeline" entry point (see G-04).

**G-06 · No self-health observability (`log_level` dead, shallow `/health`, no metrics) · 🔵 PROPOSE**
- File:line: `api/main.py` configures no logging (no `basicConfig`/`dictConfig`); `core/config.py:24` `log_level` is applied nowhere in the API process; `/health` (`api/main.py:28-34`) returns static `{"status":"ok"}` without pinging the DB; no `/metrics`.
- Impact: DeOwl cannot observe its own health; a liveness probe stays green while Postgres is down; no signal on 5xx rate, circuit-breaker state, or degraded count.
- Remediation: apply `log_level` at startup; add request IDs + structured logs; a deep `/health` (DB ping) and `/metrics` (or export the existing audit/breaker counters).

**G-07 · No DB-outage resilience or test (asymmetric with the LLM provider) · 🔵 PROPOSE**
- File:line: `db/session.py:30-32` opens a fresh `psycopg.connect()` per call — no pool, no retry, no breaker; `api/errors.py:53-60` maps a DB error to an opaque 500. The LLM provider has `core/judgement/resilient.py` + tests; the DB has neither, and there is no DB-down test.
- Remediation: connection pooling + bounded retry on transient `OperationalError`; map DB-down to 503; add a degraded-DB test.

**G-08 · Wholesale connector-fetch failure aborts ingest unhandled, with no audit · 🔵 PROPOSE**
- File:line: `core/pipeline.py:45` — the `for raw in connector.fetch_new_alerts(...)` *iterable* is not wrapped (only the per-record body is). A `SentinelAuthError`/exhausted-retry propagates out → 500, and no `connector_fetch_failed` audit row is written.
- Remediation: wrap the fetch in try/except → audit + return a partial `IngestResult`; add a connector-outage test + runbook.

### LOW / INFO (abbreviated — all carry file:line in the role outputs)
- **BND-F2 · unbounded `offset` → bigint overflow → 500 · ✅ FIXED** (`api/routes.py` offset now `le=1_000_000`).
- **AUTHZ-05 · JWT audience enforcement untested · ✅ FIXED** (`tests/test_prelaunch_hardening.py`).
- **TI-L1 · asset_exposure_history lacked an isolation test · ✅ FIXED** (`tests/test_assets.py::test_asset_exposure_history_is_tenant_isolated`).
- **BND-F3 · unknown/deprovisioned tenant → 500 via audit FK · 🔵** validate tenant existence in `resolve_tenant`/read routes → 404 (`api/routes.py:139-141`).
- **TI-L2 · asset_exposure_history has no FK to tenants(id) · 🔵** add `references tenants(id)` (`db/migrations/0012_assets.sql:50`); RLS still isolates, so provenance-integrity only.
- **AUTHZ-02 · portal session BFF doesn't verify the JWT signature (by design; API is the authority) · 🔵** add a portal e2e test that a forged operator cookie still yields no operator data (`portal/app/api/session/route.ts:20`).
- **AUTHZ-03 · no `prod ⇒ AUTH_DEMO_MODE False` startup guard · 🔵** fail-closed at boot if `environment==prod and auth_demo_mode` (`core/config.py:57`). Defaults are already fail-safe (404 when off).
- **AUTHZ-04 · JWT secret length not validated (known finding) · 🔵** `field_validator` requiring ≥32 bytes (`core/config.py:48`). Reject-all-when-unset IS enforced/tested.
- **SEC-EGR-01 · TI-egress flag gated on the Anthropic destination, not a TI-specific one · 🔵** latent foot-gun, harmless today (no external TI client wired); when one is added, gate on a dedicated `threat_intel` destination (`core/triage/engine.py:376`).
- **TI-I1 · RLS depends on `DB_SESSION_ROLE` (default None) in prod · INFO** make "production DATABASE_URL authenticates as a NOSUPERUSER role without BYPASSRLS" a launch gate.
- **SEC-EGR-02 / .env · INFO** demo password/MFA are fenced constants; `.env.example` exists on disk but is **not git-tracked** — `git add .env.example` (CLAUDE.md §4 says commit it; verified secret-free).
- **ACT-A1/A2 · INFO** `execute_autonomous` is covered transitively (no direct unit test); `undo` is intentionally not kill-switch-blocked (documented, safe).

### Security SOLID (verified clean, with proof — the parts a buyer should trust)
- **Tenant isolation:** all 10 tenant tables ENABLE+FORCE RLS + tenant_isolation + operator_read (incl. assets/asset_exposure_history `0012`, recommendations `0013`); `resolve_tenant` on every client route; all new repo functions use `tenant_transaction`; no cross-tenant derivation. Proof: `tests/test_rls_isolation.py`, `test_api_isolation.py`, `test_assets.py`, `test_recommend.py`.
- **Human gate / no AI approval / autonomy off:** `core/respond/gate.py` rejects non-human/engine/self approval; no route executes without approval (no `/execute` route — 404); `autonomy_enabled` defaults False and `decide_autonomy` is fail-closed at every rail; the autonomy UI is an inert disabled preview. Proof: `tests/test_respond_gate.py`, `test_autonomy.py`, `test_autonomy_pipeline.py`, `test_security_audit.py`, `portal/tests/dashboard.test.tsx`.
- **Injection separation, residency, secrets:** trusted/untrusted split + degrade-to-deterministic backstop; per-tenant residency blocks wrong-destination egress; no hardcoded secrets, none in logs/prompts; portal is API-only. Proof: `test_judgement_providers.py`, `test_investigate_*`, `test_providers_residency.py`.
- **No SQLi/SSRF/path-traversal; normalizers + renderers are hostile-input-robust** (50+ malformed cases, XSS payloads — escaped/sanitised). Proof: Boundary Fuzzer reproductions.

---

## 3. Test status

| Suite | Result |
| --- | --- |
| `REPLAY_MODE=true uv run pytest -q` | **313 passed** (was 309; +4 added this pass) |
| Portal `npm test` | **69 passed** (was 67; +2 added) |
| `npm run typecheck`, `black --check`, `ruff check` | all clean |
| `pip-audit` | **No known vulnerabilities** |
| `npm audit` | **7 vulns (1 critical, 1 high, 5 moderate)** → DEP-01 |

**New negative/robustness tests added (all green):**
- `tests/test_prelaunch_hardening.py`: ingest skips a non-dict record without aborting (BND-F1); Microsoft asset normalizer skips non-dict device/exposure records; JWT audience enforced when configured (AUTHZ-05).
- `tests/test_assets.py`: `asset_exposure_history` cross-tenant isolation + default-deny (TI-L1).
- `portal/tests/jwt.test.ts`: `client_approver` resolves tenant-scoped; rejected without a tenant (AUTHZ-01).

**Guarantees still UNPROVEN by automated tests (proposed):** INJ-F1/INJ-F2 adversarial cases; a forged-cookie-through-portal e2e (AUTHZ-02); a DB-outage degraded test (G-07); a connector-outage test (G-08); a single end-to-end test that chains ingest → assets → triage → recommendations and asserts the dashboard endpoints (G-10); an empty-new-tenant render test (G-11).

---

## 4. Missing / incomplete (Gap-Finder, prioritised)

| ID | Sev | Gap | Documented as deferred? | Proposed scope |
| --- | --- | --- | --- | --- |
| G-01 | Critical | No per-tenant connector credential store (single-tenant ingestion) | Intent in CLAUDE.md §4/§7, **not built** | `connector_configs` table (encrypted), thread tenant into connectors |
| G-02 | Critical | No tenant-onboarding path (script/SQL only) | Self-serve out of scope, but **no admin path either** | Operator `POST /v1/tenants` + connector enrolment + audit |
| G-03 | High | No scheduler (nothing runs automatically; state goes stale) | Obliquely (shakedown says "cron or a loop") | Scheduler → per-tenant run-pipeline |
| G-04 | Low | Stages not chained (no `run_pipeline(tenant)`) | No | One orchestrator + `POST /v1/pipeline/run` |
| G-05 | Low | No data retention/cleanup (audit/assets/recs grow forever) | Partially (LAUNCH_CHECKLIST ⚠️) | Per-tenant retention + prune job |
| G-06 | Medium | No self-health observability (`log_level` dead, shallow `/health`, no metrics) | Partially | Apply log_level; structured logs+request IDs; deep /health; /metrics |
| G-07 | Medium | No DB-outage resilience/test | No (silent) | Pool + retry; 503 mapping; degraded-DB test |
| G-08 | Medium | Connector-fetch failure aborts ingest, no audit | Runbook ❌ tracked; code silent | Wrap fetch + audit + partial result + test |
| G-09 | Medium | In-process rate limiter (per-worker, lost on restart) | Module docstring | Redis/gateway limiter, or document single-worker constraint |
| G-10 | Medium | No single S2+S3 end-to-end test | No | Extend `test_api_e2e` to assets+recommendations |
| G-11 | Low | Empty-new-tenant path unverified e2e | No | One "empty tenant renders cleanly" test |
| G-12..G-16 | Low | Documented portal "API gaps", AWS live CloudTrail unimplemented, runbooks/backups absent, prior `SECURITY_AUDIT.md` F-01/F-02 | Yes (tracked in VIEWING_GUIDE / LAUNCH_CHECKLIST) | Per their docs |

DeOwl is **honest about its posture** — `LAUNCH_CHECKLIST.md` self-declares NO-GO and tracks most ops gaps. The dangerous ones are the **silent, unowned** seams above (G-01..G-08).

---

## 5. UI/UX review

The portal is a strong, security-literate UI: badges pair colour with text + `aria-label`, exposure
claims always carry provenance + freshness, timestamps show timezone, degraded/AI-enriched
provenance is honest, and empty states never fabricate. Two systemic issues were **zero loading
states** and a few hand-rolled status pills. Per-screen detail is in the role output; the actionable
results:

### Clear wins implemented this pass (verified: typecheck + 69 tests green)
1. **`app/(portal)/loading.tsx`** — every data screen now shows a skeleton instead of a blank white page while server components fetch (the single biggest perceived-quality win).
2. **Removed internal jargon** — "Provider (Axis 2)" → "Judgement provider" (`tenants/page.tsx`).
3. **Human-readable provider names** — `azure_openai` → "Azure OpenAI", etc. (`components/provider-toggle.tsx`).
4. **Accessibility:** `aria-hidden` on the `⚠` glyph + `aria-label` on the Newly-exposed/Stale badges (`components/exposure.tsx`); `aria-label="Primary"` + a **skip-to-main-content** link and `<main id="main">` (`components/shell.tsx`); `role="status" aria-live="polite"` on the login credentials→MFA notice (`app/login/page.tsx`).
5. **Tone:** removed the 🎉 emoji from the SOC console (`overview/page.tsx`).
6. **`client_approver` now works in the portal at all** (AUTHZ-01) — the role badge shows "approver".

### Larger UI proposals (flagged for a future pass — not implemented)
- **Responsive nav / mobile shell** — `components/shell.tsx` is a single flex row of 7 links + chrome with no hamburger/wrap; will overflow on a phone (UNVERIFIED exact breakpoint — needs a live device). Highest-impact larger item.
- **Replace `window.location.reload()` mutations with `router.refresh()` + success state** — `actions-panel.tsx`, `feedback-form.tsx`, `recommendation-card.tsx`, `provider-toggle.tsx`. A full reload after approving a containment action is jarring and leaves the operator unsure it took.
- **Graceful "Download PDF" failure** — `report-view.tsx` is a plain `<a>`; on a render failure the BFF returns JSON and the browser shows raw JSON. Convert to a fetch-with-error client wrapper, or return an HTML error.
- **Assets inventory: add the filter/search/pagination** the API already supports (`internet_facing`/`asset_type`); a flat 200-row list won't scale to a real estate.
- **Route the remaining hand-rolled status pills** (`actions-panel.tsx`, `recommendation-card.tsx`, `autonomy-posture.tsx`) through the accessible shared `Badge`; add `<caption className="sr-only">` to data tables; add a "Try again" (router-refresh) affordance to `ErrorState`.
- **Overview/Tenants N+1 fetch fan-out** — push per-tenant aggregation into a dedicated endpoint (already a documented "API gap") and/or stream with `<Suspense>`.

UNVERIFIED (need a running app on a real viewport): exact colour-contrast ratios of amber-on-amber
badges; real mobile overflow; long-token wrapping in report summaries; white-screen durations.

---

## 6. HUMAN-MUST-RUN (the agents cannot and did not run or simulate these)

These determine whether DeOwl **does its job** and behaves live. They require the human's real
Anthropic key and/or a real environment. **Results are pending — nothing below was executed.**

1. **Paid LLM eval ladder** (verdict quality, confidence calibration, grounding, cost-per-case):
   ```
   # smoke (1 live call) → preflight (cost cap) → full ladder
   ANTHROPIC_API_KEY=sk-ant-... uv run python -m eval.smoke_live
   ANTHROPIC_API_KEY=sk-ant-... uv run python -m eval.harness --tier llm --preflight
   ANTHROPIC_API_KEY=sk-ant-... uv run python -m eval.harness --tier llm --full
   ```
   Then read `LLM_EVAL_REPORT.md`. **Until this passes, the autonomy confidence floor (`autonomy_confidence_floor=0.95`, self-described PROVISIONAL) is uncalibrated and autonomy must stay OFF.**
2. **Live walkthrough** of the portal (`make demo`, click every screen, approve/undo an action, ack/resolve a recommendation) on a real browser + a phone viewport — to confirm the UNVERIFIED UI items above.
3. **Live Sentinel/AWS shakedown** against a real read-only tenant per `LIVE_SHAKEDOWN.md` — confirms the live connector paths (only replay is exercised in tests) and surfaces G-01/G-08 in practice.

Do not infer launch readiness from the automated suite alone — it proves the deterministic engine and
the safety rails, **not** the AI's judgement quality.

---

## 7. Prioritised pre-launch plan

**MUST FIX before the first client (security/correctness):**
1. **DEP-01** — upgrade Next.js off 14.2.35; re-run typecheck/tests/build + `npm audit` → 0 high/critical; add `npm audit` to CI.
2. **INJ-F2** — tighten the grounding gate (whole-token match, exclude bare source name) + tests. **(blocks trusting the paid-tier verdict.)**
3. **INJ-F1** — escape `<`/`>` (or nonce) in the untrusted prompt blocks + test.
4. **G-01 + G-02** — per-tenant connector credential store + a tenant-onboarding path. **(blocks onboarding a 2nd client.)**
5. Run the **HUMAN-MUST-RUN** paid eval ladder + live walkthrough + Sentinel shakedown.

**SHOULD FIX before scale (operational):**
6. **G-03/G-04** scheduler + a `run_pipeline(tenant)` orchestrator.
7. **G-06** observability (apply log_level, deep `/health`, `/metrics`, request IDs).
8. **G-07/G-08** DB- and connector-outage resilience + tests; **G-05** retention/prune; **G-09** distributed rate limiter (or document single-worker).
9. **BND-F3**, **AUTHZ-03/04**, **TI-L2**, **SEC-EGR-01** hardening (each small).
10. **G-10/G-11** the integrated-pipeline and empty-tenant e2e tests; **AUTHZ-02** forged-cookie e2e.

**NICE TO HAVE (UI):** the larger UI proposals in §5 (responsive nav first).

### Honest readiness statement
The DeOwl **core is sound and the safety rails are real and tested** — no cross-tenant leak, no
unguarded action execution, the AI cannot approve, autonomy is provably off, and there are no
secret leaks or SQLi/SSRF found. But DeOwl is **not launch-ready**: it ships a known-vulnerable
Next.js, is effectively single-tenant at ingestion with no onboarding path, has no scheduler or
self-health observability, and — decisively — **its verdict quality, calibration, and cost cannot
be confirmed without the human running the paid LLM eval**, and its live behaviour cannot be
confirmed without a real walkthrough/shakedown. **Launch readiness is not confirmable until the
human runs the eval and the live walkthrough.** Fix the MUST-FIX list, run the human-gated steps,
and re-review.
