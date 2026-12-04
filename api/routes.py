"""The versioned, authenticated multi-tenant API surface (``/v1``) — Phase 6, CLAUDE.md §10.

Every route authenticates, rate-limits, and authorizes server-side, then scopes to a tenant that
is derived from the principal (never trusted from arbitrary input). Responses are typed contracts,
not raw DB rows. Reads are available to clients (own tenant) and operators (any named tenant);
config/admin/trigger/audit routes are operator-only. Tenant isolation is enforced here AND,
independently, by Postgres RLS underneath (defence-in-depth, CLAUDE.md §7).
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, PlainTextResponse, Response, StreamingResponse

from api.auth import Principal, Role, mint_token, resolve_tenant
from api.deps import (
    approver_principal,
    audit_export_principal,
    operator_principal,
    rate_limited_anonymous,
    rate_limited_principal,
)
from api.schemas import (
    AccessReviewEntry,
    AiModeOut,
    AiModeUpdate,
    ApproveRequest,
    AssetCaseRef,
    AssetDetailOut,
    AssetExposureOut,
    AssetRefreshResponse,
    AssetSummary,
    AssetSurfaceSummary,
    AuditEntryOut,
    AutonomyGrantOut,
    AutonomyGrantUpdate,
    AutonomyStatusOut,
    CaseSummary,
    ConnectorCredentialsIn,
    ConnectorCredentialsOut,
    ConnectorHealth,
    ConnectorHealthResponse,
    CriticalAssetUpdate,
    DemoLoginRequest,
    DemoLoginResponse,
    EmailConfigOut,
    EmailConfigUpdate,
    EmailLedgerEntryOut,
    FeedbackRequest,
    IngestRequest,
    IngestResponse,
    OperatorAlertOut,
    Page,
    ProviderConfigOut,
    ProviderConfigUpdate,
    RejectRequest,
    ResolveAlertRequest,
    RetentionPolicyOut,
    RetentionPolicyRequest,
    SsoConfigOut,
    SsoConfigUpdate,
    SsoDiscovery,
    SystemHealthResponse,
    TenantCreateRequest,
    TenantDeleteRequest,
    TenantDeleteResponse,
    TenantOut,
    TenantUserIn,
    TenantUserOut,
    TriageRunRequest,
    TriageRunResponse,
    WriteGrantsOut,
    WriteGrantUpdate,
)
from core import audit_export, pipeline
from core.config import Settings, get_settings
from core.email.config import EmailConfigError
from core.email.config import from_row as email_config_from_row
from core.email.config import validate_update as validate_email_update
from core.email.transport import transport_destination
from core.feedback import record_feedback
from core.judgement.base import DataDestination
from core.judgement.registry import (
    TenantProviderConfig,
    destination_for,
    known_providers,
    load_tenant_config,
    resolve_provider,
)
from core.recommend.service import refresh_recommendations
from core.report.render import render_html, render_markdown, render_pdf
from core.respond.actions import ACTION_CATALOGUE, ActionType, ResponseAction
from core.respond.autonomy import ResponseMode
from core.respond.executor import (
    ExecutionDenied,
    ExecutionHalted,
    execute_action,
    resolve_responder,
)
from core.respond.executor import undo_action as executor_undo
from core.respond.gate import (
    ApprovalDenied,
    Approver,
    ConfirmationRequired,
    InvalidActionState,
)
from core.respond.gate import (
    approve as gate_approve,
)
from core.respond.gate import (
    reject as gate_reject,
)
from core.schema import (
    Alert,
    Asset,
    Case,
    CaseStatus,
    InternetFacing,
    Priority,
    Recommendation,
    RecommendationStatus,
    Report,
    Severity,
    utcnow,
)
from core.secrets import credentials as connector_credentials
from core.secrets.crypto import CredentialEncryptionUnavailable
from core.triage import engine as triage_engine
from db import repository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1")


def _audit(
    principal: Principal,
    tenant_id: str,
    action: str,
    *,
    target: str | None = None,
    detail: dict | None = None,
) -> None:
    """Write an audit record attributed to the calling principal (CLAUDE.md §7)."""
    repository.record_audit(
        tenant_id,
        actor=f"{principal.role.value}:{principal.subject}",
        action=action,
        target=target,
        detail={"role": principal.role.value, **(detail or {})},
    )


# --- Reads (client: own tenant; operator: any named tenant) -----------------------------------


@router.get("/cases", response_model=Page[CaseSummary])
def list_cases(
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
    status_filter: CaseStatus | None = Query(default=None, alias="status"),
    priority: Priority | None = Query(default=None),
    severity: Severity | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=1_000_000),
) -> Page[CaseSummary]:
    tenant = resolve_tenant(principal, tenant_id)
    filters = {
        "status": status_filter.value if status_filter else None,
        "priority": priority.value if priority else None,
        "severity": severity.value if severity else None,
    }
    cases = repository.get_cases(tenant, limit=limit, offset=offset, **filters)
    total = repository.count_cases(tenant, **filters)
    _audit(principal, tenant, "cases_listed", detail={"count": len(cases)})
    return Page(
        items=[CaseSummary.from_case(case) for case in cases],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/cases/{case_id}", response_model=Case)
def get_case(
    case_id: UUID,
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
) -> Case:
    tenant = resolve_tenant(principal, tenant_id)
    case = repository.get_case(tenant, case_id)
    if case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")
    _audit(principal, tenant, "case_read", target=str(case_id))
    return case


@router.get("/cases/{case_id}/report", response_model=Report)
def get_case_report(
    case_id: UUID,
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
) -> Report:
    tenant = resolve_tenant(principal, tenant_id)
    reports = repository.get_reports(tenant, case_id, limit=1)
    if not reports:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    _audit(principal, tenant, "report_read", target=str(case_id))
    return reports[0]


@router.get("/cases/{case_id}/report/render")
def render_case_report(
    case_id: UUID,
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
    fmt: str = Query(default="html", alias="format"),
) -> Response:
    if fmt not in {"html", "pdf", "markdown"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="format must be one of: html, pdf, markdown.",
        )
    tenant = resolve_tenant(principal, tenant_id)
    reports = repository.get_reports(tenant, case_id, limit=1)
    if not reports:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    report = reports[0]
    _audit(principal, tenant, "report_rendered", target=str(case_id), detail={"format": fmt})
    if fmt == "pdf":
        return Response(content=render_pdf(report), media_type="application/pdf")
    if fmt == "markdown":
        return PlainTextResponse(render_markdown(report))
    return HTMLResponse(render_html(report))


@router.get("/alerts/{alert_id}", response_model=Alert)
def get_alert(
    alert_id: UUID,
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
) -> Alert:
    tenant = resolve_tenant(principal, tenant_id)
    alert = repository.get_alert(tenant, alert_id)
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    _audit(principal, tenant, "alert_read", target=str(alert_id))
    return alert


def _sentinel_configured(settings: Settings) -> bool:
    return all(
        (
            settings.azure_tenant_id,
            settings.azure_client_id,
            settings.azure_client_secret,
            settings.log_analytics_workspace_id,
        )
    )


def _aws_configured(settings: Settings) -> bool:
    return bool(settings.aws_client_role_arn and settings.aws_external_id)


@router.get("/connectors/health", response_model=ConnectorHealthResponse)
def connectors_health(
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
) -> ConnectorHealthResponse:
    tenant = resolve_tenant(principal, tenant_id)
    settings = get_settings()
    mode = "replay" if settings.replay_mode else "live"
    last = repository.latest_ingest_by_source(tenant)
    # A tenant is "configured" if it has its OWN stored credentials (A4) OR global env is set
    # (legacy single-tenant path). Per-tenant onboarding therefore shows up here honestly.
    stored = {meta.source for meta in connector_credentials.list_credential_meta(tenant)}
    # Real OBSERVED health (from actual pull outcomes, OPERATIONAL_HARDENING) overrides the
    # config-only assumption: a configured-but-down source now reads "down", not "ok".
    observed = {row["source"]: row for row in repository.get_connector_health(tenant)}
    connectors = []
    for source, global_configured in (
        ("azure_sentinel", _sentinel_configured(settings)),
        ("aws_securityhub", _aws_configured(settings)),
    ):
        configured = global_configured or source in stored
        health = observed.get(source)
        if health is not None and health["status"] != "unconfigured":
            # "healthy" reports as "ok" so existing fleet rollups (status == "ok") keep working;
            # "down"/"throttled" pass through as the honest unhealthy state.
            status_value = "ok" if health["status"] == "healthy" else health["status"]
            consecutive = health["consecutive_failures"]
            last_success = (
                health["last_success_at"].isoformat() if health.get("last_success_at") else None
            )
        else:
            status_value = "ok" if (settings.replay_mode or configured) else "unconfigured"
            consecutive = 0
            last_success = None
        connectors.append(
            ConnectorHealth(
                source=source,
                configured=bool(configured),
                mode=mode,
                status=status_value,
                last_ingest_at=last.get(source),
                last_success_at=last_success,
                consecutive_failures=consecutive,
            )
        )
    return ConnectorHealthResponse(tenant_id=tenant, connectors=connectors)


# --- Operator: self-health + own-failure alerts (OPERATIONAL_HARDENING §3) ----------------------
# OwlSOC's own liveness — DB reachable, scheduler running + last run/job, connector health across
# ALL tenants, and the open operator alerts. Operator-only: it is cross-tenant operational data,
# never exposed to a client. Read-only + non-raising (a probe failure shows as degraded).


def _alert_out(row: dict) -> OperatorAlertOut:
    last_seen = row.get("last_seen_at")
    return OperatorAlertOut(
        kind=row["kind"],
        tenant_id=row.get("tenant_id"),
        source=row.get("source"),
        severity=row["severity"],
        summary=row["summary"],
        occurrences=row.get("occurrences", 1),
        last_seen_at=last_seen.isoformat() if hasattr(last_seen, "isoformat") else last_seen,
    )


@router.get("/system/health", response_model=SystemHealthResponse)
def system_health_route(
    principal: Principal = Depends(operator_principal),
) -> SystemHealthResponse:
    from core.health import system_health

    snapshot = system_health()
    return SystemHealthResponse(
        status=snapshot["status"],
        generated_at=snapshot["generated_at"],
        replay_mode=snapshot.get("replay_mode", False),
        database=snapshot["database"],
        scheduler=snapshot["scheduler"],
        connectors=snapshot["connectors"],
        open_alerts=[OperatorAlertOut(**alert) for alert in snapshot["open_alerts"]],
    )


@router.get("/system/alerts", response_model=Page[OperatorAlertOut])
def list_system_alerts(
    principal: Principal = Depends(operator_principal),
    status_filter: str = Query(default="open", alias="status", max_length=32),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0, le=100_000),
) -> Page[OperatorAlertOut]:
    rows = repository.list_operator_alerts(status=status_filter, limit=limit, offset=offset)
    total = repository.count_operator_alerts(status=status_filter)
    return Page(items=[_alert_out(r) for r in rows], total=total, limit=limit, offset=offset)


@router.post("/system/alerts/resolve")
def resolve_system_alert(
    body: ResolveAlertRequest,
    principal: Principal = Depends(operator_principal),
) -> dict:
    """Manually resolve open operator alert(s) for a (kind, tenant, source). Alerts also
    auto-resolve when the underlying subsystem recovers; this is for operator acknowledgement."""
    resolved = repository.resolve_operator_alert(
        body.kind, tenant_id=body.tenant_id, source=body.source
    )
    logger.info(
        "operator %s resolved %d alert(s) kind=%s tenant=%s source=%s",
        principal.subject,
        resolved,
        body.kind,
        body.tenant_id,
        body.source,
    )
    return {"kind": body.kind, "resolved": resolved}


# --- Assets & attack surface (DASHBOARD-S2, read-only) -----------------------------------------
# Tenant-scoped exactly like cases: a client sees its own estate; an operator names a tenant. Every
# exposure value carries its source + freshness; nothing here acts on an asset (read-only).


def _asset_summary(asset: Asset, settings: Settings) -> AssetSummary:
    return AssetSummary.from_asset(
        asset,
        now=utcnow(),
        window_hours=settings.asset_newly_exposed_window_hours,
        staleness_hours=settings.asset_staleness_hours,
    )


@router.get("/assets", response_model=Page[AssetSummary])
def list_assets(
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
    internet_facing: InternetFacing | None = Query(default=None),
    asset_type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=1_000_000),
) -> Page[AssetSummary]:
    tenant = resolve_tenant(principal, tenant_id)
    settings = get_settings()
    facing = internet_facing.value if internet_facing else None
    assets = repository.get_assets(
        tenant, limit=limit, offset=offset, internet_facing=facing, asset_type=asset_type
    )
    total = repository.count_assets(tenant, internet_facing=facing, asset_type=asset_type)
    _audit(principal, tenant, "assets_listed", detail={"count": len(assets)})
    return Page(
        items=[_asset_summary(a, settings) for a in assets],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/assets/summary", response_model=AssetSurfaceSummary)
def assets_summary(
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
) -> AssetSurfaceSummary:
    tenant = resolve_tenant(principal, tenant_id)
    settings = get_settings()
    now = utcnow()
    window = settings.asset_newly_exposed_window_hours
    threshold = settings.asset_staleness_hours
    assets = repository.get_assets(tenant, limit=1000)
    newly = [a for a in assets if a.is_newly_internet_facing(now=now, window_hours=window)]
    summary = AssetSurfaceSummary(
        tenant_id=tenant,
        total=len(assets),
        internet_facing=sum(1 for a in assets if a.is_internet_facing),
        newly_internet_facing=len(newly),
        unknown_exposure=sum(
            1 for a in assets if a.exposure.internet_facing is InternetFacing.unknown
        ),
        stale=sum(1 for a in assets if a.is_stale(now=now, threshold_hours=threshold)),
        last_refreshed_at=repository.latest_asset_observed_at(tenant),
        assets_available=bool(assets),
        # Honest "not available": exposure is available only if some asset carries a real source.
        exposure_available=any(a.exposure.is_provenanced for a in assets),
        newly_internet_facing_names=[a.name for a in newly],
    )
    _audit(principal, tenant, "assets_summary_viewed", detail={"total": summary.total})
    return summary


@router.get("/assets/{asset_id}", response_model=AssetDetailOut)
def get_asset(
    asset_id: UUID,
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
) -> AssetDetailOut:
    tenant = resolve_tenant(principal, tenant_id)
    settings = get_settings()
    asset = repository.get_asset(tenant, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    now = utcnow()
    history = repository.get_asset_exposure_history(
        tenant, source=asset.source, source_asset_id=asset.source_asset_id
    )
    related = repository.get_cases_referencing_asset(tenant, asset.name)
    _audit(principal, tenant, "asset_viewed", target=str(asset_id))
    return AssetDetailOut(
        id=asset.id,
        tenant_id=asset.tenant_id,
        source=asset.source,
        source_asset_id=asset.source_asset_id,
        source_query=asset.source_query,
        name=asset.name,
        asset_type=asset.asset_type.value,
        os=asset.os,
        role=asset.role,
        tags=asset.tags,
        owner=asset.owner,
        identities=asset.identities,
        last_seen=asset.last_seen,
        health=asset.health,
        exposure=AssetExposureOut(
            internet_facing=asset.exposure.internet_facing.value,
            exposure_level=asset.exposure.exposure_level,
            exposure_score=asset.exposure.exposure_score,
            source=asset.exposure.source.value,
            observed_at=asset.exposure.observed_at,
            details=asset.exposure.details,
        ),
        first_internet_facing_at=asset.first_internet_facing_at,
        first_observed_at=asset.first_observed_at,
        observed_at=asset.observed_at,
        newly_internet_facing=asset.is_newly_internet_facing(
            now=now, window_hours=settings.asset_newly_exposed_window_hours
        ),
        stale=asset.is_stale(now=now, threshold_hours=settings.asset_staleness_hours),
        attributes=asset.attributes,
        exposure_history=history,
        related_cases=[
            AssetCaseRef(
                id=c.id,
                title=c.title,
                severity=c.severity,
                priority=c.priority,
                status=c.status,
            )
            for c in related
        ],
    )


@router.post("/assets/refresh", response_model=AssetRefreshResponse)
def refresh_assets(
    body: IngestRequest,
    principal: Principal = Depends(operator_principal),
) -> AssetRefreshResponse:
    """Operator-triggered asset/exposure refresh (the scheduled job's on-demand twin)."""
    result = pipeline.refresh_microsoft_assets(body.tenant_id)
    _audit(
        principal,
        body.tenant_id,
        "assets_refresh_triggered",
        detail={
            "saved": result.saved,
            "exposure_available": result.exposure_available,
            "newly_internet_facing": result.newly_internet_facing,
        },
    )
    return AssetRefreshResponse(
        source=result.source,
        saved=result.saved,
        skipped=result.skipped,
        assets_available=result.assets_available,
        exposure_available=result.exposure_available,
        newly_internet_facing=result.newly_internet_facing,
        unavailable_feeds=result.unavailable_feeds,
    )


# --- Posture recommendations (DASHBOARD-S3, advisory + read-only) -------------------------------
# Evidence-grounded recommendations from the tenant's OWN data. Reads are tenant-scoped like cases;
# a client may advance the lifecycle (acknowledge/resolve) on its own tenant. Nothing here executes.


@router.get("/recommendations", response_model=Page[Recommendation])
def list_recommendations(
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=1_000_000),
) -> Page[Recommendation]:
    tenant = resolve_tenant(principal, tenant_id)
    recs = repository.get_recommendations(tenant, status=status_filter, limit=limit, offset=offset)
    total = repository.count_recommendations(tenant, status=status_filter)
    _audit(principal, tenant, "recommendations_listed", detail={"count": len(recs)})
    return Page(items=recs, total=total, limit=limit, offset=offset)


