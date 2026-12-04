# OwlSOC documentation

OwlSOC is an AI-driven Security Operations Centre that connects read-only to your existing security
tools, automatically triages and investigates the alerts they raise, and produces analyst-grade
reports with recommended actions — always behind a human-approval gate for any response.

## Client documentation

| Document | Read it when |
| --- | --- |
| **[How OwlSOC works](overview.md)** | You want the plain-language big picture: the connection model, how an alert flows through triage → investigation → report → recommendation → human approval, and how your data is handled. |
| **[Getting started with OwlSOC](onboarding.md)** | You're onboarding: what to connect (read-only), who does what, signing in (SSO/MFA), the settings to review, and what to expect in the first hours and days. |
| **[Using OwlSOC day-to-day](user-guide.md)** | You're set up and want task-by-task "How do I…?" help: reading the dashboard, working cases, pivoting to your own tool, approvals, reports, feedback, and settings. |
| **[Technical Q&A / Security & Operations FAQ](technical-qa.md)** | You're in (or preparing for) a technical/security review meeting: how OwlSOC connects, acts, and responds; the AI and data-residency story; data handling; accuracy and reliability; compliance posture; and the common objections, answered straight. |
| **[Glossary](GLOSSARY.md)** | You want the canonical vocabulary — what OwlSOC means by *case*, *alert*, *source finding*, *triage verdict*, *containment action*, and the rest — used consistently across the interface, reports, and emails. |

Start with the overview if you're new, then the onboarding guide, then keep the user guide handy.

## Operator documentation (internal)

| Document | Read it when |
| --- | --- |
| **[System guide & client onboarding runbook](SYSTEM_AND_ONBOARDING.md)** | You need the whole picture: the architecture and every subsystem, the two-axis design, isolation, the AI layer and its failure behaviour — plus the step-by-step runbook for taking a client from signed contract to live service, and offboarding them again. |
| **[AI system card](AI_SYSTEM_CARD.md)** | AI governance: purpose, inputs/outputs, human-oversight points, failure modes, validation approach and known limits (the ISO 42001 artefact). |
| **[Deployment](DEPLOYMENT.md)** · **[Backup & restore](BACKUP_RESTORE.md)** · **[Dependency policy](DEPENDENCY_POLICY.md)** | Standing the platform up, recovering it (incl. the restore-drill evidence record), and keeping dependencies current. |

## About the screenshots

Every screenshot in these docs is captured from the **real running OwlSOC application** — not a
mockup. They are taken from the app running locally in **`REPLAY_MODE`** against **seeded demo data**
(the demo tenants *Acme Corporation* and *Globex Industries*), so no real client data and no external
API calls are involved.

- Client-facing screenshots live in [`assets/client/`](assets/client/) and are used throughout the
  three client documents above.
- Operator/admin screenshots live in [`assets/operator/`](assets/operator/) (Fleet, Tenants &
  onboarding, the operator approval view, residency controls, and the Audit log). These are for the
  **internal operator runbook**, which is maintained separately — they are intentionally **not**
  embedded in the client documents, which stay free of operator-only detail.

### Regenerating the screenshots

The screenshots are produced by a script that signs in as the seeded demo client and operator and
captures each screen:

```bash
# 1. Start the app locally (REPLAY_MODE, seeded demo data):
make demo            # or: uv run python -m scripts.run_local

# 2. With the app running on http://127.0.0.1:3000, capture the screenshots:
node portal/scripts/capture-docs-screenshots.mjs
```

The script writes PNGs to `docs/assets/client/` and `docs/assets/operator/`. (It uses Playwright;
the demo password and MFA code are not secrets — they unlock only the seeded demo identities and only
while `AUTH_DEMO_MODE` is on, which `make demo` sets. Production sign-in is Supabase Auth.)

## Accuracy

These documents describe **only what OwlSOC actually does today**. Capabilities that are on the
roadmap but not yet client-facing are flagged as such in-line (for example, the client-facing
approve/reject view, and self-serve connector onboarding — both noted as fast-follows). Other product
and engineering docs in this repository (`DEPLOYMENT.md`, the launch/security reviews) are internal.
