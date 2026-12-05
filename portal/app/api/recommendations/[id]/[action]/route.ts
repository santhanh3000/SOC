// BFF: advance a recommendation's lifecycle (acknowledge/resolve). Relays to the API with the
// session token; the change is audited server-side. Read-only product otherwise — this is the one
// lifecycle mutation S3 grants the client, and it never executes anything.

import { NextRequest, NextResponse } from "next/server";

import { setRecommendationStatus } from "@/lib/api";
import { rejectCrossOrigin } from "@/lib/csrf";
import { getSessionToken } from "@/lib/session";

export async function POST(
  request: NextRequest,
  { params }: { params: Promise<{ id: string; action: string }> },
) {
  const csrf = rejectCrossOrigin(request);
  if (csrf) return csrf;
  const token = await getSessionToken();
  const { id, action } = await params;
  if (!token) {
    return NextResponse.json({ error: { message: "Not signed in." } }, { status: 401 });
  }
  if (action !== "acknowledge" && action !== "resolve") {
    return NextResponse.json({ error: { message: "Unknown action." } }, { status: 400 });
  }
  const body = await request.json().catch(() => ({}) as Record<string, unknown>);
  const tenantId = typeof body.tenant_id === "string" ? body.tenant_id : null;
  const upstream = await setRecommendationStatus(token, id, action, tenantId);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
