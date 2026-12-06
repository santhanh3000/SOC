"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { cn } from "@/components/ui";

/** A nav link that knows when it's active. `variant` styles it for the client topbar or operator rail. */
export function NavLink({
  href,
  label,
  icon,
  variant = "top",
}: {
  href: string;
  label: string;
  icon?: React.ReactNode;
  variant?: "top" | "rail";
}) {
  const pathname = usePathname() ?? ""; // null during some SSR/test renders — treat as "no match"
  const base = href.split("?")[0];
  const active = base === "/overview" ? pathname === base : pathname.startsWith(base);

  if (variant === "rail") {
    return (
      <Link
        href={href}
        aria-current={active ? "page" : undefined}
        className={cn(
          "group flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
          active
            ? "bg-accent/10 text-accent"
            : "text-ink-muted hover:bg-surface-2 hover:text-ink",
        )}
      >
        <span
          aria-hidden
          className={cn(
            "grid h-5 w-5 place-items-center text-[0.95rem] leading-none",
            active ? "text-accent" : "text-ink-faint group-hover:text-ink-muted",
          )}
        >
          {icon}
        </span>
        {label}
        {active ? <span aria-hidden className="ml-auto h-4 w-1 rounded-full bg-accent" /> : null}
      </Link>
    );
  }

  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={cn(
        "relative px-1 py-1.5 text-sm font-medium transition-colors",
        active ? "text-ink" : "text-ink-muted hover:text-ink",
      )}
    >
      {label}
      <span
        aria-hidden
        className={cn(
          "absolute inset-x-0 -bottom-px h-px rounded-full transition-all",
          active ? "bg-accent shadow-[0_0_8px_rgb(var(--accent)/0.7)]" : "bg-transparent",
        )}
      />
    </Link>
  );
}