@router.post("/recommendations/generate", response_model=Page[Recommendation])
def generate_recommendations_route(
    body: IngestRequest,
    principal: Principal = Depends(operator_principal),
) -> Page[Recommendation]:
    """Operator-triggered (re)generation from the tenant's observed data (scheduled job's twin)."""
    recs = refresh_recommendations(body.tenant_id)
    _audit(
        principal,
        body.tenant_id,
        "recommendations_generate_triggered",
        detail={"count": len(recs)},
    )
    return Page(items=recs, total=len(recs), limit=len(recs) or 1, offset=0)


def _set_status(
    principal: Principal, tenant_id: str | None, rec_id: UUID, new_status: str
) -> Recommendation:
    tenant = resolve_tenant(principal, tenant_id)
    updated = repository.set_recommendation_status(tenant, rec_id, new_status)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found."
        )
    _audit(
        principal,
        tenant,
        "recommendation_status_changed",
        target=str(rec_id),
        detail={"status": new_status},
    )
    return updated


@router.post("/recommendations/{rec_id}/acknowledge", response_model=Recommendation)
def acknowledge_recommendation(
    rec_id: UUID,
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
) -> Recommendation:
    return _set_status(principal, tenant_id, rec_id, RecommendationStatus.acknowledged)


@router.post("/recommendations/{rec_id}/resolve", response_model=Recommendation)
def resolve_recommendation(
    rec_id: UUID,
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
) -> Recommendation:
    return _set_status(principal, tenant_id, rec_id, RecommendationStatus.resolved)


