import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProviderToggle } from "@/components/provider-toggle";

describe("ProviderToggle", () => {
  beforeEach(() => {
    Object.defineProperty(window, "location", {
      configurable: true,
      value: { reload: vi.fn() },
    });
  });
  afterEach(() => vi.restoreAllMocks());

  it("Save is disabled until the provider is changed", () => {
    render(<ProviderToggle tenantId="acme-corp" current="none" />);
    expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  });

  it("PUTs the selected provider to the BFF route", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify({ provider: "claude" }), { status: 200 }));
    render(<ProviderToggle tenantId="acme-corp" current="none" />);

    fireEvent.change(screen.getByRole("combobox"), { target: { value: "claude" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/tenants/acme-corp/provider");
    expect(JSON.parse((init as RequestInit).body as string)).toEqual({ provider: "claude" });
  });

  it("surfaces an API error without reloading", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ error: { message: "Operator role required." } }), {
        status: 403,
      }),
    );
    render(<ProviderToggle tenantId="acme-corp" current="none" />);
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "claude" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Operator role required.");
  });
});
