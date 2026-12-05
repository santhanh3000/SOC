"""Triage engine: deterministic correlate -> score, then resilient per-tenant AI enrichment.

Axis 1 (deterministic) always runs and produces a scored Case. Axis 2 (optional AI judgement) is
applied through a per-tenant, resilient provider that degrades to the deterministic verdict on any
failure (CLAUDE.md §2). With the default resolver (NullProvider) the output is pure Phase 2a.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Callable

from core.assets.signal import AssetSignal
from core.judgement import NullProvider, ResilientProvider
from core.schema import (
    Alert,
    AttackTechnique,
    Case,
    CaseStatus,
    DeviationResult,
    Entity,
    Indicator,
    Priority,
    ReportSource,
    SourceRef,
    TriageVerdict,
    VerdictSource,
)
from core.triage.correlate import correlate, dedup_key
from core.triage.features import compute_features
from core.triage.scoring import (
    build_next_steps,
    build_summary,
    priority_from,
    score_case,
    severity_from_score,
)

logger = logging.getLogger(__name__)


def triage_deterministic(
    case_alerts: list[Alert],
    *,
    deviation: DeviationResult | None = None,
    asset_signal: AssetSignal | None = None,
    suppressed: bool = False,
) -> TriageVerdict:
    """Produce a deterministic TriageVerdict for one correlated group of alerts.

    ``asset_signal`` optionally amplifies the score when the case touches an internet-facing /
    newly-exposed asset (DASHBOARD-S2). ``suppressed`` applies the Phase 8 feedback suppression for
    a confirmed false-positive pattern.
    """
    features = compute_features(case_alerts)
    score, breakdown = score_case(
        features, deviation=deviation, asset_signal=asset_signal, suppressed=suppressed
    )
    severity = severity_from_score(score)
    priority = priority_from(severity, features)
    return TriageVerdict(
        verdict_source=VerdictSource.deterministic,
        severity=severity,
        priority=priority,
        score=score,
        score_breakdown=breakdown,
        is_true_positive=None,  # deterministic rules do not guess TP/FP (PHASE-02)
        summary=build_summary(features, severity, priority),
        recommended_next_steps=build_next_steps(features),
        dedup_key=dedup_key(features.primary_alert),
    )


def _dedup_indicators(alerts: list[Alert]) -> list[Indicator]:
    seen: set[tuple[str, str]] = set()
    out: list[Indicator] = []
    for alert in alerts:
        for indicator in alert.indicators:
            key = (indicator.type.value, indicator.value)
            if key not in seen:
                seen.add(key)
                out.append(indicator)
    return out


def _dedup_entities(alerts: list[Alert]) -> list[Entity]:
    seen: set[tuple[str, str]] = set()
    out: list[Entity] = []
    for alert in alerts:
        for entity in alert.entities:
            key = (entity.type.value, entity.value)
            if key not in seen:
                seen.add(key)
                out.append(entity)
    return out


def _aggregate_techniques(alerts: list[Alert]) -> list[AttackTechnique]:
    seen: set[str] = set()
    out: list[AttackTechnique] = []
    for alert in alerts:
        for technique in alert.attack_techniques:
            if technique.technique_id not in seen:
                seen.add(technique.technique_id)
                out.append(technique)
    return out


def _assemble_case(tenant_id: str, group: list[Alert], verdict: TriageVerdict) -> Case:
    primary = next((a for a in group if dedup_key(a) == verdict.dedup_key), group[0])
    title = primary.title if len(group) == 1 else f"{primary.title} (+{len(group) - 1} correlated)"
    return Case(
        tenant_id=tenant_id,
        title=title,
        status=CaseStatus.needs_confirmation,  # the machine is never the final word (§2/§3)
        severity=verdict.severity,
        priority=verdict.priority,
        alert_ids=[a.id for a in group],
        source_refs=[
            SourceRef(
                source=a.source,
                source_alert_id=a.source_alert_id,
                source_product=a.source_product,
            )
            for a in group
        ],
        entities=_dedup_entities(group),
        indicators=_dedup_indicators(group),
        attack_techniques=_aggregate_techniques(group),
        triage=verdict,
    )


ProviderResolver = Callable[[str], ResilientProvider]
DeviationResolver = Callable[[list[Alert]], DeviationResult | None]
AssetSignalResolver = Callable[[list[Alert]], AssetSignal | None]

# Cases at or above this priority are investigated (Axis 2, when a provider is enabled).
_INVESTIGATE_PRIORITIES = frozenset({Priority.p1, Priority.p2})


def _should_investigate(case: Case) -> bool:
    return case.triage is not None and case.priority in _INVESTIGATE_PRIORITIES


def _null_resolver(tenant_id: str) -> ResilientProvider:
    return ResilientProvider(NullProvider(), tenant_id=tenant_id)


SuppressionResolver = Callable[[list[Alert]], bool]


def build_cases(
    alerts: list[Alert],
    *,
    resolve: ProviderResolver | None = None,
    deviation_for: DeviationResolver | None = None,
    asset_signal_for: AssetSignalResolver | None = None,
    suppressed_for: SuppressionResolver | None = None,
) -> list[Case]:
    """Correlate alerts and build triaged Cases.

    ``resolve`` maps a tenant to its resilient judgement provider (default: inert NullProvider).
    ``deviation_for`` optionally returns a baseline deviation for a group, which amplifies the
    deterministic score; ``asset_signal_for`` optionally returns the Stage 2 exposure signal for a
    group (a newly-internet-facing asset amplifies the score); ``suppressed_for`` optionally flags a
    group as a confirmed false positive (Phase 8 feedback) which suppresses its score. With none,
    the output is pure deterministic triage.
    """
    resolve = resolve or _null_resolver
    by_tenant: dict[str, list[Alert]] = defaultdict(list)
    for alert in alerts:
        by_tenant[alert.tenant_id].append(alert)
    cases: list[Case] = []
    for tenant_id, tenant_alerts in by_tenant.items():
        provider = resolve(tenant_id)  # one resilient provider per tenant (breaker persists)
        for group in correlate(tenant_alerts):
            deviation = deviation_for(group) if deviation_for else None
            asset_signal = asset_signal_for(group) if asset_signal_for else None
            suppressed = suppressed_for(group) if suppressed_for else False
            deterministic = triage_deterministic(
                group, deviation=deviation, asset_signal=asset_signal, suppressed=suppressed
            )
            case = _assemble_case(tenant_id, group, deterministic)
            outcome = provider.enrich(case)
            case.deterministic_triage = deterministic  # keep Axis-1 verdict for comparison
            case.triage = outcome.verdict  # final verdict (enriched, or deterministic on degrade)
            case.severity = outcome.verdict.severity
            case.priority = outcome.verdict.priority
            case.degraded = outcome.degraded
            cases.append(case)
    return cases


def _recommend_and_maybe_autonomous(
    tenant_id: str, cases: list[Case], *, audit: Callable[..., None]
) -> tuple[int, int]:
    """Persist recommended actions for high-priority cases; autonomously execute the eligible ones.

    Returns ``(recommended_count, autonomously_executed_count)``. Autonomy is fully fail-closed: the
    master switch, pre-authorisation, eligibility, confirmed-TP, confidence floor, critical-asset,
    rate-limit, and kill-switch rails all gate it (``core.respond.autonomy.decide_autonomy``). With
    the master switch off (the default until eval calibration is verified) NOTHING auto-executes.
    """
    from core.config import get_settings
    from core.respond.actions import recommend_actions
    from core.respond.autonomy import (
        AutonomyConfig,
        decide_autonomy,
        grant_from_row,
    )
    from core.respond.executor import (
        ExecutionDenied,
        ExecutionHalted,
        execute_autonomous,
        resolve_responder,
    )
    from core.respond.notify import build_notification, default_sink
    from db.repository import (
        count_recent_autonomous_actions,
        get_autonomy_grant,
        get_write_grant,
        list_critical_assets,
        save_response_action,
    )

    settings = get_settings()
    autonomy_on = settings.autonomy_enabled
    autonomy_config = AutonomyConfig(
        enabled=autonomy_on,
        default_confidence_floor=settings.autonomy_confidence_floor,
        max_actions_per_window=settings.autonomy_max_actions_per_window,
        window_seconds=settings.autonomy_window_seconds,
    )
    critical_assets = list_critical_assets(tenant_id) if autonomy_on else set()

    recommended = 0
    auto_executed = 0
    for case in cases:
        if case.priority not in _INVESTIGATE_PRIORITIES:
            continue
        for action in recommend_actions(case):
            save_response_action(action)  # always recorded as a recommendation first
            recommended += 1
            if not autonomy_on:
                continue
            grant_row = get_autonomy_grant(tenant_id, action.type.value)
            grant = grant_from_row(grant_row) if grant_row else None
            recent = count_recent_autonomous_actions(
                tenant_id, window_seconds=settings.autonomy_window_seconds
            )
            decision = decide_autonomy(
                case,
                action,
                grant=grant,
                critical_assets=critical_assets,
                recent_autonomous_count=recent,
                config=autonomy_config,
                kill_switch=settings.response_kill_switch,
            )
            audit(
                tenant_id,
                actor="autonomy",
                action="autonomy_decision",
                target=str(action.id),
                detail={
                    "type": action.type.value,
                    "target": action.target_entity,
                    "autonomous": decision.autonomous,
                    "rail": decision.rail,
                    "reason": decision.reason,
                },
            )
            if not decision.autonomous:
                continue
            # Autonomy authorised the action; execution still enforces the SEPARATE write-scope
            # grant + kill-switch (defence in depth). A capability refusal is recorded, not fatal.
            try:
                executed = execute_autonomous(
                    action,
                    decided_by=f"autonomy:{grant.authorized_by or 'client'}",
                    connector=resolve_responder(action.source),
                    has_grant=get_write_grant(tenant_id, action.type.value),
                    kill_switch=settings.response_kill_switch,
                )
            except (ExecutionDenied, ExecutionHalted) as exc:
                audit(
                    tenant_id,
                    actor="autonomy",
                    action="autonomous_execution_refused",
                    target=str(action.id),
                    detail={"type": action.type.value, "reason": str(exc)},
                )
                continue
            save_response_action(executed)
            default_sink(build_notification(executed, why=decision.reason))
            audit(
                tenant_id,
                actor="autonomy",
                action="autonomous_executed",
                target=str(action.id),
                detail={"type": action.type.value, "status": executed.status.value},
            )
            if executed.status.value == "done":
                auto_executed += 1
    return recommended, auto_executed


def triage_run(
    tenant_id: str,
    *,
    resolve: ProviderResolver | None = None,
    deviation_for: DeviationResolver | None = None,
    investigate: bool = True,
) -> list[Case]:
    """Fetch alerts, triage (resilient enrichment + baseline deviation), optionally investigate."""
    from core.baseline.service import deviation_for_case
    from core.investigate.engine import investigate_case
    from core.judgement.base import DataDestination
    from core.judgement.registry import load_tenant_config, resolve_provider
    from core.report.build import report_for_case
    from db.repository import (
        get_alerts,
        get_confirmed_false_positive_keys,
        record_audit,
        save_case,
        save_report,
    )

    def audit(action: str, detail: dict) -> None:
        record_audit(tenant_id, actor="judgement", action=action, detail=detail)

    # One resilient provider per tenant per run, reused for enrichment AND investigation so the
    # circuit breaker accumulates across both (a down provider trips once, then everything skips).
    config = load_tenant_config(tenant_id)
    if resolve is not None:
        provider = resolve(tenant_id)
    else:
        provider = ResilientProvider(
            resolve_provider(tenant_id, config=config, audit=audit),
            tenant_id=tenant_id,
            on_event=audit,
        )

    if deviation_for is None:

        def deviation_for(group: list[Alert]) -> DeviationResult | None:
            return deviation_for_case(tenant_id, group)

    # Stage 2 exposure signal: amplify a case that touches a known internet-facing / newly-exposed
    # asset. Read-only, tenant-scoped; absent assets simply yield no signal.
    from core.assets.service import asset_signal_for_case

    def asset_signal_for(group: list[Alert]) -> AssetSignal | None:
        return asset_signal_for_case(tenant_id, group)

    # Phase 8 feedback: suppress patterns the tenant's IT team confirmed as false positives. Loaded
    # per-tenant (RLS), never cross-tenant. A confirmed-FP case re-triages far down the scale, with
    # the suppression shown transparently in its score_breakdown.
    confirmed_fp = get_confirmed_false_positive_keys(tenant_id)

    def suppressed_for(group: list[Alert]) -> bool:
        return dedup_key(compute_features(group).primary_alert) in confirmed_fp

    alerts = get_alerts(tenant_id, limit=1000)
    cases = build_cases(
        alerts,
        resolve=lambda _tenant: provider,
        deviation_for=deviation_for,
        asset_signal_for=asset_signal_for,
        suppressed_for=suppressed_for,
    )

    if investigate:
        allow_egress = DataDestination.anthropic_api in config.allowed_destinations

        def investigation_audit(action: str, detail: dict) -> None:
            record_audit(tenant_id, actor="investigate", action=action, detail=detail)

        for case in cases:
            if _should_investigate(case):
                result = investigate_case(
                    case, provider=provider, allow_egress=allow_egress, emit=investigation_audit
                )
                if result is not None:
                    case.investigation = result

    def report_audit(action: str, detail: dict) -> None:
        record_audit(tenant_id, actor="report", action=action, detail=detail)

    # Every case gets a structured report (the deterministic floor — always available, no LLM).
    # Narrative enrichment is attempted only for the high-priority cases that warrant the
    # analyst-grade treatment, and rides the SAME resilient provider, so a provider failure
    # degrades the prose to deterministic — it never affects the facts (CLAUDE.md §2, §10).
    for case in cases:
        enrich_provider = provider if case.priority in _INVESTIGATE_PRIORITIES else None
        case.report = report_for_case(case, provider=enrich_provider, emit=report_audit)

    for case in cases:
        stored_id = save_case(case)
        if stored_id != case.id:
            case.id = stored_id
            if case.report is not None:
                case.report = case.report.model_copy(update={"case_id": stored_id})
        if case.report is not None:
            save_report(case.report)  # versioned, immutable snapshot

    # Outbound email notifications (service desk + SOC staff). OFF unless an operator/client has
    # configured recipients AND enabled a channel AND `EMAIL_ENABLED` is set — so this is a no-op by
    # default. The dispatcher is fully self-contained and NEVER raises into the pipeline: a send
    # failure is recorded to the ledger + surfaced to the operator, and the case still exists in the
    # portal regardless (CLAUDE.md §2, §7).
    from core.email.dispatch import dispatch_for_cases

    dispatch_for_cases(tenant_id, cases)

    # Containment is RECOMMEND-ONLY by default (Phase 8): propose allowlisted actions for the
    # higher-priority cases; a human approves each via the API (CLAUDE.md §1). Phase 9 layers
    # graduated autonomy ON TOP — but only when the master switch is on AND every rail passes, and
    # the deterministic tier (is_true_positive=None) can never satisfy the rails.
    recommended, auto_executed = _recommend_and_maybe_autonomous(
        tenant_id, cases, audit=record_audit
    )
    if recommended:
        record_audit(
            tenant_id,
            actor="respond",
            action="actions_recommended",
            detail={"count": recommended, "auto_executed": auto_executed},
        )

    degraded = sum(1 for case in cases if case.degraded)
    investigated = sum(1 for case in cases if case.investigation is not None)
    reports_enriched = sum(
        1
        for case in cases
        if case.report is not None and case.report.report_source == ReportSource.llm_enriched
    )
    record_audit(
        tenant_id,
        actor="triage",
        action="triage_run",
        detail={
            "alerts": len(alerts),
            "cases": len(cases),
            "degraded": degraded,
            "investigated": investigated,
            "reports": sum(1 for case in cases if case.report is not None),
            "reports_enriched": reports_enriched,
        },
    )
    logger.info(
        "triage for %s: %d alerts -> %d cases (%d degraded, %d investigated, %d reports enriched)",
        tenant_id,
        len(alerts),
        len(cases),
        degraded,
        investigated,
        reports_enriched,
    )
    return cases
