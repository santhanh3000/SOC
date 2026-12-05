// BFF: reject a containment action (relays to the API with the server-held token).

import { NextRequest, NextResponse } from "next/server";

import { rejectAction } from "@/lib/api";
import { rejectCrossOrigin } from "@/lib/csrf";
import { getSessionToken } from "@/lib/session";

export async function POST(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const csrf = rejectCrossOrigin(request);
  if (csrf) return csrf;
  const token = await getSessionToken();
  const { id } = await params;
  if (!token) {
    return NextResponse.json({ error: { message: "Not signed in." } }, { status: 401 });
  }
  const body = await request.json().catch(() => ({}) as Record<string, unknown>);
  const tenantId = typeof body.tenant_id === "string" ? body.tenant_id : null;
  const reason = typeof body.reason === "string" ? body.reason : null;
  const upstream = await rejectAction(token, id, reason, tenantId);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
