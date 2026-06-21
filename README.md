# OwlSOC — the AI SOC engine

The AI analyst layer that sits on top of a client's existing SIEM/cloud security tools:
it ingests alerts, normalizes them to one canonical schema, and (in later phases) triages,
investigates, and reports on them. See [CLAUDE.md](CLAUDE.md) for the full product spec,
architecture, security posture, and phase roadmap.

**Current status:** Phase 8 — the roadmap is complete. The platform can now **act**, but only
behind a hard human-approval gate: it *recommends* allowlisted containment actions, an authorised
**human** approves (the AI can never approve, and untrusted content can never trigger or approve an
action), and only then does an **opt-in, least-privilege, default-deny** write connector execute —
with a global **kill-switch**, idempotency, and full audit. The client portal gains its first
mutating surface (approve/reject). Additional judgement providers (**Azure OpenAI / Security
Copilot / self-hosted**) slot behind the Phase 2b seam, each bound to its tenant's data-residency.
A per-tenant **feedback loop** folds the IT team's verdicts back into deterministic scoring and
baselines (no cross-tenant learning). Earlier phases: ingest → canonical `Alert`; deterministic
triage; resilient Claude enrichment; behavioural baselining; bounded agentic investigation;
structured reports (MD/HTML/PDF); a secured multi-tenant `/v1` API; and a read-only Next.js portal.
Everything runs on fixtures/mocks with no network and no API key — **no test ever performs a real
action against a real environment.**

## Setup

