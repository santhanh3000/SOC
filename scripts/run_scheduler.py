"""Run the OwlSOC background scheduler as a long-running process (OPERATIONAL_HARDENING §1).

Stands up the cadenced jobs — per-tenant ingestion, baseline refresh, and asset/exposure refresh —
separate from the API, so data never goes stale. Enable with ``SCHEDULER_ENABLED=true`` and set the
cadences via the ``*_INTERVAL_SECONDS`` settings. It runs ingestion/refresh ONLY — it never triggers
the paid LLM tier. A failed run is logged, recorded, retried on the next tick, and surfaced via the
operator health view + an alert. Ctrl-C to stop.

    SCHEDULER_ENABLED=true python -m scripts.run_scheduler
"""

from __future__ import annotations

from core.scheduler import main

if __name__ == "__main__":  # pragma: no cover - process entrypoint
    raise SystemExit(main())
