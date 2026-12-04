"""Typed API response/request contracts (Phase 6, CLAUDE.md §10).

These are the deliberate external shapes the portal builds against — never raw DB rows. Domain
models that are already curated, structured contracts (``Case``, ``Report``, ``Alert``) are reused
directly for detail views; list views use lighter summaries. A generic ``Page`` envelope gives
every collection consistent pagination.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from core.schema import Asset, Case, CaseStatus, Priority, Severity


class IngestRequest(BaseModel):
    tenant_id: str = Field(max_length=64)
    since: datetime | None = None

    @field_validator("since")
    @classmethod
    def _ensure_aware(cls, value: datetime | None) -> datetime | None:
        # A timezone-NAIVE `since` (the obvious shape a caller types, "2020-01-01T00:00:00") is
        # coerced to UTC at the boundary, so the connectors' aware-vs-aware comparison can never
        # raise a TypeError that would silently abort the ingest run (DEOWL_REVIEW IB-01).
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


class TriageRunRequest(BaseModel):
    tenant_id: str = Field(max_length=64)


class Page[T](BaseModel):
    """A paginated slice of a collection."""

    items: list[T]
    total: int
    limit: int
    offset: int


class CaseSummary(BaseModel):
    """Lightweight case row for list views (the full case is the detail endpoint)."""

    id: UUID
    title: str
    status: CaseStatus
    severity: Severity | None = None
    priority: Priority | None = None
    confidence: float | None = None
    degraded: bool = False
    alert_count: int = 0
    has_investigation: bool = False
    has_report: bool = False
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_case(cls, case: Case) -> CaseSummary:
        return cls(
            id=case.id,
            title=case.title,
            status=case.status,
            severity=case.severity,
            priority=case.priority,
            confidence=case.confidence,
            degraded=case.degraded,
            alert_count=len(case.alert_ids),
            has_investigation=case.investigation is not None,
            has_report=case.report is not None,
            created_at=case.created_at,
            updated_at=case.updated_at,
        )


class ConnectorHealth(BaseModel):
    source: str
    configured: bool
    mode: str  # "replay" | "live"
    status: str  # "ok" | "throttled" | "down" | "unconfigured" (healthy reports as "ok")
    last_ingest_at: str | None = None
    last_success_at: str | None = None  # last successful pull (real health, OPERATIONAL_HARDENING)
    consecutive_failures: int = 0


class ConnectorHealthResponse(BaseModel):
    tenant_id: str
    connectors: list[ConnectorHealth]


# --- Self-health + operator alerts (OPERATIONAL_HARDENING §3) -----------------------------------
# Operator-only diagnostic surfaces. The nested subsystem objects are structured JSON (the deep
# diagnostic shape is built in core.health); the top-level contract is typed.


class OperatorAlertOut(BaseModel):
    kind: str
    tenant_id: str | None = None
    source: str | None = None
    severity: str  # warning | critical
    summary: str
    occurrences: int = 1
    last_seen_at: str | None = None


class SystemHealthResponse(BaseModel):
    status: str  # ok | degraded | down — the worst subsystem
    generated_at: str
    replay_mode: bool = False  # demo/fixture data marker — shown unmissably to the operator
    database: dict
    scheduler: dict
    connectors: dict
    open_alerts: list[OperatorAlertOut]


class ResolveAlertRequest(BaseModel):
    kind: str = Field(max_length=64)
    tenant_id: str | None = Field(default=None, max_length=64)
    source: str | None = Field(default=None, max_length=64)


# --- Assets & attack surface (DASHBOARD-S2) ----------------------------------------------------
# Exposure is surfaced WITH provenance + freshness on every claim; `unknown`/`unavailable` are shown
# honestly. Derived flags (newly_internet_facing, stale) are computed at read time from config
# windows + the asset's own observed_at, so the portal never has to infer them.


class AssetExposureOut(BaseModel):
    internet_facing: str  # yes | no | unknown
    exposure_level: str | None = None
    exposure_score: float | None = None
    source: str  # defender_endpoint | defender_easm | unavailable (provenance)
    observed_at: datetime | None = None  # when the source observed it (freshness)
    details: dict = {}


class AssetSummary(BaseModel):
    """Lightweight asset row for the attack-surface list (the full asset is the detail endpoint)."""

    id: UUID
    source: str
    source_asset_id: str
    name: str
    asset_type: str
    os: str | None = None
    role: str | None = None
    internet_facing: str  # yes | no | unknown
    exposure_source: str  # provenance of the exposure value
    exposure_observed_at: datetime | None = None
    observed_at: datetime  # last refresh — the freshness stamp
    newly_internet_facing: bool = False
    stale: bool = False

    @classmethod
    def from_asset(
        cls,
        asset: Asset,
        *,
        now: datetime,
        window_hours: int,
        staleness_hours: int,
    ) -> AssetSummary:
        return cls(
            id=asset.id,
            source=asset.source,
            source_asset_id=asset.source_asset_id,
            name=asset.name,
            asset_type=asset.asset_type.value,
            os=asset.os,
            role=asset.role,
            internet_facing=asset.exposure.internet_facing.value,
            exposure_source=asset.exposure.source.value,
            exposure_observed_at=asset.exposure.observed_at,
            observed_at=asset.observed_at,
            newly_internet_facing=asset.is_newly_internet_facing(
                now=now, window_hours=window_hours
            ),
            stale=asset.is_stale(now=now, threshold_hours=staleness_hours),
        )


class AssetCaseRef(BaseModel):
    """A case that references an asset (so the portal can link asset <-> case)."""

    id: UUID
    title: str
    severity: Severity | None = None
    priority: Priority | None = None
    status: CaseStatus


class AssetDetailOut(BaseModel):
    """Full asset detail: inventory + exposure (with provenance/freshness) + history + links."""

    id: UUID
    tenant_id: str
    source: str
    source_asset_id: str
    source_query: str | None = None
    name: str
    asset_type: str
    os: str | None = None
    role: str | None = None
    tags: list[str] = []
    owner: str | None = None
    identities: list[str] = []
    last_seen: datetime | None = None
    health: str | None = None
    exposure: AssetExposureOut
    first_internet_facing_at: datetime | None = None
    first_observed_at: datetime
    observed_at: datetime
    newly_internet_facing: bool = False
    stale: bool = False
    attributes: dict = {}
    exposure_history: list[dict] = []
    related_cases: list[AssetCaseRef] = []


class AssetSurfaceSummary(BaseModel):
    """Top-of-page attack-surface stats + freshness + feed availability (honest "not available")."""

    tenant_id: str
    total: int
    internet_facing: int
    newly_internet_facing: int
    unknown_exposure: int
    stale: int
    last_refreshed_at: str | None = None
    assets_available: bool
    exposure_available: bool
    newly_internet_facing_names: list[str] = []


class AssetRefreshResponse(BaseModel):
    source: str
    saved: int
    skipped: int
    assets_available: bool
    exposure_available: bool
    newly_internet_facing: list[str] = []
    unavailable_feeds: list[str] = []


class TenantOut(BaseModel):
    id: str
    name: str
    created_at: datetime | None = None


class TenantCreateRequest(BaseModel):
    """Operator onboarding: create a new tenant (no data). tenant_id is a stable slug."""

    tenant_id: str = Field(max_length=64)
    name: str = Field(max_length=200)


class ConnectorCredentialsIn(BaseModel):
    """Operator onboarding: a tenant's connector secrets. Write-only — never echoed back.

    ``credentials`` carries the source-specific secret fields (e.g. azure_client_secret,
    aws_external_id); they are validated, encrypted, and stored — and NEVER returned or logged.
    """

    residency: str = Field(default="unspecified", max_length=64)
    # Cap the number of credential fields; values are encrypted at rest and never echoed (A4).
    credentials: dict[str, str] = Field(max_length=50)

    @field_validator("credentials")
    @classmethod
    def _bound_credential_fields(cls, value: dict[str, str]) -> dict[str, str]:
        # Bound each field name/value too (LAUNCH_REVIEW IR-03) — a connector secret is a key or
        # an ID, never a megabyte. Rejecting oversize input here keeps the encrypt-and-store path
        # (and the DB row) bounded.
        for key, secret in value.items():
            if len(key) > 128:
                raise ValueError("credential field names must be <= 128 characters")
            if len(secret) > 4096:
                raise ValueError("credential values must be <= 4096 characters")
        return value


class ConnectorCredentialsOut(BaseModel):
    """Masked view of a stored connector credential: metadata only, NEVER the secret values."""

    tenant_id: str
    source: str
    residency: str
    configured: bool = True
    key_fields: list[str] = []  # NAMES of the stored fields, never their values
    fingerprint: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class TenantUserIn(BaseModel):
    """Operator onboarding: provision a client user's role within a tenant."""

    email: str = Field(max_length=320)
    role: str = Field(max_length=32)  # client | client_approver (validated in the route)


