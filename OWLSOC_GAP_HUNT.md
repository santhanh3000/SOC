# OwlSOC — Comprehensive Gap, Security & Vulnerability Hunt

**Date:** 2026-06-12  **Scope:** the whole repository — last deep review before real clients.
**Method:** 10 distinct adversarial finder roles + per-finding adversarial verification + an
independent skeptical adjudicator (38 agents), grounded by deterministic recon (pip-audit, npm audit,
live unauthenticated/forged-token probes, prod-guard inspection, full test suite).
**Constraints honoured:** **zero Anthropic API calls / zero spend** (static analysis + tests +
dependency audits + live `REPLAY_MODE` only); every reported finding carries a file+line or a runnable
test, and anything unproven is listed separately as **UNVERIFIED**.

---

## 1. Executive summary

**Verdict: architecturally sound and at industry standard on every core guarantee — with one HIGH
open-redirect and a short list of operational/maturity gaps to close before the first client.** The
adversarial hunt confirmed the platform's hard guarantees hold under attack (tenant isolation,
human-approval gate, no-autonomy, safe-degrade, append-only audit, fail-closed auth), and reduced a
large finder pool to **6 distinct real findings** after verification refuted 14 candidates and
quarantined 3 as unverified.

**This session fixed 5 of them directly** (the highest-severity included) and **proposes the 2 that
are genuinely risky to apply blind** (one strengthens isolation but breaks pre-auth SSO if done
naively; one permanently deletes data). No safety guarantee was weakened — all re-verified green.

### Severity counts (final, adjudicated + reconciled with recon)

| Severity | Count | Disposition |
| --- | --- | --- |
| Critical | 0 | — |
| High | 1 | **Fixed** (open-redirect) |
| Medium | 5 | 3 fixed, 2 proposed-with-diff |
| Low / Info | 1 | **Fixed** (docs exposure) |
| UNVERIFIED | 3 | listed separately, not acted on as fact |

### Must-fix-before-first-client (adjudicator's list) → status

1. **Open-redirect on login `next`** (HIGH) — ✅ **FIXED** + regression test.
2. **Access-control denial logging** (401/403/429) — ✅ **FIXED** (logging) + test; burst-alerting proposed.
3. **RLS backstop on 5 config tables** — ⏸ **PROPOSED with diff** (risky: naive RLS breaks pre-auth SSO discovery; needs a repository-routing change + full-suite validation).
4. **GDPR/tenant-churn data deletion** — ⏸ **PROPOSED with diff** (destructive: a hard-delete endpoint; must not be applied without explicit sign-off).
5. **Backup/restore + RPO/RTO runbook** — ✅ **FIXED** (`docs/BACKUP_RESTORE.md` written).

Plus, from recon: **interactive API docs were public** (`/docs`, `/redoc`, `/openapi.json` → 200) — ✅ **FIXED** (production-gated) + test.

### Top "what's-missing" gaps (present vs missing)

**Present (17 mature controls verified):** dual app+RLS tenant isolation, append-only audit, the
human-approval gate, no-autonomy-by-default with 8 rails, safe-degradation, JWT (pinned/exp/fail-closed),
MFA+SSO, rate limiting, secrets-at-rest, log/Sentry redaction, residency enforcement, operator alerting,
input validation, hash-pinned dependencies, security headers, startup config validation, RLS-isolated
outbound email.

**Missing (prioritised):**
- *must-fix:* config-table RLS backstop; denial logging *(both now addressed — denial logging fixed, config-RLS proposed)*; GDPR deletion path *(proposed)*; backup/restore runbook *(written)*.
- *fast-follow:* enforced CSP *(report-only now shipped)*; auth-anomaly (burst) alerting; startup table-ownership guard (prior P5); per-account lockout (current per-IP limit adequate for launch).
- *nice-to-have:* SIEM/webhook export of OwlSOC's own audit log; server-side idle-session timeout; `security.txt` / disclosure policy.

---

## 2. OWASP assessment (item by item, with proof)

### OWASP Web Top 10 (2021)

