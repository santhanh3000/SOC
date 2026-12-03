import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";

import { bodyFont, monoFont } from "../../fonts";
import { alpha, C } from "../../theme";
import { Cursor } from "../CursorSprite";
import { cursorAt, rectAt, track, Waypoint } from "../cursor";
import { Screen, Spotlight } from "../Screen";

// The investigation. The cursor walks the case top-to-bottom while the page scrolls under it and a
// spotlight follows: plain-language verdict → transparent triage scoring → evidence + pivot IDs →
// the human-approval gate, where it approves one containment action and the action trail records it.
// (Deterministic tier: the AI investigation / recommended-action panels are empty by design — the
// spotlight simply never dwells on them.)
const WPS: Waypoint[] = [
  { x: 600, y: 120, t: 0.8, hold: 1.6 }, // "what happened"
  { x: 600, y: 250, t: 0.7, hold: 1.5 }, // "how sure we are"
  { x: 520, y: 410, t: 1.0, hold: 1.6 }, // triage signal: severity_high +50
  { x: 580, y: 262, t: 0.7, hold: 1.4 }, // confidence / score 70.0
  { x: 1322, y: 512, t: 1.2, hold: 1.8 }, // SOURCE FINDINGS (PIVOT): SA-TP05a / SA-TP05b
  { x: 500, y: 530, t: 0.8, hold: 1.4 }, // entities: administrator@contoso.com
  { x: 477, y: 730, t: 1.3, hold: 1.6, click: true }, // Approve revoke_session
];

const SCROLL = [
  { t: 0, v: 0 },
  { t: 4.3, v: 0 },
  { t: 5.2, v: 250 },
  { t: 9.0, v: 250 },
  { t: 10.0, v: 560 },
  { t: 14.5, v: 560 }, // hold steady through the evidence dwell — cursor never drifts off it
  { t: 15.6, v: 878 },
  { t: 23, v: 878 },
];

const SPOT = [
  { t: 0.0, x: 400, y: 34, w: 1120, h: 286, dim: 0 },
  { t: 0.8, x: 400, y: 34, w: 1120, h: 286, dim: 0.5 },
  { t: 4.0, x: 400, y: 34, w: 1120, h: 286, dim: 0.5 },
  { t: 4.6, x: 400, y: 34, w: 1120, h: 286, dim: 0.12 },
  { t: 5.6, x: 400, y: 188, w: 1120, h: 268, dim: 0.12 },
  { t: 6.0, x: 400, y: 188, w: 1120, h: 268, dim: 0.5 },
  { t: 9.0, x: 400, y: 188, w: 1120, h: 268, dim: 0.5 },
  { t: 9.4, x: 400, y: 188, w: 1120, h: 268, dim: 0.12 },
  { t: 10.5, x: 400, y: 445, w: 1120, h: 150, dim: 0.12 },
  { t: 10.9, x: 400, y: 445, w: 1120, h: 150, dim: 0.5 },
  { t: 14.2, x: 400, y: 445, w: 1120, h: 150, dim: 0.5 },
  { t: 14.6, x: 400, y: 445, w: 1120, h: 150, dim: 0.12 },
  { t: 15.6, x: 400, y: 602, w: 1120, h: 272, dim: 0.12 },
  { t: 16.0, x: 400, y: 602, w: 1120, h: 272, dim: 0.5 },
  { t: 22.0, x: 400, y: 602, w: 1120, h: 272, dim: 0.5 },
  { t: 22.8, x: 400, y: 602, w: 1120, h: 272, dim: 0.22 },
];

const CLICK_SEC = 16.0; // approx frame the Approve press fires (settle into the last waypoint)

export const Case: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scrollY = track(frame, fps, SCROLL);
  const sample = cursorAt(frame, fps, WPS, 996, 278);
  const s = rectAt(frame, fps, SPOT);

  // pending → approved pill swap, and the action-trail line sliding in, both after the click
  const appr = interpolate(frame, [CLICK_SEC * fps, (CLICK_SEC + 0.8) * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const trailIn = interpolate(frame, [(CLICK_SEC + 0.3) * fps, (CLICK_SEC + 1.1) * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <Screen name="case" scrollY={scrollY}>
      <Spotlight x={s.x} y={s.y} w={s.w} h={s.h} dim={s.dim} />

      {/* approved pill covering the row-1 "pending approval" pill (scroll is fixed at 878 here) */}
      {appr > 0 && (
        <div
          style={{
            position: "absolute",
            left: 1369,
            top: 690,
            width: 119,
            height: 34,
            opacity: appr,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 6,
            borderRadius: 9999,
            fontFamily: bodyFont,
            fontSize: 17,
            fontWeight: 600,
            color: C.ok,
            background: "#0E1B17",
            border: `1px solid ${alpha(C.ok, 0.45)}`,
          }}
        >
          <span>✓</span> approved
        </div>
      )}

      {/* action-trail line — appears inside the "ACTION TRAIL" panel after approval */}
      {trailIn > 0 && (
        <div
          style={{
            position: "absolute",
            left: 425,
            top: 852,
            width: 1070,
            opacity: trailIn,
            transform: `translateY(${(1 - trailIn) * 10}px)`,
            display: "flex",
            alignItems: "center",
            gap: 12,
            background: alpha(C.ok, 0.07),
            border: `1px solid ${alpha(C.ok, 0.28)}`,
            borderRadius: 12,
            padding: "12px 18px",
          }}
        >
          <span style={{ color: C.ok, fontSize: 19 }}>✓</span>
          <span style={{ fontFamily: monoFont, fontSize: 17, color: C.ink }}>
            02:24:31Z · approved · revoke_session → administrator@contoso.com · approver@acme.demo · immutably audited
          </span>
        </div>
      )}

      <Cursor sample={sample} frame={frame} fps={fps} />
    </Screen>
  );
};
