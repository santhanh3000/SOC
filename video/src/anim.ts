import { Easing, interpolate } from "remotion";

// Crisp UI entrance (strong ease-out, no overshoot) — the curve the app itself uses for its
// staggered page-load reveal. Returns an opacity + translateY style for a stagger.
export const enter = (
  frame: number,
  fps: number,
  delaySec: number,
  durSec = 0.5,
  lift = 18,
): { opacity: number; transform: string } => {
  const start = delaySec * fps;
  const p = interpolate(frame, [start, start + durSec * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  return { opacity: p, transform: `translateY(${(1 - p) * lift}px)` };
};

/** A normalized 0→1 progress over a window (no style attached). */
export const progress = (
  frame: number,
  fps: number,
  fromSec: number,
  toSec: number,
  easing = Easing.bezier(0.16, 1, 0.3, 1),
): number =>
  interpolate(frame, [fromSec * fps, toSec * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing,
  });