| Item | Posture | Proof |
| --- | --- | --- |
| A01 Broken Access Control | **Strong** | Dual enforcement: `resolve_tenant` 403 (api/auth.py:140) + RLS ENABLE+FORCE on 14 data tables + 2 email tables; operator cross-tenant read via `app.is_operator` GUC (0008). `test_api_isolation` 5/5 pass. |
| A02 Cryptographic Failures | **Strong** | Fernet/MultiFernet (core/secrets/crypto.py:55); all secrets `SecretStr`; API returns only a sha256[:16] fingerprint, never plaintext. |
| A03 Injection | **Strong** | All SQL parameterised; the only f-string interpolation is a hardcoded column allowlist (db/repository.py:136-146); `SET LOCAL ROLE` via `sql.Identifier`; HTML escaped (render.py); prompt fencing. `test_autonomy::test_hostile_alert_text…` passes. |
| A04 Insecure Design | **Strong** | Default-deny rails: kill-switch off, write-grants off, autonomy off, AI≠approver (gate.py:89), email off + egress default-deny. |
| A05 Security Misconfiguration | **Adequate→Strong** | Opaque 500s; validation drops raw input; prod fail-closed boot guards; API+portal security headers. **Was:** public `/docs`+`/redoc`+`/openapi.json` → **FIXED** (production-gated). CSP now report-only. |
| A06 Vulnerable Components | **Strong** | pip-audit clean (48 deps, hash-pinned, `--require-hashes`); npm audit clean. |
| A07 Auth Failures | **Strong** | JWT alg pinned HS256, `exp` required, fail-closed 503 when secret unset (auth.py:55-92); generic 401s; pre-auth routes per-IP rate-limited; demo-auth `hmac.compare_digest`, 404 in prod. |
| A08 Software/Data Integrity | **Strong** | Hash-pinned installs; audit log immutable via REVOKE + BEFORE UPDATE/DELETE trigger (0018); reports append-only. `test_audit_log_cannot_be_mutated_via_api` passes. |
| A09 Logging/Monitoring | **Adequate→Strong** | Immutable audit + actor attribution; secret/PII redaction; operator alerts; Sentry scrubbing. **Was:** denials unlogged → **FIXED** (401/403/429 now logged). |
| A10 SSRF | **Strong** | No request/ingested-content-controlled outbound URL; connector endpoints operator-config only; residency egress allowlist; SSO domain in parameterised SELECT. |

### OWASP API Security Top 10 (2023)

| Item | Posture | Proof |
| --- | --- | --- |
| API1 BOLA | **Strong** | Object tenant derived from principal, never input; reads run under `tenant_transaction` so RLS blocks cross-tenant UUID guesses (404). |
| API2 Broken Authentication | **Strong** | Pinned/exp/fail-closed JWT; strict Bearer parse; every `/v1` route depends on `rate_limited_principal`/`operator_principal`. |
| API3 BOPLA (mass assignment) | **Strong** | Typed bounded Pydantic models; curated `*Out` responses; audit actor server-derived; AI toggle accepts only a boolean; **email config residency fields operator-only (proven live).** |
| API4 Unrestricted Resource Consumption | **Strong** | Per-principal + per-IP fixed-window limits; `limit`/`offset` bounded + pushed into SQL; DB timeout+breaker; email per-tenant hourly cap. *(Caveat: no app-level request-body cap — UNVERIFIED below.)* |
| API5 BFLA | **Strong** | `operator_principal` / `approver_principal` gates; the respond gate re-checks role independently (gate.py:89). |
| API6 Sensitive Business Flows | **Strong** | Containment multi-gated (human approval + write-grant + kill-switch + idempotency); autonomy off with 8 rails incl. critical-asset protection. |
| API7 SSRF | **Strong** | As A10. |
| API8 Security Misconfiguration | **Adequate** | API headers solid; CORS correctly N/A (BFF). CSP now report-only on the portal. |
| API9 Improper Inventory | **Strong** | Single versioned `/v1`; docs now gated; pre-auth endpoints fenced/rate-limited. |
| API10 Unsafe 3rd-party Consumption | **Strong** | Ingested text fenced as untrusted data; provider outputs schema-validated; degrade-not-fabricate. |

