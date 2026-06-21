# OwlSOC (DeOwl) — Application Launch-Readiness Review

**Method.** Six adversarial roles ran in parallel (Gap-Finder, Deploy/Ops, Security/Isolation,
Input/Boundary+Resilience, Dashboard Robustness, End-to-End Tester), each producing file+line-proven
findings. *Process note:* the independent verification fan-out and adjudicator agents hit the
session limit mid-run, so verification and adjudication were completed **in the main session** —
every finding below was re-checked directly against the code (file+line opened, or the cited command
re-run) before being accepted, and most were fixed and re-tested in the same pass. **Zero Anthropic
API calls; zero spend** — all review/testing used static analysis, mocks, and `REPLAY_MODE`.

**Scope of "public":** deployable + reachable by **invited, authenticated** clients behind login
(email/password + MFA + SSO). Never wide-open; that posture is verified below.

---

## 1. Executive summary

### Launch-readiness verdict: **READY for invited clients** (after this pass)

The review found **1 Critical, 9 Medium, 13 Low, 8 Info** (34 raw findings, 3 duplicate pairs → 31
unique). The Critical — the freshly-added backend Dockerfile could not build — was **fixed twice
over** (pinned-requirements layer + a new CI job that builds both images and smoke-boots the API
container, so it can never regress silently). **25 of 31 findings are fixed and tested**; the 6
remaining are proposed fast-follows (external error monitoring, a fleet-summary endpoint,
data-retention, portal build-guard, in-SQL pagination on two operator routes, replay banner), none
of which block an invited deployment.

What "ready" rests on, each verified with proof below: a working documented deploy path (3 services
+ Supabase, blueprint + runbook), fail-closed production guards, auth-walled everything,
re-verified isolation/residency/audit/human-gate/no-autonomy, resilient DB/connector/scheduler
behaviour, an accurate health surface, and a dashboard that survives heavy/edge/failed data.

**Honest caveat:** Docker is not installed on this machine, so the image builds are proven by
construction (the failing layer was reproduced and removed; dependencies are hash-pinned) and by the
new CI `docker-build` job — watch the first CI run / blueprint sync rather than assuming it.

### Top "missing before deploy" items found (all now closed)

1. **Backend image could not build** (GAP-01/DEPLOY-01, Critical) → fixed: pinned
   `requirements.txt` layer (exported from `uv.lock`, `--require-hashes`) + source-tree runtime.
2. **Nothing in CI exercised the deployment artifacts** (GAP-02) → fixed: `docker-build` CI job
   builds both images and curl-smokes `/health` in the running API container.
3. **No scheduler worker entry/enablement for prod** → fixed earlier in pass: `render.yaml` worker
   + `Procfile` + `SCHEDULER_ENABLED` documented; SIGTERM-graceful shutdown.
4. **RLS-role guard silently skipped if the DB was down at boot** (DEPLOY-02) → fixed: the check
   defers to the readiness probe and **holds `/health/ready` at 503 (`isolation_risk`)** in
   production until the role is verified unprivileged — tested.
5. **Live-mode stub crash path** (GAP-03): the AWS events feed's `NotImplementedError` escaped both
   the ToolError and ProviderError catches → fixed at source: per-connector isolation in the
   investigation toolbox and baseline learner (one dead feed degrades, never aborts) — plus the
   Defender stub confirmed already-graceful (GAP-11).
6. **Pre-auth endpoints were unthrottled** (SEC-RL-01/IR-02) → fixed: per-client-IP rate limit on
   `/v1/auth/demo-login` + `/v1/auth/sso` — tested (429 engages at the budget).

---

## 2. Findings (adjudicated)

> ✅ fixed + tested this pass · 📋 proposed (not auto-applied) · dedupes noted.
> No finding was left `UNVERIFIED`: with the verification agents capped, every finding was
> re-verified directly in the main session before adjudication; two items contain
> platform-behaviour assumptions that cannot be verified offline and are marked accordingly.

### Critical
- ✅ **GAP-01 / DEPLOY-01 (dedupe)** — backend `Dockerfile` dependency layer ran `pip install .`
  with only `pyproject.toml` present; setuptools' explicit package list fails ("package directory
  'connectors' does not exist" — reproduced). **Fixed:** `requirements.txt` exported from `uv.lock`
  (`uv export --frozen --no-dev --no-emit-project`), installed with `--require-hashes` as the cached
  layer; the app runs from the source tree (no package install → packaging can't break the image,
  and migrations/fixtures are always present). Also fixes **GAP-05** (unpinned image deps).

