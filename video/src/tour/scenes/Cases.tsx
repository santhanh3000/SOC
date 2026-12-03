import { useCurrentFrame, useVideoConfig } from "remotion";

import { Cursor } from "../CursorSprite";
import { cursorAt, rectAt, Waypoint } from "../cursor";
import { Screen, Spotlight } from "../Screen";

// The case list. Cursor reads the top P1 row across — priority, severity, status — then clicks the
// title to open it.
const WPS: Waypoint[] = [
  { x: 440, y: 278, t: 1.0, hold: 1.0 }, // P1 badge
  { x: 700, y: 278, t: 0.5, hold: 0.8 }, // "high" severity
  { x: 996, y: 278, t: 0.55, hold: 0.9, click: true }, // title → open case
];

const ROW = { x: 404, y: 258, w: 1112, h: 40 };
const SPOT = [
  { t: 0.0, ...ROW, dim: 0 },
  { t: 1.0, ...ROW, dim: 0.52 },
  { t: 3.9, ...ROW, dim: 0.52 },
  { t: 4.4, ...ROW, dim: 0 },
];

export const Cases: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sample = cursorAt(frame, fps, WPS, 635, 28);
  const s = rectAt(frame, fps, SPOT);

  return (
    <Screen name="cases" scrollY={0}>
      <Spotlight x={s.x} y={s.y} w={s.w} h={s.h} dim={s.dim} />
      <Cursor sample={sample} frame={frame} fps={fps} />
    </Screen>
  );
};
