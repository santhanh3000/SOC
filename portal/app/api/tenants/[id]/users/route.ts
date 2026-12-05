// BFF: operator provisions a client user within a tenant (onboarding step 4). Relays POST to the
// API with the session token; the API enforces operator-only, validates the role (client /
// client_approver — operators are internal), and audits it.

import { NextRequest, NextResponse } from "next/server";

import { provisionTenantUser } from "@/lib/api";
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
  const email = typeof body.email === "string" ? body.email : "";
  const role = typeof body.role === "string" ? body.role : "";
  const upstream = await provisionTenantUser(token, id, email, role);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
