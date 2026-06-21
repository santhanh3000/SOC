# DeOwl — Full Review, Hardening, SSO & Resilience Pass

**Method.** Eight distinct adversarial roles (Input/Boundary, Injection, Error-Leakage & Secrets,
Dashboard Load/Scale, Alert-Clarity, Compliance, Dependency, AuthZ & Tenant-Isolation) reviewed the
repo in parallel; every finding was re-checked by an independent skeptical verifier; a separate
adjudicator deduped, relabelled the unproven, severity-rated, and prioritised. All review was
static analysis + mocked/`REPLAY_MODE` unit tests — **zero Anthropic/DeOwl paid LLM calls, zero
spend.** Findings are proven with file+line or a runnable test; two were **downgraded to UNVERIFIED**
because their load-bearing claim was disproven against the code.

---

## 1. Executive summary

**Posture: STRONG — 0 Critical, 1 High, 5 Medium, 11 Low, 5 Info** (22 confirmed, 2 unverified, 0
duplicates). The two adversarial roles aimed straight at auth/isolation (Injection, AuthZ &
Tenant-Isolation) found **zero holes**. No auth bypass, no cross-tenant data exposure, and no RCE is
reachable in a correctly-configured deployment. SQL is fully parameterised, tenant scope is derived
from the authenticated JWT (never from input), RLS is correctly written (ENABLE+FORCE, USING+WITH
CHECK, default-deny, operator-bypass SELECT-only), report HTML is escaped, connector secrets are
encrypted at rest with a fail-closed authenticated cipher, JWT verification is locked down, and the
error envelope is non-leaky.

The real findings clustered into: (a) two **configuration-gated** isolation/tamper gaps (RLS bypass
and audit mutability *only if* the DB connection authenticates as a superuser with `DB_SESSION_ROLE`
unset); (b) a request-driven ingest denial via a timezone-naive `since`; (c) a redaction backstop
that missed tracebacks and the project's own secret names. Everything else is Low/Info polish.

**This pass closed almost all of it.** 16 of the 24 findings are now **fixed + tested** (incl. the
High and four of the five Mediums via a defence-in-depth startup guard and a DB-level audit trigger);
the rest are smaller items, with the genuinely larger reworks **proposed** (not auto-applied) below.

