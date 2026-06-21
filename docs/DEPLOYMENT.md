# OwlSOC deployment runbook (LAUNCH_REVIEW)

Deploy topology: **three services + one Supabase Postgres**. "Deployed" means *reachable by
invited, authenticated clients* — the app always sits behind login (Supabase Auth email+password+
MFA, plus per-tenant SSO). Never expose anything without auth; the only public endpoints are the
shallow health probes, `/login`, and the two intentionally-public auth endpoints (demo-login —
**404 in production** — and the minimal SSO discovery).

| Service | What | Start command | Health |
|---|---|---|---|
| `owlsoc-api` | FastAPI backend (Docker, `./Dockerfile`) | `python -m uvicorn api.main:app --host 0.0.0.0 --port $PORT` | `/health` (live), `/health/ready` (503 when DB down) |
| `owlsoc-scheduler` | Worker: cadenced ingestion/baseline/assets (same image) | `python -m scripts.run_scheduler` | `scheduler_runs` + `/v1/system/health` (operator) |
| `owlsoc-portal` | Next.js portal (Docker, `./portal/Dockerfile`) | `npx next start -p $PORT` | `/login` |

Migrations run via `python -m db.migrate` as the **release / pre-deploy** step (idempotent — each
file applies once, recorded in `schema_migrations`).

---

## 0. One-time: Supabase project setup

1. **Create the project** (this is the Postgres + the auth provider).
2. **Create the least-privilege app role** (SQL editor) — RLS is only meaningful when the app does
   NOT connect as a superuser; the API **refuses to boot in production** on a privileged role:

   ```sql
   create role owlsoc_app login password '<strong-password>' nosuperuser nobypassrls;
   grant usage on schema public to owlsoc_app;
   grant select, insert, update, delete on all tables in schema public to owlsoc_app;
   grant usage, select on all sequences in schema public to owlsoc_app;
   alter default privileges in schema public
       grant select, insert, update, delete on tables to owlsoc_app;
   alter default privileges in schema public grant usage, select on sequences to owlsoc_app;
   ```

   > Run migrations as the project owner (it must create tables/triggers); run the APP as
   > `owlsoc_app`. Two options: point `DATABASE_URL` at `owlsoc_app` directly, or keep the owner DSN
   > and set `DB_SESSION_ROLE=owlsoc_app` so every tenant transaction drops to the app role
   > (`SET LOCAL ROLE`). The second lets the pre-deploy migrate step share the DSN.
   >
   > The app role must **never own tables or hold TRUNCATE** — the audit log's append-only
   > trigger blocks per-row tampering even for privileged connections, but table owners can
   > TRUNCATE; ownership stays with the migration role only.
   >
   > The role NAME is whatever `DB_SESSION_ROLE` says — local tooling/tests create `aisoc_app`
   > (the internal package name), this runbook uses `owlsoc_app`; both are just labels.

3. **Connection string:** use the Supabase **pooler** URI. Transaction mode (port 6543) is safe —
   all of OwlSOC's session state (`SET LOCAL ROLE`, `app.current_tenant`, `app.is_operator`) is
   transaction-local by design, and connections are opened/closed per operation.
4. **Auth:** enable Email provider; require TOTP MFA per your policy. For a client tenant's SSO,
   register the IdP in Supabase (Azure provider for Entra ID, Google, or a SAML/OIDC connection),
   then map it in OwlSOC: `PUT /v1/tenants/{id}/sso` (provider + email domain + `sso_required`).
5. **JWT secret:** Project Settings → API → JWT secret → this is `AUTH_JWT_SECRET` for the API.
6. **Backups:** Supabase manages daily backups (paid tiers add PITR). Confirm the schedule in
   Project Settings → Database → Backups; test a restore before the first real tenant.

## 1. Deploy on Render (blueprint included)

1. Push the repo to GitHub; in Render: **New → Blueprint** → pick the repo. `render.yaml` defines
   all three services (API web + scheduler worker + portal web) with health checks and the
   pre-deploy migrate step.
