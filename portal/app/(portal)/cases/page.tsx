import Link from "next/link";
import { redirect } from "next/navigation";

import { ApiError, getCases, getTenants } from "@/lib/api";
import { requireSession } from "@/lib/session";
import type { CaseStatus, Priority, Severity } from "@/lib/types";

import { CasesTable } from "@/components/cases-table";
import { EmptyState, ErrorState, Section } from "@/components/ui";

const PAGE_SIZE = 25;
const STATUSES: CaseStatus[] = [
  "new",
  "open",
  "triaged",
  "needs_confirmation",
  "investigating",
  "escalated",
  "closed",
];
const PRIORITIES: Priority[] = ["P1", "P2", "P3", "P4"];
const SEVERITIES: Severity[] = ["critical", "high", "medium", "low", "informational"];

type SP = Record<string, string | string[] | undefined>;

function one(sp: SP, key: string): string | undefined {
  const value = sp[key];
  return Array.isArray(value) ? value[0] : value;
}

export default async function CasesPage({ searchParams }: { searchParams: Promise<SP> }) {
  const { principal, token } = await requireSession();
  const sp = await searchParams;
  const isOperator = principal.role === "operator";
  const selectedTenant = one(sp, "tenant");
  const tenantParam = isOperator ? selectedTenant : null; // null => API derives from client token

  // Operators must choose a tenant before reading scoped data (mirrors the API's requirement).
  if (isOperator && !selectedTenant) {
    let tenantLinks: { id: string; name: string }[] = [];
    try {
      tenantLinks = (await getTenants(token, { limit: 200 })).items;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) redirect("/logout");
      // An API outage is an ERROR, not "no tenants" (DASH-04) — never mask it as an empty state.
      const detail = err instanceof ApiError ? err.message : "Unexpected error.";
      return <ErrorState title="Could not load tenants" detail={detail} />;
    }
    return (
      <Section title="Select a tenant">
        {tenantLinks.length ? (
          <ul className="space-y-1 text-sm">
            {tenantLinks.map((t) => (
              <li key={t.id}>
                <Link
                  href={`/cases?tenant=${encodeURIComponent(t.id)}`}
                  className="text-accent hover:underline"
                >
                  {t.name} ({t.id})
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState message="No tenants available." />
        )}
      </Section>
    );
  }

  const status = one(sp, "status");
  const priority = one(sp, "priority");
  const severity = one(sp, "severity");
  const offset = Math.max(0, Number.parseInt(one(sp, "offset") ?? "0", 10) || 0);

  let page;
  try {
    page = await getCases(
      token,
      { status, priority, severity, limit: PAGE_SIZE, offset },
      tenantParam,
    );
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    const detail = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load cases" detail={detail} />;
  }

  const hrefFor = (id: string) =>
    `/cases/${id}${selectedTenant ? `?tenant=${encodeURIComponent(selectedTenant)}` : ""}`;
  const baseQuery = new URLSearchParams();
  if (status) baseQuery.set("status", status);
  if (priority) baseQuery.set("priority", priority);
  if (severity) baseQuery.set("severity", severity);
  if (selectedTenant) baseQuery.set("tenant", selectedTenant);
  const pageHref = (newOffset: number) => {
    const q = new URLSearchParams(baseQuery);
    q.set("offset", String(newOffset));
    return `/cases?${q.toString()}`;
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-ink">Cases</h1>
        <span className="text-sm text-ink-faint">{page.total} total</span>
      </div>

      <form method="get" className="flex flex-wrap items-end gap-3 rounded-lg border border-border bg-surface p-3">
        {selectedTenant ? <input type="hidden" name="tenant" value={selectedTenant} /> : null}
        <FilterSelect name="status" label="Status" value={status} options={STATUSES} />
        <FilterSelect name="priority" label="Priority" value={priority} options={PRIORITIES} />
        <FilterSelect name="severity" label="Severity" value={severity} options={SEVERITIES} />
        <button type="submit" className="rounded-md bg-surface px-3 py-1.5 text-sm font-medium text-accent-ink hover:bg-surface-2">
          Apply
        </button>
        <Link href={`/cases${selectedTenant ? `?tenant=${encodeURIComponent(selectedTenant)}` : ""}`} className="text-sm text-ink-faint hover:underline">
          Reset
        </Link>
      </form>

      <CasesTable items={page.items} hrefFor={hrefFor} />

      <div className="flex items-center justify-between text-sm">
        <span className="text-ink-faint">
          {page.items.length ? `${offset + 1}–${offset + page.items.length}` : "0"} of {page.total}
        </span>
        <div className="flex gap-2">
          {offset > 0 ? (
            <Link href={pageHref(Math.max(0, offset - PAGE_SIZE))} className="rounded border border-border px-2 py-1 hover:bg-surface-2">
              Previous
            </Link>
          ) : null}
          {offset + PAGE_SIZE < page.total ? (
            <Link href={pageHref(offset + PAGE_SIZE)} className="rounded border border-border px-2 py-1 hover:bg-surface-2">
              Next
            </Link>
          ) : null}
        </div>
      </div>
    </div>
  );
}

function FilterSelect({
  name,
  label,
  value,
  options,
}: {
  name: string;
  label: string;
  value: string | undefined;
  options: string[];
}) {
  return (
    <label className="flex flex-col gap-1 text-xs font-medium text-ink-muted">
      {label}
      <select name={name} defaultValue={value ?? ""} className="rounded-md border border-border px-2 py-1 text-sm text-ink">
        <option value="">Any</option>
        {options.map((opt) => (
          <option key={opt} value={opt}>
            {opt}
          </option>
        ))}
      </select>
    </label>
  );
}
