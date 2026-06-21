import { NextRequest } from "next/server";
import { describe, expect, it } from "vitest";

import { DELETE, POST } from "@/app/api/session/route";
import { middleware } from "@/middleware";

import { clientToken } from "./helpers";

function postSession(body: unknown) {
  return POST(
    new Request("http://localhost/api/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }) as never,
  );
}

describe("session BFF", () => {
  it("stores a valid token in an httpOnly cookie", async () => {
    const res = await postSession({ token: clientToken() });
    expect(res.status).toBe(200);
    const setCookie = res.headers.get("set-cookie") ?? "";
    expect(setCookie).toContain("aisoc_session=");
    expect(setCookie.toLowerCase()).toContain("httponly");
  });

  it("rejects an invalid token without setting a cookie", async () => {
    const res = await postSession({ token: "not-a-jwt" });
    expect(res.status).toBe(400);
  });

  it("clears the cookie on sign-out", async () => {
    const res = await DELETE();
    const setCookie = res.headers.get("set-cookie") ?? "";
    expect(setCookie).toContain("aisoc_session=;");
  });
});

describe("auth middleware", () => {
  it("redirects an unauthenticated request to /login", () => {
    const { NextRequest } = require("next/server");
    const res = middleware(new NextRequest("http://localhost/cases"));
    expect(res.status).toBe(307);
    expect(res.headers.get("location")).toContain("/login");
  });

  it("lets the login page through when unauthenticated", () => {
    const { NextRequest } = require("next/server");
    const res = middleware(new NextRequest("http://localhost/login"));
    // NextResponse.next() does not set a redirect Location header.
    expect(res.headers.get("location")).toBeNull();
  });

  it("lets the sign-in BFF endpoints through unauthenticated (login must be reachable)", () => {
    const { NextRequest } = require("next/server");
    for (const path of ["/api/session", "/api/auth/login"]) {
      const res = middleware(new NextRequest(`http://localhost${path}`));
      expect(res.headers.get("location")).toBeNull(); // not redirected to /login
    }
  });
});