The toolchain is [uv](https://docs.astral.sh/uv/) (Python 3.12).

```bash
uv venv --python 3.12
uv pip install -e ".[dev]"
uv run pytest -q          # lint/format: uv run ruff check . && uv run black --check .
```

The test suite needs no real credentials and no docker: DB-backed tests spin up an ephemeral
Postgres via `pgserver` (or use `TEST_DATABASE_URL` if you set it), and the Sentinel connector
reads canned fixtures in replay mode. Tests that need a database skip cleanly if one can't be
provisioned.

## Replay mode (no external calls)

Set `REPLAY_MODE=true` (see [.env.example](.env.example)). Connectors then read raw payloads
from `fixtures/<source>/` instead of calling any vendor API, so the whole pipeline runs offline.

Run an ingest on the canned Sentinel data (requires a `DATABASE_URL` to persist into):

```bash
export REPLAY_MODE=true
export DATABASE_URL=postgresql://USER:PASS@localhost:5432/aisoc
uv run python -m db.migrate                       # apply migrations
uv run python -m core.pipeline --source sentinel --tenant tenant-demo   # Azure Sentinel
uv run python -m core.pipeline --source aws --tenant tenant-demo        # AWS Security Hub
```

Or trigger it over the authenticated API (operator-only; see "Multi-tenant API" below for tokens):

```bash
export AUTH_JWT_SECRET=$(python -c "import secrets; print(secrets.token_urlsafe(48))")
uv run uvicorn api.main:app --reload
OP=$(uv run python -m api.token --role operator --subject ops)   # mint an operator token
curl -X POST localhost:8000/v1/ingest/sentinel \
  -H "Authorization: Bearer $OP" -H "content-type: application/json" \
  -d '{"tenant_id": "tenant-demo"}'
```

## Adding a Sentinel fixture

Drop a new `*.json` file into `fixtures/sentinel/`. Each file is a single **raw** Sentinel
`SecurityAlert` record (the Log Analytics table shape), *not* a canonical `Alert` — the
normalizer maps it. Useful fields: `SystemAlertId` (required; becomes `source_alert_id`),
`AlertName`, `AlertSeverity`, `Status`, `TimeGenerated`, `Tactics`, `Techniques`, `Entities`
(a list of typed entity objects, or a JSON-encoded string), and optionally
`ExtendedProperties.Query` (preserved as `source_query` so analysts can pivot back into
Sentinel). Keep fixtures **synthetic** — no real client data. The replay connector picks them
up automatically; add an assertion in `tests/test_normalize_sentinel.py` if it exercises new
mapping logic.

## Deterministic triage (no LLM)

After ingest, the triage engine turns raw alerts into prioritised `Case`s with **pure
deterministic code — no LLM, no network, no API key**. This is the standalone rules-based SOC
tier and the permanent fallback the system degrades to if an AI provider is unavailable. Run it
after ingesting some alerts:

```bash
curl -X POST localhost:8000/v1/triage/run \
  -H "Authorization: Bearer $OP" -H "content-type: application/json" \
  -d '{"tenant_id": "tenant-demo"}'
```

How it works:

- **Correlation / dedup** (`core/triage/correlate.py`): identical observations (same source +
  finding type + primary entity + time bucket) collapse; alerts sharing an entity or IOC within a
  configurable time window are grouped into one case (union-find, strictly per tenant).
- **Scoring** (`core/triage/{features,rules,scoring}.py`): each fired rule contributes points and
  records itself in `score_breakdown` — fully explainable, no opaque numbers. The total maps to a
  `severity`, and `priority` (P1–P4) is the severity escalated by blast-radius signals.
- **Output**: a structured `TriageVerdict` with a templated `summary` and
  `recommended_next_steps` (never model-generated). Every case is created as `needs_confirmation`
  and routed to the client's IT team — the machine is never the final word.

**Adding a scoring rule:** append a `Rule(...)` to `RULES` in `core/triage/rules.py` (id,
description, points, a predicate over `CaseFeatures`, optional `next_step`) — no engine-code
changes — and add a test in `tests/test_scoring.py`.

**Adding a triage fixture:** triage runs over whatever alerts are ingested, so add a source
fixture (see above) and the new alert flows through `ingest → correlate → score` automatically.

The AI seam (`core/judgement/`) exists but is **inert**: the default `NullProvider` returns every
case unchanged, so this tier behaves identically with or without it, and no AI SDK is imported.

## Behavioural baselining (deviation as a signal, no LLM)

A deterministic learning engine builds a per-tenant baseline of "normal" from a **read-only
supporting-events feed** (sign-ins, resource access) and scores how abnormal new activity is. It
strengthens the standalone Axis-1 tier — there is no LLM and no network.

**What gets baselined** (per tenant, per entity — accounts/identities): the countries/ASNs and IPs
seen, the hours of day active, and the services touched — stored as compact, inspectable weighted
seen-sets (no opaque ML). Each profile carries a **maturity** from how much has been observed.

**Deviation, not alerts (the important rule).** New activity gets an explainable `deviation_score`
+ `deviation_breakdown` ("country BR never seen", "first activity at 03:00"). That score only
**amplifies the Phase 2a score of a case that already exists** — it appears in the case's
`score_breakdown` as a `baseline_deviation` contribution and **never raises a standalone alert or
case**. Naive "alarm on every anomaly" UEBA destroys trust; deviation is a signal, not a siren.

**Cold-start gating.** Deviation is weighted by baseline maturity, so a brand-new tenant isn't
flagged for everything on day one; confidence rises as the baseline matures, and the breakdown
says so ("baseline immature: low confidence").

**Isolation & privacy.** Baselines are sensitive behavioural data (effectively UEBA):
tenant-isolated by RLS, never learned or read across tenants, access-audited, and we keep extracted
features — not raw bulk telemetry.

**Live supporting-events scopes (minimal, read-only).** Sentinel: a KQL read over the `SigninLogs`
table (the same Log Analytics Reader role; the workspace must collect sign-in logs). AWS: a
CloudTrail feed is a future phase — events run on fixtures in replay today. Learn with
`core.baseline.service.learn_baseline(tenant_id)`; add a fixture under `fixtures/<source>/events/`.

## Optional AI judgement & resilience (Axis 2)

Axis 1 (deterministic triage) always runs and produces a scored `Case`. Axis 2 is an *optional* AI
judgement layer that can confirm/adjust the verdict — but the pipeline depends on it only through
the `JudgementProvider` interface, and every call is wrapped so the SOC never goes down because of
the LLM.

**Per-tenant providers.** Each tenant is configured with a provider — `none` (the deterministic
standalone tier) or `claude`. Unconfigured tenants default to `none` (safe by default). Configure it
via the `tenant_provider_config` table (`db.repository.set_provider_config`); an admin UI is Phase
6/7.

**Data residency.** A provider declares a `data_destination` (`none`, `anthropic_api`). Before any
call, the resolved provider's destination is checked against the tenant's allowed set; a mismatch is
audited and degraded to `none`, so no alert content can leave to a disallowed destination.

**Degraded mode (the uptime story).** Every provider call is bounded by a timeout, retried a few
times with backoff on transient errors, and protected by a circuit breaker that stops calling a
failing provider and auto-recovers. On timeout, exhausted retries, invalid output, or an open
circuit, the case keeps its **deterministic** verdict, is flagged `degraded: true` (visible to the IT
team), and is still scored and queued. An outage **never** drops an alert and **never** defaults to
benign. Every provider outcome, retry, circuit transition, and degradation is audit-logged.

**Injection safety.** Claude calls put the trusted task + output schema in the system prompt and
wrap all alert-derived content in a delimited `<untrusted_alert_data>` block declared to be data,
never instructions; alert content never influences control flow or provider selection.

**Enriched verdict (Claude tenants).** When a provider is configured, `triage_enrich` returns a
calibrated, evidence-grounded verdict: `is_true_positive` (left **null** when honestly uncertain —
never a forced guess), `confidence` + `confidence_rationale`, `blast_radius`, `affected_entities`,
ATT&CK `attack_techniques`, an analyst `summary`, ordered `recommended_next_steps`, and
`evidence_citations`. **Grounding:** every citation / affected entity must reference data actually
in the case (an indicator value, source/finding ID, or entity); ungrounded ones are stripped, and a
confident true/false verdict with *no* grounded evidence is rejected (→ degrades to deterministic).
The deterministic verdict is **kept alongside** the enriched one (`Case.deterministic_triage`) for
later comparison against the IT team's `feedback`.

Tuning enrichment lives entirely in `core/judgement/claude.py`: the system prompt holds the task,
the JSON output schema, and few-shot examples (clear TP / clear FP / ambiguous → `null`) — edit
those to adjust calibration. New triage fixtures flow through enrichment automatically.

## Agentic investigation (read-only, tenant-scoped, bounded)

For a triaged case on an AI-enabled tenant (above a priority threshold), the provider runs a
bounded tool-use loop to gather its own evidence and produce a structured, grounded
`Investigation` — timeline, root-cause + alternative hypotheses, scope/blast radius, MITRE ATT&CK,
and an evidence chain. **Investigate-only: no containment or response actions** (that is a later
phase).

**The toolset** (allowlisted, all read-only): `query_related_events`, `get_entity_context`,
`get_baseline_context` (Phase 3 baselines), and `lookup_threat_intel`. The model proposes a tool
call; **our code** validates the arguments and executes it.

**Containment model (the hard part).** The agent can act, so injection becomes an attempt to steer
the system:

- The `tenant_id` is **always injected from trusted case context — never read from model output or
  alert content**. No tool accepts a tenant argument (any `tenant_id` the model passes is
  stripped), and DB-backed tools run under RLS for that tenant. Cross-tenant access is therefore
  impossible even under a fully successful injection — and it is tested.
- Tools are an **allowlist**; anything else is rejected, and arguments are schema-validated.
- All case/alert/tool content stays inside `<untrusted_alert_data>`; the trusted task and tool
  schema live in the system prompt. Untrusted content can never choose a tool, a tenant, or bypass
  a bound.

**Bounded loop.** Hard limits on iterations, total tool calls, and wall-clock time. On exceeding a
bound the loop stops and returns the best partial investigation so far, flagged `bounded: true` —
it never loops unbounded.

**Threat-intel residency.** `lookup_threat_intel` is a data egress: a no-egress tenant gets
local-only intel (nothing leaves), egress-allowed tenants may call out, and every egress is
audited.

**Grounding.** Timeline events must cite evidence actually retrieved by a tool; uncited claims are
dropped into `unresolved_questions`, never asserted as fact. Invalid final output degrades to "not
investigated" via the Phase 2b resilient seam — the case keeps its triage verdict.

## Analyst reporting (structured-first; works with or without the LLM)

Every `Case` produces a structured `Report` (`core/schema`) — the portal can render it natively
(timelines, severity badges, entity lists), and the engine renders it to **Markdown / HTML / PDF**.
The report carries `executive_summary`, `technical_summary`, severity/priority/confidence
(+ rationale), `timeline`, `affected_entities`, `blast_radius`, MITRE `attack_techniques`,
`evidence`, `recommended_actions`, and `unresolved_questions`.

- **Deterministic floor (no LLM).** `core/report/build.py::build_report` assembles the entire report
  from case data alone. With an investigation attached, its grounded evidence chain and timeline are
  authoritative; without one, evidence and a minimal timeline are **synthesised from the source
  findings and indicators** so the report still cites exactly where a client analyst should pivot in
  their own tool. The summaries are templated from those facts — never model-generated — so a
  complete, analyst-grade report exists even with AI disabled.
- **Optional narrative enrichment (Axis 2).** On an AI-enabled tenant, higher-priority cases have
  only their *prose* (executive/technical summaries and action rationales) refined by the provider,
  through the same Phase 2b resilient seam. Every fact is copied verbatim from the deterministic
  report, so enrichment **cannot introduce a fact, entity, technique, or evidence item**, and the
  set of recommended actions is fixed (the model may only attach a rationale). The case facts are
  handed to the model inside an `<untrusted_case_facts>` block declared to be data, never
  instructions. On any provider failure the report degrades to the deterministic narrative.
- **Provenance is visible.** `report_source` (`deterministic` | `llm_enriched`) and `degraded` are
  on the model and shown in every render, so a reader always knows whether the narrative was
  AI-refined or purely deterministic.
- **Persistence.** Reports are RLS-isolated and **versioned per case** — immutable snapshots in the
  `reports` table (the latest is also cached on the case for cheap reads). Re-running the pipeline
  **appends** a new version rather than overwriting, preserving the history of what the SOC reported.

Rendering lives in `core/report/render.py` (`render_markdown` / `render_html` / `render_pdf`; PDF
via fpdf2, text sanitised to the core-font charset). Reports are built, enriched, and persisted
automatically at the end of `triage_run` — no separate step.

## Multi-tenant API (auth, roles, audit) — the portal contract

The engine is exposed as a versioned, authenticated service under `/v1` (`api/`). It is the
deliberate, typed contract the portal (Phase 7) consumes — no business logic lives in this layer;
it exposes and secures the pipeline (CLAUDE.md §10). A public `GET /health` is the only unauthed
route.

**Authentication.** Sign-in is **email + password + MFA via Supabase Auth** — no custom auth is
written (the portal uses `@supabase/supabase-js` for login, TOTP MFA, password reset, and session
refresh; see "Sign-in" below). Every `/v1` request then carries a Bearer **JWT**, verified (HS256)
with `AUTH_JWT_SECRET` (= the Supabase project's JWT secret) via the vetted `PyJWT` library — no
custom crypto. Tokens carry `sub`, `role`, and (for clients) `tenant_id` as Supabase custom claims.
If the secret is unset the API **fails closed** (503), never open.

**Sign-in (email + password + MFA).** The session token is created and stored **invisibly** — the
user never sees or pastes a token, and there is **no connector-credential field on the login page**.
- *Production:* the portal authenticates against **Supabase Auth** (set `NEXT_PUBLIC_SUPABASE_URL` +
  `NEXT_PUBLIC_SUPABASE_ANON_KEY`), enrols/challenges TOTP MFA, and hands the resulting access token
  to its own BFF, which stores it in an **httpOnly cookie**. Roles + tenant come from the Supabase
  identity (an Auth access-token hook copies `app_metadata.role`/`tenant_id` into the JWT). Account
  creation is **admin-controlled** (an operator provisions client accounts via the Supabase admin
  API) — not self-serve.
- *Offline demo:* when no Supabase project is configured, the same email+password+MFA form
  authenticates against the API's fenced `POST /v1/auth/demo-login` (seeded accounts, simulated MFA),
  enabled only by `AUTH_DEMO_MODE=true`. This is what `make demo` uses; production never sets it.
- **MFA policy:** required for `operator` and `client_approver`; recommended for all. Connector
  credentials (Sentinel/AWS) live in operator/admin onboarding + env/secret store (encrypted at
  rest) — **never** at sign-in and never in client-visible code or the LLM prompt (§7).

To mint a service/dev token for scripts (not the user login), `python -m api.token --role operator`.

**Roles (authorization is server-side on every route).**

- **operator** (internal): cross-tenant visibility, config/admin, and the pipeline triggers.
  Operator actions are themselves audited.
- **client** (a client's IT/security staff): scoped to **their own tenant only**, **read-only** at
  launch. A client cannot reach another tenant, an operator route, or any mutating route.

Authorization is **defence-in-depth on top of RLS, never a replacement**: a client principal is
pinned to its own tenant in the app layer, and Postgres RLS independently blocks cross-tenant reads
even if a route check were buggy. The tenant a request acts on is derived from the principal
(clients) or named explicitly (operators) — never trusted from arbitrary input.

**Endpoints (typed responses, paginated, consistent error envelope `{"error": {...}}`):**

| Method & path | Role | Purpose |
| --- | --- | --- |
| `GET /v1/cases` | client/operator | list cases (filter status/priority/severity, paginated) |
| `GET /v1/cases/{id}` | client/operator | full case: triage verdict, investigation, pivot refs |
| `GET /v1/cases/{id}/report` | client/operator | the structured report (latest version) |
| `GET /v1/cases/{id}/report/render?format=html\|pdf\|markdown` | client/operator | rendered report |
| `GET /v1/alerts/{id}` | client/operator | underlying alert with source/pivot IDs |
| `GET /v1/connectors/health` | client/operator | per-connector status for the tenant |
| `GET /v1/tenants`, `GET /v1/tenants/{id}` | operator | tenant registry (cross-tenant) |
| `GET\|PUT /v1/tenants/{id}/provider` | operator | read/set the Axis-2 judgement provider |
| `POST /v1/ingest/{sentinel\|aws}`, `POST /v1/triage/run` | operator | pipeline triggers |
| `GET /v1/audit` | operator | the audit log (all tenants, or scoped via `?tenant_id=`) |

Operators read a specific tenant by passing `?tenant_id=`; without it, tenant-scoped reads return
`400` (no implicit scope).

**Provider admin (the Axis-2 toggle, CLAUDE.md §2, §7).** `PUT /v1/tenants/{id}/provider` sets a
tenant to `none` (standalone, no LLM) or `claude`. Selecting a provider **sets the tenant's allowed
residency** (its `data_destination` + the always-safe local `none`), is **audited** (who / old →
new), and immediately drives `resolve_provider(tenant)` with **no redeploy**. This is the control
surface behind "standalone vs Claude vs Microsoft-only".

**Audit log (CLAUDE.md §7).** First-class and **append-only** — there is no API to edit or delete an
entry. It records ingest/triage runs, provider/config changes, data access, provider outcomes +
degradations, and threat-intel egress, each with principal, role, tenant, action, target, and time.
Operators query `GET /v1/audit`; a client-scoped view is a fast-follow.

**RLS hardening (end-to-end).** Every tenant-scoped table (`alerts`, `cases`, `entity_profiles`,
`reports`, `audit_log`) has RLS **enabled and forced**. API DB sessions run under the authenticated
tenant context, so RLS engages for API traffic exactly as in unit tests. Operator cross-tenant reads
are granted **at the RLS layer** (an `app.is_operator` policy, migration `0008`) set only for a
verified operator — not by bypassing RLS in code. Cross-tenant isolation is tested through the API
at **both** layers (`tests/test_api_isolation.py`).

**Hardening basics.** Per-principal in-process rate limiting (`RATE_LIMIT_PER_MINUTE`), strict input
validation (pydantic; bad input → `422` with safe details), non-leaky errors (no stack traces /
internal IDs), and security headers on every response.

## Client portal (read-only) — `portal/`

A **Next.js (App Router) + Tailwind** portal (`portal/`) is the client's window into the SOC. It is
a **thin consumer of the API above and nothing else** (CLAUDE.md §10): no database, no separate data
model, no business logic — it renders exactly what the API returns, and the API stays the authority
for scope, auth, and audit. See [`portal/README.md`](portal/README.md) for full run instructions.

- **API-only, by construction.** Every call funnels through one `apiFetch` that always targets
  `API_BASE_URL`; a test asserts no other network is ever touched. The bearer token lives in an
  **httpOnly cookie** (BFF route handler), never in client JS/localStorage; PDF download is proxied
  so the token stays server-side.
- **Role-aware, read-only.** Clients see their own tenant; operators get a cross-tenant tenant
  picker + operator views. Operator-only nav is hidden for clients as convenience — the API still
  enforces it. No approve/execute controls at launch; recommended actions are display-only.
- **Screens.** Cases list (filter/paginate), case detail (triage verdict + signals incl. baseline
  deviation, investigation timeline, MITRE ATT&CK, evidence with **source/pivot IDs**, degraded
  badge), report view with honest provenance + **PDF download**, connector health, and an operator
  tenant overview. Severity/priority/status use colour **and** labels (accessibility), with full
  loading/empty/error states.
- **Run:** `cd portal && npm install && npm run dev` against a running API (set `API_BASE_URL`).
  Tests: `npm test` (vitest + Testing Library against a **mocked API**, no network).

**API gaps found (TODOs for a follow-up — not worked around):** (1) ~~no login endpoint~~ —
**resolved**: real email+password+MFA via Supabase Auth (offline demo via the fenced
`/v1/auth/demo-login`); (2) no `/v1/me` whoami, so role/tenant for the shell come from (unverified)
JWT claims for display only; (3) no aggregate case counts on `/v1/tenants` (operator overview shows provider status, counts
"n/a"); (4) client-scoped audit view still deferred.

## Graduated autonomous response (Phase 9) — opt-in, reversible-first, rail-guarded

OwlSOC can *optionally* contain a fast-moving threat in seconds when no human is available — but this
is **earned, narrow, reversible, opt-in, and rail-guarded**, layered on top of (never replacing) the
Phase 8 human gate. **It is OFF by default and structurally undeployable until the LLM-tier eval's
calibration is verified** (see "Calibration prerequisite" below).

- **Classification** (`core/respond/actions.py`): every action carries a `reversibility`
  (reversible | disruptive) and `blast_radius` (low/medium/high). `autonomy_eligible` = reversible
  **and** low-blast. Only `block_ip`, `revoke_session`, `quarantine_email`, `block_sender` qualify;
  `isolate_host`, `disable_user`, `block_domain`, `quarantine_file` are disruptive/high-blast and
  **never autonomous by default**.
- **Decision rails** (`core/respond/autonomy.py::decide_autonomy`, pure + fail-closed). An action
  auto-executes ONLY if every rail passes: **master switch on** → **kill-switch off** → **explicit
  per-tenant, per-action pre-authorisation** in `auto_notify` mode → **eligible** (or a separate,
  higher-friction `allow_disruptive` grant) → **confirmed true positive** → **confidence ≥ the
  eval-calibrated floor** → **target is not a critical asset** → **rate limit not tripped**.
  Otherwise it falls back to `recommend` (the human gate). The target + action come only from
  validated case data; the verdict from `case.triage` — **never from ingested content**, so hostile
  alert/email text cannot trigger, redirect, or escalate an autonomous action.
- **Hard rails (§4):** critical-asset protection (a per-tenant list OwlSOC may *never* auto-act on,
  regardless of confidence), a rate-limit circuit breaker (mass action → pause + human), the global
  kill-switch, injection-hardening, and an eval-calibrated confidence floor.
- **Pre-authorisation (the crux):** no autonomous capability exists for a tenant until an operator
  records the client's explicit, versioned, audited grant (`PUT /v1/tenants/{id}/autonomy`). New
  tenants are recommend-only.
- **Instant undo + transparency:** every autonomous action records a connector undo path
  (`POST /v1/actions/{id}/undo`), fires an immediate notification (`core/respond/notify.py`), and is
  immutably audited with its reasoning. Phishing/malware produces an IOC report
  (`core/respond/ioc_report.py`) with reversibility-marked, undo-able follow-ups.

**Two independent reasons autonomy can't fire today:** (1) `AUTONOMY_ENABLED` defaults `False` (the
master switch); (2) the deterministic tier never sets `is_true_positive=True`/`confidence`, so even
with the switch on, only a *verified LLM verdict* could satisfy the rails. Tested in
`tests/test_autonomy.py` + `tests/test_autonomy_pipeline.py`.

### Calibration prerequisite (do not deploy autonomy until this is met)

Autonomy is only as safe as the verdict it acts on. The confidence floor
(`AUTONOMY_CONFIDENCE_FLOOR`, default 0.95) is **provisional** and MUST be set from the LLM-tier
eval's *measured* calibration band where high-confidence verdicts are reliably correct
(`LLM_EVAL_REPORT.md`). That eval has **not been run** (no API key), so the calibration table is
`PENDING` — **autonomy must stay disabled** (`AUTONOMY_ENABLED=false`) until it is run and the floor
is set from real numbers.

## Response / SOAR — human-gated containment (`core/respond/`)

The platform can recommend and (after approval) execute containment, but **no action ever executes
without an explicit human approval, and the AI never approves its own recommendation** (CLAUDE.md
§1, §7). This is enforced in code, not configuration.

- **Recommend-only.** `core/respond/actions.py` proposes from a hard **allowlist**
  (`isolate_host`, `disable_user`, `block_ip`, `revoke_session`, `quarantine_file`), each marked
  reversible-or-not. Recommendations are deterministic (from the case's entities/indicators) and
  are produced as `pending_approval` — constructing one never executes anything.
- **The gate (`core/respond/gate.py`), non-negotiable.** Approval requires an authenticated
  **human** principal with an authorised role; the gate rejects any non-human / engine identity
  (`engine:*`, `system`, …) and any read-only `client`. **Separation of authority:** the recommender
  can never be the approver. Untrusted alert/investigation text never reaches the gate — approval is
  only ever an explicit API call by a human. **Non-reversible** actions require a second explicit
  confirmation. A per-tenant policy decides which roles may approve which types (default:
  `client_approver` may approve reversible actions only; `operator` may approve any).
- **Execution (`core/respond/executor.py`), separate from approval.** Only an `approved` action
  runs, and only through the per-tenant, **per-action write grant** (default **deny** — a tenant
  with no grant can recommend/approve but never execute). A global **kill-switch**
  (`RESPONSE_KILL_SWITCH`) halts all execution while recommendations keep flowing. Execution is
  **idempotent** (never double-acts), **safe-failing** (a failure is recorded, never silently
  retried), and reversible actions carry a recorded undo path.
- **Write connectors (`connectors/*/respond.py`)** are separate from the read-only ingestion
  connectors, opt-in, and least-privilege (each action requests only its specific vendor
  permission, documented in the module). In replay/tests they **simulate** — no real action is ever
  taken.
- **API + portal.** `GET /v1/cases/{id}/actions`, `POST /v1/actions/{id}/approve` (with `confirm`
  for non-reversible), `POST /v1/actions/{id}/reject`; operator-only grant admin at
  `GET|PUT /v1/tenants/{id}/response-grants`. The portal shows recommended actions with
  reversible/non-reversible labelling and **Approve/Reject** controls (double-confirm for
  non-reversible) for authorised roles — its first mutating capability, with the API/gate as the
  real authority. Every recommend/approve/reject/execute/result is audited with the human principal.

## Judgement providers & data residency (Axis 2)

A tenant's provider is selected by an operator (`PUT /v1/tenants/{id}/provider`) and bound to a
single **data destination**; the registry refuses to return a provider whose destination is not in
the tenant's allowed set, degrading to the deterministic `NullProvider` instead. All providers slot
behind the Phase 2b seam and inherit its resilience (timeout / retry / circuit-breaker /
degrade-to-Null) and injection-safe, structured output.

| Provider | `data_destination` | For |
| --- | --- | --- |
| `none` | `none` | Standalone deterministic tier (no LLM, no egress) |
| `claude` | `anthropic_api` | Anthropic-hosted Claude |
| `azure_openai` | `azure_tenant` | A model in the client's **own** Azure tenant |
| `security_copilot` | `microsoft_copilot` | Microsoft-locked clients (data stays in Microsoft) |
| `self_hosted` | `self_hosted` | Open-weights on our/your infra — no third-party egress |

A Microsoft-only tenant can therefore never reach Anthropic, a no-egress tenant never reaches any
cloud, and so on — enforced and tested per provider. Threat-intel is similarly swappable: a
no-egress tenant uses local-only intel (Phase 4).

## Feedback loop (per-tenant, transparent)

The IT team's verdict on a case (`POST /v1/cases/{id}/feedback`, or the portal's Mark true/false
positive control) is stored on the case and as a per-tenant signal (`core/feedback.py`). A confirmed
**false positive** then (a) **suppresses** that pattern in future deterministic triage — visible as
a `confirmed_false_positive` line in the `score_breakdown`, never a silent hide — and (b)
**reinforces the Phase 3 baseline** by folding the case's IoCs into the entity's "normal", so the
same activity deviates less next time. Learning is **strictly per-tenant** (RLS-isolated, never read
across tenants) and explainable — no black-box loop.

## Persistence & tenant isolation

Persistence is plain PostgreSQL via `psycopg` (point `DATABASE_URL` at your Supabase Postgres
connection string, or any Postgres). Tenant isolation is enforced in the database with
Row-Level Security: every row carries `tenant_id`, and each request runs in a transaction that
sets `app.current_tenant` so policies confine it to one tenant. Run the app as a
**non-superuser** role so RLS is enforced (a superuser bypasses it); optionally set
`DB_SESSION_ROLE` to drop to a least-privilege role per transaction.

## Connecting to a live Azure Sentinel workspace

Live mode is read-only. Register an Azure AD application and grant it a **reader** role on the
Log Analytics workspace / Sentinel — `Log Analytics Reader` or `Microsoft Sentinel Reader`. No
write/respond permission is ever requested. Then set (see [.env.example](.env.example)):

| Env var | Purpose |
| --- | --- |
| `REPLAY_MODE` | set to `false` for live |
| `AZURE_TENANT_ID` | Azure AD (Entra) tenant of the app registration |
| `AZURE_CLIENT_ID` | app registration (client) ID |
| `AZURE_CLIENT_SECRET` | app registration client secret |
| `LOG_ANALYTICS_WORKSPACE_ID` | workspace GUID to query |

The connector authenticates via the OAuth2 client-credentials flow (scope
`https://api.loganalytics.io/.default`) and reads alerts from the `SecurityAlert` table. This
path is documented and structured but not yet exercised against a live workspace.

## Connecting to a live AWS Security Hub account

Live mode is read-only and cross-account. Our platform uses its own AWS credentials (the default
boto3 chain — env vars, profile, or instance role). The **client** creates an IAM role in their
account that trusts our principal and is gated by an **external ID** (which defeats the
confused-deputy problem), granting only the AWS managed `AWSSecurityHubReadOnlyAccess` policy. We
assume that role per fetch and use the short-lived credentials — no long-lived client keys are
ever stored.

Client-side IAM role **trust policy** (replace the placeholders):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"AWS": "arn:aws:iam::<OUR_ACCOUNT_ID>:role/<OUR_PRINCIPAL>"},
    "Action": "sts:AssumeRole",
    "Condition": {"StringEquals": {"sts:ExternalId": "<EXTERNAL_ID>"}}
  }]
}
```

Attach **`AWSSecurityHubReadOnlyAccess`** (read-only) to that role, then set:

| Env var | Purpose |
| --- | --- |
| `REPLAY_MODE` | set to `false` for live |
| `AWS_CLIENT_ROLE_ARN` | ARN of the role the client created for us to assume |
| `AWS_EXTERNAL_ID` | the agreed external ID enforced by the trust policy |
| `AWS_REGIONS` | comma-separated regions to query (default `us-east-1`) |

The connector reads findings via `securityhub:GetFindings` (ASFF), covering every detector that
feeds Security Hub (GuardDuty, Inspector, Macie, ...). This path is documented and unit-tested
with a faked AWS client but not yet exercised against a live account. New ASFF fixtures go in
`fixtures/aws_securityhub/` as raw findings (each a single ASFF object; `Id` is required).
