# OwlSOC — System Guide & Client Onboarding Runbook

*The **operator/technical** reference: how the whole system works end to end, and the step-by-step
runbook for taking a client from signed contract to live service. Client-facing counterparts are
[How OwlSOC works](overview.md) and [Getting started](onboarding.md) — this document is the internal
version with the architecture, the real API calls, and the operational detail behind them.*

---

# Part 1 — How everything works

## 1.1 What OwlSOC is

OwlSOC is the **AI analyst layer** that sits on top of the security tools a client already runs. It
does not detect threats and does not store their telemetry of record — their SIEM keeps doing that.
It does the expensive human work: **triage, correlation, investigation, timeline-building, reporting
and recommendation**, at machine speed, 24/7.

The commercial promise is narrow and honest: AI handles the high-volume bottom ~90% of alerts;
confirmed incidents escalate to a human; and **nothing destructive ever executes without a human
approving it**.

## 1.2 Architecture at a glance

```
CLIENT'S TENANT (read-only)          OWLSOC PLATFORM
─────────────────────────            ───────────────────────────────────────────────────────

 Microsoft Sentinel ─┐                ┌──────────────── ENGINE (Python 3.12 / FastAPI) ────────┐
 Microsoft Defender  ├──► Connector ──►│ Normalize → Triage → Investigate → Report → Recommend │
 AWS Security Hub   ─┘   (read-only,  │   (canonical  (Axis-1   (Axis-2 LLM,   (structured)    │
 (+ GuardDuty)            per-tenant  │    schema)    determin-  optional)                     │
                          creds)      │                istic)                                  │
                                      └───────────────────────┬───────────────────────────────┘
                                                              │
                                              ┌───────────────▼──────────────┐
                                              │  HUMAN APPROVAL GATE          │  ← default deny
                                              │  (operator today, client      │
                                              │   approver fast-follow)       │
                                              └───────────────┬──────────────┘
                                                              │ approved only
                                      ┌───────────────────────▼───────────────────────┐
                                      │ Response connector (write scope, per-action)  │
                                      └───────────────────────────────────────────────┘

  PostgreSQL (Supabase) — every row tenant_id-scoped, RLS ENABLE + FORCE, immutable audit_log
  Portal (Next.js BFF)  — server-side only; the browser never calls the engine API directly
  Scheduler            — ingest / baseline / assets / retention on a cadence
```

**Three processes, one database.** The engine (FastAPI), the portal (Next.js), and the scheduler all
talk to one Postgres. Everything else is stateless, which is why the database backup *is* the backup.

## 1.3 The two-axis design (the load-bearing idea)

This is the single most important thing to understand — and the thing that makes the product
defensible in a security review.

| Axis | What it does | LLM? | Can it be absent? |
| --- | --- | --- | --- |
| **Axis 1 — deterministic triage** | Rules + baseline-deviation scoring → severity, priority, a **transparent score with per-signal weights**, correlation of alerts into cases. | **No** | Never. It always runs. |
| **Axis 2 — AI investigation** | Evidence-gathering investigation (timeline, MITRE ATT&CK, root-cause hypothesis), report narrative, recommendation wording. | Yes | **Yes** — it is strictly additive. |

The deterministic verdict is a **floor, not a fallback**. Every case keeps *both* verdicts. If the AI
tier is switched off, unavailable, times out, returns invalid output, or would breach data residency,
the case is still fully triaged, scored, persisted and shown — flagged `degraded`.

**The rule is degrade-not-fabricate:** quality may drop to the deterministic floor, but the system
never invents a fact, never silently drops an alert, and never auto-classifies something benign.

## 1.4 The pipeline, stage by stage

1. **Ingest** — a read-only connector pulls new alerts using the tenant's *own* encrypted credentials.
   One malformed record is isolated and skipped; a systemic DB outage aborts the run loudly rather
   than silently churning. Connector failure marks the source unhealthy and raises an operator alert.
2. **Normalize** — every source maps into one canonical `Alert` (OCSF-aligned): entities, indicators,
   ATT&CK techniques, plus the **raw vendor payload retained as evidence**.
3. **Triage** — deterministic scoring and correlation into a `Case` with severity, priority, and a
   score breakdown showing exactly which signals contributed and by how much.
4. **Investigate** *(Axis 2, high-priority cases)* — a bounded agentic loop gathers evidence via
   allow-listed tools and builds a chronological, **evidence-cited** timeline. Uncited claims are
   demoted to `unresolved_questions` rather than asserted.
5. **Report** — structured `Report`: executive summary, technical summary, evidence, timeline, ATT&CK
   mapping, recommended actions. The AI may **reword**, never add facts, entities or techniques.