class TenantUserOut(BaseModel):
    tenant_id: str
    email: str
    role: str
    created_at: datetime | None = None


class ProviderConfigOut(BaseModel):
    """A tenant's Axis-2 judgement provider and the residency it implies (CLAUDE.md §2, §7).

    Operator-facing only (the provider admin is operator-gated), so it carries the full truth: the
    ACTIVE provider, the operator-configured AI identity that an on/off toggle restores, and the
    residency. None of this is ever exposed to a client — clients see only ``AiModeOut``.
    """

    tenant_id: str
    provider: str
    configured_provider: (
        str  # operator-set AI identity, preserved across on/off — never shown to clients
    )
    data_destination: str
    allowed_destinations: list[str]
    timeout_seconds: float


class ProviderConfigUpdate(BaseModel):
    provider: str  # validated against the registry's known providers in the route


class AiModeOut(BaseModel):
    """Client-safe AI capability state — the ONLY provider-related shape a client may ever see.

    Deliberately carries NO provider or model identity: just whether AI investigation is on and the
    resulting capability tier. Which provider runs and where data goes are fixed by the operator and
    never surfaced here. A client toggling ``enabled`` can only switch the operator-configured
    provider on or off — it can never redirect data elsewhere (CLAUDE.md §7, §10).
    """

    tenant_id: str
    enabled: bool
    tier: str  # "ai_assisted" | "standard" — capability language, never a provider/model name
    configurable: bool  # whether an operator has configured an AI provider that can be switched on


