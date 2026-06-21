import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AiToggle } from "@/components/ai-toggle";
import type { AiMode } from "@/lib/types";

// Specific provider/model IDENTITIES that must NEVER appear in the client AI surface (capability
// language only — DASHBOARD_FINISH §1, CLAUDE.md §7). Generic words like "provider" are allowed in
// prose; what we forbid is naming WHICH provider/model runs.
const VENDOR_TOKENS = [
  "claude",
  "anthropic",
  "azure",
  "openai",
  "copilot",
  "microsoft",
  "self_hosted",
  "self-hosted",
  "sonnet",
  "gpt",
];

function mode(over: Partial<AiMode> = {}): AiMode {
  return { tenant_id: "acme-corp", enabled: false, tier: "standard", configurable: true, ...over };
}

describe("AiToggle", () => {
  afterEach(() => vi.restoreAllMocks());

  it("shows capability copy with NO provider or model name", () => {
    const { container } = render(<AiToggle tenantId="acme-corp" initial={mode({ enabled: true, tier: "ai_assisted" })} />);
    const text = (container.textContent ?? "").toLowerCase();
    for (const token of VENDOR_TOKENS) {
      expect(text).not.toContain(token);
    }
    // It DOES speak in capability terms.
    expect(text).toContain("ai-powered investigation");
  });

  it("PUTs only an enabled boolean to the BFF — never a provider field", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify({ enabled: true, tier: "ai_assisted" }), { status: 200 }));
    render(<AiToggle tenantId="acme-corp" initial={mode()} />);

    fireEvent.click(screen.getByRole("switch"));
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/tenants/acme-corp/ai");
    const body = JSON.parse((init as RequestInit).body as string);
    expect(body).toEqual({ enabled: true }); // exactly this — no provider/model/destination keys
    expect(Object.keys(body)).toEqual(["enabled"]);
  });

  it("reflects the server's resulting state (switch flips on)", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ enabled: true, tier: "ai_assisted" }), { status: 200 }),
    );
    render(<AiToggle tenantId="acme-corp" initial={mode()} />);
    const sw = screen.getByRole("switch");
    expect(sw).toHaveAttribute("aria-checked", "false");
    fireEvent.click(sw);
    await waitFor(() => expect(sw).toHaveAttribute("aria-checked", "true"));
  });

  it("disables the switch and explains when AI isn't configured by the operator", () => {
    render(<AiToggle tenantId="acme-corp" initial={mode({ configurable: false })} />);
    expect(screen.getByRole("switch")).toBeDisabled();
    expect(screen.getByText(/isn.t set up for your tenant yet/i)).toBeInTheDocument();
  });

  it("surfaces an API error", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ error: { message: "Cannot access another tenant." } }), { status: 403 }),
    );
    render(<AiToggle tenantId="acme-corp" initial={mode()} />);
    fireEvent.click(screen.getByRole("switch"));
    expect(await screen.findByRole("alert")).toHaveTextContent("Cannot access another tenant.");
  });
});
