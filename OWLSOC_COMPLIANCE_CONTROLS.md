# OwlSOC — Technical Controls vs CE / ISO 27001 / ISO 42001

**What this is.** A **control-posture** assessment of the *code-side* of compliance against Cyber
Essentials, ISO/IEC 27001 (Annex A technical themes) and ISO/IEC 42001 (AI management system technical
themes), plus the technical gaps **built** this session. **What this is NOT:** a certification, an
audit, or a claim that OwlSOC "is compliant/certified." Certification, the ISMS/AIMS, policies, risk
register, internal audit and supplier assurances are a **separate business track** (§4).

**Honesty + rules held:** no Anthropic API calls (static analysis + `REPLAY_MODE`/mocked tests only);
every "in place" cites a file or a runnable test; nothing weakens tenant isolation, residency, audit
immutability, the human-approval gate, or safe-degrade — all re-verified green (§5).

**Verification this session:** **469 Python tests pass** (463 prior + **6 new** data-governance
tests); portal vitest unchanged (95, no portal code touched); `pip-audit -r requirements.txt` and
`npm audit` **clean**; ruff/black/tsc clean.

---

## 1. Cyber Essentials (technical themes)

| Theme | Posture | Proof |
| --- | --- | --- |
| Secure configuration | **In place** | Fail-closed prod boot guards, gated interactive docs, opaque errors, security headers ([api/errors.py](api/errors.py), [api/main.py](api/main.py)). |
| Access control | **In place** (one DB-backstop gap) | JWT auth + `resolve_tenant`, RBAC (`operator`/`client`/`client_approver`), RLS. **Gap:** `tenant_users` lacks the RLS backstop (§3 `RLS-TENANT-USERS-01`, proposed) — app-layer scoping is correct, DB backstop missing on that one table. |
| Patch / update management | **In place** | Hash-pinned deps; `pip-audit`+`npm audit` **CI gate** ([.github/workflows/ci.yml](.github/workflows/ci.yml)); **Dependabot** weekly PRs for pip/npm/actions **+ docker (added this session)** ([.github/dependabot.yml](.github/dependabot.yml)) → every bump auto-retested. |
| Malware protection posture | **In place (by architecture)** | No user file-upload/execution surface; connectors are read-only pulls; portal is a server-side BFF. Ingested content is treated as untrusted data, never executed. |
| Boundary / firewall posture | **Partial (deploy-time)** | App-side: server-side BFF (no direct browser→API), HSTS, per-IP rate limit. The network firewall/ingress is a **deployment** control (documented in [DEPLOYMENT.md](docs/DEPLOYMENT.md)), not in this repo. |

## 2. ISO/IEC 27001 (Annex A technical themes)

| Control | Posture | Proof |
| --- | --- | --- |
| Access control & least privilege (A.5.15/A.8.2) | **In place** | RLS `ENABLE`+`FORCE`; app runs NOSUPERUSER/NOBYPASSRLS, prod refuses a privileged role ([api/main.py](api/main.py)); operator cross-tenant is an additive SELECT-only RLS policy. |
| Authentication — MFA/SSO (A.8.5) | **In place** | Supabase Auth email+password+TOTP; per-tenant SSO (Entra/Google/SAML-OIDC); JWT HS256 pinned+exp+fail-closed 503. |
| Cryptography (A.8.24) | **In place** | HSTS/TLS in transit; Fernet/MultiFernet secrets at rest with rotation; only ciphertext+fingerprint stored ([core/secrets/crypto.py](core/secrets/crypto.py)). |
| Logging & monitoring (A.8.15/16) | **In place** | Immutable audit log; access-denial logging; operator alerts; secret/PII log redaction. |
| Audit integrity | **In place** | Append-only via REVOKE + BEFORE UPDATE/DELETE trigger ([db/migrations/0018](db/migrations/0018_audit_append_only.sql)); `test_audit_log_cannot_be_mutated_via_api`. |
| Vulnerability management (A.8.8) | **In place** | See CE patch theme — Dependabot + CI audit gate = evidenced cadence, not ad hoc. |
| Secure development (A.8.25/28/29) | **In place** | CI: ruff/black/tsc, 469 pytest + 95 vitest, image build + smoke; parameterised SQL; typed bounded input models. |
| Backup (A.5.30/A.8.13) | **In place (drill = process)** | Supabase PITR + [BACKUP_RESTORE.md](docs/BACKUP_RESTORE.md), now with a **tested-restore drill evidence template** (added this session). Executing the drill is the process step (§4). |
| Data retention & deletion (A.5.34/A.8.10) | **Built this session → in place (enforcement)** | Per-tenant retention windows + automated enforcer; audited tenant offboarding that purges data and **retains the immutable audit trail**. Repo+migration+scheduler+tests (§3). |
| Supplier / subprocessor data flows | **Partial (technical) / process** | Residency egress allowlist enforced in code ([core/judgement/registry.py](core/judgement/registry.py)); the subprocessor **list + DPAs** (Supabase, Anthropic) are a business artefact (§4). |
| Capacity / availability | **In place (per stage)** | Timeout+retry+circuit-breaker on DB/provider/connector; safe-degrade; graceful SIGTERM. (Horizontal-scale limiter = deploy-time, noted in prior reviews.) |
| Incident detection | **In place (self-monitoring)** | Operator alerts on app exceptions, connector/scheduler/email failures; Sentry hook. |

