# OwlSOC — Technical Q&A / Security & Operations FAQ

*The questions security and IT leaders ask in client meetings, answered plainly and honestly.
Everything here describes what the product actually does today; where something is planned rather
than built, it says so.*

## Contents

- [How OwlSOC connects](#how-owlsoc-connects)
- [How OwlSOC acts and responds](#how-owlsoc-acts-and-responds)
- [The AI](#the-ai)
- [Data handling & security](#data-handling--security)
- [Accuracy & trust](#accuracy--trust)
- [Reliability & availability](#reliability--availability)
- [Integration & notifications](#integration--notifications)
- [Compliance posture](#compliance-posture)
- [Common objections, answered straight](#common-objections-answered-straight)

---

## How OwlSOC connects

**Q. What access does OwlSOC need to our environment?**
**Read-only access to the security tools you already run.** OwlSOC connects with
least-privilege, read-only credentials and pulls alerts plus the telemetry around them on demand:

- **Azure Sentinel / Microsoft Defender alerts** — an Entra ID app registration granted
  **Log Analytics Reader / Microsoft Sentinel Reader** (read-only).
- **AWS Security Hub (incl. GuardDuty findings)** — a role in your account that trusts OwlSOC's AWS
  principal, protected by an **external ID**, granting the AWS-managed
  **`AWSSecurityHubReadOnlyAccess`** policy. OwlSOC assumes that role per fetch.
- **Microsoft Defender for Endpoint** *(optional, for attack-surface/posture views)* — the read
  scopes documented in the Defender connector (e.g. `Machine.Read.All`).

There is **no agent to install, no inbound firewall rule, and no write access**. The connection is
outbound from OwlSOC, read-only, and on-demand.

**Q. Can OwlSOC change anything in our environment?**
**Not without a human approving it — and not at all unless you've granted write access.** By
default OwlSOC holds **zero write scopes**. The ability to execute a containment action (e.g.
revoke a session, block an IP) is a separate, per-action, default-deny permission that you opt into
— and even then, every execution requires an explicit human approval first (see the next section),
runs through a least-privilege write connector, is audited immutably, and can be globally halted by
a kill-switch. Reversible actions carry a recorded undo path.

**Q. Where do our connector credentials live?**
Encrypted at rest (authenticated encryption — Fernet) in OwlSOC's database, keyed per tenant. The
encryption key lives in a secrets manager, never in the database or the code — so a database copy
alone exposes no usable credential. Credentials are never logged, never shown in any UI or API
response (only a non-reversible fingerprint), and are never entered on the sign-in screen.

## How OwlSOC acts and responds

**Q. What happens to an alert, end to end?**
Every alert follows the same pipeline:

1. **Ingest** — pulled read-only from your tool (idempotent: re-pulls never duplicate).
2. **Normalize** — mapped to one canonical schema (aligned to OCSF and MITRE ATT&CK), so analysis is
   identical regardless of source.
3. **Triage** — severity, priority, and a **transparent score with its exact breakdown** (e.g.
   *"privileged identity involved (+20)"*). This deterministic layer always runs.
4. **Correlate** — related alerts are grouped into one **Case**, so you handle one incident, not
   twenty fragments.
5. **Investigate** *(when AI is enabled)* — evidence is gathered from your own data; a chronological
   timeline, root-cause hypothesis, and ATT&CK mapping are built, every claim tied to retrieved
   evidence.
6. **Report** — an analyst-grade write-up: summary, evidence, timeline, ATT&CK, recommended actions.
   Exportable as PDF.
7. **Recommend → human approval → (execute)** — containment is **recommended**, never auto-executed.
   A human approves or rejects each action; non-reversible actions require an explicit second
   confirmation; everything is audited.

**Q. What is deterministic and what is AI?**
The **deterministic layer** (rules engine) does ingestion, normalization, scoring, correlation, and
a baseline report — it always runs and always produces a result. The **AI layer** sits on top,
optionally: it enriches the triage verdict, runs the investigation, and refines the report
narrative. If the AI is off — or fails — you still get full deterministic triage, correlation,
severity, and a report. The AI never replaces the deterministic floor; it adds depth to it.

**Q. Can OwlSOC act on its own?**
**No.** Three independent mechanisms enforce this: (1) every containment action requires an explicit
human approval — the AI cannot approve anything, and the recommender can never be the approver;
(2) write access is per-action and default-deny — without your grant there is nothing to execute
with; (3) autonomous response is governed by a **master switch that is off** and stays off until the
AI's accuracy is independently proven through measured calibration — and is further constrained by
fail-closed rails (confidence floors, a per-window action cap, a protected critical-asset list, and
a global kill-switch). This is a product rule that cannot be configured away.

**Q. Who does the approving?**
OwlSOC's analysts operate the approval gate as part of the managed service, and your own
**designated approvers** (a senior-analyst role assigned during onboarding) can approve or reject
each action directly on the case page — with a mandatory extra confirmation for non-reversible
actions. Read-only users see every recommendation and its status but cannot decide. If an approver
is unavailable, nothing times out into action: recommendations simply wait — the safe state is
always "not executed".

## The AI

**Q. Whose AI is it? What model do you use?**
The AI capability is **part of the OwlSOC product**; the underlying model is configured per tenant
by your operator rather than baked in. The reason we frame it this way: the question that actually
matters for your risk and compliance review is *where your data is allowed to go*, and that is fixed
contractually per tenant (next question) regardless of which model runs. Clients control **whether**
AI runs for their tenant (an on/off setting in the portal); they never need to — and cannot —
select a model, and switching it on can never change where data goes.

**Q. We're a Microsoft shop / compliance-restricted — can the AI run without our data leaving our environment?**
**Yes — that is a built-in deployment option.** The AI layer is pluggable per tenant, and the
options include running the AI **inside your own Azure tenant** (Azure OpenAI) or on
**self-hosted, no-third-party-egress infrastructure**. Each AI option declares its *data
destination*, and OwlSOC enforces a per-tenant allowlist of permitted destinations: the check runs
**before any data leaves** — a provider whose destination isn't on your tenant's list is never
called at all; the case degrades to the deterministic layer instead. OwlSOC never silently routes
your data somewhere you haven't agreed to, and the same default-deny residency control governs
outbound email.

**Q. What does the AI decide — and what can't it decide?**
The AI **classifies, investigates, and writes**. It cannot **approve or execute** anything: response
actions require human approval, and the approval gate structurally rejects any AI identity. It
cannot **create** response actions either — recommended actions come from a fixed, allowlisted
catalogue driven by the case's own entities; the AI may refine their wording but cannot add an
action, a target, or a priority. And it cannot *invent* facts into the record: report facts
(entities, indicators, techniques, evidence) are copied from the case data; the AI may refine the
narrative but may not add a fact, entity, or evidence item the underlying data doesn't contain, and
investigation claims must cite the evidence items actually retrieved (an investigation that hits its
time/step bounds is marked as partial rather than padded out). When the AI is honestly unsure, it
says so — the true/false-positive verdict stays undetermined and the case is flagged for review —
rather than guessing.

**Q. What happens if the AI service goes down?**
OwlSOC **degrades safely**: a circuit breaker detects the failure, the pipeline falls back to the
deterministic layer, the case is clearly marked as degraded (so nobody mistakes a deterministic
report for an AI-enriched one), and the operator is alerted. No alert is dropped, delayed
indefinitely, or fabricated because the AI was unavailable.

## Data handling & security

**Q. How is our data kept separate from other clients?**
**Two independent layers.** At the application layer, every request is pinned to your tenant —
a client identity can never query another tenant (cross-tenant requests are refused). Independently,
the database itself enforces **row-level security** on every tenant-data table — even if an
application bug passed the wrong tenant ID, the database would return nothing. Isolation is enforced
*below* the application, not just by it, and it is explicitly tested in the product's test suite.

**Q. What data does OwlSOC process and store?**
The security telemetry needed to do the job: the **alerts** your tools raise (including their raw
payloads, retained as evidence), the **events/entities** around them gathered during investigation,
the resulting **cases, reports, and recommendations**, behavioural **baselines** (e.g. usual
sign-in countries/hours per identity), asset/exposure inventory if Defender is connected, and an
immutable **audit log** of every action OwlSOC itself took. OwlSOC does **not** ask for, store, or
process your users' passwords, your business documents, or anything outside the security telemetry
of the connected tools.

**Q. Is our data used to train AI models?**
**No.** Your data is used to analyse your own alerts, and for nothing else. OwlSOC does not train
models on client data. The per-tenant behavioural baseline (what "normal" looks like for your
identities) is statistical state scoped to your tenant — it is not shared and is not model training.

**Q. Where does OwlSOC itself run, and who are the sub-processors?**
The platform runs as stateless services on a managed cloud host with the database (and
authentication) on **Supabase** (managed Postgres). The sub-processors involved depend on your
configuration, and each is governed by the default-deny residency controls above: Supabase (database
+ auth, always), the platform's cloud host (always), the **AI provider only if AI is enabled for
your tenant and only the one your residency permits** (which can be inside your own Azure tenant or
self-hosted — i.e. no third-party AI sub-processor at all), an email relay **only if you enable
email notifications and egress is granted**, and an error-monitoring service (which receives
scrubbed error events — no tenant data, no request bodies) only where enabled.
**[⚠ TO BE FINALISED commercially: the named hosting provider, data region(s) offered, and the
formal sub-processor list for your DPA.]**

**Q. How long is our data retained — and can we have it deleted?**
Honest answer: today, data is retained for the life of the service; a **formal retention policy and
a tenant-deletion workflow are being finalised** before first clients (it is a tracked open item
from our own security audit, not something we'll paper over). What exists now: your data is
tenant-isolated and exportable (below), and connector credentials can be rotated/replaced at any
time. **[⚠ TO BE FINALISED: retention durations per data class and the contractual deletion SLA.]**

**Q. Can we get our data out (during service, or if we leave)?**
Yes — everything the portal shows is served by OwlSOC's authenticated API, so your cases, reports
(including PDF), timelines, and audit entries for your tenant are retrievable programmatically at
any time. A packaged offboarding export is part of the retention/deletion work above.

**Q. Encryption, authentication, audit?**
TLS in transit (HSTS pinned at both the API and portal); connector secrets encrypted at rest with
**authenticated encryption** (AES-based, via the vetted `cryptography` library — no home-grown
crypto), key held outside the database; sign-in is via Supabase Auth — email + password +
**multi-factor authentication** (authenticator-app TOTP), or **your own SSO** (Entra, Google, or
SAML/OIDC) with your IdP's MFA honoured; sessions are httpOnly cookies (the browser never holds a
raw API token); and **every** connector call, AI action, configuration change, and response decision
is written to an **append-only audit log** that the database itself refuses to update or delete —
with secrets and personal recipient addresses kept out of it by design.

## Accuracy & trust

**Q. How do you know the AI's judgements are any good?**
Three honest layers. **(1) Evaluation:** OwlSOC ships with an evaluation harness of ground-truth
scenarios. The always-on **deterministic tier has been measured against it** (in the current run:
every scenario produced a verdict, 100% recall on true positives, zero missed criticals — and a
false-positive rate slightly above its target, which we report rather than hide). The **AI tier's
calibration run is pending** — and that is exactly why autonomous response is locked off: it stays
off *until* the AI's confidence calibration is measured and proven, by design, not by promise.
**(2) Structural grounding:** facts come from your data, not the model (see "What can't it decide"),
so the failure mode is a wrong *interpretation*, not an invented *fact* — and every report preserves
the source finding IDs so your analysts can verify any claim in your own console in seconds.
**(3) Human-in-the-loop:** uncertain cases are flagged as needing review rather than silently
classified, every response action needs a human decision, and your analysts' true/false-positive
verdicts feed back into triage (confirmed false positives are suppressed transparently, with the
suppression visible in the score breakdown).

**Q. What happens when OwlSOC is unsure?**
It says so. Cases carry an explicit confidence indicator; when the evidence doesn't support a
confident verdict, the true/false-positive determination is left **undetermined** and the case is
marked *"uncertain — needs review"* and escalated to human judgement rather than auto-resolved.

**Q. Will OwlSOC catch everything?**
**No SOC — human or AI — catches everything, and you should distrust any vendor who claims
otherwise.** What OwlSOC commits to: every alert your tools raise is triaged consistently and none
is silently dropped (failures are loud, not silent); detection coverage itself stays with your
existing tools (OwlSOC analyses what they detect); every conclusion is verifiable against your own
data via preserved source IDs; and misses, once identified, become feedback that tightens triage.
If a connector or any pipeline stage fails, the operator is alerted — the system never pretends to
be working when it isn't.

## Reliability & availability

**Q. What happens when something fails?**
The design rule is **degrade safely, never silently stop, never lose data**:

- **Database outage** — bounded retries with a fail-fast circuit breaker; ingestion is idempotent,
  so a recovered run re-applies cleanly with no duplicates and no loss.
- **Connector outage / throttling** — recorded per-tenant, retried on schedule, and surfaced as an
  operator alert after consecutive failures; alerts still exist in your source tool and are picked
  up on recovery.
- **AI outage** — safe degrade to deterministic (above).
- **Email delivery failure** — bounded retries, then recorded and operator-alerted; the case always
  remains in the portal regardless.
- **Application errors** — caught, returned as opaque errors (no internals leak), and raised to the
  operator dashboard.

**Q. What are your coverage hours / SLA?**
Automated triage and investigation run **24/7** — alerts are processed the moment they're pulled,
day or night. Human review and the operation of the approval gate are provided per the agreed
service level. **[⚠ TO BE FINALISED with your contract: human-review coverage hours, response-time
targets per priority (e.g. P1/P2), and escalation contacts — do not commit verbally beyond the
signed SLA.]**

## Integration & notifications

**Q. How does OwlSOC fit our existing workflow?**
Three ways, all built: (1) the **portal** — your team's console for cases, reports, timelines, and
settings; (2) **email notifications** — a ticket-friendly email to your **service desk / ITSM
intake** and/or a richer one to your **SOC staff**, triggered by a severity threshold you set, with
flood protection (an hourly cap and automatic digesting so a noisy night never floods your queue);
(3) **pivot-back IDs** — every case preserves the source finding IDs from your own tools, so your
analysts can jump from any OwlSOC claim straight to the original record in Sentinel or AWS. Reports
export to PDF.

**Q. Is there an API?**
Yes — the portal itself runs entirely on OwlSOC's authenticated, versioned API, so everything the
portal shows is available programmatically to your tenant. Direct SIEM/webhook export of OwlSOC's
case and audit data is on the roadmap but **not built today**.

## Compliance posture

**Q. Are you SOC 2 / ISO 27001 / Cyber Essentials certified?**
**Not yet — and we won't claim otherwise.** What exists today is the *technical control posture*
those frameworks expect, independently audited at the code level: role-based access control with
database-enforced tenant isolation, MFA/SSO, encryption in transit and at rest, an append-only audit
trail, hash-pinned dependencies with clean vulnerability audits, monitoring and operator alerting,
fail-closed production guards, and a documented backup/restore procedure with recovery targets.
Certification itself additionally requires organisational process (written policies, evidence
collection over time, external audit) — that is in progress as a business activity, and we're happy
to share the current security-posture audit under NDA.

## Common objections, answered straight

**"Are you replacing our SIEM?"**
No. Your SIEM and security tools stay exactly where they are — detection and storage remain theirs.
OwlSOC is the **analyst layer on top**: it reads what your tools detect and does the triage,
correlation, investigation, and reporting a human Tier-1/Tier-2 team would do.

**"Does our data train your AI?"**
No. Your data analyses your alerts; it is not used to train models, and tenant data is isolated at
the database layer. If your compliance posture requires it, the AI can run inside your own Azure
tenant or on self-hosted infrastructure so the data never leaves your environment.

**"What if the AI is wrong?"**
Then the deterministic layer, the evidence trail, and a human catch it: facts are copied from your
data (the AI can't invent them), every claim links back to your own tool's records, uncertain cases
are flagged rather than auto-resolved, and **no action is ever taken on your environment without a
human approving it**. Your analysts' feedback then suppresses the repeat.

**"Can it act on its own?"**
No — structurally, not just by policy. There is no write access unless you grant it per action; no
execution without human approval; autonomy is master-switched off until calibration is proven; and
a global kill-switch can halt all response execution instantly — including actions already approved
but not yet executed (undo deliberately keeps working even then, so halting response can never trap
you in a containment you want lifted).

---

*Questions not covered here? Ask — and where the honest answer is "not built yet," that's the
answer you'll get. See also: [How OwlSOC works](overview.md) · [Onboarding](onboarding.md) ·
[User guide](user-guide.md).*
