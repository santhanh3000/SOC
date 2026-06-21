import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  ApiError,
  fetchReportPdf,
  getAlert,
  getCase,
  getCaseReport,
  getCases,
  getConnectorsHealth,
  getTenantProvider,
  getTenants,
} from "@/lib/api";

const BASE = "http://api.internal:8000";

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("api client", () => {
  beforeEach(() => {
    process.env.API_BASE_URL = BASE;
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("builds the cases URL with filters, pagination and tenant scope + bearer token", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(jsonResponse({ items: [], total: 0, limit: 25, offset: 50 }));
    await getCases("tok", { status: "open", priority: "P1", limit: 25, offset: 50 }, "tenant-b");

    const url = new URL(fetchMock.mock.calls[0][0] as string);
    expect(url.origin + url.pathname).toBe(`${BASE}/v1/cases`);
    expect(url.searchParams.get("status")).toBe("open");
    expect(url.searchParams.get("priority")).toBe("P1");
    expect(url.searchParams.get("limit")).toBe("25");
    expect(url.searchParams.get("offset")).toBe("50");
    expect(url.searchParams.get("tenant_id")).toBe("tenant-b");

    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer tok");
  });

  it("throws ApiError carrying the API error envelope on non-2xx", async () => {
    // fresh Response per call (a Response body is single-use).
    vi.spyOn(globalThis, "fetch").mockImplementation(async () =>
      jsonResponse({ error: { type: "http_error", message: "Case not found." } }, 404),
    );
    const err = await getCase("tok", "missing").catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 404, type: "http_error", message: "Case not found." });
  });

  it("ONLY ever calls the configured API base URL — no DB, no third-party network", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const u = typeof input === "string" ? input : String(input);
      if (u.includes("/report/render")) {
        return new Response(new Uint8Array([0x25]), { status: 200 });
      }
      return jsonResponse({
        items: [],
        total: 0,
        limit: 50,
        offset: 0,
        tenant_id: "t",
        connectors: [],
        provider: "none",
        data_destination: "none",
        allowed_destinations: ["none"],
        timeout_seconds: 20,
      });
    });

    await getCases("t");
    await getCase("t", "c1");
    await getCaseReport("t", "c1");
    await getAlert("t", "a1");
    await getConnectorsHealth("t");
    await getTenants("t");
    await getTenantProvider("t", "tenant-a");
    await fetchReportPdf("t", "c1");

    expect(fetchMock).toHaveBeenCalled();
    for (const call of fetchMock.mock.calls) {
      const u = typeof call[0] === "string" ? call[0] : String(call[0]);
      expect(u.startsWith(`${BASE}/v1/`)).toBe(true);
    }
  });
});
