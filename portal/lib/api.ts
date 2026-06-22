// The ONLY backend the portal talks to is the Phase 6 API. Every network call funnels through
// `apiFetch`, which always targets `API_BASE_URL` — there is no DB access, no third-party data
// call, and no business logic here (CLAUDE.md §10). Callers pass the bearer token explicitly so
// these functions are pure w.r.t. the session and trivially testable with a mocked fetch.

import type {
  AiMode,
  Alert,
  AssetDetail,
  AssetSummary,
  AssetSurfaceSummary,
  AuditEntry,
  AutonomyStatus,
  CaseDetail,
  CaseSummary,
  ConnectorCredentialMeta,
  ConnectorHealthResponse,
  EmailConfig,
  EmailConfigUpdate,
  Page,
  ProviderConfig,
  Recommendation,
  Report,
  ResponseAction,
  SystemHealth,
  TenantOut,
} from "@/lib/types";

export class ApiError extends Error {
  status: number;
  type: string;
  constructor(status: number, type: string, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.type = type;
  }
}

export function apiBaseUrl(): string {
  const base = process.env.API_BASE_URL;
  if (!base) {
    throw new Error("API_BASE_URL is not configured");
  }
  return base.replace(/\/+$/, "");
}

type QueryValue = string | number | undefined | null;

interface FetchOpts {
  token: string;
  method?: string;
  body?: unknown;
  accept?: string;
  tenantId?: string | null;
  query?: Record<string, QueryValue>;
}

export async function apiFetch(path: string, opts: FetchOpts): Promise<Response> {
  const url = new URL(apiBaseUrl() + path);
  if (opts.tenantId) {
    url.searchParams.set("tenant_id", opts.tenantId);
  }
  for (const [key, value] of Object.entries(opts.query ?? {})) {
    if (value !== undefined && value !== null && value !== "") {
      url.searchParams.set(key, String(value));
    }
  }
  const headers: Record<string, string> = {
    Authorization: `Bearer ${opts.token}`,
    Accept: opts.accept ?? "application/json",
  };
  let body: string | undefined;
  if (opts.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(opts.body);
  }
  return fetch(url.toString(), { method: opts.method ?? "GET", headers, body, cache: "no-store" });
}

async function apiJson<T>(path: string, opts: FetchOpts): Promise<T> {
  const response = await apiFetch(path, opts);
  if (!response.ok) {
    let type = "http_error";
    let message = response.statusText || `HTTP ${response.status}`;
    try {
      const data = await response.json();
      if (data?.error) {
        type = data.error.type ?? type;
        message = data.error.message ?? message;
      }
    } catch {
      // non-JSON error body — keep the status text
    }
    throw new ApiError(response.status, type, message);
  }
  return (await response.json()) as T;
}

export interface CaseFilters {
  status?: string;
  priority?: string;
  severity?: string;
  limit?: number;
  offset?: number;
}

export function getCases(
  token: string,
  filters: CaseFilters = {},
  tenantId?: string | null,
): Promise<Page<CaseSummary>> {
  return apiJson("/v1/cases", { token, tenantId, query: { ...filters } });
}

export function getCase(token: string, id: string, tenantId?: string | null): Promise<CaseDetail> {
  return apiJson(`/v1/cases/${encodeURIComponent(id)}`, { token, tenantId });
}

/** Count cases matching a filter — uses the API's `total` (limit=1 keeps the payload tiny). */
export async function countCases(
  token: string,
  filters: Omit<CaseFilters, "limit" | "offset"> = {},
  tenantId?: string | null,
): Promise<number> {
  const page = await getCases(token, { ...filters, limit: 1 }, tenantId);
  return page.total;
}

/** Operator-only audit log (all tenants, or scoped via tenantId). The action trail's source. */
export function getAudit(
  token: string,
  query: { tenant_id?: string | null; limit?: number; offset?: number } = {},
): Promise<Page<AuditEntry>> {
  return apiJson("/v1/audit", {
    token,
    query: { tenant_id: query.tenant_id ?? undefined, limit: query.limit, offset: query.offset },
  });
}

/** Operator-only autonomy status (the disabled Response-Settings preview reads this). */
export function getAutonomyStatus(token: string, tenantId: string): Promise<AutonomyStatus> {
  return apiJson(`/v1/tenants/${encodeURIComponent(tenantId)}/autonomy`, { token });
}

