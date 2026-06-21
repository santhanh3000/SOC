"use client";

// A single evidence-grounded posture recommendation (DASHBOARD-S3). The card leads with WHAT the
// evidence is — cited cases/assets/counts with pivot IDs and deep links — then why it matters, the
// suggested action, the transparent ranking, and freshness. Acknowledge/resolve is the one
// lifecycle mutation S3 grants; it never executes anything (acting stays the Phase 8/9 path).

import { useState } from "react";

import { formatRelativeAge, formatTimestamp } from "@/lib/format";
import type { EvidenceRef, Recommendation } from "@/lib/types";

import { PriorityBadge } from "@/components/badges";
import { Mono } from "@/components/ui";

const STATUS_STYLE: Record<string, string> = {
  open: "bg-warn/10 text-warn ring-warn/30",
  acknowledged: "bg-sev-low/10 text-sev-low ring-sev-low/30",
  resolved: "bg-ok/10 text-ok ring-ok/30",
};

function evidenceHref(e: EvidenceRef, linkSuffix: string): string | null {
  if (!e.ref_id) return null;
  if (e.ref_type === "case") return `/cases/${e.ref_id}${linkSuffix}`;
  if (e.ref_type === "asset") return `/assets/${e.ref_id}${linkSuffix}`;
  return null;
}

function EvidenceItem({ e, linkSuffix }: { e: EvidenceRef; linkSuffix: string }) {
  const href = evidenceHref(e, linkSuffix);
  return (
    <li className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5 text-sm">
      <span className="rounded bg-surface-2 px-1.5 py-0.5 text-[11px] font-medium uppercase text-ink-faint">
        {e.ref_type}
      </span>
      {href ? (
        <a href={href} className="font-medium text-accent hover:underline">
          {e.label}
        </a>
      ) : (
        <span className="font-medium text-ink">{e.label}</span>
      )}
      {e.pivot ? <Mono>{e.pivot}</Mono> : null}
      {e.detail ? <span className="text-xs text-ink-faint">{e.detail}</span> : null}
    </li>
  );
}

export function RecommendationCard({
  rec,
  canMutate,
  tenantId,
  linkSuffix,
}: {
  rec: Recommendation;
  canMutate: boolean;
  tenantId: string | null;
  linkSuffix: string;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function setStatus(action: "acknowledge" | "resolve") {
    setBusy(true);
    setError(null);
    const res = await fetch(`/api/recommendations/${rec.id}/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tenant_id: tenantId }),
    });
    if (res.ok) {
      window.location.reload();
      return;
    }
    const data = await res.json().catch(() => null);
    setError(data?.error?.message ?? "Could not update.");
    setBusy(false);
  }

  return (
    <article className="rounded-lg border border-border bg-surface p-4 shadow-sm">
      <header className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <PriorityBadge priority={rec.priority} />
          <h3 className="font-semibold text-ink">{rec.title}</h3>
        </div>
        <span
          className={`rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${
            STATUS_STYLE[rec.status] ?? "bg-surface-2 text-ink-muted ring-border-strong/30"
          }`}
        >
          {rec.status}
        </span>
      </header>

      <p className="mt-2 text-sm text-ink-muted">{rec.why_it_matters}</p>

      <div className="mt-3">
        <p className="text-xs font-medium uppercase tracking-wide text-ink-faint">Evidence</p>
        <ul className="mt-1 space-y-1">
          {rec.evidence.map((e, i) => (
            <EvidenceItem key={i} e={e} linkSuffix={linkSuffix} />
          ))}
        </ul>
      </div>

      <div className="mt-3 rounded-md bg-surface-2 px-3 py-2">
        <p className="text-xs font-medium uppercase tracking-wide text-ink-faint">Suggested action</p>
        <p className="text-sm text-ink-muted">{rec.recommended_action}</p>
      </div>

      <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-faint">
        <span title={rec.ranking_rationale}>risk {rec.risk_score} · ranked by: {rec.ranking_rationale}</span>
        <span>· based on data {formatRelativeAge(rec.data_as_of)}</span>
        {rec.source === "llm_enriched" ? <span>· wording AI-refined</span> : null}
      </div>

      {canMutate && rec.status !== "resolved" ? (
        <div className="mt-3 flex gap-2">
          {rec.status === "open" ? (
            <button
              type="button"
              disabled={busy}
              onClick={() => setStatus("acknowledge")}
              className="rounded-md border border-border px-3 py-1 text-sm text-ink-muted hover:bg-surface-2 disabled:opacity-50"
            >
              Acknowledge
            </button>
          ) : null}
          <button
            type="button"
            disabled={busy}
            onClick={() => setStatus("resolve")}
            className="rounded-md bg-ok px-3 py-1 text-sm font-medium text-accent-ink hover:bg-ok disabled:opacity-50"
          >
            Mark resolved
          </button>
        </div>
      ) : null}
      {error ? (
        <p role="alert" className="mt-1 text-xs text-danger">
          {error}
        </p>
      ) : null}
      <p className="mt-2 text-[11px] text-ink-faint" title={formatTimestamp(rec.data_as_of)}>
        Advisory — evidenced observation + suggested action for your team to evaluate, not a
        guarantee.
      </p>
    </article>
  );
}
