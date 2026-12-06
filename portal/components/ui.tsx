// Night Watch design system — primitives shared across every screen. Pure render, server-safe
// (no "use client"), so both server components and client components can compose them. Severity/
// status semantics live in badges.tsx; these are the structural + interactive building blocks.

import type { ElementType, ReactNode } from "react";

export function cn(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(" ");
}

/** The base surface every panel/row is built on — hairline border, faint top-sheen, deep ink fill. */
export function Card({
  children,
  className,
  interactive,
}: {
  children: ReactNode;
  className?: string;
  interactive?: boolean;
}) {
  return (
    <div
      className={cn(
        "rounded-2xl border border-border bg-surface panel-sheen",
        interactive &&
          "transition-colors duration-200 hover:border-border-strong hover:bg-surface-2",
        className,
      )}
    >
      {children}
    </div>
  );
}

/** Small uppercase eyebrow label with an accent tick — the system's section voice. */
export function Eyebrow({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-2 font-display text-[0.7rem] font-semibold uppercase tracking-[0.14em] text-ink-faint",
        className,
      )}
    >
      <span aria-hidden className="h-1 w-1 rounded-full bg-accent" />
      {children}
    </span>
  );
}

/** A titled panel: eyebrow header (optional actions) over a padded body. */
export function Section({
  title,
  subtitle,
  actions,
  children,
  className,
  bodyClassName,
}: {
  title: string;
  subtitle?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
  bodyClassName?: string;
}) {
  return (
    <Card className={className}>
      <header className="flex items-start justify-between gap-3 border-b border-border px-5 py-4">
        <div className="min-w-0">
          <Eyebrow>{title}</Eyebrow>
          {subtitle ? <p className="mt-1 text-sm text-ink-muted">{subtitle}</p> : null}
        </div>
        {actions ? <div className="shrink-0">{actions}</div> : null}
      </header>
      <div className={cn("px-5 py-4", bodyClassName)}>{children}</div>
    </Card>
  );
}

/** A big KPI: number + label, optional hint and tone, optional click-through. */
export function Stat({
  label,
  value,
  hint,
  tone = "default",
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  tone?: "default" | "accent" | "critical" | "high" | "ok";
}) {
  const toneClass = {
    default: "text-ink",
    accent: "text-accent",
    critical: "text-sev-critical",
    high: "text-sev-high",
    ok: "text-ok",
  }[tone];
  return (
    <div className="flex flex-col gap-1">
      <span className="text-[0.7rem] font-semibold uppercase tracking-[0.12em] text-ink-faint">
        {label}
      </span>
      <span className={cn("font-display text-3xl font-bold tabular-nums leading-none", toneClass)}>
        {value}
      </span>
      {hint ? <span className="text-xs text-ink-muted">{hint}</span> : null}
    </div>
  );
}

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";

export function Button({
  children,
  variant = "secondary",
  size = "md",
  className,
  type = "button",
  ...rest
}: {
  children: ReactNode;
  variant?: ButtonVariant;
  size?: "sm" | "md";
} & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  const base =
    "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-all duration-150 disabled:cursor-not-allowed disabled:opacity-50";
  const sizing = size === "sm" ? "px-2.5 py-1 text-xs" : "px-3.5 py-2 text-sm";
  const variants: Record<ButtonVariant, string> = {
    primary:
      "bg-accent text-accent-ink font-semibold shadow-glow hover:bg-accent-strong hover:-translate-y-px active:translate-y-0",
    secondary:
      "border border-border-strong bg-surface-2 text-ink hover:border-accent/50 hover:bg-surface-3",
    ghost: "text-ink-muted hover:bg-surface-2 hover:text-ink",
    danger: "border border-danger/40 bg-danger/10 text-danger hover:bg-danger/20",
  };
  return (
    <button type={type} className={cn(base, sizing, variants[variant], className)} {...rest}>
      {children}
    </button>
  );
}

