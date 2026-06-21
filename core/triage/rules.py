"""The triage rule set — data, not logic.

Each rule is a row of data: an id, a human description, the points it contributes, a predicate
over :class:`CaseFeatures`, and an optional next-step template. Add or edit rules here without
touching the scoring engine; every new rule must come with a test (PHASE-02). There is no LLM —
predicates are ordinary, inspectable Python.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from core.schema import Severity
from core.triage.features import CaseFeatures


@dataclass(frozen=True)
class Rule:
    rule_id: str
    description: str
    points: float
    predicate: Callable[[CaseFeatures], bool]
    next_step: str | None = None


# Exactly one severity-tier rule fires per case (informational contributes nothing); the additive
# rules layer blast-radius and corroboration signals on top.
RULES: tuple[Rule, ...] = (
    Rule(
        "severity_critical",
        "Source severity is critical",
        75.0,
        lambda f: f.max_severity is Severity.critical,
    ),
    Rule(
        "severity_high",
        "Source severity is high",
        50.0,
        lambda f: f.max_severity is Severity.high,
    ),
    Rule(
        "severity_medium",
        "Source severity is medium",
        25.0,
        lambda f: f.max_severity is Severity.medium,
    ),
    Rule(
        "severity_low",
        "Source severity is low",
        10.0,
        lambda f: f.max_severity is Severity.low,
    ),
    Rule(
        "privileged_identity",
        "A privileged identity is involved",
        20.0,
        lambda f: f.has_privileged_identity,
        next_step=(
            "Review recent activity for the privileged identity and rotate its credentials if "
            "warranted."
        ),
    ),
    Rule(
        "critical_asset",
        "A business-critical asset is involved",
        20.0,
        lambda f: f.has_critical_asset,
        next_step="Escalate handling — a business-critical asset is affected.",
    ),
    Rule(
        "external_ip_indicator",
        "Communication with an external/public IP",
        10.0,
        lambda f: f.has_external_ip,
        next_step=(
            "Check the external IP indicator(s) against threat intelligence; block at the "
            "firewall after approval if malicious."
        ),
    ),
    Rule(
        "multi_alert_correlation",
        "Multiple correlated alerts in this case",
        15.0,
        lambda f: f.alert_count >= 3,
        next_step="Review the full sequence of correlated alerts together as one incident.",
    ),
    Rule(
        "multi_source_corroboration",
        "Corroborated across multiple sources",
        10.0,
        lambda f: len(f.sources) >= 2,
        next_step="Corroborated across multiple tools — treat with higher confidence.",
    ),
)
