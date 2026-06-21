// Two deliberately-distinct dashboards, chosen by role: a calm client "window" (own tenant) vs a
// dense operator "control plane" (cross-tenant). NOT one layout with a switcher — different jobs,
// different chrome, one shared design system. Isolation is enforced by the API/RLS; this is the
// matching UX (CLAUDE.md §10).

import type { ReactNode } from "react";

import { ClientShell } from "@/components/client-shell";
import { OperatorShell } from "@/components/operator-shell";
import type { Principal } from "@/lib/jwt";

export function Shell({
  principal,
  tenant,
  children,
}: {
  principal: Principal;
  tenant?: string | null;
  children: ReactNode;
}) {
  if (principal.role === "operator") {
    return (
      <OperatorShell principal={principal} tenant={tenant}>
        {children}
      </OperatorShell>
    );
  }
  return <ClientShell principal={principal}>{children}</ClientShell>;
}
