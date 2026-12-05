# Regional readiness — which clients OwlSOC can serve today

**Date:** 2026-12-05 · Companion to `AUDIT.md` · Phase 1 scope

This note answers one question: **if a client in region X signs tomorrow, can we serve them honestly?**
It is an engineering assessment of what the code and the deploy blueprint do — not legal advice, and not a
compliance claim.

---

## 1. Headline

The data-protection *scaffolding* is genuinely good: tenant data is RLS-isolated, the retention/offboarding
path is tenant-scoped in both RLS and its SQL predicates, audit detail is minimised (counts, not payloads),
secrets never reach the audit log or telemetry, and egress to both the AI provider and the email relay is
default-deny and audited.

What is unfinished is **residency, erasure durability and storage limitation** — and one of those has a hard
deadline attached, because it cannot be fixed after the fact without a migration.

**The honest position today:** OwlSOC can serve a client anywhere *if* that client accepts (a) their security
telemetry being processed by Anthropic's US API when the AI tier is on, and (b) storage in whichever region the
operator happened to deploy to. For a client who will not accept either, the only truthful offer right now is
the deterministic tier with no AI.

---

## 2. The one time-sensitive item

**Decide the hosting region before the first client is onboarded, not after.**

- `render.yaml` pins **no** `region:` on any of the three services (`owlsoc-api`, `owlsoc-scheduler`,
  `owlsoc-portal`) — verified: there is no `region` key in the file. The Supabase project region is likewise
  not pinned anywhere in the repo.
- Render's documented regions are Oregon, Ohio, Virginia (US), Frankfurt (Germany) and Singapore.
  **There is no UK region** — Frankfurt is the only EU option.
- Render's docs do **not** state what region a blueprint service gets when `region:` is omitted, so the
  current deployment's actual location cannot be determined from this repository. It must be read off the
  Render dashboard. Treat it as unknown until someone looks.
- Render **does not support changing the region of an existing service or database**: "create a new service or
  database in the desired region, then migrate your configuration and data as needed."

That last point is why this is first on the list. If the first client lands on a US-region deployment, moving
them to Frankfurt later is a service recreation plus a data migration of live client security data — not a
config change. The cost of deciding now is an afternoon; the cost of deciding later is a migration under
contract.

A related trap: the product records a per-connector/per-tenant `residency` field (e.g. `"uk"`) that
**constrains nothing** (`render.yaml:13` finding, `AUDIT.md` L8). An operator or a client reading the API could
reasonably take it for a control. Either enforce it or label it as metadata.

---

## 3. Cross-border transfer to the LLM provider

| Destination | Status in this build |
|---|---|
| `anthropic` (US API) | **The only working destination.** |
| `azure_openai` | Stub — raises `ProviderUnavailable` (`core/judgement/providers.py:28,31`) |
| `security_copilot` | Stub — raises `ProviderUnavailable` (`:41,44`) |
| `self_hosted` | Stub — raises `ProviderUnavailable` (`:54,57`) |

Verified by reading the file: all three non-Anthropic providers are subclasses whose live paths raise, marked
`# pragma: no cover - live path`.

**Why this matters commercially.** `known_providers()` offers all four, and client-facing docs
(`docs/SYSTEM_AND_ONBOARDING.md:116`, `docs/technical-qa.md:164-165`) present the in-region ones as real
alternatives. If an operator selects one for a client who refused US transfer, the provider resolves, every
call raises, `ResilientProvider` degrades to the deterministic verdict — and the client is billed for an
AI-assisted tier while silently receiving Axis-1 only. The statement made in their security review would
have been untrue.

**Fix before any such conversation:** restrict `known_providers()` to implemented providers (or return
`available: false` that the operator route refuses to activate), and correct the two docs to say Anthropic is
the only live destination in this build.

**Latent sub-processor gap:** third-party threat-intel egress is gated on the *Anthropic* destination rather
than its own setting (`core/triage/engine.py:376`). No live transfer today, but the moment a TI client is
wired, any tenant that permitted Anthropic would automatically also export its indicators — client IPs,
domains, hashes — to a sub-processor that was never in its residency allowlist or DPA.

---

## 4. GDPR / UK GDPR readiness, by right

