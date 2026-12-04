# OwlSOC — Compliance Readiness: Cyber Essentials & ISO 27001 / ISO 42001

*Reviewed against the current codebase. This is a **readiness assessment**, not a certification, an
audit, or a guarantee of an outcome. No "compliant" or "certified" claim is made anywhere.*

---

## 1. The headline you need before anything else

**I cannot confirm the application "will meet" ISO or Cyber Essentials compliance — and neither can
any code review, because none of these schemes certify software.**

| Scheme | What actually gets certified | Where OwlSOC-the-product sits |
| --- | --- | --- |
| **Cyber Essentials / CE Plus** | **Your company's IT estate** — laptops, mobiles, routers/firewalls, cloud accounts (Supabase, your host, GitHub, Google/Microsoft 365), and user accounts. | Mostly *out of scope*. It appears only as a **cloud service you administer**. Your laptops and cloud admin accounts are what get assessed. |
| **ISO/IEC 27001** | **Your ISMS** — an Information Security Management System: risk assessment, Statement of Applicability, policies, internal audit, management review, continual improvement (clauses 4–10). Annex A controls are selected *by* that system. | The product supplies strong **evidence** for many Annex A technical controls. It is not the certificate. |
| **ISO/IEC 42001** | **Your AIMS** — an AI Management System: AI policy, AI risk assessment, AI impact assessment, lifecycle governance. | The product supplies strong **evidence** (system card, human oversight, validation). It is not the certificate. |

So the honest verdict splits in two:

> **Technical posture: strong.** The code would stand up well to an auditor's technical sampling —
> stronger than most early-stage SaaS I'd expect to review. Verified across four independent reviews
> this session with runnable proof.
>
> **Certification readiness: not yet — and the blocker is organisational, not technical.** There is
> no ISMS, no AIMS, no policy set, no risk register, no evidence period. That work is a business
> track, and it is what an auditor will actually ask for first.

**The good news:** the expensive, slow half (building genuinely auditable technical controls) is
largely done. The remaining half is documentation and process discipline, which is cheaper and more
predictable.

---

## 2. Verdict per scheme

### 2.1 Cyber Essentials — *achievable quickly; scope is your company, not the product*

CE is a **self-assessment questionnaire** across five technical controls. Judged against them:

| CE control | Product side | Your-company side (the actual scope) |
| --- | --- | --- |
| **Firewalls / internet gateways** | Server-side BFF (browser never calls the API directly), HSTS, per-IP rate limiting. | ⚠️ **You must evidence**: home/office router admin passwords changed, no unnecessary inbound services, host firewall on every laptop. |
| **Secure configuration** | ✅ Strong — fail-closed production boot guards, gated interactive docs, opaque errors, no default credentials in production (demo auth is 404 in prod). | ⚠️ Remove default accounts, disable unused services/software on laptops, screen-lock policy. |
| **Security update management** | ✅ Hash-pinned deps, Dependabot (pip/npm/actions/docker) + `pip-audit`/`npm audit` CI gate. **Gap: no documented 14-day SLA** — see R3. | ⚠️ All OS/browsers/apps auto-update, and **anything unsupported removed** (CE fails you for an out-of-support OS). |
| **User access control** | ✅ RBAC (operator/client/client_approver), MFA + SSO, least-privilege DB role, per-tenant isolation. **Gap: no account lockout** — see R2. | ⚠️ **MFA on every cloud admin account** (Supabase, host, GitHub, email) — this is a hard CE requirement and the most common failure. Named accounts, no sharing, documented leaver process. |
| **Malware protection** | ✅ By architecture — no user file-upload/execution surface; connectors are read-only pulls; ingested content is data, never executed. | ⚠️ Defender/XProtect enabled and evidenced on every device. |

**Verdict:** CE is realistically achievable in **weeks, not months**, and the product side is not the
constraint — your device and cloud-account hygiene is. **CE Plus** additionally requires an
independent technical audit (vulnerability scan of your devices/external footprint), so budget a
remediation cycle after the scan.

