// BFF: operator creates a new tenant (onboarding step 1). Relays POST to the API with the session
// token; the API enforces operator-only, validates the slug, and audits the creation.

import { NextRequest, NextResponse } from "next/server";

import { createTenant } from "@/lib/api";
import { rejectCrossOrigin } from "@/lib/csrf";
import { getSessionToken } from "@/lib/session";

export async function POST(request: NextRequest) {
  const csrf = rejectCrossOrigin(request);
  if (csrf) return csrf;
  const token = await getSessionToken();
  if (!token) {
    return NextResponse.json({ error: { message: "Not signed in." } }, { status: 401 });
  }
  const body = await request.json().catch(() => ({}) as Record<string, unknown>);
  const tenantId = typeof body.tenant_id === "string" ? body.tenant_id : "";
  const name = typeof body.name === "string" ? body.name : "";
  const upstream = await createTenant(token, tenantId, name);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
