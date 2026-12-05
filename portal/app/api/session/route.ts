// BFF session endpoint: stores the API bearer token in an httpOnly cookie (never in client JS).
// POST { token }  -> validate it is a well-formed principal token, set the cookie, 200.
// DELETE          -> clear the cookie (sign out).
//
// NOTE (API gap): Phase 6 has no login/token-issuing endpoint, so the portal accepts a token
// minted out-of-band (Supabase, or `python -m api.token` in dev). See README "API gaps".

import { NextRequest, NextResponse } from "next/server";

import { decodeClaims, principalFromToken } from "@/lib/jwt";
import { SESSION_COOKIE } from "@/lib/session";

export async function POST(request: NextRequest) {
  const origin = request.headers.get("origin");
  const host = request.headers.get("host");
  if (origin && host && new URL(origin).host !== host) {
    return NextResponse.json(
      { error: { type: "csrf_rejected", message: "Cross-origin requests are not allowed." } },
      { status: 403 },
    );
  }

  let token: unknown;
  try {
    ({ token } = await request.json());
  } catch {
    token = undefined;
  }
  if (typeof token !== "string" || !principalFromToken(token)) {
    return NextResponse.json(
      { error: { type: "invalid_token", message: "Provide a valid API token." } },
      { status: 400 },
    );
  }

  const claims = decodeClaims(token) ?? {};
  const exp = typeof claims.exp === "number" ? claims.exp : null;
  const maxAge = exp ? Math.max(0, exp - Math.floor(Date.now() / 1000)) : undefined;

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

export async function DELETE() {
  const response = NextResponse.json({ ok: true });
  response.cookies.set({ name: SESSION_COOKIE, value: "", httpOnly: true, path: "/", maxAge: 0 });
  return response;
}