/** Operator-only self-health: OwlSOC's own subsystem liveness (DB, scheduler, connectors, alerts). */
export function getSystemHealth(token: string): Promise<SystemHealth> {
  return apiJson("/v1/system/health", { token });
}

export function getCaseReport(
  token: string,
  id: string,
  tenantId?: string | null,
): Promise<Report> {
  return apiJson(`/v1/cases/${encodeURIComponent(id)}/report`, { token, tenantId });
}

export function getAlert(token: string, id: string, tenantId?: string | null): Promise<Alert> {
  return apiJson(`/v1/alerts/${encodeURIComponent(id)}`, { token, tenantId });
}

export function getConnectorsHealth(
  token: string,
  tenantId?: string | null,
): Promise<ConnectorHealthResponse> {
  return apiJson("/v1/connectors/health", { token, tenantId });
}

// --- Assets & attack surface (DASHBOARD-S2, read-only) ----------------------------------------

export interface AssetFilters {
  internet_facing?: string;
  asset_type?: string;
  limit?: number;
  offset?: number;
}

export function getAssets(
  token: string,
  filters: AssetFilters = {},
  tenantId?: string | null,
): Promise<Page<AssetSummary>> {
  return apiJson("/v1/assets", { token, tenantId, query: { ...filters } });
}

export function getAssetsSummary(
  token: string,
  tenantId?: string | null,
): Promise<AssetSurfaceSummary> {
  return apiJson("/v1/assets/summary", { token, tenantId });
}

export function getAsset(
  token: string,
  id: string,
  tenantId?: string | null,
): Promise<AssetDetail> {
  return apiJson(`/v1/assets/${encodeURIComponent(id)}`, { token, tenantId });
}

// --- Posture recommendations (DASHBOARD-S3, read-only + lifecycle) ----------------------------

export function getRecommendations(
  token: string,
  query: { status?: string; limit?: number; offset?: number } = {},
  tenantId?: string | null,
): Promise<Page<Recommendation>> {
  return apiJson("/v1/recommendations", { token, tenantId, query: { ...query } });
}

/** Advance a recommendation's lifecycle (acknowledge/resolve) — relayed via the BFF. */
export function setRecommendationStatus(
  token: string,
  id: string,
  action: "acknowledge" | "resolve",
  tenantId?: string | null,
): Promise<Response> {
  return apiFetch(`/v1/recommendations/${encodeURIComponent(id)}/${action}`, {
    token,
    tenantId,
    method: "POST",
    body: {},
  });
}

export function getTenants(
  token: string,
  query: { limit?: number; offset?: number } = {},
): Promise<Page<TenantOut>> {
  return apiJson("/v1/tenants", { token, query });
}

// --- Operator onboarding (A4): create tenant, store connector creds, provision users -----------
// Mutations relay via the BFF (which holds the token); the API enforces operator-only + audits.
// Connector secrets are write-only: we send them once and only ever read back masked metadata.

export function createTenant(token: string, tenantId: string, name: string): Promise<Response> {
  return apiFetch("/v1/tenants", { token, method: "POST", body: { tenant_id: tenantId, name } });
}

export function getTenantConnectors(
  token: string,
  tenantId: string,
): Promise<ConnectorCredentialMeta[]> {
  return apiJson(`/v1/tenants/${encodeURIComponent(tenantId)}/connectors`, { token });
}

export function setConnectorCredentials(
  token: string,
  tenantId: string,
  source: string,
  residency: string,
  credentials: Record<string, string>,
): Promise<Response> {
  return apiFetch(
    `/v1/tenants/${encodeURIComponent(tenantId)}/connectors/${encodeURIComponent(source)}/credentials`,
    { token, method: "PUT", body: { residency, credentials } },
  );
}

export function provisionTenantUser(
  token: string,
  tenantId: string,
  email: string,
  role: string,
): Promise<Response> {
  return apiFetch(`/v1/tenants/${encodeURIComponent(tenantId)}/users`, {
    token,
    method: "POST",
    body: { email, role },
  });
}

export function getTenantProvider(token: string, tenantId: string): Promise<ProviderConfig> {
  return apiJson(`/v1/tenants/${encodeURIComponent(tenantId)}/provider`, { token });
}