# --- Operator: tenants -------------------------------------------------------------------------


@router.get("/tenants", response_model=Page[TenantOut])
def list_tenants(
    principal: Principal = Depends(operator_principal),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=100_000),
) -> Page[TenantOut]:
    rows = repository.list_tenants(limit=limit, offset=offset)
    return Page(
        items=[TenantOut(**row) for row in rows],
        total=repository.count_tenants(),
        limit=limit,
        offset=offset,
    )


@router.get("/tenants/{tenant_id}", response_model=TenantOut)
def get_tenant(
    tenant_id: str,
    principal: Principal = Depends(operator_principal),
) -> TenantOut:
    row = repository.get_tenant(tenant_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    return TenantOut(**row)


# --- Operator: per-tenant judgement-provider admin (Axis-2 toggle, CLAUDE.md §2, §7) ----------


def _provider_out(tenant_id: str, config: TenantProviderConfig) -> ProviderConfigOut:
    return ProviderConfigOut(
        tenant_id=tenant_id,
        provider=config.provider,
        configured_provider=config.ai_provider,
        data_destination=destination_for(config.provider).value,
        allowed_destinations=sorted(d.value for d in config.allowed_destinations),
        timeout_seconds=config.timeout_seconds,
    )


@router.get("/tenants/{tenant_id}/provider", response_model=ProviderConfigOut)
def get_tenant_provider(
    tenant_id: str,
    principal: Principal = Depends(operator_principal),
) -> ProviderConfigOut:
    return _provider_out(tenant_id, load_tenant_config(tenant_id))


@router.put("/tenants/{tenant_id}/provider", response_model=ProviderConfigOut)
def set_tenant_provider(
    tenant_id: str,
    body: ProviderConfigUpdate,
    principal: Principal = Depends(operator_principal),
) -> ProviderConfigOut:
    if body.provider not in known_providers():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown provider; choose one of: {', '.join(known_providers())}.",
        )
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    previous = load_tenant_config(tenant_id)
    # The operator owns the AI provider IDENTITY (the residency source-of-truth). Selecting a real
    # provider sets that identity AND switches AI on; selecting 'none' switches AI off but PRESERVES
    # the identity, so a later re-enable (operator or client) restores the SAME provider, never
    # silently defaulting to Claude. Residency (allowed_destinations) stays keyed to the identity,
    # so the active provider's destination is always within the allowed set (CLAUDE.md §7).
    identity = body.provider if body.provider != "none" else previous.ai_provider
    destination = destination_for(identity)
    allowed = sorted({DataDestination.none.value, destination.value})
    repository.set_provider_config(
        tenant_id,
        provider=body.provider,
        ai_provider=identity,
        allowed_destinations=allowed,
        timeout_seconds=previous.timeout_seconds,
    )
    _audit(
        principal,
        tenant_id,
        "provider_config_changed",
        target=tenant_id,
        detail={
            "old_provider": previous.provider,
            "new_provider": body.provider,
            "configured_provider": identity,
            "data_destination": destination_for(body.provider).value,
            "allowed_destinations": allowed,
        },
    )
    return _provider_out(tenant_id, load_tenant_config(tenant_id))


# --- Client-safe AI on/off (capability switch, NO provider/model exposed; CLAUDE.md §7, §10) ---
# A client controls only WHETHER AI investigation runs for their OWN tenant — never which provider
# or where data goes. Operators may also drive it for a named tenant. The residency safeguard is
# enforced here: the toggle moves the ACTIVE provider between the operator-configured identity and
# 'none' and NOTHING else, so a client can never cause data to reach a provider the operator did
# not choose, and the configured identity (and its destination) are never revealed to a client.


def _ai_mode_out(tenant_id: str, config: TenantProviderConfig) -> AiModeOut:
    on = config.provider != "none"
    return AiModeOut(
        tenant_id=tenant_id,
        enabled=on,
        tier="ai_assisted" if on else "standard",
        configurable=config.ai_provider != "none",
    )


@router.get("/tenants/{tenant_id}/ai", response_model=AiModeOut)
def get_tenant_ai_mode(
    tenant_id: str,
    principal: Principal = Depends(rate_limited_principal),
) -> AiModeOut:
    # Role-gated to the caller's own tenant (client) or an operator-named tenant. No provider names.
    tenant = resolve_tenant(principal, tenant_id)
    return _ai_mode_out(tenant, load_tenant_config(tenant))


