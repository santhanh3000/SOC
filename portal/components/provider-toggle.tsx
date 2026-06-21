"use client";

// Operator-only control to change a tenant's judgement provider (the Axis-2 toggle). The dropdown
// posts to the BFF, which relays to the API — the API is the authority (operator-only + audited +
// residency-bound). On success the page reloads so the new provider/destination is reflected.

import { useState } from "react";

const PROVIDERS: { value: string; label: string }[] = [
  { value: "none", label: "None (deterministic only)" },
  { value: "claude", label: "Claude (Anthropic)" },
  { value: "azure_openai", label: "Azure OpenAI" },
  { value: "security_copilot", label: "Microsoft Security Copilot" },
  { value: "self_hosted", label: "Self-hosted" },
];

export function ProviderToggle({
  tenantId,
  current,
}: {
  tenantId: string;
  current: string | null;
}) {
  const [value, setValue] = useState(current ?? "none");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    setBusy(true);
    setError(null);
    const res = await fetch(`/api/tenants/${encodeURIComponent(tenantId)}/provider`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ provider: value }),
    });
    if (res.ok) {
      window.location.reload();
      return;
    }
    const data = await res.json().catch(() => null);
    setError(data?.error?.message ?? data?.detail ?? "Could not change provider.");
    setBusy(false);
  }

  return (
    <div className="flex items-center gap-2">
      <select
        aria-label={`Judgement provider for ${tenantId}`}
        value={value}
        disabled={busy}
        onChange={(e) => setValue(e.target.value)}
        className="rounded-md border border-border px-2 py-1 text-sm"
      >
        {PROVIDERS.map((p) => (
          <option key={p.value} value={p.value}>
            {p.label}
          </option>
        ))}
      </select>
      <button
        type="button"
        disabled={busy || value === (current ?? "none")}
        onClick={save}
        className="rounded-md bg-surface px-2.5 py-1 text-sm font-medium text-accent-ink hover:bg-surface-2 disabled:opacity-40"
      >
        {busy ? "Saving…" : "Save"}
      </button>
      {error ? (
        <span role="alert" className="text-xs text-danger">
          {error}
        </span>
      ) : null}
    </div>
  );
}
