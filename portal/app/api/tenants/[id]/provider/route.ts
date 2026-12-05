// BFF: operator changes a tenant's judgement provider (the Axis-2 toggle). The Next server relays
// the PUT to the API with the session token; the API enforces operator-only + audits the change.

import { NextRequest, NextResponse } from "next/server";

import { setTenantProvider } from "@/lib/api";
import { rejectCrossOrigin } from "@/lib/csrf";
import { getSessionToken } from "@/lib/session";

export async function PUT(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const csrf = rejectCrossOrigin(request);
  if (csrf) return csrf;
  const token = await getSessionToken();
  const { id } = await params;
  if (!token) {
    return NextResponse.json({ error: { message: "Not signed in." } }, { status: 401 });
  }
  const body = await request.json().catch(() => ({}) as Record<string, unknown>);
  const provider = typeof body.provider === "string" ? body.provider : "";
  const upstream = await setTenantProvider(token, id, provider);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
