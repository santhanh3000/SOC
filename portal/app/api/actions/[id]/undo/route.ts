// BFF: undo a completed containment action. Relays to the API (the gate re-checks the role); the
// undo is itself audited server-side. Reversible-first response means most actions can be reversed.

import { NextRequest, NextResponse } from "next/server";

import { undoActionApi } from "@/lib/api";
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
  const upstream = await undoActionApi(token, id, tenantId);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
