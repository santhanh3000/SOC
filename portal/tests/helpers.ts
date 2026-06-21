// Shared test fixtures + a token forger. Tokens are NOT signed — the portal only decodes claims
// for UI hints (the API verifies), so an unsigned token with the right claims is enough to test.

import type {
  AutonomyStatus,
  CaseDetail,
  CaseSummary,
  Report,
  ResponseAction,
} from "@/lib/types";

export function makeToken(payload: Record<string, unknown>): string {
  const enc = (obj: unknown) => Buffer.from(JSON.stringify(obj)).toString("base64url");
  const header = enc({ alg: "HS256", typ: "JWT" });
  const body = enc({ exp: Math.floor(Date.now() / 1000) + 3600, ...payload });
  return `${header}.${body}.unsigned`;
}

export function clientToken(tenant = "tenant-a"): string {
  return makeToken({ sub: "alice", role: "client", tenant_id: tenant });
}

export function operatorToken(): string {
  return makeToken({ sub: "ops", role: "operator" });
}

export const sampleSummary: CaseSummary = {
  id: "11111111-1111-1111-1111-111111111111",
  title: "Suspicious sign-in for jdoe",
  status: "needs_confirmation",
  severity: "high",
  priority: "P2",
  confidence: 0.4,
  degraded: true,
  alert_count: 2,
  has_investigation: true,
  has_report: true,
  created_at: "2026-05-20T03:00:00Z",
  updated_at: "2026-05-20T03:05:00Z",
};

export const sampleCase: CaseDetail = {
  id: "11111111-1111-1111-1111-111111111111",
  tenant_id: "tenant-a",
  title: "Suspicious sign-in for jdoe",
  status: "investigating",
  severity: "high",
  priority: "P2",
  confidence: 0.6,
  alert_ids: ["a1"],
  source_refs: [
    { source: "azure_sentinel", source_alert_id: "ALERT-123", source_product: "Azure AD" },
  ],
  entities: [{ type: "account", value: "jdoe@contoso.com", name: null, attributes: {} }],
  indicators: [{ type: "ipv4", value: "203.0.113.5", attributes: {} }],
  attack_techniques: [{ technique_id: "T1078", technique_name: "Valid Accounts", tactic: null }],
  triage: {
    verdict_source: "deterministic",
    severity: "high",
    priority: "P2",
    score: 12,
    score_breakdown: [
      { rule_id: "baseline_deviation", description: "country BR never seen in 90d", points: 4 },
    ],
    is_true_positive: null,
    confidence: 0.4,
    confidence_rationale: "single new-ASN sign-in",
    blast_radius: "account jdoe only",
    affected_entities: ["jdoe@contoso.com"],
    attack_techniques: [],
    evidence_citations: [],
    summary: "New-country sign-in for jdoe.",
    recommended_next_steps: ["Review jdoe sign-in history."],
    dedup_key: "dk-1",
  },
  deterministic_triage: null,
  investigation: {
    timeline: [
      {
        timestamp: "2026-05-20T03:01:00Z",
        entity: "jdoe@contoso.com",
        what: "Reviewed entity baseline",
        source_id: "ALERT-123",
        evidence_ref: "E1",
      },
    ],
    root_cause_hypothesis: "suspected account compromise",
    alternative_hypotheses: ["legitimate travel"],
    scope: "single identity",
    blast_radius: "lateral movement risk",
    affected_entities: ["jdoe@contoso.com"],
    attack_techniques: [{ technique_id: "T1110", technique_name: "Brute Force", tactic: null }],
    evidence_chain: [
      {
        ref: "E1",
        tool: "get_baseline_context",
        source_ref: "baseline:jdoe@contoso.com",
        summary: "baseline known for jdoe",
      },
    ],
    confidence: 0.6,
    confidence_rationale: "corroborated by baseline",
    unresolved_questions: ["Was MFA satisfied?"],
    bounded: false,
  },
  report: {
    case_id: "11111111-1111-1111-1111-111111111111",
    tenant_id: "tenant-a",
    version: 1,
    generated_at: "2026-05-20T03:06:00Z",
    report_source: "deterministic",
    degraded: false,
    executive_summary: "exec",
    technical_summary: "tech",
    severity: "high",
    priority: "P2",
    confidence: 0.6,
    confidence_rationale: null,
    timeline: [],
    affected_entities: ["jdoe@contoso.com"],
    blast_radius: null,
    attack_techniques: [],
    evidence: [],
    recommended_actions: [],
    unresolved_questions: [],
  },
  degraded: true,
  summary: null,
  recommended_actions: [
    { action: "Disable jdoe session", rationale: "Contain potential compromise", requires_approval: true },
  ],
  created_at: "2026-05-20T03:00:00Z",
  updated_at: "2026-05-20T03:05:00Z",
};

