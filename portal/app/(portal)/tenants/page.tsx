import Link from "next/link";
import { redirect } from "next/navigation";

import { ApiError, getTenantProvider, getTenants } from "@/lib/api";
import { requireSession } from "@/lib/session";
import type { ProviderConfig } from "@/lib/types";

import { Onboarding } from "@/components/onboarding";
import { ProviderToggle } from "@/components/provider-toggle";
import { EmptyState, ErrorState, Mono, Pill, Section } from "@/components/ui";

export default async function TenantsPage() {
  const { token, principal } = await requireSession();
  if (principal.role !== "operator") {
    // Convenience guard; the API also enforces operator-only access.
    return <ErrorState title="Operator only" detail="This view is not available to client users." />;
  }

  let tenants;
  let tenantsTotal = 0;
  try {
    const page = await getTenants(token, { limit: 200 });
    tenants = page.items;
    tenantsTotal = page.total;
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/logout");
    const detailMsg = err instanceof ApiError ? err.message : "Unexpected error.";
    return <ErrorState title="Could not load tenants" detail={detailMsg} />;
  }

  const providers = await Promise.all(
    tenants.map(async (t): Promise<ProviderConfig | null> => {
      try {
        return await getTenantProvider(token, t.id);
      } catch {
        return null;
      }
    }),
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-ink">Tenants &amp; onboarding</h1>
        <p className="text-sm text-ink-faint">
          Stand up a tenant and control its judgement provider. Connector secrets are encrypted at
          rest and never shown to clients.
        </p>
      </div>

      <Onboarding />

      {tenantsTotal > tenants.length ? (
        <p className="rounded-md border border-warn/30 bg-warn/10 px-3 py-2 text-xs text-warn">
          Showing the first {tenants.length} of {tenantsTotal} tenants.
        </p>
      ) : null}

      <Section title="Tenants">
        {tenants.length ? (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-border text-sm">
              <thead className="bg-surface-2 text-left text-xs uppercase tracking-wide text-ink-faint">
                <tr>
                  <th scope="col" className="px-3 py-2 font-medium">
                    Tenant
                  </th>
                  <th scope="col" className="px-3 py-2 font-medium">
                    AI
                  </th>
                  <th scope="col" className="px-3 py-2 font-medium">
                    Data destination
                  </th>
                  <th scope="col" className="px-3 py-2 font-medium">
                    Judgement provider (configured)
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {tenants.map((t, i) => {
                  const cfg = providers[i];
                  const aiOn = (cfg?.provider ?? "none") !== "none";
                  return (
                    <tr key={t.id} className="hover:bg-surface-2">
                      <td className="px-3 py-2 align-top">
                        <Link
                          href={`/overview?tenant=${encodeURIComponent(t.id)}`}
                          className="font-medium text-accent hover:underline"
                        >
                          {t.name}
                        </Link>
                        <div className="text-xs text-ink-faint">
                          <Mono>{t.id}</Mono>
                        </div>
                      </td>
                      <td className="px-3 py-2 align-top">
                        <Pill tone={aiOn ? "accent" : "muted"}>
                          <span aria-hidden>{aiOn ? "✦" : "○"}</span>
                          {aiOn ? "on" : "off"}
                        </Pill>
                      </td>
                      <td className="px-3 py-2 align-top text-ink-muted">
                        {cfg?.data_destination ?? "—"}
                      </td>
                      <td className="px-3 py-2">
                        {/* The toggle sets the AI provider IDENTITY (preserved across on/off). */}
                        <ProviderToggle
                          tenantId={t.id}
                          current={cfg?.configured_provider ?? cfg?.provider ?? "none"}
                        />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState message="No tenants yet — onboard one above." />
        )}
      </Section>
    </div>
  );
}
