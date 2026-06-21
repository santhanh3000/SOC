import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { getAsset, getAssets, getAssetsSummary } from "@/lib/api";
import {
  ExposureBadge,
  ExposureProvenance,
  NewlyExposedBadge,
  sourceLabel,
  StaleBadge,
} from "@/components/exposure";

const BASE = "http://api.internal:8000";

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("ExposureBadge — every claim carries provenance", () => {
  it("labels a confident internet-facing asset and cites the source in its title", () => {
    render(
      <ExposureBadge internetFacing="yes" source="defender_easm" observedAt="2026-06-01T02:00:00Z" />,
    );
    const badge = screen.getByText("Internet-facing");
    expect(badge.getAttribute("title")).toMatch(/Defender EASM/);
  });

  it("renders 'no' as Internal (not a scary red), with a label not just colour", () => {
    render(<ExposureBadge internetFacing="no" source="defender_endpoint" observedAt={null} />);
    expect(screen.getByText("Internal")).toBeInTheDocument();
  });

  it("renders unknown HONESTLY — never as a confident safe", () => {
    render(<ExposureBadge internetFacing="unknown" source="unavailable" observedAt={null} />);
    const badge = screen.getByText("Exposure unknown");
    expect(badge.getAttribute("title")).toMatch(/not inferred/);
    // It must NOT claim the asset is safe/internal.
    expect(screen.queryByText(/Internal|safe/i)).toBeNull();
  });
});

describe("ExposureProvenance — source + freshness on every claim", () => {
  it("shows the source and an observed time", () => {
    render(<ExposureProvenance source="defender_easm" observedAt="2026-06-01T02:00:00Z" />);
    expect(screen.getByText(/per Defender EASM/)).toBeInTheDocument();
    expect(screen.getByText(/observed/)).toBeInTheDocument();
  });

  it("is honest when no posture source is available (no fabricated exposure)", () => {
    render(<ExposureProvenance source="unavailable" observedAt={null} />);
    expect(screen.getByText(/source not available/)).toBeInTheDocument();
  });
});

describe("highlight badges", () => {
  it("flags newly-exposed assets", () => {
    render(<NewlyExposedBadge />);
    expect(screen.getByText(/Newly exposed/)).toBeInTheDocument();
  });

  it("flags stale observations", () => {
    render(<StaleBadge />);
    expect(screen.getByText("stale")).toBeInTheDocument();
  });
});

describe("sourceLabel", () => {
  it("maps provenance codes to readable labels, incl. honest 'not available'", () => {
    expect(sourceLabel("defender_easm")).toBe("Defender EASM");
    expect(sourceLabel("defender_endpoint")).toBe("Defender for Endpoint");
    expect(sourceLabel("unavailable")).toBe("not available");
  });
});

describe("asset API client — API-only", () => {
  beforeEach(() => {
    process.env.API_BASE_URL = BASE;
  });
  afterEach(() => vi.restoreAllMocks());

  it("builds the assets URL with filter + tenant scope + bearer token", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(jsonResponse({ items: [], total: 0, limit: 50, offset: 0 }));
    await getAssets("tok", { internet_facing: "yes", limit: 50 }, "tenant-b");

    const url = new URL(fetchMock.mock.calls[0][0] as string);
    expect(url.origin + url.pathname).toBe(`${BASE}/v1/assets`);
    expect(url.searchParams.get("internet_facing")).toBe("yes");
    expect(url.searchParams.get("tenant_id")).toBe("tenant-b");
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer tok");
  });

  it("only ever calls the configured API base URL (no DB, no third-party)", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockImplementation(async () =>
        jsonResponse({ items: [], total: 0, limit: 50, offset: 0, tenant_id: "t" }),
      );
    await getAssets("t", {}, "t");
    await getAssetsSummary("t", "t");
    await getAsset("t", "a1", "t");
    for (const call of fetchMock.mock.calls) {
      const u = typeof call[0] === "string" ? call[0] : String(call[0]);
      expect(u.startsWith(`${BASE}/v1/`)).toBe(true);
    }
  });
});