---

## 3. Findings

### Fixed in this session

| ID | Sev | Role | File:line | Proof | Fix |
| --- | --- | --- | --- | --- | --- |
| **OPEN-REDIRECT-01** | High | frontend | portal/app/login/page.tsx (was) | `next = params.get("next")` → `window.location.href = next` with no validation → post-auth phishing to `?next=https://evil.com`. | Extracted `safeNext()` to `portal/lib/safe-next.ts`: only same-origin relative paths pass (URL-parser check; rejects absolute/protocol-relative/backslash-folded). Applied to the password + SSO redirect paths. **Test:** `portal/tests/safe-next.test.ts` (8 hostile vectors). |
| **DOCS-EXPOSURE-01** | Low-Med | owasp/recon | api/main.py:91 (was) | Live probe: `/docs`, `/redoc`, `/openapi.json` all returned **200** to anonymous callers — full surface enumeration. | `FastAPI(...)` now sets `docs_url=redoc_url=openapi_url=None` when `is_production`; dev keeps them. **Test:** `test_api_docs_are_disabled_in_production`. |
| **LOG-DENIALS-01** | Medium | secrets/pipeline | api/errors.py:38 | The HTTP error handler returned 401/403/429 with no log — tenant-boundary probing/credential-stuffing invisible. | Handler now logs `access denied: METHOD PATH -> STATUS (reason) from IP` for 401/403/429; **response envelope unchanged** (observability only). **Test:** `test_access_denials_are_logged`. *(Burst-alerting on spikes — proposed below.)* |
| **HDR-PORTAL-CSP-01 (P3)** | Medium | secrets/missing | portal/next.config.mjs:26 | Portal had the safe header subset but no CSP. | Added `Content-Security-Policy-Report-Only` (cannot block rendering — surfaces violations for staging tuning before an enforcing policy). |
| **BACKUP-RESTORE-01** | Medium | missing | docs/ (was absent) | No OwlSOC-specific recovery runbook or RPO/RTO. | Wrote `docs/BACKUP_RESTORE.md`: scope, the critical `CONNECTOR_SECRET_KEY`-vs-DB-backup separation, RPO ≤24h (≤minutes w/ PITR), RTO ≤1h, step-by-step restore + smoke test, test cadence. |

### Proposed (NOT applied — security-sensitive / destructive; diffs below)

| ID | Sev | Why proposed, not applied |
| --- | --- | --- |
| **CONFIG-RLS-01** | Medium | *Strengthens* isolation (adds RLS to `response_grants`, `autonomy_grants`, `critical_assets`, `tenant_provider_config`) — but those rows are read via raw `connect()` today, and `tenant_sso_config` is read **pre-auth** by `find_sso_by_domain`. Naive per-tenant RLS returns **zero rows** for those callers → breaks provider resolution and SSO discovery. Requires a repository-routing change + full-suite validation. |
| **DATA-RETENTION-01** | Medium | A `DELETE /v1/tenants/{id}` that hard-deletes a tenant's data (GDPR Art. 17). Permanent deletion is in the "never do without explicit human sign-off" category — proposed, not executed. |

### UNVERIFIED (finder could not prove with file+line/test — reported, not treated as fact)

- **INJ-INPUT-BODY-01** (medium): no app-level request-body-size limit. *Plausible* (Starlette has no default cap) but unproven as exploitable behind auth + rate limits; a body cap could also reject legitimately large connector payloads, so it needs sizing — see proposals.
- **INJ-ENUM-VALID-01** (low): `asset_type` filter relies on Pydantic enum coercion — likely fine, not proven a gap.
- **INJ-REQUEST-BODY-FIELD-01** (low): connector `credentials` dict allows arbitrary keys — but values are bounded (≤4096) and validated per-source before encrypt; not proven a real issue.

### Refuted by verification / adjudicator (14 — do not resurrect without new proof)

