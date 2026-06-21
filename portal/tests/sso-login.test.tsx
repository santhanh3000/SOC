import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import LoginPage from "@/app/login/page";

// Force Supabase ("production") mode so the SSO path is active, and stub next/navigation.
vi.mock("next/navigation", () => ({ useSearchParams: () => new URLSearchParams() }));
vi.mock("@/lib/auth-config", () => ({
  authMode: () => "supabase",
  isSupabaseConfigured: () => true,
  SUPABASE_URL: "https://demo.supabase.co",
  SUPABASE_ANON_KEY: "anon",
}));

// A mocked Supabase client — NO live IdP, NO network. The login page imports this dynamically.
const supabase = {
  auth: {
    signInWithOAuth: vi.fn().mockResolvedValue({ data: { url: "https://idp" }, error: null }),
    signInWithSSO: vi.fn().mockResolvedValue({ data: { url: "https://idp" }, error: null }),
    signInWithPassword: vi.fn(),
    exchangeCodeForSession: vi.fn().mockResolvedValue({ data: {}, error: null }),
    getSession: vi.fn().mockResolvedValue({ data: { session: { access_token: "sso-token" } } }),
    mfa: { getAuthenticatorAssuranceLevel: vi.fn(), listFactors: vi.fn(), challengeAndVerify: vi.fn() },
  },
};
vi.mock("@/lib/supabase-browser", () => ({ getSupabaseBrowserClient: () => supabase }));

function mockDiscovery(body: { sso_required: boolean; provider: string }) {
  return vi.spyOn(globalThis, "fetch").mockImplementation((input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/api/auth/sso")) {
      return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
    }
    return Promise.resolve(new Response(JSON.stringify({ ok: true }), { status: 200 }));
  });
}

describe("login page — enterprise SSO (mocked IdP)", () => {
  beforeEach(() => {
    Object.defineProperty(window, "location", {
      configurable: true,
      value: { href: "https://app.owlsoc.test/login", origin: "https://app.owlsoc.test" },
    });
  });
  afterEach(() => vi.restoreAllMocks());

  it("offers an Entra SSO button once the email's domain is known (password still available)", async () => {
    mockDiscovery({ sso_required: false, provider: "entra" });
    render(<LoginPage />);
    fireEvent.change(screen.getByRole("textbox", { name: /email/i }), {
      target: { value: "alice@acme.com" },
    });
    fireEvent.blur(screen.getByRole("textbox", { name: /email/i }));
    expect(await screen.findByRole("button", { name: /Microsoft Entra ID/i })).toBeInTheDocument();
    expect(document.querySelector('input[type="password"]')).not.toBeNull(); // optional, not required
  });

  it("hides the password for an SSO-REQUIRED tenant", async () => {
    mockDiscovery({ sso_required: true, provider: "entra" });
    render(<LoginPage />);
    fireEvent.change(screen.getByRole("textbox", { name: /email/i }), {
      target: { value: "bob@secure.com" },
    });
    fireEvent.blur(screen.getByRole("textbox", { name: /email/i }));
    await screen.findByRole("button", { name: /Microsoft Entra ID/i });
    expect(document.querySelector('input[type="password"]')).toBeNull();
    expect(screen.queryByRole("button", { name: /^sign in$/i })).toBeNull(); // no password submit
    expect(screen.getByText(/requires single sign-on/i)).toBeInTheDocument();
  });

  it("starts Entra sign-in via Supabase OAuth (provider azure)", async () => {
    mockDiscovery({ sso_required: false, provider: "entra" });
    render(<LoginPage />);
    fireEvent.change(screen.getByRole("textbox", { name: /email/i }), {
      target: { value: "alice@acme.com" },
    });
    fireEvent.blur(screen.getByRole("textbox", { name: /email/i }));
    fireEvent.click(await screen.findByRole("button", { name: /Microsoft Entra ID/i }));
    await waitFor(() => expect(supabase.auth.signInWithOAuth).toHaveBeenCalled());
    const arg = supabase.auth.signInWithOAuth.mock.calls[0][0];
    expect(arg.provider).toBe("azure");
    expect(arg.options.redirectTo).toContain("/login?next=");
  });

  it("uses signInWithSSO(domain) for a generic SAML/OIDC tenant", async () => {
    mockDiscovery({ sso_required: true, provider: "saml_oidc" });
    render(<LoginPage />);
    fireEvent.change(screen.getByRole("textbox", { name: /email/i }), {
      target: { value: "carol@enterprise.io" },
    });
    fireEvent.blur(screen.getByRole("textbox", { name: /email/i }));
    fireEvent.click(await screen.findByRole("button", { name: /single sign-on|SSO/i }));
    await waitFor(() => expect(supabase.auth.signInWithSSO).toHaveBeenCalled());
    expect(supabase.auth.signInWithSSO.mock.calls[0][0].domain).toBe("enterprise.io");
  });

  it("completes the session on SSO redirect (?code) — exchanges the code, posts the token, no TOTP", async () => {
    Object.defineProperty(window, "location", {
      configurable: true,
      value: { href: "https://app.owlsoc.test/login?code=abc123", origin: "https://app.owlsoc.test" },
    });
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 }));
    render(<LoginPage />);
    await waitFor(() => expect(supabase.auth.exchangeCodeForSession).toHaveBeenCalled());
    await waitFor(() =>
      expect(fetchMock.mock.calls.some(([u]) => String(u) === "/api/session")).toBe(true),
    );
    const sessionCall = fetchMock.mock.calls.find(([u]) => String(u) === "/api/session")!;
    expect(JSON.parse((sessionCall[1] as RequestInit).body as string)).toEqual({ token: "sso-token" });
    // The IdP handled MFA — the local TOTP step was never shown.
    expect(supabase.auth.mfa.challengeAndVerify).not.toHaveBeenCalled();
  });
});
