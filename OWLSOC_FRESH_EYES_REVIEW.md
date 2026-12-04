# OwlSOC — Fresh-Eyes Architecture & Design Review

**Question this answers:** *If you were designing/building OwlSOC from scratch today, what would you
do differently — and honestly, which of those differences are worth making on a working, validated
product versus just a different way to do the same thing?*

**Method.** A from-scratch-lens read of the actual code (~16k LOC shipping Python + Next.js BFF portal
+ Postgres/RLS), across seven dimensions — architecture, code structure, patterns/implementation,
scalability, security-isolation design, testing/reliability, and DX/operability. Grounded in the code,
not the docs; every load-bearing point carries a `file:line`. Static analysis / `REPLAY_MODE` only —
**no Anthropic API calls, no spend.** Each finding is classified:

- **[REAL WEAKNESS]** — a genuine design/quality issue worth fixing (with why + impact).
- **[GREENFIELD-BETTER]** — I'd do it differently from scratch, but it's **not** worth the churn/risk
  on working code now.
- **[STYLE]** — a different-but-not-better choice; opinion, low priority.

> This document also satisfies the companion **`OWLSOC_ARCH_CRITIQUE.md`** brief (A/B/C classification):
> read **A = "worth doing now"**, **B = "worth doing later"**, **C = "just different — leave it"**. The
> mapping is given in the roadmap (§4). I wrote one authoritative review rather than two near-identical
> files.

---

## 1. Executive summary

**Verdict: the architecture is fundamentally sound — this is a well-built product, not a prototype
that got lucky.** The load-bearing idea (a deterministic triage floor that *always* runs, with an
optional LLM layer that can only *enrich*, never gate or fabricate, behind a resilience wrapper that
degrades to the deterministic verdict on any failure) is genuinely well-conceived and cleanly
executed. The multi-tenant isolation is real defence-in-depth (app-layer scoping **and** Postgres RLS
`FORCE`, fail-closed), the human-approval gate cleanly separates authority from execution, and the
safe-degrade guarantee is robust *by construction*, not merely by test. A from-scratch rebuild would
land in almost exactly the same place on the things that matter. **Do not rewrite it.**

The honest count across the reviewed dimensions: **6 "real weakness", 10 "greenfield-better",
3 "style"** — and, tellingly, **nearly every "real weakness" carries a "later, not now" verdict.**
None of them undermines a guarantee or blocks shipping. They are the normal design debt of a product
built phase-by-phase to a validated MVP: legibility of one orchestrator function, tuning-agility of a
couple of knobs, and the well-known scale seams (pooling, a work queue) that `CLAUDE.md` §4 *already*
says to defer until volume demands them.

**Top 5 improvements, ranked by value (all low/medium effort, none a rewrite):**

| # | Change | Why it's worth it | When | Effort |
|---|--------|-------------------|------|--------|
| 1 | **Automate the LLM-eval regression gate** (scheduled / pre-release, not per-PR) | Calibration ("100% on 30 cases, beats the deterministic floor") is a *marketed* claim with **no automated guard** — a prompt tweak or model bump could silently regress it and only a manual eval run would notice. The comparison logic already exists; only the diff-and-fail wiring is missing. | Soon | M |
| 2 | **DB connection pool behind the `connect()` seam** | The single highest-leverage scale change. Every repo call opens/tears down a fresh connection; one triage run does 200+ per tenant. Localized change; repo code untouched. | Before scaling past pilot | M |
| 3 | **Extract the pipeline orchestrator out of `triage_run`** | `triage_run` (triage/engine.py) is actually the *whole* per-tenant pipeline (triage→investigate→report→email→recommend). Making the §3 stages first-class improves legibility + testability. Refactor-in-place, not a rewrite. | Next time a stage/source is added | M |
| 4 | **Wire the LLM `ResilienceConfig` to `Settings`** | DB resilience knobs are env-tunable; the *LLM* ones (retries, circuit thresholds, timeouts) are hardcoded — so during a provider incident you can't widen retries without a redeploy, exactly when it matters. | Later (low effort) | S |
| 5 | **Make `/triage/run` enqueue-and-return + bound-parallelize investigations** | The throughput ceiling: the route runs up to 150s of LLM work inline and investigates cases serially. Exactly the queue move §4 anticipates. | At volume | L |

Plus one **trivial** item worth doing opportunistically: add a one-line contract comment on
`call_with_timeout` (core/resilience.py:39) documenting that guarded calls must carry their own inner
timeout — that unwritten invariant is the only thing making the bounded thread-leak safe.