6. **Recommend** — containment actions proposed as data (`revoke_session`, `block_ip`, …), each with
   reversibility and blast radius.
7. **Human approval gate** — an action executes only after a human approves. The recommender can
   never be the approver; non-human subjects are rejected; irreversible actions need a second
   confirmation.
8. **Notify** *(optional)* — service-desk and/or SOC-staff email, rate-limited and digest-collapsed so
   a storm never floods an inbox. Off by default; residency-gated.
9. **Feedback** — an analyst's true/false-positive verdict is captured and feeds AI performance
   monitoring.

## 1.5 Multi-tenancy and isolation

Isolation is **dual-enforced** — this is the answer to the first question every client security team asks.

- **Application layer** — `resolve_tenant` pins a client principal to the tenant in its JWT. A client
  cannot name another tenant; an operator must name one explicitly.
- **Database layer** — every tenant table carries `tenant_id` with Row-Level Security **ENABLE + FORCE**.
  `FORCE` binds even the table owner, so the classic owner-bypass does not exist. The policy compares
  against a transaction-local GUC (`app.current_tenant`) that is **NULL when unset — yielding zero
  rows, never a cross-tenant leak**.
- **Operator access** is an additive **SELECT-only** RLS policy keyed on a separate GUC. Operator
  transactions set no tenant, so any write still hits the per-tenant `WITH CHECK` and cannot cross.
- Connections are short-lived with `SET LOCAL`, so tenant context can never leak between requests —
  even through a transaction-mode connection pooler.
- The app runs as a **NOSUPERUSER / NOBYPASSRLS** role, and production **refuses to boot** under a
  privileged role.

## 1.6 The AI layer — providers, residency, and failure

The LLM sits behind a `JudgementProvider` interface with a resilience wrapper, which buys three things:

- **Per-tenant provider choice** — Claude (Anthropic), Azure OpenAI, Microsoft Security Copilot,
  self-hosted, or **none** (deterministic only). A client can run the product with no AI egress at all.
- **Residency enforcement at the boundary** — each provider declares a `data_destination`, checked
  against the tenant's allowed set *before* it is ever used. A mismatch degrades to deterministic; the
  pipeline never constructs a provider itself, so this cannot be bypassed.
- **Resilience** — bounded timeout, bounded retry, circuit breaker. Repeated failures open the circuit
  and enrichment is skipped, keeping the deterministic floor.

**Prompt injection** is treated as a first-class threat: ingested alert text is fenced as untrusted
**data**, never instructions, and cannot redirect tool use, change tenant scope, or escalate bounds.

## 1.7 Audit, evidence and data governance

- **Immutable audit log** — append-only enforced in the database (REVOKE + a `BEFORE UPDATE/DELETE`
  trigger), recording every connector call, AI action, recommendation, approval and execution with
  who/what/when. Exportable per tenant as CSV/JSON (the export is itself audited before data leaves).
- **AI decision records** — per case: the AI verdict (source, true/false-positive, confidence), the
  human oversight action (approve/reject, who and when), and analyst feedback/override. Exportable as
  AI-validation evidence.
- **Retention** — an optional per-tenant retention window purges operational data on a schedule. It
  never touches the audit log. Off unless configured (the safe default is retain).
- **Offboarding** — purges all substantive/PII data while **retaining the immutable audit trail** (the
  evidence the deletion happened) and tombstoning the tenant.
- **Secrets** — connector credentials are encrypted at rest (Fernet/MultiFernet) with rotation
  support; only ciphertext and a fingerprint are stored; never returned to the portal or logged.

## 1.8 Deployment topology

| Component | What it is | Notes |
| --- | --- | --- |
| **Engine** | FastAPI container (`Dockerfile`) | Stateless. Hosts `/v1`. Interactive docs disabled in production. |
| **Portal** | Next.js container (`portal/Dockerfile`) | **Server-side BFF** — the browser never calls the engine directly, so there is no cross-origin API surface and the session cookie is httpOnly. |
| **Database** | PostgreSQL (Supabase) | All durable state. PITR backups; migrations applied in lexical order and recorded. |
| **Scheduler** | Long-running process | Ingest / baseline / assets / retention, per tenant, with overlap protection and graceful SIGTERM. |
| **Secrets** | Environment / secrets manager | `AUTH_JWT_SECRET`, `CONNECTOR_SECRET_KEY`, `DATABASE_URL`. The connector key is stored **separately from the database** so a DB restore alone never reconstitutes plaintext credentials. |

Full deployment steps: [`DEPLOYMENT.md`](DEPLOYMENT.md). Backup/restore and the drill record:
[`BACKUP_RESTORE.md`](BACKUP_RESTORE.md).

