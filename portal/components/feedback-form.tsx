"use client";

// The IT team's verdict on a case (true/false positive). Feeds the per-tenant feedback loop; the
// API records it and uses it to suppress confirmed false positives in future triage (CLAUDE.md §8).

import { useState } from "react";

export function FeedbackForm({ caseId, tenantId }: { caseId: string; tenantId: string | null }) {
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit(isTruePositive: boolean) {
    setBusy(true);
    setError(null);
    const res = await fetch(`/api/cases/${caseId}/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_true_positive: isTruePositive, tenant_id: tenantId }),
    });
    setBusy(false);
    if (res.ok) {
      setDone(isTruePositive ? "Recorded: true positive." : "Recorded: false positive.");
      return;
    }
    const data = await res.json().catch(() => null);
    setError(data?.error?.message ?? data?.detail ?? "Could not record feedback.");
  }

  if (done) {
    return <p className="text-sm text-ok">{done}</p>;
  }
  return (
    <div className="space-y-2">
      <p className="text-sm text-ink-muted">Confirm this case to improve future triage:</p>
      <div className="flex gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={() => submit(true)}
          className="rounded-md border border-border px-3 py-1 text-sm hover:bg-surface-2 disabled:opacity-50"
        >
          Mark true positive
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => submit(false)}
          className="rounded-md border border-border px-3 py-1 text-sm hover:bg-surface-2 disabled:opacity-50"
        >
          Mark false positive
        </button>
      </div>
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
    </div>
  );
}
