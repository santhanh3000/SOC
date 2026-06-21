import Link from "next/link";
import { notFound, redirect } from "next/navigation";

import { ApiError, getAsset } from "@/lib/api";
import { formatTimestamp } from "@/lib/format";
import { requireSession } from "@/lib/session";
import type { AssetDetail } from "@/lib/types";

import { PriorityBadge, SeverityBadge, StatusBadge } from "@/components/badges";
import {
  ExposureBadge,
  NewlyExposedBadge,
  sourceLabel,
  StaleBadge,
} from "@/components/exposure";
import { EmptyState, KeyValue, Mono, Section } from "@/components/ui";

type SP = Record<string, string | string[] | undefined>;

export default async function AssetDetailPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<SP>;
}) {
  const { token, principal } = await requireSession();
  const { id } = await params;
  const sp = await searchParams;
  const tenant = typeof sp.tenant === "string" ? sp.tenant : undefined;
  const tenantParam = principal.role === "operator" ? tenant : null;
  const linkSuffix = tenant ? `?tenant=${encodeURIComponent(tenant)}` : "";

  let asset: AssetDetail;
  try {
    asset = await getAsset(token, id, tenantParam);
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  }

  const e = asset.exposure;
  return (
    <div className="space-y-6">
      <div>
        <Link href={`/assets${linkSuffix}`} className="text-sm text-accent hover:underline">
          ← Attack surface
        </Link>
        <div className="mt-1 flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold text-ink">{asset.name}</h1>
          <span className="text-sm text-ink-faint">{asset.asset_type}</span>
          <ExposureBadge
            internetFacing={e.internet_facing}
            source={e.source}
            observedAt={e.observed_at}
          />
          {asset.newly_internet_facing ? <NewlyExposedBadge /> : null}
          {asset.stale ? <StaleBadge /> : null}
        </div>
      </div>

      <Section title="Exposure (with provenance)">
        <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <KeyValue label="Internet-facing">{e.internet_facing}</KeyValue>
          <KeyValue label="Source">{sourceLabel(e.source)}</KeyValue>
          <KeyValue label="Observed">
            {e.observed_at ? formatTimestamp(e.observed_at) : "—"}
          </KeyValue>
          <KeyValue label="Exposure level">{e.exposure_level ?? "—"}</KeyValue>
          <KeyValue label="Exposure score">{e.exposure_score ?? "—"}</KeyValue>
          <KeyValue label="First seen exposed">
            {asset.first_internet_facing_at ? formatTimestamp(asset.first_internet_facing_at) : "—"}
          </KeyValue>
        </dl>
        {e.source === "unavailable" ? (
          <p className="mt-3 text-xs text-warn">
            No posture source asserted exposure for this asset — shown as <strong>unknown</strong>,
            not inferred.
          </p>
        ) : null}
        {Array.isArray(e.details?.ports) && e.details.ports.length ? (
          <p className="mt-3 text-xs text-ink-faint">
            Open ports (per source): {(e.details.ports as number[]).join(", ")}
          </p>
        ) : null}
      </Section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Section title="Asset">
          <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <KeyValue label="OS">{asset.os ?? "—"}</KeyValue>
            <KeyValue label="Role">{asset.role ?? "—"}</KeyValue>
            <KeyValue label="Owner">{asset.owner ?? "—"}</KeyValue>
            <KeyValue label="Health">{asset.health ?? "—"}</KeyValue>
            <KeyValue label="Last seen">
              {asset.last_seen ? formatTimestamp(asset.last_seen) : "—"}
            </KeyValue>
            <KeyValue label="Refreshed">{formatTimestamp(asset.observed_at)}</KeyValue>
            <KeyValue label="Tags">{asset.tags.length ? asset.tags.join(", ") : "—"}</KeyValue>
            <KeyValue label="Pivot ID">
              <Mono>
                {asset.source}:{asset.source_asset_id}
              </Mono>
            </KeyValue>
          </dl>
        </Section>

        <Section title="Related cases">
          {asset.related_cases.length ? (
            <ul className="divide-y divide-border">
              {asset.related_cases.map((c) => (
                <li key={c.id} className="flex items-center justify-between gap-2 py-2">
                  <Link
                    href={`/cases/${c.id}${linkSuffix}`}
                    className="truncate text-sm font-medium text-accent hover:underline"
                  >
                    {c.title}
                  </Link>
                  <span className="flex shrink-0 items-center gap-1.5">
                    <PriorityBadge priority={c.priority} />
                    <SeverityBadge severity={c.severity} />
                    <StatusBadge status={c.status} />
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState message="No cases reference this asset." />
          )}
        </Section>
      </div>

      <Section title="Exposure history">
        {asset.exposure_history.length ? (
          <ul className="space-y-2">
            {asset.exposure_history.map((h, i) => (
              <li key={i} className="flex items-center justify-between text-sm">
                <span className="text-ink-muted">
                  became <strong>{h.internet_facing}</strong> · per {sourceLabel(h.exposure_source)}
                </span>
                <span className="text-xs text-ink-faint">
                  {h.recorded_at ? formatTimestamp(h.recorded_at) : "—"}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState message="No recorded exposure changes." />
        )}
      </Section>
    </div>
  );
}
