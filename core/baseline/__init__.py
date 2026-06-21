"""Per-tenant behavioural baselining (Phase 3): deterministic, no LLM, RLS-isolated.

Learns each client's "normal" from a read-only supporting-events feed and scores how abnormal new
activity is. The deviation score is a *signal* that amplifies an existing case's Phase 2a score —
it never raises standalone alerts (the classic UEBA alert-fatigue failure).
"""