## 3. ISO/IEC 42001 (AIMS technical themes)

| Theme | Posture | Proof |
| --- | --- | --- |
| AI system inventory / documentation | **Built this session → in place** | [docs/AI_SYSTEM_CARD.md](docs/AI_SYSTEM_CARD.md) — purpose, inputs/outputs, two-axis design, oversight points, failure modes, limits, validation — from the real implementation. |
| Human oversight | **In place** | Approval gate (recommender≠approver, no non-human subject, 2nd confirm for irreversible), autonomy off-by-default with fail-closed rails ([core/respond/gate.py](core/respond/gate.py), [autonomy.py](core/respond/autonomy.py)). |
| Transparency / explainability | **In place** | Structured verdict with per-signal `score_breakdown`; plain-language summary; evidence-linked timeline; ATT&CK; honest `uncertain` (null) instead of a forced call. |
| AI validation & performance evidence | **In place** | Labelled eval harness ([eval/harness.py](eval/harness.py)) + **automated calibration regression gate** ([eval/check_regression.py](eval/check_regression.py), scheduled CI). |
| AI risk controls / fail-safe | **In place** | Degrade-not-fabricate: LLM failure → deterministic floor, never drop/never auto-benign ([core/judgement/resilient.py](core/judgement/resilient.py); `tests/test_degraded_mode.py`); grounding gate cannot add facts. |
| Data governance (AI inputs/outputs) | **In place** | Tenant isolation (RLS), residency enforcement, retention/erasure (this session), secrets never sent to the model. |
| Traceability of AI decisions | **Built this session → in place** | Immutable audit log **+** exportable **AI decision records** (verdict/confidence/evidence + human approval/override + feedback) — `iter_ai_decision_records`, `tests/test_compliance_controls.py`. |
| Drift / quality monitoring | **Partial → improving** | The regression gate catches calibration drift on a cadence; the AI-decision + feedback records are the raw material for ongoing performance monitoring. Continuous production-drift dashboards = fast-follow. |
| Records of AI decisions & human overrides | **Built this session → in place** | AI decision records capture the AI verdict **and** the human action (approve/reject, who+when) **and** analyst feedback (true/false-positive override), per tenant, immutable where required. |

---

## 4. Built this session (with tests) vs still a process task

### Built (code + tests, no API spend)

