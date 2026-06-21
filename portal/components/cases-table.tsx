// Cases list table — the daily driver. Dense and scannable; priority/severity/status are badges
// (colour + label), age is relative, and each row links to the case detail. Pure render.

import Link from "next/link";

import { formatRelativeAge } from "@/lib/format";
import type { CaseSummary } from "@/lib/types";

import { DegradedBadge, PriorityBadge, SeverityBadge, StatusBadge } from "@/components/badges";
import { EmptyState } from "@/components/ui";

export function CasesTable({
  items,
  hrefFor,
}: {
  items: CaseSummary[];
  hrefFor: (id: string) => string;
}) {
  if (!items.length) {
    return <EmptyState message="No cases match these filters." />;
  }
  return (
    <div className="overflow-x-auto rounded-lg border border-border bg-surface shadow-sm">
      <table className="min-w-full divide-y divide-border text-sm">
        <thead className="bg-surface-2 text-left text-xs uppercase tracking-wide text-ink-faint">
          <tr>
            <th scope="col" className="px-4 py-2 font-medium">Priority</th>
            <th scope="col" className="px-4 py-2 font-medium">Severity</th>
            <th scope="col" className="px-4 py-2 font-medium">Status</th>
            <th scope="col" className="px-4 py-2 font-medium">Title</th>
            <th scope="col" className="px-4 py-2 font-medium">Alerts</th>
            <th scope="col" className="px-4 py-2 font-medium">Age</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {items.map((item) => (
            <tr key={item.id} className="hover:bg-surface-2">
              <td className="px-4 py-2"><PriorityBadge priority={item.priority} /></td>
              <td className="px-4 py-2"><SeverityBadge severity={item.severity} /></td>
              <td className="px-4 py-2"><StatusBadge status={item.status} /></td>
              <td className="px-4 py-2">
                <Link href={hrefFor(item.id)} className="font-medium text-accent hover:underline">
                  {item.title}
                </Link>
                {item.degraded ? <span className="ml-2 align-middle"><DegradedBadge /></span> : null}
              </td>
              <td className="px-4 py-2 tabular-nums text-ink-muted">{item.alert_count}</td>
              <td className="px-4 py-2 text-ink-faint">{formatRelativeAge(item.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
