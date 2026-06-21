# OwlSOC — Security-Posture Audit (vs OWASP + industry-standard SaaS controls)

**Question this answers:** *Is OwlSOC's security posture at the industry standard expected of a
security product, and what (if anything) needs amending?*

**Method.** This is the high-level posture verdict, synthesised from this session's exhaustive
adversarial gap hunt — 10 distinct adversarial finder roles (AppSec/OWASP, multi-tenant isolation,
auth/session/SSO, input/injection, secrets/crypto/config, resilience/integrity, pipeline/logic/gate,
dependency/supply-chain, frontend robustness, "what's-missing" gap-finder) + per-finding adversarial
verification + an independent skeptical adjudicator (38 agents) — recorded in full in
[`OWLSOC_GAP_HUNT.md`](OWLSOC_GAP_HUNT.md). Every load-bearing fact carries a file+line or a runnable
test; unproven items are quarantined as **UNVERIFIED**. **No Anthropic API calls; no spend** — static
analysis, `pip-audit` / `npm audit`, and `REPLAY_MODE`/mocked tests only.

**Honest framing.** This is a **control-posture** assessment, **not** a certification or compliance
claim. Nothing here asserts OwlSOC is "compliant" or "certified" against SOC 2 / ISO 27001 / Cyber
Essentials (see §7).

**Currency.** Refreshed against the current code, which now includes the **outbound email-alerts**
feature and the gap-hunt fixes applied this session (open-redirect, production docs-gating, denial
logging, report-only CSP, backup runbook). It supersedes the earlier draft of this file.

---

## 1. Executive verdict

### Posture: **AT INDUSTRY STANDARD — with two medium defence-in-depth items to close (proposed) and a short fast-follow list**