/** Link styled as a button (server-safe). */
export function ButtonLink({
  children,
  href,
  variant = "secondary",
  className,
}: {
  children: ReactNode;
  href: string;
  variant?: ButtonVariant;
  className?: string;
}) {
  const variants: Record<ButtonVariant, string> = {
    primary: "bg-accent text-accent-ink font-semibold shadow-glow hover:bg-accent-strong",
    secondary:
      "border border-border-strong bg-surface-2 text-ink hover:border-accent/50 hover:bg-surface-3",
    ghost: "text-ink-muted hover:bg-surface-2 hover:text-ink",
    danger: "border border-danger/40 bg-danger/10 text-danger hover:bg-danger/20",
  };
  return (
    <a
      href={href}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-all duration-150",
        variants[variant],
        className,
      )}
    >
      {children}
    </a>
  );
}

export function EmptyState({ message, icon }: { message: string; icon?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-xl border border-dashed border-border px-6 py-12 text-center">
      <span aria-hidden className="text-2xl opacity-60">
        {icon ?? "🌙"}
      </span>
      <p className="max-w-sm text-sm text-ink-muted">{message}</p>
    </div>
  );
}

export function ErrorState({ title, detail }: { title: string; detail?: string }) {
  return (
    <div
      role="alert"
      className="rounded-xl border border-danger/40 bg-danger/10 px-5 py-5 text-sm text-ink"
    >
      <p className="flex items-center gap-2 font-semibold text-danger">
        <span aria-hidden>⚠</span>
        {title}
      </p>
      {detail ? <p className="mt-1 text-ink-muted">{detail}</p> : null}
    </div>
  );
}

/** Loading shimmer — a teal-tinted sweep hints at the brand while content loads. */
export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-shimmer rounded-md", className)} />;
}

export function SkeletonCard() {
  return (
    <Card className="space-y-3 p-5">
      <Skeleton className="h-3 w-24" />
      <Skeleton className="h-6 w-3/4" />
      <Skeleton className="h-3 w-1/2" />
    </Card>
  );
}

export function KeyValue({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <dt className="text-[0.7rem] font-semibold uppercase tracking-[0.1em] text-ink-faint">
        {label}
      </dt>
      <dd className="text-sm text-ink">{children}</dd>
    </div>
  );
}

/** Monospace token for IOCs / IDs / evidence refs — the analyst's pivot data. */
export function Mono({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <code
      className={cn(
        "rounded bg-surface-3/70 px-1.5 py-0.5 font-mono text-xs text-ink",
        className,
      )}
    >
      {children}
    </code>
  );
}

export function Pill({
  children,
  tone = "muted",
  as: Tag = "span",
}: {
  children: ReactNode;
  tone?: "muted" | "accent" | "ok" | "warn" | "danger";
  as?: ElementType;
}) {
  const tones = {
    muted: "border-border bg-surface-2 text-ink-muted",
    accent: "border-accent/40 bg-accent/10 text-accent",
    ok: "border-ok/40 bg-ok/10 text-ok",
    warn: "border-warn/40 bg-warn/10 text-warn",
    danger: "border-danger/40 bg-danger/10 text-danger",
  } as const;
  return (
    <Tag
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        tones[tone],
      )}
    >
      {children}
    </Tag>
  );
}

/** A slim confidence/score meter (0..1). Colour-coded but always paired with the numeric label. */
export function Meter({ value, tone = "accent" }: { value: number; tone?: "accent" | "warn" | "danger" }) {
  const pct = Math.max(0, Math.min(100, Math.round(value * 100)));
  const bar = { accent: "bg-accent", warn: "bg-warn", danger: "bg-danger" }[tone];
  return (
    <div
      className="h-1.5 w-full overflow-hidden rounded-full bg-surface-3"
      role="meter"
      aria-valuenow={pct}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <div className={cn("h-full rounded-full", bar)} style={{ width: `${pct}%` }} />
    </div>
  );
}
