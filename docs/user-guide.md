# Using OwlSOC day-to-day

*A task-oriented guide for your security/IT team — how to actually use OwlSOC once you're onboarded.*

Each section answers a "How do I…?" question and shows the screen you'll be on. For the big picture
first, see **[How OwlSOC works](overview.md)**; to get set up, see the
**[Onboarding guide](onboarding.md)**.

## Contents

- [How do I read my dashboard?](#how-do-i-read-my-dashboard)
- [How do I find and prioritise cases?](#how-do-i-find-and-prioritise-cases)
- [How do I read a case?](#how-do-i-read-a-case)
- [How do I pivot back into my own tool?](#how-do-i-pivot-back-into-my-own-tool)
- [How do recommendations and approvals work?](#how-do-recommendations-and-approvals-work)
- [How do I view and export a report?](#how-do-i-view-and-export-a-report)
- [How do I give feedback on a case?](#how-do-i-give-feedback-on-a-case)
- [How do I check my attack surface and posture?](#how-do-i-check-my-attack-surface-and-posture)
- [How do I check my connected sources?](#how-do-i-check-my-connected-sources)
- [How do I manage AI and email notifications?](#how-do-i-manage-ai-and-email-notifications)
- [What do I do when I'm unsure?](#what-do-i-do-when-im-unsure)
- [Common situations](#common-situations)

## How do I read my dashboard?

The **Overview** ("Command centre") is your starting point each day. It shows your security
operations at a glance:

![Command centre overview](assets/client/02-overview.png)

- **P1–P4 case counts** — your open caseload by priority. P1 is the most urgent.
- **New cases (last 14 days)** — recent case volume.
- **Status mix** — how many cases are in each status (for example, *needs confirmation*).
- **Source health** — your connectors and whether they're healthy.
- **Recommendations** — short, transparent notes (for example, a source configured but not yet
  reporting).
- **Needs attention** — a prioritised list of your open P1/P2 cases. Click any title to open it, or
  use **All cases →** to go to the full list.

## How do I find and prioritise cases?

Open **Cases** for the full working list. Each row shows **priority**, **severity**, **status**,
title, the number of correlated alerts, and age. Use the filters at the top to narrow by status,
priority, and severity, then click **Apply**.

![Case list with filters](assets/client/03-cases.png)

**How to prioritise:** work top-down by priority (P1 → P4). Priority blends severity with
blast-radius signals, so a P1 is both serious and likely to have reach. A status of
*needs confirmation* means OwlSOC has triaged the case and is waiting for a human verdict — open it,
review the evidence, and record your judgement with the **Mark true positive / Mark false positive**
buttons (that's the confirmation it's waiting for).

## How do I read a case?

Click a case to open it. Everything is structured so you can understand it quickly and verify it
yourself.

![A full case / investigation view](assets/client/04-case-detail.png)

Read it top to bottom:

1. **Plain-language summary** — *what happened*, *why it matters*, and *how sure we are*. Start here.
2. **Triage verdict** — severity, priority, a **score with its exact breakdown** (the signals that
   raised it, e.g. *"source severity is high (+50)"*, *"a privileged identity is involved (+20)"*),
   and confidence. The score is fully explainable — no black box.
3. **Investigation** — when AI investigation is enabled for your tenant, this is the chronological
   timeline, root-cause hypothesis, and MITRE ATT&CK mapping, grounded in evidence from your data.
   (With AI off, cases show the deterministic verdict and report without an AI investigation.)
4. **Entities, indicators & source IDs** — the accounts, hosts, and IPs involved, the indicators
   (IOCs), and the **source finding IDs** for pivoting (see next section).
5. **Recommended actions** and **containment actions** — proposed responses, each marked as
   requiring human approval.

The badges under the title (priority, severity, status, and a confidence indicator such as
*"uncertain — needs review"*) tell you at a glance how confident OwlSOC is.

## How do I pivot back into my own tool?

Every case preserves the **source finding IDs** from the tool the alert came from — shown under
**Entities, indicators & source IDs** as *source findings (pivot)*, for example
`azure_sentinel SA-TP03a`. Use those IDs to jump straight into your own Sentinel or AWS console and
look at the original record, so you can verify OwlSOC's analysis against the raw data. OwlSOC keeps
this pivot data through every stage precisely so you're never working from a summary you can't check.

## How do recommendations and approvals work?

OwlSOC **recommends** containment actions (for example, *revoke session* for a user, *block IP* for
an address) but **never executes anything on your environment without a human approval.** On a case,
each containment action is shown as a recommendation marked **"pending approval"**, with whether it
is reversible:

> *"Recommendations only. Execution happens via a write connector ONLY after a human approves, and
> only if the tenant has the write grant — the API enforces this regardless of the UI."*

The flow is **Recommend → Approve/reject → Execute & undo → Audit**. Non-reversible actions need an
explicit second confirmation, and reversible actions can be undone. Every step is recorded immutably.

**Who decides depends on your role.** If you're a **designated approver** (a role your operator
assigns to senior analysts), the case page shows **Approve** and **Reject** buttons on each pending
action — non-reversible actions add a confirmation checkbox you must tick first. If you're a
read-only client user, you see each action and its status (*pending approval*, done, etc.) but no
buttons — OwlSOC's analysts and your approvers operate the gate. Either way, the guarantee holds:
nothing happens to your environment without a person deciding, and if you believe an action should
(or should not) be taken, raise it through your support channel.

## How do I view and export a report?

From a case, click **View analyst report →** to open the full report — the analyst-grade write-up
with summary, severity, evidence, timeline, ATT&CK mapping, and recommended actions.

![A rendered analyst report](assets/client/05-report.png)

The report is generated from the case's structured data (so it always reflects the facts). Use the
**Download PDF** control on the report page to export it for sharing or record-keeping.

## How do I give feedback on a case?

At the bottom of a case, use **Mark true positive** or **Mark false positive** to record your
verdict. This does two things: it captures the ground truth for that case, and it feeds back into
triage — confirmed false positives are suppressed in future, shown transparently in the score
breakdown. Giving feedback is the single most effective way to make OwlSOC sharper for your
environment over time.

## How do I check my attack surface and posture?

**Attack surface** (the *"Assets & attack surface"* page) lists your asset inventory with
internet-facing status, "newly exposed" flags, and the source of each exposure value — plus pivot
IDs back to Microsoft Defender. Where posture data isn't available for an asset, OwlSOC says so
honestly (*"exposure unknown"*) rather than guessing.

![Attack surface / asset inventory](assets/client/06-attack-surface.png)

**Posture** is the companion view: **posture recommendations** — prioritised, evidence-grounded
hardening suggestions derived from your own cases and assets. Each recommendation carries a
transparent risk ranking, the evidence behind it (the cases/assets it's based on, with pivot IDs), a
suggested action, and **Acknowledge** / **Mark resolved** buttons. These are **advisory only** —
nothing here is executed; they give context to cases (for example, an exposed internet-facing asset
with active alerts is the most likely place an intrusion starts).

![Posture recommendations](assets/client/07-posture.png)

## How do I check my connected sources?

**Sources** shows each connected tool and its health, so you can confirm OwlSOC is connected and
ingesting. Connector health is also summarised on your Overview.

![Sources / connector health](assets/client/08-sources.png)

## How do I manage AI and email notifications?

Open **Settings**.

![Settings: AI on/off and email notifications](assets/client/09-settings.png)

- **AI-powered investigation** — toggle whether AI investigates and writes up your cases. Off still
  gives you full deterministic triage, correlation, and severity. (The toggle controls *whether* AI
  runs — never which provider or where data goes; those are fixed by your operator.)
- **Email notifications** — turn on the **Service desk** and/or **SOC / security staff** channels,
  set the **severity threshold** that triggers an email, and the **flood controls** (max per hour and
  digest threshold). Add at least one recipient per channel you enable, then **Save email settings**.
  Channels are off by default. If the page shows *"external egress blocked"*, your tenant's residency
  doesn't permit outbound email yet — ask your operator to grant it; until then nothing is sent and
  findings remain available in the portal.

## What do I do when I'm unsure?

- **Read the "Plain-language summary" first**, then the **score breakdown** — it tells you exactly why OwlSOC
  rated the case as it did.
- **Verify against your own tool** using the source finding IDs.
- **Mark true/false positive** to record your judgement and improve future triage.
- **For any response action**, remember the guarantee: nothing is contained without a human
  approval. If you're unsure whether to act, you don't have to rush — the case, its evidence, and its
  recommendations stay in OwlSOC, and OwlSOC won't act on your environment on its own.
- **When in doubt, escalate** through your support channel.

## Common situations

- **Your session expired** — you're returned to the sign-in screen with a "session expired" notice;
  just sign in again (nothing is lost).
- **Signing out** — use **Sign out** in the top-right of any page.
- **No cases are showing** — check **Sources** first: if your connectors are healthy with a recent
  ingest, your tools simply haven't raised new alerts (a quiet console is a good day); if a source
  shows unhealthy, contact your operator.
- **An email notification didn't arrive** — in **Settings**, confirm the channel is on with a saved
  recipient, your severity threshold isn't filtering it out, and the residency status doesn't read
  *"external egress blocked"* (operator-granted). The finding is always in the portal regardless.
- **A posture recommendation is done or not relevant** — use **Mark resolved** when you've made the
  change, or **Acknowledge** to record you've seen it while it stays open.
