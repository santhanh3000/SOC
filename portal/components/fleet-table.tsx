"use client";

// Operator fleet view — every tenant at a glance: case load, open P1/P2, connector health and last
// activity, with client-side sort + filter. Pure presentation over server-fetched rows (the page
// gathers the data through the API; this component owns no business logic, CLAUDE.md §10).

import Link from "next/link";
import { useMemo, useState } from "react";

import { StatusDot } from "@/components/dashboard";
import { cn, Pill } from "@/components/ui";

export interface FleetRow {
  id: string;
  name: string;
  total: number;
  p1: number;
  p2: number;
  connectorsHealthy: number;
  connectorsTotal: number;
  connectorStatus: "healthy" | "degraded" | "unconfigured";
  lastActivity: string | null;
}

type SortKey = "name" | "p1" | "p2" | "total" | "sources" | "activity";

const COLUMNS: { key: SortKey; label: string; numeric: boolean }[] = [
  { key: "name", label: "Tenant", numeric: false },
  { key: "p1", label: "P1", numeric: true },
  { key: "p2", label: "P2", numeric: true },
  { key: "total", label: "Cases", numeric: true },
  { key: "sources", label: "Sources", numeric: true },
  { key: "activity", label: "Last activity", numeric: true },
];

function value(row: FleetRow, key: SortKey): number | string {
  switch (key) {
    case "name":
      return row.name.toLowerCase();
    case "p1":
      return row.p1;
    case "p2":
      return row.p2;
    case "total":
      return row.total;
    case "sources":
      return row.connectorsHealthy;
    case "activity":
      return row.lastActivity ?? "";
  }
}

function fmtActivity(iso: string | null): string {
  if (!iso) return "—";
  // Stable, locale-independent rendering (no Date.now → no hydration drift): "YYYY-MM-DD HH:MM".
  return iso.slice(0, 16).replace("T", " ");
}

export function FleetTable({ rows }: { rows: FleetRow[] }) {
  const [query, setQuery] = useState("");
  const [attentionOnly, setAttentionOnly] = useState(false);
  const [sortKey, setSortKey] = useState<SortKey>("p1");
  const [dir, setDir] = useState<"asc" | "desc">("desc");

  const view = useMemo(() => {
    const q = query.trim().toLowerCase();
    let out = rows.filter((r) => {
      if (q && !`${r.name} ${r.id}`.toLowerCase().includes(q)) return false;
      if (attentionOnly && r.p1 === 0 && r.connectorStatus === "healthy") return false;
      return true;
    });
    out = [...out].sort((a, b) => {
      const va = value(a, sortKey);
      const vb = value(b, sortKey);
      const cmp = va < vb ? -1 : va > vb ? 1 : 0;
      return dir === "asc" ? cmp : -cmp;
    });
    return out;
  }, [rows, query, attentionOnly, sortKey, dir]);

  function toggleSort(key: SortKey) {
    if (key === sortKey) {
      setDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setDir(key === "name" ? "asc" : "desc");
    }
  }

  const attentionCount = rows.filter(
    (r) => r.p1 > 0 || r.connectorStatus !== "healthy",
  ).length;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Filter tenants…"
          aria-label="Filter tenants"
          className="w-full max-w-xs rounded-lg border border-border bg-surface-2 px-3 py-1.5 text-sm text-ink outline-none transition placeholder:text-ink-faint focus:border-accent/60 focus:ring-2 focus:ring-accent/25"
        />
        <button
          type="button"
          onClick={() => setAttentionOnly((v) => !v)}
          aria-pressed={attentionOnly}
          className={cn(
            "inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-sm font-medium transition-colors",
            attentionOnly
              ? "border-sev-high/40 bg-sev-high/10 text-sev-high"
              : "border-border-strong bg-surface-2 text-ink-muted hover:text-ink",
          )}
        >
          <span aria-hidden>▲</span>
          Needs attention
          <Pill tone={attentionOnly ? "warn" : "muted"}>{attentionCount}</Pill>
        </button>
        <span className="ml-auto text-xs text-ink-faint">
          {view.length} of {rows.length} tenants
        </span>
      </div>

      <div className="overflow-x-auto rounded-xl border border-border">
        <table className="min-w-full divide-y divide-border text-sm">
          <thead className="bg-surface-2 text-left text-xs uppercase tracking-wide text-ink-faint">
            <tr>
              {COLUMNS.map((col) => {
                const active = col.key === sortKey;
                return (
                  <th key={col.key} scope="col" className="px-3 py-2 font-medium">
                    <button
                      type="button"
                      onClick={() => toggleSort(col.key)}
                      className={cn(
                        "inline-flex items-center gap-1 transition-colors hover:text-ink",
                        active ? "text-ink" : "",
                        col.numeric && "tabular-nums",
                      )}
                      aria-label={`Sort by ${col.label}`}
                    >
                      {col.label}
                      <span aria-hidden className={cn("text-[0.7em]", active ? "opacity-100" : "opacity-30")}>
                        {active ? (dir === "asc" ? "▲" : "▼") : "▽"}
                      </span>
                    </button>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {view.map((r) => (
              <tr key={r.id} className="transition-colors hover:bg-surface-2">
                <td className="px-3 py-2.5 align-top">
                  <Link
                    href={`/overview?tenant=${encodeURIComponent(r.id)}`}
                    className="font-medium text-accent hover:underline"
                  >
                    {r.name}
                  </Link>
                  <div className="font-mono text-xs text-ink-faint">{r.id}</div>
                </td>
                <td className="px-3 py-2.5 align-top tabular-nums">
                  <span className={r.p1 > 0 ? "font-semibold text-sev-critical" : "text-ink-faint"}>
                    {r.p1}
                  </span>
                </td>
                <td className="px-3 py-2.5 align-top tabular-nums">
                  <span className={r.p2 > 0 ? "font-semibold text-sev-high" : "text-ink-faint"}>
                    {r.p2}
                  </span>
                </td>
                <td className="px-3 py-2.5 align-top tabular-nums text-ink-muted">{r.total}</td>
                <td className="px-3 py-2.5 align-top">
                  <span className="flex items-center gap-2">
                    <StatusDot status={r.connectorStatus} />
                    <span className="tabular-nums text-xs text-ink-faint">
                      {r.connectorsHealthy}/{r.connectorsTotal}
                    </span>
                  </span>
                </td>
                <td className="px-3 py-2.5 align-top whitespace-nowrap font-mono text-xs text-ink-muted">
                  {fmtActivity(r.lastActivity)}
                </td>
              </tr>
            ))}
            {view.length === 0 ? (
              <tr>
                <td colSpan={COLUMNS.length} className="px-3 py-8 text-center text-sm text-ink-faint">
                  No tenants match this filter.
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </div>
  );
}
