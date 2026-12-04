// DISABLED preview of the future autonomous-response settings (Phase 9). Everything here is inert:
// no inputs submit, no handlers, nothing is wired to execution. Autonomous response stays OFF until
// the eval calibration is verified (CLAUDE.md §1: "No destructive or containment action is ever
// executed automatically without an explicit human approval gate"). This screen only PREVIEWS the
// shape of that future control surface so clients can see where the product is heading.

import { PRODUCT_NAME } from "@/lib/brand";

const MODES = [
  {
    key: "manual",
    title: "Manual (today)",
    blurb: `Every containment action waits for a human to Approve or Reject. This is how ${PRODUCT_NAME} works now.`,
    current: true,
  },
  {
    key: "auto",
    title: "Auto-contain",
    blurb: "Pre-authorised low-blast, reversible actions execute automatically on confirmed true positives, then notify you.",
    current: false,
  },
  {
    key: "scheduled",
    title: "Scheduled windows",
    blurb: "Auto-contain only inside agreed maintenance windows; outside them, fall back to manual approval.",
    current: false,
  },
];

function ComingSoon() {
  return (
    <span className="rounded-full bg-surface-3 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-ink-muted">
      Coming soon
    </span>
  );
}

export function AutonomyPreview() {
  return (
    <div
      aria-disabled
      className="space-y-4 rounded-lg border border-dashed border-border bg-surface-2/60 p-4"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-ink">Autonomous response (preview)</h3>
          <p className="mt-0.5 text-xs text-ink-faint">
            Activates only after Phase 9 validation. Nothing on this panel is live — selections do
            not save and no action will ever auto-execute today.
          </p>
        </div>
        <ComingSoon />
      </div>

      <fieldset disabled className="grid gap-3 sm:grid-cols-3">
        <legend className="sr-only">Response mode (disabled preview)</legend>
        {MODES.map((m) => (
          <label
            key={m.key}
            className={`cursor-not-allowed rounded-lg border p-3 opacity-70 ${
              m.current ? "border-accent/40 bg-surface" : "border-border bg-surface"
            }`}
          >
            <span className="flex items-center gap-2">
              <input
                type="radio"
                name="autonomy-mode-preview"
                defaultChecked={m.current}
                disabled
                readOnly
                className="accent-accent"
              />
              <span className="text-sm font-medium text-ink">{m.title}</span>
            </span>
            <span className="mt-1 block text-xs text-ink-faint">{m.blurb}</span>
            {!m.current ? (
              <span className="mt-2 inline-block">
                <ComingSoon />
              </span>
            ) : null}
          </label>
        ))}
      </fieldset>

      <div className="rounded-md border border-border bg-surface p-3 text-xs text-ink-faint">
        <p className="font-medium text-ink-muted">Safety rails that gate any future autonomy</p>
        <ul className="mt-1 list-disc space-y-0.5 pl-4">
          <li>Master switch (off until eval calibration is verified) and an organisation-wide kill-switch.</li>
          <li>Per-action client pre-authorisation — reversible, low-blast actions only.</li>
          <li>Confirmed true-positive + a confidence floor before anything runs.</li>
          <li>Critical-asset exclusion list and a rate limit per time window.</li>
          <li>Every autonomous action is reversible (Undo) and fully audited.</li>
        </ul>
      </div>
    </div>
  );
}
