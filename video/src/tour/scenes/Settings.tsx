import { useCurrentFrame, useVideoConfig } from "remotion";

import { Cursor } from "../CursorSprite";
import { cursorAt, rectAt, track, Waypoint } from "../cursor";
import { Screen, Spotlight } from "../Screen";

// Response settings — the controls that make the empty AI panels honest: AI investigation is a
// per-tenant switch (off here → deterministic triage), plus email routing and tenant audit export.
const WPS: Waypoint[] = [
  { x: 1473, y: 251, t: 0.9, hold: 1.4 }, // AI-powered investigation toggle (off)
  { x: 1456, y: 621, t: 0.8, hold: 1.2 }, // service-desk email toggle
  { x: 1456, y: 791, t: 0.5, hold: 1.0 }, // staff email toggle
  { x: 500, y: 1018, t: 1.0, hold: 1.2 }, // Download audit log (after scroll)
];

const SCROLL = [
  { t: 0, v: 0 },
  { t: 5.0, v: 0 },
  { t: 5.9, v: 480 },
  { t: 8, v: 480 },
];

const SPOT = [
  { t: 0.0, x: 404, y: 196, w: 1112, h: 150, dim: 0 },
  { t: 0.9, x: 404, y: 196, w: 1112, h: 150, dim: 0.46 },
  { t: 2.3, x: 404, y: 196, w: 1112, h: 150, dim: 0.46 },
  { t: 2.7, x: 404, y: 196, w: 1112, h: 150, dim: 0.12 },
  { t: 3.1, x: 404, y: 540, w: 1112, h: 300, dim: 0.12 },
  { t: 3.4, x: 404, y: 540, w: 1112, h: 300, dim: 0.46 },
  { t: 5.0, x: 404, y: 540, w: 1112, h: 300, dim: 0.46 },
  { t: 5.4, x: 404, y: 540, w: 1112, h: 300, dim: 0.12 },
  { t: 6.8, x: 404, y: 958, w: 1112, h: 120, dim: 0.12 },
  { t: 7.1, x: 404, y: 958, w: 1112, h: 120, dim: 0.46 },
  { t: 7.8, x: 404, y: 958, w: 1112, h: 120, dim: 0.46 },
];

export const Settings: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scrollY = track(frame, fps, SCROLL);
  const sample = cursorAt(frame, fps, WPS, 900, 300);
  const s = rectAt(frame, fps, SPOT);

  return (
    <Screen name="settings" scrollY={scrollY}>
      <Spotlight x={s.x} y={s.y} w={s.w} h={s.h} dim={s.dim} />
      <Cursor sample={sample} frame={frame} fps={fps} />
    </Screen>
  );
};