*Indicative cost: CE self-assessment ~£300–500; CE Plus ~£1,400–3,000+. Verify with your chosen
certification body — these move.*

**Recommendation:** do **CE first**. It is cheap, fast, frequently mandatory for UK public-sector and
enterprise procurement, and it forces the account/device hygiene ISO will ask about anyway.

### 2.2 ISO/IEC 27001 — *technical evidence is strong; the ISMS is the blocker*

Annex A technical themes are in good shape (full table with file-level proof in
[`OWLSOC_COMPLIANCE_CONTROLS.md`](OWLSOC_COMPLIANCE_CONTROLS.md) §2): access control and least
privilege, MFA/SSO, cryptography in transit and at rest, immutable audit logging, vulnerability
management, secure development, backup, retention/deletion, capacity/resilience, incident detection.

**What is missing is the management system itself** — and it is 100% of what a Stage 1 audit examines:

- Scope statement, information security policy, and the supporting policy set
- **Risk assessment methodology + risk register + Statement of Applicability** (the SoA is mandatory)
- Asset inventory, supplier/subprocessor register with signed **DPAs** (Supabase, Anthropic)
- Internal audit programme, management review minutes, corrective actions
- Awareness/training records, defined roles and responsibilities
- A period of **operating evidence** (auditors typically want ~3 months of the system actually running)

**Verdict:** not certifiable today. With focused effort, **6–12 months** is the typical path for a
company this size (a good chunk of that is the mandatory evidence period, which you cannot compress).

*Indicative cost: £10–30k all-in for a small company (consultancy + toolkit + certification body).*

### 2.3 ISO/IEC 42001 — *unusually well positioned technically; same organisational gap*

This is where OwlSOC is genuinely differentiated. Most AI products cannot evidence what this one can:

- ✅ **Human oversight is architectural, not aspirational** — containment is recommend-only behind a
  human-approval gate; recommender ≠ approver; autonomy off by default with fail-closed rails.
- ✅ **Fail-safe by design** — degrade-not-fabricate: an LLM failure falls back to the deterministic
  floor, never drops an alert, never auto-classifies benign.
- ✅ **Transparency** — per-signal score breakdown, plain-language summary, honest `uncertain` verdict.
- ✅ **Validation + drift control** — labelled eval set with an automated calibration regression gate.
- ✅ **Traceability** — immutable audit log plus exportable AI decision records (AI verdict + human
  approval/override + analyst feedback).
- ✅ **AI system documentation** — [`docs/AI_SYSTEM_CARD.md`](docs/AI_SYSTEM_CARD.md).

**Missing (organisational):** the AIMS itself — AI policy, **AI risk assessment**, **AI system impact
assessment**, lifecycle/change governance, supplier assurance for the model provider, and management
review.

**Verdict:** not certifiable today, but the technical half is further along than the 27001 half was.
Because 42001 shares the same management-system skeleton (clauses 4–10), **run it after or alongside
27001** — the ISMS work is largely reusable, so the marginal effort is much smaller than doing it cold.

---

## 3. Recommendations — prioritised

### P1 — Do before your first enterprise client or any audit

