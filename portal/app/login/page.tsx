"use client";

// Real sign-in: email + password + MFA. Production uses Supabase Auth (no custom auth); when no
// Supabase project is configured the same form authenticates against the API's fenced demo-login
// for the offline click-tour. The session token is created + stored invisibly (httpOnly cookie via
// the BFF) — the user never sees or pastes a token, and there is NO connector-credential field.

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";

import { BrandStacked } from "@/components/brand-mark";
import { authMode } from "@/lib/auth-config";
import { PRODUCT_NAME } from "@/lib/brand";
import { safeNext } from "@/lib/safe-next";
import { lookupSso, SSO_LABEL, SUPABASE_OAUTH, type SsoDiscovery, type SsoProvider } from "@/lib/sso";

type Step = "credentials" | "mfa";

function LoginForm() {
  const params = useSearchParams();
  const next = safeNext(params.get("next"));
  const expired = params.get("expired") === "1";
  const mode = authMode();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [step, setStep] = useState<Step>("credentials");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(expired ? "Your session expired — please sign in again." : null);
  const [busy, setBusy] = useState(false);
  const [sso, setSso] = useState<SsoDiscovery>({ sso_required: false, provider: "none" });

  function done() {
    window.location.href = next;
  }

  // Pre-auth: when the email looks complete (supabase mode), discover whether its domain uses SSO,
  // so we can show the right control (and hide the password for an SSO-only tenant).
  async function checkSso(value: string) {
    if (mode !== "supabase") return;
    setSso(await lookupSso(value));
  }

  // Complete an SSO redirect. Supabase returns to /login?code=… — exchange the PKCE code, then hand
  // the access token to the BFF cookie exactly like the password path. SSO users are MFA'd by their
  // IdP, so there is NO local TOTP step (the IdP satisfies the MFA policy).
  useEffect(() => {
    if (mode !== "supabase" || typeof window === "undefined") return;
    if (!new URL(window.location.href).searchParams.has("code")) return;
    let cancelled = false;
    (async () => {
      setBusy(true);
      try {
        const { getSupabaseBrowserClient } = await import("@/lib/supabase-browser");
        const supabase = getSupabaseBrowserClient();
        const { error: exchangeError } = await supabase.auth.exchangeCodeForSession(
          window.location.href,
        );
        if (exchangeError) throw exchangeError;
        const { data } = await supabase.auth.getSession();
        const token = data.session?.access_token;
        if (!token) throw new Error("no session");
        const res = await fetch("/api/session", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token }),
        });
        if (!res.ok) throw new Error("session");
        if (!cancelled) done();
      } catch {
        if (!cancelled) {
          setError("SSO sign-in failed. Please try again.");
          setBusy(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode]);

  // Start an SSO sign-in: Entra/Google federate via Supabase OAuth; SAML/OIDC uses signInWithSSO.
  // The browser then redirects to the IdP; the effect above completes the session on return.
  async function startSso(provider: SsoProvider) {
    setBusy(true);
    setError(null);
    try {
      const { getSupabaseBrowserClient } = await import("@/lib/supabase-browser");
      const supabase = getSupabaseBrowserClient();
      const redirectTo = `${window.location.origin}/login?next=${encodeURIComponent(next)}`;
      const oauth = SUPABASE_OAUTH[provider];
      const { error: ssoError } = oauth
        ? await supabase.auth.signInWithOAuth({ provider: oauth, options: { redirectTo } })
        : await supabase.auth.signInWithSSO({
            domain: email.split("@")[1] ?? "",
            options: { redirectTo },
          });
      if (ssoError) {
        setError("Could not start SSO sign-in.");
        setBusy(false);
      }
    } catch {
      setError("SSO sign-in is temporarily unavailable.");
      setBusy(false);
    }
  }

  // --- demo mode (offline click-tour): API /v1/auth/demo-login via the BFF ---------------------
  async function demoSubmit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: email.trim(), password, code: code.trim() || undefined }),
    });
    const data = await res.json().catch(() => null);
    setBusy(false);
    if (res.ok && data?.mfa_required && step === "credentials") {
      setStep("mfa");
      setNotice("Enter the 6-digit code from your authenticator app.");
      return;
    }
    if (res.ok && data?.ok) {
      done();
      return;
    }
    setError(data?.error?.message ?? (step === "mfa" ? "Incorrect 6-digit code." : "Incorrect email or password."));
  }

  // --- production mode: Supabase Auth (email/password → TOTP MFA → post token to BFF) ----------
  async function supabaseSubmit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const { getSupabaseBrowserClient } = await import("@/lib/supabase-browser");
      const supabase = getSupabaseBrowserClient();

      if (step === "credentials") {
        const { error: signInError } = await supabase.auth.signInWithPassword({
          email: email.trim(),
          password,
        });
        if (signInError) {
          setError("Incorrect email or password.");
          setBusy(false);
          return;
        }
        const { data: aal } = await supabase.auth.mfa.getAuthenticatorAssuranceLevel();
        if (aal?.currentLevel === "aal1" && aal?.nextLevel === "aal2") {
          setStep("mfa");
          setNotice("Enter the 6-digit code from your authenticator app.");
          setBusy(false);
          return;
        }
      } else {
        // MFA step: challenge the TOTP factor and verify the code.
        const { data: factors } = await supabase.auth.mfa.listFactors();
        const totp = factors?.totp?.[0];
        if (!totp) {
          setError("No authenticator enrolled for this account.");
          setBusy(false);
          return;
        }
        const { error: mfaError } = await supabase.auth.mfa.challengeAndVerify({
          factorId: totp.id,
          code: code.trim(),
        });
        if (mfaError) {
          setError("Incorrect 6-digit code.");
          setBusy(false);
          return;
        }
      }

      // Fully authenticated: hand the access token to the BFF to set the httpOnly session cookie.
      const { data: sessionData } = await supabase.auth.getSession();
      const token = sessionData.session?.access_token;
      if (!token) {
        setError("Sign-in failed. Please try again.");
        setBusy(false);
        return;
      }
      const res = await fetch("/api/session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token }),
      });
      if (!res.ok) {
        setError("Sign-in failed. Please try again.");
        setBusy(false);
        return;
      }
      done();
    } catch {
      setError("Sign-in is temporarily unavailable.");
      setBusy(false);
    }
  }

  async function forgotPassword() {
    if (mode !== "supabase") {
      setNotice("Demo accounts use the documented demo password — see the viewing guide.");
      return;
    }
    if (!email.trim()) {
      setError("Enter your email first, then choose “Forgot password”.");
      return;
    }
    const { getSupabaseBrowserClient } = await import("@/lib/supabase-browser");
    await getSupabaseBrowserClient().auth.resetPasswordForEmail(email.trim());
    setError(null);
    setNotice("If that email has an account, a password-reset link is on its way.");
  }

  const submit = mode === "supabase" ? supabaseSubmit : demoSubmit;

  return (
    <form onSubmit={submit} className="space-y-4" aria-label="Sign in">
      {step === "credentials" ? (
        <>
          <label className="block">
            <span className="text-sm font-medium text-ink-muted">Email</span>
            <input
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              onBlur={(e) => checkSso(e.target.value)}
              placeholder="you@company.com"
              className="mt-1 w-full rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm text-ink outline-none transition placeholder:text-ink-faint focus:border-accent/60 focus:ring-2 focus:ring-accent/25"
            />
          </label>

          {mode === "supabase" && sso.provider !== "none" ? (
            <div className="space-y-2">
              <button
                type="button"
                onClick={() => startSso(sso.provider)}
                disabled={busy}
                className="flex w-full items-center justify-center gap-2 rounded-lg border border-border-strong bg-surface-2 px-3 py-2.5 text-sm font-medium text-ink transition hover:border-accent/50 hover:bg-surface-3 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <span aria-hidden>🔐</span>
                Sign in with {SSO_LABEL[sso.provider]}
              </button>
              {sso.sso_required ? (
                <p className="text-center text-xs text-ink-faint">
                  Your organisation requires single sign-on.
                </p>
              ) : (
                <p className="text-center text-[0.7rem] font-medium uppercase tracking-[0.12em] text-ink-faint">
                  or use your password
                </p>
              )}
            </div>
          ) : null}

          {!sso.sso_required ? (
            <label className="block">
              <span className="text-sm font-medium text-ink-muted">Password</span>
              <input
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="mt-1 w-full rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm text-ink outline-none transition placeholder:text-ink-faint focus:border-accent/60 focus:ring-2 focus:ring-accent/25"
              />
            </label>
          ) : null}
        </>
      ) : (
        <label className="block">
          <span className="text-sm font-medium text-ink-muted">Authentication code</span>
          <input
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            required
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="6-digit code"
            className="mt-1 w-full rounded-lg border border-border bg-surface-2 px-3 py-2 text-center font-mono text-lg tracking-widest text-ink outline-none transition focus:border-accent/60 focus:ring-2 focus:ring-accent/25"
          />
          <p className="mt-1 text-xs text-ink-faint">Two-factor authentication is required.</p>
        </label>
      )}

      {notice ? (
        <p role="status" aria-live="polite" className="text-sm text-ink-muted">
          {notice}
        </p>
      ) : null}
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}

      {/* SSO-only tenants never see the password submit — only the SSO button above. */}
      {step === "mfa" || !sso.sso_required ? (
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-lg bg-accent px-3 py-2.5 text-sm font-semibold text-accent-ink shadow-glow transition-all duration-150 hover:bg-accent-strong hover:-translate-y-px active:translate-y-0 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {busy ? "Signing in…" : step === "mfa" ? "Verify" : "Sign in"}
        </button>
      ) : null}

      {step === "credentials" && !sso.sso_required ? (
        <button
          type="button"
          onClick={forgotPassword}
          className="block w-full text-center text-xs text-ink-faint hover:text-ink-muted"
        >
          Forgot password?
        </button>
      ) : null}
    </form>
  );
}

