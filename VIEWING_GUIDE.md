# VIEWING_GUIDE.md — open OwlSOC in your browser and click through it

This is a plain-language tour for the founder. It assumes nothing — just that you have the repo
checked out. In ~2 minutes you'll be logged into OwlSOC looking at real (synthetic) security cases.

> Everything here runs **locally** with **no real client data** and **no API key**. The cases you
> see were produced by OwlSOC's deterministic engine from the 30-case evaluation set, split across
> two pretend companies. The AI-narrative tier is a separate paid run — see `LLM_EVAL_REPORT.md`.

## Prerequisites (one-time)

- **Python 3.12** with the project's dev tools installed: `uv pip install -e ".[dev]"`
- **Node 18+** with the portal's packages installed: `cd portal && npm install` (then `cd ..`)

(Postgres is NOT a prerequisite — the demo starts its own throwaway database automatically.)

## Start it (one command)

From the repo root:

```bash
make demo
```

(or, equivalently: `uv run python -m scripts.run_local`)

It will: start a temporary database, create the API, seed the demo cases, and start the portal.
After ~20–30 seconds it prints a banner like this:

```
==============================================================================
  OwlSOC is running locally
==============================================================================
  Portal:  http://127.0.0.1:3000
  API:     http://127.0.0.1:8000   (health: /health, docs: /docs)

  Seeded demo data (deterministic tier — no API key used):
    - acme-corp: 15 cases
    - globex: 15 cases

  Sign in at the portal with EMAIL + PASSWORD (+ MFA code where required).
  DEMO sign-in (offline; production uses Supabase Auth):
    password for all demo accounts: owlsoc-demo
    MFA code (simulated):           424242

  OPERATOR ............ operator@owlsoc.demo   (MFA required)
  CLIENT .............. analyst@acme.demo
  CLIENT APPROVER ..... approver@acme.demo    (MFA required)
==============================================================================
```

**Open http://127.0.0.1:3000** in your browser. To stop everything later, press **Ctrl-C** in the
terminal.

## Logging in (real email + password + MFA)

OwlSOC's sign-in is a normal **email + password** form, then a **6-digit MFA code** for accounts that
require it — there is no token to paste, and no place to enter a connector key. In production this is
**Supabase Auth**; for the offline demo it runs against seeded demo accounts with a fixed,
documented password and a simulated MFA code:

| Email | Password | MFA code | You become | What you can do |
| --- | --- | --- | --- | --- |
| `operator@owlsoc.demo` | `owlsoc-demo` | `424242` | Internal SOC operator | All tenants, switch between them, provider toggle, approvals |
| `analyst@acme.demo` | `owlsoc-demo` | — (no MFA) | Acme security analyst | Only Acme's cases/reports — read-only |
| `approver@acme.demo` | `owlsoc-demo` | `424242` | Senior Acme analyst | Read-only **plus** approve/reject containment actions |

Enter the email + password and click **Sign in**; if prompted, enter the MFA code and **Verify**. To
switch roles, click **Sign out** (top right) and sign in as a different account.

> The demo password/MFA code are NOT secrets — they only unlock the seeded demo identities and only
> when the API runs in `AUTH_DEMO_MODE` (which `make demo` sets). Production never enables it.

## The click tour

### As the CLIENT (start here — it's the customer's-eye view)

Sign in as **analyst@acme.demo** (password `owlsoc-demo`, no MFA). You land on the **Overview** —
the command centre.

