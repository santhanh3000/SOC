# Microsoft Defender asset/exposure connector (read-only)

Pulls the client's **asset inventory** (devices/servers) and **internet-facing exposure** from the
Microsoft Defender stack, into OwlSOC's canonical `Asset` model. This is **state, not events**, and
it is more sensitive than alert read — it is the client's whole estate — so the scopes are minimal,
read-only, and documented here (CLAUDE.md §7, DASHBOARD-S2).

## What it reads

| Feed | API | Canonical field |
| --- | --- | --- |
| Device inventory | Defender for Endpoint **machines** API | `Asset` (name, OS, type, last-seen, health, tags) |
| Device exposure | Defender for Endpoint exposure level / "internet-facing" device attribute | `Asset.exposure` (source `defender_endpoint`) |
| Externally-discovered assets | Defender **EASM** (External Attack Surface Management) | `Asset.exposure` (source `defender_easm`), and new assets EASM discovers |

## Minimal additional READ scopes (live mode)

Reuse the **same Azure AD app registration** as the Sentinel connector; grant only:

- **`Machine.Read.All`** (Microsoft Defender for Endpoint, *Application* permission) — device
  inventory + per-device exposure level. Read-only.
- **Defender EASM Reader** role on the EASM workspace — externally-discovered assets + exposure.
  Optional: a tenant without the EASM licence simply has no EASM feed, and OwlSOC degrades that to
  "not available" rather than inferring exposure.

**No write/remediation scope is ever requested.** Acting on an asset (isolation, etc.) stays the
Phase 8 (human-gated) / Phase 9 (autonomy, post-eval) path — this connector cannot change anything.

## Replay mode

`REPLAY_MODE=true` reads canned records from:

- `fixtures/microsoft/assets/*.json` — raw Defender device records (each file a dict or a list).
- `fixtures/microsoft/exposure/*.json` — raw exposure / EASM records.

No credentials, no network. A tenant that "lacks EASM" is simulated by an absent/empty
`exposure/` directory (or `MICROSOFT_EASM_ENABLED=false`): `capabilities()` reports
`exposure: false` and the asset service records the exposure feed as **not available** — never
fabricated.

## Honesty rules (enforced in the normalizer + model)

- `internet_facing` is **tri-state** (`yes` / `no` / `unknown`). OwlSOC reports what Defender/EASM
  says and never defaults to a confident `no`.
- Every exposure value carries its **source** (`defender_endpoint` / `defender_easm`) and the time
  the source **observed** it. A claim with no source is `unavailable`, shown as such.
- Exposure data is **state** and goes stale — freshness (`observed_at`) is surfaced everywhere and
  data older than `ASSET_STALENESS_HOURS` is flagged stale, not presented as current truth.
