# OwlSOC — Dependency & Vulnerability Report (pre-launch)

**Date:** 4 December 2026 · **Branch:** `prelaunch-review` · **Baseline tag:** `pre-launch-baseline`

Sources: `pip-audit` (OSV + GitHub advisory DBs) against the hash-pinned `requirements.txt`,
`npm audit` against `portal/package-lock.json`, and `endoflife.date` for support status. Advisory
*reachability* was checked against OwlSOC's actual configuration rather than taken from severity
labels alone.

---

## 1. Headline

| | Before | After this pass |
| --- | --- | --- |
| Portal (npm) advisories | **3 critical, 3 high** | **0** |
| Python advisories | 8 (all PyJWT) | 8 — upgrade proposed, see §3 |
| Runtimes out of support | 1 (**Node 20**) | 1 — fix proposed, see §4 |

One fix applied (patch-level, test-covered, committed separately). Everything else is proposed.

---

## 2. APPLIED — Next.js 15.5.23 → 15.5.29 (+ sharp, source-map-js)

Three **critical unauthenticated-RCE** advisories plus two highs:

| Advisory | Severity | Reachable here? |
| --- | --- | --- |
| GHSA-2xp9-vwfh-vxw4 — RCE in Image Optimization API (AVIF) | critical | **Yes** |
| GHSA-2464-fhr4-w9xw — RCE in Image Optimization API (SVG) | critical | **Yes** |
| GHSA-p293-qw3h-jr36 — RCE on Windows-hosted servers | critical | **No** — `portal/Dockerfile:7,19` is `node:20-slim` (Linux) |
| GHSA-f88m-g3jw-g9cj — sharp / libvips | high | Indirect (sharp is Next's image dep) |
| GHSA-68fv-2mgg-jv7q — source-map-js event-loop DoS | high | Build-chain |

**Why the image-optimization ones reach us:** there is no `images` block in `portal/next.config.ts`,
so `/_next/image` is served with framework defaults (optimizer **on**), and
`portal/middleware.ts:41` excludes `_next/image` from the auth matcher — the endpoint answers
**unauthenticated**. No `remotePatterns` is configured, which blocks the obvious remote-file
delivery vector, so this is "enabled and reachable" rather than trivially exploitable. The patch
makes that reasoning moot.

**Fix applied:** `npm audit fix` → next `15.5.29`, sharp `0.35.6`, source-map-js `1.3.0`. Entirely
patch-level; **no major bump and no code change**. (An earlier review concluded sharp required the
Next 16 major — that is no longer true now sharp 0.35.6 is out.)

**Verification:** typecheck clean · **95/95 vitest** (= baseline) · production build succeeds ·
`npm audit` **0 vulnerabilities** · **517/517 pytest** (= baseline). Committed on its own.

---

## 3. PROPOSED — PyJWT 2.13.0 → 2.15.1  *(Medium, not Critical)*

`pip-audit` reports **8 advisories** against PyJWT, the library that verifies every API token. The
count is alarming; the exposure is not. Checked against our actual usage:

| Advisory family | Prerequisite | OwlSOC |
| --- | --- | --- |
| Algorithm confusion / `is_pem_format` guard bypass (PYSEC-2026-4140/4145/4147/4150/4151/4142, GHSA-pxh4-856f-4h89) | `jwt.decode` allow-list **mixes** an HMAC and an asymmetric algorithm, **and** the key is raw PEM | **Not met.** `api/auth.py:75` passes `algorithms=[settings.auth_jwt_algorithm]` — a *single-element* list from `core/config.py:93` typed `str` (default `HS256`), so a mixed allow-list is structurally impossible. The key is a shared secret from env, never PEM. |
| ReDoS in `is_pem_format` (PYSEC-2026-4183) | Attacker supplies the **key**/certificate | **Not met.** The key comes from operator env config; it is never request-controlled. |

**Verdict:** no advisory's prerequisites are met in this configuration. Upgrade anyway — it is a
minor bump that removes the whole class and satisfies the documented 14-day patch SLA
(`docs/DEPENDENCY_POLICY.md`). **Regression risk: low**, but it is the auth path, so it must ship
with the full suite green and `tests/test_api_auth.py` specifically re-run.

---

## 4. PROPOSED — Node.js 20 is END OF LIFE  *(High — launch blocker)*

`portal/Dockerfile:7` and `:19` both use **`node:20-slim`**. Per endoflife.date (read 4 Dec 2026):

- Node 20 **Active support ended 22 Oct 2024**; **security support ended 30 Apr 2026**.
- The portal runtime is therefore **~7 months past end of upstream security support** — it will
  receive no further Node security patches.

Currently supported LTS lines: **26** (Active LTS, security to 30 Apr 2029), **24** (Maintenance,
security to **30 Apr 2028**), **22** (Maintenance, security to 30 Apr 2027).

**Why it matters for this launch specifically:** shipping a *security* product on an out-of-support
runtime is the single easiest finding for a client's security reviewer to make, and Cyber Essentials
fails an assessment outright for unsupported software.

**Proposed fix:** `node:20-slim` → **`node:24-slim`** (conservative: supported to Apr 2028, two LTS
lines of headroom). **Regression risk: medium** — a base-image change needs a real Docker build plus
the portal test suite and a smoke test of the running container; native deps (sharp's prebuilds)
must resolve on the new base. Not applied, because this is a runtime change, not a patch.

---

## 5. PROPOSED — deferred major upgrades (separate plan, NOT for launch)

| Package | Pinned | Latest | Note |
| --- | --- | --- | --- |
| **anthropic** | 0.104.1 | **2.17.0** | Two majors behind. Material for an AI product — new models/params land here. Needs an eval run (costs API spend) to prove calibration is unchanged, so it is explicitly out of scope for a no-spend pass. |
| **Next.js** | 15.5.29 | 16.5.0 | Next **15 leaves Maintenance LTS on 31 Jan 2027** — ~2 months after launch. Plan the 15→16 move now; do not rush it pre-launch. |
| sentry-sdk | 2.62.0 | 3.0.2 | Major. |
| fastapi | 0.136.1 | 0.165.1 | Many minors behind; pre-1.0 so minors can carry breaks. |
| uvicorn | 0.47.0 | 0.55.0 | As above. |
| cryptography | 50.0.0 | 51.0.1 | Major; currently advisory-clean. |
| pydantic / pydantic-settings / httpx / psycopg / boto3 / fpdf2 | — | minor gaps | Routine; no advisories. |

## 6. Supported-runtime status

| Component | Version | Status |
| --- | --- | --- |
| Python | 3.12 (`Dockerfile:10`) | **Supported** — security to 31 Oct 2028 |
| Node.js | 20 (`portal/Dockerfile`) | **EOL** — security ended 30 Apr 2026 (§4) |
| Next.js | 15.5.29 | Supported, Maintenance LTS **ends 31 Jan 2027** |
| PostgreSQL | Supabase-managed — **not pinned in this repo** | **Verify with the operator.** PG 14 went EOL 12 Nov 2026; 15 → Nov 2027, 16 → Nov 2028, 17 → Nov 2029. Confirm the project is on 15+. |

## 7. Patch plan (ordered)

1. ~~Next.js + sharp + source-map-js~~ — **done**, committed.
2. **Node 20 → 24** base image (High; needs a Docker build + container smoke test).
3. **PyJWT → 2.15.1** (Medium; auth path, full suite + auth tests).
4. Confirm the Supabase PostgreSQL major is 15+.
5. Deferred majors (anthropic, Next 16, sentry-sdk) — separate plan, after launch.

*Advisory data is a point-in-time read (4 Dec 2026). Re-run `pip-audit` and `npm audit` immediately
before go-live; both are already gated in CI on every PR.*
