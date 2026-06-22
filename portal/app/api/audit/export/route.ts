// BFF proxy for the audit-log export. The browser can't attach the httpOnly session token, so the
// Next server fetches the API's export endpoint with the token and streams the file back. The API is
// the sole authority for tenant scope (resolve_tenant + RLS) and role (operator/approver) — this
// relay only forwards the format/date-range, and passes tenant_id ONLY for operators (a client is
// pinned to its own tenant by the API regardless). The token never reaches the browser.

import { NextRequest, NextResponse } from "next/server";

import { fetchAuditExport } from "@/lib/api";
import { getPrincipal, getSessionToken } from "@/lib/session";

export async function GET(request: NextRequest) {
  const token = await getSessionToken();
  const principal = await getPrincipal();
  if (!token || !principal) {
    return NextResponse.json(
      { error: { type: "unauthorized", message: "Not signed in." } },
      { status: 401 },
    );
  }
  const sp = request.nextUrl.searchParams;
  const format = sp.get("format") === "json" ? "json" : "csv";
  const start = sp.get("start");
  const end = sp.get("end");
  // Only an operator may name a tenant; a client's tenant is fixed by the API from its token.
  const tenantId = principal.role === "operator" ? sp.get("tenant") : null;

  const upstream = await fetchAuditExport(token, { format, start, end }, tenantId);
  if (!upstream.ok || !upstream.body) {
    return NextResponse.json(
      { error: { type: "upstream_error", message: "Audit export unavailable." } },
      { status: upstream.status || 502 },
    );
  }
  // Pass the stream straight through (no buffering) so a large export never loads into BFF memory.
  return new NextResponse(upstream.body, {
    status: 200,
    headers: {
      "Content-Type": upstream.headers.get("content-type") ?? "application/octet-stream",
      "Content-Disposition":
        upstream.headers.get("content-disposition") ?? `attachment; filename="audit.${format}"`,
      "Cache-Control": "no-store",
    },
  });
}
