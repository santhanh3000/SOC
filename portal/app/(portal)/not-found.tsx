// Branded 404 for the authenticated portal segment (LAUNCH_REVIEW DASH-05) — a bad URL or a
// missing record lands on a calm, styled page instead of Next's default unbranded screen.

import Link from "next/link";

export default function PortalNotFound() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center px-4 text-center">
      <p className="font-display text-5xl font-semibold text-ink-faint">404</p>
      <p className="mt-2 text-sm text-ink-muted">
        That page or record doesn&apos;t exist — it may have been removed, or the link is stale.
      </p>
      <Link
        href="/overview"
        className="mt-5 rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-accent-ink shadow-glow hover:bg-accent-strong"
      >
        Back to overview
      </Link>
    </div>
  );
}
