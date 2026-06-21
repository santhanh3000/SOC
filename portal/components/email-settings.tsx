"use client";

// Client-facing email-alert settings. A tenant configures WHERE its findings are emailed (a service
// desk / ITSM queue and its SOC staff), the severity that triggers an email, and the per-channel
// on/off + flood caps. The residency-sensitive bits (transport + external-egress grant) are shown
// read-only to clients and editable only by operators — the API enforces this regardless of the UI
// (a client can never redirect where its data egresses, CLAUDE.md §7, §10).

import { useState } from "react";

import { PRODUCT_NAME } from "@/lib/brand";
import type { EmailConfig } from "@/lib/types";

import { Button, cn, Pill } from "@/components/ui";

const SEVERITIES = ["informational", "low", "medium", "high", "critical"] as const;

function parseEmails(text: string): string[] {
  return text
    .split(/[\s,;]+/)
    .map((value) => value.trim())
    .filter(Boolean);
}

function Toggle({
  checked,
  disabled,
  onChange,
  label,
}: {
  checked: boolean;
  disabled?: boolean;
  onChange: (next: boolean) => void;
  label: string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className={cn(
        "relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60 disabled:cursor-not-allowed disabled:opacity-50",
        checked ? "bg-accent" : "bg-surface-3",
      )}
    >
      <span
        aria-hidden
        className={cn(
          "inline-block h-4 w-4 transform rounded-full shadow transition-transform duration-200",
          checked ? "translate-x-6 bg-accent-ink" : "translate-x-1 bg-ink",
        )}
      />
    </button>
  );
}

const inputClass =
  "mt-1 w-full rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm text-ink outline-none transition placeholder:text-ink-faint focus:border-accent/60 focus:ring-2 focus:ring-accent/25";