class AiModeUpdate(BaseModel):
    enabled: bool


class SsoConfigOut(BaseModel):
    """A tenant's enterprise-SSO sign-in policy (operator-facing, DEOWL_REVIEW §4)."""

    tenant_id: str
    sso_required: bool
    provider: str  # none | entra | google | saml_oidc
    idp_domain: str | None = None
    sso_satisfies_mfa: bool = True


class SsoConfigUpdate(BaseModel):
    sso_required: bool = False
    provider: str = Field(default="none", max_length=32)  # validated against the allowed set
    idp_domain: str | None = Field(default=None, max_length=253)  # DNS name length bound
    sso_satisfies_mfa: bool = True


class SsoDiscovery(BaseModel):
    """Pre-auth SSO discovery for the login page. Deliberately minimal: whether a domain uses SSO
    and the provider type — NEVER the tenant id or any tenant data (an anonymous caller learns
    nothing beyond "this domain signs in via this kind of IdP")."""

    sso_required: bool = False
    provider: str = "none"


class EmailConfigOut(BaseModel):
    """A tenant's outbound-email-alert configuration (recipients, threshold, channels, caps).

    Returned to operators (any named tenant) and clients (their own). It carries no secret — SMTP
    relay credentials live in settings/secrets, never here. ``residency_permitted`` tells the caller
    whether sends will actually leave (an external relay needs the operator's egress grant); it is
    surfaced so a client understands WHY email may be configured-but-not-delivering.
    """

    tenant_id: str
    service_desk_email: str | None = None
    service_desk_enabled: bool = False
    soc_staff_emails: list[str] = []
    staff_enabled: bool = False
    severity_threshold: str = "high"
    transport: str = "mock"
    allow_external_egress: bool = False
    residency_permitted: bool = False
    max_emails_per_hour: int = 20
    digest_threshold: int = 5
    updated_at: datetime | None = None


class EmailConfigUpdate(BaseModel):
    """A partial update to a tenant's email config. Omitted fields are left unchanged.

    Recipients, the threshold, the per-channel on/off, and the caps are client-settable (a client
    manages their own intake). ``transport`` and ``allow_external_egress`` are RESIDENCY-sensitive
    and operator-only — a client value for them is ignored by the route (defence-in-depth), never
    able to redirect where the tenant's data egresses (CLAUDE.md §7)."""

    service_desk_email: str | None = Field(default=None, max_length=320)
    service_desk_enabled: bool | None = None
    soc_staff_emails: list[str] | None = Field(default=None, max_length=25)
    staff_enabled: bool | None = None
    severity_threshold: str | None = Field(default=None, max_length=20)
    max_emails_per_hour: int | None = Field(default=None, ge=1, le=1000)
    digest_threshold: int | None = Field(default=None, ge=1, le=1000)
    # Operator-only (residency). Ignored when the caller is a client.
    transport: str | None = Field(default=None, max_length=32)
    allow_external_egress: bool | None = None


