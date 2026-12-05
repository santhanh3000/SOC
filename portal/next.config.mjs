import { fileURLToPath } from "node:url";
import { dirname } from "node:path";

const portalRoot = dirname(fileURLToPath(import.meta.url));

// A production build without the Supabase public values permanently bakes in demo-auth fallback —
// against a production API (demo login disabled) that is a dead login screen. Warn unmissably at
// build time (LAUNCH_REVIEW DEPLOY-06); failing the build outright stays opt-in via docs.
if (process.env.NODE_ENV === "production" && !process.env.NEXT_PUBLIC_SUPABASE_URL) {
  console.warn(
    "\n" +
      "============================================================================\n" +
      "  WARNING: building WITHOUT NEXT_PUBLIC_SUPABASE_URL — this portal build\n" +
      "  will fall back to DEMO auth. Fine for the offline click-tour image; a\n" +
      "  production portal MUST be built with the Supabase public values set.\n" +
      "============================================================================\n",
  );
}

// Browser-facing security response headers (OWLSOC_SECURITY_AUDIT HDR-PORTAL-01). These harden the
// authenticated console the client's security/IT staff load directly — clickjacking (X-Frame-Options
// / frame-ancestors), MIME sniffing (nosniff), referrer leakage, and TLS pinning (HSTS).
//
// Content-Security-Policy ships in REPORT-ONLY mode (GAP-HUNT P3): it cannot block or break rendering
// — it only surfaces violations — so it is safe to enable now and tune in staging before flipping to
// an enforcing `Content-Security-Policy`. ('unsafe-inline' for script/style reflects Next.js's inline
// bootstrap + Tailwind; an enforcing policy will move to per-request nonces. `connect-src` allows
// https so the browser Supabase Auth client can reach the project's URL.)
const CSP_REPORT_ONLY = [
  "default-src 'self'",
  "base-uri 'none'",
  "object-src 'none'",
  "frame-ancestors 'none'",
  "form-action 'self'",
  "img-src 'self' data:",
  "font-src 'self'",
  "style-src 'self' 'unsafe-inline'",
  "script-src 'self' 'unsafe-inline'",
  `connect-src 'self'${process.env.NEXT_PUBLIC_SUPABASE_URL ? " " + process.env.NEXT_PUBLIC_SUPABASE_URL : ""}`,
].join("; ");

const SECURITY_HEADERS = [
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "no-referrer" },
  { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains" },
  { key: "Content-Security-Policy-Report-Only", value: CSP_REPORT_ONLY },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), payment=()" },
];

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Pin the workspace root to the portal dir. A stray lockfile higher up the tree
  // (e.g. ~/package-lock.json) otherwise makes Next infer the wrong root and warn at boot.
  outputFileTracingRoot: portalRoot,
  // The portal is a pure consumer of the Phase 6 API; it has no DB and no server-side data model.
  // The API base URL is a SERVER-ONLY env var (never shipped to the browser): all API calls are
  // made server-side (Server Components / Route Handlers) with the session token attached there.
  env: {},
  async headers() {
    return [{ source: "/:path*", headers: SECURITY_HEADERS }];
  },
};

export default nextConfig;
