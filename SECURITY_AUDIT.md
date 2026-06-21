# SECURITY_AUDIT.md — DeOwl

Adversarial, verify-everything security audit of the platform (Phases 1a–8). Every claim below is
backed by a specific file:line reference or a runnable test/command. Items without a runnable proof
are labelled `UNVERIFIED`.

## How this audit was run

Adversarial reviewer roles each attacked the system from one angle, then an independent
adjudicator pass re-checked every finding against the "must have file:line or runnable proof" bar.

Tooling actually executed (output captured in this report):

- `REPLAY_MODE=true uv run pytest -q` — **200 passed** (162 previously + 30 Phase 8 + 8 audit).
- `cd portal && npm test` — **28 passed**.
- `uv run black --check .` — clean. `uv run ruff check .` — clean.
- `uv run pip-audit` — **no known Python vulnerabilities**.
- `cd portal && npm audit` — **7 vulnerabilities (1 high, 6 moderate)** in `next@14.2.35` + `postcss`.
- Targeted greps for `eval/exec/pickle/subprocess/shell=True`, `localStorage`, raw SQL
  concatenation, and hard-coded secrets — **all clean**.

The adversarial test file `tests/test_security_audit.py` adds 8 negative/headline tests; all pass.

---

## Executive summary

**Overall posture: strong on the core safety guarantees** (tenant isolation, prompt-injection
defence, human-approval gate, residency binding, write-scope default-deny). The biggest risks before
a real client connection are:

1. **One High concurrency risk** in the response/approve flow (a double-act under concurrent
   approvals is theoretically possible because there's no row-level lock).
2. **One High supply-chain exposure**: the portal pins Next.js 14.2.x which currently has 7 known
   CVEs (SSRF, cache poisoning, XSS via App Router CSP nonces, Image Optimization DoS, etc.).
3. A handful of **Medium** hardening items: an open redirect on `/login`, the conflation of
   threat-intel egress with the judgement provider's destination, and no JWT secret-length /
   algorithm-allowlist enforcement at startup.

**Count by severity** (after adjudication; UNVERIFIED items excluded):

| Severity | Count |
| --- | --- |
| Critical | 0 |
| High | 2 |
| Medium | 3 |
| Low | 4 |
| Info | 2 |

No Critical issues. The safety-critical guarantees (no execution without human approval, AI can
never approve, no cross-tenant via API or RLS, residency-bound providers) **all verify with
runnable tests** — see "Verified guarantees" below.

---

## Findings

Each finding has: ID · severity · role · file:line or proof · concrete impact · proposed
remediation. No application code was changed during the audit; only adversarial tests were added.

### F-01 · **High** · Race condition in approve-then-execute (no row lock)
- **Role:** AuthZ/AuthN Breaker.
- **Proof (file:line):** `api/routes.py` lines ~411–456 (`approve_action`).
  The handler does: `_load_action()` → `gate_approve()` → `save_response_action(approved)` →
  `execute_action(approved, …)` → `save_response_action(executed)`. None of these steps holds a row
  lock or claims the action via a conditional update.
- **Impact:** Two near-simultaneous approve requests for the same action both pass the gate (each
  loads the action while it is still `pending_approval`), both call the write connector, and the
  containment action is executed **twice**. For containment (isolate host, disable user) double-act
  can cause material harm.
- **Why the current `_DECIDABLE` guard is insufficient:** the in-memory copies each have status
  `pending_approval`/`approved`; the guard prevents a *third* approve after status flips to `done`
  in the DB, but the second of two concurrent calls can already be past the guard before the first
  has saved the `done` state.
- **Remediation:** convert approve into a single atomic claim — `UPDATE response_actions SET
  status='approved', decided_by=…, decided_at=… WHERE id=%s AND status IN ('pending_approval',
  'recommended') RETURNING …` — and only execute if RETURNING returned a row (else 409). Apply the
  same RETURNING-claim pattern at the executing→done transition. (No test was added: this is a
  concurrency race that needs the fix to be deterministically verifiable in CI.)

### F-02 · **High** · Portal pins Next.js with 7 known CVEs (supply chain)
- **Role:** Dependency & Supply-chain Auditor.
- **Proof (command):** `cd portal && npm audit` reports **7 vulnerabilities (1 high, 6 moderate)**
  in `next@14.2.35` and `postcss`. Advisories include:
  - GHSA-c4j6-fc7j-m34r — SSRF via WebSocket upgrades.
  - GHSA-h64f-5h5j-jqjh — Image Optimization API DoS.
  - GHSA-3g8h-86w9-wvmq, GHSA-vfv6-92ff-j949, GHSA-wfc6-r584-vfw7, GHSA-36qx-fr4f-26g5 — multiple
    cache-poisoning / middleware-bypass classes.
  - GHSA-ffhc-5mcf-pf4q, GHSA-gx5p-jg67-6x7h — XSS classes (CSP nonces / beforeInteractive).
  - GHSA-qx2v-qp2m-jg93 — PostCSS `</style>` XSS in stringifier.
- **Impact:** several touch the threat models we already invested in (SSRF, XSS); even if specific
  exploitation paths are not currently exposed by our code, a CVE-laden framework is unacceptable
  for a security product.
- **Remediation:** upgrade `next` to a patched release (the audit suggests `next@16.2.6`, which is
  a breaking change — schedule the upgrade with a portal test run and PDF/render regression check).

### F-03 · **Medium** · Open redirect on the login screen
- **Role:** AuthZ/AuthN Breaker.
- **Proof (file:line):** `portal/app/login/page.tsx:13` reads
  `const next = params.get("next") || "/cases"`, and the handler later assigns
  `window.location.href = next` (line ~33) with no validation.
- **Impact:** a phishing link like `/login?next=https://attacker.example/` redirects an
  authenticated user off-platform after a successful sign-in. With some browsers, `next=javascript:…`
  is also possible. Post-auth open redirects are a common phishing pivot.
- **Remediation:** validate `next` server-side (or client-side) as a same-origin **relative** path
  — must start with `/` and not `//` and not `\\`. Reject anything else, fall back to `/cases`.

### F-04 · **Medium** · Threat-intel egress is gated by the wrong setting
- **Role:** Secrets & Egress Hunter.
- **Proof (file:line):** `core/triage/engine.py:244` —
  `allow_egress = DataDestination.anthropic_api in config.allowed_destinations`. The investigation
  toolbox's `lookup_threat_intel` egress (`core/investigate/tools.py:209`) is therefore enabled
  iff Anthropic is allowed for the tenant.
- **Impact:** two real bugs in one mapping. (a) A `security_copilot` / `azure_openai` / `self_hosted`
  tenant — which legitimately may want to query external threat-intel — has TI **disabled**. (b) A
  `claude` tenant gets TI egress **automatically**, with no separate per-tenant TI grant. Residency
  decisions get conflated.
- **Remediation:** add a dedicated per-tenant config flag (e.g. `tenant_ti_egress_enabled`, or a
  `DataDestination.external_ti` admitted explicitly) and gate TI egress on it independently of the
  judgement provider. Default deny.

### F-05 · **Medium** · No minimum JWT secret length / algorithm allowlist
- **Role:** AuthZ/AuthN Breaker.
- **Proof (file:line):** `core/config.py:47–48` — `auth_jwt_secret: SecretStr | None = None`,
  `auth_jwt_algorithm: str = "HS256"`. Neither field has a validator; `PyJWT` only emits a runtime
  warning for HS256 secrets shorter than 32 bytes, and the algorithm field accepts any string.
- **Proof (negative test passes):** `tests/test_security_audit.py::test_jwt_secret_length_is_not_enforced_at_startup`.
- **Impact:** an operator can deploy with a short or low-entropy secret (brute-forceable HS256), or
  set `AUTH_JWT_ALGORITHM` to a value the platform has not been verified against. PyJWT 2.x does
  reject `alg=none` even when the algorithm field is set to it (verified by
  `test_alg_none_token_is_rejected`), but the configurability is still a foot-gun.
- **Remediation:** in `Settings`, add a validator that enforces ≥ 32 bytes and pins
  `auth_jwt_algorithm` to a whitelist of `{HS256, HS384, HS512, RS256}` (and disallows `none`
  explicitly). Fail startup, not at first request.

### F-06 · **Low** · Rate limiter does not throttle unauthenticated traffic
- **Role:** Web/API Hardening Reviewer.
- **Proof (file:line):** `api/deps.py:15–24` — `rate_limited_principal` depends on
  `current_principal`. Bad-token / missing-token requests raise `AuthError(401)` before the rate
  limiter is ever consulted; the limiter is keyed on `principal.subject`, which only exists
  post-auth.
- **Impact:** anonymous floods (unauthenticated 401 storms, or POSTs to `/api/session` in the
  portal) are not rate-limited by the in-process limiter. Mitigation depends entirely on a
  front-of-app gateway / WAF.
- **Remediation:** add a coarser IP-keyed limiter (or a per-route fixed-window) layered in front of
  the auth dependency for the few public surfaces, or document the WAF assumption in README.

### F-07 · **Low** · Configuration tables (`tenant_provider_config`, `response_grants`) have no RLS
- **Role:** Tenant-Isolation Breaker.
- **Proof (file:line):** `db/migrations/0003_judgement_layer.sql:7–13` (no RLS on
  `tenant_provider_config`); `db/migrations/0009_response.sql:34–40` (no RLS on `response_grants`).
- **Impact:** these tables are read/written by operator-authenticated endpoints only and the API is
  fine — but the **DB-layer** defence-in-depth is missing. Anyone with direct DB access as the app
  role can read/write any tenant's provider/grant config. RLS would harden this without changing
  application behaviour (operator code already runs through a dedicated path).
- **Remediation:** enable RLS on both tables with a tenant-isolation policy plus an operator-write
  policy keyed on `app.is_operator`, mirroring migration 0008.

### F-08 · **Low** · Cross-run duplication of recommended actions (case-id instability)
- **Role:** Input/Boundary Fuzzer (boundary correctness).
- **Proof (file:line):** `core/triage/engine.py` — `_assemble_case` constructs a fresh `uuid4()` per
  run; the `unique(tenant_id, case_id, type, target_entity)` constraint in
  `db/migrations/0009_response.sql:26` therefore only de-dups within the same in-memory `case.id`.
  Re-running ingestion mints new action rows referencing the new `case_id`, while the persisted
  case row keeps its first-run `id` (see `save_case` `on conflict (tenant_id, dedup_key)`).
- **Impact:** action lineage and report versioning fragment per run. Not a confidentiality/integrity
  hole, but it inflates the audit trail and complicates UI.
- **Remediation:** make case ids stable across re-ingest — look up by `(tenant_id, dedup_key)` on
  `_assemble_case` and reuse the stored id when present. Then revisit the action `unique` key.

### F-09 · **Low** · Non-reversible "double-confirm" is by the same human, not a second human
- **Role:** AuthZ/AuthN Breaker (interpretation).
- **Proof (file:line):** `core/respond/gate.py:104–124` — `approve(..., confirm=True)` accepts the
  confirmation from the same approver; the portal UI's "I understand this is non-reversible"
  checkbox is a single-human gate.
- **Impact:** spec text "second explicit confirmation step" is met (an explicit confirm is
  required), but if the intent was a **two-person rule**, this is not enforced. For destructive
  actions like `quarantine_file`, a two-person rule is the industry norm.
- **Remediation:** add an optional per-tenant policy to require a second distinct human approver
  for non-reversible action types (state transitions become
  `pending_approval → primary_approved → approved`). Keep current behaviour as the default until
  product confirms.

### F-10 · **Info** · UNVERIFIED — "client API tokens stored encrypted at rest" (CLAUDE.md §7)
- **Role:** Crypto & Data-at-Rest Reviewer.
- **Status:** UNVERIFIED — not applicable in the current codebase. No per-tenant secrets are
  persisted today (`tenant_provider_config` holds provider name + allowed destinations + timeout
  only). Server-side creds — `ANTHROPIC_API_KEY`, `AZURE_CLIENT_SECRET`, `AWS_EXTERNAL_ID` — are
  env-injected `SecretStr` (in-memory) and not written to disk by us. Phase 8's write connectors
  documented their live paths as `pragma: no cover`, so no client write tokens are stored.
- **Action:** when a live provider stores per-tenant credentials (Phase 8 follow-up), this becomes
  required — implement envelope encryption (Supabase Vault / a KMS) before that happens.

### F-11 · **Info** · UNVERIFIED — live network paths of new providers/write connectors
- **Role:** Adjudicator.
- **Status:** UNVERIFIED. The Azure OpenAI / Security Copilot / self-hosted providers and the
  Sentinel/AWS write connectors are documented sketches (`pragma: no cover`). Their *identity* and
  *residency binding* are verified (`tests/test_providers_residency.py`); their live behaviour will
  need integration tests against sandboxes before production.

---

## Verified guarantees (with runnable proofs)

| CLAUDE.md guarantee | Verified by |
| --- | --- |
| Tenant isolation enforced for **real API traffic** (authz + RLS) | `tests/test_api_isolation.py` (5 tests), `tests/test_security_audit.py::test_client_token_cannot_forge_tenant_via_query`, `tests/test_rls_isolation.py` |
| Prompt-injection defence on triage / investigation / report | Trusted task + delimited untrusted data block: `core/judgement/claude.py:152–172` (triage `<untrusted_alert_data>`), `core/investigate/engine.py:133–143` (investigation), `core/judgement/claude.py:175–187` + `core/judgement/prompts.py REPORT_SYSTEM` (report `<untrusted_case_facts>`). Tool dispatch is an allowlist with stripped `tenant_id`: `core/investigate/tools.py:111–124`. Tested: `tests/test_investigate_tools.py`, `tests/test_investigate_loop.py`, `tests/test_report_enrich.py` |
| Human approval gate — the AI / engine **can never** approve | `core/respond/gate.py:89–101` + `tests/test_respond_gate.py::test_ai_can_never_approve` + `tests/test_security_audit.py::test_gate_rejects_client_approver_with_engine_subject` + `tests/test_security_audit.py::test_engine_identity_cannot_approve_via_api` |
| Untrusted content cannot trigger or approve an action | No code path passes alert/investigation text into `approve()`; the only call sites are `api/routes.py:421,475` which build the `Approver` from the verified principal (`is_human=True`, role from JWT). Recommendations only ever transition to `pending_approval` (`core/respond/actions.py:96`). |
| Non-reversible actions require an explicit second confirmation | `core/respond/gate.py:122–125` + `tests/test_respond_gate.py::test_non_reversible_requires_explicit_confirmation` + portal `tests/actions.test.tsx::test blocks a non-reversible approval until it is explicitly confirmed` |
| Agentic tools are read-only and hard tenant-scoped (no model-supplied tenant) | `core/investigate/tools.py:111–124` (allowlist + `tenant_id` stripped from arguments) + `tests/test_investigate_tools.py::test_tools_are_hard_tenant_scoped` + bounded loop (`core/investigate/engine.py:85–122`) tested in `tests/test_investigate_loop.py` |
| Per-tenant provider residency: a tenant pinned to one destination can never reach another | `core/judgement/registry.py:77–96` (residency check + degrade-to-Null) + `tests/test_providers_residency.py::test_microsoft_only_tenant_never_reaches_anthropic` + `…::test_self_hosted_tenant_blocks_external_destinations` |
| Fail-safe resilience: provider failure degrades, never drops or auto-benigns | `core/judgement/resilient.py` (timeout / retry / circuit breaker) + `tests/test_resilient.py`, `tests/test_degraded_mode.py`, `tests/test_investigate_resilient.py`, `tests/test_security_audit.py::test_token_signed_with_wrong_secret_is_rejected` |
| Write-scope least-privilege: separate, opt-in, per-tenant, default-deny | `core/respond/executor.py:53–73` + `db/migrations/0009_response.sql:34–40` + `tests/test_respond_gate.py::test_execution_is_default_deny_without_a_write_grant` + `tests/test_respond_api_e2e.py::test_execution_is_default_deny_without_grant` |
| Kill-switch halts execution globally while recommendations flow | `core/respond/executor.py:62–63` + `tests/test_respond_api_e2e.py::test_kill_switch_halts_execution` |
| Idempotency: an executed action is not double-acted via the same call path | `core/respond/executor.py:55–57` + `tests/test_respond_gate.py::test_execution_runs_once_and_is_idempotent` (single-thread; concurrency limitation captured as F-01) |
| Audit log is append-only and covers sensitive actions | `db/migrations/0001_init.sql:97–103` (no UPDATE/DELETE policies) + `tests/test_api_audit.py::test_audit_is_append_only_via_api` + `tests/test_security_audit.py::test_audit_log_cannot_be_mutated_via_api`. Coverage: provider config, ingest/triage triggers, data access, action approve/reject/execute, residency blocks, feedback. |
| Feedback learning is strictly per-tenant (no cross-tenant) | `core/feedback.py` + `db/migrations/0010_feedback.sql` (RLS) + `tests/test_feedback.py::test_feedback_is_strictly_per_tenant` |
| No business logic in the portal; API is the only backend | `portal/lib/api.ts:35–41` (`apiBaseUrl` single base) + `portal/tests/api.test.ts::it ONLY ever calls the configured API base URL` + no `localStorage`/`sessionStorage` anywhere (grep clean) |
| Token never in client JS / localStorage | The login page POSTs once and the BFF route handler sets an httpOnly cookie: `portal/app/api/session/route.ts:30–38` |
| `.env` never committed; `.env.example` contains no secrets | `.gitignore` includes `.env`; `.env.example` only has development URLs and cookie names (no secret values) |

### Tooling output (verbatim summary)

- **pytest:** `200 passed in ~13s` (with audit tests).
- **vitest:** `28 passed in 1.6s`.
- **black --check:** clean (117 files).
- **ruff:** all checks passed.
- **pip-audit:** "No known vulnerabilities found".
- **npm audit:** 7 vulnerabilities (1 high, 6 moderate) — see F-02.

---

## Prioritised remediation plan

**Fix BEFORE connecting any real client:**

1. **F-01** (High) — atomic approve→execute via conditional UPDATE / RETURNING claim. The current
   race is the only path that could cause a destructive double-act, which is exactly the kind of
   incident the human gate is supposed to prevent. Test with a concurrency harness.
2. **F-02** (High) — upgrade Next.js out of the 14.2.x CVE cluster. The portal does not currently
   expose obvious exploitation paths for some of these, but a security product shouldn't ship a
   framework with public CVEs.
3. **F-04** (Medium) — split threat-intel egress from the judgement provider's destination. This is
   a small, surgical change with a per-tenant TI flag + a separate `DataDestination.external_ti`.
4. **F-03** (Medium) — validate `?next=` on login (same-origin relative paths only).
5. **F-05** (Medium) — enforce JWT secret length + algorithm allowlist at `Settings` validation
   time, so a misconfigured deploy fails startup instead of accepting forgeable tokens.

**Next pass (post-launch hardening):**

6. **F-07** (Low) — add RLS to `tenant_provider_config` and `response_grants` for defence-in-depth.
7. **F-06** (Low) — add an IP-keyed coarse rate limiter (or document the WAF requirement).
8. **F-08** (Low) — stable case ids across re-ingest.
9. **F-09** (Low) — implement an opt-in two-person rule for non-reversible action types.

**Tracked, not yet actionable:**

- **F-10, F-11** become required when the live provider paths and per-tenant client tokens land.

---

## Top Critical / High issues (one-line each)

- **F-01 (High):** race condition in approve→execute allows concurrent double-act.
- **F-02 (High):** portal Next.js 14.2.35 has 7 known CVEs; upgrade required.

## Guarantees that could NOT be fully verified

- **F-10** Client tokens encrypted at rest — not applicable today (no per-tenant secrets stored).
- **F-11** Live network paths of the new providers/write connectors are `pragma: no cover` and
  need sandbox integration tests before production rollout.