Notable rejections: **session-cookie `Secure` flag** (Dockerfile hardcodes `NODE_ENV=production`, so `Secure` is effectively always set in prod — not a vuln); **CSP-as-vulnerability** (defence-in-depth atop httpOnly+SameSite+nosniff+no-`dangerouslySetInnerHTML` — added as report-only anyway); **Docker base-image digest pinning** & **CI action SHA-pinning** (app deps are hash-pinned with 607 hashes; negligible added risk); **per-account lockout** (per-IP limit adequate for launch); **idle-session timeout** (deliberate stateless-JWT trade-off, 1h TTL); **email-digest "silently combines alerts"** (by design + idempotent).

---

## 4. Proposed diffs (for sign-off — NOT applied)

### CONFIG-RLS-01 — RLS backstop on config tables

> **Apply carefully + run the full suite.** This is defence-in-depth (no present exploit — the app
> layer already scopes these by `tenant_id`). It must ship with the repository-routing change below,
> and **must exclude `tenant_sso_config`** (read pre-auth by `find_sso_by_domain` — per-tenant RLS
> would break SSO discovery).

```sql
-- db/migrations/0020_config_table_rls.sql  (PROPOSED)
-- Excludes tenant_sso_config (pre-auth read by find_sso_by_domain — RLS would break SSO discovery).
do $$
declare t text;
begin
  foreach t in array array['response_grants','autonomy_grants','critical_assets','tenant_provider_config']
  loop
    execute format('alter table %I enable row level security', t);
    execute format('alter table %I force  row level security', t);  -- two spaces = repo idiom
    execute format($p$create policy tenant_isolation_%1$s on %1$I
        using (tenant_id = current_setting('app.current_tenant', true))
        with check (tenant_id = current_setting('app.current_tenant', true))$p$, t);
    execute format($p$create policy operator_read_%1$s on %1$I
        for select using (current_setting('app.is_operator', true) = 'on')$p$, t);
  end loop;
end $$;
```

```text
# Required repository change (db/repository.py) — REVIEW each caller:
#   get_provider_config / set_provider_config / get_autonomy_grant / list_autonomy_grants /
#   set_autonomy_grant / get_write_grant / set_write_grant / list_write_grants /
#   list_critical_assets / add_critical_asset / remove_critical_asset
# Move each from `with connect()` to `with tenant_transaction(tenant_id)` (per-tenant reads/writes)
# or `with operator_transaction()` (operator cross-tenant reads). Every current caller already has a
# tenant_id in scope; verify NONE is called pre-auth or cross-tenant without one, then run the full
# suite + the isolation suite. Leave tenant_sso_config and the tenants registry on connect().
```

### DATA-RETENTION-01 — tenant deletion (GDPR Art. 17)

```python
# api/routes.py  (PROPOSED — operator-only, destructive; requires explicit sign-off + a confirm token)
@router.delete("/tenants/{tenant_id}", status_code=status.HTTP_202_ACCEPTED)
def delete_tenant(tenant_id: str, body: TenantDeleteRequest,
                  principal: Principal = Depends(operator_principal)) -> dict:
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(404, "Tenant not found.")
    if body.confirm_tenant_id != tenant_id:    # typed second confirmation, like the action gate
        raise HTTPException(400, "Confirmation does not match tenant_id.")
    _audit(principal, tenant_id, "tenant_deleted", target=tenant_id,
           detail={"reason": body.reason})    # audit BEFORE delete (audit row is purged with it)
    repository.purge_tenant(tenant_id)         # FK ON DELETE CASCADE from tenants -> all child rows
    return {"deleted": tenant_id}
```

```sql
-- migration: ensure every tenant-scoped FK is `references tenants(id) on delete cascade`
-- (audit_log included — and note the audit trail is intentionally destroyed with the tenant).
```

### Smaller proposals (fast-follow)
- **Auth-anomaly burst alerting** — pair with LOG-DENIALS-01: count 401/403/429 per IP/window (bounded LRU) and `raise_operator_alert` on a spike. State management must itself be DoS-safe (capped dict).
- **App-level request-body cap** — a Starlette middleware rejecting bodies over, say, 5 MB; **size it against real connector payloads first** (a large Sentinel/ASFF batch must still pass).
- **Startup table-ownership guard (prior P5)** — extend `effective_role_is_privileged()` to flag a table owner without FORCE RLS.

---