**The clear "don't bother" list** (do NOT change these — current approach is right or fine):
manual `from_case`/`from_asset` wire-model mapping (the explicit allow-list is *safer* for a
tenant-isolated API), per-process rate limiter + circuit breakers (correct place for a breaker; handle
rate limits at the gateway at scale), the per-call `ThreadPoolExecutor` timeout mechanism, the three
inline Anthropic-client call sites (flat form aids security audit), splitting the two big modules for
its own sake, and swapping the plain-SQL migration runner for Alembic.

---

## 2. What's already good (keep this)

The strengths are the reason a rewrite would be a mistake — they'd be re-derived identically.

- **The two-axis design is the product, and it's correct.** `triage_deterministic` (triage/engine.py:43)
  is a pure, LLM-free function producing a fully-scored verdict; the LLM rides through
  `ResilientProvider.enrich`, which returns `EnrichmentOutcome(verdict, degraded, provider)`, and the
  Case keeps **both** verdicts (`deterministic_triage` + `triage`). The deterministic result is a real
  floor, never a silent quality fallback.
- **Resilience is one primitive, in the right place.** `core/resilience.py` (CircuitBreaker, retry,
  `call_with_timeout`) is shared *verbatim* across the LLM, DB, and connector layers; `ResilientProvider`
  is a decorator implementing the same `JudgementProvider` Protocol, so the pipeline is oblivious to it.
  Policy is centralized once; providers stay dumb.
- **Fact-preservation is structural, not a convention.** `write_report`/`refine_recommendations`
  (judgement/claude.py) copy every factual field via `model_copy(update=...)` and let the LLM touch only
  prose; the investigation loop drops uncited timeline claims into `unresolved_questions`. A
  hallucination can change wording but **cannot introduce a fact, entity, or technique.** That's a real
  security property realized in code.
- **Residency can't be bypassed by the pipeline** because the pipeline never builds providers —
  `resolve_provider` (judgement/registry.py) checks `DataDestination` against the tenant's allow-set and
  degrades to `NullProvider` on mismatch, at a single boundary.
- **Isolation is genuine defence-in-depth.** App-layer `resolve_tenant` pins clients to their JWT
  tenant, **and** every data + config table has RLS `ENABLE` **and `FORCE`** with the tenant GUC
  defaulting to NULL → zero rows (fail-closed). Operator cross-tenant read is an *additive, SELECT-only*
  RLS policy on a transaction-local GUC (migration 0008) — enforcement stays in the database, not an
  app-code bypass — and `operator_transaction` sets no tenant, so writes fall to the per-tenant
  `WITH CHECK` and are structurally impossible cross-tenant.
- **Audit immutability is a real DB mechanism** — a `BEFORE UPDATE/DELETE` trigger that RAISEs plus
  REVOKE (migration 0018), which holds even under a privileged/BYPASSRLS connection.
- **The human-approval gate separates authority from execution** (respond/gate.py): it authorizes but
  never executes, rejects non-human/engine subjects, forbids the recommender from approving its own
  action, and requires a second confirmation for irreversible actions — re-checked independently at the
  deps layer and the gate.
- **Source-neutral ingest** (pipeline.py:87) takes any Connector+Normalizer and never branches on source
  type; adding a source doesn't touch orchestration. Per-record isolation vs systemic-failure
  (`DatabaseUnavailable` re-raised, one bad alert skipped) is a well-drawn boundary.
