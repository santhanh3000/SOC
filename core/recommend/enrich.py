"""Optional LLM phrasing for recommendations — same constraints as report enrichment (S3).

Recommendations are produced deterministically from evidence (the floor). If a tenant has a
judgement provider enabled, the LLM may improve ONLY the wording of an already-derived,
already-evidenced recommendation — it may not invent recommendations, evidence, or generic advice.
On any provider failure the resilient seam returns None and we keep the deterministic wording. With
no provider (the standalone tier), the deterministic recommendations are the product.
"""

from __future__ import annotations

from collections.abc import Callable

from core.judgement.base import DataDestination
from core.schema import Recommendation


def enrich_recommendations(
    recommendations: list[Recommendation],
    *,
    provider=None,
    emit: Callable[[str, dict], None] | None = None,
) -> list[Recommendation]:
    """Return recommendations with optionally-refined wording; never with changed facts.

    Mirrors :func:`core.report.build.report_for_case`: deterministic first, optional provider
    refinement of prose only, degrade to deterministic on any failure.
    """
    emit_fn = emit if callable(emit) else (lambda action, detail: None)
    if not recommendations or provider is None:
        return recommendations
    if getattr(provider, "data_destination", DataDestination.none) == DataDestination.none:
        return recommendations
    refined = provider.refine_recommendations(recommendations)
    if refined is None:
        emit_fn("recommendations_phrasing_degraded", {"count": len(recommendations)})
        return recommendations
    emit_fn("recommendations_phrased", {"count": len(refined)})
    return refined
