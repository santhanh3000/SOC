import { useCurrentFrame, useVideoConfig } from "remotion";

import { Cursor } from "../CursorSprite";
import { cursorAt, rectAt, Waypoint } from "../cursor";
import { Screen, Spotlight } from "../Screen";

// A quick glance at connector health: two read-only connectors, both Ok, and the live pipeline.
const WPS: Waypoint[] = [
  { x: 500, y: 214, t: 0.9, hold: 1.1 }, // "CONNECTORS 2 · 2 healthy"
  { x: 1200, y: 394, t: 0.7, hold: 1.0 }, // azure_sentinel · Ok
  { x: 1200, y: 466, t: 0.5, hold: 0.9 }, // aws_securityhub · Ok
];

const SPOT = [
  { t: 0.0, x: 404, y: 166, w: 1112, h: 100, dim: 0 },
  { t: 1.0, x: 404, y: 166, w: 1112, h: 100, dim: 0.42 },
  { t: 2.0, x: 404, y: 166, w: 1112, h: 100, dim: 0.42 },
  { t: 2.3, x: 404, y: 310, w: 1112, h: 210, dim: 0.42 },
  { t: 4.4, x: 404, y: 310, w: 1112, h: 210, dim: 0.42 },
  { t: 4.9, x: 404, y: 310, w: 1112, h: 210, dim: 0 },
];

export const Sources: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sample = cursorAt(frame, fps, WPS, 900, 300);
  const s = rectAt(frame, fps, SPOT);

  return (
    <Screen name="sources" scrollY={0}>
      <Spotlight x={s.x} y={s.y} w={s.w} h={s.h} dim={s.dim} />
      <Cursor sample={sample} frame={frame} fps={fps} />
    </Screen>
  );
};
