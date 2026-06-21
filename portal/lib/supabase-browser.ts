"use client";

// Supabase browser client for the PRODUCTION login (email + password + TOTP MFA). We do not persist
// the Supabase session in localStorage — after a successful sign-in the access token is handed to
// the BFF, which stores it in an httpOnly cookie (the session the rest of the app uses). This keeps
// the bearer token out of client-readable storage (CLAUDE.md §7 / §10).

import { createClient, type SupabaseClient } from "@supabase/supabase-js";

import { SUPABASE_ANON_KEY, SUPABASE_URL, isSupabaseConfigured } from "@/lib/auth-config";

let client: SupabaseClient | null = null;

export function getSupabaseBrowserClient(): SupabaseClient {
  if (!isSupabaseConfigured()) {
    throw new Error("Supabase is not configured (NEXT_PUBLIC_SUPABASE_URL/ANON_KEY).");
  }
  if (client === null) {
    client = createClient(SUPABASE_URL, SUPABASE_ANON_KEY, {
      auth: {
        persistSession: false, // the httpOnly BFF cookie is the session of record, not localStorage
        autoRefreshToken: true,
        detectSessionInUrl: false,
      },
    });
  }
  return client;
}
