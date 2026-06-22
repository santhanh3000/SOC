import { redirect } from "next/navigation";

import { ApiError, getAudit } from "@/lib/api";
import { formatTimestamp } from "@/lib/format";
import { requireSession } from "@/lib/session";

import { AuditExport } from "@/components/audit-export";
import { Pagination } from "@/components/pagination";
import { EmptyState, ErrorState, Mono, Section } from "@/components/ui";

type SP = Record<string, string | string[] | undefined>;
const PAGE_SIZE = 50;

// Operator-only audit trail (LAUNCH_REVIEW DASH-01 — the nav linked here but no page existed).
// Cross-tenant by default; ?tenant= scopes to one tenant. Every row is the immutable who/what/when
// record the API already keeps; this page is a pure paginated view of it.
export default async function AuditPage({ searchParams }: { searchParams: Promise<SP> }) {
  const { token, principal } = await requireSession();
  if (principal.role !== "operator") {
    // Convenience guard; the API enforces operator-only access regardless.
    return <ErrorState title="Operator only" detail="The audit log is not available to client users." />;
  }
  const sp = await searchParams;
  const tenant = typeof sp.tenant === "string" ? sp.tenant : undefined;
  const offset = Math.max(0, Number.parseInt(typeof sp.offset === "string" ? sp.offset : "0", 10) || 0);

  let page;
  try {
    page = await getAudit(token, { tenant_id: tenant ?? null, limit: PAGE_SIZE, offset });
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    const detail = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load the audit log" detail={detail} />;
  }

  const pageHref = (newOffset: number) => {
    const q = new URLSearchParams();
    if (tenant) q.set("tenant", tenant);
    q.set("offset", String(newOffset));
    return `/audit?${q.toString()}`;
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-ink">Audit log</h1>
        <p className="text-sm text-ink-faint">
          {tenant ? `Tenant: ${tenant}` : "All tenants"} · immutable who/what/when for every
          sensitive action ({page.total} entries)
        </p>
      </div>

      <Section title="Export (compliance)">
        {tenant ? (
          <AuditExport tenantId={tenant} />
        ) : (
          <EmptyState message="Select a tenant (?tenant=…) to export its audit log — export is per-tenant." />
        )}
      </Section>

      <Section title="Trail">
        {page.items.length ? (
          <ul className="divide-y divide-border">
            {page.items.map((entry, i) => (
              <li key={`${entry.occurred_at}-${i}`} className="space-y-0.5 py-2.5 text-sm">
                <div className="flex flex-wrap items-baseline gap-x-2">
                  <span className="font-mono text-xs text-ink-faint">
                    {formatTimestamp(entry.occurred_at)}
                  </span>
                  <span className="font-medium text-ink">{entry.action.replace(/_/g, " ")}</span>
                  {entry.target ? <Mono>{entry.target}</Mono> : null}
                </div>
                <div className="text-xs text-ink-faint">
                  {entry.tenant_id} · by {entry.actor}
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState message="No audit entries yet." />
        )}
      </Section>

      <Pagination
        offset={offset}
        count={page.items.length}
        total={page.total}
        pageSize={PAGE_SIZE}
        hrefFor={pageHref}
      />
    </div>
  );
}