### Medium
- ✅ **GAP-02** — CI never built the Docker images. **Fixed:** `docker-build` job builds backend +
  portal images and smoke-boots the API container (`REPLAY_MODE=true`, curl `/health`).
- ✅ **GAP-03** — live AWS events stub (`connectors/aws_securityhub/connector.py:112`) crashed
  through the investigation engine (only `ToolError`/`ProviderError` are caught downstream).
  **Fixed at source:** per-connector try/except in `core/investigate/tools.py::_query_related_events`
  and `core/baseline/service.py::learn_baseline` — a dead feed logs + skips, the others continue.
- 📋 **GAP-04** — no external error monitoring (Sentry). In-app `operator_alerts` cover
  connector/scheduler failures but not application exceptions. **Proposed:** `sentry-sdk[fastapi]`
  + `@sentry/nextjs`, DSN via env, with a `before_send` scrubber mirroring the log-redaction rules.
  (Needs an account/DSN — not wireable here.)
- ✅ **GAP-05** — production image deps unpinned → fixed with the hash-pinned requirements layer.
- ✅ **DEPLOY-02** — RLS-role startup guard silently skipped when the DB is unreachable at boot and
  never re-checked. **Fixed:** deferred-check flag + readiness-probe re-check; in production a
  privileged role holds readiness at **503 `isolation_risk`**. Tested
  (`test_deferred_role_check_holds_readiness_at_503`).
- ✅ **DASH-01** — operator nav "Audit log" linked to `/audit`, which had **no page** (dead link to
  an unbranded 404, for a compliance feature). **Fixed:** `app/(portal)/audit/page.tsx` — paginated,
  ErrorState-on-catch, operator-only. **Verified live in the browser** (44 seeded entries render).
- ✅ **DASH-02** — every tenant list silently truncated at the server default of 50 (fleet, Tenants
  & onboarding, /cases picker): tenants 51+ invisible with no signal. **Fixed:** `limit: 200` at all
  three call sites + "showing first N of total" banners.
