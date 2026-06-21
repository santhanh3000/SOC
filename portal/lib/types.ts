// TypeScript shapes that MIRROR the Phase 6 API contracts (api/schemas.py + core/schema).
// These are display types only — the portal has no data model of its own and computes nothing;
// it renders exactly what the API returns (CLAUDE.md §10).

// Mirrors the API's roles (api/auth.py): operator (cross-tenant) + the tenant-scoped client roles.
// client_approver is a client who may additionally approve/reject containment (the API enforces it).
export type Role = "operator" | "client" | "client_approver";

export type Severity = "informational" | "low" | "medium" | "high" | "critical";
export type Priority = "P1" | "P2" | "P3" | "P4";
export type CaseStatus =
  | "new"
  | "open"
  | "triaged"
  | "needs_confirmation"
  | "investigating"
  | "escalated"
  | "closed";

export interface Page<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface AttackTechnique {
  technique_id: string;
  technique_name: string | null;
  tactic: string | null;
}

export interface Entity {
  type: string;
  value: string;
  name: string | null;
  attributes: Record<string, unknown>;
}

export interface Indicator {
  type: string;
  value: string;
  attributes: Record<string, unknown>;
}

export interface SourceRef {
  source: string;
  source_alert_id: string;
  source_product: string | null;
}

export interface ScoreContribution {
  rule_id: string;
  description: string;
  points: number;
}

export interface EvidenceCitation {
  claim: string;
  evidence: string;
}

export interface RecommendedAction {
  action: string;
  rationale: string | null;
  requires_approval: boolean;
}

export interface EvidenceItem {
  ref: string;
  tool: string;
  source_ref: string | null;
  summary: string;
}

export interface InvestigationTimelineEvent {
  timestamp: string | null;
  entity: string | null;
  what: string;
  source_id: string | null;
  evidence_ref: string | null;
}

export interface TriageVerdict {
  verdict_source: "deterministic" | "llm_enriched";
  severity: Severity;
  priority: Priority;
  score: number;
  score_breakdown: ScoreContribution[];
  is_true_positive: boolean | null;
  confidence: number | null;
  confidence_rationale: string | null;
  blast_radius: string | null;
  affected_entities: string[];
  attack_techniques: AttackTechnique[];
  evidence_citations: EvidenceCitation[];
  summary: string;
  recommended_next_steps: string[];
  dedup_key: string;
}

export interface Investigation {
  timeline: InvestigationTimelineEvent[];
  root_cause_hypothesis: string | null;
  alternative_hypotheses: string[];
  scope: string | null;
  blast_radius: string | null;
  affected_entities: string[];
  attack_techniques: AttackTechnique[];
  evidence_chain: EvidenceItem[];
  confidence: number | null;
  confidence_rationale: string | null;
  unresolved_questions: string[];
  bounded: boolean;
}

export interface Report {
  case_id: string;
  tenant_id: string;
  version: number;
  generated_at: string;
  report_source: "deterministic" | "llm_enriched";
  degraded: boolean;
  executive_summary: string;
  technical_summary: string;
  severity: Severity | null;
  priority: Priority | null;
  confidence: number | null;
  confidence_rationale: string | null;
  timeline: InvestigationTimelineEvent[];
  affected_entities: string[];
  blast_radius: string | null;
  attack_techniques: AttackTechnique[];
  evidence: EvidenceItem[];
  recommended_actions: RecommendedAction[];
  unresolved_questions: string[];
}

export interface CaseSummary {
  id: string;
  title: string;
  status: CaseStatus;
  severity: Severity | null;
  priority: Priority | null;
  confidence: number | null;
  degraded: boolean;
  alert_count: number;
  has_investigation: boolean;
  has_report: boolean;
  created_at: string;
  updated_at: string;
}

export interface CaseDetail {
  id: string;
  tenant_id: string;
  title: string;
  status: CaseStatus;
  severity: Severity | null;
  priority: Priority | null;
  confidence: number | null;
  alert_ids: string[];
  source_refs: SourceRef[];
  entities: Entity[];
  indicators: Indicator[];
  attack_techniques: AttackTechnique[];
  triage: TriageVerdict | null;
  deterministic_triage: TriageVerdict | null;
  investigation: Investigation | null;
  report: Report | null;
  degraded: boolean;
  summary: string | null;
  recommended_actions: RecommendedAction[];
  created_at: string;
  updated_at: string;
}