## 5. Dependency / CVE status

- **Python:** `pip-audit -r requirements.txt` → **No known vulnerabilities** (48 deps, hash-pinned, `--require-hashes` enforced; `uv.lock` reproduces `requirements.txt`).
- **Portal:** `npm audit` → **0 vulnerabilities** (`package-lock.json` committed). Playwright was added as a `devDependency` (screenshot tooling for the docs) — dev-only, not in the runtime/portal bundle.
- **Refuted as risks:** Docker base-image tag-vs-digest and CI action major-version pinning (negligible given hash-pinned app deps).

---

## 6. Safety guarantee re-verification (post-change, with proof)

| Guarantee | Status | Proof |
| --- | --- | --- |
| **Tenant isolation** | ✅ intact | `test_rls_isolation` + `test_api_isolation` pass (27 in the isolation+autonomy run); no isolation code changed. |
| **Residency** | ✅ intact | Email egress default-deny unchanged; `test_email_alerts`/`test_providers_residency` pass. |
| **Audit immutability** | ✅ intact | `test_audit_log_cannot_be_mutated_via_api` passes; denial logging is additive, not a mutation of `audit_log`. |
| **Human-approval gate** | ✅ intact | `test_no_path_exists_to_execute_an_action_without_human_approval` + gate tests pass. |
| **No-autonomy** | ✅ intact | `test_autonomy*` pass (master switch off, deterministic tier blocked). |
| **Safe-degrade** | ✅ intact | resilience/email-failure tests pass; no degrade path changed. |
| **Auth (MFA/SSO, fail-closed)** | ✅ intact | live: all `/v1` → 401 unauthenticated; alg=none + garbage tokens → 401; `test_api_auth`/`test_security_audit` auth tests pass. |
| **No secret leakage** | ✅ intact | denial log uses the already-generic `exc.detail`; redaction filters unchanged; `test_validation_422_does_not_echo_submitted_secret` passes. |
| **Auth-required** | ✅ proven | live unauthenticated probes (§recon): every `/v1` endpoint 401; only `/health` is public by design. |
| **Suites** | ✅ green | **447 Python** (445 + 2 new) + **95 portal vitest** (92 + 3 new); ruff/black/tsc clean. |

---

## 7. Prioritised remediation plan

**Must-fix before first client**
1. ~~Open-redirect on login~~ — **DONE.**
2. ~~Denial logging~~ — **DONE** (logging); add burst-alerting (fast-follow).
3. **CONFIG-RLS-01** — apply the proposed migration + repository routing; validate against the full suite. *(Owner decision: low present risk, but it's the last defence-in-depth gap on tenant isolation.)*
4. **DATA-RETENTION-01** — implement the proposed `DELETE /v1/tenants/{id}` if you will hold EU/CA client data at launch; otherwise document the manual deletion process and schedule it.
5. ~~Backup/restore runbook~~ — **DONE** (`docs/BACKUP_RESTORE.md`); now *test* a restore before go-live.

**Fast-follow**
- ~~Portal CSP~~ — report-only **DONE**; flip to enforcing after staging telemetry.
- Auth-anomaly (spike) alerting; startup table-ownership guard (P5); app-level body-size cap (sized to connector payloads).

**Nice-to-have**
- Per-account lockout (if not fronted by an edge/WAF); SIEM/webhook export of OwlSOC's own audit log; server-side idle-session timeout; `security.txt`.

---

## 8. Honest limitations of this audit

- **No live LLM-tier execution** (credit rule) — triage/investigation/report quality and the LLM
  degrade path were assessed by **code-trace + deterministic/replay tests**, not a live model run.
- **In-process rate limiter** is per-worker; behind multiple workers/instances the effective limit
  multiplies. Adequate as defence-in-depth; a shared limiter (or edge/WAF) is the real control at
  scale — noted, not a code defect.
- **CONFIG-RLS-01 and DATA-RETENTION-01 are proposals**, deliberately unapplied; their diffs are
  sketches that must be validated against the full suite (and, for deletion, signed off) before merge.
- Three input-boundary items remain **UNVERIFIED** (§3) — plausible but unproven; treat accordingly.
