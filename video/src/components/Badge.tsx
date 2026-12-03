import { bodyFont } from "../fonts";
import { alpha, C } from "../theme";

// Severity/priority/status badges — colour + glyph + label, EXACTLY as the app encodes them
// (portal/components/badges.tsx). Colour is never the only signal.

const Pill: React.FC<{ label: string; glyph: string; color: string; bg?: number; ring?: number }> = ({
  label,
  glyph,
  color,
  bg = 0.1,
  ring = 0.3,
}) => (
  <span
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 7,
      borderRadius: 9999,
      padding: "5px 13px",
      fontFamily: bodyFont,
      fontWeight: 500,
      fontSize: 21,
      color,
      background: alpha(color, bg),
      boxShadow: `inset 0 0 0 1px ${alpha(color, ring)}`,
      whiteSpace: "nowrap",
    }}
  >
    <span style={{ fontSize: "0.82em", lineHeight: 1 }}>{glyph}</span>
    {label}
  </span>
);

export const PriorityBadge: React.FC<{ p: "P1" | "P2" | "P3" | "P4" }> = ({ p }) => {
  const map = {
    P1: { c: C.sevCritical, g: "◉" },
    P2: { c: C.sevHigh, g: "▲" },
    P3: { c: C.sevMedium, g: "◆" },
    P4: { c: C.sevInfo, g: "·" },
  }[p];
  return <Pill label={p} glyph={map.g} color={map.c} />;
};

export const SeverityBadge: React.FC<{ s: "critical" | "high" | "medium" | "low" | "informational" }> = ({
  s,
}) => {
  const map = {
    critical: { c: C.sevCritical, g: "◉" },
    high: { c: C.sevHigh, g: "▲" },
    medium: { c: C.sevMedium, g: "◆" },
    low: { c: C.sevLow, g: "▾" },
    informational: { c: C.sevInfo, g: "·" },
  }[s];
  return <Pill label={s} glyph={map.g} color={map.c} />;
};

export const StatusBadge: React.FC<{ label: string; tone?: "warn" | "accent" | "ok" }> = ({
  label,
  tone = "warn",
}) => {
  const color = tone === "accent" ? C.accent : tone === "ok" ? C.ok : C.warn;
  return <Pill label={label} glyph="•" color={color} />;
};

/** "? uncertain — needs review" — the real uncertain-verdict badge. */
export const UncertainBadge: React.FC = () => (
  <Pill label="uncertain — needs review" glyph="?" color={C.warn} />
);

/** "✦ AI investigation" — the real AI-source badge (teal). */
export const AiBadge: React.FC = () => <Pill label="AI investigation" glyph="✦" color={C.accent} />;
