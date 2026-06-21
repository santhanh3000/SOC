"use client";

// Error boundary for the whole authenticated portal segment (DEOWL_REVIEW DS-04). Any error thrown
// while rendering a page (e.g. an unexpected API shape that a component re-throws) is caught here and
// shown as a styled, reassuring fallback with a retry — never Next's default unstyled error screen,
// and never the raw error text (which could carry internal detail) to the user.

import { PRODUCT_NAME } from "@/lib/brand";

import { Button } from "@/components/ui";

export default function PortalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center px-4">
      <div className="max-w-md rounded-xl border border-danger/40 bg-danger/10 px-6 py-6 text-center">
        <p className="flex items-center justify-center gap-2 font-semibold text-danger">
          <span aria-hidden>⚠</span> Something went wrong
        </p>
        <p className="mt-1.5 text-sm text-ink-muted">
          This view hit an unexpected error. Your data is safe — please try again, and if it keeps
          happening, contact your {PRODUCT_NAME} operator.
        </p>
        {error?.digest ? (
          // The digest is Next's opaque incident id (no error content) — shown so a user can
          // reference it to support, who can match it in the server logs (DASH-06).
          <p className="mt-2 font-mono text-xs text-ink-faint">incident {error.digest}</p>
        ) : null}
        <div className="mt-4 flex justify-center">
          <Button variant="primary" onClick={reset}>
            Try again
          </Button>
        </div>
      </div>
    </div>
  );
}