## 1.9 What happens when things break

| Failure | Behaviour |
| --- | --- |
| LLM provider down / slow / invalid output | Degrade to the deterministic verdict, flag `degraded`, raise an operator alert. Never drop, never auto-benign. |
| Connector down or throttled | Source marked unhealthy, visible on the client's **Sources** page; other sources and tenants keep running. |
| Database unavailable | Bounded retry, then a typed failure and circuit break; readiness goes unhealthy so traffic stops being routed. |
| Email provider fails | Bounded retry, ledger records the failure, operator alerted. Never blocks the pipeline. |
| Scheduler job overruns | Cannot re-fire concurrently; the overrun is recorded and alerted after repeated failures. |
| Unhandled application exception | Opaque 500 to the caller (no internals), full detail logged server-side, operator alert raised. |

---

# Part 2 — Onboarding a client

**Roles:** *operator* = OwlSOC (us, cross-tenant). *Client* = the customer's security/IT staff
(own tenant, read-only). *Client approver* = a senior client user who can approve/reject containment.

**Rule of thumb:** the client never touches connector credentials in the portal, and OwlSOC never asks
for a write scope during onboarding. Everything below is read-only.

## Phase 0 — Before you start (commercial + information gathering)

Collect from the client:

| Item | Why |
| --- | --- |
| Tenant slug + display name | Their isolated tenant identity. |
| Which sources (Sentinel / Defender / AWS Security Hub) | Determines connectors + credentials. |
| **Data residency requirement** (e.g. UK/EU only) | Decides whether the AI tier can be enabled and which provider. |
| AI investigation: on or off | Off = deterministic only, zero AI egress. |
| User list: name, email, role | Provisioning. |
| SSO details (Entra / Google / SAML-OIDC) or email domain | Sign-in method. |
| Service-desk + SOC email addresses (optional) | Notification routing. |
| Retention requirement (days) | Data-governance configuration. |

Also complete on your side: signed contract/DPA, subprocessor disclosure (Supabase, and the model
provider if the AI tier is on), and the agreed escalation path.

## Phase 1 — Provision the tenant (operator wizard)

In the operator portal → **Tenants & onboarding** → *Onboard a tenant*. Four steps, all API-backed:

**Step 1 — Create the tenant**
```
POST /v1/tenants           { "tenant_id": "acme-corp", "name": "Acme Corporation" }
```

**Step 2 — Store connector credentials** (write-only; the form clears them and only a masked
confirmation returns)
```
PUT  /v1/tenants/acme-corp/connectors/azure_sentinel
     { "residency": "uk", "credentials": { "tenant_id": "...", "client_id": "...", "client_secret": "..." } }
```
The response echoes **field names + a fingerprint only** — values are never shown again.

**Step 3 — Set the AI provider** (this decides data destination/residency)
```
PUT  /v1/tenants/acme-corp/provider     { "provider": "none" | "claude" | "azure_openai" | ... }
```

**Step 4 — Provision the first user**
```
POST /v1/tenants/acme-corp/users        { "email": "analyst@acme.com", "role": "client" }
```

Every step is written to the immutable audit log.

## Phase 2 — Connect the sources (client-side, read-only)

What the **client** creates in their own tenant — least privilege, nothing more:

- **Microsoft Sentinel / Defender** — an Entra app registration granted **Log Analytics Reader /
  Microsoft Sentinel Reader** (read-only). They share the tenant/client id + secret with you over an
  agreed secure channel (never email).
- **AWS Security Hub / GuardDuty** — an IAM role that **trusts OwlSOC's AWS principal, gated by an
  external ID**, granting `AWSSecurityHubReadOnlyAccess`. OwlSOC assumes that role per fetch — no
  long-lived AWS keys.

Verify on the client's **Sources** page: each connector should show **Ok** with a recent pull.

## Phase 3 — Configure the tenant

| Setting | Endpoint | Guidance |
| --- | --- | --- |
| AI investigation on/off | `PUT /v1/tenants/{id}/ai` | Off unless residency allows the chosen provider. |
| Email notifications | `PUT /v1/tenants/{id}/email-config` | **Off by default.** Set severity threshold, hourly cap, digest threshold, and the intake addresses. |
| Data retention | (repository: `set_retention_policy`) | Set to the client's contractual window. Absent = retain indefinitely. |
| Response write grants | `PUT /v1/tenants/{id}/response-grants` | **Leave all off** at launch. Only grant per-action, in writing, when the client opts into response. |
| Autonomy | `PUT /v1/tenants/{id}/autonomy` | Master switch stays **off**. Preview capability only. |
| Critical assets | `PUT /v1/tenants/{id}/critical-assets` | Assets OwlSOC may never autonomously act on. |
| SSO policy | `PUT /v1/tenants/{id}/sso` | Per-tenant Entra/Google/SAML-OIDC; SSO satisfies the MFA requirement. |