- **The test harness is hermetic and layered** — `conftest.py` pins Settings to ignore a developer's
  `.env` (a stray API key can't leak into tests), provisions an ephemeral `pgserver`, and runs the
  repository under a **non-superuser role** so RLS actually applies. Isolation is tested at *two* layers
  (API authz + Postgres RLS). Safe-degrade is proven end-to-end against a real Postgres with the provider
  down (`test_degraded_mode.py`).
- **Operability is strong for the stage.** One-command local stack with an ephemeral Postgres
  (`scripts/run_local.py`, no Docker), fail-closed startup guards (production refuses to boot as a
  superuser/BYPASSRLS DB role; auth 503s with no JWT secret), two-stage log redaction (filter +
  traceback-scrubbing formatter), optional Sentry-equivalent monitoring, and graceful SIGTERM.

---

## 3. Findings by dimension

### 3.1 Architecture & design — *sound; keep the shape*

- **[REAL WEAKNESS] `triage_run` is the whole pipeline hiding in the triage package.**
  `core/triage/engine.py:310-458`. Despite the name, it orchestrates triage→investigate→report→persist→
  email→recommend/autonomy for a tenant, pulling ~11 deferred imports from `respond`, `investigate`,
  `report`, `email`, `baseline`, `assets`, `judgement.registry`, `db`. The clean §3 pipeline diagram
  exists in code only as one 150-line function in the wrong package.
  *Why it exists:* organic phase-by-phase growth; one pass over `cases`, one shared provider instance
  (so the circuit breaker accumulates correctly — a real correctness benefit), one audit summary.
  *Do:* extract a thin `core/orchestrate.py` composing named stage functions (`triage_cases`,
  `investigate_cases`, `build_reports`, `notify`, `recommend_and_gate`), each `list[Case] -> list[Case]`;
  `triage_run` becomes that composition. Behavior and shared-provider lifetime unchanged.
  *Verdict:* **later** — the single most defensible refactor, but with one caller and green tests it's
  not urgent. Do it the next time a stage or source is added (before it accretes further).

- **[GREENFIELD-BETTER] Two unrelated "recommendation" concepts share vocabulary.** `core/recommend`
  (`Recommendation`: posture/hygiene advice) vs `core/respond` (`ResponseAction`/`RecommendedAction`:
  containment) vs the report's `RecommendedAction`. They're genuinely different products built for
  different surfaces. *Verdict:* naming/mental-model debt only; a rename would ripple through schema,
  provider, repo, routes, and portal for readability alone. Rename opportunistically (e.g.
  `PostureRecommendation` / `ContainmentAction`) if one subsystem is next touched — otherwise leave.

- **[GREENFIELD-BETTER] `Case` carries legacy Phase-3/4 stub fields.** `core/schema/case.py:180-214`:
  `timeline`/`summary` stubs coexist with the real `Investigation.timeline` and report summaries; a
  Case-level `confidence` duplicates the verdict/investigation values (report resolves precedence via
  `_first_not_none`). Deliberate per §9 ("note later-phase work, move on") to keep the schema stable
  early. *Verdict:* inert (nothing populates them), so no bug — but it's a persisted model, so pruning
  means a migration. Fold into the next real Case migration; don't churn for cosmetics.

### 3.2 Code structure & maintainability — *large modules, but well-sectioned; layering is clean*

- **[GREENFIELD-BETTER] Two ~1.7k-LOC modules: `db/repository.py` (1726) and `api/routes.py` (1708).**
  From scratch I'd split `repository.py` into per-domain modules (cases/assets/email/autonomy/health) and
  `routes.py` into `APIRouter`s by resource (51 routes across ~19 sections). *Why the current form is
  fine:* both are **internally organized by clearly-labeled `# ---` domain sections** and are navigable;
  splitting is pure mechanical churn on files with high test coverage. *Verdict:* **leave it**; if you
  ever split, do `routes.py` first (FastAPI `APIRouter.include` makes it low-risk) and only
  opportunistically.
- **[KEEP] Layering is clean.** `core` never imports from `api` (verified — no upward leak); `core`
  owns the business logic; routes orchestrate `core` + `repository` directly. There is **no** service
  layer between routes and repository — and for a codebase this size that's the right call, not a gap
  (a service layer would be ceremony). Adding a **connector** touches only `connectors/` + `normalize/`
  (proven by `pipeline.py`'s source-neutrality); adding a **provider** means implementing the Protocol
  and registering; adding a **tier** is config. Extensibility is genuinely good.

### 3.3 Patterns & implementation quality — *notably above the bar*

- **[REAL WEAKNESS] Resilience config is bifurcated.** `core/judgement/resilient.py:44-56` hardcodes the
  LLM `ResilienceConfig` (timeouts, retries, circuit thresholds) as dataclass defaults never built from
  `Settings`, while the **DB** equivalents (`db_max_retries`, `db_failure_threshold`, …) are fully
  env-tunable (config.py). The two layers deliberately share the *same* primitives but expose them
  asymmetrically — and the un-tunable side is the most cost/latency-sensitive dependency (the paid LLM).
  *Do:* add `llm_*` resilience fields to `Settings` and build the default `ResilienceConfig` from them
  (keep the constructor override for tests). *Verdict:* **later, low effort** — genuine tuning-agility
  gap during a provider incident, but the current numbers are eval-validated and it ships fine.

- **[REAL WEAKNESS → really a contract gap] `call_with_timeout` leaks the worker thread on timeout.**
  `core/resilience.py:39-46`. On timeout it raises and `shutdown(wait=False)`, but Python can't kill the
  thread — `fn` keeps running until it returns on its own. This is **safe today** only because every
  guarded call carries its own inner timeout (Anthropic SDK 90s, DB `connect_timeout`), so the parked
  thread always drains — the team already hit and defended the related overlap-starvation bug
  (`FIX_INVESTIGATION`, resilient.py:117-120). *Do:* **just document the invariant** ("the timeout
  unblocks the caller; the guarded callable MUST carry its own inner timeout"). *Verdict:* the mechanism
  is correct for sync code — do **not** re-architect it; the only real risk is a *future* caller guarding
  a non-cancellable call, which a one-line comment prevents. This is the one micro-fix I'd actually apply.

- **[GREENFIELD-BETTER] Two thin `call_with_timeout` wrappers** with slightly different error mapping
  (resilient.py maps to `ProviderTimeout`; the DB layer lists concrete psycopg errors in `retry_on`).
  Each layer legitimately wants its own typed-error boundary. *Verdict:* ~10 lines; leave it.

- **[STYLE] Anthropic client construction repeated across three provider methods** (claude.py:160-301).
  Each is `# pragma: no cover - network` and kept flat so it's *auditable line-by-line that no untrusted
  content reaches control flow* — a legitimate reason for a security product. *Verdict:* consolidate
  into one `_anthropic_call(**kwargs)` only if these start drifting; otherwise leave.

- **[STYLE / KEEP] `CaseSummary.from_case` / `AssetSummary.from_asset` hand-roll field mapping** instead
  of `model_validate(from_attributes=True)`. This is a deliberate **allow-list by construction** —
  exactly right for a multi-tenant API where an accidental field leak is a security issue, and they also
  compute derived fields. *Verdict:* **keep the explicit mapping**; the boilerplate is worth less than
  the no-accidental-exposure property. (Optionally add a test pinning the intended field set.)

### 3.4 Scalability & performance — *correct-under-load by design; the scale seams are known and deferred*

- **[REAL WEAKNESS] No DB connection pool.** `db/session.py:83-113`: every operation opens a fresh
  `psycopg.connect()` and closes it; one `triage_run` does 200+ per tenant (per-alert/-case/-action
  `record_audit`). *Why it exists:* short-lived open/execute/close is the simplest correct model for
  transaction-scoped RLS (`SET LOCAL` resets automatically; zero risk of a tenant GUC leaking), and it's
  explicitly written for an external transaction-mode pooler (`prepare_threshold=None` for Supabase
  pgbouncer 6543) — so pooling is **intentionally delegated to infra**. *Do:* add a
  `psycopg_pool.ConnectionPool` behind `connect()` (safe, since scoping is `SET LOCAL`), **or** formally
  document the reliance on the external pooler. *Verdict:* **later** — the single clearest scale-headroom
  win, but fine on the current deployment *if a pooler is in front*. Do it when tenant/alert volume grows
  or connection alarms appear. (Make the pooler reliance a documented decision, not an accident.)

- **[REAL WEAKNESS] `/triage/run` is synchronous & serial — no queue.** `api/routes.py:1214` +
  `triage/engine.py:375`. The whole triage→investigate→report chain runs inline in the HTTP request; the
  investigation loop processes cases one at a time, each blocking up to 150s. *Why it exists:* §4
  explicitly says start synchronous, move to a queue when volume needs it; serial investigation is also
  what makes the single-generous-ceiling timeout reasoning sound (overlapping investigations were the
  `FIX_INVESTIGATION` regression). *Do (at volume):* (1) enqueue-and-return (`BackgroundTasks` → Redis/RQ
  or Celery); (2) bound-parallelize the per-case investigation loop with a small per-tenant
  `ThreadPoolExecutor` (I/O-bound calls), preserving the anti-overlap + breaker semantics. *Verdict:*
  **later — this is the correct next infra investment, exactly when §4 says.** Adding a queue prematurely
  is operational surface for no gain. Flag it as *the* known ceiling.

- **[GREENFIELD-BETTER] Per-process rate limiter + circuit breakers.** `api/ratelimit.py`,
  `db/session.py` breaker. N API replicas → effective per-principal rate limit is N×. *The module says so
  itself:* "not a WAF or distributed limiter — put a real limiter (or gateway) in front." Per-process
  breakers are *correctly* per-process (each protects itself on what it observes). *Verdict:* **don't
  change in code** — enforce hard rate limits at the gateway when you run >1 replica; the breakers are
  right as-is.

- **[STYLE] A fresh single-worker `ThreadPoolExecutor` per guarded call.** Negligible next to the
  network/LLM I/O it guards. *Verdict:* leave unless a profiler ever flags thread churn.

### 3.5 Security & isolation architecture — *strong; no guarantee-undermining weakness found*

*(Design critique only — a full finding-level re-audit lives in `OWLSOC_SECURITY_AUDIT.md`.)*

- **[GREENFIELD-BETTER] The tenant-scoping contract is per-call convention, not one choke point.**
  `db/repository.py` (~60 call sites each open `tenant_transaction(tenant_id)`) + `resolve_tenant` per
  route. Correctness rests on every call site being right — but **RLS `FORCE` is the backstop that makes
  a single miss a no-rows bug, not a breach**, which is exactly why the thin explicit repository is an
  acceptable, debuggable choice. *Do (optional):* a CI invariant test asserting no repository function
  reaches the DB via raw `connect()` outside a known pre-auth allowlist — turning "every call site
  scopes" from reviewer-checked into machine-checked. *Verdict:* later/optional; additive, low-churn.

- **[GREENFIELD-BETTER] Pre-auth RLS exclusions (`tenant_sso_config`, `tenants`) are documented only in
  comments.** Correct and necessary (SSO-discovery-by-domain runs before a tenant is known), but the
  safety depends on those tables never holding secret-grade data. *Do:* a focused test pinning that
  `tenant_sso_config` stores only domain→tenant/provider mapping (no secret column) and is read pre-auth
  only via `find_sso_by_domain`. *Verdict:* later — cheap insurance against a future column-addition
  footgun.

- **[GREENFIELD-BETTER] Operator identity trust ends at the JWT `role` claim.** A cross-tenant operator
  is established solely by `role: operator` in an HS256-signed token; if the single symmetric secret
  leaked, an attacker could mint an operator token and read all tenants. *Why it exists:* symmetric
  HS256 lets Supabase user tokens and platform tokens validate through one path — a real simplicity win;
  operators are few internal staff; RLS still scopes clients regardless. *Do (post-launch):* an
  operator-subject allowlist checked in `operator_principal`, and/or asymmetric (RS256/JWKS) verification
  so the API can't mint operator tokens. *Verdict:* later — sound launch posture; revisit when hardening
  the internal-operator surface.

### 3.6 Testing & reliability — *robust by construction; one real automation gap*

- **[REAL WEAKNESS] The LLM-eval regression gate is a static artifact, not an automated check.**
  `eval/llm_eval_regression.json` is a committed snapshot of which cases beat/underperform the
  deterministic floor, but CI runs only pytest + vitest — **not** the eval diff (it needs an API key and
  is non-deterministic, understandably out of per-PR CI). So a prompt/model change that quietly regresses
  *calibration* — a headline selling point — would surface only on a manual eval run. Safety is
  unaffected (the deterministic floor holds), which is why this is real-but-bounded, not critical.
  *Do:* a **scheduled / pre-release** CI job (nightly/weekly or pre-tag) that runs the claude-tier eval
  and fails if any case moves into `worse_than_deterministic` vs the regression file — the harness already
  computes the comparison; only the diff-and-fail wiring is missing. *Verdict:* **worth doing (soon), as
  a cadence gate, not a per-PR blocker.** This is the highest-value item in the whole review because it
  cheaply protects a metric the product actively markets.

- **[GREENFIELD-BETTER] No property-based/fuzz testing on the untrusted-input parsers** (normalizers,
  the `run_agentic_loop` JSON parser). The suite is entirely example-based (~447 hand-written cases).
  *Why it's OK today:* the normalizers map into strict Pydantic models that reject malformed data at the
  boundary — Pydantic *is* input validation. *Do:* a small `hypothesis` suite on just the 2-3 parsers
  that touch untrusted data (malformed/oversized/hostile payload → valid canonical model or clean typed
  rejection, never a crash). *Verdict:* later, additive — harden the exact boundaries a hostile payload
  targets; don't replace the (good) example suite.

- **[GREENFIELD-BETTER] No concurrency/load coverage.** Nothing tests behaviour under concurrent tenants
  or shared breaker state under simultaneous failures; the `FIX_INVESTIGATION` no-retry invariant is
  asserted single-threaded, not by reproducing overlap. Fine while the engine is sync/serial by design —
  becomes material *at the queue migration*, when shared breaker state and overlapping investigations are
  the sharp edges. *Verdict:* not now; do it *as part of* the queue move (item 5) so it isn't forgotten.

### 3.7 Developer experience & operability — *strong; metrics/tracing is the main greenfield*

- **[KEEP] Excellent local + deploy DX.** `scripts/run_local.py` stands up Postgres (ephemeral
  `pgserver`, no Docker) + API + portal seeded with demo data in one command; startup guards fail closed
  (privileged-DB-role refusal, JWT-secret 503); structured logging with two-stage redaction; optional
  Sentry-equivalent monitoring that no-ops when unset; graceful SIGTERM; `scheduler_runs` persisted so
  staleness is a cross-process signal. Migrations are plain ordered SQL — simple and debuggable.
- **[GREENFIELD-BETTER] No metrics/tracing.** Observability is logs + audit + Sentry; there's no
  Prometheus/OpenTelemetry surface for latency/throughput/queue-depth/per-tenant cost. Fine at pilot
  scale (the audit log + `scheduler_runs` + health endpoints cover the essentials), but the first thing
  I'd add when operating many tenants. *Verdict:* later — add metrics when you add the queue, so you can
  see the throughput you're then scaling.
- **[STYLE] Custom ordered-SQL migration runner (not Alembic).** Deliberate simplicity; plain SQL is
  auditable and dependency-free, which suits a security product. *Verdict:* leave it; Alembic would be
  ceremony here.

---

## 4. Prioritised, conservative roadmap

Biased toward **not disrupting a working, validated product.** Nothing here is a rewrite.

**Do soon (A — genuine value, low/medium effort, low risk):**
1. **Automate the eval regression gate** on a cadence (§3.6) — protects the marketed calibration claim;
   the diff logic already exists. *[the one item I'd prioritise]*
2. **Add the `call_with_timeout` invariant comment** (§3.3) — one line; prevents a future footgun. *(The
   only literal code touch I'd make now, and only if you want it — this review changed nothing.)*

**Do later (B — worth it, but gate on the right trigger):**
3. **DB connection pool** behind `connect()` (§3.4) — before scaling past pilot / when connection alarms
   appear; meanwhile document the external-pooler reliance.
4. **Extract the pipeline orchestrator** from `triage_run` (§3.1) — next time a stage/source is added.
5. **Wire `ResilienceConfig` to `Settings`** (§3.3) — whenever the config module is next touched.
6. **`/triage/run` async + bounded-parallel investigations** + concurrency tests + metrics (§3.4/3.6/3.7)
   — the queue migration, *when volume needs it*, exactly as `CLAUDE.md` §4 states.
7. **Security assurance hardening** (all optional, low-churn): repository raw-`connect()` CI guard,
   `tenant_sso_config` no-secret test, operator-subject allowlist / asymmetric JWTs (§3.5).
8. **Property-based tests** on the untrusted-input parsers (§3.6).

**Don't bother (C — just different; current approach is right or fine):**
- Splitting `repository.py`/`routes.py` for its own sake (well-sectioned; churn-only).
- Replacing manual `from_case`/`from_asset` mapping (the explicit allow-list is *safer*).
- Re-architecting the per-call `ThreadPoolExecutor` timeout or the two timeout wrappers.
- Making the per-process rate limiter/breakers distributed in code (handle rate limits at the gateway;
  breakers are correct per-process).
- Consolidating the three inline Anthropic call sites (flat form aids security audit).
- Renaming the two "recommendation" concepts platform-wide (readability-only ripple).
- Swapping the plain-SQL migration runner for Alembic.

---

## 5. Honest bottom line

**Ship it as-is; change little.** The architecture is fundamentally sound — the two-axis
deterministic-floor design, the resilience-wrapped provider seam, structural fact-preservation,
dual app+RLS isolation with fail-closed `FORCE`, and the human-approval gate are exactly what a
best-in-class version would do, and they're already here. A from-scratch rebuild would reproduce them
and would **not** be worth the risk.

The genuine improvements are few and mostly *deferred by design*: automate the eval gate (the one I'd do
soon, because it guards a marketed metric), then — only when scale demands — add a connection pool and a
work queue, exactly as the codebase's own roadmap already anticipates. Everything else is either a
"greenfield I'd-do-it-differently" that isn't worth the churn, or a preference. That is the honest and,
frankly, uncommon verdict for a product of this scope: **it's well-built, and the right move is
restraint.**
