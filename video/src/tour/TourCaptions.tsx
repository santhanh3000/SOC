import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

import { bodyFont } from "../fonts";
import { alpha, C } from "../theme";
import { CAPTIONS_TOUR } from "./captions";

/** Burned-in caption track for the tour (muted autoplay). Reads the GLOBAL frame so it stays in
 *  sync across the whole TransitionSeries. Same legible treatment as the demo's captions. */
export const TourCaptions: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ms = (frame / fps) * 1000;
  const active = CAPTIONS_TOUR.find((c) => ms >= c.startMs && ms < c.endMs);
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
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 58 }}>
      <div
        style={{
          opacity,
          maxWidth: 1360,
          textAlign: "center",
          fontFamily: bodyFont,
          fontWeight: 600,
          fontSize: 33,
          lineHeight: 1.3,
          color: C.ink,
          background: alpha("#05070B", 0.72),
          border: `1px solid ${C.border}`,
          borderRadius: 14,
          padding: "13px 30px",
        }}
      >
        {active.text}
      </div>
    </AbsoluteFill>
  );
};