@router.put("/tenants/{tenant_id}/ai", response_model=AiModeOut)
def set_tenant_ai_mode(
    tenant_id: str,
    body: AiModeUpdate,
    principal: Principal = Depends(rate_limited_principal),
) -> AiModeOut:
    tenant = resolve_tenant(principal, tenant_id)
    config = load_tenant_config(tenant)
    if body.enabled and config.ai_provider == "none":
        # Nothing to switch on: the operator has configured no AI provider. Refuse rather than
        # fabricate a destination — a client must never be able to default one in.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="AI investigation isn't configured for this tenant yet. Your operator enables "
            "the AI provider; you choose whether it's used.",
        )
    # The ONLY mutation a client can cause: move the ACTIVE provider between the operator-configured
    # identity and 'none'. We never accept a provider name FROM the client and never write the
    # identity or allowed destinations here, so the destination stays exactly what the operator set.
    target = config.ai_provider if body.enabled else "none"
    if not repository.set_active_provider(tenant, provider=target):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="AI investigation isn't configured for this tenant yet.",
        )
    new_config = load_tenant_config(tenant)
    # Defence-in-depth: prove the resulting active provider lands on an allowed destination. By
    # construction it always does (target is the operator identity or 'none', and allowed is keyed
    # to that identity), but we assert it so a wrong destination is impossible, not merely unlikely.
    resolved = resolve_provider(tenant, config=new_config)
    if body.enabled and resolved.data_destination not in new_config.allowed_destinations:
        repository.set_active_provider(tenant, provider="none")  # unreachable; fail safe to off
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="AI investigation could not be enabled safely for this tenant.",
        )
    _audit(
        principal,
        tenant,
        "ai_mode_changed",
        target=tenant,
        detail={"enabled": body.enabled, "tier": "ai_assisted" if body.enabled else "standard"},
    )
    return _ai_mode_out(tenant, new_config)


# --- Operator: per-tenant enterprise SSO sign-in policy (DEOWL_REVIEW §4) -----------------------
# OwlSOC wraps Supabase Auth's SSO/OIDC/SAML — it never builds custom SSO. This configures WHICH
# provider a tenant uses, whether SSO is required, the email domain that routes its users, and
# whether IdP MFA satisfies the MFA policy. The authenticated identity still flows into the EXISTING
# role/tenant authz layer unchanged — this changes only the sign-in route, never isolation.

_SSO_PROVIDERS = frozenset({"none", "entra", "google", "saml_oidc"})
_DOMAIN_RE = re.compile(
    r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$"
)


def _sso_out(row: dict | None, tenant_id: str) -> SsoConfigOut:
    if row is None:
        return SsoConfigOut(tenant_id=tenant_id, sso_required=False, provider="none")
    return SsoConfigOut(
        tenant_id=tenant_id,
        sso_required=row["sso_required"],
        provider=row["provider"],
        idp_domain=row.get("idp_domain"),
        sso_satisfies_mfa=row["sso_satisfies_mfa"],
    )


@router.get("/tenants/{tenant_id}/sso", response_model=SsoConfigOut)
def get_tenant_sso(
    tenant_id: str, principal: Principal = Depends(operator_principal)
) -> SsoConfigOut:
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    return _sso_out(repository.get_tenant_sso(tenant_id), tenant_id)


@router.put("/tenants/{tenant_id}/sso", response_model=SsoConfigOut)
def set_tenant_sso(
    tenant_id: str,
    body: SsoConfigUpdate,
    principal: Principal = Depends(operator_principal),
) -> SsoConfigOut:
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    provider = body.provider.strip().lower()
    if provider not in _SSO_PROVIDERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown SSO provider; choose one of: {', '.join(sorted(_SSO_PROVIDERS))}.",
        )
    domain = (body.idp_domain or "").strip().lower() or None
    if provider != "none":
        if not domain or not _DOMAIN_RE.match(domain):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A valid idp_domain (e.g. acme.com) is required when SSO is enabled.",
            )
        existing = repository.find_sso_by_domain(domain)
        if existing is not None and existing["tenant_id"] != tenant_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="That email domain is already mapped to another tenant's SSO.",
            )
    else:
        domain = None  # no provider → no domain mapping
    sso_required = bool(body.sso_required) and provider != "none"
    row = repository.set_tenant_sso(
        tenant_id,
        sso_required=sso_required,
        provider=provider,
        idp_domain=domain,
        sso_satisfies_mfa=bool(body.sso_satisfies_mfa),
    )
    _audit(
        principal,
        tenant_id,
        "sso_config_changed",
        target=tenant_id,
        detail={"provider": provider, "sso_required": sso_required, "idp_domain": domain},
    )
    return _sso_out(row, tenant_id)


# --- Operator: tenant onboarding (create tenant, store connector creds, provision users) -------
# The operator stands up a new tenant entirely through the API — no code edits, no manual SQL
# (CLAUDE.md §10). Connector secrets live HERE, encrypted at rest and keyed by tenant (A4 /
# REMEDIATE) — never on the client login screen, never in code or logs.

_TENANT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
_PROVISIONABLE_ROLES = frozenset({Role.client.value, Role.client_approver.value})


def _credential_out(
    tenant_id: str, meta: connector_credentials.CredentialMeta
) -> ConnectorCredentialsOut:
    return ConnectorCredentialsOut(
        tenant_id=tenant_id,
        source=meta.source,
        residency=meta.residency,
        configured=True,
        key_fields=meta.key_fields,
        fingerprint=meta.fingerprint,
        created_at=meta.created_at,
        updated_at=meta.updated_at,
    )


@router.post("/tenants", response_model=TenantOut, status_code=status.HTTP_201_CREATED)
def create_tenant(
    body: TenantCreateRequest,
    principal: Principal = Depends(operator_principal),
) -> TenantOut:
    tenant_id = body.tenant_id.strip().lower()
    name = body.name.strip()
    if not _TENANT_ID_RE.match(tenant_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="tenant_id must be a slug: lowercase letters, digits, hyphens (2-63 chars).",
        )
    if not name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="name is required.")
    row = repository.create_tenant(tenant_id, name)
    if row is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tenant already exists.")
    _audit(principal, tenant_id, "tenant_created", target=tenant_id, detail={"name": name})
    return TenantOut(**row)


@router.get("/tenants/{tenant_id}/connectors", response_model=list[ConnectorCredentialsOut])
def list_tenant_connectors(
    tenant_id: str,
    principal: Principal = Depends(operator_principal),
) -> list[ConnectorCredentialsOut]:
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    metas = connector_credentials.list_credential_meta(tenant_id)
    return [_credential_out(tenant_id, meta) for meta in metas]


@router.put(
    "/tenants/{tenant_id}/connectors/{source}/credentials",
    response_model=ConnectorCredentialsOut,
)
def set_tenant_connector_credentials(
    tenant_id: str,
    source: str,
    body: ConnectorCredentialsIn,
    principal: Principal = Depends(operator_principal),
) -> ConnectorCredentialsOut:
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    if source not in connector_credentials.SUPPORTED_SOURCES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Unknown connector source; choose one of: "
                f"{', '.join(connector_credentials.SUPPORTED_SOURCES)}."
            ),
        )
    try:
        meta = connector_credentials.store_credentials(
            tenant_id, source, body.credentials, residency=body.residency
        )
    except connector_credentials.CredentialValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except CredentialEncryptionUnavailable as exc:
        # Fail closed: never store plaintext when the encryption key is not configured.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Connector credential encryption is not configured (CONNECTOR_SECRET_KEY).",
        ) from exc
    # Audit records WHAT changed (source, residency, field names, fingerprint) — never the secrets.
    _audit(
        principal,
        tenant_id,
        "connector_credentials_updated",
        target=source,
        detail={
            "source": source,
            "residency": meta.residency,
            "key_fields": meta.key_fields,
            "fingerprint": meta.fingerprint,
        },
    )
    return _credential_out(tenant_id, meta)


# --- Outbound email alerts: per-tenant recipients + threshold + channels (client + operator) ----
# A tenant configures WHERE its findings are emailed (service desk + SOC staff), the severity that
# triggers an email, and the per-channel on/off. Recipients/threshold/caps are client-settable (a
# client manages their own intake); the residency-sensitive bits (transport + external-egress grant)
# are operator-only. Tenant isolation holds here exactly as elsewhere (RLS + resolve_tenant).

