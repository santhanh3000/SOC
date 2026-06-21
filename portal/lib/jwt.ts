// Pure JWT claim decoding for UI hints ONLY — this is NOT verification.
// The Phase 6 API is the sole authority: it cryptographically verifies every token and enforces
// scope. The portal merely reads the (unverified) claims to decide which chrome to render; a
// forged token gets nothing because every data call is checked server-side by the API.

import type { Role } from "@/lib/types";

export interface Principal {
  subject: string;
  role: Role;
  tenantId: string | null;
}

export function decodeClaims(token: string): Record<string, unknown> | null {
  const parts = token.split(".");
  if (parts.length < 2) return null;
  try {
    const payload = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const json = Buffer.from(payload, "base64").toString("utf8");
    const parsed = JSON.parse(json);
    return typeof parsed === "object" && parsed !== null ? parsed : null;
  } catch {
    return null;
  }
}

export function principalFromToken(token: string | undefined | null): Principal | null {
  if (!token) return null;
  const claims = decodeClaims(token);
  if (!claims) return null;

  const role = claims.role;
  if (role !== "operator" && role !== "client" && role !== "client_approver") return null;
  const tenantScoped = role === "client" || role === "client_approver";

  const exp = typeof claims.exp === "number" ? claims.exp : null;
  if (exp !== null && exp * 1000 <= Date.now()) return null; // expired

  const tenantId = typeof claims.tenant_id === "string" ? claims.tenant_id : null;
  if (tenantScoped && !tenantId) return null; // client roles must be tenant-scoped

  return {
    subject: typeof claims.sub === "string" ? claims.sub : "",
    role,
    tenantId: tenantScoped ? tenantId : null,
  };
}
