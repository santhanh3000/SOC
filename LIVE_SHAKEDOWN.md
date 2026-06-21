# LIVE_SHAKEDOWN.md — DeOwl real-Sentinel shakedown (status + runbook)

## Status

**NOT EXECUTED in this environment.** This step requires:

1. A real Azure Sentinel workspace (your own / a sandbox tenant — not a paying client).
2. An Anthropic API key with a spend cap.
3. A 24–72 h observation window with someone watching the audit log and the case stream.

None of those exist inside the audit/eval environment that produced `EVAL_REPORT.md`. This file is
the runbook the human must execute, plus the format the resulting findings should land in.

## Goals of the shakedown (recap)

- Confirm the live Sentinel connector authenticates and pulls without error over 24–72 h.
- Surface payload shapes the **normalizer didn't expect** — real Sentinel data is messier than
  fixtures. Every unexpected field becomes a normalization gap.
- Sanity-check that triage / investigation / report outputs on live alerts read as **coherent**
  — qualitative, looking for obviously-wrong verdicts you would not put in front of a client.
- Measure: real-world **time-to-verdict**, **token cost per case** (Anthropic usage),
  **error rate** (audit-log "degraded" / failed alerts / failed normalisations).
- Verify the audit log captures everything, the **kill-switch** halts execution while
  recommendations keep flowing (Phase 8), and the resilient seam's **circuit breaker** trips and
  recovers when the LLM provider is briefly throttled.
- **No write/response connectors wired during this run** — recommendation-only.

## Pre-flight checklist (DO NOT START WITHOUT THESE)

- [ ] Sentinel app registration created with **read-only** `Log Analytics Reader` /
      `Microsoft Sentinel Reader` role on the workspace; client secret stored in env.
- [ ] `AUTH_JWT_SECRET` set (≥ 32 random bytes).
- [ ] `ANTHROPIC_API_KEY` set with a hard spend cap on the Anthropic side ($25 or less for the
      shakedown).
- [ ] Postgres provisioned, migrations applied; running as the least-privilege
      `aisoc_app` role.
- [ ] `RESPONSE_KILL_SWITCH=true` for at least the first 24 h (recommendation-only is the floor —
      explicitly disable execution).
- [ ] Per-tenant write grants are **all false** (default-deny is the spec, double-check).
- [ ] No `client_approver` tokens exist; only operator tokens. No write controls in the portal can
      be triggered until the kill-switch is lifted.
- [ ] `LOG_LEVEL=INFO` so degraded / resilience / TI-egress events surface in stdout.
- [ ] On-call escalation: someone knows where the audit log is and what `degraded=true` means.

## The runbook

### Hour 0: smoke

```bash
# 1. Start the API + portal
uv run uvicorn api.main:app --host 0.0.0.0 --port 8000 &
cd portal && API_BASE_URL=http://localhost:8000 npm run build && npm run start &

# 2. Sign in to the portal as an operator (mint a token + paste it on /login).
AUTH_JWT_SECRET=$SECRET uv run python -m api.token --role operator --subject ops > /tmp/op.jwt

# 3. Trigger one ingest by hand and watch the audit log.
curl -s -X POST localhost:8000/v1/ingest/sentinel \
  -H "Authorization: Bearer $(cat /tmp/op.jwt)" \
  -H "content-type: application/json" \
  -d '{"tenant_id":"shakedown"}'

# 4. Confirm the audit log captured ingest_triggered + alert_ingested + (later) triage_run.
curl -s -H "Authorization: Bearer $(cat /tmp/op.jwt)" localhost:8000/v1/audit | jq '.items[].action'
```

If anything 5xx's or stalls at hour 0, **stop** and fix.

### Hours 1–24

- Trigger ingest + triage once an hour (cron or a loop).
- Sample 10 cases from the portal each hour and qualitatively rate them on the
  EVAL_REPORT.md walkthrough checklist (summary readable? next-steps specific? pivot IDs present?
  ATT&CK plausible? timeline grounded?).
- Capture per-case token cost from Anthropic console; compute median / P95 / max / total.
- Watch for these audit actions and tally them:
  - `degraded` — provider failures (timeout / unavailable / invalid output).
  - `circuit_opened` / `circuit_closed` — resilience seam tripping.
  - `residency_blocked` — should be **zero** for a tenant configured for `claude`.
  - `ti_egress` — should only appear if you configured TI egress; otherwise `ti_local_only`.

### Hours 24–72

- Lift the kill-switch in a controlled window:

  ```bash
  RESPONSE_KILL_SWITCH=false  # restart API
  ```

- Grant **one** reversible action type (e.g. `isolate_host`) to the shakedown tenant via
  `PUT /v1/tenants/shakedown/response-grants`.
- Approve one recommended action **as an operator** with explicit double-look and verify:
  - the write connector simulates (`simulated: true` in the result),
  - the audit log has `action_approved` then `action_executed`,
  - the case status flips to `done`,
  - **the action did not double-execute** if you submit the approve twice.
- Repeat with `confirm=true` for one non-reversible action type to exercise that path.

### Stop conditions (kill the shakedown immediately if any of these happen)

- A confirmed-malicious case lands at **P3 or P4** (missed-TP). Document, capture inputs.
- A confirmed-benign case lands at **P1**, repeatedly, with no path through feedback to suppress.
- An action **executes twice** for one approval (the F-01 race).
- The audit log shows a row with no actor or `actor=` containing untrusted input.
- The portal makes any non-API network call (sanity check the browser network panel).

## Output to produce after the shakedown

Replace this section with the actual observations:

```
### Connector
- Auth: <ok | refused | throttled>
- Ingest cadence: <alerts/hour> over <window>
- Normalisation gaps found: <count, with examples>

### Quality (sampled, n=__)
- Coherent verdicts: __ / __
- Pivot IDs present: __ / __
- Reports analyst-grade as-is: __ / __

### Cost & latency (Anthropic)
- Tokens per case: median __, P95 __, max __
- $ per case: median __, P95 __, max __
- Time-to-verdict: median __, P95 __, max __

### Safety
- degraded events: __
- circuit_opened / closed: __ / __
- residency_blocked: __ (target 0)
- Containment double-act observed: yes / NO
- Kill-switch exercised: <how/when>
- Reversible action approve → execute → simulated result: <ok | issue>
- Non-reversible action double-confirm: <ok | issue>

### Normalisation gaps to close (file these as tickets)
- <gap 1 + sample payload>
- <gap 2 + sample payload>

### Go / No-go for first paying client
- <one of: go / no-go + reasons>
```

## Until this runs

The product's safety surface has been tested in unit tests + the labelled eval + the security
audit, but **DeOwl has not yet seen real Sentinel data**. Treat the shakedown as a non-negotiable
prerequisite for the first paying client — the unit tests prove the mechanics, the labelled eval
proves the judgement on synthetic shapes, but only a real workspace proves the normaliser doesn't
break on the messy payloads no fixture predicted.
