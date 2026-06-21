"""Deterministic, explainable deviation scoring with cold-start (maturity) gating.

Compares an entity's *new* activity against its learned baseline and produces a transparent
``DeviationResult``: which features are abnormal, how confident we are (from baseline maturity),
and a weighted score. No opaque numbers, no LLM.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC

from core.baseline.profiles import EntityProfile
from core.schema import Alert, DeviationResult, DeviationSignal, EntityType, IndicatorType

# Per-feature contribution to the raw abnormality score (sums to ~1.0 if all are new).
_FEATURE_WEIGHTS = {"country": 0.35, "asn": 0.25, "ip": 0.15, "hour": 0.15, "service": 0.10}
_IMMATURE_THRESHOLD = 0.5  # below this maturity, flag low confidence in the breakdown

_ENTITY_PRIORITY = (EntityType.account, EntityType.identity, EntityType.host)


@dataclass
class Activity:
    """The new activity to test against a baseline (extracted from a case's alerts)."""

    entity_type: EntityType
    entity: str
    country: str | None = None
    asn: str | None = None
    ip: str | None = None
    hour: int | None = None
    service: str | None = None


def _country_from_geo(geo: object) -> str | None:
    # "Berlin, DE" -> "DE"; "DE" -> "DE".
    if not isinstance(geo, str) or not geo.strip():
        return None
    return geo.split(",")[-1].strip() or None


def activity_from_alerts(alerts: list[Alert]) -> Activity | None:
    """Extract the primary entity's activity features from a case's alerts."""
    primary = None
    for etype in _ENTITY_PRIORITY:
        for alert in alerts:
            for entity in alert.entities:
                if entity.type is etype:
                    primary = entity
                    break
            if primary:
                break
        if primary:
            break
    if primary is None:
        return None

    country = asn = ip = None
    for alert in alerts:
        for entity in alert.entities:
            country = (
                country
                or entity.attributes.get("country")
                or _country_from_geo(entity.attributes.get("geo"))
            )
            if entity.attributes.get("asn") is not None:
                asn = asn or str(entity.attributes["asn"])
            if entity.type is EntityType.ip and ip is None:
                ip = entity.value
        for indicator in alert.indicators:
            if indicator.type in (IndicatorType.ipv4, IndicatorType.ipv6) and ip is None:
                ip = indicator.value

    # Baseline hours are learned in UTC, so normalise the activity hour to UTC too — timestamps
    # reloaded from Postgres come back in the session timezone, which would otherwise skew it.
    moments = [a.created_at or a.received_at for a in alerts]
    hour = min(moments).astimezone(UTC).hour if moments else None
    return Activity(
        entity_type=primary.type,
        entity=primary.value,
        country=country,
        asn=asn,
        ip=ip,
        hour=hour,
    )


def evaluate(profile: EntityProfile, activity: Activity) -> DeviationResult:
    """Score how abnormal ``activity`` is vs ``profile`` — explainable, maturity-gated."""
    signals: list[DeviationSignal] = []
    score = 0.0

    checks = (
        ("country", activity.country, profile.countries),
        ("asn", activity.asn, profile.asns),
        ("ip", activity.ip, profile.ips),
        ("hour", None if activity.hour is None else str(activity.hour), profile.hours),
        ("service", activity.service, profile.services),
    )
    for feature, observed, seen in checks:
        if observed is None:
            continue
        abnormal = observed not in seen
        if abnormal:
            score += _FEATURE_WEIGHTS[feature]
        signals.append(
            DeviationSignal(
                feature=feature,
                observed=observed,
                abnormal=abnormal,
                reason=(
                    f"{feature} '{observed}' never seen in baseline"
                    if abnormal
                    else f"{feature} '{observed}' is within baseline"
                ),
            )
        )

    score = min(1.0, score)
    confidence = profile.maturity()
    if confidence < _IMMATURE_THRESHOLD:
        signals.append(
            DeviationSignal(
                feature="baseline",
                observed=f"{profile.event_count:.0f} events",
                abnormal=False,
                reason="baseline immature: low confidence",
            )
        )
    return DeviationResult(
        entity_type=profile.entity_type,
        entity=profile.entity,
        score=score,
        confidence=confidence,
        weighted_score=round(score * confidence, 4),
        breakdown=signals,
    )
