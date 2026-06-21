# Getting started with OwlSOC

*A step-by-step onboarding guide for the security or IT lead bringing OwlSOC into their organisation.*

This guide walks you through what OwlSOC needs, what we set up versus what you do, how your team
signs in, the settings you'll want to review, and what to expect in your first hours and days.

At launch, onboarding is a short collaboration: **you grant read-only access to the tools you want
covered, OwlSOC's team stands up your tenant and connects those sources, and then your team signs in
and reviews a couple of settings.** Self-serve connector setup is on the roadmap; today the
connection step is operator-assisted so it's done correctly and with least privilege.

## Contents

- [Before you start: what you'll need](#before-you-start-what-youll-need)
- [Step 1 — Connect your tools (read-only)](#step-1--connect-your-tools-read-only)
- [Step 2 — Sign in (SSO / MFA)](#step-2--sign-in-sso--mfa)
- [Step 3 — Review your settings](#step-3--review-your-settings)
- [Step 4 — What to expect in the first hours and days](#step-4--what-to-expect-in-the-first-hours-and-days)
- [Who does what (at a glance)](#who-does-what-at-a-glance)
- [Getting help](#getting-help)

## Before you start: what you'll need

- **The tools you want OwlSOC to cover.** At launch: **Azure Sentinel** (and Microsoft Defender),
  **AWS Security Hub** (including GuardDuty), and optionally **Microsoft Defender for Endpoint** for
  attack-surface/posture data.
- **The ability to grant read-only access** in those tools (an admin who can create an app
  registration / a cross-account role). OwlSOC asks for the **minimum read scopes only** — for
  example, Log Analytics / Microsoft Sentinel Reader for Sentinel, or the AWS-managed
  `AWSSecurityHubReadOnlyAccess` policy assumed via a role that trusts OwlSOC's principal (gated by
  an external ID).
- **The email domain your team signs in with**, and your identity provider if you use SSO (Microsoft
  Entra, Google, or SAML/OIDC).
- **The intake addresses** you want findings emailed to, if you plan to use email notifications (a
  service-desk/ITSM address and/or your SOC distribution list).

You do **not** need to install an agent, open inbound firewall ports, or give OwlSOC any write
access to your environment. The connection is outbound, read-only, and on-demand.

## Step 1 — Connect your tools (read-only)

**What you do:** create a least-privilege, read-only credential in each tool you want covered, and
share it securely with OwlSOC's onboarding team. Typical examples:

- **Azure Sentinel / Defender** — an Entra app registration granted Log Analytics Reader / Microsoft
  Sentinel Reader (read-only).
- **AWS Security Hub** — a role that trusts OwlSOC's AWS principal (protected by an external ID) and
  grants `AWSSecurityHubReadOnlyAccess`. OwlSOC assumes that role per fetch.

**What OwlSOC does:** stands up your isolated tenant and securely stores those credentials —
**encrypted at rest, never shown back to anyone, never written to logs.** Each tenant's ingestion
uses only its own credentials, so a connector only ever reaches your environment and region
(residency-respecting).

> **Why read-only?** OwlSOC's job is to triage and investigate. It never needs to change your
> environment to do that. Any future ability to *act* (containment) is a separate, explicitly-granted
> permission that only runs behind a human-approval gate — see the [overview](overview.md#the-human-in-the-loop-model).

Once a source is connected, its health is visible on your **Sources** page and summarised on your
Overview, so you can confirm OwlSOC is connected and pulling data.

![Connected sources / connector health](assets/client/08-sources.png)

## Step 2 — Sign in (SSO / MFA)

OwlSOC sign-in is **email + password + multi-factor authentication**, built on Supabase Auth (OwlSOC
does not roll its own authentication). If your organisation uses single sign-on, OwlSOC routes your
domain to your identity provider (Microsoft Entra, Google, or SAML/OIDC), and your IdP's MFA
satisfies the MFA requirement.

![The OwlSOC sign-in screen](assets/client/01-login.png)

**What you do:** give OwlSOC the list of users (name, email, role) and the email domain your team
signs in with (plus your SSO details if you use it). Your users then sign in at your OwlSOC URL.

**What OwlSOC does:** creates each account and provisions it with the right role:

- **Client** — your security/IT staff. Scoped to your tenant only; views cases, reports, timelines,
  evidence, and settings (read-only on response decisions).
- **Client approver** — a senior client user who can additionally **approve or reject containment
  actions** directly on the case page (with an explicit second confirmation for non-reversible
  actions). OwlSOC's analysts also operate the approval gate as part of the managed service.

First sign-in and account recovery:

- Accounts are created for you during onboarding — there is **no public self-registration**. Your
  users receive their sign-in details from your operator and set up MFA on first sign-in (SSO users
  authenticate via your IdP from the start).
- Forgot a password? The sign-in screen has **Forgot password** (a reset link by email). SSO users
  reset through your identity provider instead.
- Can't sign in at all, or an expected account doesn't exist? Contact your OwlSOC operator — account
  creation and role changes are operator-managed.

> Connector credentials are **never** entered on the sign-in screen or anywhere in the client portal.
> They are configured once, securely, during Step 1.

## Step 3 — Review your settings

Open **Settings** to set two things for your tenant.

![Settings: AI investigation and email notifications](assets/client/09-settings.png)

### AI-powered investigation (on/off)

Choose whether AI investigation runs for your cases:

- **On** — every case is investigated and written up by AI (timeline, root-cause hypothesis, MITRE
  ATT&CK mapping), grounded in your own case data.
- **Off** — you still get full deterministic triage, correlation, and severity; cases just aren't
  AI-enriched.

The toggle only controls *whether* AI is used. *Which* AI provider runs and *where* your data is
allowed to go are fixed by your operator as part of your data-residency configuration, and are never
changeable from the client side. If AI hasn't been configured for your tenant yet, the toggle tells
you so — ask your operator to enable the capability.

### Email notifications (service desk + SOC staff)

Have qualifying findings emailed into your existing workflow. You can configure:

- a **Service desk** address — a concise, ticket-friendly email (severity in the subject line) that
  threads cleanly into your ITSM queue;
- one or more **SOC / security staff** addresses — a richer email with the timeline, evidence, and
  ATT&CK mapping;
- a **severity threshold** — only cases at or above it trigger an email (so you aren't flooded);
- **flood controls** — a per-hour cap and a digest threshold, so a noisy night collapses into a
  single digest rather than hundreds of emails.

Both channels are **off by default** — nothing is emailed until you turn a channel on and add a
recipient. Emails contain only your tenant's case data and a link back into OwlSOC for the full
detail; they never include secrets.

> **Residency note.** Sending email to an external relay is treated as data egress and is
> **default-deny**. If your tenant is residency-restricted, the Settings page will show *"external
> egress blocked"* and your operator must grant outbound email before delivery happens. Until then,
> nothing leaves — findings are still available in the portal.

## Step 4 — What to expect in the first hours and days

- **Immediately** — once a source is connected, OwlSOC begins ingesting alerts. New alerts are
  triaged, correlated into cases, and reported. You'll see cases appear on your Overview and Cases
  pages with severity, priority, and status.
- **Baselining (first hours to days)** — OwlSOC builds a per-entity behavioural baseline (normal
  countries, ASNs, sign-in hours, services) so that "unusual" can be judged against *your*
  environment, not a generic assumption. Early on, expect triage to lean cautious; it sharpens as the
  baseline fills in.
- **First investigations** — high-priority cases get the fuller treatment (and the AI investigation,
  if you've enabled it). Lower-priority cases always get the deterministic report.
- **Feedback improves it** — confirming cases as true or false positives feeds back into triage, so
  recurring false positives are suppressed transparently over time.

Throughout, the **human-in-the-loop rule** holds: OwlSOC recommends containment, but nothing is
executed on your environment without a human approval.

**If no cases appear** after a source is connected: check the **Sources** page first — if the
connector shows healthy and a recent ingest, there may simply be no new alerts in your tool yet
(OwlSOC creates cases from the alerts your tools raise; quiet tools mean a quiet console). If the
connector shows unhealthy or never-ingested, contact your operator.

**If email notifications aren't arriving**: confirm a channel is switched on with a recipient saved,
your severity threshold isn't filtering everything out, and the Settings page doesn't show
*"external egress blocked"* (if it does, your operator needs to grant outbound email under your
residency policy — until then, findings remain in the portal).

## Who does what (at a glance)

| Task | You (client) | OwlSOC (operator) |
| --- | --- | --- |
| Create read-only credentials in your tools | ✅ | |
| Stand up your tenant + store credentials (encrypted) | | ✅ |
| Connect the sources | | ✅ (operator-assisted at launch) |
| Provide your sign-in domain / SSO details | ✅ | |
| Provision users + roles | | ✅ |
| Sign in and use the portal | ✅ | |
| Turn AI investigation on/off | ✅ | (configures the provider + residency) |
| Set email recipients + threshold | ✅ | (grants external-email residency) |
| Approve/reject containment actions | ✅ (your designated approvers) | ✅ (managed-service gate) |

## Getting help

Contact your OwlSOC onboarding/operations team through your agreed support channel. For day-to-day
use once you're set up, see the **[Client User Guide](user-guide.md)**. For the big picture, see
**[How OwlSOC works](overview.md)**.
