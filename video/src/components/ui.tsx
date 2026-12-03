import { bodyFont, displayFont, monoFont } from "../fonts";
import { alpha, C } from "../theme";

/** A raised panel matching the app's surface + hairline + top-sheen. */
export const Panel: React.FC<{
  children: React.ReactNode;
  style?: React.CSSProperties;
  pad?: number;
}> = ({ children, style, pad = 26 }) => (
  <div
    style={{
      background: C.surface,
      border: `1px solid ${C.border}`,
      borderRadius: 18,
      padding: pad,
      boxShadow: `inset 0 1px 0 0 ${alpha("#FFFFFF", 0.03)}, 0 1px 2px 0 ${alpha("#000000", 0.3)}`,
      ...style,
    }}
  >
    {children}
  </div>
);

/** Small uppercase section label (the app's "eyebrow"). */
export const Eyebrow: React.FC<{ children: React.ReactNode; color?: string }> = ({
  children,
  color = C.inkFaint,
}) => (
  <div
    style={{
      fontFamily: bodyFont,
      fontWeight: 600,
      fontSize: 16,
      letterSpacing: "0.14em",
      textTransform: "uppercase",
      color,
    }}
  >
    {children}
  </div>
);

export const Mono: React.FC<{ children: React.ReactNode; color?: string; size?: number }> = ({
  children,
  color = C.ink,
  size = 21,
}) => (
  <span
    style={{
      fontFamily: monoFont,
      fontSize: size,
      color,
      background: C.surface2,
      border: `1px solid ${C.border}`,
      borderRadius: 6,
      padding: "2px 8px",
    }}
  >
    {children}
  </span>
);

export const H: React.FC<{ children: React.ReactNode; size?: number; style?: React.CSSProperties }> = ({
  children,
  size = 40,
  style,
}) => (
  <div
    style={{
      fontFamily: displayFont,
      fontWeight: 700,
      fontSize: size,
      lineHeight: 1.12,
      letterSpacing: "-0.015em",
      color: C.ink,
      ...style,
    }}
  >
    {children}
  </div>
);

export const Body: React.FC<{
  children: React.ReactNode;
  size?: number;
  color?: string;
  style?: React.CSSProperties;
}> = ({ children, size = 24, color = C.inkMuted, style }) => (
  <div style={{ fontFamily: bodyFont, fontSize: size, lineHeight: 1.5, color, ...style }}>
    {children}
  </div>
);

/** "Illustrative scenario · synthetic data" — the honesty label, on every app-frame scene. */
export const IllustrativeTag: React.FC<{ style?: React.CSSProperties }> = ({ style }) => (
  <div
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 8,
      fontFamily: bodyFont,
      fontSize: 15,
      letterSpacing: "0.06em",
      textTransform: "uppercase",
      color: C.inkFaint,
      background: alpha(C.bg, 0.6),
      border: `1px solid ${C.border}`,
      borderRadius: 9999,
      padding: "5px 12px",
      ...style,
    }}
  >
    <span style={{ color: C.owl }}>●</span> Illustrative scenario · synthetic data
  </div>
);
