"""Generate → (optionally phrase) → persist recommendations for a tenant (DASHBOARD-S3).

Ties the deterministic engine to the optional LLM-phrasing seam and persistence, with an audit
record for generation. Standalone-first: with no provider configured it produces fully-evidenced
recommendations deterministically; when a tenant has a provider, the LLM may only improve wording
(never invent), inheriting the 2b resilience.
"""

from __future__ import annotations

from datetime import datetime

from core.recommend.engine import generate_recommendations
from core.recommend.enrich import enrich_recommendations
from core.schema import Recommendation
from db import repository


def _resolve_provider(tenant_id: str, audit):
    """Resolve the tenant's resilient judgement provider (NullProvider when none configured)."""
    from core.judgement.registry import load_tenant_config, resolve_provider
    from core.judgement.resilient import ResilientProvider

    config = load_tenant_config(tenant_id)
    return ResilientProvider(
        resolve_provider(tenant_id, config=config, audit=audit),
        tenant_id=tenant_id,
        on_event=audit,
    )


def refresh_recommendations(
    tenant_id: str, *, provider=None, now: datetime | None = None
) -> list[Recommendation]:
    """Regenerate, optionally re-phrase, and persist the tenant's evidenced recommendations.

    Idempotent: a still-evidenced finding updates in place (preserving the client's acknowledge/
    resolve), and an OPEN recommendation that is no longer evidenced is removed. Returns the stored,
    prioritised set.
    """

    def audit(action: str, detail: dict) -> None:
        repository.record_audit(tenant_id, actor="recommend", action=action, detail=detail)

    recs = generate_recommendations(tenant_id, now=now)
    if provider is None:
        provider = _resolve_provider(tenant_id, audit)
    recs = enrich_recommendations(recs, provider=provider, emit=audit)
    stored = repository.save_recommendations(tenant_id, recs)
    repository.record_audit(
        tenant_id,
        actor="recommend",
        action="recommendations_generated",
        detail={"count": len(stored), "kinds": sorted({r.kind for r in stored})},
    )
    return stored
