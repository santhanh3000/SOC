# Phase 2 — AI & alert testing

**Date:** 2026-12-05 · Branch `prelaunch-review` · Baseline `pre-launch-baseline`
Companions: `AUDIT.md` (Phase 1 findings), `REGIONAL_READINESS.md`, `PHASE1_LAUNCH_READINESS.md`.

Scope per the brief: AI/alert testing with sample alerts; multi-language, timezone and date-format
handling; regression-test cases; learning-phase documentation. **No fixes applied** — Phase 1's
approved-fix list is still open, and everything below is proposed.

---

## 1. Test results

| Suite | Before Phase 2 | After Phase 2 | Verdict |
|---|---|---|---|
| `pytest` | 517 passed | **535 passed, 3 xfailed** | +18 passing, 0 regressions |
| Deterministic eval (`--provider none`, ephemeral DB) | — | **reproduces the committed baseline exactly** | See §4 |
| `ruff` / `black` on new files | — | clean | — |

The 3 xfails are the three defects proved below. They are `strict=True`, so when a fix lands the test
XPASSes, strict mode converts that to a failure, and the person fixing it is told to remove the marker.
The suite therefore stays green today **and** cannot silently stay broken tomorrow.

New artifacts (all additive):
- `tests/test_i18n_timezone_handling.py` — 21 tests (18 pass, 3 xfail).
- `fixtures/i18n/` — 4 fixtures plus a README. Deliberately **outside** the replay path: replay globs
  `*.json` from the per-source directories only (`connectors/base.py:66`), so nothing here changes
  replay behaviour or any existing alert count. Adding these to `fixtures/sentinel/` would have.

---

## 2. Timezone & date-format findings

Every replay fixture carries a clean `Z`-suffixed UTC timestamp, so the happy path was the only path
ever exercised. That is why all of this was invisible.

### P2-01 — A timestamp with no offset aborts the entire tenant's triage run
**Severity: High** · `core/triage/correlate.py:71` · reproduced end to end

No normalizer coerces to UTC. `core/normalize/sentinel.py:113`, `core/normalize/events.py:31` and
`core/normalize/aws_securityhub.py:131` all do `datetime.fromisoformat(str(value).replace("Z","+00:00"))`
and return the result as-is. A value with no offset therefore yields a **timezone-naive**
`Alert.created_at`, and nothing downstream catches it: `core/schema/alert.py:37` is a plain `datetime`
with no `AwareDatetime` and no validator (there is no `tzinfo` check anywhere in `core/schema/`).

Note the asymmetry — the AWS *connector* does coerce (`connectors/aws_securityhub/connector.py:119-120`,
marked IB-01). The normalizers do not.

`_alert_time` is `alert.created_at or alert.received_at` (`correlate.py:43`). A **None** falls back to
`received_at`, which is always aware, so a *parse failure* is safe. A **naive value** is used directly,
and is not:

```
File "core/triage/correlate.py", line 109, in correlate
    if signals[i] & signals[j] and _within(times[i], times[j], window):
File "core/triage/correlate.py", line 71, in _within
    return abs((earlier - later).total_seconds()) <= window_seconds
TypeError: can't subtract offset-naive and offset-aware datetimes
```

**Trigger:** one alert with a naive timestamp and one with an aware timestamp that *share an
entity or indicator* (so the signal intersection passes and reaches the time check).
**Blast radius:** this is the core correlation path — no AI, no DB, no baseline involved. The
`TypeError` propagates out of `correlate` → `build_cases` → `triage_run` with no guard at
`core/triage/engine.py:179`, so the tenant's whole run aborts **before anything is persisted**. Not
degradation: total loss for that cycle.
**Why it is worse than one lost cycle:** nothing is persisted, so the offending alert is still in the
input on the next run, and `get_alerts(tenant_id, limit=1000)` has no triaged watermark (`AUDIT.md`
M15). For a low-volume SMB the alert will not age out of the newest-1000 window for a long time, so
one malformed timestamp can wedge a tenant's triage indefinitely.

