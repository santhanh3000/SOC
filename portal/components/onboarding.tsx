"use client";

// Operator onboarding wizard (A4). Stands up a tenant entirely through the API: create the tenant,
// store connector credentials (encrypted at rest — write-only, the form clears them and only a
// MASKED confirmation comes back), set the judgement provider, and provision a client user. No
// secret is ever rendered back or logged; clients never see any of this (CLAUDE.md §7, §10).

import { useState } from "react";

import { Button, cn, Pill } from "@/components/ui";

const SOURCES = [
  { value: "azure_sentinel", label: "Azure Sentinel" },
  { value: "aws_securityhub", label: "AWS Security Hub" },
];
const PROVIDERS = [
  { value: "none", label: "None (deterministic only)" },
  { value: "claude", label: "Claude (Anthropic)" },
  { value: "azure_openai", label: "Azure OpenAI" },
  { value: "security_copilot", label: "Microsoft Security Copilot" },
  { value: "self_hosted", label: "Self-hosted" },
];
const ROLES = [
  { value: "client", label: "Client — read-only" },
  { value: "client_approver", label: "Client approver" },
];

const fieldClass =
  "w-full rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm text-ink outline-none transition placeholder:text-ink-faint focus:border-accent/60 focus:ring-2 focus:ring-accent/25";

function Status({ ok, err }: { ok?: string | null; err?: string | null }) {
  if (err)
    return (
      <p role="alert" className="text-xs text-danger">
        {err}
      </p>
    );
  if (ok)
    return (
      <p role="status" className="text-xs text-ok">
        ✓ {ok}
      </p>
    );
  return null;
}

