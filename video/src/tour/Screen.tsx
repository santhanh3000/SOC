import { AbsoluteFill, Img, staticFile } from "remotion";

import { alpha, C } from "../theme";

export const FRAME_H: Record<string, number> = {
  overview: 1322,
  cases: 1080,
  case: 1958,
  sources: 1080,
  settings: 2351,
};

/** A real captured app screen as a full-width backdrop, scrolled by `scrollY` (CSS px). The PNG is
 *  2× for crispness; displayed at 1920-wide so all coordinates stay in CSS px. */
export const Screen: React.FC<{
  name: keyof typeof FRAME_H | string;
  scrollY?: number;
  children?: React.ReactNode;
}> = ({ name, scrollY = 0, children }) => {
  const h = FRAME_H[name] ?? 1080;
  return (
    <AbsoluteFill style={{ background: C.bg, overflow: "hidden" }}>
      <Img
        src={staticFile(`frames/${name}.png`)}
        style={{ position: "absolute", left: 0, top: -scrollY, width: 1920, height: h }}
      />
      {children}
    </AbsoluteFill>
  );
};

/** Dim everything except a soft-edged rectangle — a spotlight that guides the eye to the section
 *  the cursor is reading. The huge box-shadow fills the canvas with the dim colour; the rect's own
 *  area stays clear, revealing the backdrop beneath. */
export const Spotlight: React.FC<{
  x: number;
  y: number;
  w: number;
  h: number;
  dim: number; // 0..~0.72 darkness of the surround
  radius?: number;
}> = ({ x, y, w, h, dim, radius = 16 }) => (
  <div
    style={{
      position: "absolute",
      left: x,
      top: y,
      width: w,
      height: h,
      borderRadius: radius,
      boxShadow: `0 0 0 9999px ${alpha("#04060A", dim)}, inset 0 0 0 1px ${alpha(C.accent, dim * 0.5)}`,
      pointerEvents: "none",
    }}
  />
);