2. Fill the `sync: false` secrets in the dashboard:
   - `DATABASE_URL` (Supabase pooler URI), `DB_SESSION_ROLE` (`owlsoc_app`)
   - `AUTH_JWT_SECRET` (Supabase JWT secret)
   - `CONNECTOR_SECRET_KEY` (generate: `python -m core.secrets.crypto`; keep in a secrets manager)
   - `ANTHROPIC_API_KEY` (only once a tenant's AI tier is on)
   - `SENTRY_DSN` (optional, **both** the API and scheduler services — error monitoring; the app
     runs identically without it)
3. Portal build args (inlined at build time): `NEXT_PUBLIC_SUPABASE_URL`,
   `NEXT_PUBLIC_SUPABASE_ANON_KEY` (browser-safe public values).
4. Deploy. Verify in order:
   - API: `GET https://<api>/health` → `{"status":"ok","environment":"production",...}`
   - Readiness: `GET https://<api>/health/ready` → 200 with DB latency (503 means DB unreachable).
   - **Auth wall:** `GET https://<api>/v1/cases` → **401**. `POST /v1/auth/demo-login` → **404**
     (demo auth refuses production; the API would not even boot with it on).
   - Portal: `https://<portal>/` redirects to `/login`; sign in; operator sees Fleet + the
     System-health banner.
   - Scheduler: worker logs show `scheduler started; jobs=[...]`; `/v1/system/health` (operator)
     shows the jobs ticking (`ingest` ok, last run recent).

## 2. Deploy on Railway (set start commands explicitly)

One Railway service per process type from the same repo: `web` (API), `worker` (scheduler),
plus the portal as its own service (root `portal/`, Dockerfile build).

> **Important:** when Railway builds from a Dockerfile it uses the image's `CMD` and typically
> ignores the `Procfile` — set the start command **explicitly per service** in the dashboard:
> API `python -m uvicorn api.main:app --host 0.0.0.0 --port $PORT`; scheduler
> `python -m scripts.run_scheduler`; and `python -m db.migrate` as the API's pre-deploy command.
> (The `Procfile` documents the three roles and serves Nixpacks-style builds.)

Set the same env vars as in §1 (`railway variables set ...`), the API health check path to
`/health/ready`, and after the first deploy verify `schema_migrations` contains one row per file
in `db/migrations/` (18+) — if it's empty, the pre-deploy command didn't run.

## 3. Pointing a domain at it (later)

Add the custom domain to the **portal** service (e.g. `app.owlsoc.io`) and optionally
`api.owlsoc.io` for the API; the platform provisions TLS. Then set the portal's `API_BASE_URL` to
the API's URL and rebuild the portal with the production `NEXT_PUBLIC_SUPABASE_*` values, and add
the portal domain to Supabase Auth's allowed redirect URLs (SSO/OAuth round-trips).

## 4. Production configuration rules (enforced)

- `ENVIRONMENT=production` activates fail-closed startup guards: the API **refuses to boot** if
  `AUTH_DEMO_MODE=true` or if the effective DB role is superuser/BYPASSRLS.
- `REPLAY_MODE=true` in production logs CRITICAL (fine for an invited demo; set `false` + onboard
  real connector credentials for a live tenant).
- `SCHEDULER_ENABLED=true` only on the worker. Cadences: `INGEST_INTERVAL_SECONDS` (300),
  `BASELINE_INTERVAL_SECONDS` (3600), `ASSET_INTERVAL_SECONDS` (21600);
  `SCHEDULER_ASSETS_ENABLED` stays false until a tenant has the Defender licence.
- Secrets live in the platform's secret store / a secrets manager — never in the repo, images, or
  logs (the logging layer redacts secret-shaped values and DSN passwords, including tracebacks).

## 5. Observability in production

- **Liveness/readiness:** `/health` + `/health/ready` (the platform health check).
- **Self-health:** operator-only `GET /v1/system/health` — DB, scheduler last-runs, connector
  health across tenants, open operator alerts; surfaced in the operator dashboard banner.
- **Logs:** structured, secret-redacted, to stdout — Railway/Render capture them natively; pipe to
  a log store (e.g. Logtail/Datadog) when needed.
- **OwlSOC's own failures alert the operator** (connector down, scheduler failing, unhandled API
  exceptions) via `operator_alerts` + the dashboard.
- **External error monitoring is built in (config-gated):** set `SENTRY_DSN` on the API **and**
  scheduler services and unhandled exceptions are captured to Sentry — secret-redacted, no PII, no
  request bodies, no stack-frame locals. Unset, the app runs identically (fail-open no-op).

## 6. Local parity check (no cloud needed)

`make demo` stands up the same three roles locally (ephemeral Postgres + API + portal, seeded);
`SCHEDULER_ENABLED=true uv run python -m scripts.run_scheduler` runs the worker against it.

## 7. Operational runbook (first response)

| Symptom | Look at | Likely cause |
|---|---|---|
| `/health/ready` 503 | platform DB status, Supabase dashboard | DB unreachable/credentials; the circuit opens and recovers automatically |
| API won't boot in production | boot logs | `AUTH_DEMO_MODE=true` or privileged DB role — both are refused by design |
| Connector down alert | `/v1/system/alerts`, tenant Sources page | client-side credential/throttle; auto-recovers on next good pull |
| Scheduler job failing alert | `scheduler_runs`, worker logs | per-tenant failure is isolated; fix the failing tenant, alert auto-resolves |
| A tenant sees another tenant's data | **should be impossible** — RLS + authz + startup guard | escalate immediately; run `pytest tests/test_rls_isolation.py tests/test_api_isolation.py` |
