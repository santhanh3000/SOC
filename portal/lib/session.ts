// Server-only session helpers. The API bearer token lives in an httpOnly cookie set by the BFF
// route handler (app/api/session) — it is never exposed to client JS or localStorage (CLAUDE.md
// §7). These helpers read that cookie and resolve the principal for server components.

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { type Principal, principalFromToken } from "@/lib/jwt";

export const SESSION_COOKIE = process.env.SESSION_COOKIE_NAME || "aisoc_session";

// Next 15 made `cookies()` async; these helpers are awaited by their server-component callers.
export async function getSessionToken(): Promise<string | undefined> {
  return (await cookies()).get(SESSION_COOKIE)?.value;
}

export async function getPrincipal(): Promise<Principal | null> {
  return principalFromToken(await getSessionToken());
}

export interface Session {
  token: string;
  principal: Principal;
}

/** Resolve the session or redirect to login. Use at the top of every protected server component. */
export async function requireSession(): Promise<Session> {
  const token = await getSessionToken();
  const principal = principalFromToken(token);
  if (!token || !principal) {
    redirect("/login");
  }
  return { token, principal };
}
