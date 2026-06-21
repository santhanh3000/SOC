# OwlSOC — Client Portal (read-only)

A thin **Next.js (App Router) + Tailwind** frontend that is a pure consumer of the Phase 6 API
(`/v1`). It has **no database, no separate data model, and no business logic** — it renders exactly
what the API returns, and the API remains the sole authority for tenant scope, auth, and audit
(CLAUDE.md §10). Launch scope is **read-only** for a client's own security/IT staff, plus an
operator (cross-tenant) view.

## Architecture (why it stays a thin client)

- **One backend only.** Every network call funnels through `lib/api.ts → apiFetch`, which always
  targets `API_BASE_URL`. There are no DB drivers, no third-party data calls, and nothing computes
  a verdict/score/summary in the browser. A test (`tests/api.test.ts`) asserts every request hits
  the API base URL.
- **BFF session.** The API bearer token is held in an **httpOnly cookie** set by a Next route
  handler (`app/api/session`). It is never exposed to client JS or localStorage. Server Components
  and route handlers attach it to API calls server-side; the browser only talks to the Next server.
- **PDF download** is proxied (`app/api/cases/[id]/report-pdf`) so the httpOnly token never leaves
  the server.
- **Auth is the API's job.** The portal decodes JWT *claims* only to choose which chrome to render
  (role-aware nav); it never trusts them for access — the API verifies every call and enforces RLS
  underneath, so a forged/edited token gets nothing.

## Run it

```bash
cd portal
npm install
cp .env.example .env.local         # set API_BASE_URL to your running Phase 6 API
npm run dev                         # http://localhost:3000
```

You also need the API running (from the repo root):

```bash
export AUTH_JWT_SECRET=$(python -c "import secrets; print(secrets.token_urlsafe(48))")
export DATABASE_URL=...             # your Postgres
uv run uvicorn api.main:app --reload     # http://localhost:8000
```

### Signing in (and the auth API gap)

Phase 6 verifies JWTs but has **no login/token endpoint yet**, so at launch you paste a token on the
login screen (it is exchanged for the httpOnly cookie). Mint one with the dev CLI:

```bash
# client (own tenant, read-only)
AUTH_JWT_SECRET=$SECRET uv run python -m api.token --role client --tenant tenant-demo --subject alice
# operator (cross-tenant)
AUTH_JWT_SECRET=$SECRET uv run python -m api.token --role operator --subject ops
```

In production this is replaced by the identity provider (e.g. Supabase) issuing the token.

## Config

| Env var | Purpose |
| --- | --- |
| `API_BASE_URL` | Base URL of the Phase 6 API. **Server-only** — never shipped to the browser. |
| `SESSION_COOKIE_NAME` | Name of the httpOnly session cookie (default `aisoc_session`). |

## Scripts

```bash
npm run dev         # dev server
npm run build       # production build
npm run typecheck   # tsc --noEmit
npm test            # vitest (component + lib tests against a mocked API; no network)
```

## Screens (read-only at launch)

- **Cases** — paginated, filter by status/priority/severity; priority/severity/status badges, age,
  alert count; degraded cases flagged.
- **Case detail** — triage verdict (TP/FP/uncertain + confidence + rationale), triage signals
  (incl. baseline deviation), investigation (timeline, root-cause + alternatives, scope/blast
  radius, ATT&CK, evidence with **source/pivot IDs**), entities/indicators/source findings,
  recommended actions (**display-only**), unresolved questions, and a **degraded** badge.
- **Report** — structured analyst report with honest provenance (deterministic vs AI-enriched) and
  **PDF download** (via the API render endpoint, proxied through the BFF).
- **Connector health** — per-tenant connector status.
- **Tenants (operator only)** — tenant overview with judgement-provider status.

## Launch scope & deferred fast-follows

- **Read-only.** No approve/reject/execute controls. Recommended actions are display-only;
  containment lives behind the human approval gate in a later phase (CLAUDE.md §7).
- **Deferred:** client-facing approvals, self-serve connector onboarding, billing/usage, and user
  management.

## API gaps found (TODOs for a Phase 6 follow-up)

The portal needed a few things the Phase 6 API does not yet provide. None were worked around by
bypassing the API; instead:

1. **No login / token-issuing endpoint.** The portal accepts an out-of-band token at `/login`.
   _Add_ an auth endpoint (or document the IdP/OIDC callback) so users don't paste tokens.
2. **No `/v1/me` (whoami).** Role/tenant for the shell are read from JWT claims (unverified, UI
   hint only). _Add_ a verified identity endpoint for robustness.
3. **No aggregate case counts on `/v1/tenants`.** The operator tenant overview shows provider
   status but "n/a" for case counts. _Add_ per-tenant counts (e.g. open/critical).
4. **Audit is operator-only.** A client-scoped audit view is a Phase 6 fast-follow (already noted).
