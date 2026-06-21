// How the portal authenticates, decided by configuration.
//
// PRODUCTION: Supabase Auth (email + password + TOTP MFA). Set NEXT_PUBLIC_SUPABASE_URL +
// NEXT_PUBLIC_SUPABASE_ANON_KEY (browser-safe public values). No custom auth is written — the
// portal uses @supabase/supabase-js for sign-in/MFA/reset/refresh.
//
// DEMO (offline click-tour): when Supabase is not configured, the same email+password+MFA form
// authenticates against the API's fenced /v1/auth/demo-login (seeded accounts, simulated MFA). This
// is NOT production auth and is gated by AUTH_DEMO_MODE on the API side.

export const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "";
export const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "";

export function isSupabaseConfigured(): boolean {
  return Boolean(SUPABASE_URL && SUPABASE_ANON_KEY);
}

export type AuthMode = "supabase" | "demo";

export function authMode(): AuthMode {
  return isSupabaseConfigured() ? "supabase" : "demo";
}