**Fix:** a single `_coerce_utc` helper applied in the three normalizers — if `tzinfo is None`, attach
UTC (matching the connector's existing IB-01 behaviour); optionally also `astimezone(UTC)` so the
canonical model holds one shape. Additive, no behaviour change for already-aware inputs.
**Regression risk:** Low. Aware timestamps are untouched. Tests asserting a naive `created_at`
round-trip would change — the new test `test_a_missing_offset_produces_a_naive_canonical_timestamp`
pins today's behaviour precisely so the fix shows up as a one-line diff there.

### P2-02 — Activity hour is computed from the host's timezone
**Severity: Medium** · `core/baseline/deviation.py:78`

`min(moments).astimezone(UTC).hour` is correct for aware datetimes and silently wrong for naive ones —
`.astimezone()` on a naive value assumes the **host's local timezone**. The comment above it shows the
author was thinking about DB round-trip skew; the naive-input case is the gap. Measured, same alert:

| Host TZ | naive → hour | aware → hour |
|---|---|---|
| UTC | 22 | 22 |
| America/Los_Angeles | **5** | 22 |
| Asia/Tokyo | **13** | 22 |
| Asia/Kolkata | **16** | 22 |

`hour` feeds time-of-day anomaly scoring, so "logon at an unusual hour" is wrong by up to ±12h for any
tenant whose source omits offsets — and the wrongness depends on where the container happens to run,
so it changes if the deployment region moves. Closes with P2-01's coercion.

### P2-03 — Dedup bucketing is host-timezone-dependent
**Severity: Medium** · `core/triage/correlate.py:77`

`int(moment.timestamp() // bucket)` — `.timestamp()` on a naive datetime also interprets it as local
time. It does not raise, so the same alert lands in a different dedup bucket depending on host TZ,
meaning dedup can under- or over-merge across a region change. Closes with P2-01's coercion.

### P2-04 — Five real vendor formats silently become `created_at = None`
**Severity: Medium** · `core/normalize/sentinel.py:108-115` and the two sibling parsers

`_parse_time` catches `ValueError` and returns `None`. Measured against the production helper:

| Input | Result |
|---|---|
| `2026-05-21T22:11:09Z` | parses, aware |
| `2026-05-21T22:11:09+09:00` / `+05:30` / `+0900` | parses, aware (offset preserved) |
| `2026-05-21 22:11:09Z` (space separator) | parses, aware |
| `2026-05-21T22:11:09.1234567Z` (Azure .NET ticks, 7 digits) | parses, aware, truncated to µs |
| `2026-05-21T22:11:09` (no offset) | parses, **naive** → P2-01 |
| `2026-05-21T22:11:09.1234567` | parses, **naive** → P2-01 |
| `2026-05-21T22:11:09z` (lowercase) | **rejected → None** |
| `Thu, 21 May 2026 22:11:09 GMT` (RFC 1123) | **rejected → None** |
| `05/21/2026 22:11:09` | **rejected → None** |
| ` 2026-05-21T22:11:09Z ` (whitespace) | **rejected → None** |
| `1779746269000` (epoch millis) | **rejected → None** |

Degrading rather than raising is the right instinct — one bad field must not lose the alert — but it is
**silent**: nothing records that the timestamp was unparseable, so the alert simply drops out of the
timeline with no indication why. Lowercase `z` and surrounding whitespace are one-line wins
(`.strip()`, case-insensitive `Z`). Epoch-millis and RFC 1123 are real formats in webhook and
GuardDuty paths and need explicit branches.

**Fix:** normalise the input (strip, case-insensitive `Z`), add epoch and RFC-1123 branches, and record
a `timestamp_unparseable` note on the alert (or an operator alert) instead of failing silently.

### P2-05 — Non-UTC offsets are stored as received
**Severity: Low** · CLAUDE.md §6 asks for "one shape regardless of source"

`+09:00` is preserved rather than converted. Comparisons stay correct (same instant), so this is
consistency rather than correctness — but it means the canonical model holds mixed-offset datetimes.

---

## 3. Multi-language findings

### P2-06 — One incident splits in two when sources disagree on Unicode form
**Severity: Medium** · `core/triage/correlate.py:65-66` · reproduced with a control

Entity canonicalisation is `value.strip().lower()`, with no Unicode normalisation. The same identity in
**NFD** (decomposed — what macOS and some directory services emit) and **NFC** (composed — Active
Directory) are different byte sequences and do not match:

| Variant | Same identity? | `.strip().lower()` matches? |
|---|---|---|
| `josé.garcía` NFC vs NFD | yes | **no** |
| `ＡＤＭＩＮ` (fullwidth) vs `admin` | yes | **no** (NFKC would fix) |
| `İSTANBUL-SRV01` vs `istanbul-srv01` | yes (Turkish) | **no** |
| `GROSS-SRV` vs `groß-srv` | arguably | no (`casefold()` would merge) |
| `АДМИН-ПК` vs `админ-пк` (Cyrillic) | yes | yes |
| `ΟΔΥΣΣΕΥΣ` vs `οδυσσευς` (final sigma) | yes | yes |

End-to-end, two alerts for the same user from two sources with differing IP **and** host, so the
account is the only possible correlating signal:

- **Control** — identical NFC account → **1 case** (proves account alone correlates).
- **Test** — NFC vs NFD account → **2 cases**.

So one incident presents as two unrelated P2s, the `(+1 correlated)` escalation never fires, and the
analyst sees two half-pictures. This matters for any tenant with accented names — France, Spain,
Germany, Portugal, the Nordics, Turkey, Vietnam — i.e. much of the stated "SMBs worldwide" market.

**Fix:** canonicalise as `unicodedata.normalize("NFC", value.strip().casefold())` in `_signals` and
`dedup_key`. Consider NFKC to also fold fullwidth forms, but NFKC is lossy and would merge some
visually-distinct strings, so NFC + `casefold` is the conservative choice.
**Regression risk:** Medium — this changes `dedup_key`, so cases stored under old keys will not match
newly-computed ones. It wants a deliberate rollout (and interacts with `AUDIT.md` H1, which also
touches case identity). Do not ship it in the same commit as H1.

### P2-07 — No lookalike/homoglyph flagging
**Severity: Info** · detection content, not normalisation — Phase 3/4

`admin@paypal.com` and `admin@pаypal.com` (Cyrillic а, U+0430) correctly canonicalise **apart**, and the
tests pin that they must keep doing so — folding them together would actively hide an attack. But
nothing *flags* the lookalike either, which is exactly the signal a SOC should raise. A detection rule,
not a normalisation fix.

---

## 4. Assessment of the existing eval

The eval is more mature than expected: 30 labelled cases (15 TP / 10 FP / 5 uncertain), both the
deterministic and LLM tiers measured, grading, cost accounting, a spend cap, and a regression gate
wired into `tests/test_eval_regression_gate.py`.

**I re-ran the deterministic tier** (`--provider none`). It spins up an ephemeral `pgserver` in a temp
dir and overwrites `DATABASE_URL` with that throwaway DSN before any DB work, so the `truncate tenants
… cascade` in `_reset_tenant` can never reach a real database — safe by construction. It **reproduced
the committed baseline exactly** on every substantive metric (counts, recall, FP rate, priority bands,
grading, degraded-mode parity). Only timings differed, so I restored the committed artifacts rather
than overwrite reference numbers with this machine's.

I did **not** run the LLM tier: it needs `ANTHROPIC_API_KEY` and real spend, which is your call.

### P2-08 — The calibration data cannot support the autonomy confidence floor
**Severity: Medium (blocks autonomy, not launch)**

`core/config.py` sets `autonomy_confidence_floor = 0.95` and comments that it is "PROVISIONAL … set from
the eval's MEASURED calibration band … not guessed". The measured band is:

| Bucket | n | correct | accuracy | 95% one-sided lower bound |
|---|---|---|---|---|
| high | **4** | 4 | 1.00 | **0.473** |
| medium | 12 | 12 | 1.00 | 0.779 |
| low | 14 | 14 | 1.00 | 0.807 |

With n=4 the data supports only "high-confidence accuracy is ≥47%" at 95% confidence — it cannot
justify a 0.95 floor. To justify 0.95 with zero errors you need **n ≥ 59** consecutive correct
high-confidence verdicts (`0.05^(1/n) ≥ 0.95`). There are 4.

Worse for calibration purposes: **all three buckets are at 100%**, so the set has no discriminating
power. You cannot locate a reliability threshold from data in which the model is never wrong anywhere.
The eval needs cases the LLM tier actually gets wrong — genuinely ambiguous ones — or the calibration
table can never do the job the autonomy gate depends on.

This does not gate launch (autonomy is off and structurally cannot engage — verified in `AUDIT.md` §6).
It gates ever turning autonomy *on*.

### P2-09 — Committed eval artifacts predate the current harness
**Severity: Low**

The fresh run emits `grounding_integrity.cases_investigation_attempted` and
`cases_investigation_attached`, which are absent from the committed `eval_summary.json` — so the
committed artifacts were generated by an older harness. Harmless, but they should be regenerated on the
reference machine so the numbers and the schema match the code.

### Coverage gaps in the 30-case set
Worth adding before the set is treated as a release gate:
1. **No i18n cases at all** — no non-UTC timestamps, no naive timestamps, no non-Latin identities. The
   defects in §2 and §3 were invisible to a 30-case eval that scored 100%.
2. **No multi-source correlation cases** — every case appears to be single-source, so the
   Sentinel+AWS correlation path is ungraded.
3. **No cases the model should get wrong** (see P2-08).
4. **No adversarial / prompt-injection cases.** Phase 1 verified the *mechanism* (allowlisted tools,
   `tenant_id` stripped from model arguments, fenced untrusted content), but nothing in the eval
   attempts an injection and scores whether it moved the verdict.

---

## 5. Learning-phase documentation

The brief lists this as a Phase 2 item, and it does not exist — no document in the repo describes the
learning phase (the only match for "learning phase" was my own Phase 1 file). Here are the verified
mechanics it needs to be built on, so the client-facing version is accurate rather than aspirational.

**What the learning phase is.** Baselines are per-entity behavioural profiles (countries, ASNs, IPs,
hours, services) learned per tenant from observed events. Until an entity has been observed, there is
no baseline, so `deviation_for_case` returns `None` and the deterministic score simply gets no
behavioural amplification — alerts are still triaged, just without the "is this normal for this user?"
signal.

**Verified mechanics:**
- `MATURE_EVENTS = 10.0` (`core/baseline/profiles.py:17`) and `maturity() = min(1.0, event_count/10)`.
  An entity's baseline is treated as **fully mature after 10 observed events** — low enough that
  maturity arrives fast, but also low enough that the profile is confident on thin evidence. Worth a
  deliberate decision rather than inheriting the default.
- Maturity scales the deviation's contribution to the score, capped by a maximum deviation
  contribution (`core/triage/scoring.py:45`), so an immature baseline cannot dominate a verdict.
- Profiles decay over time (`apply_decay`, `core/baseline/learn.py:18`), so "normal" tracks drift
  rather than being fixed at onboarding.
- Learning runs as a scheduler job (`core/scheduler.py:264`, `learn_baseline`).

**What the client needs to be told** (and currently is not):
1. During the first weeks, expect more false positives and fewer "this is unusual for this user"
   escalations — the behavioural signal is absent until entities are seen.
2. How long it takes: ~10 events per entity, which for an SMB is days for active users and potentially
   months for rarely-used service accounts. There is no single "learning period ends" date.
3. The baseline learns from whatever is ingested, so an attacker already present at onboarding can be
   learned as normal. This is a real and unavoidable property of behavioural baselining and should be
   stated plainly rather than discovered later.
4. Deleting a tenant's baseline (re-learning) is an operator action with a defined effect.

I have deliberately **not** written the client-facing document: points 1–3 are commercial statements
about what you promise a client during onboarding, and that is your call, not an engineering one. The
mechanics above are what it must not contradict.

---

## 6. Recommended order

1. **P2-01** — UTC coercion in the three normalizers. Smallest fix with the largest blast radius, and
   it closes P2-02 and P2-03 too. Three xfail tests flip to passing.
2. **P2-04** — strip/case-insensitive `Z` as a one-liner; epoch and RFC-1123 branches plus a
   non-silent record of an unparseable timestamp.
3. **P2-06** — NFC + `casefold` canonicalisation. Sequence this **after** `AUDIT.md` H1, since both
   touch case identity and `dedup_key`.
4. **P2-08** — expand the eval with i18n cases, multi-source correlation cases, injection attempts, and
   cases the model should get wrong, before the calibration table is used to justify any autonomy floor.
5. **P2-09** — regenerate eval artifacts on the reference machine.
6. Write the client-facing learning-phase note once §5's points 1–3 are decided commercially.
