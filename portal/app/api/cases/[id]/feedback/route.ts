// BFF: submit the IT team's verdict (true/false positive) for a case.

import { NextRequest, NextResponse } from "next/server";

import { submitFeedback } from "@/lib/api";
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
  const isTruePositive =
    typeof body.is_true_positive === "boolean" ? body.is_true_positive : null;
  const note = typeof body.note === "string" ? body.note : null;
  const upstream = await submitFeedback(token, id, isTruePositive, note, tenantId);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
