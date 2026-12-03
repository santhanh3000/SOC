import { useCurrentFrame, useVideoConfig } from "remotion";

import { Cursor } from "../CursorSprite";
import { cursorAt, rectAt, Waypoint } from "../cursor";
import { Screen, Spotlight } from "../Screen";

// Cursor enters top-right, reads the priority counters, the connector health, then a P1 in the
// "needs attention" list, and finally reaches for the Cases tab to drill in.
const WPS: Waypoint[] = [
  { x: 700, y: 214, t: 0.9, hold: 1.7 }, // P1/P2/P3/P4 counters
  { x: 650, y: 800, t: 0.95, hold: 1.7 }, // source health (azure_sentinel / aws_securityhub · Ok)
  { x: 578, y: 966, t: 0.85, hold: 1.6 }, // first P1 in "needs attention"
  { x: 635, y: 28, t: 0.8, hold: 0.55, click: true }, // → Cases tab
];

const SPOT = [
  { t: 0.0, x: 404, y: 166, w: 1112, h: 112, dim: 0 },
  { t: 0.9, x: 404, y: 166, w: 1112, h: 112, dim: 0.5 },
  { t: 2.6, x: 404, y: 166, w: 1112, h: 112, dim: 0.5 },
  { t: 3.55, x: 404, y: 686, w: 548, h: 212, dim: 0.5 },
  { t: 5.3, x: 404, y: 686, w: 548, h: 212, dim: 0.5 },
  { t: 6.15, x: 404, y: 944, w: 1112, h: 196, dim: 0.5 },
  { t: 7.6, x: 404, y: 944, w: 1112, h: 196, dim: 0.5 },
  { t: 8.3, x: 404, y: 944, w: 1112, h: 196, dim: 0.0 },
];

export const Overview: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sample = cursorAt(frame, fps, WPS, 1560, 250);
  const s = rectAt(frame, fps, SPOT);

  return (
    <Screen name="overview" scrollY={0}>
      <Spotlight x={s.x} y={s.y} w={s.w} h={s.h} dim={s.dim} />
      <Cursor sample={sample} frame={frame} fps={fps} />
    </Screen>
  );
};
