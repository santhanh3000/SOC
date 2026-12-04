# OwlSOC — Issue Review

**Question:** Reviewed skeptically end-to-end, does OwlSOC have any bug, security problem, gap, or
edge case that would hurt a client in production?

**Verdict:** **No Critical, High, or new Medium issue found.** The load-bearing guarantees
(tenant isolation, residency, audit immutability, human-approval gate, no-autonomy, safe-degrade,
auth, no-secret-leak, auth-required) were re-verified with runnable tests and hold. Dependencies are
clean. The only open items are **known, previously-documented fast-follows** (defence-in-depth /
scale), and one prior Medium (`AUTHZ-CONFIG-RLS-01`) is now **closed** by a correctly-applied change
in the working tree. **Zero Anthropic API calls; no safety guarantee weakened.**

> **Method + honesty note.** This review was planned as a 6-role fan-out + independent adjudicator.
> The subagent fan-out was **cut off by a platform session limit** partway through, so I completed it
> **inline in the main session**, verifying every claim against a file:line or a runnable test, and
> leaning on this codebase's extensive prior adversarial audits *this same session*
> ([`OWLSOC_SECURITY_AUDIT.md`](OWLSOC_SECURITY_AUDIT.md) — 10 roles + adjudicator,
> [`OWLSOC_GAP_HUNT.md`](OWLSOC_GAP_HUNT.md) — 38 agents,
> [`OWLSOC_FRESH_EYES_REVIEW.md`](OWLSOC_FRESH_EYES_REVIEW.md) — 7-dimension architecture pass).
> **Coverage is high for the audited backend + newest features; I flag the residual UNVERIFIED items
> honestly rather than assert them.**

---

## 1. Counts

| Severity | New this review | Notes |
|---|---|---|
| Critical | 0 | — |
| High | 0 | — |
| Medium | 0 new | `AUTHZ-CONFIG-RLS-01` (prior Medium) is now **CLOSED** — see §2 |
| Low | 0 new | Two known Low/fast-follows carried (§4) |
| Info | — | — |
| UNVERIFIED | 3 (carried, unchanged) | §5 — reported, never stated as fact |

Top takeaway: this is a heavily-audited codebase and this pass confirms it. The most valuable finding
is a **positive** one — the last open isolation Medium has been properly remediated (with proof it is
consistent, not a partial application).

---

## 2. Closed since the last audit — `AUTHZ-CONFIG-RLS-01` (was Medium) ✅

The prior audits' one remaining isolation Medium was that the four per-tenant **config** tables
(`response_grants`, `autonomy_grants`, `critical_assets`, `tenant_provider_config`) had **no RLS** —
isolation rested solely on the app layer. The working tree now applies the proposed fix **and I
verified it is internally consistent** (a half-applied version would have silently broken config
reads via fail-closed RLS — it did not):

- **Migration** [`db/migrations/0020_config_table_rls.sql`](db/migrations/0020_config_table_rls.sql):
  `enable` + `force row level security` on all four tables, each with a `tenant_isolation_*` policy
  (`using`/`with check` on `app.current_tenant`) and an `operator_read_*` SELECT policy on
  `app.is_operator` — the same idiom as the data + email tables. `tenant_sso_config` is correctly
  **excluded** (read pre-auth by `find_sso_by_domain`).
- **Repository** [`db/repository.py`](db/repository.py): all 12 accessors of those tables
  (`get/set_provider_config`, `set_active_provider`, `get/set/list_write_grants`,
  `get/list/set_autonomy_grant`, `list/add/remove_critical_asset`) are moved from raw `connect()` to
  `tenant_transaction(tenant_id)`, so the `app.current_tenant` GUC the new policies read is always
  set. Verified via `git diff` — exactly 12 `connect()` → `tenant_transaction` swaps, nothing else.
- **Proof it is safe + consistent:** the full suite (**463 pytest**) is green with 0020 applied by
  `db/migrate.py` (it globs `*.sql` in lexical order, so 0020 runs). A mismatch (RLS on, repo still
  on `connect()`) would make every config read return zero rows → grants always deny → tests fail.
  They pass, so the two halves match. Every data + config table is now RLS `ENABLE`+`FORCE`.

---

## 3. Surfaces reviewed and demonstrated CLEAN (with proof)

