// BFF: operator stores a tenant's connector credentials (onboarding step 2). The secret values are
// forwarded ONCE to the API, which encrypts them at rest; the response is masked metadata only
// (field NAMES + a fingerprint, never the values). Nothing here logs or echoes a secret — the BFF
// returns exactly the API's masked view (CLAUDE.md §7, A4).

import { NextRequest, NextResponse } from "next/server";

import { setConnectorCredentials } from "@/lib/api";
import { rejectCrossOrigin } from "@/lib/csrf";
import { getSessionToken } from "@/lib/session";

export async function PUT(
  request: NextRequest,
  { params }: { params: Promise<{ id: string; source: string }> },
) {
  const csrf = rejectCrossOrigin(request);
  if (csrf) return csrf;
  const token = await getSessionToken();
  const { id, source } = await params;
  if (!token) {
    return NextResponse.json({ error: { message: "Not signed in." } }, { status: 401 });
  }
  const body = await request.json().catch(() => ({}) as Record<string, unknown>);
  const residency = typeof body.residency === "string" ? body.residency : "unspecified";
  const raw = (body.credentials ?? {}) as Record<string, unknown>;
  // Only forward string field values; never coerce or persist anything else.
  const credentials: Record<string, string> = {};
  for (const [k, v] of Object.entries(raw)) {
    if (typeof v === "string" && v.length > 0) credentials[k] = v;
  }
  const upstream = await setConnectorCredentials(token, id, source, residency, credentials);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
