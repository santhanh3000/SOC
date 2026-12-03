import { interpolate } from "remotion";

import { C } from "../theme";
import { CursorSample } from "./cursor";

/** The pointer + click ripples. Press dips its scale; each click emits one expanding ring. */
export const Cursor: React.FC<{ sample: CursorSample; frame: number; fps: number; opacity?: number }> = ({
  sample,
  frame,
  fps,
  opacity = 1,
}) => {
  const { x, y, press, clicks } = sample;
  return (
    <>
      {/* click ripples — drawn at the click point, expand + fade over ~0.5s */}
      {clicks.map((c, i) => {
        const age = (frame - c.frame) / fps; // seconds since click
        if (age < 0 || age > 0.55) return null;
        const p = age / 0.55;
        const ring = interpolate(p, [0, 1], [0.3, 1.9]);
        const fade = interpolate(p, [0, 0.25, 1], [0.55, 0.5, 0]);
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: c.x,
              top: c.y,
              width: 52,
              height: 52,
              marginLeft: -26,
              marginTop: -26,
              borderRadius: 9999,
              border: `2px solid ${C.accent}`,
              opacity: fade,
              transform: `scale(${ring})`,
            }}
          />
        );
      })}

      {/* the pointer */}
      <div
        style={{
          position: "absolute",
          left: x,
          top: y,
          opacity,
          transform: `scale(${1 - press * 0.16})`,
          transformOrigin: "4px 3px",
          zIndex: 50,
          pointerEvents: "none",
        }}
      >
        <svg width="34" height="34" viewBox="0 0 24 24" style={{ filter: "drop-shadow(0 3px 5px rgba(0,0,0,0.55))" }}>
          <path
            d="M4 2 L4 20 L9 15 L12.5 22 L15.5 20.5 L12 13.5 L19 13.5 Z"
            fill="#F4F7FC"
            stroke="#0A0E16"
            strokeWidth="1.4"
            strokeLinejoin="round"
          />
        </svg>
      </div>
    </>
  );
};