export function EmailSettings({
  tenantId,
  initial,
  isOperator,
}: {
  tenantId: string;
  initial: EmailConfig;
  isOperator: boolean;
}) {
  const [serviceDeskEmail, setServiceDeskEmail] = useState(initial.service_desk_email ?? "");
  const [serviceDeskEnabled, setServiceDeskEnabled] = useState(initial.service_desk_enabled);
  const [staffText, setStaffText] = useState(initial.soc_staff_emails.join(", "));
  const [staffEnabled, setStaffEnabled] = useState(initial.staff_enabled);
  const [threshold, setThreshold] = useState(initial.severity_threshold);
  const [maxPerHour, setMaxPerHour] = useState(initial.max_emails_per_hour);
  const [digestThreshold, setDigestThreshold] = useState(initial.digest_threshold);
  const [transport, setTransport] = useState(initial.transport);
  const [allowEgress, setAllowEgress] = useState(initial.allow_external_egress);
  const [residencyPermitted, setResidencyPermitted] = useState(initial.residency_permitted);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  async function save() {
    setBusy(true);
    setError(null);
    setSaved(false);
    const body: Record<string, unknown> = {
      service_desk_email: serviceDeskEmail.trim() || null,
      service_desk_enabled: serviceDeskEnabled,
      soc_staff_emails: parseEmails(staffText),
      staff_enabled: staffEnabled,
      severity_threshold: threshold,
      max_emails_per_hour: maxPerHour,
      digest_threshold: digestThreshold,
    };
    if (isOperator) {
      body.transport = transport;
      body.allow_external_egress = allowEgress;
    }
    const res = await fetch(`/api/tenants/${encodeURIComponent(tenantId)}/email-config`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = (await res.json().catch(() => null)) as EmailConfig | { detail?: string; error?: { message?: string } } | null;
    setBusy(false);
    if (res.ok && data && "tenant_id" in data) {
      setServiceDeskEmail(data.service_desk_email ?? "");
      setServiceDeskEnabled(data.service_desk_enabled);
      setStaffText(data.soc_staff_emails.join(", "));
      setStaffEnabled(data.staff_enabled);
      setThreshold(data.severity_threshold);
      setMaxPerHour(data.max_emails_per_hour);
      setDigestThreshold(data.digest_threshold);
      setTransport(data.transport);
      setAllowEgress(data.allow_external_egress);
      setResidencyPermitted(data.residency_permitted);
      setSaved(true);
      return;
    }
    const message =
      (data && "detail" in data && data.detail) ||
      (data && "error" in data && data.error?.message) ||
      "Could not save email settings.";
    setError(String(message));
  }

  const anyEnabled = serviceDeskEnabled || staffEnabled;

  return (
    <div className="space-y-5">
      <p className="text-sm text-ink-muted">
        When an investigation completes and a case meets your severity threshold, {PRODUCT_NAME} can
        email the finding to your own intake addresses so it lands in your existing workflow. Nothing
        is sent unless you turn a channel on below.
      </p>

      {/* Service desk channel */}
      <div className="rounded-lg border border-border bg-surface-2 p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <p className="text-sm font-medium text-ink">Service desk</p>
            <p className="mt-0.5 text-xs text-ink-faint">
              A ticket-friendly email to your ITSM intake address (severity in the subject line).
            </p>
          </div>
          <Toggle
            checked={serviceDeskEnabled}
            onChange={setServiceDeskEnabled}
            label="Enable service-desk emails"
          />
        </div>
        <label className="mt-3 block">
          <span className="text-xs font-medium text-ink-muted">Service desk email</span>
          <input
            type="email"
            value={serviceDeskEmail}
            onChange={(e) => setServiceDeskEmail(e.target.value)}
            placeholder="servicedesk@yourcompany.com"
            className={inputClass}
          />
        </label>
      </div>

      {/* SOC staff channel */}
      <div className="rounded-lg border border-border bg-surface-2 p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <p className="text-sm font-medium text-ink">SOC / security staff</p>
            <p className="mt-0.5 text-xs text-ink-faint">
              A richer email (timeline, evidence, ATT&amp;CK) to your security team.
            </p>
          </div>
          <Toggle checked={staffEnabled} onChange={setStaffEnabled} label="Enable staff emails" />
        </div>
        <label className="mt-3 block">
          <span className="text-xs font-medium text-ink-muted">
            Staff emails (comma or space separated)
          </span>
          <textarea
            value={staffText}
            onChange={(e) => setStaffText(e.target.value)}
            placeholder="soc@yourcompany.com, oncall@yourcompany.com"
            rows={2}
            className={inputClass}
          />
        </label>
      </div>

      {/* Threshold + flood caps */}
      <div className="grid gap-4 sm:grid-cols-3">
        <label className="block">
          <span className="text-xs font-medium text-ink-muted">Notify at or above</span>
          <select
            value={threshold}
            onChange={(e) => setThreshold(e.target.value)}
            className={inputClass}
          >
            {SEVERITIES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="text-xs font-medium text-ink-muted">Max emails / hour</span>
          <input
            type="number"
            min={1}
            max={1000}
            value={maxPerHour}
            onChange={(e) => setMaxPerHour(Number(e.target.value))}
            className={inputClass}
          />
        </label>
        <label className="block">
          <span className="text-xs font-medium text-ink-muted">Digest above (cases)</span>
          <input
            type="number"
            min={1}
            max={1000}
            value={digestThreshold}
            onChange={(e) => setDigestThreshold(Number(e.target.value))}
            className={inputClass}
          />
        </label>
      </div>
      <p className="text-xs text-ink-faint">
        A burst of alerts collapses into a single digest rather than flooding your inbox.
      </p>

      {/* Residency / transport — operator-editable; read-only context for clients */}
      <div className="rounded-lg border border-border bg-surface-2 p-4">
        <p className="text-sm font-medium text-ink">Delivery &amp; residency</p>
        {isOperator ? (
          <div className="mt-3 space-y-3">
            <label className="block">
              <span className="text-xs font-medium text-ink-muted">Transport</span>
              <select
                value={transport}
                onChange={(e) => setTransport(e.target.value)}
                className={inputClass}
              >
                <option value="mock">mock (captured — no real send)</option>
                <option value="smtp">smtp (live relay)</option>
              </select>
            </label>
            <div className="flex items-center justify-between gap-4">
              <span className="text-xs text-ink-muted">
                Allow outbound email to leave to an external relay (residency grant)
              </span>
              <Toggle
                checked={allowEgress}
                onChange={setAllowEgress}
                label="Allow external email egress"
              />
            </div>
          </div>
        ) : (
          <p className="mt-1 text-xs text-ink-faint">
            How email is delivered and whether it may leave to an external relay are configured by
            your {PRODUCT_NAME} operator (data residency, CLAUDE.md §7).
          </p>
        )}
        <div className="mt-3 flex items-center gap-2">
          <span className="text-xs uppercase tracking-[0.12em] text-ink-faint">Residency</span>
          <Pill tone={residencyPermitted ? "accent" : "warn"}>
            {residencyPermitted ? "egress permitted" : "external egress blocked"}
          </Pill>
        </div>
        {anyEnabled && !residencyPermitted ? (
          <p className="mt-2 rounded-md bg-warn/10 px-3 py-2 text-xs text-warn ring-1 ring-warn/20">
            A channel is on, but this tenant&apos;s residency does not permit external email — sends
            will be blocked until an operator grants egress. Nothing leaves in the meantime.
          </p>
        ) : null}
      </div>

      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
      {saved ? (
        <p role="status" className="text-sm text-ok">
          Saved.
        </p>
      ) : null}

      <Button variant="primary" onClick={save} disabled={busy}>
        {busy ? "Saving…" : "Save email settings"}
      </Button>
    </div>
  );
}
