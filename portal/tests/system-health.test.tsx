import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SystemHealthBanner } from "@/components/system-health";
import type { SystemHealth } from "@/lib/types";

function health(over: Partial<SystemHealth> = {}): SystemHealth {
  return {
    status: "ok",
    generated_at: "2026-06-05T00:00:00Z",
    database: { status: "ok", reachable: true, latency_ms: 3, circuit: "closed" },
    scheduler: { enabled: false, status: "ok", jobs: [] },
    connectors: { status: "ok", total: 2, unhealthy: [] },
    open_alerts: [],
    ...over,
  };
}

describe("SystemHealthBanner", () => {
  it("reads as all-operational when everything is healthy", () => {
    render(<SystemHealthBanner health={health()} />);
    expect(screen.getByText(/all systems operational/i)).toBeInTheDocument();
    expect(screen.getByText("Database")).toBeInTheDocument();
    expect(screen.getByText("Connectors")).toBeInTheDocument();
  });

  it("surfaces a down database as degraded — never quietly green", () => {
    render(
      <SystemHealthBanner
        health={health({
          status: "down",
          database: { status: "down", reachable: false, latency_ms: null, circuit: "open" },
        })}
      />,
    );
    expect(screen.queryByText(/all systems operational/i)).toBeNull();
    expect(screen.getAllByText("down").length).toBeGreaterThan(0); // overall + DB chip
  });

  it("lists open operator alerts with their occurrence count", () => {
    render(
      <SystemHealthBanner
        health={health({
          status: "degraded",
          connectors: {
            status: "degraded",
            total: 2,
            unhealthy: [
              {
                tenant_id: "acme",
                source: "azure_sentinel",
                status: "down",
                consecutive_failures: 3,
                last_success_at: null,
              },
            ],
          },
          open_alerts: [
            {
              kind: "connector_down",
              tenant_id: "acme",
              source: "azure_sentinel",
              severity: "critical",
              summary: "Sentinel down for acme",
              occurrences: 3,
              last_seen_at: null,
            },
          ],
        })}
      />,
    );
    expect(screen.getByText(/Sentinel down for acme/)).toBeInTheDocument();
    expect(screen.getByText("×3")).toBeInTheDocument();
    expect(screen.getByText("1 unhealthy")).toBeInTheDocument();
  });
});
