# OwlSOC — backup & restore runbook (RPO / RTO)

*Internal operations runbook. How OwlSOC's data is backed up, how to restore it, and the recovery
targets we can commit to a client.*

All of OwlSOC's durable state lives in **one Postgres database** (Supabase). There is no other
stateful store: the engine and portal are stateless processes, connector credentials are encrypted
rows **inside** that database, and the immutable `audit_log` and `schema_migrations` tables are
database-resident. So **the database backup is the backup.** Restoring it restores everything.

## What is (and isn't) in scope

| Data | Where | Recovered by |
| --- | --- | --- |
| Cases, alerts, reports, recommendations, response actions | Postgres | DB restore |
| Audit log (append-only) | Postgres (`audit_log`) | DB restore |
| Connector credentials (encrypted) | Postgres (`connector_credentials`, ciphertext) | DB restore — **plus** the `CONNECTOR_SECRET_KEY` (see below) |
| Per-tenant config (provider, autonomy, email, SSO) | Postgres | DB restore |
| Email send-ledger | Postgres (`email_send_ledger`) | DB restore |
| Schema / migrations | Postgres (`schema_migrations`) | DB restore |
| **Encryption keys** (`CONNECTOR_SECRET_KEY`) | **Secrets manager — NOT the database** | Restored from your secrets manager, independently |
| **JWT secret** (`AUTH_JWT_SECRET`) | Secrets manager | Restored from your secrets manager |

> **Critical:** connector credentials are stored encrypted; the key is **not** in the database (that
> is the point — a database dump leaks no usable secrets). A database restore is therefore only fully
> usable alongside the matching `CONNECTOR_SECRET_KEY`. **Back up that key in your secrets manager and
> never rotate it out without first re-encrypting** (the key store supports MultiFernet rotation — see
> `core/secrets/crypto.py`). Losing the key means stored connector credentials cannot be decrypted and
> must be re-entered by each tenant.

## Backup strategy (Supabase)

- **Automatic daily snapshots** are taken by Supabase on paid tiers; **Point-In-Time Recovery (PITR)**
  (continuous WAL archiving, typically a 7-day window on Pro) is available as an add-on.
- **Confirm the schedule and retention** in *Project Settings → Database → Backups*.
- **Secrets** (`CONNECTOR_SECRET_KEY`, `AUTH_JWT_SECRET`, Supabase keys) are backed up **separately**
  in your secrets manager, with their own rotation policy — they are never committed and never in the
  database.

## Recovery targets

| Target | Value | Basis |
| --- | --- | --- |
| **RPO** (max data loss) | **≤ 24h** with daily snapshots; **≤ a few minutes** with PITR enabled | snapshot cadence / WAL archive lag |
| **RTO** (time to restore) | **≤ 1 hour** for a single-database restore | Supabase restore + redeploy of stateless services |

Because ingestion is **idempotent** (alerts upsert on `(tenant_id, source_alert_id)`), any alerts that
were generated in your source tools during the lost window are simply **re-ingested** on the next
scheduled pull — they are not permanently lost as long as they still exist in the client's Sentinel /
AWS. This meaningfully softens the practical RPO.

## Restore procedure

1. **Declare the incident** and stop writers: pause the scheduler worker (so it isn't ingesting into a
   database about to be replaced) and, if appropriate, the API.
2. **Restore the database** in Supabase:
   - *Snapshot restore:* Project Settings → Database → Backups → select the most recent good snapshot →
     restore.
   - *PITR restore:* Project Settings → Database → Backups & Recovery → choose the target timestamp
     (just before the data-loss event) → restore.
3. **Confirm secrets match the restored data.** Ensure the running services still have the **same**
   `CONNECTOR_SECRET_KEY` that encrypted the connector credentials in the restored database (from your
   secrets manager). If the key was rotated, ensure all historical keys are still present (MultiFernet
   decrypts with any configured key).
4. **Verify schema is current:** the pre-deploy step runs `python -m db.migrate`. Run it (or redeploy)
   to apply any migrations newer than the snapshot. It is idempotent (`schema_migrations`).
5. **Redeploy / restart** the stateless services (API, scheduler, portal) pointing at the restored
   `DATABASE_URL`. The fail-closed startup guards (`api/main.py`) will refuse to boot against a
   superuser/BYPASSRLS role or with demo-auth in production — heed them.
6. **Smoke-test** before reopening to clients:
   - `GET /health` → 200; `GET /ready` (DB reachable).
   - Sign in; confirm a tenant's cases/reports load.
   - Confirm a connector decrypts (list connector health for a tenant; a decrypt failure means the
     `CONNECTOR_SECRET_KEY` does not match the restored data — fix before proceeding).
   - Confirm RLS isolation still holds (the isolation tests, or a quick two-tenant read check).
7. **Resume the scheduler.** Idempotent ingestion backfills any gap from the source tools.
8. **Record the restore** (who, when, target timestamp, RPO/RTO actually achieved) — and, because the
   `audit_log` is append-only and restored to its snapshot state, note any audit gap explicitly.

## Test cadence

- **Test a restore before the first real tenant** (already called out in `DEPLOYMENT.md` §0.6), then
  on a recurring schedule (e.g. quarterly) and after any major schema change.
- A restore test is the only way to validate the RTO above and to confirm the `CONNECTOR_SECRET_KEY`
  backup is actually usable.

## Related

- Deployment + environment: [`DEPLOYMENT.md`](DEPLOYMENT.md)
- Encryption-at-rest + key rotation: `core/secrets/crypto.py`
- Append-only audit guarantee: `db/migrations/0018_audit_append_only.sql`
