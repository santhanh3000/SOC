// BFF: read + update a tenant's outbound-email-alert config. The Next server relays to the API with
// the session token; the API enforces scope (client→own tenant only, operator→named) AND that the
// residency-sensitive fields (transport / external egress) are operator-only. This relay forwards
// only the recognised config fields (unknown keys are dropped) and never touches the DB directly —
// tenant isolation + audit live in the API (CLAUDE.md §7, §10).

import { NextRequest, NextResponse } from "next/server";

import { getEmailConfig, setEmailConfig } from "@/lib/api";
import { rejectCrossOrigin } from "@/lib/csrf";
import { getSessionToken } from "@/lib/session";
import type { EmailConfigUpdate } from "@/lib/types";

export async function GET(_request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const token = await getSessionToken();
  const { id } = await params;
  if (!token) {
    return NextResponse.json({ error: { message: "Not signed in." } }, { status: 401 });
  }
  try {
    const config = await getEmailConfig(token, id);
    return NextResponse.json(config);
  } catch (err) {
    const message = err instanceof Error ? err.message : "Could not load email config.";
    return NextResponse.json({ error: { message } }, { status: 502 });
  }
}

export async function PUT(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const csrf = rejectCrossOrigin(request);
  if (csrf) return csrf;
  const token = await getSessionToken();
  const { id } = await params;
  if (!token) {
    return NextResponse.json({ error: { message: "Not signed in." } }, { status: 401 });
  }
  const raw = (await request.json().catch(() => ({}))) as Record<string, unknown>;
  // Forward only recognised fields; the API decides which a client may actually change (it ignores
  // transport / allow_external_egress from a client). Unknown keys are dropped here.
  const body: EmailConfigUpdate = {};
  if ("service_desk_email" in raw) body.service_desk_email = raw.service_desk_email as string | null;
  if (typeof raw.service_desk_enabled === "boolean")
    body.service_desk_enabled = raw.service_desk_enabled;
  if (Array.isArray(raw.soc_staff_emails))
    body.soc_staff_emails = raw.soc_staff_emails.map((value) => String(value));
  if (typeof raw.staff_enabled === "boolean") body.staff_enabled = raw.staff_enabled;
  if (typeof raw.severity_threshold === "string") body.severity_threshold = raw.severity_threshold;
  if (typeof raw.max_emails_per_hour === "number") body.max_emails_per_hour = raw.max_emails_per_hour;
  if (typeof raw.digest_threshold === "number") body.digest_threshold = raw.digest_threshold;
  if (typeof raw.transport === "string") body.transport = raw.transport;
  if (typeof raw.allow_external_egress === "boolean")
    body.allow_external_egress = raw.allow_external_egress;

  const upstream = await setEmailConfig(token, id, body);
  const data = await upstream.json().catch(() => null);
  return NextResponse.json(data ?? {}, { status: upstream.status });
}
