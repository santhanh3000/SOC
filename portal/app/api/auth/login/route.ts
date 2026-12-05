// BFF demo-login: proxies email+password(+MFA code) to the API's fenced /v1/auth/demo-login, and on
// success stores the returned session token in the httpOnly cookie. DEMO ONLY — production sign-in
// goes through Supabase in the browser (then posts the access token to /api/session). This route
// exists so the offline click-tour has a real login form when no Supabase project is reachable.

import { NextRequest, NextResponse } from "next/server";

import { apiBaseUrl } from "@/lib/api";
import { SESSION_COOKIE } from "@/lib/session";

export async function POST(request: NextRequest) {
  const origin = request.headers.get("origin");
  const host = request.headers.get("host");
  if (origin && host && new URL(origin).host !== host) {
    return NextResponse.json(
      { error: { message: "Cross-origin requests are not allowed." } },
      { status: 403 },
    );
  }

  const body = await request.json().catch(() => ({}) as Record<string, unknown>);
  const email = typeof body.email === "string" ? body.email : "";
  const password = typeof body.password === "string" ? body.password : "";
  const code = typeof body.code === "string" ? body.code : undefined;

  const upstream = await fetch(`${apiBaseUrl()}/v1/auth/demo-login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password, code }),
    cache: "no-store",
  });
  const data = await upstream.json().catch(() => null);

  if (!upstream.ok) {
    const message = data?.detail ?? data?.error?.message ?? "Sign-in failed.";
    return NextResponse.json({ error: { message } }, { status: upstream.status });
  }

  // MFA challenge: the API asks for a code before issuing a token.
  if (data?.mfa_required && !data?.access_token) {
    return NextResponse.json({ mfa_required: true });
  }

  const token: string | undefined = data?.access_token;
  if (!token) {
    return NextResponse.json({ error: { message: "Sign-in failed." } }, { status: 400 });
  }

  // Decode exp to bound the cookie lifetime (no signature trust — the API verifies).
  const claims = JSON.parse(Buffer.from(token.split(".")[1], "base64").toString("utf8"));
  const maxAge = claims.exp ? Math.max(0, claims.exp - Math.floor(Date.now() / 1000)) : undefined;

  const response = NextResponse.json({ ok: true });
  response.cookies.set({
    name: SESSION_COOKIE,
    value: token,
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV !== "development",
    path: "/",
    maxAge,
  });
  return response;
}