_EMAIL_TRANSPORTS = frozenset({"mock", "smtp"})


def _email_config_out(tenant_id: str, row: dict | None) -> EmailConfigOut:
    cfg = email_config_from_row(tenant_id, row)
    destination = transport_destination(cfg.transport)
    external = destination not in (DataDestination.none, DataDestination.self_hosted)
    residency_permitted = (not external) or cfg.allow_external_egress
    return EmailConfigOut(
        tenant_id=tenant_id,
        service_desk_email=cfg.service_desk_email,
        service_desk_enabled=cfg.service_desk_enabled,
        soc_staff_emails=list(cfg.soc_staff_emails),
        staff_enabled=cfg.staff_enabled,
        severity_threshold=cfg.severity_threshold.value,
        transport=cfg.transport,
        allow_external_egress=cfg.allow_external_egress,
        residency_permitted=residency_permitted,
        max_emails_per_hour=cfg.max_emails_per_hour,
        digest_threshold=cfg.digest_threshold,
        updated_at=row.get("updated_at") if row else None,
    )


@router.get("/tenants/{tenant_id}/email-config", response_model=EmailConfigOut)
def get_tenant_email_config(
    tenant_id: str,
    principal: Principal = Depends(rate_limited_principal),
) -> EmailConfigOut:
    # Role-gated to the caller's own tenant (client) or an operator-named tenant; RLS underneath.
    tenant = resolve_tenant(principal, tenant_id)
    return _email_config_out(tenant, repository.get_email_config(tenant))


@router.put("/tenants/{tenant_id}/email-config", response_model=EmailConfigOut)
def set_tenant_email_config(
    tenant_id: str,
    body: EmailConfigUpdate,
    principal: Principal = Depends(rate_limited_principal),
) -> EmailConfigOut:
    tenant = resolve_tenant(principal, tenant_id)
    existing = email_config_from_row(tenant, repository.get_email_config(tenant))
    try:
        clean = validate_email_update(
            service_desk_email=body.service_desk_email,
            soc_staff_emails=body.soc_staff_emails,
            severity_threshold=body.severity_threshold,
            max_emails_per_hour=body.max_emails_per_hour,
            digest_threshold=body.digest_threshold,
        )
    except EmailConfigError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    # Merge the partial update onto the existing row (omitted fields are unchanged).
    service_desk_email = clean.get("service_desk_email", existing.service_desk_email)
    soc_staff_emails = clean.get("soc_staff_emails", list(existing.soc_staff_emails))
    severity_threshold = clean.get("severity_threshold", existing.severity_threshold.value)
    max_emails_per_hour = clean.get("max_emails_per_hour", existing.max_emails_per_hour)
    digest_threshold = clean.get("digest_threshold", existing.digest_threshold)
    service_desk_enabled = (
        body.service_desk_enabled
        if body.service_desk_enabled is not None
        else existing.service_desk_enabled
    )
    staff_enabled = body.staff_enabled if body.staff_enabled is not None else existing.staff_enabled

    # Residency-sensitive fields are OPERATOR-ONLY. A client value for transport / external-egress
    # is ignored (defence-in-depth): a client can never redirect where its data goes (CLAUDE.md §7).
    transport = existing.transport
    allow_external_egress = existing.allow_external_egress
    if principal.role is Role.operator:
        if body.transport is not None:
            transport = body.transport.strip().lower()
            if transport not in _EMAIL_TRANSPORTS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Unknown transport; choose one of: "
                    + ", ".join(sorted(_EMAIL_TRANSPORTS))
                    + ".",
                )
        if body.allow_external_egress is not None:
            allow_external_egress = body.allow_external_egress

    # A channel cannot be enabled without a recipient (API-enforced, not just client-side).
    if service_desk_enabled and not service_desk_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A service desk email is required to enable the service-desk channel.",
        )
    if staff_enabled and not soc_staff_emails:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one SOC staff email is required to enable the staff channel.",
        )

    row = repository.set_email_config(
        tenant,
        service_desk_email=service_desk_email,
        service_desk_enabled=service_desk_enabled,
        soc_staff_emails=soc_staff_emails,
        staff_enabled=staff_enabled,
        severity_threshold=severity_threshold,
        transport=transport,
        allow_external_egress=allow_external_egress,
        max_emails_per_hour=max_emails_per_hour,
        digest_threshold=digest_threshold,
    )
    # Audit WHAT changed (channels, threshold, transport, egress grant, recipient COUNTS) — never
    # the recipient addresses (they stay in the RLS-isolated config/ledger, not the audit log).
    _audit(
        principal,
        tenant,
        "email_config_changed",
        target=tenant,
        detail={
            "service_desk_enabled": service_desk_enabled,
            "staff_enabled": staff_enabled,
            "severity_threshold": severity_threshold,
            "transport": transport,
            "allow_external_egress": allow_external_egress,
            "service_desk_recipients": 1 if service_desk_email else 0,
            "staff_recipients": len(soc_staff_emails),
        },
    )
    return _email_config_out(tenant, row)


@router.get("/tenants/{tenant_id}/email-ledger", response_model=Page[EmailLedgerEntryOut])
def list_tenant_email_ledger(
    tenant_id: str,
    principal: Principal = Depends(rate_limited_principal),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=1_000_000),
) -> Page[EmailLedgerEntryOut]:
    tenant = resolve_tenant(principal, tenant_id)
    rows = repository.list_email_ledger(tenant, limit=limit, offset=offset)
    total = repository.count_email_ledger(tenant)
    _audit(principal, tenant, "email_ledger_listed", detail={"count": len(rows)})
    return Page(
        items=[
            EmailLedgerEntryOut(
                id=str(row["id"]),
                channel=row["channel"],
                recipient=row["recipient"],
                severity=row.get("severity"),
                case_count=row["case_count"],
                status=row["status"],
                attempts=row["attempts"],
                error=row.get("error"),
                created_at=row.get("created_at"),
                sent_at=row.get("sent_at"),
            )
            for row in rows
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/tenants/{tenant_id}/users",
    response_model=TenantUserOut,
    status_code=status.HTTP_201_CREATED,
)
def provision_tenant_user(
    tenant_id: str,
    body: TenantUserIn,
    principal: Principal = Depends(operator_principal),
) -> TenantUserOut:
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    role = body.role.strip().lower()
    if role not in _PROVISIONABLE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="role must be 'client' or 'client_approver' (operators are internal).",
        )
    email = body.email.strip().lower()
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="A valid email is required."
        )
    row = repository.provision_tenant_user(tenant_id, email, role)
    _audit(
        principal,
        tenant_id,
        "tenant_user_provisioned",
        target=email,
        detail={"email": email, "role": role},
    )
    return TenantUserOut(**row)


@router.get("/tenants/{tenant_id}/users", response_model=list[TenantUserOut])
def list_tenant_users_route(
    tenant_id: str,
    principal: Principal = Depends(operator_principal),
) -> list[TenantUserOut]:
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    return [TenantUserOut(**row) for row in repository.list_tenant_users(tenant_id)]


# --- Operator: pipeline triggers (promoted from placeholders, now operator-authed) ------------


@router.post("/ingest/sentinel", response_model=IngestResponse)
def trigger_ingest_sentinel(
    body: IngestRequest,
    principal: Principal = Depends(operator_principal),
) -> IngestResponse:
    result = pipeline.ingest_sentinel(body.tenant_id, since=body.since)
    _audit(
        principal,
        body.tenant_id,
        "ingest_triggered",
        detail={"source": result.source, "saved": result.saved, "skipped": result.skipped},
    )
    return IngestResponse(source=result.source, saved=result.saved, skipped=result.skipped)


@router.post("/ingest/aws", response_model=IngestResponse)
def trigger_ingest_aws(
    body: IngestRequest,
    principal: Principal = Depends(operator_principal),
) -> IngestResponse:
    result = pipeline.ingest_aws_securityhub(body.tenant_id, since=body.since)
    _audit(
        principal,
        body.tenant_id,
        "ingest_triggered",
        detail={"source": result.source, "saved": result.saved, "skipped": result.skipped},
    )
    return IngestResponse(source=result.source, saved=result.saved, skipped=result.skipped)