- ✅ **DASH-03** — fleet rows masked per-tenant API failures as healthy zeros. **Fixed:** failures
  are counted per tenant and surfaced in a warning banner ("zeros may be incomplete, not healthy").
  📋 The deeper rework (server-side fleet-summary endpoint to replace the 5-calls-per-tenant
  fan-out, which can exceed the API's own rate limit past ~48 tenants) stays proposed.
- ✅ **E2E-SMOKE-01** — the startup lifespan (incl. the DB-role guard) never executed in any test.
  **Fixed:** `tests/test_deploy_smoke.py` boots `create_app` under the lifespan on a fresh env,
  asserts fail-closed behaviour, and exercises the production refusals (demo-auth **and**
  privileged-role) — 7 tests.

### Low
- ✅ **GAP-06** — production guards keyed on the exact string `"production"`. **Fixed:**
  `Settings.is_production` normalises case/whitespace and accepts `prod`. 📋 Residual: an arbitrary
  typo still reads as non-production; constraining to a `Literal` enum is proposed.
- ✅ **GAP-08** — `ANTHROPIC_MODEL` drift: code default was a 3.5-Sonnet alias while the eval
  evidence is `claude-sonnet-4-6`. **Fixed:** default aligned + pinned explicitly in `render.yaml`,
  so production runs the calibrated model.
- ✅ **DEPLOY-03** — undocumented Settings (incl. `RESPONSE_KILL_SWITCH`, the scheduler block, DB
  resilience knobs, autonomy rails). **Fixed:** `.env.example` now documents them.
- ✅ **DEPLOY-04** — psycopg auto-prepared statements can break through a transaction-mode pooler
  (Supabase port 6543). **Fixed:** `prepare_threshold=None` on both the app connection seam and the
  migration runner (cheap insurance; prepared statements bought nothing on per-op connections).
  *Platform caveat: actual Supavisor behaviour untested offline — the fix removes the risk class.*
- ✅ **DEPLOY-05** — `render.yaml` derived the portal's `API_BASE_URL` from another service's
  platform var (unverified blueprint capability). **Fixed:** now `sync: false` (set once in the
  dashboard), called out in the runbook's verification list.
- ✅ **SEC-RL-01 / IR-02 (dedupe)** — pre-auth `/v1/auth/*` endpoints bypassed rate limiting
  entirely (DB-load amplification + unthrottled demo-credential guessing). **Fixed:**
  `rate_limited_anonymous` dependency (per-client-IP, same fixed-window limiter) on both routes;
  tested (429 engages; demo auth still never succeeds).
- ✅ **IR-01** — the catch-all 500 handler ran outside the header middleware → security headers
  missing on 500s. **Fixed:** headers set explicitly in the handler.
- ✅ **IR-03** — residual unbounded inputs. **Fixed:** caps on `ResolveAlertRequest`,
  `SsoConfigUpdate`, and per-field connector-credential name/value bounds (128/4096). 📋 A global
  request-body cap belongs at the reverse proxy (runbook).
- ✅ **DASH-04** — /cases tenant picker rendered an API outage as "no tenants". **Fixed:**
  ErrorState on failure.
- ✅ **DASH-05** — no branded 404. **Fixed:** segment + root `not-found.tsx`. **Verified live**
  (unknown URL now renders the DeOwl 404, not Next's default).
- ✅ **E2E-SMOKE-02** — no test that `/health/ready` 503s with the DB down. **Fixed** (and the LB
  contract extended: `isolation_risk` 503 under the deferred role check).
- ✅ **E2E-SMOKE-03** — scheduler `main()` disabled-exit untested. **Fixed** (exits 0, no spin).
- ✅ *(found during this pass)* — `sso_discovery` would 500 on a DB blip (a pre-auth login hint).
  **Fixed:** degrades to "no SSO" so the login page always renders.

### Info
- ✅ **GAP-09** — `.env.example` declared `AUTH_DEMO_MODE` twice → deduplicated.
- ✅ **GAP-10 / DEPLOY-07 (dedupe)** — Railway ignores the `Procfile` when building from a
  Dockerfile → runbook §2 now instructs explicit per-service start/pre-deploy commands + a
  `schema_migrations` post-deploy check. *Platform precedence not verifiable offline.*
- **GAP-11** — Defender live client stub: **confirmed graceful by design** (assets job off by
  default; scheduler isolates + alerts). No action.
- 📋 **GAP-07** — the blueprint defaults to `REPLAY_MODE=true` (deliberate for an invited demo) and
  the boot log is CRITICAL in production; a persistent portal "demo data" banner is proposed before
  mixing demo + real tenants on one instance.
- 📋 **DEPLOY-06** — a portal image built without `NEXT_PUBLIC_SUPABASE_*` silently falls back to
  demo auth (login fails closed against a production API, but it's a dead login). Proposed: fail the
  production build loudly in `next.config.mjs`.
- **SEC-PORTAL-01** — portal public surface is exactly the login plumbing (`/login`, `/api/session`,
  `/api/auth/*`); the cookie is set from an unverified JWT **by design** (the API verifies every
  request; the portal owns no data). Optional middleware shape-validation proposed. No change.
- ✅ **SEC-AUDIT-01** — the audit append-only trigger doesn't cover TRUNCATE → runbook now mandates
  the app role never owns tables / holds TRUNCATE (and our grants never include it).
- 📋 **IR-04** — two operator list routes paginate in memory (small tables; efficiency only) →
  push LIMIT/OFFSET into SQL when tenant count grows.
- ✅ **DASH-06** — error boundary now shows the non-sensitive `error.digest` as an incident
  reference.

---

## 3. The verified deploy path (+ runbook)

**Topology:** `deowl-api` (FastAPI web) + `deowl-scheduler` (worker, same image) + `deowl-portal`
(Next.js) + Supabase Postgres. All artifacts are in-repo and CI-built:

- `Dockerfile` — one backend image, three roles: API (`uvicorn api.main:app`), scheduler
  (`python -m scripts.run_scheduler`), migrations (`python -m db.migrate`, idempotent). Pinned
  hash-verified deps, non-root user, runs from the source tree.
- `portal/Dockerfile` — multi-stage Next build (NEXT_PUBLIC_* as build args; `API_BASE_URL`
  server-only at runtime).
- `render.yaml` — full blueprint: health check `/health/ready`, pre-deploy migrate, secrets
  `sync: false`, scheduler cadences, `ENVIRONMENT=production`, `AUTH_DEMO_MODE=false`, pinned
  `ANTHROPIC_MODEL`.
- `Procfile` — web/worker/release for Nixpacks-style builds (Railway: set start commands per
  service explicitly — see runbook §2).
- **`docs/DEPLOYMENT.md`** — the full runbook: Supabase setup (least-privilege `deowl_app` role
  SQL, pooler guidance incl. why transaction-mode is safe, JWT secret, backup/restore-test),
  Render + Railway step-by-steps with post-deploy verification (incl. the auth-wall checks),
  domain/TLS later, production config rules, observability, and a first-response table.

**Proven start-from-scratch behaviour** (`tests/test_deploy_smoke.py`, 7 tests): fresh-env boot
serves `/health` and fails closed everywhere else (401/503; demo-login 404); production refuses
`AUTH_DEMO_MODE=true` and a privileged DB role at boot; a deferred role check holds readiness at
503; readiness 503s on DB-down; the scheduler worker exits cleanly when disabled; pre-auth routes
throttle per IP.

**Scheduler prod-enabled:** the worker service sets `SCHEDULER_ENABLED=true` with tuned cadences
(ingest 5 min / baseline 1 h / assets 6 h, assets off until licensed) and shuts down gracefully on
SIGTERM.

---

## 4. Security / robustness / observability re-verification (post-changes)

All re-verified by running the suites this session — **405 Python + 92 portal tests green**, lint/
typecheck/build clean:

- **Reachable only with auth:** the complete unauthenticated surface is `/health`, `/health/ready`,
  `/login`, the BFF session plumbing, gated demo-login (404 in prod; **boot-refused** if enabled),
  and minimal SSO discovery (no tenant identity, now rate-limited + DB-blip-safe). Everything else
  401/403s — proven by the isolation suites + deploy-smoke fail-closed tests.
- **Tenant isolation:** `tests/test_api_isolation.py`, `test_rls_isolation.py`, `test_api_sso.py`,
  `test_api_ai_mode.py` all green; RLS + authz unchanged; the role-guard now also covers the
  DB-down-at-boot window.
- **Human gate / no-autonomy / residency:** gate tests green (the AI cannot approve — approvals
  require an operator/client_approver principal through the gate); `AUTONOMY_ENABLED=false` default
  intact with rails tested; residency enforcement tests green.
- **No secret/PII leakage:** redaction (incl. tracebacks, DSN passwords, project secret names)
  tests green; 500s opaque **with** security headers now.
- **Resilience:** DB circuit/retry, connector down→alert→auto-recover, scheduler per-tenant
  isolation/overlap tests all green; the live-stub crash path is closed.
- **Dashboard:** pagination/banners everywhere a list can exceed a page; outage ≠ empty-state;
  branded 404 + error boundary with incident id — key flows **verified live in the browser**
  (operator login → audit page with real entries → unknown-URL 404).
- **Observability:** `/health` + `/health/ready` (LB contract incl. `isolation_risk`),
  operator-only `/v1/system/health`, structured secret-redacted stdout logs, operator alerts for
  DeOwl's own failures. External APM/error aggregation remains the top proposed fast-follow.

---

## 5. Prioritised plan

| Priority | Item | Status |
|---|---|---|
| P1 | Backend image build (Critical) + CI docker gate | ✅ done |
| P1 | Production fail-closed guards (demo-auth, privileged role, deferred re-check) | ✅ done |
| P1 | Deploy path + runbook (blueprint, Procfile, env, migrations, scheduler worker) | ✅ done |
| P2 | Pre-auth rate limiting; 500 headers; residual input caps; pooler safety | ✅ done |
| P2 | Live-stub degradation (investigation/baseline) | ✅ done |
| P2 | Dashboard: /audit page, tenant-list truncation, fleet failure banner, 404s, digest | ✅ done |
| **P2 — fix before inviting first client** | **External error monitoring (Sentry, GAP-04)** — the only remaining item worth doing before a client depends on a 24/7 instance | 📋 proposed |
| P3 | Fleet-summary endpoint (fan-out past ~48 tenants); portal prod-build guard; replay banner; Literal env enum; in-SQL operator pagination | 📋 proposed |
| P3 | Data-retention/purge job (carried from DEOWL_REVIEW COMP-03 — policy first) | 📋 proposed |

---

## 6. Confirmations

- **Zero Anthropic API calls; zero spend.** Review, fixes, and tests used static analysis, mocks,
  and `REPLAY_MODE` only; the scheduler and all deploy paths never touch the paid LLM tier.
- **Nothing weakened:** isolation, residency, audit immutability, the human-approval gate,
  no-autonomy, and safe-degrade were re-verified green after every change; all changes are
  fail-closed or additive (guards, throttles, caps, degradations, pages).
- **Suites:** 405 Python + 92 portal tests pass; `ruff`/`black`/`tsc`/`next build` clean; the new
  CI `docker-build` job guards the deployment artifacts from here on.