| # | Recommendation | Status | Effort |
| --- | --- | --- | --- |
| **R1** | **Close `RLS-TENANT-USERS-01`** — RLS backstop on `tenant_users`, the one tenant table still relying on app-layer scoping alone. | ✅ **DONE** — migration [0022](db/migrations/0022_tenant_users_rls.sql). Needed a third policy: `find_tenant_user` reads this table *pre-auth* at sign-in, so it gets a single-purpose SELECT-only `auth_lookup` grant rather than reusing operator context. 7 tests, incl. proof the pre-auth grant cannot read cases/alerts/audit. | S |
| **R2** | **Account lockout / brute-force throttling** — per-IP + MFA existed, but no per-account budget. | ✅ **DONE** — [`api/lockout.py`](api/lockout.py), wired into sign-in. No account enumeration, bounded memory, self-healing lockout, MFA failures counted, operator-alerted. 11 tests. *Production sign-in is Supabase Auth — its own rate limits must also be configured (organisational).* | S |
| **R3** | **Document the 14-day patch SLA.** | ✅ **DONE** — [`DEPENDENCY_POLICY.md`](docs/DEPENDENCY_POLICY.md) now states the SLA per severity and names the evidence trail (Dependabot PR → CI audit → merge date). | XS |
| **R4** | **Execute one restore drill and file the evidence.** | ⬜ **Still yours** — needs real infrastructure. Template ready in [`BACKUP_RESTORE.md`](docs/BACKUP_RESTORE.md). | M |
| **R5** | **Ship the offboarding endpoint** `DELETE /v1/tenants/{id}`. | ✅ **DONE** — operator-only, typed second confirmation, audited before the purge, data deleted / immutable audit trail retained. 5 tests incl. a client being unable to offboard anyone. | S |
| **R6** | **MFA on every cloud/admin account** + joiner/mover/leaver process. | ⬜ **Still yours** — organisational, not code. Most common CE failure. | S |

### P2 — Fast-follow (before or during the ISO evidence period)

| # | Recommendation | Status |
| --- | --- | --- |
| **R7** | Expose the governance functions through the API: retention config, access-review, AI-decision-records export. | ✅ **DONE** — 4 endpoints, tenant-scoped, role-gated, audited, streamed. 14 tests. *Portal UI on top of them remains outstanding.* |
| **R11** | App-level request-body size cap. | ✅ **DONE** — [`install_body_size_limit`](api/errors.py), 2 MiB default. Checks `Content-Length` **and** measures chunked streams (a header can be lied about). 5 tests. |
| **R8** | Flip the portal CSP from report-only to **enforcing** after staging telemetry. | ⬜ Deliberately not flipped blind — needs staging telemetry first, or it breaks the portal. |
| **R9** | Session controls: shorter token TTL with refresh + server-side idle timeout (today: stateless 1-hour JWT). | ⬜ Behaviour-changing for signed-in users; wants a product decision on re-auth frequency. |
| **R10** | **Centralise and retain your own logs** (6–12 months). | ⬜ Infrastructure, not code. |
| **R12** | Distributed rate limiting at the gateway once >1 API replica. | ⬜ Infrastructure; the in-process limiter is documented as per-worker by design. |
| **R17** | **Next.js 15 → 16** to clear the `sharp`/libvips advisories (a breaking major bump). | ⬜ **Proposed, not applied.** Non-breaking patches already applied (Next 15.5.0 → 15.5.23, clearing 8 high advisories). Residual exposure is low: the portal uses **no `next/image`**, so the Image Optimization API — the vulnerable path — is never invoked. Schedule the major bump with a full regression pass. |

### P3 — Nice to have / maturity

| # | Recommendation |
| --- | --- |
| **R13** | Annual **penetration test** — expected by enterprise buyers, and useful evidence for A.8.8. |
| **R14** | `security.txt` + a published vulnerability-disclosure policy. |
| **R15** | SIEM/webhook export of OwlSOC's *own* audit log (clients increasingly ask to monitor their vendors). |
| **R16** | Continuous AI-drift dashboards over the AI-decision + feedback records (beyond the scheduled regression gate). |

---

## 4. The organisational track (what actually earns the certificate)

Nothing in this list is code. This is the work that converts strong engineering into a certificate.

**Foundations (do once, reuse across all three schemes)**
1. Define **scope** (which entity, which systems, which locations).
2. **Asset inventory** — devices, cloud services, data stores, suppliers.
3. **Risk assessment methodology + risk register**, then the **Statement of Applicability** (27001) and
   an **AI risk + impact assessment** (42001).