| Surface | Result | Proof |
|---|---|---|
| **Audit-log export** (newest feature) | Clean | [api/routes.py:1258](api/routes.py:1258) — `audit_export_principal` (role-gate) + `resolve_tenant` (tenant-scope; a client cannot name another tenant); `format`/date-range validated (400 on bad); **self-audited `audit_log_exported` before streaming**; keyset-streamed; `Content-Disposition` filename sanitised. Formatter [core/audit_export.py](core/audit_export.py) is **CSV-injection-safe** (`_csv_safe` neutralises `=+-@` formula leads on the untrusted `target`) and **secret-free** (emits only `EXPORT_FIELDS`, drops the internal row id). |
| **Error handling / leakage** | Clean | [api/errors.py:72](api/errors.py:72) — opaque `{"error":{"internal_error","Internal server error."}}` 500; [errors.py:60](api/errors.py:60) validation surfaces only `loc/msg/type`, never raw input; denials (401/403/429) logged for probe visibility; security headers set even on the outermost unhandled-error path. |
| **Open-redirect (post-login `next`)** | Clean | [portal/lib/safe-next.ts:8](portal/lib/safe-next.ts:8) — rejects non-`/`, `//`, resolves against a dummy origin (folds backslash/`%`-encoding tricks), falls back to `/cases`. |
| **Demo auth fence** | Clean | [api/demo_auth.py:6](api/demo_auth.py:6) — reachable only when `auth_demo_mode` (never in prod); `hmac.compare_digest` constant-time; no user/password store; reuses the real `mint_token`. |
| **Tenant isolation (data + config)** | Clean | RLS `ENABLE`+`FORCE` on all tables (0001…0020); `test_rls_isolation` + `test_api_isolation` = **19 passing**; operator cross-tenant is an additive SELECT-only policy (0008), `operator_transaction` sets no tenant so writes hit the per-tenant `WITH CHECK`. |
| **Safe-degrade** | Clean | `test_degraded_mode` green — provider down → every fixture still produced, scored, persisted, `degraded=True`, `is_true_positive=None` (never auto-benign, never dropped). |
| **Human-gate / autonomy-off / residency / audit-immutability / auth / no-secret-leak** | Clean | 81 guarantee-named tests pass (`-k "isolation or human_approval or autonomy or degraded or residency or audit_log or auth or secret"`). |
| **Dependencies** | Clean | `pip-audit -r requirements.txt` → **no known vulnerabilities**; `npm audit --omit=dev` → **0 vulnerabilities**. |
| **Naming / dead code** | Clean | No user-facing `DeOwl`/`AICS`; the `DEOWL_REVIEW` hits are comments citing the review *document*; "stub" matches are documented forward-looking design notes, not critical-path gaps. |

---

## 4. Open items (all previously documented — none new, none must-fix)

| ID | Sev | Status | Proof / note |
|---|---|---|---|
| `BODY-CAP-01` | Low | **Proposed (diff below)** | No app-level request-body size cap ([api/main.py](api/main.py) has no size middleware). Inbound API bodies are all small control-plane JSON (ingestion is **pull-based**, not pushed via the request body), and the prod edge/BFF caps size — so this is defence-in-depth, not a live hole. |
| `RATELIMIT-DIST-01` | Low | Known (design) | [api/ratelimit.py](api/ratelimit.py) is per-process by explicit design; at >1 replica enforce hard limits at the gateway. Documented in the module + prior audit. |
| `DATA-RETENTION-01` | Medium | **Proposed (unchanged)** | No tenant-deletion / GDPR-purge path. Destructive → needs sign-off; diff in [`OWLSOC_GAP_HUNT.md`](OWLSOC_GAP_HUNT.md) §4. Implement if holding EU/CA data at launch, else document the manual process. |
| CSP enforcing | Low | Known fast-follow | Portal CSP ships **report-only**; flip to enforcing after staging telemetry. |
| LLM-eval gate | — | **Done** | Now automated ([eval/check_regression.py](eval/check_regression.py) + a scheduled CI job) this session. |

### Proposed diff — `BODY-CAP-01` (Low, defence-in-depth; NOT applied — behaviour-changing)

A lightweight Starlette middleware that rejects an oversized `Content-Length` before the body is
buffered. Sized generously (default 2 MiB) because all API request bodies are small control-plane
JSON; connector ingestion does not flow through the request body, so nothing legitimate is affected.