export interface Alert {
  id: string;
  tenant_id: string;
  source: string;
  source_alert_id: string;
  source_query: string | null;
  source_product: string | null;
  title: string;
  description: string | null;
  severity: Severity;
  status: string;
  created_at: string | null;
  received_at: string;
  entities: Entity[];
  indicators: Indicator[];
  attack_techniques: AttackTechnique[];
  raw: Record<string, unknown>;
}

export interface ConnectorHealth {
  source: string;
  configured: boolean;
  mode: string;
  status: string;
  last_ingest_at: string | null;
}

export interface ConnectorHealthResponse {
  tenant_id: string;
  connectors: ConnectorHealth[];
}

export interface TenantOut {
  id: string;
  name: string;
  created_at: string | null;
}

// Masked view of a stored connector credential (api/schemas.py ConnectorCredentialsOut). Carries the
// FIELD NAMES and a fingerprint only — NEVER the secret values, which are write-only and encrypted
// at rest (CLAUDE.md §7). The portal never receives, and so can never echo, a secret.
export interface ConnectorCredentialMeta {
  tenant_id: string;
  source: string;
  residency: string;
  configured: boolean;
  key_fields: string[]; // names of the stored fields, never their values
  fingerprint: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface TenantUser {
  tenant_id: string;
  email: string;
  role: string;
  created_at: string | null;
}

// --- Self-health + operator alerts (OPERATIONAL_HARDENING §3). Operator-only diagnostics. ---

export interface OperatorAlert {
  kind: string;
  tenant_id: string | null;
  source: string | null;
  severity: string; // warning | critical
  summary: string;
  occurrences: number;
  last_seen_at: string | null;
}

export interface SchedulerJobHealth {
  job: string;
  status: string; // ok | degraded | stale | failed | never_run
  last_run_at: string | null;
  last_status?: string | null;
  tenants_failed?: number | null;
}

export interface UnhealthyConnector {
  tenant_id: string;
  source: string;
  status: string; // down | throttled
  consecutive_failures: number;
  last_success_at: string | null;
}

export interface SystemHealth {
  status: string; // ok | degraded | down — the worst subsystem
  generated_at: string;
  replay_mode?: boolean; // demo/fixture data marker
  database: {
    status: string;
    reachable: boolean;
    latency_ms: number | null;
    circuit: string;
    error?: string | null;
  };
  scheduler: { enabled: boolean; status: string; jobs: SchedulerJobHealth[] };
  connectors: { status: string; total: number; unhealthy: UnhealthyConnector[] };
  open_alerts: OperatorAlert[];
}

export interface ProviderConfig {
  tenant_id: string;
  provider: string;
  configured_provider: string; // operator-set AI identity (operator-only; never shown to clients)
  data_destination: string;
  allowed_destinations: string[];
  timeout_seconds: number;
}

// Client-safe AI capability state. Mirrors api/schemas.py AiModeOut — deliberately NO provider or
// model identity, only on/off + a capability tier. Which provider runs / where data goes is fixed
// by the operator and never travels to the client (CLAUDE.md §7, §10).
export interface AiMode {
  tenant_id: string;
  enabled: boolean;
  tier: string; // "ai_assisted" | "standard" — capability language only
  configurable: boolean; // whether an operator has configured an AI provider that can be switched on
}

// Per-tenant outbound-email-alert config. Mirrors api/schemas.py EmailConfigOut. Carries no secret;
// `residency_permitted` tells the client whether an external relay is allowed to egress (CLAUDE.md §7).
export interface EmailConfig {
  tenant_id: string;
  service_desk_email: string | null;
  service_desk_enabled: boolean;
  soc_staff_emails: string[];
  staff_enabled: boolean;
  severity_threshold: string;
  transport: string;
  allow_external_egress: boolean;
  residency_permitted: boolean;
  max_emails_per_hour: number;
  digest_threshold: number;
  updated_at: string | null;
}

// A partial update. Recipients/threshold/channels/caps are client-settable; `transport` and
// `allow_external_egress` are operator-only (the API ignores them from a client).
export interface EmailConfigUpdate {
  service_desk_email?: string | null;
  service_desk_enabled?: boolean;
  soc_staff_emails?: string[];
  staff_enabled?: boolean;
  severity_threshold?: string;
  max_emails_per_hour?: number;
  digest_threshold?: number;
  transport?: string;
  allow_external_egress?: boolean;
}

export type ActionStatus =
  | "recommended"
  | "pending_approval"
  | "approved"
  | "rejected"
  | "executing"
  | "done"
  | "failed"
  | "undone";

export interface AuditEntry {
  tenant_id: string;
  actor: string;
  action: string;
  target: string | null;
  occurred_at: string;
  detail: Record<string, unknown>;
}

export interface AutonomyGrant {
  tenant_id: string;
  action_type: string;
  mode: string;
  allow_disruptive: boolean;
  confidence_floor: number | null;
  authorized_by: string | null;
  version: number;
  autonomy_eligible: boolean;
}

export interface AutonomyStatus {
  tenant_id: string;
  autonomy_globally_enabled: boolean;
  confidence_floor: number;
  max_actions_per_window: number;
  window_seconds: number;
  grants: AutonomyGrant[];
  critical_assets: string[];
}

// --- Assets & attack surface (DASHBOARD-S2). Every exposure value carries source + freshness. ---

export type InternetFacing = "yes" | "no" | "unknown";

export interface AssetExposure {
  internet_facing: InternetFacing;
  exposure_level: string | null;
  exposure_score: number | null;
  source: string; // defender_endpoint | defender_easm | unavailable (provenance)
  observed_at: string | null; // when the source observed it (freshness)
  details: Record<string, unknown>;
}

export interface AssetSummary {
  id: string;
  source: string;
  source_asset_id: string;
  name: string;
  asset_type: string;
  os: string | null;
  role: string | null;
  internet_facing: InternetFacing;
  exposure_source: string;
  exposure_observed_at: string | null;
  observed_at: string; // last refresh — freshness stamp
  newly_internet_facing: boolean;
  stale: boolean;
}

export interface AssetCaseRef {
  id: string;
  title: string;
  severity: Severity | null;
  priority: Priority | null;
  status: CaseStatus;
}

export interface AssetExposureChange {
  internet_facing: InternetFacing;
  exposure_source: string;
  observed_at: string | null;
  recorded_at: string | null;
  detail: Record<string, unknown>;
}

export interface AssetDetail {
  id: string;
  tenant_id: string;
  source: string;
  source_asset_id: string;
  source_query: string | null;
  name: string;
  asset_type: string;
  os: string | null;
  role: string | null;
  tags: string[];
  owner: string | null;
  identities: string[];
  last_seen: string | null;
  health: string | null;
  exposure: AssetExposure;
  first_internet_facing_at: string | null;
  first_observed_at: string;
  observed_at: string;
  newly_internet_facing: boolean;
  stale: boolean;
  attributes: Record<string, unknown>;
  exposure_history: AssetExposureChange[];
  related_cases: AssetCaseRef[];
}

export interface AssetSurfaceSummary {
  tenant_id: string;
  total: number;
  internet_facing: number;
  newly_internet_facing: number;
  unknown_exposure: number;
  stale: number;
  last_refreshed_at: string | null;
  assets_available: boolean;
  exposure_available: boolean;
  newly_internet_facing_names: string[];
}

// --- Posture recommendations (DASHBOARD-S3). Evidence-cited, advisory, read-only. ---

export type RecommendationStatus = "open" | "acknowledged" | "resolved";

export interface EvidenceRef {
  ref_type: string; // "case" | "asset" | "source" | "metric"
  ref_id: string | null; // case/asset id for deep-linking, when applicable
  label: string;
  pivot: string | null; // raw pivot id (source finding id, source:asset_id)
  detail: string | null;
}

export interface Recommendation {
  id: string;
  tenant_id: string;
  kind: string;
  dedup_key: string;
  title: string;
  why_it_matters: string;
  recommended_action: string;
  priority: Priority;
  risk_score: number;
  ranking_rationale: string;
  evidence: EvidenceRef[];
  source: string; // deterministic | llm_enriched (phrasing provenance)
  status: RecommendationStatus;
  data_as_of: string; // freshness
  created_at: string;
  updated_at: string;
}

export interface ResponseAction {
  id: string;
  case_id: string;
  tenant_id: string;
  type: string;
  target_entity: string;
  source: string | null;
  params: Record<string, unknown>;
  reversible: boolean;
  status: ActionStatus;
  recommended_by: string;
  requested_at: string;
  decided_by: string | null;
  decided_at: string | null;
  executed_at: string | null;
  result: Record<string, unknown> | null;
  reason: string | null;
  autonomous: boolean;
  undone_at: string | null;
}
