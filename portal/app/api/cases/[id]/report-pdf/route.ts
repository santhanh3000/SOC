// BFF proxy for report PDF download. The browser cannot attach the httpOnly token, so the Next
// server fetches the API's render endpoint with the session token and streams the PDF back. This
// keeps the token server-side and the API the only backend (CLAUDE.md §7, §10).

import { NextRequest, NextResponse } from "next/server";

import { fetchReportPdf } from "@/lib/api";
import { getSessionToken } from "@/lib/session";

export async function GET(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const token = await getSessionToken();
  const { id } = await params;
  if (!token) {
    return NextResponse.json(
      { error: { type: "unauthorized", message: "Not signed in." } },
      { status: 401 },
    );
  }
  const tenantId = request.nextUrl.searchParams.get("tenant_id");
  const upstream = await fetchReportPdf(token, id, tenantId);
  if (!upstream.ok) {
    return NextResponse.json(
      { error: { type: "upstream_error", message: "Report unavailable." } },
      { status: upstream.status },
    );
  }
  const body = await upstream.arrayBuffer();
  return new NextResponse(body, {
    status: 200,
    headers: {
      "Content-Type": "application/pdf",
      "Content-Disposition": `attachment; filename="case-${id}-report.pdf"`,
    },
  });
}