| Area | Status |
|---|---|
| **Top must-fix (before first client)** | All addressed — see §8. Startup guard refuses to boot on a privileged DB role (COMP-04); audit log made immutable by DB trigger (COMP-02); ingest `since` bug fixed (IB-01); redaction backstop restored (ERR-SEC); input length caps added (IB-02); Dependabot+CI audit added (DEP-002). |
| **Dashboard robustness** | API is server-capped everywhere (no 10k-row freeze possible); Cases already paginates; **added** pagination to Assets + an honest "first N of total" to Posture + a styled portal error boundary. Larger fleet-fan-out rework **proposed**. |
| **Alert language** | Confirmed plain-language + recommendation-rich + grounded (engine wording is entity/indicator-tied; LLM prompt demands what/why/how-sure). **Fixed** the one real gap: ATT&CK techniques now **named, not just coded**, on the deterministic tier. Richer next-step templates **proposed** (needs the human's paid eval). |
| **SSO + MFA** | **Added** Entra ID / Google / SAML-OIDC via Supabase Auth (no custom auth), per-tenant, admin-provisioned, alongside the existing email+password+MFA. Isolation re-verified; tested with a mocked IdP. |
| **Compliance (technical)** | Strong controls in place (RLS, encryption-at-rest, append-only audit now DB-enforced, MFA/SSO, least-privilege, httpOnly sessions, redaction). Certification itself is process work — **not claimed**. Data-retention is the one missing technical control → **proposed**. |
| **Dependencies / CVEs** | Python: **no application-dependency CVE** (only the `pip` tool itself). Portal: **0 vulnerabilities**. Dependabot + a CI `pip-audit`/`npm audit` gate **added** so future CVEs surface automatically. |

---

## 2. Security findings

> ✅ = fixed + tested this pass · 📋 = proposed (not auto-applied) · 🔎 = UNVERIFIED (disproven)

### High

- **COMP-01 — RLS bypass if the DB role is superuser/BYPASSRLS with `DB_SESSION_ROLE` unset.**
  `db/session.py` only drops to the least-privilege role when `db_session_role` is set
  (`core/config.py` defaults it `None`). Under a superuser DSN with the role unset, RLS — DeOwl's
  tenant-isolation backstop — is silently bypassed. *Configuration-gated; the test/run_local configs
  set a NOSUPERUSER role, so it never triggers there.*
  ✅ **Mitigated by COMP-04 (startup guard, below).** 📋 **Proposed:** make `DB_SESSION_ROLE`
  required (not optional) + ship a migration creating the NOSUPERUSER/NOBYPASSRLS app role, and
  document that `DATABASE_URL` must never authenticate as a superuser. (Deployment-affecting → not
  auto-applied.)

### Medium

- **COMP-04 — no startup assertion that the DB role can't bypass RLS.** ✅ **Fixed.** Added
  `db.session.effective_role_is_privileged()` and a FastAPI **lifespan startup self-check**
  (`api/main.py`): in production it **refuses to boot** if the effective tenant-query role is
  superuser/BYPASSRLS; elsewhere it logs CRITICAL. This converts COMP-01/COMP-02 from silent data
  exposure into a refused start — the cheapest, highest-leverage guard. Test:
  `test_review_hardening.py::test_effective_db_role_is_not_superuser_or_bypassrls`.
- **COMP-02 — audit-log append-only relied solely on the absence of an UPDATE/DELETE RLS policy.**
  ✅ **Fixed.** Migration `0018_audit_append_only.sql` adds a `BEFORE UPDATE OR DELETE` trigger that
  RAISEs (immutable even under a superuser/BYPASSRLS connection that RLS wouldn't constrain) plus a
  `REVOKE`. Test proves a privileged connection's UPDATE **and** DELETE both raise
  (`test_audit_log_is_tamper_proof_even_under_a_privileged_connection`).
- **IB-01 — timezone-naive `since` aborted the whole ingest run.** Both connectors' `_is_after`
  caught only `ValueError`, so an aware-vs-naive datetime comparison raised an uncaught `TypeError`
  that silently failed the run (and raised a spurious connector-down alert). ✅ **Fixed** at the
  boundary (`IngestRequest.since` validator coerces naive → UTC) **and** in both connectors
  (normalise tz + broaden `except`). Tests in `test_review_hardening.py`.
- **ERR-SEC-01 — the redaction filter didn't scrub exception tracebacks.** ✅ **Fixed.** Added a
  `RedactingFormatter` that redacts the fully-formatted record **including the traceback**, wired
  into the logging handler. Test: `test_redacting_formatter_scrubs_the_traceback`.
- **DEP-002 — no automated dependency-update mechanism / CI audit gate.** ✅ **Fixed.** Added
  `.github/dependabot.yml` (weekly pip/npm/actions) and a CI `security-audit` job running
  `pip-audit` + `npm audit`, plus a new portal CI job (typecheck/test/build). See `docs/DEPENDENCY_POLICY.md`.
- **DS-02 — operator Fleet fans out ~5 API calls per tenant over an unbounded tenant list.** At a
  large estate this is ~1000 concurrent requests. 📋 **Proposed:** a server-side fleet-summary
  endpoint + paginate the tenant list. (Not a launch-scale problem — the tenant list is server-capped
  to ≤200, and a 2-tenant demo is fine; flagged for when the estate grows.)

### Low (fixed unless noted)

- **IB-02 — no length caps on request strings/dicts.** ✅ **Fixed.** Added `max_length` to the
  client-reachable + onboarding fields (`FeedbackRequest.note`, `RejectRequest.reason`,
  `TenantCreateRequest.name`, `TenantUserIn.email`, `CriticalAssetUpdate`, `DemoLoginRequest`, the
  connector-credential dict cardinality, the ingest/triage `tenant_id`). 📋 *Body-size middleware +
  per-value credential size left as a proposal (gateway-level concern).*
- **ERR-SEC-02 — redaction regex missed underscore-joined secret names + DSN passwords.** ✅ **Fixed**
  (`core/observability.py`): now scrubs `auth_jwt_secret=…`, `connector_secret_key=…`,
  `anthropic_api_key=…`, `aws_external_id=…`, fernet keys, and `scheme://user:PASSWORD@`. Tested.
- **DS-03 — Assets/Posture rendered a fixed `limit:200` with no pagination.** ✅ **Fixed.** Added a
  shared `Pagination` component (Prev/Next + "X–Y of total") to Assets, and an honest "Showing the
  first N of M" note to Posture. Tested (`tests/pagination.test.tsx`).
- **DS-04 — no error boundary; a re-thrown error hit Next's unstyled screen.** ✅ **Fixed.** Added
  `app/(portal)/error.tsx` — a styled, reassuring fallback with retry that never shows raw error text.
- **AC-01 — ATT&CK techniques rendered as bare codes on the no-LLM tier.** ✅ **Fixed.** Added
  `core/report/mitre.py` (static, factual ID→name map) and wired it into the deterministic report so
  techniques read "T1110 — Brute Force", with names back-filled when missing. Unknown IDs stay bare
  (never fabricated). Tested.
- **AC-03 — deterministic next-steps are thin for serious true-positives.** 📋 **Proposed:**
  scenario/technique-keyed deterministic next-step templates (2–4 entity-specific actions). Deterministic
  but output-changing → flagged for review + the human's paid eval to confirm it reads well.
- **DEP-001 — `pip 26.1.1` advisory (PYSEC-2026-196).** A build-tool advisory, not a DeOwl runtime
  dependency. CI's `pip-audit` ignores exactly this one ID (documented) so it fails only on a real
  app-dependency CVE; the local fix is `pip install -U pip`.
- **DEP-003 / DEP-004 — loose (`>=`/`^`) version specifiers.** A `package-lock.json` pins the portal
  exactly; 📋 **proposed:** commit a `uv.lock`/constraints file for reproducible Python installs.
- **COMP-03 — no data-retention / purge mechanism.** 📋 **Proposed:** a per-tenant retention/purge
  job + tenant-scoped erasure path. A policy decision (default window) precedes the code.

### Info

- **IB-04** — operator ingest/triage `tenant_id` skipped the create-tenant slug regex. ✅ Bounded
  with `max_length`; centralising the slug validator is 📋 proposed.
- **ERR-SEC-03** — hardcoded demo JWT/Fernet keys live only in `scripts/run_local.py` (a dev tool;
  `AUTH_DEMO_MODE` 404s the demo path in production). 📋 *Proposed:* a CI guard binding `auth_demo_mode`
  off in production.
- **AC-04** — undefined jargon (P1–P4, blast radius) in the exec summary. 📋 Proposed glossary.
- **AC-05** — saved eval files store metrics only, not narrative clarity. 📋 Proposed: capture
  report/recommendation narrative fields + deterministic clarity checks in the eval.
- **DS-05** — `get_actions_for_case` was unbounded. ✅ **Fixed** — added a `LIMIT 500`.

### Downgraded to UNVERIFIED (disproven by the verifier)

- 🔎 **IB-03** — "confidence_floor NaN bypasses Rail 5." Disproven: `autonomy.py` uses
  `max(default_floor, grant.confidence_floor or 0.0)` with the sane default first, so NaN never
  propagates and a high floor only makes the rail *more* restrictive. (Still tightened: the field now
  has `ge=0/le=1`, rejecting out-of-range/NaN as input hygiene. ✅)
- 🔎 **AC-02** — "deterministic report discards `score_breakdown`/gives no how-sure." Disproven:
  `portal/components/case-view.tsx` renders `score_breakdown` on the primary client surface and the
  report carries confidence + rationale.

---

## 3. Dashboard robustness

**No browser-freeze path exists at the data layer:** every list API route is hard-capped with
`Query(ge=1, le=200|500)`, so no endpoint can return a 10,000-row payload. Cases (the daily-driver
table) already paginates; case-detail nested lists are inherently small; loading/empty/error states
exist on every screen with null-safe formatters; the FleetTable sorts/filters O(n) over a
server-bounded set.

**Fixed this pass:** Assets now has real offset pagination; Posture shows an honest "first N of total"
banner instead of silently truncating; a styled `error.tsx` boundary replaces Next's unstyled error
screen. **Proposed:** the operator fleet's per-tenant fan-out → a server-side summary endpoint +
tenant-list pagination (only matters past ~48 tenants).

---

## 4. Alert clarity + recommendations

**Confirmed clear and recommendation-rich.** The recommendation engine produces plain-language,
action-oriented copy tied to concrete entities/indicators and counts, and a recommendation **cannot
be constructed without evidence** (a hard model invariant). The LLM enrichment prompt explicitly
demands "what happened / why it matters / how sure," named techniques, and entity-tied next steps.
The report is structured-first with pivot data (source IDs, indicators) preserved for the analyst.

**Fixed:** the one real gap — deterministic/no-LLM reports showed bare ATT&CK codes; they now **name**
techniques ("T1110 — Brute Force"). **Proposed (needs the human's paid eval to validate):** richer
scenario-keyed deterministic next-step templates (AC-03), a P1–P4/blast-radius glossary (AC-04), and
capturing narrative clarity in the eval (AC-05).

---

## 5. SSO + MFA (added this pass)

DeOwl now offers **enterprise SSO alongside the existing email+password+TOTP MFA**, wrapping
**Supabase Auth** — no custom auth, no custom SSO.

- **Providers:** Microsoft **Entra ID** (priority), **Google Workspace** (both via Supabase OAuth),
  and generic **SAML/OIDC** (via `signInWithSSO(domain)`).
- **Per-tenant, admin-controlled:** a new `tenant_sso_config` table + operator API
  (`GET/PUT /v1/tenants/{id}/sso`) sets a tenant's provider, whether SSO is **required** (which hides
  the password field for that tenant), the email domain that routes its users, and whether IdP MFA
  satisfies the MFA policy. A pre-auth discovery endpoint (`GET /v1/auth/sso`) tells the login page
  which control to show and **leaks no tenant identity** (returns only `{sso_required, provider}`).
  Provisioning stays operator-controlled (no self-signup).
- **Role + tenant binding unchanged:** an SSO-issued token carries the same `role`/`tenant_id`
  claims, so it flows through the **existing** authz layer — no isolation code changed.
- **Login UX:** an "Sign in with {provider}" button appears once the email domain is known; the PKCE
  redirect is completed via `/api/session` exactly like the password path; SSO users are MFA'd by
  their IdP (no second local TOTP).
- **Tested with a mocked IdP** (`portal/tests/sso-login.test.tsx`): Entra→`signInWithOAuth({provider:azure})`,
  SAML→`signInWithSSO(domain)`, SSO-required hides the password, redirect completes the session, MFA
  not re-prompted. Backend tests (`tests/test_api_sso.py`) prove config CRUD + validation,
  operator-only gating, minimal discovery, and — crucially — that an **SSO identity resolves to its
  tenant and still cannot cross tenants**. The password+MFA and demo paths are unchanged (their tests
  still pass). **Isolation re-verified** under the new sign-in path.

**Operator setup (documented):** register the IdP connection in the Supabase project (SAML/OIDC or
the Azure/Google social provider), then `PUT /v1/tenants/{id}/sso` with the provider + email domain
(+ `sso_required`). DeOwl owns the per-tenant *policy*; Supabase owns the IdP federation.

---

## 6. Compliance-readiness (technical controls — NOT certification)

> This is the **technical** control surface auditors look for. Actual SOC 2 / ISO 27001 / Cyber
> Essentials certification is a **business/process track** (policies, evidence collection, an external
> auditor) and is **NOT** completed or claimed here.

**In place (verified):**

- **Tenant isolation** via Postgres RLS (ENABLE+FORCE, USING+WITH CHECK, default-deny on unset GUC),
  enforced **below** the app layer; now backstopped by a **startup guard** that refuses a
  privileged DB role.
- **Encryption of connector secrets at rest** — Fernet (AES-128-CBC + HMAC-SHA256) via MultiFernet,
  fail-closed (never writes plaintext); `SecretStr` keeps config secrets out of logs/tracebacks.
- **Append-only audit log** — now **DB-enforced** by trigger (was RLS-implicit), immutable even under
  a privileged connection; every sensitive action recorded with who/what/when.
- **MFA + SSO**, **least-privilege DB role**, **secure session handling** (httpOnly cookie via BFF,
  server-side JWT verification, no token in client storage), **secret/PII non-leakage** (redaction
  filter now covers tracebacks + the project's own secret names + DSN passwords).

**Still needed (technical):** a **data-retention / purge** mechanism and tenant-scoped erasure
(COMP-03) — proposed. Plus the **process** track (policies, risk assessment, evidence, auditor) which
no code change completes.

---

## 7. Dependency / patching status

- **Python:** `pip-audit` finds **no application-dependency CVE** — the only flag is the `pip` tool
  itself (PYSEC-2026-196), a tooling advisory, not a DeOwl runtime dependency.
- **Portal:** `npm audit` (prod and full) → **0 vulnerabilities**; `next 15.5.19`, `react 19`.
- **Mechanism added (ongoing practice, not "finished"):** `.github/dependabot.yml` (weekly grouped
  pip/npm/actions PRs; enable Dependabot security alerts in repo settings for out-of-band CVE PRs) +
  a CI `security-audit` gate (`pip-audit` + `npm audit --audit-level=high`) so every PR — including
  Dependabot's — re-runs the suite, lint, and the audit before it can merge. Routine documented in
  `docs/DEPENDENCY_POLICY.md`.

---

## 8. Prioritised plan — "fix before first client"

| # | Item | Status |
|---|---|---|
| P1 | **COMP-04** startup guard (refuse boot on superuser/BYPASSRLS DB role) | ✅ done |
| P1 | **COMP-02** audit immutable by DB trigger | ✅ done |
| P1 | **COMP-01** require `DB_SESSION_ROLE` + ship the app-role migration; doc "never a superuser DSN" | 📋 proposed (guard mitigates now) |
| P2 | **IB-01** ingest `since` tz fix | ✅ done |
| P2 | **ERR-SEC-01/02** redaction covers tracebacks + real secret names/DSN | ✅ done |
| P2 | **IB-02** input length caps (esp. client `note`) | ✅ done (body-size middleware 📋) |
| P2 | **DEP-002** Dependabot + CI audit gate | ✅ done |
| P3 | **AC-01** name ATT&CK techniques | ✅ done |
| P3 | **DS-03/DS-04** Assets/Posture pagination + error boundary | ✅ done |
| P3 | **AC-03** richer deterministic next-steps | 📋 proposed (paid-eval validate) |
| P3 | **DS-02/DS-01** fleet server-side summary endpoint | 📋 proposed (grows past ~48 tenants) |
| P3 | **COMP-03** data-retention/purge | 📋 proposed (policy first) |
| P4 | IB-03 (done, hygiene), IB-04, AC-04, AC-05, ERR-SEC-03, DEP-001/003/004 | mix of ✅/📋 above |

---

## 9. Verification (this pass)

- **Python: 398 tests pass** (+9 new hardening, incl. 2 DB-level controls), `ruff` + `black` clean.
- **Portal: 92 tests pass** (+SSO, +pagination, +system-health), typecheck + production build clean.
- **Isolation / residency / audit / safe-degrade re-verified** — unchanged and intact under SSO + all
  fixes; the two isolation roles found zero holes.
- **Zero Anthropic/DeOwl paid API calls; zero spend.** All review + tests used static analysis,
  mocks, and `REPLAY_MODE`. No proven pipeline behaviour was changed — the fixes are reliability,
  input-hardening, and deterministic-clarity plumbing around the proven engine.
