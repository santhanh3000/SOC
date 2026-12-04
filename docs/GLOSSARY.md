# OwlSOC glossary — canonical terminology

The single source of truth for the words OwlSOC uses in its interface, reports, and emails. One
term per concept, used consistently so the product reads as one coherent, professional whole. When
writing any user-facing copy, use the **canonical** term and avoid the listed alternatives.

## Audience convention

- **Client** — the customer organisation and its own security/IT staff. Client-facing copy is
  technical but jargon-light: say *"your organisation"* / *"your data"*, never *"tenant"*.
- **Operator** — us, running the managed service (cross-tenant). Operator-facing copy may use the
  technical term *"tenant"* for the isolated data boundary.
- **Voice everywhere** — professional, precise, calm, analyst-grade. No consumer microcopy
  ("Oops", "Awesome"), no hype, no unverifiable claims. Severity is always **colour + glyph +
  label**, never colour alone.

## Core vocabulary

| Concept | Canonical term | Definition | Avoid |
| --- | --- | --- | --- |
| The unit of work | **case** | A correlated, triaged group of related alerts, with a verdict, investigation, report, and recommended actions. The primary object a client works with. | "incident" (as the unit name), "finding" (means something else — see below), "ticket" |
| An ingested detection | **alert** | A single detection pulled read-only from a connected tool. Multiple correlated alerts form one case. | "event" (when a detection is meant) |
| The client's own detection ID | **source finding** (or **source finding ID**) | The finding/alert identifier in the client's *own* tool (Azure Sentinel, AWS Security Hub, GuardDuty), preserved so an analyst can pivot straight back. "Finding" is **reserved** for this. | using "finding" for one of our cases |
| The triage result | **triage verdict** | The classification of a case — true/false positive or uncertain — with severity, priority, a transparent score (each signal and its weight), and a calibrated confidence (AI tier). | "result", "judgement" (in UI copy) |
| The evidence stage | **investigation** | The evidence-gathering stage: chronological timeline, root-cause hypothesis, and MITRE ATT&CK mapping. | "analysis" (when the stage is meant) |
| The write-up | **report** | The analyst-grade write-up: executive summary, technical summary, evidence, timeline, ATT&CK, recommended actions. Report heading: *"OwlSOC — Security Incident Report"*. | "summary" (for the whole report) |
| The verdict digest on the case page | **plain-language summary** | The card at the top of a case that states *what happened*, *why it matters*, and *how sure we are*, for any reader. Keeps clear explanation as a feature — described professionally. | **"in plain language"**, "plain English", "simple English" |
| Advisory next steps | **recommended action** / **recommendation** | Advisory steps in the report (display only). | "suggestion" |
| A response step | **containment action** | A response step (e.g. `revoke_session`, `block_ip`, `isolate_host`). Recommend-only; executes **only** after explicit human approval. | "remediation" (when the gated action is meant) |
| The human-in-the-loop control | **approval** / **human-approval gate** | The gate every containment action passes before it can run. Default deny. | "sign-off" |
| Our read-only integration | **connector** | The read-only integration that pulls alerts + telemetry from a client tool. Its status is *"connector health"*. | "integration", "agent" (we deploy no agents) |
| The client's tool | **source** | The client's own tool that a connector reads from (Azure Sentinel, AWS Security Hub…). The client-facing nav is *"Sources"*. | "provider" (in client copy) |
| Rank of urgency | **severity** | `informational` / `low` / `medium` / `high` / `critical`. Always colour + glyph + label. | inventing new severity words |
| Investigation order | **priority** | `P1`–`P4`. | "urgency" as a synonym |
| Case lifecycle state | **status** | The case's lifecycle state (e.g. *needs confirmation*), rendered with underscores spaced out. | — |
| The isolated data boundary | **tenant** (operator) / **your organisation** (client) | One client's isolated, RLS-enforced data boundary. Technical term for operators/engineering; client copy says *"your organisation"*. | "environment", "workspace", "account" |
| Us, internal | **operator** | The internal role that runs the managed service across tenants and operates the approval gate at launch. | "admin" (in client-facing copy) |
| The future auto-response | **autonomous response** | The preview, **off-by-default**, human-gated future capability. Today every action is human-approved. | implying it is live |

## Product & brand

- The product name is **OwlSOC** everywhere user-facing (interface, reports, emails, metadata,
  titles). Internal identifiers (`aisoc_*` package/role/cookie names, `DEOWL_LIVE_*` developer env
  vars) are deliberately unchanged — they are not shown to users and carry behaviour.
- Commercial tiers are **Standalone**, **Core**, and **Compliance** (see
  [`COMMERCIAL_TIERS.md`](COMMERCIAL_TIERS.md)); keep feature labels aligned with that document and
  the website.

## Note on "incident"

"Incident" is fine as ordinary security prose ("review the correlated alerts together as one
incident") and in the fixed **Security Incident Report** heading. It is **not** used as the name of
the product's unit of work — that is always a **case**. An error page's *"incident {id}"* refers to
an operational error reference, a separate meaning.
