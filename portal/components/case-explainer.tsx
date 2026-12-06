// Plain-language "what happened / why it matters / how sure we are" — the card a client analyst
// can forward to their manager. Derived ONLY from the case's structured data (report summary +
// triage verdict); it invents nothing and is honest about uncertainty + degraded mode.

import { formatConfidence } from "@/lib/format";
import type { CaseDetail } from "@/lib/types";

import { DegradedBadge } from "@/components/badges";

function whatHappened(c: CaseDetail): string {
  return c.report?.executive_summary?.trim() || c.triage?.summary?.trim() || c.title;
}

function whyItMatters(c: CaseDetail): string {
  const sev = c.severity ?? "unknown";
  const pri = c.priority ?? "unprioritised";
  const parts = [`Rated ${sev} severity / ${pri} priority.`];
  const blast = c.triage?.blast_radius ?? c.investigation?.blast_radius;
  if (blast) parts.push(`Blast radius: ${blast}`);
  const affected = c.triage?.affected_entities?.length
    ? c.triage.affected_entities
    : c.entities.map((e) => e.value);
  if (affected.length) {
    parts.push(
      `Implicated: ${affected.slice(0, 4).join(", ")}${affected.length > 4 ? "…" : ""}.`,
    );
  }
  return parts.join(" ");
}

function howSure(c: CaseDetail): string {
  const t = c.triage;
  if (!t || t.verdict_source === "deterministic" || t.confidence === null) {
    return (
      "Assessment is from the deterministic rules engine and awaits analyst confirmation. " +
      "A calibrated confidence score requires the AI tier, which is a separate, optional step."
    );
  }
  const conf = formatConfidence(t.confidence);
  if (t.is_true_positive === true) {
    return `Assessed a likely true positive at ${conf} confidence. ${t.confidence_rationale ?? ""}`.trim();
  }
  if (t.is_true_positive === false) {
    return `Assessed a likely false positive at ${conf} confidence. ${t.confidence_rationale ?? ""}`.trim();
  }
  return `Uncertain — needs review (${conf} confidence). ${t.confidence_rationale ?? ""}`.trim();
}

export function CaseExplainer({ caseDetail }: { caseDetail: CaseDetail }) {
  const rows = [
    { label: "What happened", text: whatHappened(caseDetail) },
    { label: "Why it matters", text: whyItMatters(caseDetail) },
    { label: "How sure we are", text: howSure(caseDetail) },
  ];
  return (
    <section className="rounded-lg border border-accent/40 bg-accent/10/40 p-4">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-accent">
          Plain-language summary
        </h2>
        {caseDetail.degraded ? <DegradedBadge /> : null}
      </div>
      <dl className="space-y-3">
        {rows.map((r) => (
          <div key={r.label}>
            <dt className="text-xs font-medium uppercase tracking-wide text-ink-faint">{r.label}</dt>
            <dd className="text-sm text-ink">{r.text}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
