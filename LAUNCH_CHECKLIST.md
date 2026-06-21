# LAUNCH_CHECKLIST.md — OwlSOC pre-client launch

The bar for connecting the first paying client. Each item is **ticked** (✅), **flagged** (⚠️),
or **blocked** (❌) with a one-line reason + a pointer to the source of truth. No item is "looks
fine" — every state has a verifiable artefact.

Update this document before every new client connection.

## Quality of judgement

- [x] ✅ Labelled set exists (≥ 30 cases, balanced) — `eval/cases.py`, 15 TP / 10 FP / 5 uncertain.
- [x] ✅ Harness runs the labelled set end-to-end — `eval/harness.py`; outputs
  `eval/eval_results.json` and `eval/eval_summary.json`. Reproducible:
  `REPLAY_MODE=true uv run python -m eval.harness`.
- [x] ✅ Deterministic-tier results captured in `EVAL_REPORT.md`.
- [ ] ❌ **LLM-tier eval not yet run.** Requires real `ANTHROPIC_API_KEY` + spend cap. Harness is
  now ready: per-call token usage capture in `ClaudeProvider`, £ cost accounting via
  `core/judgement/pricing.py`, `--preflight` and `--cap-gbp` safety flags in `eval/harness.py`,
  grader / calibration / cost / LLM-vs-deterministic regression metrics. Runbook is in
  `LLM_EVAL_REPORT.md` § "How to run the LLM-tier eval (the human's runbook)". Output goes to
  `eval/llm_eval_results.json` + `eval/llm_eval_summary.json` + `eval/llm_eval_regression.json`.
- [ ] ❌ **FP rate currently 20% (bar ≤ 15%).** The two mis-escalations are admin-identity
  cases (`fp-17`, `fp-23`); the LLM tier + feedback loop are designed for exactly these. Re-run the
  eval with `--provider claude` and verify the rate drops below 15% before any client.
- [x] ✅ Recall on TPs at 100% with zero missed Criticals (deterministic tier).
- [x] ✅ Uncertain cases held at P3/P4 (5/5); none force-guessed.
- [x] ✅ Time-to-verdict P95 < 120 s (deterministic P95 = 56 ms; LLM tier pending).
- [ ] ⚠️ **Calibration of `is_true_positive` / `confidence`** — pending LLM-tier run; the
  deterministic tier doesn't emit these by design.
- [ ] ⚠️ **Grounding integrity** — Phase 5 enforces it structurally, but the harness should
  validate it per-case as a hard metric.

## Five canonical scenarios read as analyst-grade

(Walked through in `EVAL_REPORT.md` § "Five canonical scenario walkthroughs".)

- [x] ✅ `tp-02-impossible-travel-admin` — clear, pivotable, escalation-ready.
- [x] ✅ `tp-12-ransomware-precursor` — clear summary, three grounded evidence items, P1 critical.
- [ ] ⚠️ `fp-17-admin-bulk-operation` — deterministic alone gets it wrong (P2). Needs the LLM
  tier or one round of feedback to suppress. **Demo-blocker** for the FP demonstration scenario.
- [ ] ⚠️ `fp-23-routine-admin-login-known-country` — same as above.
- [x] ✅ `un-26-cold-start-first-sign-in` — correctly held at P3.

## Live shakedown (real Sentinel)

- [ ] ❌ Not executed. `LIVE_SHAKEDOWN.md` is the runbook + the report template to fill in.
- [ ] ❌ Normalisation gaps from live data closed.
- [ ] ❌ Cost per case (Anthropic) measured and within an economically viable range.
- [ ] ❌ Kill-switch + circuit breaker + degrade exercised against real provider throttling.

## Security audit (`SECURITY_AUDIT.md`)

- [x] ✅ Audit produced (`SECURITY_AUDIT.md`) — adversarial, role-based, every finding has a
  file:line or runnable proof.
- [ ] ❌ **F-01 (High)** race condition in `approve_action` — fix with a conditional UPDATE +
  RETURNING claim. **Hard blocker** for any tenant with write grants.
- [ ] ❌ **F-02 (High)** portal Next.js 14.2.35 has 7 known CVEs — upgrade required.
- [ ] ⚠️ **F-03 (Medium)** open redirect on `/login?next=` — validate same-origin relative paths.
- [ ] ⚠️ **F-04 (Medium)** threat-intel egress gated on the wrong setting — split per-tenant TI
  flag from judgement provider destination.
- [ ] ⚠️ **F-05 (Medium)** JWT secret length / algorithm allow-list not enforced at startup.
- [ ] ⚠️ Low-severity items F-06 / F-07 / F-08 / F-09 — non-blocking but track in the backlog.

## Operations

- [ ] ❌ Postgres backups + restore drill — not executed in this environment.
- [ ] ❌ Monitoring / alerting on the API (5xx rate, latency, queue depth, audit-log writes,
  circuit-breaker state, degraded count).
- [ ] ❌ On-call rotation + escalation paths documented.
- [x] ✅ Kill-switch exists (`RESPONSE_KILL_SWITCH`) and is verified by
  `tests/test_respond_api_e2e.py::test_kill_switch_halts_execution`.
- [ ] ❌ Kill-switch drill — flip in staging, observe behaviour, confirm recommendations keep
  flowing.

## Runbooks

- [ ] ❌ **Provider outage** runbook — what the on-call does when the audit log fills with
  `degraded` / `circuit_opened`. (Spec: nothing dropped, every case still scored, alert the
  client about degraded coverage if the outage exceeds N hours.)
- [ ] ❌ **Connector failure** runbook — what to do when ingest stops. Pointer to vendor status,
  rotation of the read-only credential, backfill strategy.
- [ ] ❌ **False-positive escalation** runbook — how an analyst marks a case FP via the portal,
  what the feedback signal does on the next run, when to override at the rules level.
- [ ] ❌ **Missed-TP disclosure** runbook — what the client communication is when OwlSOC misses a
  case and the client catches it later. Honesty + corrective action.

## Compliance & legal

- [x] ✅ Per-tenant data residency (the engineering surface) — verified in
  `tests/test_providers_residency.py`.
- [ ] ⚠️ Per-tenant DPA / contract language matching the residency choice (Anthropic /
  Azure-tenant / Microsoft Copilot / self-hosted) — legal/sales artefact, not engineering.
- [ ] ⚠️ Audit-log retention period agreed with the client + documented.
- [ ] ⚠️ Right-to-be-forgotten path for client users (delete identity from baselines on
  request) — design exists at the schema layer (RLS-isolated, per-tenant), the operational
  runbook does not.

## Sign-off

OwlSOC is ready to connect the first paying client when:

1. Every ❌ above is ✅.
2. The LLM-tier eval has been run and `EVAL_REPORT.md` shows FP rate ≤ 15% AND missed-Critical = 0.
3. The live shakedown ran for ≥ 72 h with no stop-condition triggered.
4. F-01 and F-02 from `SECURITY_AUDIT.md` are remediated and re-verified.
5. Backups, monitoring, on-call, and kill-switch drills have each been exercised at least once.

A separate written go/no-go decision lives at the bottom of this file (today: **NO-GO** — the
items above are not yet all met). Update on every change of state.
