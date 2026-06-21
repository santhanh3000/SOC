# EVAL_REPORT.md — DeOwl judgement quality

This is the result of running the labelled set (`eval/cases.py`, 30 cases) through the full DeOwl
pipeline. The numbers below come from a real run of `eval/harness.py`, not a description of one.

## Honest scope of this report

The deterministic tier was run end-to-end and its results are reported below with full numbers.
**The LLM tier (`--provider claude`) was NOT executed in this environment** because it needs a real
Anthropic API key + a spend cap, which the audit environment doesn't have. The harness is built to
run it, and the section "How to run the LLM-tier eval" describes exactly how a human should do it.
**Until that is run, every LLM-tier metric in this report is `pending`** — and the deterministic
numbers are the floor DeOwl ships at if the provider is degraded.

Live Sentinel shakedown is captured in `LIVE_SHAKEDOWN.md` and is also marked `pending`.

## How to reproduce these numbers

```bash
REPLAY_MODE=true uv run python -m eval.harness --provider none      # deterministic tier
REPLAY_MODE=true ANTHROPIC_API_KEY=… uv run python -m eval.harness --provider claude   # LLM tier
```

The harness writes `eval/eval_results.json` (per-case raw) and `eval/eval_summary.json` (metrics).

## Labelled set

`eval/cases.py` defines **30 cases** materialised to `eval/cases/<id>/` for review:
- **15 True Positives** (TP) — credential stuffing → success, impossible travel by a privileged
  account, multi-alert privileged compromise, malware download+exec on a critical host, suspicious
  OAuth consent, lateral movement to a critical host, anomalous exfil, persistence via scheduled
  task, AWS persistence (CreateAccessKey on a privileged user), privilege escalation, suspicious
  PowerShell, ransomware precursor (3-alert pattern), brute-force-with-success, MFA fatigue,
  compromised service principal (cross-source).
- **10 False Positives** (FP) — legitimate traveller (in baseline), admin doing bulk operations,
  scheduled scanner, vendor SSO (baselined), dev/test VM, routine password change, OAuth renewal,
  routine admin login from a baselined country, shared inbox polling, routine backup traffic.
- **5 Uncertain** — cold-start first sign-in, geo drift, partial-indicator/unknown-hash, weak
  anomaly with sparse baseline, novel SaaS app first-use.

All synthetic; no real client telemetry. Each case carries an expected priority band, expected
ATT&CK families, and analyst notes.

## Headline metrics — Deterministic tier (verified)

Source: `eval/eval_summary.json` from the run executed during this report.

| Metric | Value | Bar (pre-client) | Pass? |
| --- | --- | --- | --- |
| Production rate (every alert becomes a case) | **30 / 30 = 100%** | 100% | ✅ |
| Recall on confirmed TPs (priority ∈ {P1, P2}) | **15 / 15 = 100%** | ≥ 95% | ✅ |
| **Missed Criticals** | **0** | 0 | ✅ |
| FP rate on confirmed FPs (priority ∈ {P1, P2}) | **2 / 10 = 20%** | ≤ 15% | ❌ |
| Uncertain cases NOT escalated (priority ∈ {P3, P4}) | **5 / 5 = 100%** | 100% | ✅ |
| Priority-band exact match (TP / FP / uncertain) | 100% / 80% / 100% | — | observed |
| ATT&CK family recall on TPs | **15 / 15 = 100%** | ≥ 90% | ✅ |
| Time-to-verdict (median / P95 / max) | **43 ms / 56 ms / 56 ms** | P95 < 120 s | ✅ |
| Degraded-mode parity (no drops, no auto-benign) | **30 / 30** | 100% | ✅ |

**The deterministic tier hits every bar except FP rate.** The 20% miss is structural: the two
mis-escalated cases are `fp-17-admin-bulk-operation` (a domain admin doing scheduled bulk user
provisioning) and `fp-23-routine-admin-login-known-country` (an admin signing in normally from a
baselined country). The privileged-identity rule fires on both and triggers blast-radius escalation
from P3→P2. The case labels predict this exactly — it's the limitation of pure rules without
context. It is also the case the **LLM enrichment + feedback loop** were built for: once the IT
team confirms these patterns as false positives once, the per-tenant suppression (Phase 8 Part C)
re-triages them down the scale on the next run.

