// Client dashboard chrome — a calm, focused "window" onto THEIR tenant. Top bar, generous space,
// no operator controls, nothing cross-tenant. (Isolation is enforced by the API/RLS; this is the
// matching UX.)

import Link from "next/link";
import type { ReactNode } from "react";

import { BrandLockup } from "@/components/brand-mark";
import { NavLink } from "@/components/nav-link";
import { SignOutButton } from "@/components/sign-out-button";
import { Pill } from "@/components/ui";
import type { Principal } from "@/lib/jwt";

const CLIENT_NAV = [
  { href: "/overview", label: "Overview" },
  { href: "/cases", label: "Cases" },
  { href: "/assets", label: "Attack surface" },
  { href: "/posture", label: "Posture" },
  { href: "/sources", label: "Sources" },
  { href: "/response-settings", label: "Settings" },
];

export function ClientShell({
  principal,
  children,
}: {
  principal: Principal;
  children: ReactNode;
}) {
  const approver = principal.role === "client_approver";
  return (
    <div className="min-h-screen">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-accent focus:px-3 focus:py-1.5 focus:text-sm focus:font-medium focus:text-accent-ink"
      >
        Skip to main content
      </a>
      <header className="sticky top-0 z-40 border-b border-border bg-bg/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-3">
          <div className="flex items-center gap-8">
            <Link href="/overview" className="rounded-lg">
              <BrandLockup />
            </Link>
            <nav aria-label="Primary" className="hidden items-center gap-6 lg:flex">
              {CLIENT_NAV.map((n) => (
                <NavLink key={n.href} href={n.href} label={n.label} />
              ))}
            </nav>
          </div>
          <div className="flex items-center gap-2.5">
            <Pill tone="muted">
              <span aria-hidden className="text-ink-faint">
                ⬢
              </span>
              {principal.tenantId}
            </Pill>
            <Pill tone={approver ? "accent" : "muted"}>{approver ? "approver" : "client"}</Pill>
            <SignOutButton />
          </div>
        </div>
        {/* Mobile nav */}
        <nav
          aria-label="Primary"
          className="nav-scroll-fade flex items-center gap-5 overflow-x-auto border-t border-border px-5 py-2 lg:hidden"
        >
          {CLIENT_NAV.map((n) => (
            <NavLink key={n.href} href={n.href} label={n.label} />
          ))}
        </nav>
      </header>
      <main id="main" className="mx-auto max-w-6xl px-5 py-8">
        {children}
      </main>
    </div>
  );
}
