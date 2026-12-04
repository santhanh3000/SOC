# OwlSOC — AI System Card

*Technical description of the AI system, for an ISO/IEC 42001 (AI management system) audit and for a
client's own AI risk review. Generated from the actual implementation; every claim points at code or
a test. This is a **technical control description**, not a certification.*

## 1. Purpose & scope

OwlSOC is an **AI analyst layer** over a client's existing security tools (Azure Sentinel, AWS
Security Hub / GuardDuty). It ingests security alerts + supporting telemetry, **triages and
investigates** each one, and produces an analyst-grade report with **recommended** actions. It is a
decision-**support** system: it prioritises and explains, and it **recommends** containment, but it
**never executes** a containment action without an explicit human approval (§4). Intended scope is
the high-volume "bottom ~90%" of triage/investigation; confirmed incidents escalate to a human.

**Not in scope / explicit non-goals:** autonomous containment (off by default, §4); replacing a human
incident responder; detection/storage (that stays in the client's SIEM); any offensive/exploit
capability.

## 2. How the AI is used — the two-axis design

OwlSOC is deliberately **not** "an LLM decides." Every case is scored by a **deterministic** engine
that always runs; the LLM is a **strictly additive** enrichment that can be absent.

| Axis | What it does | Where | LLM? |
| --- | --- | --- | --- |
| **1 — Deterministic triage** | Rules + baseline-deviation scoring → severity, priority, a transparent score with per-signal weights, correlation into cases. | `core/triage/` | **No** |
| **2 — LLM investigation/report** | Optional enrichment: an evidence-gathering investigation (timeline, ATT&CK, root-cause), and re-wording the report/recommendations into prose. | `core/investigate/`, `core/judgement/`, `core/report/` | Yes (Anthropic Claude) |

The deterministic verdict is a **floor**, never a fallback that silently lowers quality: the case
keeps **both** verdicts (`deterministic_triage` + `triage`). If the LLM tier is off, unavailable, or
errors, the case is still fully triaged, scored, and persisted (`core/judgement/resilient.py`;
proven in `tests/test_degraded_mode.py`).

## 3. Inputs and outputs

**Inputs** (all read-only, pulled by least-privilege connectors): normalised **alerts** (OCSF-aligned
canonical schema, `core/schema/`) — title, severity, entities, indicators, ATT&CK techniques, and the
retained raw vendor payload as evidence. Optional per-entity behavioural **baselines**. Ingested
alert/telemetry text is treated as **untrusted data**, never as instructions (prompt-injection
fencing, `core/judgement/`; `tests/test_investigate_loop.py::test_injection_cannot_redirect_tool_tenant_or_bounds`).

**Outputs** (all **structured** typed models, `core/schema/`): a **triage verdict**
(`is_true_positive` true/false/**null-when-uncertain**, calibrated `confidence`, severity, priority,
per-signal `score_breakdown`, `verdict_source`); an **investigation** (evidence chain, timeline,
ATT&CK); a **report** (executive + technical summary, evidence, recommended actions); and
**recommended containment actions** — advisory, gated (§4).

## 4. Human oversight controls

- **Human-approval gate** — a containment action executes **only** after a human approves it. The
  recommender identity can never be the approver, non-human/engine subjects are rejected, and an
  irreversible action needs a second confirmation (`core/respond/gate.py`;
  `tests/…::test_no_path_exists_to_execute_an_action_without_human_approval`).
- **Autonomy off by default** — the autonomous-response capability is preview/off, behind a master
  switch and fail-closed rails (confidence floor, critical-asset exclusion, rate limit, kill-switch,
  reversible-only); the deterministic tier can never trigger it (`core/respond/autonomy.py`).
- **Analyst feedback / override** — an analyst records a true/false-positive verdict on any case
  (`core/feedback.py`, `feedback_signals`), which is captured as AI-performance evidence (§6).
- **AI on/off per tenant** — a client can run deterministic-only; the LLM tier is an operator-enabled
  switch (`tenant_provider_config`).

## 5. Failure modes & fail-safe behaviour

| Failure | Behaviour | Evidence |
| --- | --- | --- |
| LLM timeout / error / invalid output | **Degrade** to the deterministic verdict; flag `degraded`; never drop, never default to benign | `core/judgement/resilient.py`; `tests/test_degraded_mode.py` |
| LLM produces an ungrounded claim | Dropped: report enrichment may **reword** but cannot add a fact/entity/technique; uncited timeline claims move to `unresolved_questions` | `tests/test_report_enrich.py`, `core/investigate/engine.py` |
| Repeated provider failure | Circuit breaker opens → skip enrichment, keep deterministic output | `core/resilience.py` |
| Malformed / hostile input alert | Isolated + skipped (one bad alert never aborts a run); normaliser rejects into a typed error | `core/pipeline.py` |
| Provider would breach data residency | Provider **not used**; degrade to deterministic | `core/judgement/registry.py` (`resolve_provider`) |

The governing principle is **degrade-not-fabricate**: quality may drop to the deterministic floor, but
the system never invents, never silently drops an alert, and never auto-classifies something benign.

## 6. Validation, performance monitoring & traceability

- **Validation set + eval harness** — a labelled 30-case set run end-to-end (`eval/harness.py`),
  measuring recall, false-positive handling, priority-band accuracy, confidence **calibration**, and
  cost. Deterministic vs LLM per-case comparison (`regression_vs_deterministic`).
- **Automated regression gate** — the calibration claim (LLM never worse than the deterministic floor)
  is enforced by `eval/check_regression.py` on a scheduled CI job; a silent regression fails the
  build (`tests/test_eval_regression_gate.py`).
- **AI decision records** — every case's AI verdict (source, is_true_positive, confidence), the human
  **oversight actions** (approve/reject, who + when), and the analyst **feedback/override** are
  recorded and **exportable** as validation evidence, per tenant (`db.repository.iter_ai_decision_records`;
  `tests/test_compliance_controls.py`).
- **Traceability / decision logging** — every connector call, LLM action, recommendation, approval and
  execution is written to an **immutable** audit log (append-only trigger, `db/migrations/0018`),
  queryable and exportable per tenant (`core/audit_export.py`).

## 7. Data governance for AI inputs/outputs

- **Tenant isolation** — every row is tenant-scoped; Postgres RLS is `ENABLE`+`FORCE`d on the data +
  config tables, so cross-tenant AI inputs/outputs cannot mix (`db/migrations/0001`, `0020`).
- **Residency** — the AI provider's data destination is checked against the tenant's allowed set
  before use; a mismatch degrades to deterministic (`core/judgement/registry.py`).
- **Retention & erasure** — per-tenant retention windows purge old operational AI inputs/outputs; a
  full offboarding purges a tenant's data while retaining the immutable audit trail
  (`db.repository.enforce_retention` / `purge_tenant`; `docs/…` + `tests/test_compliance_controls.py`).
- **Secrets** — never sent to the model; connector credentials are encrypted at rest; logs are
  secret/PII-redacted (`core/secrets/`, `core/observability.py`).

## 8. Known limitations (state plainly to clients)

- The AI tier's quality depends on the model and prompt; it is monitored (§6) but not guaranteed —
  which is exactly why the deterministic floor exists.
- OwlSOC triages/investigates; it does not detect (that is the client's SIEM) and does not
  autonomously contain.
- Calibration evidence is from a **30-case** labelled set on **synthetic/illustrative** data; it is
  indicative, not a statistical guarantee across every client environment.
- This card describes **technical controls**; the AIMS policies, risk assessment, impact assessment
  and management review that ISO 42001 also requires are a separate governance effort (not code).
