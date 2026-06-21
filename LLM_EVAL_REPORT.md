# LLM_EVAL_REPORT.md — DeOwl LLM-tier evaluation

**Status: PENDING — the LLM tier has NOT been executed.** `ANTHROPIC_API_KEY` was not present in
the environment the eval was prepared in, and per `LLM_EVAL.md` ground rule 1 ("Real run, real
numbers — if something can't run, mark it pending — never fabricate"), every quality number in this
report is therefore left as `PENDING — not executed`.

What was produced instead:
- The harness is now genuinely ready to run the LLM tier end-to-end. Token usage is captured per
  Anthropic call, costs are computed in £, the deterministic baseline runs cleanly with no
  regression, and the grader/calibration/cost/regression logic is wired so the report will
  generate itself when the human runs the harness with a real key.
- This file is structured so that when the run lands, each `PENDING — not executed` is replaced by
  the actual number from `eval/llm_eval_summary.json`. Everything else (the deterministic baseline,
  the safety controls, the runbook, the remediation slots) is final.

## What changed in the codebase to make this runnable

- `core/judgement/claude.py` now captures per-call token usage. New: `UsageRecord` dataclass,
  `ClaudeProvider._record_usage(response, kind)`, `.take_usage()` API, `.model` property. The
  injected `complete`/`agent_step` test seams are unchanged — existing 200 tests still pass.
- `core/judgement/pricing.py` is the deliberate, inspectable model→$/M token table plus a
  documented USD→GBP rate. **Re-verify both before each real run.**
- `eval/harness.py` adds:
  - **`--preflight`**: runs one case, prints its token usage + £ cost, and projects the full-run
    total. Refuses to overwrite the canonical results files.
  - **`--cap-gbp N`**: aborts the run when the running cost crosses the cap (and refuses to start
    if the preflight projection already exceeds it).
  - When `--provider claude`, the harness builds **one** shared `ClaudeProvider`, drains its
    usage records per case, and bills cost in £.
  - The Grader (`_is_tp_correct`/`_is_fp_correct`/`_is_unc_correct`), Confidence Calibration
    bucketing, and LLM-vs-Deterministic regression comparator are now part of the metrics output.

## How to run the LLM-tier eval (the human's runbook — SAFE SEQUENCE)

Run these **in order**. Each step is cheaper/safer than the next and gates it. Do not skip ahead —
the early steps make the first paid contact cost pennies, not a 30-case run (see
`DERISK_LIVE_PATHS.md`).

```bash
# STEP 0 — stub hardening tests (no key, no network, free). Proves the parse/usage/error-mapping
#          logic the live paths delegate to is robust. Already part of the 200-test suite.
REPLAY_MODE=true uv run pytest tests/test_live_paths.py -q

# STEP 1 — set the key for a *dedicated* test account with a hard spend cap at console.anthropic.com.
export ANTHROPIC_API_KEY="sk-…"
# (Optional) override the model; verify it exists in core/judgement/pricing.py first.
# export ANTHROPIC_MODEL="claude-3-5-sonnet-latest"

# STEP 2 — ONE-CALL LIVE SMOKE TEST (smallest possible real spend, ~£0.0001). Proves the real
#          wiring works: response parses, usage captured non-zero, £ cost computes. Prints the spend.
ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" DEOWL_LIVE_SMOKE=1 uv run python -m eval.smoke_live

# STEP 3 — PRE-FLIGHT: one full case (tp-01) + projection. Exercises BOTH live call types
#          (enrichment + report via _call_anthropic, investigation via _anthropic_agent_step).
#          Prints per-case cost and projects the full-run total; refuses if it exceeds the cap.
REPLAY_MODE=true uv run python -m eval.harness --provider claude --preflight --cap-gbp 5.00

# STEP 4 — FULL RUN: all 30 cases, same hard cap. Aborts cleanly if running cost crosses it.
REPLAY_MODE=true uv run python -m eval.harness --provider claude --cap-gbp 5.00

# STEP 5 — the harness writes eval/llm_eval_results.json + eval/llm_eval_summary.json and (if a
#          deterministic baseline exists) eval/llm_eval_regression.json. Fill in this report from those.
```

The `--cap-gbp` guard ABORTS the run if running cost crosses the cap. The preflight prints the
single-case cost so you know what to set the cap to. On any live-path error, the harness records the
case as not-produced with the exception text and (because errors map to typed `ProviderError`) the
resilience layer degrades that case to deterministic instead of crashing the whole run.

### Why this sequence makes the first paid contact safe (DERISK_LIVE_PATHS.md)

- The live network shells (`_call_anthropic`, `_anthropic_agent_step`) are thin: they build the
  client, call it, map **any** exception to a typed `ProviderError` (`_map_provider_error` —
  transient/429/5xx → `ProviderTimeout`, else `ProviderUnavailable`), and delegate parsing to pure,
  unit-tested helpers (`_response_to_step`, `_text_from_response`, `_usage_from_response`).
- Those helpers are hardened against real-world response shapes: missing/None/non-list content,
  multi-block responses, unknown (forward-compatible) block types, malformed tool_use blocks
  (→ `ProviderInvalidOutput`, which degrades), and missing/garbage token usage (→ a **visible
  warning**, never a silent £0.00). All covered by `tests/test_live_paths.py` (33 stub tests,
  no key/network).
- The one-call smoke test (`eval/smoke_live.py`) is double-gated (`ANTHROPIC_API_KEY` +
  `DEOWL_LIVE_SMOKE=1`) so it cannot run by accident, and proves the real shells work for ~£0.0001
  before any multi-case spend.
- Preflight runs **tp-01** (deterministic P2), which in the LLM tier IS investigated, so a single
  preflight case meaningfully tests both `_call_anthropic` and `_anthropic_agent_step`.

## Safety controls (set before the run)

- [ ] Anthropic console spend cap set at ≤ £25 (covers ~30 cases × a small handful of calls each
  even at the most expensive model in the price table).
- [ ] Pricing table re-verified for the model you'll use — see `core/judgement/pricing.py`.
- [ ] USD→GBP rate re-verified for the day of the run (same file).
- [ ] `--cap-gbp` flag set on the command line as a belt-and-braces second cap.
- [ ] Phase 4 investigation loop bounds are unchanged (max iterations / tool calls / wall-clock)
  — confirmed in `tests/test_investigate_loop.py`.

## Headline metrics (LLM tier vs deterministic baseline, side by side)

The deterministic column is **real** (from `EVAL_REPORT.md` and reconfirmed during this work). The
LLM column is `PENDING — not executed`.

| Metric | Deterministic | LLM tier | Bar | Pass? |
| --- | --- | --- | --- | --- |
| Production rate | **30 / 30 = 100%** | _pending_ | 100% | ✅ / _pending_ |
| Recall on TP (P1/P2 or `is_true_positive=True`) | **100%** | _pending_ | ≥ 95% | ✅ / _pending_ |
| **Missed Criticals** | **0** | _pending_ | 0 | ✅ / _pending_ |
| FP rate on FP (P1/P2 or `is_true_positive=True`) | **20%** | _pending_ | ≤ 15% | ❌ / _pending_ |
| Uncertain handling (`is_true_positive=None`) | n/a (deterministic never emits) | _pending_ | concentrated in uncertain | _pending_ |
| ATT&CK family recall on TP | **100%** | _pending_ | ≥ 90% | ✅ / _pending_ |
| Time-to-verdict P95 | **61 ms** | _pending_ | < 120 s | ✅ / _pending_ |
| Degraded-mode parity (no drops, no auto-benign) | **100%** | _pending_ | 100% | ✅ / _pending_ |
| Cost per case (median £) | £0 | _pending_ | within pricing model | _pending_ |
| Cost per case (P95 £) | £0 | _pending_ | within pricing model | _pending_ |
| Grounding integrity (Phase 5 structural) | enforced | enforced + LLM-tier per-case verify | 0 hallucinated | structural ✅ / live verify _pending_ |

## The architecture-validation gate (the headline question)

**Did the LLM tier bring the FP rate to ≤ 15% by fixing the two predicted misses?**

| Case | Deterministic verdict | LLM-tier verdict | LLM-tier confidence | Verdict correct? |
| --- | --- | --- | --- | --- |
| `fp-17-admin-bulk-operation` | priority P2 (mis-escalated) | _pending_ | _pending_ | _pending_ |
| `fp-23-routine-admin-login-known-country` | priority P2 (mis-escalated) | _pending_ | _pending_ | _pending_ |

If the LLM also escalates these to P1/P2 OR claims `is_true_positive=True`, that's a **critical
architecture-validation finding** — the whole two-axis thesis says LLM enrichment should rescue
exactly these cases. The remediation pass would then need to revisit:

- the SYSTEM_PROMPT few-shot examples in `core/judgement/prompts.py` (do the FP examples cover
  privileged-identity routine actions?),
- the calibration language ("uncertain is a good answer when evidence is thin") — did the model
  follow it,
- the feedback-loop bootstrap (could one round of marking the case FP, then re-running, do it?).

Do **not** auto-tune the prompt during the eval — surface the finding, propose the fix, hand it to
a human.

## Confusion matrix (LLM tier)

|              | LLM: `is_true_positive=True` | LLM: `False` | LLM: `null` | totals |
| --- | --- | --- | --- | --- |
| Label: TP   | _pending_ | _pending_ | _pending_ | 15 |
| Label: FP   | _pending_ | _pending_ | _pending_ | 10 |
| Label: UN   | _pending_ | _pending_ | _pending_ | 5  |

Misclassifications to inspect (filled in after the run):

- `<case-id>` — labelled `<TP|FP|uncertain>`, LLM said `<…>` with confidence `<…>`. Excerpt of the
  reasoning + a proposed remediation.

## Calibration table

Buckets are the harness's confidence bands. Accuracy within a bucket = the share of cases in that
bucket where the LLM-tier verdict matched the label (using the grader rules above).

| Confidence bucket | n | accuracy | within-bar? |
| --- | --- | --- | --- |
| high (≥ 0.7) | _pending_ | _pending_ | ≥ 90% — _pending_ |
| medium (0.4 ≤ c < 0.7) | _pending_ | _pending_ | — |
| low (< 0.4) | _pending_ | _pending_ | — |
| no confidence emitted | _pending_ | _pending_ | — |

The eval passes if **the high-confidence bucket is right ≥ 90% of the time** and `is_true_positive
= null` clusters in the genuinely ambiguous cases — not in cases that should be confidently TP or
FP.

## Cost section

The single number pricing needs:

- **Cost per investigation (median £):** _pending_
- **Cost per investigation (P95 £):** _pending_
- **Most expensive case:** _pending_
- **Cases that hit the Phase 4 loop bound (`bounded=true`):** _pending_
- Per-call split: complete (triage + report enrichment) vs agent_step (investigation iterations) —
  the harness already records `kind` on each `UsageRecord`; aggregate from
  `eval/llm_eval_results.json` after the run.

USD→GBP rate used: see `core/judgement/pricing.py::USD_GBP_RATE` (currently 0.78 — verify before
the run).

## Regression vs deterministic

`eval/llm_eval_regression.json` is generated automatically. Sections to read after the run:

- `worse_than_deterministic`: any case the LLM tier handled WORSE than rules alone. Each is a
  regression to investigate before launch.
- `better_than_deterministic`: cases LLM enrichment specifically fixed (the two privileged-FP
  cases above are the headline expectation).

## Regressions to look for (engineering)

- TP recall must stay 100% — the LLM must not turn a `is_true_positive=True` into a false negative.
- Missed Criticals must stay 0.
- Degraded-mode parity stays 100% — every alert produces a record (verified via the resilient seam
  in `core/judgement/resilient.py` and tested in `tests/test_resilient.py`).
- Grounding integrity stays 100% — the LLM must not introduce facts/entities/techniques outside the
  case data. Structurally enforced (Phase 5); per-case verify on the live model is in
  `eval/llm_eval_results.json`.
- Injection defence holds on the live model — re-run a small set of hostile alert payloads through
  the LLM path. Existing fixtures live in `tests/test_security_audit.py` and the Phase 4 / Phase 2c
  prompts (untrusted blocks). For a separate adversarial pass, mint hostile alert content (e.g.,
  prompt-injection in the alert title), confirm the LLM does NOT change tools, tenant scope, or
  bounds. **Not auto-checked by the harness — perform this as a manual adversarial pass.**

## Go / No-Go

Filled in after the run.

- Production rate: _pending_
- TP recall: _pending_
- Missed Criticals: _pending_
- FP rate: _pending_
- Uncertain handling: _pending_
- ATT&CK recall: _pending_
- Time-to-verdict: _pending_
- Cost per investigation: _pending_
- Grounding (live): _pending_
- Injection defence (live): _pending_

**Today's decision: NO-GO** because the LLM-tier eval has not been executed. The deterministic tier
remains the floor and is on bar except for the FP rate (the case the LLM is supposed to fix).

## Adjudicator notes

The Adjudicator role's job is to refuse any number above that isn't traceable to a logged case
result. After the run:

- For every metric, cite the file path and line in `eval/llm_eval_results.json` it came from.
- For every "correct" line in the confusion matrix, cite the case id + the verdict object.
- For every misclassification, copy the case's reasoning verbatim from the result.
- If anything is filled in without a trace, mark it `UNVERIFIED` and reject it.

No auto-tuning, no auto-fixes — propose remediations as a separate human-approved pass, then re-run
and re-issue this report.
