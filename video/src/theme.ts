// OwlSOC "Night Watch" design tokens — copied verbatim from the real app (portal/app/globals.css)
// so the video is an honest depiction, not an imagined one. Severity is ALWAYS colour + glyph +
// label (see Badge.tsx), exactly as the product enforces.

export const FPS = 30;
export const WIDTH = 1920;
export const HEIGHT = 1080;

export const C = {
  // Surfaces (deep ink → layered panels)
  bg: "#080B11",
  surface: "#0E121B",
  surface2: "#141A26",
  surface3: "#1C2332",
  border: "#212938",
  borderStrong: "#303B50",
  // Ink
  ink: "#E8ECF4",
  inkMuted: "#98A2B5",
  inkFaint: "#677184",
  // Signal accent (teal)
  accent: "#38D6C5",
  accentStrong: "#5EE6D6",
  accentInk: "#060C0E",
  // Brand owl-eye amber
  owl: "#F0B860",
  // The owl mark's own palette (slightly different teal/amber)
  logoTeal: "#2DD4BF",
  logoAmber: "#F5A623",
  // Severity scale
  sevCritical: "#FF637A",
  sevHigh: "#FFA048",
  sevMedium: "#F4C640",
  sevLow: "#60B2FF",
  sevInfo: "#8A95A8",
  // Semantic status
  ok: "#43D69C",
  warn: "#F4C640",
  danger: "#FF637A",
} as const;

/** rgba() from a hex + alpha (for the app's translucent fills/rings). */
export const alpha = (hex: string, a: number) => {
  const n = hex.replace("#", "");
  const r = parseInt(n.slice(0, 2), 16);
  const g = parseInt(n.slice(2, 4), 16);
  const b = parseInt(n.slice(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${a})`;
};
