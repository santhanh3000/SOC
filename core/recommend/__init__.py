"""Evidence-grounded posture recommendations (DASHBOARD-S3).

OwlSOC recommends ONLY what its own observed data evidences; every recommendation cites the finding
that motivated it. No generic best-practice padding — the engine emits nothing rather than guess.
Read-only / advisory: acting stays the Phase 8 (human-gated) / Phase 9 (autonomy) path.
"""

from __future__ import annotations

from .engine import generate_recommendations
from .enrich import enrich_recommendations
from .service import refresh_recommendations

__all__ = [
    "enrich_recommendations",
    "generate_recommendations",
    "refresh_recommendations",
]
