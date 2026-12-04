import { redirect } from "next/navigation";

import { ApiError, getActions, getCase } from "@/lib/api";
import { requireSession } from "@/lib/session";
import type { ResponseAction } from "@/lib/types";

import { ActionsPanel } from "@/components/actions-panel";
import { CaseAssetContext } from "@/components/case-asset-context";
import { CaseExplainer } from "@/components/case-explainer";
import { CaseView } from "@/components/case-view";
import { FeedbackForm } from "@/components/feedback-form";
import { ErrorState, Section } from "@/components/ui";

type SP = Record<string, string | string[] | undefined>;

// Roles allowed to decide on containment (the API/gate is the real authority; this only gates UI).
const APPROVER_ROLES = new Set(["operator", "client_approver"]);

export default async function CaseDetailPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<SP>;
}) {
  const { token, principal } = await requireSession();
  const { id } = await params;
  const sp = await searchParams;
  const tenant = typeof sp.tenant === "string" ? sp.tenant : undefined;
  const tenantParam = principal.role === "operator" ? tenant : null;

  let detail;
  try {
    detail = await getCase(token, id, tenantParam);
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    if (err instanceof ApiError && err.status === 404) {
      return <ErrorState title="Case not found" detail="It may not exist, or you may not have access to it." />;
    }
    const detailMsg = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load case" detail={detailMsg} />;
  }

  // Containment actions are a separate, mutating surface — fetch them but never let a failure here
  // break the (read-only) case view.
  let actions: ResponseAction[] = [];
  try {
    actions = (await getActions(token, id, tenantParam)).items;
  } catch {
    actions = [];
  }

  const reportHref = `/cases/${id}/report${tenant ? `?tenant=${encodeURIComponent(tenant)}` : ""}`;
  const linkSuffix = tenant ? `?tenant=${encodeURIComponent(tenant)}` : "";
  return (
    <div className="space-y-6">
      <CaseExplainer caseDetail={detail} />

      <CaseAssetContext
        token={token}
        tenantParam={tenantParam ?? null}
        entities={detail.entities}
        linkSuffix={linkSuffix}
      />

      <CaseView caseDetail={detail} reportHref={reportHref} />

      <Section title="Containment actions (human approval required) · action trail">
        <p className="mb-3 text-xs text-ink-faint">
          Recommendations only. Execution happens via a write connector ONLY after a human approves,
          and only if the tenant has the write grant — the API enforces this regardless of the UI.
        </p>
        <ActionsPanel
          actions={actions}
          canApprove={APPROVER_ROLES.has(principal.role)}
          tenantId={tenantParam ?? null}
        />
      </Section>

      <Section title="Feedback">
        <FeedbackForm caseId={id} tenantId={tenantParam ?? null} />
      </Section>
    </div>
  );
}
