"""The deterministic scoring engine.

Turns :class:`CaseFeatures` into a score, severity, priority, and a templated narrative by
iterating the RULES *data*. It contains no rule-specific logic of its own, and produces a fully
explainable ``score_breakdown`` — no opaque numbers, no model output (CLAUDE.md §10).
"""

from __future__ import annotations

from core.assets.signal import AssetSignal
from core.schema import DeviationResult, Priority, ScoreContribution, Severity
from core.triage.features import CaseFeatures
from core.triage.rules import RULES, Rule

# Score -> severity. Thresholds are chosen so a single source-severity rule never under-rates the
# source (a lone "high" alert scores 50 -> high), while additive signals can escalate it.
_SEVERITY_THRESHOLDS: tuple[tuple[float, Severity], ...] = (
    (75.0, Severity.critical),
    (50.0, Severity.high),
    (25.0, Severity.medium),
    (10.0, Severity.low),
)

_PRIORITY_BY_SEVERITY = {
    Severity.critical: Priority.p1,
    Severity.high: Priority.p2,
    Severity.medium: Priority.p3,
    Severity.low: Priority.p4,
    Severity.informational: Priority.p4,
}

# One-step escalation when blast-radius signals are present (capped at P1).
_ESCALATE = {
    Priority.p4: Priority.p3,
    Priority.p3: Priority.p2,
    Priority.p2: Priority.p1,
    Priority.p1: Priority.p1,
}


def fired_rules(features: CaseFeatures) -> list[Rule]:
    return [rule for rule in RULES if rule.predicate(features)]


# Maximum points a fully-abnormal, fully-mature baseline deviation can add to a case (Phase 3).
_MAX_DEVIATION_POINTS = 25.0

# Points removed when the client IT team has confirmed this pattern is a false positive (Phase 8
# feedback). Large enough to drop a previously-high case down the scale, and fully visible in the
# breakdown — feedback suppresses transparently, it does not silently hide a case.
_FP_SUPPRESSION_POINTS = 60.0

# Exposure amplifiers (DASHBOARD-S2). Like baseline deviation, these only amplify a case that
# already exists from an alert — a signal, never a standalone alarm. Newly-internet-facing is the
# stronger signal (the change a SOC should flag); a standing internet-facing asset adds less.
_NEWLY_EXPOSED_POINTS = 20.0
_INTERNET_FACING_POINTS = 10.0


def score_case(
    features: CaseFeatures,
    *,
    deviation: DeviationResult | None = None,
    asset_signal: AssetSignal | None = None,
    suppressed: bool = False,
) -> tuple[float, list[ScoreContribution]]:
    breakdown = [
        ScoreContribution(rule_id=rule.rule_id, description=rule.description, points=rule.points)
        for rule in fired_rules(features)
    ]
    if deviation is not None:
        # Deviation only amplifies an existing case (it never mints one); maturity gating is
        # already baked into deviation.weighted_score (PHASE-03 signal-not-alert rule).
        points = round(deviation.weighted_score * _MAX_DEVIATION_POINTS, 1)
        if points > 0:
            breakdown.append(
                ScoreContribution(
                    rule_id="baseline_deviation",
                    description=f"Baseline deviation ({deviation.summary()})",
                    points=points,
                )
            )
    if asset_signal is not None:
        # Exposure (Stage 2). A confident internet-facing asset adds points; a newly-exposed one
        # adds more. Provenance is in the description so the breakdown stays explainable.
        if asset_signal.newly_internet_facing:
            breakdown.append(
                ScoreContribution(
                    rule_id="newly_exposed_asset",
                    description=(
                        f"Case involves a newly internet-facing asset "
                        f"({asset_signal.summary()})"
                    ),
                    points=_NEWLY_EXPOSED_POINTS,
                )
            )
        elif asset_signal.internet_facing:
            breakdown.append(
                ScoreContribution(
                    rule_id="internet_facing_asset",
                    description=(
                        f"Case involves an internet-facing asset ({asset_signal.summary()})"
                    ),
                    points=_INTERNET_FACING_POINTS,
                )
            )
    if suppressed:
        breakdown.append(
            ScoreContribution(
                rule_id="confirmed_false_positive",
                description="Confirmed false positive by the client IT team (Phase 8 feedback)",
                points=-_FP_SUPPRESSION_POINTS,
            )
        )
    return sum(c.points for c in breakdown), breakdown


def severity_from_score(score: float) -> Severity:
    for threshold, severity in _SEVERITY_THRESHOLDS:
        if score >= threshold:
            return severity
    return Severity.informational


def _has_blast_radius(features: CaseFeatures) -> bool:
    return (
        features.has_privileged_identity
        or features.has_critical_asset
        or features.alert_count >= 3
        or len(features.sources) >= 2
    )


def priority_from(severity: Severity, features: CaseFeatures) -> Priority:
    """Priority = severity, escalated one step if the case has blast-radius signals."""
    base = _PRIORITY_BY_SEVERITY[severity]
    return _ESCALATE[base] if _has_blast_radius(features) else base


def build_summary(features: CaseFeatures, severity: Severity, priority: Priority) -> str:
    """A templated one-liner built from the facts — never model-generated."""
    alert = features.primary_alert
    parts = [f'{severity.value.title()}-severity case ({priority.value}): "{alert.title}"']
    if features.primary_entity is not None:
        parts.append(
            f"involving {features.primary_entity.type.value} {features.primary_entity.value}"
        )
    count = features.alert_count
    parts.append(
        f"— {count} alert{'s' if count != 1 else ''} from {', '.join(sorted(features.sources))}"
    )
    flags = []
    if features.has_privileged_identity:
        flags.append("privileged identity")
    if features.has_critical_asset:
        flags.append("business-critical asset")
    if features.has_external_ip:
        flags.append("external IP indicator")
    summary = " ".join(parts)
    if flags:
        summary += " [" + "; ".join(flags) + "]"
    return summary + "."


def build_next_steps(features: CaseFeatures) -> list[str]:
    """A templated checklist for the client IT team, keyed off the fired rules."""
    alert = features.primary_alert
    steps = [
        f"Confirm whether this is a true or false positive in the originating tool "
        f"({alert.source}, id {alert.source_alert_id})."
    ]
    steps.extend(rule.next_step for rule in fired_rules(features) if rule.next_step)
    return steps