class EmailLedgerEntryOut(BaseModel):
    """One outbound-email attempt from the tenant-isolated send ledger (operator + own-tenant)."""

    id: str
    channel: str  # service_desk | soc_staff
    recipient: str
    severity: str | None = None
    case_count: int = 1
    status: str  # sent | digested | failed | blocked
    attempts: int = 0
    error: str | None = None
    created_at: datetime | None = None
    sent_at: datetime | None = None


class AuditEntryOut(BaseModel):
    tenant_id: str
    actor: str
    action: str
    target: str | None = None
    occurred_at: datetime
    detail: dict = {}


class ApproveRequest(BaseModel):
    # Explicit second confirmation, required by the gate for non-reversible actions (CLAUDE.md §8).
    confirm: bool = False


class RejectRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class WriteGrantUpdate(BaseModel):
    action_type: str = Field(max_length=64)
    granted: bool


class WriteGrantsOut(BaseModel):
    tenant_id: str
    grants: dict[str, bool]


class FeedbackRequest(BaseModel):
    is_true_positive: bool | None = None
    # Client-reachable + persisted to the case + a feedback signal — bound it (DEOWL_REVIEW IB-02).
    note: str | None = Field(default=None, max_length=8000)


class AutonomyGrantUpdate(BaseModel):
    action_type: str
    mode: str = "recommend"  # "recommend" | "auto_notify"
    allow_disruptive: bool = False
    confidence_floor: float | None = Field(default=None, ge=0.0, le=1.0)


class AutonomyGrantOut(BaseModel):
    tenant_id: str
    action_type: str
    mode: str
    allow_disruptive: bool
    confidence_floor: float | None = Field(default=None, ge=0.0, le=1.0)
    authorized_by: str | None = None
    version: int
    autonomy_eligible: bool  # whether the action type is reversible + low-blast at all


class AutonomyStatusOut(BaseModel):
    tenant_id: str
    autonomy_globally_enabled: bool  # the master switch (off until eval calibration verified)
    confidence_floor: float
    max_actions_per_window: int
    window_seconds: int
    grants: list[AutonomyGrantOut]
    critical_assets: list[str]


class CriticalAssetUpdate(BaseModel):
    asset: str = Field(max_length=512)
    note: str | None = Field(default=None, max_length=2000)


class DemoLoginRequest(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=1024)
    code: str | None = Field(default=None, max_length=16)  # simulated MFA code


class DemoLoginResponse(BaseModel):
    # Step 1 returns mfa_required (no token yet); step 2 (with code) returns the access_token.
    mfa_required: bool = False
    access_token: str | None = None
    role: str | None = None
    tenant_id: str | None = None


class IngestResponse(BaseModel):
    source: str
    saved: int
    skipped: int


class TriageRunResponse(BaseModel):
    tenant_id: str
    cases: int


# --- Data governance: retention, offboarding, access review (0021 / 0022) ------------------------


class RetentionPolicyOut(BaseModel):
    """A tenant's operational-data retention window. ``None`` = retain indefinitely."""

    tenant_id: str
    retention_days: int | None = None


class RetentionPolicyRequest(BaseModel):
    # Bounded: at least a day (below that is almost certainly a mistake), at most ~10 years.
    retention_days: int = Field(ge=1, le=3650)


class TenantDeleteRequest(BaseModel):
    """Second confirmation for a destructive offboarding — the caller must retype the tenant id."""

    confirm_tenant_id: str = Field(min_length=1, max_length=128)
    reason: str | None = Field(default=None, max_length=500)


class TenantDeleteResponse(BaseModel):
    tenant_id: str
    deleted: dict[str, int]
    total: int
    audit_retained: bool


class AccessReviewEntry(BaseModel):
    """One row of access-review evidence (ISO 27001 A.5.18)."""

    email: str
    role: str
    created_at: datetime | None = None
    last_activity_at: datetime | None = None