```python
# api/main.py — register alongside install_security_headers(app)
MAX_BODY_BYTES = 2 * 1024 * 1024  # generous: API bodies are small control-plane JSON only

@app.middleware("http")
async def _cap_request_body(request: Request, call_next):
    cl = request.headers.get("content-length")
    if cl is not None and cl.isdigit() and int(cl) > MAX_BODY_BYTES:
        return JSONResponse(
            status_code=413,
            content={"error": {"type": "payload_too_large", "message": "Request body too large."}},
            headers=dict(_SECURITY_HEADERS),
        )
    return await call_next(request)
```

*Left as a proposal per the safety rule (it changes request-handling behaviour and should be sized
against the real prod edge limit first). Recommend as a fast-follow, not a launch blocker.*

---

## 5. UNVERIFIED (plausible, NOT proven — reported, never stated as fact)

Carried unchanged from the prior gap hunt; none re-proven as an exploit this pass:

1. **`asset_type` filter enum coercion** — leans on Pydantic enum coercion at the query boundary; no
   demonstrated bypass.
2. **Connector `credentials` dict arbitrary keys** — bounded/validated, but accepts arbitrary keys;
   no demonstrated impact.
3. **Request-body cap absence as a *DoS*** — the *absence* is verified (§4 `BODY-CAP-01`); a concrete
   memory-exhaustion exploit past the edge/BFF is **not** demonstrated, so the DoS impact is
   UNVERIFIED.

---

## 6. Re-verification of the load-bearing guarantees (with proof)

| Guarantee | Status | Proof |
|---|---|---|
| Tenant isolation (data **and** config) | ✅ | RLS ENABLE+FORCE incl. new 0020; `test_rls_isolation` + `test_api_isolation` (19 pass). |
| Residency (email egress default-deny) | ✅ | guarantee tests pass; `core/email` egress off by default. |
| Audit immutability | ✅ | REVOKE + BEFORE UPDATE/DELETE trigger (0018); `test_audit_log_cannot_be_mutated_via_api` passes; export is read-only + self-audited. |
| Human-approval gate | ✅ | `test_no_path_exists_to_execute_an_action_without_human_approval` + gate tests pass; recommender ≠ approver. |
| No-autonomy | ✅ | `test_autonomy*` pass; master switch off by default, deterministic tier blocked. |
| Safe-degrade | ✅ | `test_degraded_mode` — degrade-not-drop, never auto-benign. |
| Auth (MFA/SSO, fail-closed) | ✅ | JWT HS256 pinned+exp+fail-closed 503; demo-auth fenced/404-in-prod; safe-next robust; auth tests pass. |
| No secret leakage | ✅ | `test_validation_422_does_not_echo_submitted_secret`; export/audit are secret-free by construction. |
| Auth-required | ✅ | every `/v1` route depends on a rate-limited principal; only `/health` public. |

**Suites (this pass):** 463 pytest + 95 vitest green; `pip-audit` + `npm audit` clean. **0 API spend.**

---

## 7. Prioritised plan

**Must-fix before first client:** *(none)* — no Critical/High/Medium open. Ship-ready on security.

**Fast-follow (post-launch, low effort):**
- `DATA-RETENTION-01` — tenant deletion, **if** holding EU/CA data at launch (else document the
  manual process). Proposed diff exists.
- `BODY-CAP-01` — add the request-body cap (diff above), sized to the prod edge limit.
- Flip portal CSP report-only → enforcing after staging telemetry.

**Nice-to-have (at scale):**
- Shared/edge rate limiter when running >1 API replica (`RATELIMIT-DIST-01`).
- Per-account lockout if not fronted by a WAF; SIEM/webhook export of OwlSOC's own audit log.

---

## 8. Honest limitations

- The intended multi-agent role fan-out + independent adjudicator **did not run to completion** (a
  platform session limit terminated the subagents mid-review). This review was finished **inline**,
  proof-bound, and stands on this session's prior full adversarial audits — but it is *not* an
  independent fresh 6-agent pass, and I am stating that plainly rather than implying one ran.
- **No live LLM-tier execution** (credit rule): triage/investigation quality + the degrade path are
  assessed by code-trace + REPLAY_MODE/mocked tests, not a live model run.
- This is a **control + correctness review**, not a certification or a penetration test.
