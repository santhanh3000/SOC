import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { Onboarding } from "@/components/onboarding";

function openWizard() {
  fireEvent.click(screen.getByRole("button", { name: /Onboard a tenant/ }));
}

async function createTenant() {
  fireEvent.change(screen.getByLabelText("Tenant id"), { target: { value: "newco" } });
  fireEvent.change(screen.getByLabelText("Tenant name"), { target: { value: "NewCo" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  // Created → the step-1 inputs disable; an unambiguous signal that onOk ran (the success copy
  // word "created" also appears in step labels, so we don't match on text here).
  await waitFor(() => expect(screen.getByLabelText("Tenant id")).toBeDisabled());
}

describe("Onboarding", () => {
  afterEach(() => vi.restoreAllMocks());

  it("creates a tenant via the BFF (POST /api/tenants)", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify({ id: "newco", name: "NewCo" }), { status: 201 }));
    render(<Onboarding />);
    openWizard();
    await createTenant();

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/tenants");
    expect(JSON.parse((init as RequestInit).body as string)).toEqual({
      tenant_id: "newco",
      name: "NewCo",
    });
  });

  it("never echoes a stored connector secret — only masked field names + fingerprint", async () => {
    const SECRET = "sup3r-s3cret-value";
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ id: "newco", name: "NewCo" }), { status: 201 }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            tenant_id: "newco",
            source: "azure_sentinel",
            residency: "uk",
            configured: true,
            key_fields: ["client_secret"],
            fingerprint: "ab12cd34",
          }),
          { status: 200 },
        ),
      );
    render(<Onboarding />);
    openWizard();
    await createTenant();

    fireEvent.change(screen.getByLabelText("Credential field 1 name"), {
      target: { value: "client_secret" },
    });
    fireEvent.change(screen.getByLabelText("Credential field 1 value"), { target: { value: SECRET } });
    fireEvent.click(screen.getByRole("button", { name: /Store credentials/ }));
    // Wait on the unique fingerprint from the masked confirmation (the phrase "encrypted at rest"
    // also appears in the always-present footer note).
    await screen.findByText("ab12cd34");

    // Masked confirmation: field NAME + fingerprint shown; secret VALUE never rendered.
    expect(screen.getByText("client_secret")).toBeInTheDocument();
    expect(screen.queryByText(SECRET)).toBeNull();
    expect(document.body.textContent ?? "").not.toContain(SECRET);

    // The PUT carried the secret exactly once, to the per-source BFF route.
    const calls = (globalThis.fetch as unknown as { mock: { calls: [string, RequestInit][] } }).mock
      .calls;
    const credCall = calls.find(([u]) => u.includes("/connectors/"));
    expect(credCall?.[0]).toBe("/api/tenants/newco/connectors/azure_sentinel");
    expect(JSON.parse(credCall?.[1].body as string).credentials).toEqual({ client_secret: SECRET });
  });

  it("gates the connector/provider/user steps until a tenant is created", () => {
    render(<Onboarding />);
    openWizard();
    expect(screen.getByLabelText("Source")).toBeDisabled(); // inside the disabled fieldset
  });
});