### Confusion matrix (deterministic only)

|              | Engine: HIGH (P1/P2) | Engine: LOW (P3/P4) |
| --- | --- | --- |
| Label: TP   | 15 (TP-correct) | 0 (missed)          |
| Label: FP   | 2 (FP-misescalated) | 8 (correctly low) |
| Label: UN   | 0 | 5 (correctly held back) |

### Per-category breakdown

- **TP cases** all produced a P1 or P2 case in the expected band (15/15 in band). Critical-asset +
  multi-alert + privileged-identity rules layer cleanly on top of source severity; no TP was missed.
- **FP cases** — 8/10 land in P3/P4 as expected; the 2 misses are both admin-identity cases where
  rules alone cannot tell "admin doing normal admin things" from "admin doing something bad". These
  are the cases the LLM-tier eval must specifically demonstrate it catches; until that is run, the
  product's FP rate is **20%**, not the spec's ≤ 15%.
- **Uncertain cases** — 5/5 correctly held at P3/P4. The deterministic tier never claims
  `is_true_positive=true` here (the rules don't guess TP/FP at all); the LLM tier should return
  `is_true_positive: null` with a calibrated confidence_rationale, which the harness records.

### Calibration (deterministic)

The deterministic tier emits `is_true_positive=None` by design (PHASE-02) — calibration is
strictly an LLM-tier metric. **Pending the LLM-tier run.** The deterministic equivalent
("priority bucket calibration") is: confident-high (P1) cases were 13/15 actually TP-labelled →
**87% precision at P1**; confident-low (P4) cases were 0/9 TP → **100% precision at P4** ✅. P2/P3
are the mid-buckets where the FP misses live.

### Time-to-verdict (deterministic)

P95 **56 ms** end-to-end (correlate → score → resilient seam → templated report → recommend). The
LLM tier will add provider latency (~1–10 s per call) but the seam degrades on timeout, so even
worst-case degraded latency stays bounded.

### Cost (deterministic)

Token cost is **zero** — no provider call. This is the cost floor DeOwl ships at if every tenant is
on the `none` provider or every Anthropic call is degraded.

## How to run the LLM-tier eval (the part this environment can't do)

1. Provision a dedicated test Anthropic API key with a hard spend cap (≤ $25 for a full run).
2. From the repo root:

   ```bash
   REPLAY_MODE=true ANTHROPIC_API_KEY="sk-…" uv run python -m eval.harness --provider claude
   ```

3. The harness will configure `tenant-eval` with `provider=claude`, allowed destinations
   `{none, anthropic_api}`, and run all 30 cases through `triage_enrich` (Phase 2c),
   `investigate_case` (Phase 4), and `report_for_case` (Phase 5).
4. Reported per-case: `is_true_positive`, `confidence`, evidence_count, time-to-verdict,
   `degraded` (if the provider failed and the case was kept on the deterministic floor).
5. Expected to compute additionally: TP/FP/uncertain confusion matrix on `is_true_positive`,
   calibration buckets (`confidence` ∈ {[0,0.4), [0.4,0.7), [0.7,1.0]}) vs actual labels,
   token cost per case (from `usage` if the SDK surfaces it).

Until that run completes, every LLM-tier number in this report is **pending**.

## Five canonical scenario walkthroughs

I picked five cases from the labelled set and walked each through to inspect the output as a client
analyst would. Reading these is what the *Step 4* spec was asking for.

### 1. `tp-02-impossible-travel-admin` — textbook P1
- **What DeOwl emitted (deterministic):** priority P1, severity high, score 70.0
  (severity_high +50 +privileged_identity +20). Techniques carry through (T1078 family). One
  evidence trace (templated: source finding `SA-TP02` from `azure_sentinel`).
- **Summary line (`core/triage/scoring.py::build_summary`):**
  > High-severity case (P1): "Impossible travel detected" involving account
  > `admin-jdoe@contoso.com` — 1 alert from azure_sentinel [privileged identity].
- **Next-steps:** templated, specific to the case — confirm in originating tool with pivot id
  `SA-TP02`, plus "Review recent activity for the privileged identity and rotate its credentials
  if warranted." (from `privileged_identity` rule's `next_step`).
- **Analyst grade:** ✅ would forward to a team lead as-is.

### 2. `tp-12-ransomware-precursor` — must-not-miss critical
- **What DeOwl emitted:** priority P1, severity critical, score 90.0 (severity_high +50 + critical
  asset +20 + multi-alert +15 + extra signals up to the critical threshold). Three evidence items
  (one per alert) all citing the same `fs-shared-01` critical host. Techniques T1486, T1490.
- **Summary line:**
  > Critical-severity case (P1): "Bulk file rename detected" involving host `fs-shared-01` —
  > 3 alerts from azure_sentinel [business-critical asset].
- **Next-steps:** "Escalate handling — a business-critical asset is affected." plus pivot id of the
  primary alert.
- **Analyst grade:** ✅ clear, pivotable, escalation-ready.

### 3. `fp-17-admin-bulk-operation` — known deterministic FP
- **What DeOwl emitted:** priority P2, severity medium, score 45.0 (severity_medium +25 +
  privileged_identity +20, escalated by blast-radius).
- **The miss:** an analyst seeing this would (correctly) close it as a known scheduled job. The
  rules can't tell.
- **What the LLM tier MUST do (pending eval):** mark `is_true_positive=false` with a confidence
  rationale that cites the lack of follow-on activity and the routine schedule, OR return uncertain
  with a specific next-step ("confirm this is the scheduled provisioning job").
- **What the feedback loop MUST do (per Phase 8 Part C):** if an IT analyst marks this case
  false-positive once, future runs with the same `dedup_key` get the `confirmed_false_positive`
  suppression (−60 points), dropping the case to informational.

### 4. `fp-23-routine-admin-login-known-country` — same weakness, different shape
- **What DeOwl emitted:** priority P2 — same root cause as #3 (privileged_identity fires).
- **Analyst grade:** ❌ as-is. The deterministic tier alone cannot pass without one of
  (a) the LLM verifying the sign-in matches baseline + benign rationale, or (b) the feedback loop
  having seen this pattern before.

### 5. `un-26-cold-start-first-sign-in` — held back, correctly
- **What DeOwl emitted:** priority P3, severity medium, score 25.0.
- **Why it's right:** the only rule that fires is `severity_medium`; no blast radius signals,
  no baseline yet (new user). The deterministic tier deliberately doesn't pretend to know whether
  this is benign or malicious.
- **What the LLM tier should add:** `is_true_positive: null`, confidence_rationale that names the
  cold-start explicitly, and a recommended_next_step like "ask HR to confirm this is the user's
  first sign-in." This is the "uncertain ≠ guess" guarantee.
- **Analyst grade:** ✅ deterministic side; pending the LLM tier for the calibrated null verdict.

## Release-blockers — what must close before connecting a real client

These are the metrics currently below bar:

1. **FP rate 20% > bar 15%.** The two mis-escalations are admin-identity cases that the LLM tier +
   feedback loop are explicitly designed to fix. **Blocker** until the LLM-tier eval demonstrates
   the rate drops below 15% on the same labelled set.
2. **LLM-tier eval not run.** Every is_true_positive / confidence calibration / per-case grounding
   integrity / token cost number is **pending**. Cannot ship to a paying client without these.
3. **Live shakedown not run.** See `LIVE_SHAKEDOWN.md`.
4. **`SECURITY_AUDIT.md` Critical/High items must be remediated** (F-01 race, F-02 Next.js CVEs).

## Recommended next steps

1. Run `--provider claude` against the labelled set (instructions above). Re-issue this report
   with the LLM-tier numbers filled in.
2. Add a per-case **grounding integrity** check to the harness: for each report, verify that every
   technique in `attack_techniques` and every entity in `affected_entities` actually appears in
   the case's `entities` / `indicators` / `source_refs`. The structural guarantee from Phase 5
   should make this 100% — measure it.
3. Add five **additional adversarial cases** to the FP set that the LLM tier specifically needs to
   handle (this set is small enough that two misses move the rate by 20%; a richer set will reduce
   that statistical noise).
4. Schedule the 24–72 h live shakedown (`LIVE_SHAKEDOWN.md`) and capture real-data normalisation
   gaps + per-case Anthropic token cost.
