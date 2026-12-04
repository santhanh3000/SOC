import { redirect } from "next/navigation";

import { ApiError, getAiMode, getAutonomyStatus, getEmailConfig } from "@/lib/api";
import { requireSession } from "@/lib/session";
import type { AiMode, AutonomyStatus, EmailConfig } from "@/lib/types";

import { AiToggle } from "@/components/ai-toggle";
import { AuditExport } from "@/components/audit-export";
import { AutonomyPosture } from "@/components/autonomy-posture";
import { AutonomyPreview } from "@/components/autonomy-preview";
import { EmailSettings } from "@/components/email-settings";
import { EmptyState, ErrorState, Section, Skeleton } from "@/components/ui";

type SP = Record<string, string | string[] | undefined>;

// How response works TODAY — the live, human-gated model. Shown to every role so the disabled
// autonomy preview below is read against what is actually in force (CLAUDE.md §1, §8).
function LiveModel() {
  return (
    <Section title="How response works today — human-gated">
      <ol className="space-y-2 text-sm text-ink-muted">
        <li>
          <span className="font-medium">1. Recommend.</span> The engine proposes allowlisted
          containment actions from a case&apos;s entities — it never executes them.
        </li>
        <li>
          <span className="font-medium">2. Approve / reject.</span> A human reviews each action on
          the case page. Non-reversible actions require an explicit second confirmation.
        </li>
        <li>
          <span className="font-medium">3. Execute &amp; undo.</span> Approved actions run through a
          least-privilege write connector; reversible ones can be undone in one click.
        </li>
        <li>
          <span className="font-medium">4. Audit.</span> Every recommend / approve / reject /
          execute / undo is recorded immutably with who, what and when.
        </li>
      </ol>
      <p className="mt-3 rounded-md bg-ok/10 px-3 py-2 text-xs text-ok ring-1 ring-ok/20">
        Nothing is contained without a human approval. That is a hard product rule, not a setting.
      </p>
    </Section>
  );
}

export default async function ResponseSettingsPage({ searchParams }: { searchParams: Promise<SP> }) {
  const { token, principal } = await requireSession();
  const sp = await searchParams;
  const isOperator = principal.role === "operator";
  const tenant = typeof sp.tenant === "string" ? sp.tenant : undefined;

  // The AI on/off setting is per-tenant: a client manages their OWN tenant; an operator manages the
  // tenant they have in context. The API enforces that scope (and never returns a provider name).
  const aiTenant = isOperator ? tenant : principal.tenantId ?? undefined;
  let aiMode: AiMode | null = null;
  let aiError: string | null = null;
  if (aiTenant) {
    try {
      aiMode = await getAiMode(token, aiTenant);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) redirect("/logout");
      aiError = err instanceof ApiError ? err.message : "Unexpected error.";
    }
  }

  // Email-alert config is per-tenant: a client manages their own; an operator manages the tenant in
  // context. Same scope rule + RLS as the AI setting (the API never crosses tenants).
  let emailConfig: EmailConfig | null = null;
  let emailError: string | null = null;
  if (aiTenant) {
    try {
      emailConfig = await getEmailConfig(token, aiTenant);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) redirect("/logout");
      emailError = err instanceof ApiError ? err.message : "Unexpected error.";
    }
  }

  let status: AutonomyStatus | null = null;
  let postureError: string | null = null;
  if (isOperator && tenant) {
    try {
      status = await getAutonomyStatus(token, tenant);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) redirect("/logout");
      postureError = err instanceof ApiError ? err.message : "Unexpected error.";
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-ink">Response settings</h1>
        <p className="text-sm text-ink-faint">
          {isOperator
            ? tenant
              ? `Tenant: ${tenant}`
              : "Pick a tenant to manage its AI and autonomy settings."
            : "AI investigation and how containment is handled for your organisation."}
        </p>
      </div>

      <Section
        title="AI-powered investigation"
        subtitle={isOperator && aiTenant ? `Tenant: ${aiTenant}` : undefined}
      >
        {aiError ? (
          <ErrorState title="Could not load this setting" detail={aiError} />
        ) : !aiTenant ? (
          <EmptyState message="Select a tenant from Overview or Tenants to manage its AI investigation." />
        ) : aiMode ? (
          <AiToggle tenantId={aiTenant} initial={aiMode} />
        ) : (
          <Skeleton className="h-24 w-full" />
        )}
      </Section>

      <Section
        title="Email notifications"
        subtitle={isOperator && aiTenant ? `Tenant: ${aiTenant}` : undefined}
      >
        {emailError ? (
          <ErrorState title="Could not load email settings" detail={emailError} />
        ) : !aiTenant ? (
          <EmptyState message="Select a tenant from Overview or Tenants to manage its email notifications." />
        ) : emailConfig ? (
          <EmailSettings tenantId={aiTenant} initial={emailConfig} isOperator={isOperator} />
        ) : (
          <Skeleton className="h-24 w-full" />
        )}
      </Section>

      {principal.role === "client_approver" ? (
        <Section title="Audit log export (compliance)">
          <AuditExport tenantId={null} />
        </Section>
      ) : null}

      <LiveModel />

      {isOperator && !tenant ? (
        <Section title="Autonomy posture">
          <EmptyState message="Select a tenant from Overview or Tenants to view its autonomy grants." />
        </Section>
      ) : null}

      {postureError ? (
        <ErrorState title="Could not load autonomy posture" detail={postureError} />
      ) : null}

      {status ? <AutonomyPosture status={status} /> : null}

      {!isOperator ? (
        <p className="text-xs text-ink-faint">
          Autonomy pre-authorisations and the critical-asset list are operator-managed today (the
          API exposes them to operators only). You will be able to review and approve them here once
          autonomous response is validated and switched on.
        </p>
      ) : null}

      <Section title="Autonomous response">
        <AutonomyPreview />
      </Section>
    </div>
  );
}