4. **Policy set**: information security, access control, incident response, data retention, key
   management, secure development, supplier management, acceptable use, **AI use**.
5. **Supplier assurance**: signed DPAs and a published subprocessor list (Supabase, Anthropic, your
   host, email provider), plus their certificates on file.

**Operate (the part you cannot compress)**
6. Run the system: security reviews, access reviews, incident log, change records, training records.
7. **Internal audit** + **management review** — both mandatory, both commonly missed by first-timers.
8. Accumulate ~3 months of evidence before booking Stage 2.

**Certify**
9. CE self-assessment → (optionally) CE Plus audit.
10. ISO 27001 Stage 1 (documentation) → Stage 2 (implementation) → surveillance audits.
11. ISO 42001 — reuse the ISMS skeleton; add AI-specific governance.

**Suggested sequence:** **CE now** (weeks, unlocks procurement) → **ISO 27001** (6–12 months) →
**ISO 42001** (largely incremental once the ISMS exists). Running 27001 and 42001 with the same
management system and a combined audit is usually materially cheaper than two cold starts.

---

## 5. What you can honestly say to a client today

Say this:

- *"OwlSOC is built to the technical control expectations of ISO 27001 and Cyber Essentials — tenant
  isolation enforced in the database, MFA/SSO, encryption in transit and at rest, an immutable audit
  log, per-tenant data retention and deletion, and dependency scanning gated in CI. We can evidence
  each with code and tests."*
- *"For AI governance we maintain an AI system card, a human-approval gate on every containment
  action, and exportable AI decision records with human overrides — aligned to ISO 42001's technical
  expectations."*
- *"We are working toward certification; we are not certified today."*

Do **not** say: "we are ISO 27001 compliant", "CE certified", or "42001 compliant" until a
certificate exists. In a security product, an overstated compliance claim is the fastest way to lose
a deal at the security-review stage — and in the UK it risks a misleading-advertising complaint.

---

## 6. Verification behind this assessment

*(Refreshed after implementing the P1/P2 code recommendations above.)*

- **506 Python tests pass** (37 new), **95 portal tests pass**; portal typecheck + production build green;
  ruff/black clean.
- **Dependencies patched during this pass** — the advisory database updated mid-session and the
  routine caught it, which is the control working rather than a document claiming it does:
  `pillow` 12.2.0 → 12.3.0, `cryptography` 49.0.0 → 50.0.0 (both then re-audited **clean**), and
  Next.js 15.5.0 → **15.5.23**, clearing 8 high-severity advisories (SSRF, cache confusion, DoS,
  unauthenticated Server Function endpoint disclosure). The full suite was re-run on the upgraded
  cryptography — the Fernet secret-encryption path is unaffected.
- One advisory set remains open by choice (`sharp`/libvips, needs the breaking Next 16 bump) — see
  R17; the vulnerable image-optimization path is not reachable from this portal.
- Load-bearing guarantees re-verified with runnable tests: tenant isolation, residency, audit
  immutability, human-approval gate, no-autonomy, safe-degrade, auth, no-secret-leak.
- Supporting detail: [`OWLSOC_COMPLIANCE_CONTROLS.md`](OWLSOC_COMPLIANCE_CONTROLS.md) (control posture),
  [`OWLSOC_SECURITY_AUDIT.md`](OWLSOC_SECURITY_AUDIT.md) (security posture),
  [`OWLSOC_ISSUE_REVIEW.md`](OWLSOC_ISSUE_REVIEW.md) (issue review),
  [`docs/AI_SYSTEM_CARD.md`](docs/AI_SYSTEM_CARD.md) (42001 artefact).
- No Anthropic API calls were made producing this assessment.

*Cost and timeline figures are indicative industry ranges for a company of this size, not quotes.
Confirm with your chosen certification body. This document is not legal or certification advice.*