| Obligation | Status | Gap |
|---|---|---|
| Art 32 security of processing | **Strong** | RLS enforced and forced, immutable audit log, secrets never logged, default-deny egress |
| Art 17 erasure | **Not durable** | `tenants.deleted_at` is written by `purge_tenant` and read **nowhere**. The scheduler keeps the tombstoned tenant in its ingest fleet, so the next tick recreates data for a tenant that asked to be deleted, and its tokens keep working. (`AUDIT.md` M3) |
| Art 5(1)(e) storage limitation | **Not met** | The audit log has no retention period and is technically unprunable — the 0018 row-level trigger blocks DELETE for every role — while it does hold personal data (actor identifiers, entity values as `target`). (M4) |
| Contractual retention terms | **Silently unenforced** | A window set via the API returns 200, is reported back by the API, and is audited — but the enforcing job is off by default and `SCHEDULER_RETENTION_ENABLED` appears nowhere in `render.yaml` or the runbook. A client told "cases deleted after 90 days" would be retained indefinitely. (M5) |
| Art 15/17 at user level | **Missing** | `tenant_users` is create/list only; there is no way to deprovision a single user, and identity records sit outside the purge scope. (M7) |
| Art 33 breach notification | **Partial** | Access is attributable to a principal and timestamped, but carries no source IP, and list endpoints record only a count — so Art 33(3) content ("categories and approximate number of records concerned") would have to be assumed rather than reconstructed. (L7) |

---

## 5. Verdict by region

| Region | Can we serve them today? |
|---|---|
| **UK** | Yes with caveats — but there is **no UK Render region**, so "UK data residency" is not available on this stack at all. Frankfurt is the closest. Any UK-residency claim in a security review would be false today. AI tier means US transfer. |
| **EU/EEA** | Yes with caveats — Frankfurt is available and must be chosen deliberately before onboarding. AI tier still means a US transfer requiring an Art 46 transfer mechanism in the DPA. |
| **US** | Yes. This is the path of least resistance: storage and AI processing both in-region. |
| **Singapore / APAC** | Storage yes (Singapore region exists). AI tier still routes to the US. |
| **Australia / Canada** | **No in-region storage option on Render at all.** Would need a different hosting substrate, not a config change. |
| **Any client refusing US AI processing** | Deterministic tier only. The in-region AI options do not work (§3). |

### What specifically blocks expansion beyond UK/EU
1. **No in-region storage for AU/CA** — Render offers no region there; this is a substrate decision, not a setting.
2. **US-only AI processing** — the three in-region AI providers are stubs, so any data-sovereignty requirement collapses the offer to the deterministic tier.
3. **Region immutability** — because Render cannot move a service, each new region means a new deployment plus migration, so multi-region serving needs a deliberate architecture, not incremental config.
4. **`residency` field enforces nothing** — the mechanism that *looks* like it would pin a tenant to a region is metadata only.

---

## 6. What is safe to say to a client today

Safe:
- Their data is isolated from other tenants by database-enforced row-level security, tested explicitly.
- Every access, connector call and AI decision is recorded in an append-only audit log.
- No containment action executes without a named human approving it; autonomy is off by default and
  structurally cannot engage (verified — `AUDIT.md` §6).
- Secrets are never logged and never placed in an LLM prompt.

Not safe to say without the fixes above:
- "Your data stays in the UK/EU." — no region is pinned; there is no UK region.
- "We can run the AI in your Azure tenant / in-region." — those paths are stubs.
- "Your data is deleted after N days." — the enforcing job is not enabled in the deployed blueprint.
- "We can fully erase you on request." — erasure is written but not honoured by the scheduler.

---

## 7. Recommended sequence

1. **Choose and pin the region** in `render.yaml` + the Supabase project, and confirm what the current
   deployment is actually on. Do this before the first client. *(Blocking — irreversible later.)*
2. Restrict `known_providers()` to Anthropic and correct the two client-facing docs. *(Blocking — prevents an untrue statement in a security review.)*
3. Honour `deleted_at` in the scheduler fleet and reject auth for tombstoned tenants. *(Art 17.)*
4. Enable retention enforcement in the blueprint, or make the API report `enforcement_enabled: false`. *(Art 5(1)(e); prevents a false contractual term.)*
5. Add source IP to access audit rows and row ids to list reads. *(Art 33 evidence.)*
6. Add single-user deprovisioning. *(Art 15/17 at user level.)*
7. Give threat-intel egress its own destination gate before wiring any TI client. *(Sub-processor control.)*
8. Either enforce the per-tenant `residency` field or relabel it as metadata.

Items 1 and 2 are the ones I would not onboard a non-US client without.
