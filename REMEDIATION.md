# REMEDIATION.md — Part A (urgent pre-launch security fixes)

Date: 2026-06-02 · Scope: the four agreed urgent fixes from `PRELAUNCH_REVIEW.md` (REMEDIATE phase,
Part A). Each fix shipped with a regression test and the full suite kept green. Part B (detection
coverage) is staged separately and has **not** begun — no rule is auto-deployed and no behaviour is
auto-applied beyond these fixes.

## Status: ✅ Part A complete

| ID | PRELAUNCH finding | Fix | Test(s) | Verified |
|----|-------------------|-----|---------|----------|
| **A1** | DEP-01 — Next.js 14.2.35 carried 7 CVEs (HTTP request smuggling, SSRF, cache poisoning, DoS). 14.2.x is EOL. | Upgraded **Next 14.2.35 → 15.5.19, React 18 → 19**. Migrated the breaking changes: async `cookies()`/`headers()` (session helpers) and async route `params`/`searchParams` (17 files). Cleared dev-toolchain advisories (vitest 4, postcss override). | Portal vitest suite (69) + `tsc` + `next build` + manual smoke of login/overview/case/assets/posture/sources. | `npm audit`: **0 vulnerabilities**. typecheck ✅, build ✅ (24 routes), tests **69/69** ✅. Runtime smoke: zero console/server errors. |
| **A2** | INJ-F2 — the LLM grounding gate could be passed by a fabricated verdict via a substring match on the ever-present source name. | Rebuilt grounding to **whole-token / structured matching**, dropped the bare source name from citable facts, added a min-length floor. (`core/judgement/claude.py`, `core/investigate/engine.py`) | `test_prelaunch_hardening.py`: bare-source-name rejected; substring-inside-a-word rejected; real finding/entity citations still pass. | In full suite. |
| **A3** | Delimiter breakout — `json.dumps` does not escape `<>`, so hostile alert text could forge a `</untrusted_*>` boundary tag. | `fence_untrusted()` escapes `<`/`>` to `<`/`>` before fencing; all three judgement builders + the investigation case block route through it. (`core/judgement/prompts.py`) | `test_untrusted_blocks_cannot_be_forged` — every builder emits exactly one closing tag for hostile content. | In full suite. |
| **A4** | G-01 / G-02 — DeOwl was effectively single-tenant at ingestion: connector credentials were global env vars and there was no onboarding path. | **Per-tenant encrypted connector credential store** (`core/secrets/`, migration `0014`, RLS) + **operator tenant-onboarding API** (create tenant, store creds, set provider, provision users) + **per-tenant ingest** (`build_*_connector`). | `test_connector_credentials.py` (6) + `test_tenant_onboarding.py` (10): encrypted at rest, tenant-isolated, never surfaced, audited, fails closed, per-tenant ingest, provisioned-user login. | In full suite. |

## Verification (whole repo, this phase)

- **Python:** `black --check` clean (159 files) · `ruff check` clean · `pytest` **333 passed**
  (was 317; +16 A4 tests) in replay mode.
- **Portal:** `npm audit` **0 vulnerabilities** · `tsc --noEmit` clean · `next build` clean (24
  routes) · `vitest run` **69 passed**.
- **Runtime smoke:** local stack (pgserver + API + portal) boots clean on Next 15.5.19; key screens
  render with live data; no console or server errors.

## A4 design notes (security-relevant)

- **Encryption:** authenticated symmetric encryption (`cryptography` Fernet / `MultiFernet`), key
  from `CONNECTOR_SECRET_KEY` (a secrets manager). Supports rotation (first key encrypts, all
  decrypt). **Fails closed** — with no key the store refuses to write; it never persists plaintext.
- **At rest:** only ciphertext (`bytea`) is stored. The plaintext never touches SQL or logs. The
  onboarding API returns masked metadata only (source, residency, *field names*, a fingerprint);
  the audit log records the same, never the secret value.
- **Isolation:** `connector_credentials` is RLS-enabled (`FORCE`) like every tenant table. A
  tenant's ingest reads only its own row; an operator onboarding tenant B writes within B's scope.
- **`tenant_users`** is an operator-managed membership registry (config, like `tenants`), used to
  provision client users and to resolve the offline demo sign-in. Production identity stays Supabase
  Auth (the JWT carries `tenant_id`). Connector credentials live on the operator onboarding surface,
  **never** on the client login screen.
- **Per-tenant ingest:** `core.pipeline.build_sentinel_connector` / `build_aws_connector` resolve
  replay → the tenant's own stored creds → global-env fallback, so each tenant is read with its own
  least-privilege credentials and stays in its own residency.

## Explicitly NOT done (still open from PRELAUNCH, deferred by design)

- **No scheduler / self-health observability / DB-and-connector-outage resilience** (PRELAUNCH High
  G-03 and the Medium gaps) — operational hardening, out of Part A scope.
- **Paid LLM-tier calibration / cost eval** — HUMAN-MUST-RUN with the founder's key; not simulated.
- **Part B (detection coverage & assisted rule setup)** — staged, not started. Rule discovery will
  be read-only; rule deployment stays human-gated, reversible, write-scoped (default-deny).
