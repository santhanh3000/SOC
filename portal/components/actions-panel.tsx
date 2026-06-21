"use client";

// The portal's FIRST mutating capability: approve/reject recommended containment actions. The UI
// guards it (only authorised roles see the controls; non-reversible actions require an explicit
// confirm), but the API gate is the real authority — it independently re-checks human approval,
// the per-tenant write grant, and the kill-switch (CLAUDE.md §1, §8).

import { useState } from "react";

import { formatTimestamp } from "@/lib/format";
import type { ResponseAction } from "@/lib/types";

const STATUS_STYLE: Record<string, string> = {
  pending_approval: "bg-warn/10 text-warn ring-warn/30",
  recommended: "bg-warn/10 text-warn ring-warn/30",
  approved: "bg-sev-low/10 text-sev-low ring-sev-low/30",
  rejected: "bg-surface-2 text-ink-muted ring-border-strong/30",
  executing: "bg-accent text-accent ring-accent/30",
  done: "bg-ok/10 text-ok ring-ok/30",
  failed: "bg-danger/10 text-danger ring-danger/30",
  undone: "bg-surface-2 text-ink-muted ring-border-strong/30",
};

function isPending(status: string): boolean {
  return status === "pending_approval" || status === "recommended";
}

export function ActionsPanel({
  actions,
  canApprove,
  tenantId,
}: {
  actions: ResponseAction[];
  canApprove: boolean;
  tenantId: string | null;
}) {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<Record<string, string>>({});
  const [confirmed, setConfirmed] = useState<Record<string, boolean>>({});

  async function decide(action: ResponseAction, decision: "approve" | "reject") {
    setError((e) => ({ ...e, [action.id]: "" }));
    if (decision === "approve" && !action.reversible && !confirmed[action.id]) {
      setError((e) => ({ ...e, [action.id]: "Confirm this non-reversible action first." }));
      return;
    }
    setBusy(action.id);
    const body = JSON.stringify({
      tenant_id: tenantId,
      confirm: !action.reversible,
      reason: decision === "reject" ? "Rejected by analyst" : undefined,
    });
    const res = await fetch(`/api/actions/${action.id}/${decision}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
    });
    if (res.ok) {
      window.location.reload();
      return;
    }
    const data = await res.json().catch(() => null);
    setError((e) => ({
      ...e,
      [action.id]: data?.error?.message ?? data?.detail ?? "Action failed.",
    }));
    setBusy(null);
  }

  async function undo(action: ResponseAction) {
    setError((e) => ({ ...e, [action.id]: "" }));
    setBusy(action.id);
    const res = await fetch(`/api/actions/${action.id}/undo`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tenant_id: tenantId }),
    });
    if (res.ok) {
      window.location.reload();
      return;
    }
    const data = await res.json().catch(() => null);
    setError((e) => ({ ...e, [action.id]: data?.error?.message ?? data?.detail ?? "Undo failed." }));
    setBusy(null);
  }

  if (!actions.length) {
    return <p className="text-sm text-ink-faint">No containment actions recommended.</p>;
  }

  return (
    <ul className="space-y-3" data-testid="actions-panel">
      {actions.map((action) => (
        <li key={action.id} className="rounded border border-border px-3 py-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="font-medium text-ink">{action.type}</span>{" "}
              <span className="text-ink-muted">→ {action.target_entity}</span>
              <span
                className={`ml-2 rounded-full px-2 py-0.5 text-xs font-medium ${
                  action.reversible
                    ? "bg-surface-2 text-ink-muted"
                    : "bg-danger/10 text-danger ring-1 ring-danger/30"
                }`}
              >
                {action.reversible ? "reversible" : "NON-reversible"}
              </span>
            </div>
            <span
              className={`rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${
                STATUS_STYLE[action.status] ?? "bg-surface-2 text-ink-muted ring-border-strong/30"
              }`}
            >
              {action.status.replace(/_/g, " ")}
            </span>
          </div>

          {/* Per-action trail: who decided, when it executed, when undone. */}
          <div className="mt-1 space-y-0.5 text-xs text-ink-faint">
            {action.decided_by ? (
              <p>
                decided by {action.decided_by}
                {action.decided_at ? ` · ${formatTimestamp(action.decided_at)}` : ""}
              </p>
            ) : null}
            {action.executed_at ? (
              <p>
                executed {formatTimestamp(action.executed_at)}
                {action.result?.simulated ? " (simulated)" : ""}
              </p>
            ) : null}
            {action.undone_at ? <p>undone {formatTimestamp(action.undone_at)}</p> : null}
            {action.reason ? <p>{action.reason}</p> : null}
          </div>

          {/* Undo: a completed reversible action can be reversed in one click (itself audited). */}
          {canApprove && action.status === "done" && action.reversible ? (
            <button
              type="button"
              disabled={busy === action.id}
              onClick={() => undo(action)}
              className="mt-2 rounded-md border border-border px-3 py-1 text-sm text-ink-muted hover:bg-surface-2 disabled:opacity-50"
            >
              {busy === action.id ? "Undoing…" : "Undo"}
            </button>
          ) : null}

          {canApprove && isPending(action.status) ? (
            <div className="mt-2 space-y-2">
              {!action.reversible ? (
                <label className="flex items-center gap-2 text-xs text-danger">
                  <input
                    type="checkbox"
                    checked={Boolean(confirmed[action.id])}
                    onChange={(e) =>
                      setConfirmed((c) => ({ ...c, [action.id]: e.target.checked }))
                    }
                  />
                  I understand this action is non-reversible.
                </label>
              ) : null}
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={busy === action.id}
                  onClick={() => decide(action, "approve")}
                  className="rounded-md bg-accent px-3 py-1 text-sm font-medium text-accent-ink hover:bg-accent disabled:opacity-50"
                >
                  Approve
                </button>
                <button
                  type="button"
                  disabled={busy === action.id}
                  onClick={() => decide(action, "reject")}
                  className="rounded-md border border-border px-3 py-1 text-sm text-ink-muted hover:bg-surface-2 disabled:opacity-50"
                >
                  Reject
                </button>
              </div>
            </div>
          ) : null}
          {error[action.id] ? (
            <p role="alert" className="mt-1 text-xs text-danger">
              {error[action.id]}
            </p>
          ) : null}
        </li>
      ))}
    </ul>
  );
}
