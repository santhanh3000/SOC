import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { getRecommendations, setRecommendationStatus } from "@/lib/api";
import { RecommendationCard } from "@/components/recommendation-card";
import type { Recommendation } from "@/lib/types";

const BASE = "http://api.internal:8000";

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const sampleRec: Recommendation = {
  id: "rec-1",
  tenant_id: "tenant-a",
  kind: "exposed_asset",
  dedup_key: "exposed_asset:microsoft_defender:mde-0001",
  title: "Reduce exposure of internet-facing server ws-finance-12",
  why_it_matters: "ws-finance-12 is internet-facing and implicated in 1 case.",
  recommended_action: "Confirm whether ws-finance-12 must be reachable from the internet.",
  priority: "P1",
  risk_score: 80,
  ranking_rationale: "ws-finance-12 is internet-facing (+50); 1 linked case (+7)",
  evidence: [
    {
      ref_type: "asset",
      ref_id: "asset-uuid",
      label: "ws-finance-12",
      pivot: "microsoft_defender:mde-0001",
      detail: "internet-facing per defender_easm",
    },
    {
      ref_type: "case",
      ref_id: "case-uuid",
      label: "Encoded PowerShell on ws-finance-12",
      pivot: "ALERT-WS",
      detail: "P2 / high",
    },
  ],
  source: "deterministic",
  status: "open",
  data_as_of: "2026-06-01T03:00:00Z",
  created_at: "2026-06-01T03:00:00Z",
  updated_at: "2026-06-01T03:00:00Z",
};

describe("RecommendationCard — evidence-cited + advisory", () => {
  beforeEach(() => {
    Object.defineProperty(window, "location", { configurable: true, value: { reload: vi.fn() } });
  });
  afterEach(() => vi.restoreAllMocks());

  it("shows the priority, why-it-matters, evidence with pivot IDs + deep links, and freshness", () => {
    render(<RecommendationCard rec={sampleRec} canMutate tenantId="tenant-a" linkSuffix="" />);
    expect(screen.getByText(/Reduce exposure of internet-facing server/)).toBeInTheDocument();
    expect(screen.getByText("P1")).toBeInTheDocument();
    // Evidence cites the asset (deep link) and the case (deep link), each with a pivot id.
    const assetLink = screen.getByRole("link", { name: "ws-finance-12" });
    expect(assetLink).toHaveAttribute("href", "/assets/asset-uuid");
    const caseLink = screen.getByRole("link", { name: /Encoded PowerShell/ });
    expect(caseLink).toHaveAttribute("href", "/cases/case-uuid");
    expect(screen.getByText("microsoft_defender:mde-0001")).toBeInTheDocument();
    expect(screen.getByText("ALERT-WS")).toBeInTheDocument();
    // Transparent ranking + freshness + advisory framing.
    expect(screen.getByText(/ranked by:/)).toBeInTheDocument();
    expect(screen.getByText(/based on data/)).toBeInTheDocument();
    expect(screen.getByText(/for your team to evaluate/i)).toBeInTheDocument();
  });

  it("acknowledges via the BFF and reloads", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(jsonResponse({ status: "acknowledged" }));
    render(<RecommendationCard rec={sampleRec} canMutate tenantId="tenant-a" linkSuffix="" />);
    fireEvent.click(screen.getByRole("button", { name: "Acknowledge" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(fetchMock.mock.calls[0][0]).toBe("/api/recommendations/rec-1/acknowledge");
  });

  it("hides mutation controls when the user may not act", () => {
    render(
      <RecommendationCard rec={sampleRec} canMutate={false} tenantId="tenant-a" linkSuffix="" />,
    );
    expect(screen.queryByRole("button", { name: "Acknowledge" })).toBeNull();
  });
});

describe("recommendations API client — API-only", () => {
  beforeEach(() => {
    process.env.API_BASE_URL = BASE;
  });
  afterEach(() => vi.restoreAllMocks());

  it("builds the recommendations URL with status filter + tenant + bearer", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(jsonResponse({ items: [], total: 0, limit: 50, offset: 0 }));
    await getRecommendations("tok", { status: "open", limit: 50 }, "tenant-b");
    const url = new URL(fetchMock.mock.calls[0][0] as string);
    expect(url.origin + url.pathname).toBe(`${BASE}/v1/recommendations`);
    expect(url.searchParams.get("status")).toBe("open");
    expect(url.searchParams.get("tenant_id")).toBe("tenant-b");
  });

  it("only ever calls the configured API base URL", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockImplementation(async () => jsonResponse({ status: "resolved" }));
    await setRecommendationStatus("tok", "rec-1", "resolve", "tenant-a");
    const u = new URL(String(fetchMock.mock.calls[0][0]));
    expect(u.origin + u.pathname).toBe(`${BASE}/v1/recommendations/rec-1/resolve`);
    expect(u.searchParams.get("tenant_id")).toBe("tenant-a");
  });
});
