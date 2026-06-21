import Link from "next/link";
import { redirect } from "next/navigation";

import {
  ApiError,
  countCases,
  getAudit,
  getCases,
  getConnectorsHealth,
  getSystemHealth,
  getTenants,
} from "@/lib/api";
import { requireSession } from "@/lib/session";
import type { CaseSummary, ConnectorHealth, Priority, SystemHealth } from "@/lib/types";

import { PriorityBadge, SeverityBadge, StatusBadge } from "@/components/badges";
import { MiniBars, StatTile, StatusDot } from "@/components/dashboard";
import { FleetTable, type FleetRow } from "@/components/fleet-table";
import { Recommendations } from "@/components/recommendations";
import { SystemHealthBanner } from "@/components/system-health";
import { EmptyState, ErrorState, Section } from "@/components/ui";

type SP = Record<string, string | string[] | undefined>;

const PRIORITIES: Priority[] = ["P1", "P2", "P3", "P4"];
const HIGH = new Set(["P1", "P2"]);
const PAGE = 200; // trend/status are derived from the most-recent N cases (a documented bound)

function dayKey(iso: string): string {
  return iso.slice(0, 10);
}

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

async function TenantOverview({
  token,
  tenant,
  isOperator,
}: {
  token: string;
  tenant: string | null;
  isOperator: boolean;
}) {
  // tenant === null → client (API derives tenant); a string → operator viewing that tenant.
  const tenantParam = isOperator ? tenant : null;
  const linkSuffix = tenant ? `?tenant=${encodeURIComponent(tenant)}` : "";

  let priorityCounts: Record<string, number>;
  let recent: CaseSummary[];
  let connectors: ConnectorHealth[];
  let total: number;
  try {
    const counts = await Promise.all(
      PRIORITIES.map((p) => countCases(token, { priority: p }, tenantParam)),
    );
    priorityCounts = Object.fromEntries(PRIORITIES.map((p, i) => [p, counts[i]]));
    const page = await getCases(token, { limit: PAGE }, tenantParam);
    recent = page.items;
    total = page.total;
    connectors = (await getConnectorsHealth(token, tenantParam)).connectors;
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    const detail = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load the overview" detail={detail} />;
  }

  // Trend (most-recent N), status mix, needs-attention — derived from the cases page.
  const byDay = new Map(last14Days().map((d) => [d, 0]));
  const statusMix = new Map<string, number>();
  for (const c of recent) {
    const k = dayKey(c.created_at);
    if (byDay.has(k)) byDay.set(k, (byDay.get(k) ?? 0) + 1);
    statusMix.set(c.status, (statusMix.get(c.status) ?? 0) + 1);
  }
  const needsAttention = recent
    .filter((c) => HIGH.has(c.priority ?? "") && c.status !== "closed")
    .slice(0, 8);
  const healthy = connectors.filter((c) => c.status === "ok").length;

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-xl font-semibold text-ink">Command centre</h1>
          <p className="text-sm text-ink-faint">
            {tenant ? `Tenant: ${tenant}` : "Your security operations at a glance"} · {total} cases
          </p>
        </div>
        <Link href={`/cases${linkSuffix}`} className="text-sm font-medium text-accent hover:underline">
          All cases →
        </Link>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {PRIORITIES.map((p) => (
          <StatTile
            key={p}
            tone={p}
            label={`${p} cases`}
            value={priorityCounts[p]}
            href={`/cases?priority=${p}${tenant ? `&tenant=${encodeURIComponent(tenant)}` : ""}`}
          />
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Section title="New cases — last 14 days">
          <MiniBars
            data={[...byDay.entries()].map(([d, v]) => ({ label: d.slice(5), value: v }))}
            emptyLabel="No cases created in this window."
          />
          {total > PAGE ? (
            <p className="mt-2 text-xs text-ink-faint">
              Trend covers the {PAGE} most recent cases (per-day aggregation is not yet an API
              endpoint — see VIEWING_GUIDE “API gaps”).
            </p>
          ) : null}
        </Section>

        <Section title="Status mix">
          {statusMix.size ? (
            <ul className="flex flex-wrap gap-2">
              {[...statusMix.entries()].map(([s, n]) => (
                <li key={s} className="flex items-center gap-1.5">
                  <StatusBadge status={s as CaseSummary["status"]} />
                  <span className="text-sm tabular-nums text-ink-muted">{n}</span>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState message="No cases yet." />
          )}
        </Section>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Section
          title="Source health"
          actions={
            <Link href={`/sources${linkSuffix}`} className="text-xs text-accent hover:underline">
              details →
            </Link>
          }
        >
          <p className="mb-2 text-sm text-ink-muted">
            {healthy}/{connectors.length} connectors healthy.
          </p>
          <ul className="space-y-1">
            {connectors.map((c) => (
              <li key={c.source} className="flex items-center justify-between text-sm">
                <span className="font-medium text-ink">{c.source}</span>
                <StatusDot status={c.status} />
              </li>
            ))}
          </ul>
        </Section>

        <Section title="Recommendations">
          <Recommendations connectors={connectors} />
        </Section>
      </div>

      <Section title="Needs attention (P1 / P2, open)">
        {needsAttention.length ? (
          <ul className="divide-y divide-border">
            {needsAttention.map((c) => (
              <li key={c.id} className="flex items-center justify-between gap-3 py-2">
                <Link
                  href={`/cases/${c.id}${linkSuffix}`}
                  className="truncate font-medium text-accent hover:underline"
                >
                  {c.title}
                </Link>
                <span className="flex shrink-0 items-center gap-2">
                  <PriorityBadge priority={c.priority} />
                  <SeverityBadge severity={c.severity} />
                  <StatusBadge status={c.status} />
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState message="No open high-priority cases right now." />
        )}
      </Section>
    </div>
  );
}

async function OperatorTenantSummary({ token }: { token: string }) {
  let tenants;
  let tenantsTotal = 0;
  try {
    const tenantPage = await getTenants(token, { limit: 200 });
    tenants = tenantPage.items;
    tenantsTotal = tenantPage.total;
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    const detail = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load tenants" detail={detail} />;
  }
  // Build a fleet row per tenant: case load, open P1/P2, connector health, last activity. Each call
  // is independently fault-tolerant so one tenant's hiccup never blanks the whole fleet — but a
  // failure is COUNTED and surfaced, never silently rendered as a healthy zero (DASH-03).
  const failedTenants = new Set<string>();
  const rows: FleetRow[] = await Promise.all(
    tenants.map(async (t): Promise<FleetRow> => {
      const fail = <T,>(fallback: T): T => {
        failedTenants.add(t.id);
        return fallback;
      };
      const [total, p1, p2, connectors, lastActivity] = await Promise.all([
        countCases(token, {}, t.id).catch(() => fail(0)),
        countCases(token, { priority: "P1" }, t.id).catch(() => fail(0)),
        countCases(token, { priority: "P2" }, t.id).catch(() => fail(0)),
        getConnectorsHealth(token, t.id)
          .then((r) => r.connectors)
          .catch((): ConnectorHealth[] => fail([])),
        getAudit(token, { tenant_id: t.id, limit: 1 })
          .then((p) => p.items[0]?.occurred_at ?? null)
          .catch(() => fail<string | null>(null)),
      ]);
      const connectorsTotal = connectors.length;
      const connectorsHealthy = connectors.filter((c) => c.status === "ok").length;
      const connectorStatus =
        connectorsTotal === 0 || connectorsHealthy === 0
          ? "unconfigured"
          : connectorsHealthy < connectorsTotal
            ? "degraded"
            : "healthy";
      return {
        id: t.id,
        name: t.name,
        total,
        p1,
        p2,
        connectorsHealthy,
        connectorsTotal,
        connectorStatus,
        lastActivity,
      };
    }),
  );

  const fleetP1 = rows.reduce((acc, r) => acc + r.p1, 0);
  const needing = rows.filter((r) => r.p1 > 0 || r.connectorStatus !== "healthy").length;

  // OwlSOC's own health (best-effort — the fleet must never blank because the health probe hiccuped).
  let systemHealth: SystemHealth | null = null;
  try {
    systemHealth = await getSystemHealth(token);
  } catch {
    systemHealth = null;
  }

  return (
    <div className="space-y-5">
      {systemHealth ? <SystemHealthBanner health={systemHealth} /> : null}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-ink">Fleet — all tenants</h1>
          <p className="text-sm text-ink-faint">
            {rows.length} tenants · {fleetP1} open P1 across the fleet · {needing} need attention
          </p>
        </div>
        <Link href="/tenants" className="text-sm font-medium text-accent hover:underline">
          Tenants &amp; onboarding →
        </Link>
      </div>
      {tenantsTotal > rows.length ? (
        <p className="rounded-md border border-warn/30 bg-warn/10 px-3 py-2 text-xs text-warn">
          Showing the first {rows.length} of {tenantsTotal} tenants.
        </p>
      ) : null}
      {failedTenants.size ? (
        <p className="rounded-md border border-warn/30 bg-warn/10 px-3 py-2 text-xs text-warn">
          Stats for {failedTenants.size} tenant{failedTenants.size === 1 ? "" : "s"} could not be
          fully loaded ({[...failedTenants].slice(0, 5).join(", ")}
          {failedTenants.size > 5 ? ", …" : ""}) — their zeros may be incomplete, not healthy.
        </p>
      ) : null}
      {rows.length ? (
        <FleetTable rows={rows} />
      ) : (
        <EmptyState message="No tenants yet — onboard one from Tenants & onboarding." />
      )}
    </div>
  );
}

export default async function OverviewPage({ searchParams }: { searchParams: Promise<SP> }) {
  const { token, principal } = await requireSession();
  const sp = await searchParams;
  const isOperator = principal.role === "operator";
  const tenant = typeof sp.tenant === "string" ? sp.tenant : undefined;

  if (isOperator && !tenant) {
    return <OperatorTenantSummary token={token} />;
  }
  return <TenantOverview token={token} tenant={tenant ?? null} isOperator={isOperator} />;
}
