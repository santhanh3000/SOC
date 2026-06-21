import Link from "next/link";
import { redirect } from "next/navigation";

import { ApiError, getAssets, getAssetsSummary } from "@/lib/api";
import { formatTimestamp } from "@/lib/format";
import { requireSession } from "@/lib/session";
import type { AssetSummary, AssetSurfaceSummary } from "@/lib/types";

import { StatTile } from "@/components/dashboard";
import {
  ExposureBadge,
  ExposureProvenance,
  NewlyExposedBadge,
  StaleBadge,
} from "@/components/exposure";
import { Pagination } from "@/components/pagination";
import { EmptyState, ErrorState, Mono, Section } from "@/components/ui";

type SP = Record<string, string | string[] | undefined>;
const PAGE = 200;

export default async function AssetsPage({ searchParams }: { searchParams: Promise<SP> }) {
  const { token, principal } = await requireSession();
  const sp = await searchParams;
  const tenant = typeof sp.tenant === "string" ? sp.tenant : undefined;

  if (principal.role === "operator" && !tenant) {
    return (
      <Section title="Assets & attack surface">
        <EmptyState message="Select a tenant from Overview or Tenants to view its estate." />
      </Section>
    );
  }
  const tenantParam = principal.role === "operator" ? tenant : null;
  const linkSuffix = tenant ? `?tenant=${encodeURIComponent(tenant)}` : "";
  const offset = Math.max(0, Number.parseInt(typeof sp.offset === "string" ? sp.offset : "0", 10) || 0);

  let summary: AssetSurfaceSummary;
  let assets: AssetSummary[];
  let total: number;
  try {
    summary = await getAssetsSummary(token, tenantParam);
    const assetPage = await getAssets(token, { limit: PAGE, offset }, tenantParam);
    assets = assetPage.items;
    total = assetPage.total;
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    const detail = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load the attack surface" detail={detail} />;
  }

  const pageHref = (newOffset: number) => {
    const q = new URLSearchParams();
    if (tenant) q.set("tenant", tenant);
    q.set("offset", String(newOffset));
    return `/assets?${q.toString()}`;
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-ink">Assets &amp; attack surface</h1>
        <p className="text-sm text-ink-faint">
          {summary.last_refreshed_at
            ? `Last refreshed ${formatTimestamp(summary.last_refreshed_at)}`
            : "Not yet refreshed"}{" "}
          ·{" "}
          {summary.exposure_available
            ? "exposure feed available"
            : "exposure feed not available for this tenant"}
        </p>
      </div>

      {summary.total === 0 ? (
        <EmptyState message="No assets ingested yet. Asset inventory is pulled from Microsoft Defender; an operator can trigger a refresh." />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <StatTile label="Assets" value={summary.total} />
            <StatTile
              label="Internet-facing"
              value={summary.internet_facing}
              hint={summary.exposure_available ? undefined : "exposure data unavailable"}
            />
            <StatTile
              label="Newly exposed"
              value={summary.newly_internet_facing}
              hint="recently first seen exposed"
            />
            <StatTile
              label="Exposure unknown"
              value={summary.unknown_exposure}
              hint="no posture data"
            />
          </div>

          {!summary.exposure_available ? (
            <p className="rounded-md border border-warn/30 bg-warn/10 px-3 py-2 text-xs text-warn">
              This tenant has no exposure / EASM feed connected, so internet-facing status is shown
              as <strong>unknown</strong> rather than guessed. Asset inventory is still tracked.
            </p>
          ) : null}

          <Section title="Inventory">
            <ul className="divide-y divide-border">
              {assets.map((a) => (
                <li key={a.id} className="flex flex-col gap-1 py-3 sm:flex-row sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        href={`/assets/${a.id}${linkSuffix}`}
                        className="font-medium text-accent hover:underline"
                      >
                        {a.name}
                      </Link>
                      <span className="text-xs text-ink-faint">{a.asset_type}</span>
                      {a.newly_internet_facing ? <NewlyExposedBadge /> : null}
                      {a.stale ? <StaleBadge /> : null}
                    </div>
                    <div className="mt-0.5 text-xs text-ink-faint">
                      {a.os ? <span>{a.os} · </span> : null}
                      <ExposureProvenance source={a.exposure_source} observedAt={a.exposure_observed_at} />
                    </div>
                    <div className="mt-0.5 text-xs text-ink-faint">
                      pivot: <Mono>{a.source}:{a.source_asset_id}</Mono>
                    </div>
                  </div>
                  <div className="shrink-0 self-start">
                    <ExposureBadge
                      internetFacing={a.internet_facing}
                      source={a.exposure_source}
                      observedAt={a.exposure_observed_at}
                    />
                  </div>
                </li>
              ))}
            </ul>
          </Section>

          <Pagination
            offset={offset}
            count={assets.length}
            total={total}
            pageSize={PAGE}
            hrefFor={pageHref}
          />
        </>
      )}
    </div>
  );
}
