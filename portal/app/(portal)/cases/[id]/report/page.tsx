import { redirect } from "next/navigation";

import { ApiError, getCaseReport } from "@/lib/api";
import { requireSession } from "@/lib/session";

import { ReportView } from "@/components/report-view";
import { ErrorState } from "@/components/ui";

type SP = Record<string, string | string[] | undefined>;

export default async function ReportPage({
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

  let report;
  try {
    report = await getCaseReport(token, id, tenantParam);
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    if (err instanceof ApiError && err.status === 404) {
      return <ErrorState title="No report" detail="This case has no report yet." />;
    }
    const detailMsg = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load report" detail={detailMsg} />;
  }

  // PDF download flows through the BFF proxy (the browser can't attach the httpOnly token).
  const pdfHref = `/api/cases/${id}/report-pdf${tenant ? `?tenant_id=${encodeURIComponent(tenant)}` : ""}`;
  return <ReportView report={report} pdfHref={pdfHref} />;
}
