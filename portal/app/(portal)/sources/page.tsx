import { redirect } from "next/navigation";

import { ApiError, getCases, getConnectorsHealth } from "@/lib/api";
import { formatTimestamp } from "@/lib/format";
import { requireSession } from "@/lib/session";
import type { CaseSummary, ConnectorHealth } from "@/lib/types";

import { MiniBars, StatTile, StatusDot } from "@/components/dashboard";
import { EmptyState, ErrorState, Section } from "@/components/ui";

type SP = Record<string, string | string[] | undefined>;
const PAGE = 200;

function last14Days(): string[] {
  const out: string[] = [];
  const now = new Date();
  for (let i = 13; i >= 0; i -= 1) {
    const d = new Date(now);
    d.setDate(now.getDate() - i);
    out.push(d.toISOString().slice(0, 10));
  }
  return out;
}

export default async function SourcesPage({ searchParams }: { searchParams: Promise<SP> }) {
  const { token, principal } = await requireSession();
  const sp = await searchParams;
  const tenant = typeof sp.tenant === "string" ? sp.tenant : undefined;

  if (principal.role === "operator" && !tenant) {
    return (
      <Section title="Sources & telemetry">
        <EmptyState message="Select a tenant from Overview or Tenants to view source health." />
      </Section>
    );
  }
  const tenantParam = principal.role === "operator" ? tenant : null;

  let connectors: ConnectorHealth[];
  let cases: CaseSummary[];
  let total: number;
  let mode = "replay";
  try {
    const health = await getConnectorsHealth(token, tenantParam);
    connectors = health.connectors;
    mode = connectors[0]?.mode ?? "replay";
    const page = await getCases(token, { limit: PAGE }, tenantParam);
    cases = page.items;
    total = page.total;
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    const detail = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load source health" detail={detail} />;
  }

  const totalAlerts = cases.reduce((sum, c) => sum + c.alert_count, 0);
  const byDay = new Map(last14Days().map((d) => [d, 0]));
  for (const c of cases) {
    const k = c.created_at.slice(0, 10);
    if (byDay.has(k)) byDay.set(k, (byDay.get(k) ?? 0) + 1);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-ink">Sources &amp; telemetry</h1>
        <p className="text-sm text-ink-faint">
          What&apos;s flowing in and whether the pipeline is alive · mode: {mode}
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <StatTile label="Connectors" value={connectors.length} hint={`${connectors.filter((c) => c.status === "ok").length} healthy`} />
        <StatTile label="Cases produced" value={total} />
        <StatTile label="Alerts ingested" value={totalAlerts} hint="across recent cases" />
      </div>

      <Section title="Connectors">
        {connectors.length ? (
          <ul className="divide-y divide-border">
            {connectors.map((c) => (
              <li key={c.source} className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <div className="font-medium text-ink">{c.source}</div>
                  <div className="text-xs text-ink-faint">
                    {c.configured ? "configured" : "not configured"} · mode {c.mode} · last pull{" "}
                    {c.last_ingest_at ? formatTimestamp(c.last_ingest_at) : "no recorded ingest yet"}
                  </div>
                </div>
                <StatusDot status={c.status} />
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState message="No connectors reported." />
        )}
      </Section>

      <Section title="Pipeline activity — new cases per day (last 14)">
        <MiniBars
          data={[...byDay.entries()].map(([d, v]) => ({ label: d.slice(5), value: v }))}
          emptyLabel="No cases created in this window."
        />
        <p className="mt-2 text-xs text-ink-faint">
          Per-source volume breakdown and an ingestion time-series are not yet exposed by the API
          (the cockpit shows connector health + overall pipeline activity instead). See VIEWING_GUIDE
          “API gaps”. Asset inventory / internet-facing detection is Stage 2 (separate work).
        </p>
      </Section>
    </div>
  );
}
