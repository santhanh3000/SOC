// BFF: switch AI-powered investigation on/off for a tenant. The Next server relays the PUT to the
// API with the session token; the API enforces scope (client→own tenant only, operator→named) and
// the residency safeguard. This relay forwards ONLY a boolean — it never passes a provider/model
// field even if one is present in the request body, so the client surface cannot choose, change, or
// reveal which provider runs (CLAUDE.md §7, §10).

import { NextRequest, NextResponse } from "next/server";

import { setAiMode } from "@/lib/api";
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
  const enabled = body.enabled === true; // explicit boolean only; any provider field is dropped here
  const upstream = await setAiMode(token, id, enabled);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
