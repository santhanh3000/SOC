"use client";

// Compliance export control for the immutable audit log. It downloads via the BFF proxy
// (/api/audit/export), which attaches the httpOnly session token server-side; the API enforces
// tenant scope (a client only ever gets its OWN tenant) and role (operator/approver) and audits the
// export itself. This control only picks format + date range and surfaces busy/error state.

import { useState } from "react";

import { Button } from "@/components/ui";

const inputClass =
  "mt-1 w-full rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm text-ink outline-none transition focus:border-accent/60 focus:ring-2 focus:ring-accent/25";

export function AuditExport({ tenantId }: { tenantId?: string | null }) {
  const [format, setFormat] = useState<"csv" | "json">("csv");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  async function download() {
    setBusy(true);
    setError(null);
    setDone(false);
    try {
      const q = new URLSearchParams({ format });
      if (start) q.set("start", start);
      if (end) q.set("end", end);
      if (tenantId) q.set("tenant", tenantId);
      const res = await fetch(`/api/audit/export?${q.toString()}`);
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        setError(data?.error?.message ?? `Export failed (${res.status}).`);
        return;
      }
      const blob = await res.blob();
      const disposition = res.headers.get("content-disposition") ?? "";
      const match = /filename="?([^"]+)"?/.exec(disposition);
      const filename = match?.[1] ?? `owlsoc-audit.${format}`;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      setDone(true);
    } catch {
      setError("Could not reach the export service. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      <p className="text-sm text-ink-muted">
        Download your tenant&apos;s immutable audit log for compliance reporting. The export is
        tenant-scoped, reflects the log exactly, and is itself recorded as an audit event.
      </p>
      <div className="grid gap-4 sm:grid-cols-3">
        <label className="block">
          <span className="text-xs font-medium text-ink-muted">Format</span>
          <select
            value={format}
            onChange={(e) => setFormat(e.target.value === "json" ? "json" : "csv")}
            className={inputClass}
          >
            <option value="csv">CSV</option>
            <option value="json">JSON</option>
          </select>
        </label>
        <label className="block">
          <span className="text-xs font-medium text-ink-muted">From (optional)</span>
          <input type="date" value={start} onChange={(e) => setStart(e.target.value)} className={inputClass} />
        </label>
        <label className="block">
          <span className="text-xs font-medium text-ink-muted">To (optional)</span>
          <input type="date" value={end} onChange={(e) => setEnd(e.target.value)} className={inputClass} />
        </label>
      </div>
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
      {done && !error ? (
        <p role="status" className="text-sm text-ok">
          Export downloaded.
        </p>
      ) : null}
      <Button variant="primary" onClick={download} disabled={busy}>
        {busy ? "Preparing export…" : "Download audit log"}
      </Button>
    </div>
  );
}
