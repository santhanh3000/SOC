// Operator-only, strictly READ-ONLY view of a tenant's real autonomy posture (from the API's
// /v1/tenants/{id}/autonomy). The master switch is off platform-wide; these grants are recorded
// pre-authorisations that only take effect once Phase 9 validation flips the switch. Nothing here
// mutates state — editing is operator-managed via the API, not this screen.

import { formatConfidence } from "@/lib/format";
import type { AutonomyStatus } from "@/lib/types";

import { KeyValue, Mono, Section } from "@/components/ui";

const MODE_LABEL: Record<string, string> = {
  recommend: "Recommend only (human-gated)",
  auto_notify: "Auto + notify",
};

export function AutonomyPosture({ status }: { status: AutonomyStatus }) {
  return (
    <div className="space-y-4">
      <Section title="Current autonomy posture (read-only)">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <KeyValue label="Master switch">
            <span
              className={`rounded-full px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${
                status.autonomy_globally_enabled
                  ? "bg-warn/10 text-warn ring-warn/30"
                  : "bg-surface-2 text-ink-muted ring-border-strong/30"
              }`}
            >
              {status.autonomy_globally_enabled ? "ENABLED" : "OFF (default)"}
            </span>
          </KeyValue>
          <KeyValue label="Confidence floor">{formatConfidence(status.confidence_floor)}</KeyValue>
          <KeyValue label="Rate limit">
            {status.max_actions_per_window} / {status.window_seconds}s
          </KeyValue>
          <KeyValue label="Critical assets">{status.critical_assets.length}</KeyValue>
        </div>
        {status.critical_assets.length ? (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {status.critical_assets.map((a) => (
              <Mono key={a}>{a}</Mono>
            ))}
          </div>
        ) : (
          <p className="mt-3 text-xs text-ink-faint">
            No critical assets registered for this tenant yet.
          </p>
        )}
      </Section>

      <Section title="Per-action pre-authorisations (read-only)">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-border text-xs uppercase tracking-wide text-ink-faint">
                <th className="py-2 pr-4 font-medium">Action type</th>
                <th className="py-2 pr-4 font-medium">Eligible</th>
                <th className="py-2 pr-4 font-medium">Mode</th>
                <th className="py-2 pr-4 font-medium">Confidence floor</th>
                <th className="py-2 font-medium">Authorised by</th>
              </tr>
            </thead>
            <tbody>
              {status.grants.map((g) => (
                <tr key={g.action_type} className="border-b border-border">
                  <td className="py-2 pr-4 font-medium text-ink">{g.action_type}</td>
                  <td className="py-2 pr-4">
                    {g.autonomy_eligible ? (
                      <span className="text-ok">reversible · eligible</span>
                    ) : (
                      <span className="text-ink-faint">not eligible</span>
                    )}
                  </td>
                  <td className="py-2 pr-4 text-ink-muted">{MODE_LABEL[g.mode] ?? g.mode}</td>
                  <td className="py-2 pr-4 tabular-nums text-ink-muted">
                    {g.confidence_floor === null ? "—" : formatConfidence(g.confidence_floor)}
                  </td>
                  <td className="py-2 text-ink-faint">{g.authorized_by ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-xs text-ink-faint">
          Editing these grants and the critical-asset list is operator-managed via the API and stays
          inert until the master switch is enabled after Phase 9 validation.
        </p>
      </Section>
    </div>
  );
}
