import { AbsoluteFill } from "remotion";

import { alpha, C } from "../theme";

/** The app's "Night Watch" atmosphere: deep ink + a faint owl-amber glow top-right and a cool teal
 *  wash top-left — the same background-image as portal/app/globals.css. */
export const Backdrop: React.FC<{ children?: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill
    style={{
      backgroundColor: C.bg,
      backgroundImage: [
        `radial-gradient(1600px 760px at 78% -8%, ${alpha(C.owl, 0.06)}, transparent 60%)`,
        `radial-gradient(2000px 1080px at 12% -12%, ${alpha(C.accent, 0.05)}, transparent 55%)`,
      ].join(", "),
    }}
  >
    {children}
  </AbsoluteFill>
);
