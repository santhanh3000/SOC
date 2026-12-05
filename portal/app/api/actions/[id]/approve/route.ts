// BFF: approve a containment action. The browser cannot hold the httpOnly token, so the Next
// server relays the call to the API (the real authority — the gate re-checks human approval).

import { NextRequest, NextResponse } from "next/server";

import { approveAction } from "@/lib/api";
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
  const upstream = await approveAction(token, id, Boolean(body.confirm), tenantId);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
