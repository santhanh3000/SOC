import { redirect } from "next/navigation";

import { ApiError, getRecommendations } from "@/lib/api";
import { PRODUCT_NAME } from "@/lib/brand";
import { requireSession } from "@/lib/session";
import type { Recommendation } from "@/lib/types";

import { RecommendationCard } from "@/components/recommendation-card";
import { EmptyState, ErrorState, Section } from "@/components/ui";

type SP = Record<string, string | string[] | undefined>;
const PAGE = 200;

export default async function PosturePage({ searchParams }: { searchParams: Promise<SP> }) {
  const { token, principal } = await requireSession();
  const sp = await searchParams;
  const tenant = typeof sp.tenant === "string" ? sp.tenant : undefined;

  if (principal.role === "operator" && !tenant) {
    return (
      <Section title="Posture recommendations">
        <EmptyState message="Select a tenant from Overview or Tenants to view its recommendations." />
      </Section>
    );
  }
  const tenantParam = principal.role === "operator" ? tenant : null;
  const linkSuffix = tenant ? `?tenant=${encodeURIComponent(tenant)}` : "";

  let recs: Recommendation[];
  let total: number;
  try {
    const page = await getRecommendations(token, { limit: PAGE }, tenantParam);
    recs = page.items;
    total = page.total;
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    const detail = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load recommendations" detail={detail} />;
  }

  const open = recs.filter((r) => r.status === "open");
  const handled = recs.filter((r) => r.status !== "open");

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-ink">Posture recommendations</h1>
        <p className="text-sm text-ink-faint">
          Evidence-grounded suggestions derived from your own cases and assets — each cites the
          finding behind it. Advisory only; nothing here is executed.
        </p>
      </div>

      {recs.length === 0 ? (
        <EmptyState
          message={`No recommendations right now. ${PRODUCT_NAME} only advises what your own data evidences — when there's not enough signal, it says so rather than inventing generic checklist items.`}
        />
      ) : (
        <>
          {total > recs.length ? (
            <p className="rounded-md border border-warn/30 bg-warn/10 px-3 py-2 text-xs text-warn">
              Showing the first {recs.length} of {total} recommendations (highest-risk first).
            </p>
          ) : null}
          <div className="space-y-3">
            {open.map((rec) => (
              <RecommendationCard
                key={rec.id}
                rec={rec}
                canMutate
                tenantId={tenantParam ?? null}
                linkSuffix={linkSuffix}
              />
            ))}
          </div>
          {handled.length ? (
            <Section title="Acknowledged / resolved">
              <div className="space-y-3">
                {handled.map((rec) => (
                  <RecommendationCard
                    key={rec.id}
                    rec={rec}
                    canMutate
                    tenantId={tenantParam ?? null}
                    linkSuffix={linkSuffix}
                  />
                ))}
              </div>
            </Section>
          ) : null}
        </>
      )}
    </div>
  );
}
