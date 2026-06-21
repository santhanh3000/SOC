// Branded root 404 (LAUNCH_REVIEW DASH-05). Unmatched URLs land here (a segment-level
// not-found.tsx only catches notFound() calls, not unknown routes), so a stale or mistyped link
// gets the calm OwlSOC page, never Next's default unbranded screen.

import Link from "next/link";

import { PRODUCT_NAME } from "@/lib/brand";

export default function RootNotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center px-4 text-center">
      <p className="font-display text-5xl font-semibold text-ink-faint">404</p>
      <p className="mt-2 text-sm text-ink-muted">
        That page doesn&apos;t exist — it may have been removed, or the link is stale.
      </p>
      <Link
        href="/overview"
        className="mt-5 rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-accent-ink shadow-glow hover:bg-accent-strong"
      >
        Back to {PRODUCT_NAME}
      </Link>
    </div>
  );
}
