# Dependency & patching policy (DEOWL_REVIEW §6)

Staying patched is an **ongoing practice**, not a task that "completes". This sets up the tooling
and the routine so CVEs surface automatically and upgrades can't merge red.

## What runs automatically

- **Dependabot** (`.github/dependabot.yml`) opens grouped **weekly** PRs for the three ecosystems:
  Python (`pyproject.toml`), the Next.js portal (`portal/package.json`), and the GitHub Actions.
  Enable **Dependabot security updates** in *Settings → Code security* so a newly-published CVE
  against a pinned version opens an out-of-band PR immediately.
- **CI dependency audit** (`.github/workflows/ci.yml` → `security-audit`) runs on every push/PR:
  - `pip-audit` over the installed Python deps (fails on a real application-dependency CVE);
  - `npm audit --omit=dev --audit-level=high` over the portal's production deps.
  Every Dependabot PR therefore re-runs the full suite + lint + this audit before it can merge.

> The audit ignores `PYSEC-2026-196` — an advisory against the **`pip` tool itself**, not a OwlSOC
> runtime dependency. Re-review that single ignore at each bump (`.github/workflows/ci.yml`).

## Remediation SLA (the commitment, not just the practice)

Cyber Essentials requires vulnerabilities rated **critical or high** to be remediated **within 14
days** of a fix becoming available. That is the standard OwlSOC holds itself to:

| Severity of the advisory | Target | Mechanism |
| --- | --- | --- |
| **Critical / High** (CVSS ≥ 7.0, or vendor-rated critical/high) | **Patched, or a documented mitigation in place, within 14 days** of the fix being available | Dependabot security update (out-of-band PR) → CI audit gate → merge |
| Medium | Next scheduled weekly Dependabot batch (≤ 30 days) | Grouped weekly PR |
| Low / informational | Reviewed at the monthly routine below | Grouped weekly PR |
| No fix available | Record the decision + compensating control; re-review weekly until a fix ships | Risk register entry |

**Evidence trail** (what an assessor can be shown): the Dependabot PR (opened date), the CI
`security-audit` run on that PR (pip-audit + npm audit), and the merge commit date. The gap between
advisory and merge *is* the measured remediation time — no separate spreadsheet required.

If a critical advisory cannot be patched inside 14 days (e.g. an upstream fix does not yet exist),
record it explicitly: the affected component, why, the compensating control, and the review date.

## The manual routine (monthly, or when an alert fires)

1. **Check:** `uv run pip-audit` and `cd portal && npm audit`. Review the Dependabot PR queue.
2. **Upgrade:** merge the green Dependabot PRs; for a breaking major, bump locally and read the
   changelog. Python deps live in `pyproject.toml`; portal deps in `portal/package.json`.
3. **Re-test (no paid calls):** `REPLAY_MODE=true uv run pytest -q` and `cd portal && npm run
   typecheck && npm run test && npm run build`. Confirm tenant isolation / residency / audit /
   safe-degrade tests stay green. Never run the paid eval just to validate a dependency bump.
4. **Pin discipline:** specifiers are currently floors (`>=`, `^`). A `package-lock.json` pins the
   portal exactly; for Python, consider committing a `uv.lock`/constraints file so production
   installs are reproducible (proposed, not yet enforced).

## Current status (snapshot)

- Python: **no application-dependency CVEs** (`pip-audit` flags only the `pip` tool → fix is
  `pip install -U pip`, a tooling update, not a repo change).
- Portal: **0 vulnerabilities** (`npm audit`, prod and dev).
