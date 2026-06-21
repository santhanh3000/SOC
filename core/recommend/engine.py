"""The recommendation engine — scans a tenant's OWN observed data for evidenced weaknesses.

Each detector returns recommendations that **cite the specific cases / assets / counts** behind
them. Nothing is emitted without citable evidence (the model validator would reject it anyway), and
the engine never pads the list with generic hardening advice. Ranking is transparent (RiskTally),
mirroring the explainable triage score. Pure reads, tenant-scoped via RLS; no LLM here (optional
phrasing is a separate, fact-preserving step).
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime

from core.brand import PRODUCT_NAME
from core.recommend.ranking import RiskTally
from core.schema import (
    Asset,
    Case,
    EntityType,
    EvidenceRef,
    Recommendation,
    RecommendationKind,
    utcnow,
)
from db import repository

logger = logging.getLogger(__name__)

# Techniques / keywords that mark a case as an authentication-gap signal (no/weak MFA, spraying…).
_AUTH_TECHNIQUE_PREFIXES = ("T1110", "T1078", "T1621", "T1556")
_AUTH_KEYWORDS = (
    "mfa",
    "multi-factor",
    "multifactor",
    "legacy auth",
    "failed sign-in",
    "failed login",
    "password spray",
    "brute force",
    "sign-in",
    "signin",
)
_HIGH_PRIORITIES = {"P1", "P2"}
_SCAN_LIMIT = 1000


def _asset_ev(asset: Asset) -> EvidenceRef:
    return EvidenceRef(
        ref_type="asset",
        ref_id=str(asset.id),
        label=asset.name,
        pivot=f"{asset.source}:{asset.source_asset_id}",
        detail=f"internet-facing per {asset.exposure.source.value}",
    )


def _case_ev(case: Case) -> EvidenceRef:
    pivot = case.source_refs[0].source_alert_id if case.source_refs else None
    sev = case.severity.value if case.severity else "?"
    pri = case.priority.value if case.priority else "?"
    return EvidenceRef(
        ref_type="case",
        ref_id=str(case.id),
        label=case.title,
        pivot=pivot,
        detail=f"{pri} / {sev}",
    )


def _metric_ev(label: str, detail: str) -> EvidenceRef:
    return EvidenceRef(ref_type="metric", label=label, detail=detail)


def _is_high(case: Case) -> bool:
    return (case.priority.value if case.priority else "") in _HIGH_PRIORITIES


def _exposed_assets(tenant_id: str, cases: list[Case]) -> list[Recommendation]:
    """Internet-facing assets that have generated cases — the highest-value risk to reduce."""
    out: list[Recommendation] = []
    for asset in repository.internet_facing_assets(tenant_id):
        linked = repository.get_cases_referencing_asset(tenant_id, asset.name)
        if not linked:
            continue  # exposed but no observed activity → not evidenced as a recommendation
        tally = RiskTally()
        tally.add(50, f"{asset.name} is internet-facing (per {asset.exposure.source.value})")
        tally.add(min(20.0, 7.0 * len(linked)), f"{len(linked)} linked case(s)")
        if any(_is_high(c) for c in linked):
            tally.add(20, "at least one high-priority case")
        if asset.first_internet_facing_at is not None:
            tally.add(10, "recently became internet-facing")
        evidence = [_asset_ev(asset)] + [_case_ev(c) for c in linked[:5]]
        out.append(
            Recommendation(
                tenant_id=tenant_id,
                kind=RecommendationKind.exposed_asset,
                dedup_key=f"exposed_asset:{asset.source}:{asset.source_asset_id}",
                title=f"Reduce exposure of internet-facing {asset.asset_type} {asset.name}",
                why_it_matters=(
                    f"{asset.name} is internet-facing (per {asset.exposure.source.value}) and is "
                    f"implicated in {len(linked)} case(s). An exposed asset with active alerts is "
                    "the most likely place a real intrusion starts, so confirm it first."
                ),
                recommended_action=(
                    f"Confirm whether {asset.name} must be reachable from the internet; if not, "
                    "restrict its exposure at the firewall/identity layer, and work the linked "
                    "cases. Your team should evaluate this against the asset's business purpose."
                ),
                priority=tally.priority(),
                risk_score=round(tally.score, 1),
                ranking_rationale=tally.rationale(),
                evidence=evidence,
            )
        )
    return out


def _noisy_sources(tenant_id: str, cases: list[Case]) -> list[Recommendation]:
    """A source/rule producing many confirmed-false-positive cases (tune it to cut noise)."""
    fp_keys = repository.get_confirmed_false_positive_keys(tenant_id)
    if not fp_keys:
        return []  # no feedback yet → no evidence of noise → no recommendation
    by_source: dict[str, list[Case]] = defaultdict(list)
    for case in cases:
        key = case.triage.dedup_key if case.triage else None
        if key in fp_keys:
            for ref in case.source_refs:
                by_source[ref.source].append(case)
                break
    out: list[Recommendation] = []
    for source, fp_cases in by_source.items():
        if len(fp_cases) < 3:
            continue  # not enough confirmed noise to act on
        tally = RiskTally()
        tally.add(20, f"{len(fp_cases)} confirmed false positives from {source}")
        evidence = [
            _metric_ev(
                f"{len(fp_cases)} confirmed false positives",
                f"all from {source}, confirmed by your team",
            )
        ] + [_case_ev(c) for c in fp_cases[:5]]
        out.append(
            Recommendation(
                tenant_id=tenant_id,
                kind=RecommendationKind.noisy_source,
                dedup_key=f"noisy_source:{source}",
                title=f"Tune noisy detections from {source}",
                why_it_matters=(
                    f"Your team confirmed {len(fp_cases)} cases from {source} as false positives. "
                    "High-volume low-value alerts cost analyst time and hide real signals."
                ),
                recommended_action=(
                    f"Review the {source} rule(s) behind these cases and tune the detection "
                    f"threshold or scope. {PRODUCT_NAME} already suppresses confirmed patterns; "
                    "tuning at source reduces the noise upstream."
                ),
                priority=tally.priority(),
                risk_score=round(tally.score, 1),
                ranking_rationale=tally.rationale(),
                evidence=evidence,
            )
        )
    return out


def _unprotected_identity(tenant_id: str, cases: list[Case]) -> list[Recommendation]:
    """Recurring sign-in / authentication-gap cases on accounts (evidence of weak/absent MFA)."""

    def is_auth_case(case: Case) -> bool:
        for tech in case.attack_techniques:
            if tech.technique_id.startswith(_AUTH_TECHNIQUE_PREFIXES):
                return True
        haystack = f"{case.title} {(case.summary or '')}".lower()
        return any(kw in haystack for kw in _AUTH_KEYWORDS)

    accounts: dict[str, list[Case]] = defaultdict(list)
    for case in cases:
        if not is_auth_case(case):
            continue
        for entity in case.entities:
            if entity.type in (EntityType.account, EntityType.identity):
                accounts[entity.value].append(case)
    affected = {a: cs for a, cs in accounts.items() if cs}
    qualifying = [c for cs in affected.values() for c in cs]
    if len(affected) == 0 or len(qualifying) < 2:
        return []  # not enough evidence of a recurring authentication gap
    unique_cases = list({c.id: c for c in qualifying}.values())
    tally = RiskTally()
    tally.add(25, f"{len(unique_cases)} authentication-related case(s)")
    tally.add(min(20.0, 7.0 * len(affected)), f"{len(affected)} account(s) affected")
    accts = ", ".join(sorted(affected)[:4]) + ("…" if len(affected) > 4 else "")
    evidence = [
        _metric_ev(
            f"{len(affected)} account(s) with repeated sign-in alerts",
            f"accounts: {accts}",
        )
    ] + [_case_ev(c) for c in unique_cases[:5]]
    return [
        Recommendation(
            tenant_id=tenant_id,
            kind=RecommendationKind.unprotected_identity,
            dedup_key="unprotected_identity:" + ",".join(sorted(affected)),
            title=f"Strengthen authentication on {len(affected)} account(s) with repeated alerts",
            why_it_matters=(
                f"{len(unique_cases)} sign-in/authentication cases recurred across {len(affected)} "
                "account(s). Repeated auth alerts on the same accounts often indicate missing or "
                "under-used MFA — a common, exploitable gap."
            ),
            recommended_action=(
                f"Review MFA coverage and sign-in policy for: {accts}. Enabling/​enforcing MFA on "
                "these specific accounts closes the gap these cases evidence. Your team should "
                "confirm against your conditional-access policy."
            ),
            priority=tally.priority(),
            risk_score=round(tally.score, 1),
            ranking_rationale=tally.rationale(),
            evidence=evidence,
        )
    ]


def _recurring_entity(tenant_id: str, cases: list[Case]) -> list[Recommendation]:
    """One identity/IP recurring across many cases — a candidate persistent issue worth a look."""
    by_entity: dict[tuple[str, str], list[Case]] = defaultdict(list)
    for case in cases:
        seen: set[tuple[str, str]] = set()
        for entity in case.entities:
            if entity.type not in (EntityType.account, EntityType.identity, EntityType.ip):
                continue
            key = (entity.type.value, entity.value)
            if key in seen:
                continue
            seen.add(key)
            by_entity[key].append(case)
    out: list[Recommendation] = []
    for (etype, value), ecases in by_entity.items():
        if len(ecases) < 3:
            continue
        tally = RiskTally()
        tally.add(min(35.0, 10.0 * len(ecases)), f"{value} appears in {len(ecases)} cases")
        if any(_is_high(c) for c in ecases):
            tally.add(15, "includes a high-priority case")
        evidence = [
            _metric_ev(f"{value} in {len(ecases)} cases", f"{etype} recurring across cases")
        ] + [_case_ev(c) for c in ecases[:5]]
        out.append(
            Recommendation(
                tenant_id=tenant_id,
                kind=RecommendationKind.recurring_entity,
                dedup_key=f"recurring_entity:{etype}:{value}",
                title=f"Investigate {etype} {value} — recurring across {len(ecases)} cases",
                why_it_matters=(
                    f"The {etype} {value} appears in {len(ecases)} separate cases. A single entity "
                    "recurring across many cases can indicate a persistent compromise or a "
                    "misconfiguration generating repeated alerts."
                ),
                recommended_action=(
                    f"Review {value} holistically across the linked cases rather than one at a "
                    "time, to decide whether it is one underlying issue. Advisory — your team "
                    "should confirm before any change."
                ),
                priority=tally.priority(),
                risk_score=round(tally.score, 1),
                ranking_rationale=tally.rationale(),
                evidence=evidence,
            )
        )
    return out


_DETECTORS = (_exposed_assets, _noisy_sources, _unprotected_identity, _recurring_entity)


def generate_recommendations(
    tenant_id: str, *, now: datetime | None = None
) -> list[Recommendation]:
    """Produce evidence-grounded, prioritised recommendations from the tenant's observed data.

    Returns an empty list honestly when the data does not evidence anything — never padded. Each
    recommendation cites the cases/assets/counts behind it and carries a transparent risk ranking.
    """
    now = now or utcnow()
    cases = repository.get_cases(tenant_id, limit=_SCAN_LIMIT)
    recs: list[Recommendation] = []
    for detector in _DETECTORS:
        try:
            for rec in detector(tenant_id, cases):
                if rec.evidence:  # defence-in-depth: never surface an ungrounded recommendation
                    recs.append(rec.model_copy(update={"data_as_of": now}))
        except Exception:  # one detector failing must not sink the rest
            logger.exception(
                "recommendation detector %s failed", getattr(detector, "__name__", "?")
            )
    recs.sort(key=lambda r: r.risk_score, reverse=True)
    return recs
