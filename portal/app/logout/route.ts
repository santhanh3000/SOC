// Clears the session cookie and bounces to /login. Used both by the sign-out button and by pages
// that receive a 401 from the API (e.g. an expired/invalid token) — clearing the cookie here
// prevents a redirect loop with the auth middleware.

import { NextRequest, NextResponse } from "next/server";

import { SESSION_COOKIE } from "@/lib/session";

export async function GET(request: NextRequest) {
  // Pages bounce here on a 401 (expired/invalid session) — flag it so the login shows a clear
  // "session expired" notice rather than a silent redirect.
  const response = NextResponse.redirect(new URL("/login?expired=1", request.url));
  response.cookies.set({ name: SESSION_COOKIE, value: "", httpOnly: true, path: "/", maxAge: 0 });
  return response;
}