@router.post("/triage/run", response_model=TriageRunResponse)
def trigger_triage_run(
    body: TriageRunRequest,
    principal: Principal = Depends(operator_principal),
) -> TriageRunResponse:
    cases = triage_engine.triage_run(body.tenant_id)
    _audit(principal, body.tenant_id, "triage_triggered", detail={"cases": len(cases)})
    return TriageRunResponse(tenant_id=body.tenant_id, cases=len(cases))


# --- Operator: audit log (append-only; sees all tenants, or one when scoped) ------------------


@router.get("/audit", response_model=Page[AuditEntryOut])
def list_audit(
    principal: Principal = Depends(operator_principal),
    tenant_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=1_000_000),
) -> Page[AuditEntryOut]:
    if tenant_id:
        rows = repository.fetch_audit(tenant_id, limit=limit, offset=offset)
        total = repository.count_audit(tenant_id)
    else:
        rows = repository.fetch_audit_all(limit=limit, offset=offset)
        total = repository.count_audit_all()
    return Page(
        items=[AuditEntryOut(**row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


_EXPORT_MEDIA = {"csv": "text/csv", "json": "application/json"}


def _coerce_utc(value: datetime | None) -> datetime | None:
    """Treat a naive date/datetime query param as UTC so it compares cleanly to timestamptz rows."""
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


@router.get("/audit/export")
def export_audit(
    principal: Principal = Depends(audit_export_principal),
    tenant_id: str | None = Query(default=None),
    fmt: str = Query(default="csv", alias="format"),
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
) -> StreamingResponse:
    """Download a tenant's immutable audit log as CSV or JSON for compliance reporting.

    Tenant-scoped (resolve_tenant pins a client to its OWN tenant; an operator names one — there is
    no cross-tenant export) and role-gated to operator/approver. The export is read-only over the
    append-only log, date-filterable, streamed (keyset-paged) so a large range never crashes, and is
    ITSELF audited as a security-relevant event before any data leaves (CLAUDE.md §7, §10).
    """
    tenant = resolve_tenant(principal, tenant_id)
    if fmt not in _EXPORT_MEDIA:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="format must be 'csv' or 'json'."
        )
    start = _coerce_utc(start)
    upper = _coerce_utc(end) or utcnow()  # fixed upper bound captured now -> a stable snapshot
    if start is not None and start > upper:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="start must be before end."
        )

    row_count = repository.count_audit_for_export(tenant, start=start, end=upper)
    # Exporting the audit log is security-relevant — record WHO exported WHAT range, WHEN (and how
    # many rows) BEFORE streaming, so the action is logged even if the download is interrupted. This
    # row is timestamped after `upper`, so it is not included in this export.
    _audit(
        principal,
        tenant,
        "audit_log_exported",
        detail={
            "format": fmt,
            "start": start.isoformat() if start else None,
            "end": upper.isoformat(),
            "rows": row_count,
        },
    )

    rows = repository.iter_audit_for_export(tenant, start=start, end=upper)
    stream = audit_export.to_csv(rows) if fmt == "csv" else audit_export.to_json(rows)
    # `tenant` is already charset-validated in resolve_tenant; sanitise again here so a stray char
    # can never break out of the quoted Content-Disposition filename (defence-in-depth).
    safe_tenant = re.sub(r"[^A-Za-z0-9._-]", "_", tenant)
    filename = f"owlsoc-audit-{safe_tenant}-{upper.strftime('%Y%m%d')}.{fmt}"
    return StreamingResponse(
        stream,
        media_type=_EXPORT_MEDIA[fmt],
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


# --- Data governance: retention, access review, AI decision records, offboarding ----------------
# The compliance surface (ISO 27001 A.5.18 / A.5.34 / A.8.10, ISO 42001 traceability). Every route
# is tenant-scoped by resolve_tenant, role-gated, and audited — the exports mirror /audit/export.


@router.get("/tenants/{tenant_id}/retention", response_model=RetentionPolicyOut)
def get_retention_policy(
    tenant_id: str,
    principal: Principal = Depends(rate_limited_principal),
) -> RetentionPolicyOut:
    """The tenant's operational-data retention window (None = retain indefinitely)."""
    tenant = resolve_tenant(principal, tenant_id)
    return RetentionPolicyOut(
        tenant_id=tenant, retention_days=repository.get_retention_policy(tenant)
    )


@router.put("/tenants/{tenant_id}/retention", response_model=RetentionPolicyOut)
def set_retention_policy(
    tenant_id: str,
    body: RetentionPolicyRequest,
    principal: Principal = Depends(operator_principal),
) -> RetentionPolicyOut:
    """Set the retention window. Operator-managed: it causes deletion, so it is not client-settable.

    Enforcement is the scheduled retention job; this only records the policy.
    """
    tenant = resolve_tenant(principal, tenant_id)
    repository.set_retention_policy(
        tenant, body.retention_days, updated_by=f"{principal.role.value}:{principal.subject}"
    )
    _audit(
        principal, tenant, "retention_policy_set", detail={"retention_days": body.retention_days}
    )
    return RetentionPolicyOut(tenant_id=tenant, retention_days=body.retention_days)


@router.get("/tenants/{tenant_id}/access-review", response_model=list[AccessReviewEntry])
def access_review(
    tenant_id: str,
    principal: Principal = Depends(audit_export_principal),
) -> list[AccessReviewEntry]:
    """Access-review evidence: who may act in this tenant, at what role, and when they were last
    active (derived from the immutable audit log). Role-gated like the audit export, and itself
    audited — an access review is a security-relevant read."""
    tenant = resolve_tenant(principal, tenant_id)
    rows = repository.list_access_review(tenant)
    _audit(principal, tenant, "access_review_exported", detail={"users": len(rows)})
    return [AccessReviewEntry(**row) for row in rows]


@router.get("/tenants/{tenant_id}/ai-decisions/export")
def export_ai_decisions(
    tenant_id: str,
    principal: Principal = Depends(audit_export_principal),
    fmt: str = Query(default="json", alias="format"),
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
) -> StreamingResponse:
    """Stream the tenant's AI decision records for ISO 42001 validation evidence.

    Each record carries the AI verdict (source, true/false-positive, confidence), the HUMAN
    actions (approve/reject, who and when — never the AI), and the analyst feedback/override. Same
    shape as the audit export: tenant-scoped, role-gated, self-audited before any data leaves, and
    keyset-streamed so a large range never buffers in memory.
    """
    tenant = resolve_tenant(principal, tenant_id)
    if fmt not in _EXPORT_MEDIA:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="format must be 'csv' or 'json'."
        )
    start = _coerce_utc(start)
    upper = _coerce_utc(end) or utcnow()
    if start is not None and start > upper:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="start must be before end."
        )

    row_count = repository.count_ai_decision_records(tenant, start=start, end=upper)
    _audit(
        principal,
        tenant,
        "ai_decisions_exported",
        detail={
            "format": fmt,
            "start": start.isoformat() if start else None,
            "end": upper.isoformat(),
            "rows": row_count,
        },
    )

    rows = repository.iter_ai_decision_records(tenant, start=start, end=upper)
    stream = audit_export.to_csv(rows) if fmt == "csv" else audit_export.to_json(rows)
    safe_tenant = re.sub(r"[^A-Za-z0-9._-]", "_", tenant)
    filename = f"owlsoc-ai-decisions-{safe_tenant}-{upper.strftime('%Y%m%d')}.{fmt}"
    return StreamingResponse(
        stream,
        media_type=_EXPORT_MEDIA[fmt],
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.delete("/tenants/{tenant_id}", response_model=TenantDeleteResponse)
def offboard_tenant(
    tenant_id: str,
    body: TenantDeleteRequest,
    principal: Principal = Depends(operator_principal),
) -> TenantDeleteResponse:
    """DESTRUCTIVE — offboard a tenant: delete its data, RETAIN its immutable audit trail.

    Guards, mirroring the containment approval gate because this is equally irreversible:
      * operator-only (a client can never delete its own — or anyone's — data through the API);
      * a typed second confirmation (`confirm_tenant_id` must match the path);
      * audited BEFORE the purge, so the record survives even if the purge is interrupted.

    What is retained is deliberate: the `audit_log` (including this offboarding event) is the
    evidence the deletion happened — it is what a GDPR/ISO auditor asks to see — and it is
    secret-free by construction. The tenants row is tombstoned, not removed, so those retained audit
    rows keep their foreign key. See db.repository.purge_tenant.
    """
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    if body.confirm_tenant_id != tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirmation does not match the tenant id.",
        )
    result = repository.purge_tenant(
        tenant_id,
        actor=f"{principal.role.value}:{principal.subject}",
        reason=body.reason,
    )
    logger.warning("tenant offboarded: %s (data purged, audit retained)", tenant_id)
    return TenantDeleteResponse(**result)


