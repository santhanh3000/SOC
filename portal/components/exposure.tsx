// Exposure surfacing for the attack-surface view (DASHBOARD-S2). The hard rule: every
// internet-facing/exposure claim is shown WITH its source and freshness, and `unknown` /
// "not available" are rendered honestly — never as a confident "safe". Colour is never the only
// signal; each state carries a text label.

import { PRODUCT_NAME } from "@/lib/brand";
import { formatRelativeAge, formatTimestamp } from "@/lib/format";
import type { InternetFacing } from "@/lib/types";

const FACING_STYLE: Record<InternetFacing, string> = {
  yes: "bg-danger/10 text-danger ring-danger/30",
  no: "bg-surface-2 text-ink-muted ring-border-strong/30",
  unknown: "bg-warn/10 text-warn ring-warn/40",
};

const FACING_LABEL: Record<InternetFacing, string> = {
  yes: "Internet-facing",
  no: "Internal",
  unknown: "Exposure unknown",
};

export function sourceLabel(source: string): string {
  switch (source) {
    case "defender_easm":
      return "Defender EASM";
    case "defender_endpoint":
      return "Defender for Endpoint";
    case "unavailable":
      return "not available";
    default:
      return source;
  }
}

/** A provenance + freshness line for an exposure claim: "per Defender EASM · observed 2h ago". */
export function ExposureProvenance({
  source,
  observedAt,
}: {
  source: string;
  observedAt: string | null;
}) {
  if (source === "unavailable") {
    return (
      <span className="text-xs text-ink-faint">
        no posture data for this asset (source not available)
      </span>
    );
  }
  return (
    <span className="text-xs text-ink-faint" title={observedAt ? formatTimestamp(observedAt) : ""}>
      per {sourceLabel(source)}
      {observedAt ? ` · observed ${formatRelativeAge(observedAt)}` : " · time unknown"}
    </span>
  );
}

export function ExposureBadge({
  internetFacing,
  source,
  observedAt,
}: {
  internetFacing: InternetFacing;
  source: string;
  observedAt: string | null;
}) {
  const title =
    source === "unavailable"
      ? "No posture source asserted this — shown as unknown, not inferred."
      : `per ${sourceLabel(source)}${observedAt ? `, observed ${formatTimestamp(observedAt)}` : ""}`;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${FACING_STYLE[internetFacing]}`}
      title={title}
      aria-label={`${FACING_LABEL[internetFacing]} — ${title}`}
    >
      {FACING_LABEL[internetFacing]}
    </span>
  );
}

export function NewlyExposedBadge() {
  return (
    <span
      className="inline-flex items-center gap-1 rounded-full bg-sev-high/10 px-2 py-0.5 text-xs font-semibold text-sev-high ring-1 ring-inset ring-sev-high/30"
      title={`${PRODUCT_NAME} first observed this asset internet-facing recently — worth confirming.`}
      aria-label="Newly exposed — first observed internet-facing recently"
    >
      <span aria-hidden>⚠</span> Newly exposed
    </span>
  );
}

export function StaleBadge() {
  return (
    <span
      className="inline-flex items-center gap-1 rounded-full bg-warn/10 px-2 py-0.5 text-xs font-medium text-warn ring-1 ring-inset ring-warn/30"
      title="This observation is older than the freshness threshold — treat as possibly out of date."
      aria-label="Stale — observation older than the freshness threshold"
    >
      stale
    </span>
  );
}
