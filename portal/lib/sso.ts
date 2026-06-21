// Enterprise SSO helpers for the login page (DEOWL_REVIEW §4). OwlSOC wraps Supabase Auth's
// SSO/OIDC/SAML — these are thin helpers around it, not custom auth. The pre-auth discovery call
// tells the login page which sign-in control to show; the provider mapping turns OwlSOC's provider
// id into the Supabase OAuth provider (Entra ID = "azure"); SAML/OIDC uses signInWithSSO(domain).

export type SsoProvider = "none" | "entra" | "google" | "saml_oidc";

export interface SsoDiscovery {
  sso_required: boolean;
  provider: SsoProvider;
}

export const SSO_LABEL: Record<Exclude<SsoProvider, "none">, string> = {
  entra: "Microsoft Entra ID",
  google: "Google Workspace",
  saml_oidc: "your organisation's SSO",
};

// OwlSOC provider -> Supabase OAuth provider. Entra ID federates via Supabase's "azure" provider.
// SAML/OIDC enterprise connections use signInWithSSO({ domain }) instead of an OAuth provider.
export const SUPABASE_OAUTH: Partial<Record<SsoProvider, "azure" | "google">> = {
  entra: "azure",
  google: "google",
};

const NONE: SsoDiscovery = { sso_required: false, provider: "none" };

/** Pre-auth: ask the API (via the BFF) whether this email's domain signs in via SSO. Never throws. */
export async function lookupSso(email: string): Promise<SsoDiscovery> {
  if (!email.includes("@")) return NONE;
  try {
    const res = await fetch(`/api/auth/sso?email=${encodeURIComponent(email.trim())}`, {
      cache: "no-store",
    });
    if (!res.ok) return NONE;
    const data = await res.json().catch(() => null);
    const provider = (data?.provider ?? "none") as SsoProvider;
    return { sso_required: Boolean(data?.sso_required), provider };
  } catch {
    return NONE;
  }
}
