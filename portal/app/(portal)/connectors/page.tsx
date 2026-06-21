import { redirect } from "next/navigation";

import { ApiError, getConnectorsHealth } from "@/lib/api";
import { formatTimestamp } from "@/lib/format";
import { requireSession } from "@/lib/session";

import { EmptyState, ErrorState, Section } from "@/components/ui";

type SP = Record<string, string | string[] | undefined>;

export default async function ConnectorsPage({ searchParams }: { searchParams: Promise<SP> }) {
  const { token, principal } = await requireSession();
  const sp = await searchParams;
  const tenant = typeof sp.tenant === "string" ? sp.tenant : undefined;

  if (principal.role === "operator" && !tenant) {
    return (
      <Section title="Connector health">
        <EmptyState message="Select a tenant from the Tenants page to view connector health." />
      </Section>
    );
  }
  const tenantParam = principal.role === "operator" ? tenant : null;

  let health;
  try {
    health = await getConnectorsHealth(token, tenantParam);
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    const detailMsg = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load connector health" detail={detailMsg} />;
  }

  return (
    <Section title={`Connector health — ${health.tenant_id}`}>
      {health.connectors.length ? (
        <ul className="divide-y divide-border">
          {health.connectors.map((c) => (
            <li key={c.source} className="flex items-center justify-between py-3">
              <div>
                <div className="font-medium text-ink">{c.source}</div>
                <div className="text-xs text-ink-faint">
                  mode: {c.mode} · last ingest: {formatTimestamp(c.last_ingest_at)}
                </div>
              </div>
              <span
                className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${
                  c.status === "ok"
                    ? "bg-ok/10 text-ok ring-ok/30"
                    : "bg-warn/10 text-warn ring-warn/40"
                }`}
              >
                {c.status}
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <EmptyState message="No connectors reported." />
      )}
    </Section>
  );
}