| Gap | What was built | Evidence |
| --- | --- | --- |
| **Retention** | `tenant_data_retention` table (RLS) + `get/set/enforce_retention` + a daily **opt-in** scheduler job (off by default — it deletes data). Purges operational data past the window; **never** touches the audit log. | [db/migrations/0021](db/migrations/0021_retention_and_offboarding.sql), [db/repository.py](db/repository.py), [core/scheduler.py](core/scheduler.py) · `test_retention_*` |
| **Audited deletion / offboarding** | `purge_tenant` — deletes all substantive/PII data, **retains the immutable audit trail** (the auditor's evidence), tombstones the tenant. Structurally tenant-scoped (RLS + explicit `tenant_id`), audited before the purge. | [db/repository.py](db/repository.py) · `test_offboarding_*` |
| **Access review** | `list_access_review` — per-tenant members, roles, and last-activity (derived from the audit log); tenant-scoped. | [db/repository.py](db/repository.py) · `test_access_review_*` |
| **AI decision records** | `iter/count_ai_decision_records` — verdict + human actions + feedback, streamable/exportable, tenant-isolated. | [db/repository.py](db/repository.py) · `test_ai_decision_records_*` |
| **Vuln cadence** | Added the **docker** ecosystem to Dependabot (pip/npm/actions already present). | [.github/dependabot.yml](.github/dependabot.yml) |
| **AI system documentation** | The 42001 AI system card. | [docs/AI_SYSTEM_CARD.md](docs/AI_SYSTEM_CARD.md) |
| **Backup evidence** | Restore-drill evidence template (RPO/RTO, integrity + RLS + secret-separation checks). | [docs/BACKUP_RESTORE.md](docs/BACKUP_RESTORE.md) |

### Still a **process / business** task (NOT code — explicitly out of scope here)

The certifications themselves; the ISMS (27001) and AIMS (42001) management systems; written policies
(information-security, access-control, incident-response, data-retention, key-rotation, AI-use,
acceptable-use); the **risk assessment + Statement of Applicability**; the **AI risk & impact
assessment** (42001); internal audit + management review; **executing** the restore drill and keeping
the evidence; signed **DPAs + a published subprocessor list** (Supabase, Anthropic) + privacy notice;
and evidence collection over a monitoring period. The controls above *support* these, but do not
constitute them.

---

## 5. Guarantee re-verification (nothing weakened)

| Guarantee | Status | Proof |
| --- | --- | --- |
| Tenant isolation | ✅ | `test_rls_isolation` + `test_api_isolation`; new purges are RLS-scoped **and** explicitly `tenant_id`-filtered (`test_offboarding…_is_tenant_scoped`). |
| Residency | ✅ | egress default-deny; provider residency check unchanged. |
| Audit immutability | ✅ | append-only trigger intact; **offboarding deletes everything EXCEPT audit_log** and cannot delete audit rows (`test_offboarding_cannot_delete_audit_rows_via_the_app_role`). |
| Human-approval gate / no-autonomy | ✅ | gate + autonomy tests pass; retention job is data-only, no response path. |
| Safe-degrade | ✅ | `test_degraded_mode` green; no judgement path changed. |
| Auth (MFA/SSO, fail-closed) / no-secret-leak / auth-required | ✅ | auth + redaction tests pass; new endpoints add none. |

**469 pytest pass; pip-audit + npm audit clean; ruff/black clean. Zero API spend.**

---

## 6. Prioritised remaining technical gaps

**Should-do (small, security-relevant)**
1. **`RLS-TENANT-USERS-01` (proposed).** `tenant_users` (the membership registry) lacks the RLS
   backstop that 0020 added to the other config tables — app-layer scoping is correct (and the new
   access-review/purge code filters explicitly), but the DB backstop is missing. **Proposed:** extend
   0020's exact idiom (ENABLE+FORCE + `tenant_isolation`/`operator_read` policies) after confirming
   every `tenant_users` accessor routes through `tenant_transaction`. Security-sensitive → proposed,
   not auto-applied.

**API/portal surface for the new controls (thin layer over the tested repository functions)**
2. Client/operator **retention-config** UI + endpoint (`get/set_retention_policy`).
3. **Access-review** and **AI-decision** download endpoints (stream `list_access_review` /
   `iter_ai_decision_records` exactly like the existing `/audit/export`).
4. **Offboarding endpoint** `DELETE /v1/tenants/{id}` — **destructive**, so proposed with the same
   guards as the gate: operator-only, typed second-confirmation, audit-before-delete (the repository
   `purge_tenant` is built + tested; only the route is deferred as security-sensitive).

**Nice-to-have (from prior reviews)**
5. Per-account lockout / brute-force throttle (per-IP limit + MFA exist; add if not fronted by a WAF).
6. App-level request-body size cap (`BODY-CAP-01`, [OWLSOC_ISSUE_REVIEW.md](OWLSOC_ISSUE_REVIEW.md)).
7. Continuous AI-drift dashboards over the AI-decision/feedback records (beyond the scheduled gate).

---

*No "compliant" or "certified" claim is made anywhere in this document. It records technical control
**posture** and the controls built to strengthen it; certification is a separate assessment by an
accredited body against the management systems and evidence a business track must still establish.*
