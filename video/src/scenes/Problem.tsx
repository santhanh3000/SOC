import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

import { enter } from "../anim";
import { Backdrop } from "../components/Backdrop";
import { H } from "../components/ui";
import { alpha, C } from "../theme";

// Deterministic pseudo-random so tiles don't flicker between frames.
const rand = (i: number) => {
  const x = Math.sin(i * 12.9898) * 43758.5453;
  return x - Math.floor(x);
};

const COLS = 12;
const ROWS = 7;
const TILES = COLS * ROWS;

/** Scene 1 — the problem: a flood of alerts pours in faster than any team can investigate. */
export const Problem: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const headline = enter(frame, fps, 4.4, 0.7);
  const sub = enter(frame, fps, 5.0, 0.7);
  // The grid dims as the headline takes over.
  const gridDim = interpolate(frame, [4.2 * fps, 5.4 * fps], [1, 0.22], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <Backdrop>
      {/* flood grid */}
      <AbsoluteFill style={{ padding: 70, opacity: gridDim }}>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: `repeat(${COLS}, 1fr)`,
            gap: 16,
            width: "100%",
            height: "100%",
          }}
        >
          {Array.from({ length: TILES }).map((_, i) => {
            const r = rand(i);
            const appear = interpolate(
              frame,
              [r * 3.6 * fps, r * 3.6 * fps + 8],
              [0, 1],
              { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) },
            );
            const sev = r > 0.93 ? C.sevCritical : r > 0.82 ? C.sevHigh : r > 0.66 ? C.sevMedium : C.sevInfo;
            const hot = sev !== C.sevInfo;
            return (
              <div
                key={i}
                style={{
                  opacity: appear,
                  transform: `translateY(${(1 - appear) * 10}px)`,
                  borderRadius: 10,
                  background: hot ? alpha(sev, 0.1) : C.surface,
                  border: `1px solid ${hot ? alpha(sev, 0.4) : C.border}`,
                  display: "flex",
                  alignItems: "center",
                  gap: 8,
                  padding: "0 12px",
                }}
              >
                <span style={{ width: 9, height: 9, borderRadius: 9999, background: sev, flexShrink: 0 }} />
                <span style={{ flex: 1, height: 6, borderRadius: 9999, background: alpha(C.inkFaint, 0.45) }} />
              </div>
            );
          })}
        </div>
      </AbsoluteFill>

      {/* headline over the flood */}
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: 80 }}>
        <div style={{ textAlign: "center", maxWidth: 1300 }}>
          <H size={92} style={{ ...headline }}>
            Thousands of alerts.
            <br />
            <span style={{ color: C.inkMuted }}>Not enough analysts.</span>
          </H>
          <div
            style={{
              ...sub,
              marginTop: 26,
              fontFamily: "inherit",
              fontSize: 34,
              color: C.inkMuted,
            }}
          >
            The ones that matter get lost in the noise — and never investigated.
          </div>
        </div>
      </AbsoluteFill>
    </Backdrop>
  );
};