export function Onboarding() {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<Record<string, string | null>>({});
  const [ok, setOk] = useState<Record<string, string | null>>({});

  const [tenantId, setTenantId] = useState("");
  const [name, setName] = useState("");
  const [created, setCreated] = useState<string | null>(null);

  const [source, setSource] = useState("azure_sentinel");
  const [residency, setResidency] = useState("");
  const [rows, setRows] = useState<{ field: string; value: string }[]>([{ field: "", value: "" }]);
  const [credMeta, setCredMeta] = useState<{ key_fields: string[]; fingerprint: string } | null>(
    null,
  );

  const [provider, setProvider] = useState("none");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("client");

  async function call(
    key: string,
    url: string,
    method: string,
    body: unknown,
    onOk: (data: Record<string, unknown> | null) => void,
  ) {
    setBusy(key);
    setErr((e) => ({ ...e, [key]: null }));
    setOk((o) => ({ ...o, [key]: null }));
    const res = await fetch(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => null);
    setBusy(null);
    if (res.ok) onOk(data);
    else setErr((e) => ({ ...e, [key]: data?.error?.message ?? data?.detail ?? "Request failed." }));
  }

  return (
    <div className="rounded-2xl border border-border bg-surface panel-sheen">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-center justify-between gap-3 px-5 py-4 text-left"
      >
        <span>
          <span className="text-sm font-semibold text-ink">Onboard a tenant</span>
          <span className="ml-2 text-xs text-ink-faint">
            create · connect a source · set AI · add a user
          </span>
        </span>
        <span aria-hidden className="text-ink-faint">
          {open ? "▾" : "▸"}
        </span>
      </button>

      {open ? (
        <div className="space-y-6 border-t border-border px-5 py-5">
          {/* Step 1 — create tenant */}
          <section className="space-y-2">
            <div className="flex items-center gap-2">
              <Pill tone={created ? "ok" : "accent"}>1</Pill>
              <h3 className="text-sm font-semibold text-ink">Create tenant</h3>
            </div>
            <form
              className="grid gap-2 sm:grid-cols-[1fr_1fr_auto]"
              onSubmit={(e) => {
                e.preventDefault();
                void call(
                  "create",
                  "/api/tenants",
                  "POST",
                  { tenant_id: tenantId.trim(), name: name.trim() },
                  (data) => {
                    setCreated((data?.id as string) ?? tenantId.trim());
                    setOk((o) => ({ ...o, create: `Tenant “${data?.name ?? name}” created.` }));
                  },
                );
              }}
            >
              <input
                className={fieldClass}
                placeholder="tenant-id (slug)"
                aria-label="Tenant id"
                value={tenantId}
                onChange={(e) => setTenantId(e.target.value)}
                disabled={!!created}
                required
              />
              <input
                className={fieldClass}
                placeholder="Display name"
                aria-label="Tenant name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                disabled={!!created}
                required
              />
              <Button type="submit" variant="primary" disabled={busy === "create" || !!created}>
                {created ? "Created" : busy === "create" ? "Creating…" : "Create"}
              </Button>
            </form>
            <Status ok={ok.create} err={err.create} />
          </section>

          {/* Steps 2–4 unlock once the tenant exists */}
          <fieldset
            disabled={!created}
            className={cn("space-y-6", !created && "pointer-events-none opacity-50")}
          >
            {/* Step 2 — connector credentials */}
            <section className="space-y-2">
              <div className="flex items-center gap-2">
                <Pill tone={credMeta ? "ok" : "muted"}>2</Pill>
                <h3 className="text-sm font-semibold text-ink">Connect a source</h3>
                <span className="text-xs text-ink-faint">secrets encrypted at rest</span>
              </div>
              <form
                className="space-y-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!created) return;
                  const credentials: Record<string, string> = {};
                  for (const r of rows) {
                    if (r.field.trim() && r.value) credentials[r.field.trim()] = r.value;
                  }
                  void call(
                    "creds",
                    `/api/tenants/${encodeURIComponent(created)}/connectors/${encodeURIComponent(source)}`,
                    "PUT",
                    { residency: residency.trim() || "unspecified", credentials },
                    (data) => {
                      setCredMeta({
                        key_fields: (data?.key_fields as string[]) ?? [],
                        fingerprint: (data?.fingerprint as string) ?? "",
                      });
                      setRows([{ field: "", value: "" }]); // wipe secret values from the form
                      setOk((o) => ({ ...o, creds: "Credentials stored, encrypted at rest." }));
                    },
                  );
                }}
              >
                <div className="grid gap-2 sm:grid-cols-2">
                  <select
                    className={fieldClass}
                    aria-label="Source"
                    value={source}
                    onChange={(e) => setSource(e.target.value)}
                  >
                    {SOURCES.map((s) => (
                      <option key={s.value} value={s.value}>
                        {s.label}
                      </option>
                    ))}
                  </select>
                  <input
                    className={fieldClass}
                    placeholder="Residency (e.g. uk, eu) — optional"
                    aria-label="Residency"
                    value={residency}
                    onChange={(e) => setResidency(e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  {rows.map((r, i) => (
                    <div key={i} className="grid gap-2 sm:grid-cols-2">
                      <input
                        className={fieldClass}
                        placeholder="field name (e.g. client_secret)"
                        aria-label={`Credential field ${i + 1} name`}
                        value={r.field}
                        onChange={(e) =>
                          setRows((rs) =>
                            rs.map((x, j) => (j === i ? { ...x, field: e.target.value } : x)),
                          )
                        }
                      />
                      <input
                        className={`${fieldClass} font-mono`}
                        type="password"
                        autoComplete="off"
                        placeholder="value (write-only)"
                        aria-label={`Credential field ${i + 1} value`}
                        value={r.value}
                        onChange={(e) =>
                          setRows((rs) =>
                            rs.map((x, j) => (j === i ? { ...x, value: e.target.value } : x)),
                          )
                        }
                      />
                    </div>
                  ))}
                  <button
                    type="button"
                    onClick={() => setRows((rs) => [...rs, { field: "", value: "" }])}
                    className="text-xs font-medium text-accent hover:underline"
                  >
                    + add field
                  </button>
                </div>
                <Button type="submit" variant="secondary" disabled={busy === "creds"}>
                  {busy === "creds" ? "Storing…" : "Store credentials"}
                </Button>
              </form>
              {credMeta ? (
                <p className="rounded-md bg-surface-2 px-3 py-2 text-xs text-ink-muted ring-1 ring-border">
                  Stored fields:{" "}
                  {credMeta.key_fields.length
                    ? credMeta.key_fields.map((f) => (
                        <code key={f} className="mr-1 font-mono text-ink">
                          {f}
                        </code>
                      ))
                    : "—"}
                  <span className="ml-1">
                    · fingerprint <code className="font-mono text-ink">{credMeta.fingerprint}</code>.
                    Values are never shown again.
                  </span>
                </p>
              ) : null}
              <Status ok={ok.creds} err={err.creds} />
            </section>

            {/* Step 3 — provider */}
            <section className="space-y-2">
              <div className="flex items-center gap-2">
                <Pill tone={ok.provider ? "ok" : "muted"}>3</Pill>
                <h3 className="text-sm font-semibold text-ink">Set the AI provider</h3>
                <span className="text-xs text-ink-faint">decides residency</span>
              </div>
              <form
                className="flex flex-wrap items-center gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!created) return;
                  void call(
                    "provider",
                    `/api/tenants/${encodeURIComponent(created)}/provider`,
                    "PUT",
                    { provider },
                    (data) => {
                      const dest = (data?.data_destination as string) ?? "none";
                      setOk((o) => ({ ...o, provider: `Provider set — data destination: ${dest}.` }));
                    },
                  );
                }}
              >
                <select
                  className={`${fieldClass} max-w-xs`}
                  aria-label="Judgement provider"
                  value={provider}
                  onChange={(e) => setProvider(e.target.value)}
                >
                  {PROVIDERS.map((p) => (
                    <option key={p.value} value={p.value}>
                      {p.label}
                    </option>
                  ))}
                </select>
                <Button type="submit" variant="secondary" disabled={busy === "provider"}>
                  {busy === "provider" ? "Saving…" : "Set provider"}
                </Button>
              </form>
              <Status ok={ok.provider} err={err.provider} />
            </section>

            {/* Step 4 — provision a user */}
            <section className="space-y-2">
              <div className="flex items-center gap-2">
                <Pill tone={ok.user ? "ok" : "muted"}>4</Pill>
                <h3 className="text-sm font-semibold text-ink">Provision a client user</h3>
              </div>
              <form
                className="grid gap-2 sm:grid-cols-[1fr_auto_auto]"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!created) return;
                  void call(
                    "user",
                    `/api/tenants/${encodeURIComponent(created)}/users`,
                    "POST",
                    { email: email.trim(), role },
                    () => {
                      setOk((o) => ({ ...o, user: `Invited ${email.trim()} as ${role}.` }));
                      setEmail("");
                    },
                  );
                }}
              >
                <input
                  className={fieldClass}
                  type="email"
                  placeholder="user@client.com"
                  aria-label="User email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
                <select
                  className={fieldClass}
                  aria-label="User role"
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                >
                  {ROLES.map((r) => (
                    <option key={r.value} value={r.value}>
                      {r.label}
                    </option>
                  ))}
                </select>
                <Button type="submit" variant="secondary" disabled={busy === "user"}>
                  {busy === "user" ? "Adding…" : "Add user"}
                </Button>
              </form>
              <Status ok={ok.user} err={err.user} />
            </section>
          </fieldset>

          <p className="text-xs text-ink-faint">
            Connector secrets are encrypted at rest and never returned to the portal or shown to a
            client — only field names and a fingerprint are echoed for confirmation.
          </p>
        </div>
      ) : null}
    </div>
  );
}
