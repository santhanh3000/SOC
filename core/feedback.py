"""Feedback loop (Phase 8, Part C): capture the IT team's verdict and feed it back — per-tenant.

A confirmed verdict does two transparent, per-tenant things (no black-box ML, no cross-tenant
learning — CLAUDE.md §7):

* it is stored on the case (``Case.feedback``) and as a queryable signal, so deterministic triage
  **suppresses** a confirmed false-positive pattern on future runs (visible in the score_breakdown);
* a confirmed-benign verdict **reinforces the Phase 3 baseline** — the case's IoCs are folded into
  the entity's "normal", so the same activity deviates less next time.
"""

from __future__ import annotations

import logging
from uuid import UUID

from core.schema import Case, CaseFeedback, EntityType, IndicatorType, utcnow

logger = logging.getLogger(__name__)


def record_feedback(
    tenant_id: str,
    case_id: UUID | str,
    *,
    is_true_positive: bool | None,
    submitted_by: str | None = None,
    note: str | None = None,
) -> Case | None:
    """Record an IT-team verdict for a case (per-tenant). Returns the updated case, or None."""
    from db.repository import get_case, record_audit, save_case, save_feedback_signal

    case = get_case(tenant_id, case_id)
    if case is None:
        return None

    case.feedback = CaseFeedback(
        is_true_positive=is_true_positive,
        note=note,
        submitted_by=submitted_by,
        submitted_at=utcnow(),
    )
    case.updated_at = utcnow()
    save_case(case)

    dedup_key = case.triage.dedup_key if case.triage else str(case.id)
    save_feedback_signal(
        tenant_id,
        dedup_key=dedup_key,
        is_true_positive=is_true_positive,
        submitted_by=submitted_by,
        note=note,
    )
    if is_true_positive is False:
        _reinforce_baseline(tenant_id, case)

    record_audit(
        tenant_id,
        actor=submitted_by or "client",
        action="feedback_recorded",
        target=str(case_id),
        detail={"is_true_positive": is_true_positive},
    )
    return case


def _reinforce_baseline(tenant_id: str, case: Case) -> None:
    """Fold a confirmed-benign case's IoCs into the entity baseline (per-tenant; lowers future
    deviation for the same pattern). Strictly this tenant's own profile — never cross-tenant."""
    from core.baseline.profiles import EntityProfile
    from db.repository import get_profile, save_profile

    entity = next(
        (e for e in case.entities if e.type in (EntityType.account, EntityType.identity)),
        None,
    )
    if entity is None:
        return
    ips = [
        indicator.value
        for indicator in case.indicators
        if indicator.type in (IndicatorType.ipv4, IndicatorType.ipv6)
    ]
    if not ips:
        return

    profile = get_profile(tenant_id, entity.type, entity.value) or EntityProfile(
        tenant_id=tenant_id, entity_type=entity.type, entity=entity.value
    )
    for ip in ips:
        profile.ips[ip] = profile.ips.get(ip, 0.0) + 1.0
    profile.event_count += 1.0
    save_profile(profile)
    logger.info(
        "feedback reinforced baseline for %s/%s (+%d IoC) in %s",
        entity.type.value,
        entity.value,
        len(ips),
        tenant_id,
    )
