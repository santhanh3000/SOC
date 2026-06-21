// Light, honest recommendations — Stage 1 only surfaces what the API data actually supports
// (connector health). It does NOT invent asset/posture advice (that needs Stage 2 ingestion).

import type { ConnectorHealth } from "@/lib/types";

import { formatRelativeAge } from "@/lib/format";
import { EmptyState } from "@/components/ui";

export function Recommendations({ connectors }: { connectors: ConnectorHealth[] }) {
  const items: string[] = [];
  for (const c of connectors) {
    if (c.status !== "ok") {
      items.push(
        `Source ${c.source} is ${c.status} — check the connection so coverage isn't silently lost.`,
      );
    } else if (!c.last_ingest_at) {
      items.push(`Source ${c.source} is configured but has no recorded ingest yet.`);
    } else {
      const age = formatRelativeAge(c.last_ingest_at);
      // Only flag staleness when we can read a timestamp; never guess.
      if (age.includes("day")) {
        items.push(`Source ${c.source} last ingested ${age}; confirm it is still sending data.`);
      }
    }
  }

  if (!items.length) {
    return <EmptyState message="Nothing needs attention from your connected sources right now." />;
  }
  return (
    <ul className="space-y-2 text-sm text-ink-muted">
      {items.map((text, i) => (
        <li key={i} className="flex gap-2">
          <span aria-hidden className="text-warn">
            ▸
          </span>
          <span>{text}</span>
        </li>
      ))}
    </ul>
  );
}
