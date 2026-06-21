# OwlSOC — Final Launch Review (fixes → rename → gap-find)

Three phases ran in order: **(A)** the outstanding recommended fixes (headlined by external error
monitoring), **(B)** the DeOwl → OwlSOC rename through a single source of truth, **(C)** an
adversarial gap-find (5 distinct roles + a skeptical adjudicator that re-verified every finding
itself) to confirm nothing is missing or broken under the new name. **Zero Anthropic API calls,
zero spend** — everything tested with mocks, static analysis, and `REPLAY_MODE`. All safety
guarantees were re-verified after every phase.

---

## 1. Executive summary

### Launch-readiness verdict: **READY** (adjudicated "ready-after-listed-fixes"; the listed fixes have all landed and are tested)

The Phase C adjudication found **0 Critical, 0 High, 1 Medium, 7 Low, 4 Info** (13 role findings +
1 the adjudicator added; 2 duplicates; 1 claimed High **refuted** on re-verification). The one
Medium — a real defect the adversarial pass caught in the freshly-built monitoring (Sentry's
default ships stack-frame local variables past the scrubber) — is **fixed and regression-tested**,
as are all the Low items flagged fix-before-client. **No must-fix items remain.** Final state:
**416 Python + 92 portal tests pass**, lint/typecheck/build clean, deploy artifacts internally
consistent under the OwlSOC names.

---

## 2. Phase A — fixes applied (with proof)

