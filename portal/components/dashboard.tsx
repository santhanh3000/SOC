// Presentational dashboard primitives (Night Watch). Pure render — no data fetching, no business
// logic. Priority/status always carry a label + shape (not colour alone) for accessibility.

import Link from "next/link";

import type { Priority } from "@/lib/types";

import { cn } from "@/components/ui";

const PRIORITY_TILE: Record<Priority, { ring: string; num: string; glyph: string }> = {
  P1: { ring: "border-sev-critical/30", num: "text-sev-critical", glyph: "◉" },
  P2: { ring: "border-sev-high/30", num: "text-sev-high", glyph: "▲" },
  P3: { ring: "border-sev-medium/30", num: "text-sev-medium", glyph: "◆" },
  P4: { ring: "border-border", num: "text-ink-muted", glyph: "·" },
};

export function StatTile({
  label,
  value,
  hint,
  href,
  tone = "neutral",
}: {
  label: string;
  value: number | string;
  hint?: string;
  href?: string;
  tone?: "neutral" | Priority;
}) {
  const t = tone === "neutral" ? null : PRIORITY_TILE[tone];
  const body = (
    <div
      className={cn(
        "group h-full rounded-xl border bg-surface px-4 py-3.5 panel-sheen transition-all duration-200",
        t ? t.ring : "border-border",
        href && "hover:-translate-y-0.5 hover:border-accent/40 hover:bg-surface-2",
      )}
    >
      <div className="flex items-center justify-between">
        <span className="text-[0.7rem] font-semibold uppercase tracking-[0.12em] text-ink-faint">
          {label}
        </span>
        {t ? (
          <span aria-hidden className={cn("text-xs leading-none", t.num)}>
            {t.glyph}
          </span>
        ) : null}
      </div>
      <div className={cn("mt-1.5 font-display text-3xl font-semibold tabular-nums leading-none", t?.num ?? "text-ink")}>
        {value}
      </div>
      {hint ? <div className="mt-1.5 text-xs text-ink-muted">{hint}</div> : null}
    </div>
  );
  return href ? (
    <Link href={href} className="block focus:outline-none">
      {body}
    </Link>
  ) : (
    body
  );
}

const STATUS_DOT: Record<string, string> = {
  ok: "bg-ok shadow-[0_0_8px_rgb(var(--ok)/0.6)]",
  healthy: "bg-ok shadow-[0_0_8px_rgb(var(--ok)/0.6)]",
  degraded: "bg-warn",
  throttled: "bg-warn",
  down: "bg-danger",
  disconnected: "bg-danger",
  unconfigured: "bg-ink-faint",
};

export function StatusDot({ status }: { status: string }) {
  const dot = STATUS_DOT[status] ?? "bg-ink-faint";
  const live = status === "ok" || status === "healthy";
  return (
    <span className="inline-flex items-center gap-2 text-sm">
      <span className={cn("h-2 w-2 rounded-full", dot, live && "animate-pulse-soft")} aria-hidden />
      <span className="capitalize text-ink-muted">{status}</span>
    </span>
  );
}

/** A tiny horizontal bar chart for counts (e.g. cases per day / per source). CSS only. */
export function MiniBars({
  data,
  emptyLabel = "No data.",
}: {
  data: { label: string; value: number }[];
  emptyLabel?: string;
}) {
  const max = Math.max(1, ...data.map((d) => d.value));
  if (!data.length || data.every((d) => d.value === 0)) {
    return <p className="text-sm text-ink-faint">{emptyLabel}</p>;
  }
  return (
    <ul className="space-y-1.5">
      {data.map((d) => (
        <li key={d.label} className="flex items-center gap-2 text-xs">
          <span className="w-28 shrink-0 truncate text-ink-faint" title={d.label}>
            {d.label}
          </span>
          <span className="flex-1">
            <span
              className="block h-2.5 rounded-full bg-gradient-to-r from-accent/70 to-accent"
              style={{ width: `${Math.round((d.value / max) * 100)}%`, minWidth: d.value ? 4 : 0 }}
            />
          </span>
          <span className="w-8 shrink-0 text-right tabular-nums text-ink">{d.value}</span>
        </li>
      ))}
    </ul>
  );
}