# --- Response / SOAR: containment actions (recommend-only until a human approves) -------------


@router.get("/cases/{case_id}/actions", response_model=Page[ResponseAction])
def list_case_actions(
    case_id: UUID,
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
) -> Page[ResponseAction]:
    tenant = resolve_tenant(principal, tenant_id)
    actions = repository.get_actions_for_case(tenant, case_id)
    _audit(principal, tenant, "actions_listed", target=str(case_id), detail={"count": len(actions)})
    return Page(items=actions, total=len(actions), limit=len(actions) or 1, offset=0)


def _load_action(tenant: str, action_id: UUID) -> ResponseAction:
    action = repository.get_response_action(tenant, action_id)
    if action is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action not found.")
    return action


@router.post("/actions/{action_id}/approve", response_model=ResponseAction)
def approve_action(
    action_id: UUID,
    body: ApproveRequest,
    principal: Principal = Depends(approver_principal),
    tenant_id: str | None = Query(default=None),
) -> ResponseAction:
    tenant = resolve_tenant(principal, tenant_id)
    action = _load_action(tenant, action_id)
    # The approver is ALWAYS the authenticated human principal — never the engine (CLAUDE.md §1).
    approver = Approver(subject=principal.subject, role=principal.role.value, is_human=True)
    try:
        approved = gate_approve(action, approver=approver, confirm=body.confirm)
    except ConfirmationRequired as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ApprovalDenied as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InvalidActionState as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    repository.save_response_action(approved)
    _audit(
        principal,
        tenant,
        "action_approved",
        target=str(action_id),
        detail={"type": action.type.value},
    )

    # Execution applies the separate capability checks: per-tenant write grant + kill-switch.
    has_grant = repository.get_write_grant(tenant, approved.type.value)
    kill_switch = get_settings().response_kill_switch
    connector = resolve_responder(approved.source)
    try:
        executed = execute_action(
            approved, connector=connector, has_grant=has_grant, kill_switch=kill_switch
        )
    except ExecutionHalted as exc:
        _audit(principal, tenant, "action_execution_halted", target=str(action_id))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    except ExecutionDenied as exc:
        _audit(principal, tenant, "action_execution_denied", target=str(action_id))
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    repository.save_response_action(executed)
    _audit(
        principal,
        tenant,
        "action_executed",
        target=str(action_id),
        detail={"status": executed.status.value, "result": executed.result},
    )
    return executed


@router.post("/actions/{action_id}/reject", response_model=ResponseAction)
def reject_action(
    action_id: UUID,
    body: RejectRequest,
    principal: Principal = Depends(approver_principal),
    tenant_id: str | None = Query(default=None),
) -> ResponseAction:
    tenant = resolve_tenant(principal, tenant_id)
    action = _load_action(tenant, action_id)
    approver = Approver(subject=principal.subject, role=principal.role.value, is_human=True)
    try:
        rejected = gate_reject(action, approver=approver, reason=body.reason)
    except ApprovalDenied as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InvalidActionState as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    repository.save_response_action(rejected)
    _audit(
        principal, tenant, "action_rejected", target=str(action_id), detail={"reason": body.reason}
    )
    return rejected


# --- Operator: per-tenant write-scope grants (default deny, least-privilege) -------------------


def _all_grants(tenant_id: str) -> WriteGrantsOut:
    stored = repository.list_write_grants(tenant_id)
    grants = {action_type.value: stored.get(action_type.value, False) for action_type in ActionType}
    return WriteGrantsOut(tenant_id=tenant_id, grants=grants)


@router.get("/tenants/{tenant_id}/response-grants", response_model=WriteGrantsOut)
def get_response_grants(
    tenant_id: str,
    principal: Principal = Depends(operator_principal),
) -> WriteGrantsOut:
    return _all_grants(tenant_id)


@router.put("/tenants/{tenant_id}/response-grants", response_model=WriteGrantsOut)
def set_response_grants(
    tenant_id: str,
    body: WriteGrantUpdate,
    principal: Principal = Depends(operator_principal),
) -> WriteGrantsOut:
    if body.action_type not in {action_type.value for action_type in ActionType}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown action type.")
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    repository.set_write_grant(tenant_id, body.action_type, body.granted)
    _audit(
        principal,
        tenant_id,
        "write_grant_changed",
        target=tenant_id,
        detail={"action_type": body.action_type, "granted": body.granted},
    )
    return _all_grants(tenant_id)


# --- Feedback loop: capture the IT team's verdict (per-tenant; improves future scoring) --------


@router.post("/cases/{case_id}/feedback", response_model=Case)
def submit_feedback(
    case_id: UUID,
    body: FeedbackRequest,
    principal: Principal = Depends(rate_limited_principal),
    tenant_id: str | None = Query(default=None),
) -> Case:
    tenant = resolve_tenant(principal, tenant_id)
    case = record_feedback(
        tenant,
        case_id,
        is_true_positive=body.is_true_positive,
        submitted_by=f"{principal.role.value}:{principal.subject}",
        note=body.note,
    )
    if case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")
    return case


# --- Autonomy pre-authorisation admin (operator-only; Phase 9 §3) ------------------------------


def _autonomy_status(tenant_id: str) -> AutonomyStatusOut:
    settings = get_settings()
    rows = {r["action_type"]: r for r in repository.list_autonomy_grants(tenant_id)}
    grants = [
        AutonomyGrantOut(
            tenant_id=tenant_id,
            action_type=at.value,
            mode=(rows.get(at.value, {}).get("mode") or "recommend"),
            allow_disruptive=bool(rows.get(at.value, {}).get("allow_disruptive", False)),
            confidence_floor=rows.get(at.value, {}).get("confidence_floor"),
            authorized_by=rows.get(at.value, {}).get("authorized_by"),
            version=int(rows.get(at.value, {}).get("version", 0)),
            autonomy_eligible=ACTION_CATALOGUE[at].autonomy_eligible,
        )
        for at in ActionType
    ]
    return AutonomyStatusOut(
        tenant_id=tenant_id,
        autonomy_globally_enabled=settings.autonomy_enabled,
        confidence_floor=settings.autonomy_confidence_floor,
        max_actions_per_window=settings.autonomy_max_actions_per_window,
        window_seconds=settings.autonomy_window_seconds,
        grants=grants,
        critical_assets=sorted(repository.list_critical_assets(tenant_id)),
    )


@router.get("/tenants/{tenant_id}/autonomy", response_model=AutonomyStatusOut)
def get_autonomy(
    tenant_id: str,
    principal: Principal = Depends(operator_principal),
) -> AutonomyStatusOut:
    return _autonomy_status(tenant_id)


