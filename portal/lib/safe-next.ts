// Post-login redirect-target validation. The `next` query parameter must only ever point to a
// SAME-ORIGIN, in-app relative path; a value pointing to another origin (absolute, protocol-relative,
// or backslash-folded) is an open-redirect → post-auth phishing vector, so it falls back to the
// default (GAP-HUNT OPEN-REDIRECT-01).

const FALLBACK = "/cases";

export function safeNext(value: string | null): string {
  if (!value || !value.startsWith("/") || value.startsWith("//")) return FALLBACK;
  try {
    // Resolve against a fixed dummy origin: a genuine in-app path stays on it; anything that escapes
    // to another origin fails the check. The URL parser also folds the backslash and percent-encoding
    // tricks that hand-rolled string checks miss.
    const url = new URL(value, "https://owlsoc.invalid");
    if (url.origin !== "https://owlsoc.invalid") return FALLBACK;
    return url.pathname + url.search + url.hash;
  } catch {
    return FALLBACK;
  }
}
