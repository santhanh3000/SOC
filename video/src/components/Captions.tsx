import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

import { CAPTIONS } from "../captions";
import { bodyFont } from "../fonts";
import { alpha, C } from "../theme";

/** Burned-in caption track for muted autoplay. Reads GLOBAL frame, shows the active line, and
 *  fades it in/out. Legible: high-contrast ink on a dark scrim, large weight. */
export const Captions: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ms = (frame / fps) * 1000;
  const active = CAPTIONS.find((c) => ms >= c.startMs && ms < c.endMs);
  if (!active) return null;

  const startF = (active.startMs / 1000) * fps;
  const endF = (active.endMs / 1000) * fps;
  const fadeIn = interpolate(frame, [startF, startF + 5], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const fadeOut = interpolate(frame, [endF - 5, endF], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const opacity = Math.min(fadeIn, fadeOut);

  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 64 }}>
      <div
        style={{
          opacity,
          maxWidth: 1320,
          textAlign: "center",
          fontFamily: bodyFont,
          fontWeight: 600,
          fontSize: 33,
          lineHeight: 1.3,
          color: C.ink,
          background: alpha("#05070B", 0.66),
          border: `1px solid ${C.border}`,
          borderRadius: 14,
          padding: "13px 28px",
        }}
      >
        {active.text}
      </div>
    </AbsoluteFill>
  );
};
