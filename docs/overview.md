# How OwlSOC works

*A plain-language overview for security and IT leaders evaluating or adopting OwlSOC.*

OwlSOC is an **AI-driven Security Operations Centre (SOC)**. It connects — read-only — to the
security tools you already run, automatically triages and investigates the alerts they raise, and
produces an analyst-grade report with recommended actions. The high-volume triage and investigation
work that normally consumes a Tier-1/Tier-2 analyst's day happens in seconds, around the clock.

OwlSOC does **not** replace your SIEM or your tools. Detection and storage stay exactly where they
are. OwlSOC adds the expensive human layer on top: triage, correlation, investigation,
timeline-building, and reporting.

> **The one rule that governs everything:** OwlSOC never takes a containment or response action on
> your environment without an explicit human approval. That is a hard product rule, not a setting
> you can switch off. See [The human-in-the-loop model](#the-human-in-the-loop-model).

## Contents

- [What OwlSOC is](#what-owlsoc-is)
- [How it connects to your tools (read-only)](#how-it-connects-to-your-tools-read-only)
- [How an alert flows through OwlSOC](#how-an-alert-flows-through-owlsoc)
- [What you see: the Command centre](#what-you-see-the-command-centre)
- [Inside a case](#inside-a-case)
- [The human-in-the-loop model](#the-human-in-the-loop-model)
- [The AI on/off concept](#the-ai-onoff-concept)
- [Email notifications (optional)](#email-notifications-optional)
- [How your data is handled](#how-your-data-is-handled)
- [Where to go next](#where-to-go-next)

## What OwlSOC is

OwlSOC sits on top of your existing security stack as an **AI analyst layer**:

| You bring | OwlSOC adds |
| --- | --- |
| Your SIEM / cloud security tools (Azure Sentinel, AWS Security Hub, Microsoft Defender) | Read-only connectors that pull alerts + supporting telemetry on demand |
| The alerts those tools raise | Automated triage, correlation, and investigation of each alert |
| Your security/IT team's time | Analyst-grade reports, severity, MITRE ATT&CK mapping, and recommended actions — consistently, 24/7 |

The value is **speed** (alert to enriched investigation in seconds/minutes), **cost** (a fraction of
a staffed Tier-1/Tier-2 SOC), and **consistency** (every alert investigated to the same standard).

## How it connects to your tools (read-only)

OwlSOC uses lightweight, **least-privilege, read-only** connectors that authenticate into your
tenant/account and pull alerts and the events around them when needed. At launch the supported
sources are:

- **Azure Sentinel** (and Microsoft Defender alerts)
- **AWS Security Hub** — including GuardDuty findings (ASFF)
- **Microsoft Defender for Endpoint** — device inventory and exposure, used for the attack-surface
  and posture views

The connectors request only the minimum **read** scopes they need. There is **no write access** by
default — the ability to act on your environment is a separate, explicitly-granted permission that
only ever runs behind the human-approval gate (below). Connector credentials are stored encrypted
and are never shown back to you or anyone else.

Connector health is visible at a glance, so you always know OwlSOC is connected and pulling data:

![Client overview showing source health](assets/client/02-overview.png)

## How an alert flows through OwlSOC

Every alert follows the same pipeline:

```
  Your tools            OwlSOC (the AI analyst layer)
  ----------            -----------------------------
  Sentinel  ─┐
  Defender   ├─►  Ingest ─► Normalize ─► Correlate ─► Triage ─► Investigate ─► Report ─► Recommend
  AWS Hub   ─┘   (read-only) (one schema)  (group       (rules     (gather       (analyst   (containment
                                            related      + AI)      evidence,     write-up)   ideas)
                                            alerts                  timeline,                    │
                                            into a                  ATT&CK)              Human approval gate
                                            Case)                                               │
                                                                                       Execute (only after
                                                                                        a person approves)
```

1. **Ingest** — a connector pulls new alerts and related events from your tool.
2. **Normalize** — everything is mapped to one canonical shape (aligned to the open OCSF and MITRE
   ATT&CK standards), so the analysis is identical regardless of which tool the alert came from.
3. **Correlate** — related alerts are grouped into a single **Case** first, so you investigate one
   incident, not twenty disconnected alerts.
4. **Triage** — OwlSOC then classifies each case: severity, priority, blast radius, and whether it
   looks like a true positive. This always runs **deterministically** (transparent, explainable
   rules); if AI is enabled for you, the verdict is additionally enriched by AI.
5. **Investigate** *(when AI is enabled)* — OwlSOC gathers context, builds a chronological timeline,
   maps techniques to MITRE ATT&CK, and proposes a root-cause hypothesis — all grounded in evidence
   pulled from your own data.
6. **Report** — an analyst-grade write-up: summary, severity, evidence, timeline, ATT&CK mapping,
   and recommended actions.
7. **Recommend → approve → act** — OwlSOC *recommends* containment actions. Nothing is executed
   until a human approves it (see below).
8. **Feedback** — you can confirm a case as a true or false positive, which improves future triage.

## What you see: the Command centre

When you sign in, the **Overview** ("Command centre") gives you the state of your security
operations at a glance: open cases by priority (P1–P4), recent case volume, the status mix, the
health of your connected sources, and a prioritised "needs attention" list.

![Command centre overview](assets/client/02-overview.png)

From there, **Cases** is the working list — filterable by status, priority, and severity:

![Case list](assets/client/03-cases.png)

## Inside a case

Opening a case shows the full picture, structured so a technical reader can act immediately and also
pivot straight back into their own tool to verify.

![A full case / investigation view](assets/client/04-case-detail.png)

A case shows:

- **Plain-language summary** — what happened, why it matters, and how sure OwlSOC is.
- **Triage verdict** — severity, priority, a transparent score with the exact signals that
  contributed (for example, *"privileged identity involved (+20)"*), and confidence.
- **Investigation** — the chronological timeline, root-cause hypothesis, and MITRE ATT&CK mapping
  (present when AI investigation is enabled for your tenant).
- **Entities, indicators & source IDs** — the affected accounts/hosts/IPs, the indicators, and the
  **source finding IDs** so you can jump straight back into Sentinel or AWS to verify the original
  record.
- **Recommended actions** and **containment actions** — proposed responses, each clearly marked as
  requiring human approval.
- **Feedback** — mark the case a true or false positive. Confirmed false positives teach OwlSOC to
  suppress similar patterns in future triage — transparently, with the suppression shown in the
  score breakdown.

The full analyst report can be viewed and exported (PDF):

![A rendered analyst report](assets/client/05-report.png)

## The human-in-the-loop model

This is the heart of OwlSOC's safety posture. OwlSOC will **recommend** containment — disable a
user, block an IP, isolate a host — but it **never executes any action on your environment without
an explicit human approval**, and only ever through a least-privilege write connector that has been
granted that specific permission for your tenant.

Every containment action a case surfaces is shown as a recommendation marked **"pending approval"**:

> *"Recommendations only. Execution happens via a write connector ONLY after a human approves, and
> only if the tenant has the write grant — the API enforces this regardless of the UI."*

The model, end to end:

1. **Recommend** — OwlSOC proposes allowlisted containment actions from a case's entities. It never
   executes them.
2. **Approve / reject** — a human reviews each action; non-reversible actions require an explicit
   second confirmation.
3. **Execute & undo** — approved actions run through a least-privilege write connector; reversible
   ones can be undone.
4. **Audit** — every recommend / approve / reject / execute / undo is recorded immutably with who,
   what, and when.

Who can approve: OwlSOC's analysts operate the gate as part of the managed service, and your own
**designated approvers** (a senior-analyst role your operator assigns) can approve or reject actions
directly on the case page in the portal. Read-only client users see every recommendation and its
status but cannot decide. Fully autonomous response is **off** and stays off until its accuracy is
independently proven — it is not something that can be silently enabled.

## The AI on/off concept

AI investigation is a capability your OwlSOC operator configures and that **you choose whether to
use**, per tenant, from **Settings**:

![Settings: AI on/off and email notifications](assets/client/09-settings.png)

- **AI on** — every case is investigated and written up by AI: timeline, root-cause hypothesis, and
  ATT&CK mapping, grounded in your own case data.
- **AI off** — you still get full **deterministic** triage, correlation, and severity. Cases simply
  aren't AI-enriched.

Crucially, the toggle controls *whether* AI is used — never *which* provider runs or *where* your
data goes. Those are fixed by your operator as part of your data-residency configuration, and are
never exposed to or changeable from the client side.

## Email notifications (optional)

Completed investigations can be emailed into your existing workflow: a ticket-friendly email to your
**service desk / ITSM intake** and/or a richer one to your **SOC staff**, triggered only at or above
a severity threshold you set, with flood protection (an hourly cap and automatic digesting). Both
channels are **off by default** — nothing is emailed until you turn one on in Settings — and sending
externally requires your tenant's residency policy to permit it.

## How your data is handled

- **Tenant isolation** — your data is strictly isolated from every other client at the database
  level (row-level security), not just in the application. One tenant's data can never be returned
  to another.
- **Least privilege** — connectors are read-only; write/response access is separate, per-action, and
  default-deny.
- **Residency** — where your data may go (for example, whether AI analysis or outbound email is
  permitted to leave to a third party) is governed per tenant and is default-deny.
- **Secrets** — connector credentials are encrypted at rest and never shown to clients or written to
  logs.
- **Audit** — every connector call, AI action, and recommended/executed response is recorded
  immutably.

## Where to go next

- New to OwlSOC? Start with the **[Client Onboarding guide](onboarding.md)**.
- Already onboarded? See the **[Client User Guide](user-guide.md)** for day-to-day tasks.
