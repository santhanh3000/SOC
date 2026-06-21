"use client";

// Client-facing AI on/off switch. It controls ONLY whether AI investigation runs for the tenant —
// it never shows, selects, or sends a provider or model name. Which AI provider runs and where data
// goes are fixed and guaranteed by the operator (data residency, CLAUDE.md §7); this UI can neither
// change nor reveal them. The copy is capability-only on purpose.

import { useState } from "react";

import { PRODUCT_NAME } from "@/lib/brand";
import type { AiMode } from "@/lib/types";

import { cn, Pill } from "@/components/ui";

export function AiToggle({ tenantId, initial }: { tenantId: string; initial: AiMode }) {
  const [enabled, setEnabled] = useState(initial.enabled);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const configurable = initial.configurable;

  async function toggle(next: boolean) {
    setBusy(true);
    setError(null);
    const res = await fetch(`/api/tenants/${encodeURIComponent(tenantId)}/ai`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled: next }),
    });
    const data = await res.json().catch(() => null);
    setBusy(false);
    if (res.ok && data && typeof data.enabled === "boolean") {
      setEnabled(data.enabled);
      return;
    }
    setError(data?.error?.message ?? data?.detail ?? "Could not change this setting.");
  }

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="text-sm font-medium text-ink">AI-powered investigation</p>
          <p className="mt-1 text-sm text-ink-muted">
            When on, every case is investigated and written up by {PRODUCT_NAME}&apos;s AI — chronological
            timeline, root-cause hypothesis and MITRE ATT&amp;CK mapping, grounded in your own case
            data. When off, you still get full deterministic triage, correlation and severity — cases
            simply aren&apos;t AI-enriched.
          </p>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={enabled}
          aria-label="AI-powered investigation"
          disabled={busy || !configurable}
          onClick={() => toggle(!enabled)}
          className={cn(
            "relative mt-1 inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60 disabled:cursor-not-allowed disabled:opacity-50",
            enabled ? "bg-accent" : "bg-surface-3",
          )}
        >
          <span
            aria-hidden
            className={cn(
              "inline-block h-4 w-4 transform rounded-full shadow transition-transform duration-200",
              enabled ? "translate-x-6 bg-accent-ink" : "translate-x-1 bg-ink",
            )}
          />
        </button>
      </div>

      <div className="flex items-center gap-2">
        <span className="text-xs uppercase tracking-[0.12em] text-ink-faint">Current tier</span>
        <Pill tone={enabled ? "accent" : "muted"}>
          <span aria-hidden>{enabled ? "✦" : "○"}</span>
          {enabled ? "AI investigation" : "Standard triage"}
        </Pill>
      </div>

      {!configurable ? (
        <p className="rounded-md bg-surface-2 px-3 py-2 text-xs text-ink-muted ring-1 ring-border">
          AI investigation isn&apos;t set up for your tenant yet. Your {PRODUCT_NAME} operator enables the AI
          capability; once it&apos;s available you can switch it on or off here.
        </p>
      ) : null}

      {error ? (
        <p role="alert" className="text-xs text-danger">
          {error}
        </p>
      ) : null}

      <p className="text-xs text-ink-faint">
        This controls whether AI is used — not how it is hosted. Data handling and residency are
        configured and guaranteed by your operator.
      </p>
    </div>
  );
}