export default function LoginPage() {
  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden px-5 py-10 sm:px-4">
      {/* Atmosphere — the watchful night. Decorative only. */}
      <div aria-hidden className="pointer-events-none absolute inset-0">
        <div className="absolute left-1/2 top-[-12%] h-[440px] w-[840px] -translate-x-1/2 rounded-full bg-accent/10 blur-[130px]" />
        <div className="absolute bottom-[-18%] right-[-8%] h-[380px] w-[560px] rounded-full bg-owl/10 blur-[130px]" />
        <div className="absolute left-1/2 top-[12%] h-[180px] w-[180px] -translate-x-1/2 rounded-full bg-owl/15 blur-[80px]" />
      </div>

      <div className="relative w-full max-w-md">
        {/* Brand hero — the stacked lockup on the Night Watch dark (mark + OwlSOC wordmark). */}
        <div className="mb-6 flex flex-col items-center text-center">
          <h1 className="sr-only">{PRODUCT_NAME}</h1>
          <BrandStacked height={120} />
          <p className="mt-3 text-sm text-ink-muted">
            The night watch for your security operations.
          </p>
        </div>

        <div className="rounded-2xl border border-border bg-surface panel-sheen p-6 shadow-panel">
          <div className="mb-5">
            <h2 className="font-display text-base font-semibold text-ink">Sign in</h2>
            <p className="mt-0.5 text-sm text-ink-faint">Sign in to continue.</p>
          </div>
          <Suspense fallback={null}>
            <LoginForm />
          </Suspense>
        </div>

        <p className="mt-6 flex items-center justify-center gap-2 text-center text-xs text-ink-faint">
          <span aria-hidden className="h-1 w-1 rounded-full bg-accent" />
          Protected by multi-factor authentication. Connector credentials are never entered here.
        </p>
      </div>
    </div>
  );
}
