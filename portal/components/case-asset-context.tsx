// Inline asset/exposure context on a case (DASHBOARD-S2): when a case touches a known device, show
// its internet-facing status WITH source + freshness, so an analyst sees "this affected host is an
// internet-facing server — per Defender EASM, observed 2h ago" without leaving the case. API-only:
// it reads the same /v1/assets the Attack-Surface view uses and matches by hostname. Renders nothing
// when no case entity maps to a known asset (so it never clutters an unrelated case).

import Link from "next/link";

import { getAssets } from "@/lib/api";
import type { Entity } from "@/lib/types";

import { ExposureBadge, ExposureProvenance, NewlyExposedBadge } from "@/components/exposure";
import { Section } from "@/components/ui";

const HOST_TYPES = new Set(["host", "asset"]);
const PAGE = 200;

export async function CaseAssetContext({
  token,
  tenantParam,
  entities,
  linkSuffix,
}: {
  token: string;
  tenantParam: string | null;
  entities: Entity[];
  linkSuffix: string;
}) {
  const hostNames = new Set(
    entities.filter((e) => HOST_TYPES.has(e.type)).map((e) => e.value.toLowerCase()),
  );
  if (hostNames.size === 0) return null;

  let assets;
  try {
    assets = (await getAssets(token, { limit: PAGE }, tenantParam)).items;
  } catch {
    return null; // asset context is best-effort; never break the case view
  }
  const matched = assets.filter((a) => hostNames.has(a.name.toLowerCase()));
  if (matched.length === 0) return null;

  return (
    <Section title="Asset exposure context">
      <ul className="divide-y divide-border">
        {matched.map((a) => (
          <li key={a.id} className="flex flex-col gap-1 py-2 sm:flex-row sm:justify-between">
            <div className="min-w-0">
              <Link
                href={`/assets/${a.id}${linkSuffix}`}
                className="font-medium text-accent hover:underline"
              >
                {a.name}
              </Link>{" "}
              <span className="text-xs text-ink-faint">{a.asset_type}</span>
              <div className="mt-0.5">
                <ExposureProvenance source={a.exposure_source} observedAt={a.exposure_observed_at} />
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-2 self-start">
              {a.newly_internet_facing ? <NewlyExposedBadge /> : null}
              <ExposureBadge
                internetFacing={a.internet_facing}
                source={a.exposure_source}
                observedAt={a.exposure_observed_at}
              />
            </div>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-ink-faint">
        Exposure is reported from Microsoft posture data with its source + observation time — never
        inferred.
      </p>
    </Section>
  );
}
