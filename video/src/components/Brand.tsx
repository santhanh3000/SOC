import { Img, staticFile } from "remotion";

import { displayFont } from "../fonts";
import { C } from "../theme";

/** The real owl mark (exact SVG from portal/public/brand). */
export const OwlMark: React.FC<{ size: number }> = ({ size }) => (
  <Img
    src={staticFile("brand/owlsoc-mark.svg")}
    style={{ width: size, height: size, display: "block" }}
  />
);

/** The wordmark: "Owl" in ink + "SOC" in teal — matching the app header lockup. */
export const Wordmark: React.FC<{ size?: number }> = ({ size = 34 }) => (
  <span
    style={{
      fontFamily: displayFont,
      fontWeight: 700,
      fontSize: size,
      letterSpacing: "-0.01em",
      lineHeight: 1,
    }}
  >
    <span style={{ color: C.ink }}>Owl</span>
    <span style={{ color: C.accent }}>SOC</span>
  </span>
);

export const Lockup: React.FC<{ markSize?: number; wordSize?: number; gap?: number }> = ({
  markSize = 40,
  wordSize = 34,
  gap = 14,
}) => (
  <div style={{ display: "flex", alignItems: "center", gap }}>
    <OwlMark size={markSize} />
    <Wordmark size={wordSize} />
  </div>
);
