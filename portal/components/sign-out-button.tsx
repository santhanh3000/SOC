"use client";

// Clears the httpOnly session cookie via the BFF (and the Supabase session if one exists), then
// returns to the login screen.

import { useState } from "react";

import { isSupabaseConfigured } from "@/lib/auth-config";

export function SignOutButton() {
  const [busy, setBusy] = useState(false);
  return (
    <button
      type="button"
      disabled={busy}
      onClick={async () => {
        setBusy(true);
        await fetch("/api/session", { method: "DELETE" });
        if (isSupabaseConfigured()) {
          try {
            const { getSupabaseBrowserClient } = await import("@/lib/supabase-browser");
            await getSupabaseBrowserClient().auth.signOut();
          } catch {
            // best-effort; the httpOnly session is already cleared above
          }
        }
        window.location.href = "/login";
      }}
      className="rounded-md border border-border px-2.5 py-1 text-sm text-ink-muted hover:bg-surface-2 disabled:opacity-50"
    >
      {busy ? "Signing out…" : "Sign out"}
    </button>
  );
}
