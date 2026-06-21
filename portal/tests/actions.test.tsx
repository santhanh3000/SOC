import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ActionsPanel } from "@/components/actions-panel";

import { sampleAction, sampleNonReversibleAction } from "./helpers";

describe("ActionsPanel", () => {
  beforeEach(() => {
    // window.location.reload is called on success; stub it so jsdom doesn't complain.
    Object.defineProperty(window, "location", {
      configurable: true,
      value: { reload: vi.fn() },
    });
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("labels reversibility and shows status", () => {
    render(<ActionsPanel actions={[sampleAction]} canApprove={false} tenantId={null} />);
    expect(screen.getByText("isolate_host")).toBeInTheDocument();
    expect(screen.getByText("reversible")).toBeInTheDocument();
    expect(screen.getByText("pending approval")).toBeInTheDocument();
  });

  it("hides approve/reject controls from read-only users (role gating)", () => {
    render(<ActionsPanel actions={[sampleAction]} canApprove={false} tenantId={null} />);
    expect(screen.queryByRole("button", { name: "Approve" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Reject" })).toBeNull();
  });

  it("approves a reversible action via the BFF endpoint", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify({ status: "done" }), { status: 200 }));
    render(<ActionsPanel actions={[sampleAction]} canApprove tenantId="tenant-a" />);

    fireEvent.click(screen.getByRole("button", { name: "Approve" }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/actions/act-1/approve");
    expect(JSON.parse((init as RequestInit).body as string)).toMatchObject({
      tenant_id: "tenant-a",
      confirm: false,
    });
  });

  it("blocks a non-reversible approval until it is explicitly confirmed", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}"));
    render(
      <ActionsPanel actions={[sampleNonReversibleAction]} canApprove tenantId="tenant-a" />,
    );

    // First click without confirming: no network call, an error is shown.
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(await screen.findByText(/Confirm this non-reversible action first/i)).toBeInTheDocument();

    // Confirm, then approve: now it calls the BFF with confirm=true.
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect(JSON.parse(init.body as string)).toMatchObject({ confirm: true });
  });
});
