// Investigation sub-views shared by the case detail and report screens: the chronological
// timeline, the MITRE ATT&CK list, and the evidence list with source/pivot IDs surfaced so an
// analyst can jump back into their own Sentinel/AWS console (CLAUDE.md §10).

import { formatTimestamp } from "@/lib/format";
import type { AttackTechnique, EvidenceItem, InvestigationTimelineEvent } from "@/lib/types";

import { EmptyState, Mono } from "@/components/ui";

export function Timeline({ events }: { events: InvestigationTimelineEvent[] }) {
  if (!events.length) return <EmptyState message="No timeline events." />;
  return (
    <ol className="space-y-3">
      {events.map((event, index) => (
        <li key={index} className="relative border-l-2 border-border pl-4">
          <span className="absolute -left-[5px] top-1.5 h-2 w-2 rounded-full bg-accent" aria-hidden />
          <div className="text-xs text-ink-faint">{formatTimestamp(event.timestamp)}</div>
          <div className="text-sm text-ink">{event.what}</div>
          <div className="mt-0.5 flex flex-wrap gap-2 text-xs text-ink-faint">
            {event.entity ? <span>entity: {event.entity}</span> : null}
            {event.source_id ? (
              <span>
                source id: <Mono>{event.source_id}</Mono>
              </span>
            ) : null}
            {event.evidence_ref ? <span>evidence: {event.evidence_ref}</span> : null}
          </div>
        </li>
      ))}
    </ol>
  );
}

export function AttackTechniques({ techniques }: { techniques: AttackTechnique[] }) {
  if (!techniques.length) return <EmptyState message="No ATT&CK techniques mapped." />;
  return (
    <ul className="flex flex-wrap gap-2">
      {techniques.map((technique) => (
        <li
          key={technique.technique_id}
          className="rounded-md border border-border bg-surface-2 px-2 py-1 text-xs"
        >
          <a
            href={`https://attack.mitre.org/techniques/${technique.technique_id.replace(/\./g, "/")}/`}
            target="_blank"
            rel="noreferrer noopener"
            className="font-mono font-medium text-accent hover:underline"
          >
            {technique.technique_id}
          </a>
          {technique.technique_name ? (
            <span className="ml-1 text-ink-muted">{technique.technique_name}</span>
          ) : null}
        </li>
      ))}
    </ul>
  );
}

export function EvidenceList({ items }: { items: EvidenceItem[] }) {
  if (!items.length) return <EmptyState message="No evidence recorded." />;
  return (
    <ul className="divide-y divide-border">
      {items.map((item) => (
        <li key={item.ref} className="flex flex-col gap-1 py-2 sm:flex-row sm:items-baseline sm:gap-3">
          <span className="shrink-0 font-mono text-xs font-semibold text-ink-faint">{item.ref}</span>
          <div className="flex-1">
            <div className="text-sm text-ink">{item.summary}</div>
            <div className="mt-0.5 text-xs text-ink-faint">
              tool: {item.tool}
              {item.source_ref ? (
                <>
                  {" · "}
                  pivot: <Mono>{item.source_ref}</Mono>
                </>
              ) : null}
            </div>
          </div>
        </li>
      ))}
    </ul>
  );
}