1. **Overview** (the landing page) — your security posture at a glance, built entirely from data
   OwlSOC already produces:
   - **Priority tiles** (P1–P4) — counts of open cases by priority; click one to jump to that
     filtered list.
   - **New cases — last 14 days** — a small trend bar chart.
   - **Status mix** — how this tenant's cases are distributed across statuses.
   - **Source health** — a quick green/amber/red read on each connector (full detail under
     **Sources**).
   - **Recommendations** — light, honest nudges derived **only** from connector health (e.g. "a
     source is degraded" / "no recorded ingest yet"). It deliberately does **not** invent
     asset/exposure advice — that needs data we don't ingest yet (Stage 2).
   - **Needs attention** — the open P1/P2 cases to look at first.
2. **Cases** (top nav) — the daily driver. Each row is a correlated security case with a coloured
   **priority** (P1–P4) and **severity** badge, its **status**, how many alerts it correlated, and
   its age. Use the **filters** (status / priority / severity) at the top and click **Apply**.
   Cases flagged **DEGRADED** were produced without AI enrichment (expected here — this is the
   deterministic demo).
3. **Open a case** (click its title). This is the centrepiece. At the very top is the new
   **In plain language** card — *what happened / why it matters / how sure we are* — written for a
   busy reader and **honest about uncertainty**: on a deterministic case it says the verdict
   "awaits analyst confirmation" rather than inventing a confidence number. Below it, the full
   technical view:
   - **Triage verdict** — severity/priority, the confidence, and the **triage signals** that fired
     (including any *baseline deviation* — e.g. "country BR never seen"). This is the explainable,
     no-black-box scoring.
   - **Investigation** — in this deterministic demo it says "No automated investigation was
     attached." That's honest: the agentic investigation + AI narrative is the **paid LLM tier**.
     The structure (timeline, root cause, ATT&CK, evidence) is what gets filled there.
   - **Entities, indicators & source IDs** — the raw IOCs and, crucially, the **source finding
     IDs** an analyst uses to pivot straight back into their own Sentinel/AWS console.
   - **Asset exposure context** (Stage 2) — if the case touches a known device, an inline panel
     shows whether it's **internet-facing**, *with the source and freshness* ("per Defender EASM ·
     observed 2h ago") and a link to the asset. On the demo, open a case that involves
     **fs-payroll-01** (an internet-facing payroll file server) to see this.
   - **Containment actions · action trail** — what OwlSOC suggests (e.g. "isolate host"), each with
     its **trail** (who decided, when it executed, whether it was undone). As a plain client these
     are read-only.
4. **View the report** (the "View analyst report →" link on a case, or the case's report). This is
   the analyst-grade writeup: executive + technical summary, severity/priority, timeline, MITRE
   ATT&CK, evidence with pivot IDs. Click **Download PDF** to get the client-ready document.
5. **Sources** (top nav) — the telemetry view: each connector (Sentinel / AWS) with a
   green/amber/red **status**, its **mode** (replay/live), whether it's configured, and its **last
   successful pull**; plus overall **pipeline activity** (cases produced, alerts ingested, a 14-day
   new-case trend). It is about *data flow and connector health*; the **estate** lives under Assets.
6. **Assets** (top nav · Stage 2) — the **attack surface**: the devices/servers OwlSOC learned from
   Microsoft Defender, and which are **internet-facing**. The headline rule here is honesty — every
   exposure claim shows its **source + freshness** ("Internet-facing — per Defender EASM, observed
   2h ago"), **newly-exposed** assets are highlighted, and where there's no posture data the status
   is shown as **Exposure unknown**, never a guessed "safe". Open an asset to see its exposure
   history, the cases that touch it, and its Defender **pivot ID**. (If a tenant lacks the EASM
   feed, the page says so plainly and shows inventory with unknown exposure.)
7. **Posture** (top nav · Stage 3) — **evidence-grounded recommendations**: what OwlSOC thinks you
   should *do* to reduce risk, derived **only** from your own data. The whole point is that this is
   not a generic checklist — every item **cites the finding** behind it (the cases/assets/counts,
   with pivot IDs and deep links), explains **why it matters**, suggests a concrete action, and
   shows its **transparent risk ranking** and **freshness**. On the demo you'll see *"Reduce
   exposure of internet-facing ws-finance-12"* citing the asset **and** the case that touches it.
   You can **Acknowledge** or **Mark resolved** (the one lifecycle action S3 grants — it executes
   nothing). When there isn't enough signal, the page says so honestly rather than padding. It's
   framed as **advice your team should evaluate, not a guarantee.**
8. **Response** (top nav) — how containment is handled. The top panel explains the **human-gated**
   model that is live today (recommend → approve/reject → execute/undo → audit). Below it,
   **Autonomous response (preview)** shows where the product is heading — a mode selector
   (Manual / Auto-contain / Scheduled) and the safety rails — rendered **disabled and clearly
   marked "Coming soon."** Nothing on that panel is wired; autonomy activates only after Phase 9
   validation.

### As the CLIENT APPROVER (the first "doing something" view)

Sign out, sign in as **approver@acme.demo** (MFA code `424242`), open a **P1 or P2 case** (those carry
recommended containment actions). Under **Containment actions** you'll now see **Approve / Reject**
buttons.

- **Reversible** actions (isolate host, revoke session, block IP) are labelled as such; the one
  **non-reversible** action (quarantine file) requires you to tick an explicit confirmation box
  first — OwlSOC will not let you one-click a destructive action.
- Click **Approve** on a reversible action. Because this is a demo tenant with write scope granted,
  it will **execute (simulated)** — no real machine is touched (the whole demo is in replay mode) —
  and the action's status flips to **done**. That's the full Phase 8 human-approval gate working.

> The safety rule you're seeing: OwlSOC only ever *recommends*; nothing executes until a **human**
> approves, and the AI can never approve its own recommendation.

### As the OPERATOR (our internal, cross-tenant view)

Sign out, sign in as **operator@owlsoc.demo** (MFA code `424242`). You now have a **Tenants** link in the top nav.

1. **Overview — all tenants** — as the operator you land on a cross-tenant command centre: a card
   per company (Acme, Globex) with its case total and P1/P2 counts. There is **no implicit
   "all-tenants" data blob** — you pick a tenant to drill in, exactly like the API requires. Click a
   card to open that tenant's full cockpit (Overview → Cases → Sources → Response all scope to it).
2. **Tenants** — both demo companies, each with its **data destination** and a **provider
   dropdown** — the **per-tenant AI provider toggle**. Change Acme from `none` to `claude` (or
   `azure_openai`, `security_copilot`, `self_hosted`) and click **Save**. The page reloads and the
   **data destination** column updates to match — that's the residency binding: choosing a
   Microsoft-only provider pins the tenant's data to Microsoft, etc. (Changing it is audited; it
   does not trigger any external call in the demo.)
3. **Response (with a tenant selected)** — operators additionally see the tenant's **real autonomy
   posture, read-only**: the master switch (**OFF** by default), the confidence floor, the rate
   limit, the critical-asset list, and a per-action table of pre-authorisations. These come straight
   from the API; nothing on the page edits them, and the disabled "Coming soon" autonomy preview
   sits below exactly as the client sees it.
4. Everything the client sees, you see too — plus you can approve/reject (and **undo**) actions on
   any tenant.

## What "good" looks like as you click

- The **Overview** loads with priority tiles, a 14-day trend, status mix, source health and a
  needs-attention list — all populated, no blank panels.
- The cases list loads instantly with ~15 cases per tenant, varied priorities and severities.
- Opening a case shows the **In plain language** card first, then never a blank or error screen; the
  triage signals explain *why* it scored the way it did.
- **Sources** shows each connector's status + last pull and the pipeline activity chart; **Response**
  shows the human-gated model live and the autonomy panel visibly **disabled / "Coming soon."**
- **Assets** lists the estate with internet-facing status, and every exposure badge carries a source
  + freshness on hover; newly-exposed assets are flagged and `fs-payroll-01` / `vpn.acme.example`
  show as internet-facing per Defender EASM, while unmonitored-exposure assets read **Exposure
  unknown**.
- **Posture** shows at least one recommendation that *cites real evidence* — e.g. the exposed
  `ws-finance-12` plus the case touching it, with deep links and pivot IDs — and lets you
  acknowledge/resolve it; an empty tenant honestly shows "no recommendations" rather than padding.
- Reports render and the PDF downloads cleanly.
- The client genuinely cannot see the other tenant's data (try it — there's no control that
  exposes it, and the server would refuse anyway).
- The provider toggle changes the displayed provider + data destination on save.

## Stage-1 honesty: what's real, and the API gaps behind it

The cockpit is deliberately built **only** from data the Phase 6 API already returns (no direct DB,
no business logic in the portal, no fabricated posture data). A few things you might expect are
intentionally **not** shown yet, because the backend doesn't expose them — we list them rather than
invent them:

- ~~No asset inventory / internet-exposure view.~~ **Added in Stage 2.** OwlSOC now ingests +
  maintains a per-tenant asset inventory and internet-facing exposure from Microsoft Defender
  (`/v1/assets`), shown under **Assets** with source + freshness on every exposure claim. Live
  Defender ingestion is documented (`connectors/microsoft_defender/README.md`) but runs in replay
  for the demo; a tenant without the EASM licence degrades to "exposure not available", not a guess.
- **No per-source case volume.** Case *summaries* don't carry their source, so the Sources view
  can't break "cases per connector" down cleanly; it shows connector health + overall pipeline
  activity instead. *API gap:* add `source` to the case-summary (or a per-source aggregate
  endpoint).
- **No server-side time-series.** Trends (new cases/day) are bucketed client-side from the most
  recent 200 cases, and the UI says so when a tenant exceeds that. *API gap:* a per-day aggregation
  endpoint.
- **No aggregate "actions awaiting approval" endpoint.** Pending actions are listed per case
  (`/v1/cases/{id}/actions`); there's no tenant-wide queue yet. *API gap:* a cross-case pending
  actions list.
- **Autonomy posture is operator-only.** `/v1/tenants/{id}/autonomy` requires an operator token, so
  a **client** sees the capability *preview* but not their own grants/critical-assets. *API gap:* a
  client-readable, read-only autonomy summary.
- **No client-readable audit feed.** The action *trail* shown on a case comes from the action record
  itself; the full `/v1/audit` log is operator-only. *API gap:* a tenant-scoped, read-only audit
  view for clients.

None of these are worked around in the portal — every screen renders what the API actually has, and
flags the gap in-place. Autonomous response stays a **disabled preview**: Stage 1 is human-gated
only, and the autonomy UI is wired to nothing.

## Troubleshooting

- **"Portal not started"** in the banner → run `cd portal && npm install`, then `make demo` again.
- **"Incorrect email or password"** → use the demo password `owlsoc-demo`; emails are
  `operator@owlsoc.demo` / `analyst@acme.demo` / `approver@acme.demo`.
- **Asked for a 6-digit code** → operator and approver accounts require MFA; enter `424242`. (The
  client analyst account has no MFA.)
- **A page says "Operator must specify tenant_id"** → you're the operator; go to **Tenants** and
  click a company first.
- **Logged in but bounced straight back to the login screen?** `make demo` runs the portal in
  development mode on purpose, so the session cookie works over plain `http://localhost`. If you
  instead run the portal in *production* mode (`npm run start`), the cookie is marked `Secure` and
  browsers won't send it over plain http — you'd need HTTPS. Stick with `make demo` for local use.
- To reset everything, just Ctrl-C and run `make demo` again — the database is thrown away and
  re-seeded each time.
