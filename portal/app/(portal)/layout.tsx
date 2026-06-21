import { requireSession } from "@/lib/session";

import { Shell } from "@/components/shell";

export default async function PortalLayout({ children }: { children: React.ReactNode }) {
  const { principal } = await requireSession();
  return (
    <Shell principal={principal} tenant={principal.tenantId}>
      {children}
    </Shell>
  );
}
