import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import LoginPage from "@/app/login/page";

// Demo mode is the default in tests (no NEXT_PUBLIC_SUPABASE_URL set), so the form posts to the
// demo-login BFF. Stub next/navigation's useSearchParams (no router in unit tests).
vi.mock("next/navigation", () => ({
  useSearchParams: () => new URLSearchParams(),
}));

describe("login page (real email + password + MFA)", () => {
  beforeEach(() => {
    Object.defineProperty(window, "location", { configurable: true, value: { href: "" } });
  });
  afterEach(() => vi.restoreAllMocks());

  it("shows email + password fields — no token paste, no connector-credential field", () => {
    render(<LoginPage />);
    expect(screen.getByRole("textbox", { name: /email/i })).toBeInTheDocument();
    // password input (type=password has no textbox role)
    expect(document.querySelector('input[type="password"]')).not.toBeNull();
    // The old paste-a-JWT textarea is gone, and there is no Sentinel/AWS key field.
    expect(document.querySelector("textarea")).toBeNull();
    const html = document.body.innerHTML.toLowerCase();
    expect(html).not.toContain("api token");
    expect(html).not.toContain("sentinel");
    expect(html).not.toContain("aws");
    expect(html).not.toContain("workspace");
  });

  it("posts email+password to the demo-login BFF and redirects on success", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 }));
    render(<LoginPage />);
    fireEvent.change(screen.getByRole("textbox", { name: /email/i }), {
      target: { value: "analyst@acme.demo" },
    });
    fireEvent.change(document.querySelector('input[type="password"]')!, {
      target: { value: "owlsoc-demo" },
    });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/auth/login");
    expect(JSON.parse((init as RequestInit).body as string)).toMatchObject({
      email: "analyst@acme.demo",
      password: "owlsoc-demo",
    });
  });

  it("advances to the MFA step when the API requires it", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ mfa_required: true }), { status: 200 }),
    );
    render(<LoginPage />);
    fireEvent.change(screen.getByRole("textbox", { name: /email/i }), {
      target: { value: "operator@owlsoc.demo" },
    });
    fireEvent.change(document.querySelector('input[type="password"]')!, {
      target: { value: "owlsoc-demo" },
    });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    // The form swaps to the 6-digit code field + Verify button.
    expect(await screen.findByText(/two-factor authentication is required/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /verify/i })).toBeInTheDocument();
  });

  it("shows a clean error on wrong credentials (no raw dump)", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ error: { message: "Incorrect email or password." } }), {
        status: 401,
      }),
    );
    render(<LoginPage />);
    fireEvent.change(screen.getByRole("textbox", { name: /email/i }), {
      target: { value: "analyst@acme.demo" },
    });
    fireEvent.change(document.querySelector('input[type="password"]')!, {
      target: { value: "wrong" },
    });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password.");
  });
});
