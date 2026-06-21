// Status/severity/priority badges (Night Watch). Colour is NEVER the only signal: every badge
// carries a distinct shape glyph (icon) + a text label + an aria-label, so it stays legible to
// colour-blind users and screen readers (CLAUDE.md §10). Class strings are written in full so
// Tailwind's scanner keeps them.

import { PRODUCT_NAME } from "@/lib/brand";
import type { CaseStatus, Priority, Severity } from "@/lib/types";

function Badge({
  label,
  icon,
  className,
  title,
}: {
  label: string;
  icon?: string;
  className: string;
  title?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${className}`}
      title={title}
      aria-label={title ?? label}
    >
      {icon ? (
        <span aria-hidden className="text-[0.8em] leading-none">
          {icon}
        </span>
      ) : null}
      {label}
    </span>
  );
}

// Distinct glyph shapes per rank → quick scan AND colour-blind safe.
const SEV_ICON: Record<Severity, string> = {
  critical: "◉",
  high: "▲",
  medium: "◆",
  low: "▾",
  informational: "·",
};
const SEVERITY_STYLE: Record<Severity, string> = {
  critical: "bg-sev-critical/10 text-sev-critical ring-sev-critical/30",
  high: "bg-sev-high/10 text-sev-high ring-sev-high/30",
  medium: "bg-sev-medium/10 text-sev-medium ring-sev-medium/30",
  low: "bg-sev-low/10 text-sev-low ring-sev-low/30",
  informational: "bg-sev-info/10 text-sev-info ring-sev-info/30",
};

export function SeverityBadge({ severity }: { severity: Severity | null }) {
  if (!severity)
    return <Badge label="unknown" className="bg-sev-info/10 text-sev-info ring-sev-info/30" />;
  return (
    <Badge
      label={severity}
      icon={SEV_ICON[severity]}
      className={SEVERITY_STYLE[severity]}
      title={`Severity: ${severity}`}
    />
  );
}

const PRIORITY_STYLE: Record<Priority, string> = {
  P1: "bg-sev-critical/10 text-sev-critical ring-sev-critical/30",
  P2: "bg-sev-high/10 text-sev-high ring-sev-high/30",
  P3: "bg-sev-medium/10 text-sev-medium ring-sev-medium/30",
  P4: "bg-sev-info/10 text-sev-info ring-sev-info/30",
};
const PRIORITY_ICON: Record<Priority, string> = { P1: "◉", P2: "▲", P3: "◆", P4: "·" };

export function PriorityBadge({ priority }: { priority: Priority | null }) {
  if (!priority)
    return <Badge label="unprioritised" className="bg-sev-info/10 text-sev-info ring-sev-info/30" />;
  return (
    <Badge
      label={priority}
      icon={PRIORITY_ICON[priority]}
      className={PRIORITY_STYLE[priority]}
      title={`Priority: ${priority}`}
    />
  );
}

const STATUS_STYLE: Record<CaseStatus, string> = {
  new: "bg-sev-info/10 text-ink-muted ring-border-strong",
  open: "bg-sev-info/10 text-ink-muted ring-border-strong",
  triaged: "bg-sev-low/10 text-sev-low ring-sev-low/30",
  needs_confirmation: "bg-warn/10 text-warn ring-warn/30",
  investigating: "bg-accent/10 text-accent ring-accent/30",
  escalated: "bg-sev-critical/10 text-sev-critical ring-sev-critical/30",
  closed: "bg-ok/10 text-ok ring-ok/30",
};

export function StatusBadge({ status }: { status: CaseStatus }) {
  return (
    <Badge
      label={status.replace(/_/g, " ")}
      icon="•"
      className={STATUS_STYLE[status] ?? "bg-sev-info/10 text-ink-muted ring-border-strong"}
      title={`Status: ${status}`}
    />
  );
}

/** Shown when a case/report was produced WITHOUT AI enrichment (degraded mode). */
export function DegradedBadge() {
  return (
    <Badge
      label="degraded — deterministic only"
      icon="⚠"
      className="bg-warn/10 text-warn ring-warn/40"
      title="AI enrichment was unavailable; this is the deterministic result."
    />
  );
}

/**
 * Whether a report's narrative was AI-refined. Note: we surface the FACT of AI, never the vendor
 * (DASHBOARD_POLISH §3) — no provider/model name appears here.
 */
export function ReportSourceBadge({ source }: { source: "deterministic" | "llm_enriched" }) {
  if (source === "llm_enriched") {
    return (
      <Badge
        label="AI investigation"
        icon="✦"
        className="bg-accent/10 text-accent ring-accent/30"
        title={`Investigated and written by ${PRODUCT_NAME}'s AI; facts remain grounded in the case data.`}
      />
    );
  }
  return (
    <Badge
      label="standard triage"
      icon="○"
      className="bg-sev-info/10 text-ink-muted ring-border-strong"
      title="Produced by deterministic triage (AI investigation is off for this tenant)."
    />
  );
}

export function VerdictBadge({ isTruePositive }: { isTruePositive: boolean | null }) {
  if (isTruePositive === true) {
    return (
      <Badge
        label="likely true positive"
        icon="◉"
        className="bg-sev-critical/10 text-sev-critical ring-sev-critical/30"
      />
    );
  }
  if (isTruePositive === false) {
    return (
      <Badge label="likely false positive" icon="✓" className="bg-ok/10 text-ok ring-ok/30" />
    );
  }
  return (
    <Badge label="uncertain — needs review" icon="?" className="bg-warn/10 text-warn ring-warn/30" />
  );
}
