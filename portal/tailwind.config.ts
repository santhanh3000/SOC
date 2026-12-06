import type { Config } from "tailwindcss";

// "Night Watch" theme tokens. Colours resolve from CSS variables (app/globals.css) as
// rgb(var(--token) / <alpha-value>) so any opacity works. Severity/status classes are written as
// full literal strings in components/lib so Tailwind's content scanner keeps them.
const token = (name: string) => `rgb(var(--${name}) / <alpha-value>)`;

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: token("bg"),
        surface: token("surface"),
        "surface-2": token("surface-2"),
        "surface-3": token("surface-3"),
        border: token("border"),
        "border-strong": token("border-strong"),
        ink: token("ink"),
        "ink-muted": token("ink-muted"),
        "ink-faint": token("ink-faint"),
        accent: token("accent"),
        "accent-strong": token("accent-strong"),
        "accent-ink": token("accent-ink"),
        owl: token("owl"),
        "sev-critical": token("sev-critical"),
        "sev-high": token("sev-high"),
        "sev-medium": token("sev-medium"),
        "sev-low": token("sev-low"),
        "sev-info": token("sev-info"),
        ok: token("ok"),
        warn: token("warn"),
        danger: token("danger"),
      },
      fontFamily: {
        display: ["var(--font-display)", "ui-sans-serif", "system-ui", "sans-serif"],
        sans: ["var(--font-body)", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      borderRadius: {
        xl: "0.875rem",
        "2xl": "1.125rem",
      },
      boxShadow: {
        glow: "0 0 0 1px rgb(var(--accent) / 0.25), 0 8px 30px -12px rgb(var(--accent) / 0.35)",
        panel:
          "0 1px 2px 0 rgb(0 0 0 / 0.3), 0 8px 24px -16px rgb(0 0 0 / 0.6), 0 0 24px -8px rgb(var(--accent) / 0.06)",
      },
    },
  },
  plugins: [],
};

export default config;
