// Report view — renders the structured analyst report and offers a PDF download (via the BFF
// proxy). Provenance (deterministic vs AI-enriched) and degraded status are shown honestly.

import { formatConfidence, formatTimestamp } from "@/lib/format";
import type { Report } from "@/lib/types";

import {
  DegradedBadge,
  PriorityBadge,
  ReportSourceBadge,
  SeverityBadge,
} from "@/components/badges";
import { AttackTechniques, EvidenceList, Timeline } from "@/components/investigation";
import { EmptyState, KeyValue, Section } from "@/components/ui";

export function ReportView({ report, pdfHref }: { report: Report; pdfHref: string }) {
  return (
    <div className="space-y-6">
      <header className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-xl font-semibold text-ink">Analyst report</h1>
          <a
            href={pdfHref}
            className="rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-accent-ink hover:bg-accent"
          >
            Download PDF
          </a>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <SeverityBadge severity={report.severity} />
          <PriorityBadge priority={report.priority} />
          <ReportSourceBadge source={report.report_source} />
          {report.degraded ? <DegradedBadge /> : null}
          <span className="text-xs text-ink-faint">
            v{report.version} · generated {formatTimestamp(report.generated_at)}
          </span>
        </div>
      </header>

      <Section title="Executive summary">
        <p className="whitespace-pre-line text-sm text-ink">
          {report.executive_summary || "—"}
        </p>
      </Section>

      <Section title="Technical summary">
        <p className="whitespace-pre-line text-sm text-ink">
          {report.technical_summary || "—"}
        </p>
        {report.confidence_rationale ? (
          <p className="mt-3 text-sm text-ink-faint">
            Confidence {formatConfidence(report.confidence)} — {report.confidence_rationale}
          </p>
        ) : null}
      </Section>

      <Section title="Timeline">
        <Timeline events={report.timeline} />
      </Section>

      <Section title="MITRE ATT&CK">
        <AttackTechniques techniques={report.attack_techniques} />
      </Section>

      <Section title="Evidence">
        <EvidenceList items={report.evidence} />
      </Section>

      <Section title="Recommended actions (display only)">
        {report.recommended_actions.length ? (
          <ul className="space-y-2">
            {report.recommended_actions.map((a, i) => (
              <li key={i} className="rounded border border-border px-3 py-2 text-sm">
                <div className="font-medium text-ink">{a.action}</div>
                {a.rationale ? <div className="text-ink-muted">{a.rationale}</div> : null}
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState message="No recommended actions." />
        )}
      </Section>

      {report.unresolved_questions.length ? (
        <Section title="Unresolved questions">
          <ul className="list-disc pl-5 text-sm text-ink-muted">
            {report.unresolved_questions.map((q, i) => (
              <li key={i}>{q}</li>
            ))}
          </ul>
        </Section>
      ) : null}
    </div>
  );
}