export function setTenantProvider(
  token: string,
  tenantId: string,
  provider: string,
): Promise<Response> {
  return apiFetch(`/v1/tenants/${encodeURIComponent(tenantId)}/provider`, {
    token,
    method: "PUT",
    body: { provider },
  });
}

// --- Client-safe AI on/off (capability only; no provider/model identity crosses this boundary) ---

/** Read whether AI investigation is on for a tenant. Path-scoped: client→own, operator→named. */
export function getAiMode(token: string, tenantId: string): Promise<AiMode> {
  return apiJson(`/v1/tenants/${encodeURIComponent(tenantId)}/ai`, { token });
}

/** Switch AI investigation on/off. Sends ONLY a boolean — never a provider name (the API rejects
 *  any attempt to choose a provider; the destination stays whatever the operator configured). */
export function setAiMode(token: string, tenantId: string, enabled: boolean): Promise<Response> {
  return apiFetch(`/v1/tenants/${encodeURIComponent(tenantId)}/ai`, {
    token,
    method: "PUT",
    body: { enabled },
  });
}

/** Read a tenant's outbound-email-alert config. Path-scoped: client→own, operator→named. */
export function getEmailConfig(token: string, tenantId: string): Promise<EmailConfig> {
  return apiJson(`/v1/tenants/${encodeURIComponent(tenantId)}/email-config`, { token });
}

/** Update a tenant's email config. Recipients/threshold/channels are client-settable; the API
 *  ignores the residency-sensitive fields (transport / external egress) from a client (CLAUDE.md §7). */
export function setEmailConfig(
  token: string,
  tenantId: string,
  body: EmailConfigUpdate,
): Promise<Response> {
  return apiFetch(`/v1/tenants/${encodeURIComponent(tenantId)}/email-config`, {
    token,
    method: "PUT",
    body,
  });
}

export function fetchReportPdf(
  token: string,
  id: string,
  tenantId?: string | null,
): Promise<Response> {
  return apiFetch(`/v1/cases/${encodeURIComponent(id)}/report/render`, {
    token,
    tenantId,
    accept: "application/pdf",
    query: { format: "pdf" },
  });
}

/** Stream the audit-log export (CSV/JSON) from the API. The API enforces tenant scope + role; for a
 *  client the BFF passes no tenantId (the API pins to the JWT), for an operator it names the tenant. */
export function fetchAuditExport(
  token: string,
  params: { format: string; start?: string | null; end?: string | null },
  tenantId?: string | null,
): Promise<Response> {
  const query: Record<string, string> = { format: params.format };
  if (params.start) query.start = params.start;
  if (params.end) query.end = params.end;
  return apiFetch("/v1/audit/export", {
    token,
    tenantId,
    accept: params.format === "json" ? "application/json" : "text/csv",
    query,
  });
}

// --- Response actions + feedback (mutations go via the BFF, which holds the token) ------------

export function getActions(
  token: string,
  caseId: string,
  tenantId?: string | null,
): Promise<Page<ResponseAction>> {
  return apiJson(`/v1/cases/${encodeURIComponent(caseId)}/actions`, { token, tenantId });
}

export function approveAction(
  token: string,
  actionId: string,
  confirm: boolean,
  tenantId?: string | null,
): Promise<Response> {
  return apiFetch(`/v1/actions/${encodeURIComponent(actionId)}/approve`, {
    token,
    tenantId,
    method: "POST",
    body: { confirm },
  });
}

export function rejectAction(
  token: string,
  actionId: string,
  reason: string | null,
  tenantId?: string | null,
): Promise<Response> {
  return apiFetch(`/v1/actions/${encodeURIComponent(actionId)}/reject`, {
    token,
    tenantId,
    method: "POST",
    body: { reason },
  });
}

export function undoActionApi(
  token: string,
  actionId: string,
  tenantId?: string | null,
): Promise<Response> {
  return apiFetch(`/v1/actions/${encodeURIComponent(actionId)}/undo`, {
    token,
    tenantId,
    method: "POST",
    body: {},
  });
}

export function submitFeedback(
  token: string,
  caseId: string,
  isTruePositive: boolean | null,
  note: string | null,
  tenantId?: string | null,
): Promise<Response> {
  return apiFetch(`/v1/cases/${encodeURIComponent(caseId)}/feedback`, {
    token,
    tenantId,
    method: "POST",
    body: { is_true_positive: isTruePositive, note },
  });
}
