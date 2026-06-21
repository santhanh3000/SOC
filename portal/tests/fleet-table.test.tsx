import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FleetTable, type FleetRow } from "@/components/fleet-table";

const ROWS: FleetRow[] = [
  {
    id: "acme-corp",
    name: "Acme Corp",
    total: 12,
    p1: 2,
    p2: 1,
    connectorsHealthy: 2,
    connectorsTotal: 2,
    connectorStatus: "healthy",
    lastActivity: "2026-06-05T09:30:00Z",
  },
  {
    id: "globex",
    name: "Globex",
    total: 4,
    p1: 0,
    p2: 0,
    connectorsHealthy: 0,
    connectorsTotal: 1,
    connectorStatus: "unconfigured",
    lastActivity: null,
  },
  {
    id: "initech",
    name: "Initech",
    total: 7,
    p1: 0,
    p2: 0,
    connectorsHealthy: 1,
    connectorsTotal: 1,
    connectorStatus: "healthy",
    lastActivity: "2026-06-04T10:00:00Z",
  },
];

const tenantOrder = () =>
  screen
    .getAllByRole("link")
    .map((a) => a.textContent)
    .filter((t) => t && !t.includes("/")); // tenant-name links only

describe("FleetTable", () => {
  it("links each tenant to its scoped overview", () => {
    render(<FleetTable rows={ROWS} />);
    expect(screen.getByRole("link", { name: "Acme Corp" })).toHaveAttribute(
      "href",
      "/overview?tenant=acme-corp",
    );
  });

  it("filters by name/id", () => {
    render(<FleetTable rows={ROWS} />);
    fireEvent.change(screen.getByLabelText("Filter tenants"), { target: { value: "globex" } });
    expect(screen.getByRole("link", { name: "Globex" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Acme Corp" })).toBeNull();
  });

  it("'needs attention' keeps only open-P1 or unhealthy tenants", () => {
    render(<FleetTable rows={ROWS} />);
    fireEvent.click(screen.getByRole("button", { name: /Needs attention/ }));
    expect(screen.getByRole("link", { name: "Acme Corp" })).toBeInTheDocument(); // P1 > 0
    expect(screen.getByRole("link", { name: "Globex" })).toBeInTheDocument(); // unconfigured
    expect(screen.queryByRole("link", { name: "Initech" })).toBeNull(); // healthy, no P1
  });

  it("sorts by a column header (P1 desc by default; Cases toggles order)", () => {
    render(<FleetTable rows={ROWS} />);
    // Default sort: P1 desc → Acme(2) first.
    expect(tenantOrder()[0]).toBe("Acme Corp");
    // Sort by Cases (desc): 12, 7, 4 → Acme, Initech, Globex.
    fireEvent.click(screen.getByRole("button", { name: "Sort by Cases" }));
    expect(tenantOrder()).toEqual(["Acme Corp", "Initech", "Globex"]);
    // Toggle to asc: 4, 7, 12 → Globex, Initech, Acme.
    fireEvent.click(screen.getByRole("button", { name: "Sort by Cases" }));
    expect(tenantOrder()).toEqual(["Globex", "Initech", "Acme Corp"]);
  });
});
