// BFF: pre-auth SSO discovery relay. Runs BEFORE sign-in, so there is no session token — it relays
// the email to the API's public /v1/auth/sso, which returns only whether the domain uses SSO and the
// provider type (never a tenant id). Used by the login page to show the right sign-in control.

import { NextRequest, NextResponse } from "next/server";

import { apiBaseUrl } from "@/lib/api";

const NONE = { sso_required: false, provider: "none" };

export async function GET(request: NextRequest) {
  const email = request.nextUrl.searchParams.get("email") ?? "";
  try {
    const url = new URL(apiBaseUrl() + "/v1/auth/sso");
    if (email) url.searchParams.set("email", email);
    const upstream = await fetch(url.toString(), { cache: "no-store" });
    const data = await upstream.json().catch(() => null);
    return NextResponse.json(data ?? NONE);
  } catch {
    // Discovery must never block the login page — degrade to "no SSO" on any error.
    return NextResponse.json(NONE);
  }
}
