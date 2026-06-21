import { describe, expect, it } from "vitest";

import { principalFromToken } from "@/lib/jwt";

import { makeToken } from "./helpers";

describe("principalFromToken", () => {
  it("resolves a client principal scoped to its tenant", () => {
    const p = principalFromToken(makeToken({ sub: "alice", role: "client", tenant_id: "tenant-a" }));
    expect(p).toEqual({ subject: "alice", role: "client", tenantId: "tenant-a" });
  });

  it("ignores any tenant on an operator token (cross-tenant)", () => {
    const p = principalFromToken(makeToken({ sub: "ops", role: "operator", tenant_id: "tenant-a" }));
    expect(p).toEqual({ subject: "ops", role: "operator", tenantId: null });
  });

  it("resolves a client_approver scoped to its tenant (PRELAUNCH AUTHZ-01)", () => {
    // Regression for AUTHZ-01: the portal previously rejected client_approver, locking the role
    // out of the entire UI. It must resolve like a tenant-scoped client (the API enforces the
    // extra approve/reject capability independently).
    const p = principalFromToken(
      makeToken({ sub: "appr", role: "client_approver", tenant_id: "tenant-a" }),
    );
    expect(p).toEqual({ subject: "appr", role: "client_approver", tenantId: "tenant-a" });
  });

  it("rejects a client_approver token without a tenant", () => {
    expect(principalFromToken(makeToken({ sub: "x", role: "client_approver" }))).toBeNull();
  });

  it("rejects a client token without a tenant", () => {
    expect(principalFromToken(makeToken({ sub: "x", role: "client" }))).toBeNull();
  });

  it("rejects an unknown role", () => {
    expect(principalFromToken(makeToken({ sub: "x", role: "admin" }))).toBeNull();
  });

  it("rejects an expired token", () => {
    const expired = makeToken({ sub: "x", role: "operator", exp: Math.floor(Date.now() / 1000) - 5 });
    expect(principalFromToken(expired)).toBeNull();
  });

  it("returns null for missing or garbage tokens", () => {
    expect(principalFromToken(undefined)).toBeNull();
    expect(principalFromToken("")).toBeNull();
    expect(principalFromToken("not-a-jwt")).toBeNull();
  });
});