export const sampleReport: Report = {
  case_id: "11111111-1111-1111-1111-111111111111",
  tenant_id: "tenant-a",
  version: 2,
  generated_at: "2026-05-20T03:06:00Z",
  report_source: "llm_enriched",
  degraded: false,
  executive_summary: "An account showed an anomalous sign-in.",
  technical_summary: "Correlates 2 alerts from azure_sentinel.",
  severity: "high",
  priority: "P2",
  confidence: 0.6,
  confidence_rationale: "corroborated by baseline deviation",
  timeline: [
    {
      timestamp: "2026-05-20T03:01:00Z",
      entity: "jdoe@contoso.com",
      what: "Anomalous sign-in",
      source_id: "ALERT-123",
      evidence_ref: "E1",
    },
  ],
  affected_entities: ["jdoe@contoso.com"],
  blast_radius: "account jdoe only",
  attack_techniques: [{ technique_id: "T1078", technique_name: "Valid Accounts", tactic: null }],
  evidence: [
    { ref: "E1", tool: "source_alert", source_ref: "azure_sentinel:ALERT-123", summary: "finding" },
  ],
  recommended_actions: [{ action: "Review sign-in history", rationale: null, requires_approval: true }],
  unresolved_questions: ["Was MFA satisfied?"],
};

export const sampleAction: ResponseAction = {
  id: "act-1",
  case_id: "11111111-1111-1111-1111-111111111111",
  tenant_id: "tenant-a",
  type: "isolate_host",
  target_entity: "host-7",
  source: "azure_sentinel",
  params: {},
  reversible: true,
  status: "pending_approval",
  recommended_by: "engine:deterministic",
  requested_at: "2026-05-20T03:02:00Z",
  decided_by: null,
  decided_at: null,
  executed_at: null,
  result: null,
  reason: null,
  autonomous: false,
  undone_at: null,
};

export const sampleNonReversibleAction: ResponseAction = {
  ...sampleAction,
  id: "act-2",
  type: "quarantine_file",
  target_entity: "abc123hash",
  reversible: false,
};

// A completed, reversible action — exercises the per-action trail + the Undo button.
export const sampleDoneAction: ResponseAction = {
  ...sampleAction,
  id: "act-3",
  status: "done",
  decided_by: "operator:ops",
  decided_at: "2026-05-20T03:03:00Z",
  executed_at: "2026-05-20T03:03:05Z",
  result: { simulated: true },
};

export const sampleAutonomyStatus: AutonomyStatus = {
  tenant_id: "tenant-a",
  autonomy_globally_enabled: false,
  confidence_floor: 0.85,
  max_actions_per_window: 5,
  window_seconds: 3600,
  critical_assets: ["dc01.corp.local", "10.0.0.5"],
  grants: [
    {
      tenant_id: "tenant-a",
      action_type: "isolate_host",
      mode: "recommend",
      allow_disruptive: false,
      confidence_floor: null,
      authorized_by: null,
      version: 0,
      autonomy_eligible: true,
    },
    {
      tenant_id: "tenant-a",
      action_type: "block_domain",
      mode: "recommend",
      allow_disruptive: false,
      confidence_floor: null,
      authorized_by: null,
      version: 0,
      autonomy_eligible: false,
    },
  ],
};
