// Auth gate: unauthenticated requests to protected pages are redirected to /login. This is
// convenience routing only — the API independently rejects any unauthenticated/out-of-scope call,
// so a present-but-invalid cookie still gets nothing (the page's API call 401s and bounces back).

import { NextRequest, NextResponse } from "next/server";

const SESSION_COOKIE = process.env.SESSION_COOKIE_NAME || "aisoc_session";

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // The sign-in BFF endpoints must stay reachable while unauthenticated (log in / set session).
  if (pathname.startsWith("/api/session") || pathname.startsWith("/api/auth/")) {
    return NextResponse.next();
  }

  const hasSession = Boolean(request.cookies.get(SESSION_COOKIE)?.value);

  if (pathname === "/login") {
    if (hasSession) {
      const url = request.nextUrl.clone();
      url.pathname = "/cases";
      url.search = "";
      return NextResponse.redirect(url);
    }
    return NextResponse.next();
  }

  if (!hasSession) {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    url.search = pathname && pathname !== "/" ? `?next=${encodeURIComponent(pathname)}` : "";
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  // Run on everything except Next internals and static assets.
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\\.(?:png|jpg|jpeg|svg|ico)$).*)"],
};
