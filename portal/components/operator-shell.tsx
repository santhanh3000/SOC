// Operator control plane — OwlSOC's cross-tenant console. A dense left rail (a different job, a
// different layout from the client window), with the active-tenant context in the top bar when
// drilled into a client. Tenant-scoped views carry the ?tenant= param; Fleet + Tenants do not.

import Link from "next/link";
import type { ReactNode } from "react";

import { BrandLockup } from "@/components/brand-mark";
import { IconCases, IconExchange, IconGrid, IconHalf, IconHexagon, IconSquareStack, IconTarget, IconTriangle } from "@/components/nav-icons";
import { NavLink } from "@/components/nav-link";
import { SignOutButton } from "@/components/sign-out-button";
import { Pill } from "@/components/ui";
import type { Principal } from "@/lib/jwt";

function withTenant(href: string, tenant: string | null | undefined): string {
  return tenant ? `${href}?tenant=${encodeURIComponent(tenant)}` : href;
}

const SCOPED = [
  { href: "/cases", label: "Cases", icon: <IconCases /> },
  { href: "/assets", label: "Attack surface", icon: <IconTarget /> },
  { href: "/posture", label: "Posture", icon: <IconTriangle /> },
  { href: "/sources", label: "Sources", icon: <IconExchange /> },
  { href: "/response-settings", label: "Response", icon: <IconHalf /> },
];

export function OperatorShell({
  principal,
  tenant,
  children,
}: {
  principal: Principal;
  tenant?: string | null;
  children: ReactNode;
}) {
  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[252px_1fr]">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-accent focus:px-3 focus:py-1.5 focus:text-sm focus:font-medium focus:text-accent-ink"
      >
        Skip to main content
      </a>

      {/* Left rail (desktop) */}
      <aside className="sticky top-0 hidden h-screen flex-col border-r border-border bg-surface/50 lg:flex">
        <div className="border-b border-border px-5 py-4">
          <Link href="/overview">
            <BrandLockup subtitle="Control plane" />
          </Link>
        </div>
        <nav aria-label="Primary" className="flex-1 space-y-1 overflow-y-auto p-3">
          <NavLink href="/overview" label="Fleet" icon={<IconGrid />} variant="rail" />
          <p className="px-3 pb-1 pt-4 text-[0.62rem] font-semibold uppercase tracking-[0.16em] text-ink-faint">
            {tenant ? `Tenant · ${tenant}` : "Pick a tenant"}
          </p>
          {SCOPED.map((n) => (
            <NavLink
              key={n.href}
              href={withTenant(n.href, tenant)}
              label={n.label}
              icon={n.icon}
              variant="rail"
            />
          ))}
          <p className="px-3 pb-1 pt-4 text-[0.62rem] font-semibold uppercase tracking-[0.16em] text-ink-faint">
            Service
          </p>
          <NavLink href="/tenants" label="Tenants & onboarding" icon={<IconHexagon />} variant="rail" />
          <NavLink href="/audit" label="Audit log" icon={<IconSquareStack />} variant="rail" />
        </nav>
        <div className="flex items-center gap-2 border-t border-border px-4 py-3">
          <Pill tone="accent">operator</Pill>
          <span className="text-xs text-ink-faint">cross-tenant</span>
        </div>
      </aside>

      {/* Content column */}
      <div className="flex min-h-screen flex-col">
        <header className="sticky top-0 z-40 flex items-center justify-between gap-4 border-b border-border bg-bg/80 px-6 py-3 backdrop-blur-xl">
          <div className="flex items-center gap-3">
            <Link href="/overview" className="lg:hidden">
              <BrandLockup />
            </Link>
            <div className="hidden items-center gap-2 text-sm lg:flex">
              <span className="text-ink-faint">Context</span>
              <span aria-hidden className="text-ink-faint">
                ›
              </span>
              {tenant ? (
                <Pill tone="accent">
                  <span aria-hidden>⬢</span>
                  {tenant}
                </Pill>
              ) : (
                <span className="text-ink-muted">All clients</span>
              )}
            </div>
          </div>
          <div className="flex items-center gap-3">
            <SignOutButton />
          </div>
        </header>
        {/* Mobile rail */}
        <nav
          aria-label="Primary"
          className="nav-scroll-fade flex items-center gap-4 overflow-x-auto border-b border-border px-6 py-2 text-sm lg:hidden"
        >
          <NavLink href="/overview" label="Fleet" />
          {SCOPED.map((n) => (
            <NavLink key={n.href} href={withTenant(n.href, tenant)} label={n.label} />
          ))}
          <NavLink href="/tenants" label="Tenants" />
        </nav>
        <main id="main" className="flex-1 px-6 py-7">
          {children}
        </main>
      </div>
    </div>
  );
}