- **External error monitoring (closes the launch review's last pre-client item).**
  `core/monitoring.py`: config-gated Sentry via `SENTRY_DSN` (`SecretStr`) — **no-op when unset**
  (dev/test/CI run identically; init never raises), wired into both the API (`api/main.py`) and the
  scheduler worker (`core/scheduler.py`). Every event passes a `before_send` scrubber applying the
  same redaction rules as the logs; `send_default_pii=False`; request bodies dropped; **and (from
  Phase C's MON-LOCALS-01) `include_local_variables=False` + frame-`vars` stripped outright** so
  stack locals can never carry a secret or tenant payload. `sentry-sdk==2.62.0` pinned into
  `requirements.txt`/`uv.lock`. Documented in `.env.example`, `render.yaml` (API **and** scheduler
  services), and the runbook. Proof: `tests/test_monitoring.py` + `tests/test_launch_final.py`
  (no-DSN no-op; init params; scrubber redacts + strips locals; secret-bearing event survives
  nothing).
- **Unhandled API exceptions now surface to the operator** — the catch-all 500 handler raises a
  deduped **critical `app_exception` operator alert** (route + exception *type* only, never the
  message content — tested), so an application error is dashboard news even without Sentry.
- **Replay-data visibility:** `/v1/system/health` now carries `replay_mode`, and the operator
  banner shows an unmissable **"◈ demo · replay data"** pill — fixture data can never pass silently
  as live telemetry. Verified live in the browser and by test.
- **In-SQL pagination** for `/v1/tenants` and `/v1/system/alerts` (no in-memory paging; honest
  `total` via count queries) — tested with offsets.
- **ENVIRONMENT-typo warning** at startup (an unrecognised value would silently disable the
  production fail-closed guards — now it warns loudly; tested).
- **Portal production-build warning** when `NEXT_PUBLIC_SUPABASE_URL` is missing (a misbuilt
  portal would silently bake in demo auth).
- Suites were green before Phase B began (409 → 416 by the end).

## 3. Phase B — rename DeOwl → OwlSOC

- **Single source of truth confirmed and used:** `core/brand.py` (`PRODUCT_NAME`, `SERVICE_NAME`,
  `REPORT_HEADING`) and `portal/lib/brand.ts` (`PRODUCT_NAME`, `PORTAL_TITLE`) drive every surface;
  Phase C then flushed the last ~13 hardcoded literals (portal header mark, 404/error pages, badge
  tooltips, AI-toggle copy, client notifications, recommendation text) through the constants, and a
  **brand-pin test** now fails the suite on a bad edit. **No blind find-replace** — a categorised,
  case-sensitive pass over an explicit 73-file list.
- **What changed by category:** user-facing UI text/titles/login; report headings (Markdown/HTML/
  PDF all flow from `REPORT_HEADING`); API service metadata; deploy artifacts —
  **`owlsoc-api` / `owlsoc-scheduler` / `owlsoc-portal`** in `render.yaml`, CI image names,
  Docker users, Procfile, runbook (incl. the `owlsoc_app` DB role); demo identities
  (`operator@owlsoc.demo`, password `owlsoc-demo`) consistently across seed, API, guide, and tests;
  living docs (README, VIEWING_GUIDE, DEPLOYMENT, DEPENDENCY_POLICY, CLAUDE.md title).
- **Deliberately kept:** the owl-eye mark + Night Watch visual identity (name text now routed
  through the constant); internal module/package names (`aisoc`, cookie name) per the
  cosmetic-rename-is-risky rule; **historical review documents** (DEOWL_REVIEW.md etc.) as dated
  records; `DEOWL_LIVE_SMOKE`/`DEOWL_LIVE_DIAG` env gates in the human-run eval tools.
- **Verification:** case-insensitive sweep shows zero DeOwl outside those deliberate keeps; the
  deploy topology was re-checked internally consistent (valid YAML, every service ↔ config ↔ docs
  reference matches); full suites + production build green; **verified live in the browser** —
  login, operator fleet, audit trail, and the replay pill all render under OwlSOC with the demo
  accounts working under their new names. (The later literal→constant routing changes no rendered
  output by construction — same string, now pinned by test.)

## 4. Phase C — adversarial gap-find (adjudicated)

Verdict: *"ready-after-listed-fixes — OwlSOC deploys cleanly and passes its entire offline suite…
the only substantive gap is a one-line Sentry config fix."* All listed fixes have since landed:

| ID | Sev | Finding | Status |
|---|---|---|---|
| MON-LOCALS-01 | Medium | Sentry default `include_local_variables=True` shipped frame locals (secrets/tenant payloads) past `_scrub_event` — reproduced with a fake transport | ✅ **Fixed**: `include_local_variables=False` + frame-`vars` stripped in the scrubber + regression tests |
| GAP-F1 (=DEPLOY-OPS-02) | Low | `render.yaml` scheduler service omitted `SENTRY_DSN` — worker exceptions never reached Sentry | ✅ Fixed (both services carry it; runbook says "both") |
| GAP-F2 | Low | Runbook still called Sentry a "fast-follow" and omitted `SENTRY_DSN` from the secrets checklist | ✅ Fixed |
| GAP-F3 | Low | ~13 user-facing "OwlSOC" literals bypassed the brand constants | ✅ Fixed — all routed through `PRODUCT_NAME` + pin test |
| GAP-F4 | Low | `SCHEDULER_ASSETS_ENABLED` comment implied only a licence was needed; live Defender feed is replay-only | ✅ Fixed — comment now says **keep false: not yet implemented** |
| RD-01 (=E2E-01) | Low | replay-pill had zero test coverage | ✅ Fixed — API-layer test (portal rendering verified live) |
| E2E-02 | Low | New in-SQL pagination had no offset coverage | ✅ Fixed — offset/total tests for both routes |
| E2E-03 | Low | ENVIRONMENT-typo warning untested | ✅ Fixed — caplog test |
| ADJ-01 | Info | Root `.gitignore` lacked JS-tooling entries (pre-initial-commit hygiene) | ✅ Fixed |
| GAP-F5 | Info | Dual DB-role naming (`aisoc_app` local vs `owlsoc_app` prod) un-noted | ✅ Noted in the runbook |
| E2E-04 | Info | `approver@acme.demo` had no login test | ✅ Fixed — test added |
| E2E-05 | Info | Nothing pinned the literal brand string | ✅ Fixed — pin test |
| DEPLOY-OPS-01 | **UNVERIFIED** | Claimed High: "119 MB node_modules binary blocks the documented GitHub push" — **refuted** by the adjudicator (`portal/.gitignore` already excludes it; a naive `git add .` stages 2.0 MB) | rejected |

**Clean confirmations (re-proven by the roles + adjudicator):** rename complete on every
user-facing surface; deploy topology internally consistent; monitoring wired + pinned; scheduler/
health/migrations intact; AWS/Defender live stubs isolated behind per-connector and per-tenant
catches; demo accounts consistent end-to-end; human-approval gate and no-autonomy hold; tenant
isolation/residency/audit suites green; full offline suites pass with zero LLM calls.

## 5. Confirmations

- **Deploy path verified under the new names:** `render.yaml` (valid YAML; `owlsoc-api` with
  `/health/ready` health check + pre-deploy migrate; `owlsoc-scheduler` worker with prod cadences +
  `SENTRY_DSN`; `owlsoc-portal`), Procfile, CI docker-build job (`owlsoc-api`/`owlsoc-portal`
  images + container smoke), runbook accurate post-rename. Fail-closed guards intact and tested:
  refuses to boot in production with demo auth or a privileged DB role; deferred role check holds
  readiness at 503; fresh-env boot fails closed (7 deploy-smoke tests).
- **All safety guarantees re-verified green after all phases** — tenant isolation (RLS + authz +
  SSO path), residency, audit immutability (DB trigger), human-approval gate, no-autonomy
  (master switch off), safe-degrade, auth incl. SSO+MFA, secret/PII non-leakage (logs, tracebacks,
  Sentry events, operator alerts), app-not-reachable-without-auth: 66-test guardrail run + the
  full 416-test suite pass.
- **Zero Anthropic API calls; zero spend.** The scheduler, monitoring, and all deploy paths never
  touch the paid LLM tier; review/testing used static analysis, mocks, and `REPLAY_MODE` only.
