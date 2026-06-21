"""Graduated autonomous response — the decision rails (Phase 9, CLAUDE.md §1, §7).

Autonomy is **earned, narrow, reversible, opt-in, and rail-guarded**. This module decides — for one
recommended action on one case — whether it may execute autonomously (``auto_notify``) or must fall
back to the Phase 8 human-approval gate (``recommend``). It NEVER executes; it only decides. The
caller (the pipeline) executes an autonomous decision through the same executor + write-grant +
kill-switch path as a human-approved action.

Every rail below is fail-closed: any check that is not satisfied returns ``recommend``. The function
is pure and dependency-injected (no DB, no I/O) so every rail is unit-testable, and so the
decision's control flow can NEVER be influenced by ingested/untrusted content:

* the **action type** and **target** come from ``action`` (built deterministically by
  ``recommend_actions`` from validated ``case.entities``/``case.indicators``), never from model
  output or alert text;
* the **verdict** (is_true_positive, confidence) comes from ``case.triage`` (grounded + validated in
  Phase 2c), never from free-text;
* the **allowlist**, **critical-asset list**, **confidence floor**, and **rate limit** are operator/
  client-controlled config passed in by the caller.

So hostile alert/email/intel content cannot trigger an autonomous action, redirect its target, or
point it at a critical asset (tested in tests/test_autonomy.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from core.respond.actions import ActionType, ResponseAction
from core.schema import Case


class ResponseMode(StrEnum):
    recommend = "recommend"  # Phase 8 default: propose → human approves
    auto_notify = "auto_notify"  # Phase 9: execute immediately, then notify + offer undo


@dataclass(frozen=True)
class AutonomyGrant:
    """A client's explicit, recorded pre-authorisation for one action type (the crux of §3).

    No autonomous capability exists for a tenant+action until such a grant exists with
    ``mode == auto_notify``. ``allow_disruptive`` is a *separate, higher-friction* opt-in required
    before a disruptive/high-blast action could ever be eligible (still subject to every rail).
    """

    tenant_id: str
    action_type: ActionType
    mode: ResponseMode = ResponseMode.recommend
    allow_disruptive: bool = False
    confidence_floor: float | None = None  # overrides the global floor when set (higher only)
    authorized_by: str | None = None  # the human who pre-authorised (audit / contract record)
    version: int = 1


@dataclass(frozen=True)
class AutonomyConfig:
    """Global autonomy parameters (from core.config / Settings)."""

    enabled: bool  # MASTER SWITCH — False until eval calibration is verified
    default_confidence_floor: float
    max_actions_per_window: int
    window_seconds: int


@dataclass(frozen=True)
class AutonomyDecision:
    autonomous: bool  # True ONLY if every rail passed and it may auto-execute
    mode: ResponseMode
    reason: str  # human-readable basis, audited verbatim
    rail: str  # short machine tag for the deciding rail (telemetry / tests)


def grant_from_row(row: dict) -> AutonomyGrant:
    """Build an AutonomyGrant from a DB row (repository.get_autonomy_grant)."""
    return AutonomyGrant(
        tenant_id=row["tenant_id"],
        action_type=ActionType(row["action_type"]),
        mode=ResponseMode(row["mode"]),
        allow_disruptive=bool(row["allow_disruptive"]),
        confidence_floor=row["confidence_floor"],
        authorized_by=row["authorized_by"],
        version=row["version"],
    )


def _recommend(reason: str, rail: str) -> AutonomyDecision:
    return AutonomyDecision(autonomous=False, mode=ResponseMode.recommend, reason=reason, rail=rail)


def _normalise(value: str) -> str:
    return value.strip().lower()


def decide_autonomy(
    case: Case,
    action: ResponseAction,
    *,
    grant: AutonomyGrant | None,
    critical_assets: set[str],
    recent_autonomous_count: int,
    config: AutonomyConfig,
    kill_switch: bool,
) -> AutonomyDecision:
    """Decide whether ``action`` may execute autonomously. Fail-closed at every step."""
    spec = action.spec()

    # Rail 0 — MASTER SWITCH. With autonomy globally disabled, nothing is ever autonomous. This is
    # the structural gate tied to the eval-calibration prerequisite (PHASE-09).
    if not config.enabled:
        return _recommend("autonomy globally disabled (master switch off)", "master_switch")

    # Rail 1 — kill-switch halts autonomy instantly (recommendations still flow).
    if kill_switch:
        return _recommend("kill-switch engaged", "kill_switch")

    # Rail 2 — explicit per-tenant, per-action pre-authorisation in auto_notify mode (§3). No grant
    # ⇒ recommend. Autonomy is never on by default.
    if grant is None or grant.mode is not ResponseMode.auto_notify:
        return _recommend(
            f"no autonomy pre-authorisation for {action.type.value}", "not_preauthorised"
        )

    # Rail 3 — eligibility: only reversible + low-blast actions are ever autonomy-eligible. A
    # disruptive/high-blast action stays human-gated unless the client SEPARATELY opted into
    # autonomous disruptive response (allow_disruptive) — a distinct, higher-friction grant.
    if not spec.autonomy_eligible and not grant.allow_disruptive:
        return _recommend(
            f"{action.type.value} is {spec.reversibility.value}/{spec.blast_radius.value}-blast — "
            "human-gated by default",
            "not_eligible",
        )

    # Rail 4 — must be a CONFIRMED true positive. The deterministic tier never sets this (it leaves
    # is_true_positive None), so autonomy can only ever fire on a verified LLM verdict.
    verdict = case.triage
    if verdict is None or verdict.is_true_positive is not True:
        return _recommend("not a confirmed true positive", "not_true_positive")

    # Rail 5 — confidence floor, tied to MEASURED eval calibration. A grant may set a HIGHER floor.
    floor = max(config.default_confidence_floor, grant.confidence_floor or 0.0)
    if verdict.confidence is None or verdict.confidence < floor:
        return _recommend(
            f"confidence {verdict.confidence} below autonomy floor {floor}", "below_floor"
        )

    # Rail 6 — CRITICAL-ASSET PROTECTION (headline). OwlSOC may NEVER autonomously act on a
    # client-tagged critical asset, regardless of confidence. The target comes from validated case
    # data, never from ingested content.
    if _normalise(action.target_entity) in {_normalise(a) for a in critical_assets}:
        return _recommend(
            f"target {action.target_entity!r} is a critical asset — human required",
            "critical_asset",
        )

    # Rail 7 — rate-limit / circuit breaker. Mass autonomous action is the signature of a real
    # catastrophe OR OwlSOC being weaponised; either way a human must see it.
    if recent_autonomous_count >= config.max_actions_per_window:
        return _recommend(
            f"autonomy rate limit tripped ({recent_autonomous_count} in window) — human required",
            "rate_limited",
        )

    # All rails passed.
    return AutonomyDecision(
        autonomous=True,
        mode=ResponseMode.auto_notify,
        reason=(
            f"reversible+low-blast, confirmed TP at confidence {verdict.confidence} ≥ {floor}, "
            f"pre-authorised by {grant.authorized_by or 'client'}, rails passed"
        ),
        rail="autonomous",
    )