The load-bearing guarantees are strong and were re-verified independently (not taken on the
reviewers' word), against the current code:

- **Tenant isolation is dual-enforced** — server-side `resolve_tenant`
  ([api/auth.py:140](api/auth.py:140)) **and** Postgres RLS that is both `ENABLE`d **and** `FORCE`d on
  all tenant-data tables (14 core + the 2 email tables, [0001_init.sql](db/migrations/0001_init.sql)
  … [0019_email_alerts.sql](db/migrations/0019_email_alerts.sql)). `FORCE` binds even the table owner,
  so the classic owner-bypass does not exist for tenant data. Cross-tenant reads by guessed UUID
  return 404 (`test_api_isolation`).
- **The human-approval gate, autonomy master-switch (off by default + 8 fail-closed rails), residency
  enforcement, fail-closed JWT, secret/PII redaction, and the append-only audit log all hold** under
  live tests.

The one **High** the hunt surfaced — an open-redirect on the login `next` parameter — **is fixed this
session**, with a regression test. There is **no Critical or High open finding**, **no present
tenant-isolation break, and no auth bypass.** What remains between "at standard" and "fully
hardened" is a small set of defence-in-depth / maturity items.

| Severity | Open | Resolved this session |
|---|---|---|
| Critical | 0 | — |
| High | 0 | 1 (open-redirect) |
| Medium | 2 *(both proposed-with-diff)* | 3 (denial logging, portal headers/CSP, docs exposure) |
| Low / Info | fast-follow list (§6) | 1 (docs exposure) |
| UNVERIFIED | 3 | — |

**Top open risks (both Medium; neither currently exploitable — defence-in-depth):**

1. **`AUTHZ-CONFIG-RLS-01`** — the per-tenant **config** tables (`response_grants`, `autonomy_grants`,
   `critical_assets`, `tenant_provider_config`) have **no RLS** and are read via a raw `connect()`;
   isolation rests **solely** on the app layer. These govern *when OwlSOC may act* and *which assets
   are protected* — safety-sensitive config, asymmetric to the FORCE-protected data tables.
   **PROPOSED with diff** (not applied): naive per-tenant RLS would break the **pre-auth**
   `find_sso_by_domain` SSO discovery and every `connect()`-based config read, so it needs a
   repository-routing change + full-suite validation. `tenant_sso_config` is deliberately excluded.
2. **`DATA-RETENTION-01`** — no tenant-deletion / data-purge path (GDPR Art. 17 / CCPA). **PROPOSED
   with diff** (not applied): a hard-delete endpoint is destructive and needs explicit sign-off.

---

## 2. OWASP Web Top 10 (2021) — item by item

| Item | Posture | Proof / gap |
|---|---|---|
| A01 Broken Access Control | **Strong** | Dual app+RLS isolation; `resolve_tenant` 403; operator cross-tenant read only via `app.is_operator` GUC (0008). `test_api_isolation` 5/5. |
| A02 Cryptographic Failures | **Strong** | Fernet/MultiFernet at rest ([crypto.py:55](core/secrets/crypto.py:55)); secrets `SecretStr`; API exposes only a sha256[:16] fingerprint. |
| A03 Injection | **Strong** | SQL fully parameterised; the only f-string interpolation is a hardcoded column allowlist ([repository.py:136](db/repository.py:136)); `SET LOCAL ROLE` via `sql.Identifier`; HTML escaped; prompt fencing. |
| A04 Insecure Design | **Strong** | Default-deny rails (kill-switch, write-grants, autonomy, email egress all off by default); AI≠approver ([gate.py:89](core/respond/gate.py:89)). |
| A05 Security Misconfiguration | **Strong** *(was Adequate)* | Opaque 500s; validation drops raw input; prod fail-closed boot guards; API+portal headers. **Fixed:** interactive docs (`/docs`,`/redoc`,`/openapi.json`) now production-gated; portal CSP shipped report-only. |
| A06 Vulnerable Components | **Strong** | `pip-audit` clean (hash-pinned, `--require-hashes`); `npm audit` clean. |
| A07 Identification & Auth Failures | **Strong** | JWT alg pinned HS256, `exp` required, fail-closed 503 when secret unset ([auth.py:55](api/auth.py:55)); generic 401s; pre-auth rate-limited; demo-auth `hmac.compare_digest`, 404 in prod; MFA+SSO via Supabase. |
| A08 Software & Data Integrity | **Strong** | Hash-pinned installs; audit log immutable (REVOKE + BEFORE UPDATE/DELETE trigger, [0018](db/migrations/0018_audit_append_only.sql)); reports append-only. |
| A09 Logging & Monitoring | **Strong** *(was Adequate)* | Immutable audit + actor attribution; secret/PII redaction; operator alerts; Sentry scrubbing. **Fixed:** access-control denials (401/403/429) now logged ([errors.py:38](api/errors.py:38)). Burst-alerting = fast-follow. |
| A10 SSRF | **Strong** | No request/ingested-content-controlled outbound URL; connector endpoints operator-config only; residency egress allowlist; SSO domain in parameterised SELECT. |

## 3. OWASP API Security Top 10 (2023) — item by item

| Item | Posture | Proof / gap |
|---|---|---|
| API1 BOLA | **Strong** | Object tenant from principal, never input; reads under `tenant_transaction` → RLS blocks UUID guessing (404). |
| API2 Broken Authentication | **Strong** | Pinned/exp/fail-closed JWT; strict Bearer parse; every `/v1` route depends on a rate-limited principal gate. |
| API3 BOPLA / mass assignment | **Strong** | Typed bounded Pydantic models; curated `*Out` responses; audit actor server-derived; **email residency fields operator-only (proven live + `test_residency_fields_are_operator_only`).** |
| API4 Unrestricted Resource Consumption | **Strong** *(one caveat)* | Per-principal + per-IP fixed-window limits; `limit`/`offset` bounded + pushed to SQL; DB timeout+breaker; email per-tenant hourly cap. *Caveat: no app-level request-body cap (UNVERIFIED, §5).* |
| API5 BFLA | **Strong** | `operator_principal` / `approver_principal` gates; respond gate re-checks role independently. |
| API6 Sensitive Business Flows | **Strong** | Containment multi-gated (human approval + write-grant + kill-switch + idempotency); autonomy off with 8 rails. |
| API7 SSRF | **Strong** | As A10. |
| API8 Security Misconfiguration | **Adequate** | API headers solid; CORS correctly N/A (server-side BFF). Portal CSP now report-only (enforcing = fast-follow). |
| API9 Improper Inventory | **Strong** | Single versioned `/v1`; docs now gated; pre-auth endpoints fenced/rate-limited. |
| API10 Unsafe 3rd-party Consumption | **Strong** | Ingested text fenced as untrusted data; provider outputs schema-validated; degrade-not-fabricate. |

---

## 4. Industry-standard control posture

| Control | Posture | Proof |
|---|---|---|
| Auth — MFA | **In place** | TOTP MFA via Supabase Auth; portal enforces the AAL step-up; demo path documents the simulated MFA. |
| Auth — SSO (OIDC/SAML) | **In place** | Per-tenant SSO policy (`tenant_sso_config`, 0017); Entra/Google/SAML-OIDC; `sso_satisfies_mfa`. |
| Least privilege (connectors) | **In place** | Read-only scopes; write/response is a separate, per-action, default-deny grant. |
| Least privilege (DB role) | **In place** | App runs as NOSUPERUSER/NOBYPASSRLS; production **refuses to boot** under a privileged role ([main.py:70](api/main.py:70)). |
| Encryption in transit | **In place** | HSTS on API + portal; TLS terminated at the edge; HSTS makes ownership explicit. |
| Secrets at rest | **In place** | Fernet/MultiFernet; fail-closed without `CONNECTOR_SECRET_KEY`; only ciphertext + fingerprint stored. |
| Tenant isolation | **In place (data) / partial (config)** | RLS ENABLE+FORCE on all data + email tables; **5 config tables lack RLS** (`AUTHZ-CONFIG-RLS-01`, proposed). |
| Immutable audit | **In place** | Append-only via REVOKE + trigger (0018); `test_audit_log_cannot_be_mutated_via_api`. |
| Secrets / key management | **In place / partial** | Env/secrets-manager only; MultiFernet key rotation supported; JWT-secret + Supabase-key rotation runbook = process effort (§7). |
| Dependency hygiene | **In place** | `pip-audit` + `npm audit` clean; hash-pinned `--require-hashes`; lockfiles committed. |
| Security headers | **In place** | X-Frame-Options DENY, nosniff, Referrer-Policy, HSTS on API + portal; **CSP report-only** added (enforcing = fast-follow). |
| CORS | **In place (N/A by design)** | Portal is a server-side BFF — the browser never calls the API directly, so no cross-origin API surface. |
| Rate limiting | **In place (per-instance)** | Per-principal + per-IP fixed-window (429). *Per-worker; a shared/edge limiter is the real control at scale (noted, not a defect).* |
| Input validation | **In place** | Bounded Pydantic models; errors never echo raw input; connector payloads normalised. |
| Error handling w/o leakage | **In place** | Opaque 500s + stable `{error:{type,message}}` envelope; no stack traces/internals to clients. |
| Backup / recovery posture | **In place (documented)** | Supabase backups + **new** [`docs/BACKUP_RESTORE.md`](docs/BACKUP_RESTORE.md) (RPO/RTO, restore steps, key-vs-DB separation). *Restore test before go-live = process.* |
| Logging / monitoring / alerting | **In place** | Immutable audit + operator alerts (exceptions, connector/scheduler/email failures); **denials now logged**; burst-alerting on auth spikes = fast-follow. |
| Data retention / deletion | **Missing** | No tenant-deletion / purge path (`DATA-RETENTION-01`, proposed). |

---

## 5. Findings

**Resolved this session (fixed + regression-tested):** open-redirect on login (High → `safeNext`,
`portal/lib/safe-next.ts` + `tests/safe-next.test.ts`); public API docs (→ production-gated,
`test_api_docs_are_disabled_in_production`); access-control denial logging
(`test_access_denials_are_logged`); portal security headers + report-only CSP; backup/restore runbook.
Full detail + diffs in [`OWLSOC_GAP_HUNT.md`](OWLSOC_GAP_HUNT.md) §3–4.

**Open (verified) — both Medium, both PROPOSED-with-diff (not applied):**

| ID | Sev | File:line | Proof | Remediation |
|---|---|---|---|---|
| AUTHZ-CONFIG-RLS-01 | Medium | [0011_autonomy.sql:17](db/migrations/0011_autonomy.sql:17), [0009_response.sql](db/migrations/0009_response.sql), [0003_judgement_layer.sql](db/migrations/0003_judgement_layer.sql) | These per-tenant config tables have no `enable/force row level security`; read via raw `connect()`. No present exploit (app layer scopes by `tenant_id`); the gap is the missing DB backstop. | Migration 0020 adds RLS to the 4 tables + routes their repository reads through `tenant_transaction`/`operator_transaction`; **excludes `tenant_sso_config`** (pre-auth `find_sso_by_domain`). Diff in GAP_HUNT §4; validate against full suite before merge. |
| DATA-RETENTION-01 | Medium | n/a (no endpoint) | No code path deletes a tenant's data on churn / GDPR request. | `DELETE /v1/tenants/{id}` (operator-only, typed confirmation, audit-before-delete, FK CASCADE). Diff in GAP_HUNT §4. Destructive → explicit sign-off. |

**UNVERIFIED (plausible, not proven with file+line/test — reported, not treated as fact):**
no app-level request-body-size cap; `asset_type` filter leaning on Pydantic enum coercion; connector
`credentials` dict allowing arbitrary (bounded, validated) keys. See GAP_HUNT §3.

---

## 6. Prioritised remediation plan

**Must-fix before first client**
1. ~~Open-redirect on login~~ — **done.**
2. ~~Denial logging~~ — **done** (logging); add burst-alerting (fast-follow).
3. **`AUTHZ-CONFIG-RLS-01`** — apply the proposed migration + repository routing; validate full suite.
4. **`DATA-RETENTION-01`** — implement the proposed tenant-deletion endpoint *if* holding EU/CA data at
   launch; else document + schedule a manual process.
5. ~~Backup/restore runbook~~ — **done**; now *test* a restore before go-live.

**Fast-follow**
- Flip portal CSP from report-only to enforcing after staging telemetry.
- Auth-anomaly (spike) alerting on 401/403/429; startup table-ownership guard; app-level body-size cap
  (sized to real connector payloads).

**Nice-to-have**
- Per-account lockout (if not fronted by an edge/WAF); SIEM/webhook export of OwlSOC's own audit log;
  server-side idle-session timeout; `security.txt`.

---

## 7. What this supports for compliance — and what stays a *process* effort

This is **control posture, not certification.** Many controls auditors look for are technically
present, which *supports* a future certification effort but does not constitute one:

- **Supports SOC 2 (Security/Availability/Confidentiality):** access control (RBAC + RLS), encryption
  at rest/in transit, immutable audit logging, change/dependency integrity (hash-pinned), monitoring
  + alerting, backup/recovery (now documented), and fail-closed config guards.
- **Supports ISO 27001 Annex A:** A.5/A.8 access control + least privilege, A.8.24 cryptography,
  A.8.15 logging, A.8.16 monitoring, A.5.30/A.8.13 continuity/backup.
- **Supports Cyber Essentials:** secure configuration (fail-closed guards, gated docs), access control
  (MFA/SSO), patch/dependency management (pinned + audited), boundary/headers.

**What remains a process effort, NOT a code change (and NOT claimed here):** the certification audits
themselves; written policies (information-security, access, incident-response, data-retention,
key-rotation, vendor-management); evidence collection over a monitoring period; a risk assessment +
SoA; a tested DR exercise; and signed DPAs / a published privacy notice. The two open code items
(config-table RLS, tenant-deletion) directly de-risk the access-control and data-retention controls
those frameworks expect.

---

## 8. Re-verification (post-change, with proof)

All guarantees confirmed against the current code after this session's fixes — none weakened:

| Guarantee | Status | Proof |
|---|---|---|
| Tenant isolation | ✅ | `test_rls_isolation` + `test_api_isolation` pass; isolation code unchanged. |
| Residency | ✅ | email egress default-deny; `test_email_alerts` / `test_providers_residency` pass. |
| Audit immutability | ✅ | `test_audit_log_cannot_be_mutated_via_api` passes; denial logging is additive, not a mutation. |
| Human-approval gate | ✅ | `test_no_path_exists_to_execute_an_action_without_human_approval` + gate tests pass. |
| No-autonomy | ✅ | `test_autonomy*` pass (master switch off; deterministic tier blocked). |
| Safe-degrade | ✅ | resilience + email-failure tests pass. |
| Auth (MFA/SSO, fail-closed) | ✅ | `test_api_auth` / `test_security_audit` auth tests pass; live: all `/v1` → 401 unauth, forged/`alg=none` → 401. |
| No secret leakage | ✅ | `test_validation_422_does_not_echo_submitted_secret` passes; denial log uses the generic `exc.detail`. |
| Auth-required | ✅ | every `/v1` endpoint 401 unauthenticated; only `/health` public by design. |

**Suites & deps (fresh this pass):** **447 Python** + **95 portal vitest** pass; `pip-audit` and
`npm audit` report **no known vulnerabilities**; ruff/black/tsc clean. **Zero Anthropic API calls /
zero spend.**

---

## 9. Scope & honesty notes

- **No live LLM execution** (credit rule): triage/investigation/report quality and the LLM degrade
  path are assessed by code-trace + replay tests, not a live model run.
- **The two open Medium findings are deliberately *proposed*, not applied** — one (config RLS)
  because a naive change breaks pre-auth SSO discovery; one (tenant deletion) because it is
  destructive. Both ship as reviewed diffs in [`OWLSOC_GAP_HUNT.md`](OWLSOC_GAP_HUNT.md) §4.
- **Three input-boundary items remain UNVERIFIED** and are reported as such, never as fact.
- This document is a **posture assessment**, not a certification or a guarantee of security.