@router.put("/tenants/{tenant_id}/autonomy", response_model=AutonomyStatusOut)
def set_autonomy(
    tenant_id: str,
    body: AutonomyGrantUpdate,
    principal: Principal = Depends(operator_principal),
) -> AutonomyStatusOut:
    if body.action_type not in {a.value for a in ActionType}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown action type.")
    if body.mode not in {m.value for m in ResponseMode}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown mode.")
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    repository.set_autonomy_grant(
        tenant_id,
        body.action_type,
        mode=body.mode,
        allow_disruptive=body.allow_disruptive,
        confidence_floor=body.confidence_floor,
        authorized_by=f"{principal.role.value}:{principal.subject}",
    )
    # The pre-authorisation is a recorded, versioned, audited decision (the contract reference).
    _audit(
        principal,
        tenant_id,
        "autonomy_grant_changed",
        target=tenant_id,
        detail={
            "action_type": body.action_type,
            "mode": body.mode,
            "allow_disruptive": body.allow_disruptive,
            "confidence_floor": body.confidence_floor,
        },
    )
    return _autonomy_status(tenant_id)


# --- Critical-asset list admin (operator-only; the headline rail, Phase 9 §4) ------------------


@router.put("/tenants/{tenant_id}/critical-assets", response_model=AutonomyStatusOut)
def add_critical_asset(
    tenant_id: str,
    body: CriticalAssetUpdate,
    principal: Principal = Depends(operator_principal),
) -> AutonomyStatusOut:
    if repository.get_tenant(tenant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    repository.add_critical_asset(tenant_id, body.asset, body.note)
    _audit(
        principal,
        tenant_id,
        "critical_asset_added",
        target=body.asset,
        detail={"note": body.note},
    )
    return _autonomy_status(tenant_id)


@router.delete("/tenants/{tenant_id}/critical-assets/{asset}", response_model=AutonomyStatusOut)
def remove_critical_asset(
    tenant_id: str,
    asset: str,
    principal: Principal = Depends(operator_principal),
) -> AutonomyStatusOut:
    repository.remove_critical_asset(tenant_id, asset)
    _audit(principal, tenant_id, "critical_asset_removed", target=asset)
    return _autonomy_status(tenant_id)


# --- Undo (reverse a completed action; Phase 9 §5) ---------------------------------------------


@router.post("/actions/{action_id}/undo", response_model=ResponseAction)
def undo_action(
    action_id: UUID,
    principal: Principal = Depends(approver_principal),
    tenant_id: str | None = Query(default=None),
) -> ResponseAction:
    tenant = resolve_tenant(principal, tenant_id)
    action = _load_action(tenant, action_id)
    try:
        undone = executor_undo(action, connector=resolve_responder(action.source))
    except (ExecutionDenied, InvalidActionState) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    repository.save_response_action(undone)
    _audit(
        principal,
        tenant,
        "action_undone",
        target=str(action_id),
        detail={"type": undone.type.value, "status": undone.status.value},
    )
    return undone


# --- DEMO-ONLY sign-in (AUTH_UX.md) ------------------------------------------------------------
# Production sign-in is Supabase Auth (email+password+TOTP) — the portal talks to Supabase directly
# and posts the resulting access token to its own BFF. This endpoint exists ONLY for the offline
# click-tour when no Supabase project is reachable, and ONLY when auth_demo_mode is enabled.


def _provisioned_demo_account(email: str):
    """Resolve an operator-provisioned tenant user for DEMO sign-in (DB-backed, best-effort).

    Lets a client user provisioned during tenant onboarding (A4) sign in during the offline
    click-tour. Demo-only: reached solely from the auth_demo_mode-gated demo-login, reuses the
    shared demo password + simulated MFA, and degrades to None (no DB / unknown user) so the pure
    DEMO_ACCOUNTS flow is unaffected. Production identity remains Supabase Auth.
    """
    from api import demo_auth

    try:
        row = repository.find_tenant_user(email)
    except Exception:
        return None
    if not row:
        return None
    try:
        role = Role(row["role"])
    except ValueError:
        return None
    if role not in {Role.client, Role.client_approver}:
        return None
    return demo_auth.DemoAccount(
        email=row["email"],
        role=role,
        tenant_id=row["tenant_id"],
        mfa_required=role is Role.client_approver,
    )


def _record_failed_signin(throttle, email: str, *, reason: str) -> None:
    """Count a failed attempt and, when it trips the lockout, make it VISIBLE to an operator.

    Credential-stuffing that nobody sees is the failure mode this guards against. Alerting is
    strictly best-effort: a monitoring problem must never turn a failed login into a 500.
    """
    if throttle is None:
        return
    if not throttle.record_failure(email):
        return
    logger.warning("sign-in lockout triggered (reason=%s)", reason)  # never log the address
    try:
        repository.raise_operator_alert(
            "signin_lockout",
            severity="warning",
            source="auth",
            summary=(
                "An account hit the failed sign-in limit and is temporarily locked out — "
                "possible credential stuffing or password guessing."
            ),
            detail={"reason": reason},
        )
    except Exception:  # pragma: no cover - best-effort by design
        logger.warning("could not record operator alert for the sign-in lockout")


@router.post(
    "/auth/demo-login",
    response_model=DemoLoginResponse,
    dependencies=[Depends(rate_limited_anonymous)],  # pre-auth: per-IP throttle (SEC-RL-01)
)
def demo_login(request: Request, body: DemoLoginRequest) -> DemoLoginResponse:
    from api import demo_auth

    settings = get_settings()
    if not settings.auth_demo_mode:
        # In production this path does not exist.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found.")

    generic = "Incorrect email or password."  # never reveal which part was wrong
    # Per-ACCOUNT failed-attempt budget, on top of the per-IP throttle above: a distributed guess
    # spread across many IPs stays under every per-IP budget but not under this one. Tracked for
    # ANY submitted email, existent or not, so the response can never be used to enumerate accounts.
    throttle = getattr(request.app.state, "login_throttle", None)
    if throttle is not None and throttle.is_locked(body.email):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed sign-in attempts. Try again later.",
            headers={"Retry-After": str(throttle.retry_after_seconds(body.email))},
        )

    account = demo_auth.lookup(body.email)
    if account is None:
        # Fall back to an operator-provisioned tenant user (demo-only, best-effort).
        account = _provisioned_demo_account(body.email)
    if account is None or not demo_auth.password_ok(body.password):
        _record_failed_signin(throttle, body.email, reason="password")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=generic)

    # MFA step: an account that requires MFA gets no token until a valid code is presented.
    if account.mfa_required:
        if not body.code:
            return DemoLoginResponse(mfa_required=True)
        if not demo_auth.mfa_ok(body.code):
            # A wrong MFA code counts too — otherwise the second factor is brute-forceable once the
            # password is known.
            _record_failed_signin(throttle, body.email, reason="mfa")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect 6-digit code."
            )

    if throttle is not None:
        throttle.record_success(body.email)  # genuine sign-in clears the counter
    token = mint_token(subject=account.email, role=account.role, tenant_id=account.tenant_id)
    return DemoLoginResponse(
        access_token=token, role=account.role.value, tenant_id=account.tenant_id
    )


@router.get(
    "/auth/sso",
    response_model=SsoDiscovery,
    dependencies=[Depends(rate_limited_anonymous)],  # pre-auth: per-IP throttle (SEC-RL-01)
)
def sso_discovery(email: str = Query(default="", max_length=320)) -> SsoDiscovery:
    """Pre-auth SSO discovery for the login page: does this email's domain sign in via SSO, and
    which provider? Deliberately minimal disclosure — no tenant id, no confirmation that an account
    exists, just enough to show the right sign-in control and enforce an SSO-only tenant
    (DEOWL_REVIEW §4, CLAUDE.md §7). Unauthenticated by necessity (it runs before sign-in)."""
    settings = get_settings()
    if not settings.auth_sso_enabled:
        return SsoDiscovery()
    domain = (email.rsplit("@", 1)[-1] if "@" in email else email).strip().lower()
    if not domain:
        return SsoDiscovery()
    try:
        row = repository.find_sso_by_domain(domain)
    except Exception:
        # A login-page HINT must never 500 on a DB blip — degrade to "no SSO" so the password
        # form still renders; an SSO-required tenant's IdP login will still enforce itself.
        logger.warning("sso discovery degraded: lookup failed for a domain")
        return SsoDiscovery()
    if row is None:
        return SsoDiscovery()
    return SsoDiscovery(sso_required=row["sso_required"], provider=row["provider"])
