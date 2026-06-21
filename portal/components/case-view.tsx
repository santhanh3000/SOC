// Case detail — the centrepiece. Renders ONLY the API's structured data: triage verdict +
// signals (incl. baseline deviation), investigation (timeline / hypotheses / scope / ATT&CK /
// evidence with pivot IDs), entities & indicators, and recommended actions (DISPLAY-ONLY — the
// portal never executes anything). A degraded badge is shown whenever enrichment was unavailable.

import Link from "next/link";

import { formatConfidence } from "@/lib/format";
import type { CaseDetail } from "@/lib/types";

import {
  DegradedBadge,
  PriorityBadge,
  SeverityBadge,
  StatusBadge,
  VerdictBadge,
} from "@/components/badges";
import { AttackTechniques, EvidenceList, Timeline } from "@/components/investigation";
import { EmptyState, KeyValue, Mono, Section } from "@/components/ui";

export function CaseView({ caseDetail, reportHref }: { caseDetail: CaseDetail; reportHref: string }) {
  const c = caseDetail;
  const triage = c.triage;
  const investigation = c.investigation;

  return (
    <div className="space-y-6">
      <header className="space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold text-ink">{c.title}</h1>
          {c.degraded ? <DegradedBadge /> : null}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <PriorityBadge priority={c.priority} />
          <SeverityBadge severity={c.severity} />
          <StatusBadge status={c.status} />
          {triage ? <VerdictBadge isTruePositive={triage.is_true_positive} /> : null}
        </div>
        {c.report ? (
          <Link href={reportHref} className="inline-block text-sm font-medium text-accent hover:underline">
            View analyst report →
          </Link>
        ) : null}
      </header>

      <Section title="Triage verdict">
        {triage ? (
          <div className="space-y-4">
            <dl className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              <KeyValue label="Confidence">{formatConfidence(triage.confidence)}</KeyValue>
              <KeyValue label="Score">{triage.score.toFixed(1)}</KeyValue>
              <KeyValue label="Source">{triage.verdict_source}</KeyValue>
              <KeyValue label="Blast radius">{triage.blast_radius ?? "—"}</KeyValue>
            </dl>
            {triage.summary ? <p className="text-sm text-ink-muted">{triage.summary}</p> : null}
            {triage.confidence_rationale ? (
              <p className="text-sm text-ink-faint">Why: {triage.confidence_rationale}</p>
            ) : null}
            {triage.score_breakdown.length ? (
              <div>
                <h3 className="mb-1 text-xs font-medium uppercase tracking-wide text-ink-faint">
                  Triage signals (incl. baseline deviation)
                </h3>
                <ul className="space-y-1 text-sm text-ink-muted">
                  {triage.score_breakdown.map((s) => (
                    <li key={s.rule_id} className="flex justify-between gap-3">
                      <span>
                        <Mono>{s.rule_id}</Mono> {s.description}
                      </span>
                      <span className="tabular-nums text-ink-faint">+{s.points}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>
        ) : (
          <EmptyState message="No triage verdict on this case." />
        )}
      </Section>

      <Section title="Investigation">
        {investigation ? (
          <div className="space-y-4">
            {investigation.bounded ? (
              <p className="rounded bg-warn/10 px-3 py-2 text-xs text-warn">
                This investigation hit a resource bound and returned a partial result.
              </p>
            ) : null}
            <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <KeyValue label="Root-cause hypothesis">
                {investigation.root_cause_hypothesis ?? "—"}
              </KeyValue>
              <KeyValue label="Scope / blast radius">
                {investigation.scope ?? investigation.blast_radius ?? "—"}
              </KeyValue>
              <KeyValue label="Affected entities">
                {investigation.affected_entities.length
                  ? investigation.affected_entities.join(", ")
                  : "—"}
              </KeyValue>
              <KeyValue label="Confidence">{formatConfidence(investigation.confidence)}</KeyValue>
            </dl>
            {investigation.alternative_hypotheses.length ? (
              <div>
                <h3 className="mb-1 text-xs font-medium uppercase tracking-wide text-ink-faint">
                  Alternative hypotheses
                </h3>
                <ul className="list-disc pl-5 text-sm text-ink-muted">
                  {investigation.alternative_hypotheses.map((h, i) => (
                    <li key={i}>{h}</li>
                  ))}
                </ul>
              </div>
            ) : null}
            <div>
              <h3 className="mb-2 text-xs font-medium uppercase tracking-wide text-ink-faint">Timeline</h3>
              <Timeline events={investigation.timeline} />
            </div>
            <div>
              <h3 className="mb-2 text-xs font-medium uppercase tracking-wide text-ink-faint">MITRE ATT&CK</h3>
              <AttackTechniques techniques={investigation.attack_techniques} />
            </div>
            <div>
              <h3 className="mb-2 text-xs font-medium uppercase tracking-wide text-ink-faint">Evidence</h3>
              <EvidenceList items={investigation.evidence_chain} />
            </div>
            {investigation.unresolved_questions.length ? (
              <div>
                <h3 className="mb-1 text-xs font-medium uppercase tracking-wide text-ink-faint">
                  Unresolved questions
                </h3>
                <ul className="list-disc pl-5 text-sm text-ink-muted">
                  {investigation.unresolved_questions.map((q, i) => (
                    <li key={i}>{q}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>
        ) : (
          <EmptyState message="No automated investigation was attached to this case." />
        )}
      </Section>

      <Section title="Entities, indicators & source IDs">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <h3 className="mb-1 text-xs font-medium uppercase tracking-wide text-ink-faint">Entities</h3>
            {c.entities.length ? (
              <ul className="space-y-1 text-sm">
                {c.entities.map((e, i) => (
                  <li key={i}>
                    <span className="text-ink-faint">{e.type}:</span> <Mono>{e.value}</Mono>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState message="None." />
            )}
          </div>
          <div>
            <h3 className="mb-1 text-xs font-medium uppercase tracking-wide text-ink-faint">Indicators (IOCs)</h3>
            {c.indicators.length ? (
              <ul className="space-y-1 text-sm">
                {c.indicators.map((ind, i) => (
                  <li key={i}>
                    <span className="text-ink-faint">{ind.type}:</span> <Mono>{ind.value}</Mono>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState message="None." />
            )}
          </div>
          <div>
            <h3 className="mb-1 text-xs font-medium uppercase tracking-wide text-ink-faint">
              Source findings (pivot)
            </h3>
            {c.source_refs.length ? (
              <ul className="space-y-1 text-sm">
                {c.source_refs.map((ref, i) => (
                  <li key={i}>
                    <span className="text-ink-faint">{ref.source}:</span>{" "}
                    <Mono>{ref.source_alert_id}</Mono>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState message="None." />
            )}
          </div>
        </div>
      </Section>

      <Section title="Recommended actions (display only)">
        {c.recommended_actions.length ? (
          <>
            <p className="mb-2 text-xs text-ink-faint">
              Recommendations only — no action is executed from the portal. Containment requires a
              human approval gate (a later phase).
            </p>
            <ul className="space-y-2">
              {c.recommended_actions.map((a, i) => (
                <li key={i} className="rounded border border-border px-3 py-2 text-sm">
                  <div className="font-medium text-ink">{a.action}</div>
                  {a.rationale ? <div className="text-ink-muted">{a.rationale}</div> : null}
                  {a.requires_approval ? (
                    <div className="mt-1 text-xs font-medium text-warn">requires human approval</div>
                  ) : null}
                </li>
              ))}
            </ul>
          </>
        ) : (
          <EmptyState message="No recommended actions." />
        )}
      </Section>
    </div>
  );
}