## Phase 4 — Users and access

- Provision each user with the **minimum role**: `client` (read-only) by default; `client_approver`
  only for the named individuals authorised to approve containment.
- **MFA is required.** Either the client's IdP via SSO, or TOTP enrolment on first sign-in.
- Account creation and role changes are **operator-managed** (self-serve user management is a
  fast-follow), so every change lands in the audit log.
- Record the agreed access list — this becomes the input to the periodic **access review**
  (`list_access_review` returns members, roles, and last activity per tenant).

## Phase 5 — Validate before you hand over

Do not hand over until all of these pass:

- [ ] Both connectors report **Ok** with a recent successful pull on the Sources page.
- [ ] Alerts are landing and cases are being produced (Command centre shows non-zero counts).
- [ ] Open a case: plain-language summary, triage verdict with score breakdown, entities/indicators,
      and **source finding IDs** that pivot correctly back into the client's own console.
- [ ] Severity/priority distribution looks sane for their environment (no everything-is-P1).
- [ ] If the AI tier is on: an investigation attaches with an **evidence-cited** timeline and ATT&CK.
- [ ] If email is on: send a test, confirm it reaches the intake address and threads sensibly.
- [ ] Sign in as the client user yourself — confirm they see **only** their tenant.
- [ ] Audit export downloads and contains the onboarding events.

## Phase 6 — Handover to the client

Walk them through, live (30–45 minutes):

1. The **Command centre** — open cases by priority, connector health, what needs attention.
2. **Working a case** — read the plain-language summary first, then the score breakdown, then the
   evidence; pivot to their own console using the source finding IDs.
3. **The human-in-the-loop model** — OwlSOC recommends, a human approves, everything is audited.
   Be explicit that nothing executes on its own.
4. **Settings they control** — AI on/off, email routing, audit export.
5. **Feedback** — mark true/false positive; explain that this tunes future triage.
6. Point them at [Getting started](onboarding.md) and the [User guide](user-guide.md).
7. Confirm the **escalation path** and support SLA in writing.

## Phase 7 — Ongoing operations

| Cadence | Task |
| --- | --- |
| Continuous | Monitor operator alerts (connector failures, app exceptions, email/scheduler failures). |
| Daily | Review new P1/P2 cases before the client does; keep the approval queue clear. |
| Weekly | Dependabot PRs — review, merge, confirm CI audit gate green. |
| Monthly | Connector health + ingest-volume trend per tenant; investigate silent sources. |
| Quarterly | **Access review** per tenant (confirm the user list and roles are still correct); restore drill; review retention settings. |
| Scheduled | LLM-eval calibration regression gate (CI) — investigate any regression before it reaches clients. |

## Phase 8 — Offboarding

1. Confirm the deletion request in writing, and confirm what the contract says is retained.
2. Disable connectors; ask the client to revoke the Entra app registration and the AWS role trust.
3. Run the purge (operator-only, audited before execution):
   - **Deleted:** cases, alerts, reports, recommendations, response actions, feedback, assets,
     baselines, connector credentials, email config/ledger, users, and all per-tenant configuration.
   - **Retained:** the **immutable audit log** — including the offboarding event itself — because it
     is the evidence the deletion happened. The tenant row is tombstoned, not removed.
4. Provide the client a final **audit export** if requested.
5. Record the completion date against the contract.

> The purge logic is built and tested (`purge_tenant`). The operator-facing `DELETE /v1/tenants/{id}`
> route is a deliberate outstanding item — it is destructive and gated behind explicit sign-off. See
> [`OWLSOC_COMPLIANCE_READINESS.md`](../OWLSOC_COMPLIANCE_READINESS.md) R5.

---

## Related documents

| Document | Audience |
| --- | --- |
| [How OwlSOC works](overview.md) · [Getting started](onboarding.md) · [User guide](user-guide.md) | **Client** |
| [Technical Q&A](technical-qa.md) · [Glossary](GLOSSARY.md) | Client security review |
| [AI system card](AI_SYSTEM_CARD.md) | AI governance / ISO 42001 |
| [Deployment](DEPLOYMENT.md) · [Backup & restore](BACKUP_RESTORE.md) · [Dependency policy](DEPENDENCY_POLICY.md) | **Operator** |
| [Compliance controls](../OWLSOC_COMPLIANCE_CONTROLS.md) · [Compliance readiness](../OWLSOC_COMPLIANCE_READINESS.md) | Compliance track |
