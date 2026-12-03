// The cursor "humaniser". A fake cursor reads as cheap the moment it moves like a robot — constant
// velocity, dead-straight lines, instant clicks. This engine drives it the way a hand does:
//   • per-segment ease-in-out — accelerate off the mark, decelerate into the target (soft landing)
//   • variable speed — each move has its own duration, so the pace is never metronomic
//   • micro-pauses — the cursor rests (dwells) on a thing before doing anything to it
//   • a settle before each click — it arrives, sits for a couple hundred ms, THEN presses
//   • a click that overshoots a touch and settles back, with a press dip + ripple
//   • a faint, ever-present idle drift so even a "still" cursor breathes
// Everything is a pure function of the frame (Remotion requirement — no CSS transitions).
import { Easing, interpolate } from "remotion";

// Ease-in-out with a long, soft decel — the natural shape of a hand moving to a target.
const MOVE = Easing.bezier(0.42, 0.0, 0.18, 1);
// A move that ends in a click: slight overshoot past the target, then settle back onto it.
const MOVE_TO_CLICK = Easing.bezier(0.34, 1.18, 0.64, 1);

export type Waypoint = {
  x: number; // target x in window (composition) coords
  y: number; // target y
  t: number; // seconds to TRAVEL here from the previous point
  hold?: number; // seconds to dwell here after arriving (the micro-pause / reading time)
  click?: boolean; // press at this stop (fires after a short settle into the hold)
};

type Seg = {
  x: number;
  y: number;
  fromX: number;
  fromY: number;
  startF: number;
  arrive: number;
  depart: number;
  clickAt: number | null;
  click: boolean;
};

const SETTLE_SEC = 0.2; // arrive → (settle) → click

function build(wps: Waypoint[], fps: number, startX: number, startY: number): Seg[] {
  const segs: Seg[] = [];
  let f = 0;
  let px = startX;
  let py = startY;
  for (const w of wps) {
    const travel = Math.round(w.t * fps);
    const hold = Math.round((w.hold ?? 0) * fps);
    const arrive = f + travel;
    const depart = arrive + hold;
    const clickAt = w.click ? arrive + Math.min(hold, Math.round(SETTLE_SEC * fps)) : null;
    segs.push({ x: w.x, y: w.y, fromX: px, fromY: py, startF: f, arrive, depart, clickAt, click: !!w.click });
    px = w.x;
    py = w.y;
    f = depart;
  }
  return segs;
}

export type CursorSample = {
  x: number;
  y: number;
  press: number; // 0..1..0 press dip around a click
  clicks: { frame: number; x: number; y: number }[];
};

/** Sample the cursor's state at `frame`, given its waypoints and where it entered from. */
export function cursorAt(
  frame: number,
  fps: number,
  wps: Waypoint[],
  startX: number,
  startY: number,
): CursorSample {
  const segs = build(wps, fps, startX, startY);
  const last = segs[segs.length - 1];

  let x = startX;
  let y = startY;
  if (segs.length === 0 || frame <= segs[0].startF) {
    x = startX;
    y = startY;
  } else if (frame >= last.depart) {
    x = last.x;
    y = last.y;
  } else {
    const s = segs.find((seg) => frame < seg.depart) ?? last;
    if (frame < s.arrive) {
      const p = interpolate(frame, [s.startF, s.arrive], [0, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
        easing: s.click ? MOVE_TO_CLICK : MOVE,
      });
      x = s.fromX + (s.x - s.fromX) * p;
      y = s.fromY + (s.y - s.fromY) * p;
    } else {
      x = s.x;
      y = s.y;
    }
  }

  // Faint idle drift (a couple of px) — two out-of-phase sines so it never looks periodic. Keeps a
  // resting cursor alive without ever reading as a wobble.
  const driftX = Math.sin(frame / 13.3) * 0.9 + Math.sin(frame / 27.7) * 0.5;
  const driftY = Math.cos(frame / 16.1) * 0.8 + Math.sin(frame / 31.3) * 0.4;

  const clicks = segs
    .filter((s) => s.clickAt != null)
    .map((s) => ({ frame: s.clickAt as number, x: s.x, y: s.y }));
  let press = 0;
  for (const c of clicks) {
    press = Math.max(
      press,
      interpolate(frame, [c.frame - 3, c.frame, c.frame + 6], [0, 1, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      }),
    );
  }

  return { x: x + driftX, y: y + driftY, press, clicks };
}

/** Keyframe interpolation over [{t (sec), v}] — for scroll + spotlight tracks. */
export function track(
  frame: number,
  fps: number,
  kfs: { t: number; v: number }[],
  easing = MOVE,
): number {
  const times = kfs.map((k) => k.t * fps);
  const vals = kfs.map((k) => k.v);
  return interpolate(frame, times, vals, {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing,
  });
}

export type RectKF = { t: number; x: number; y: number; w: number; h: number; dim: number };

/** Interpolate a spotlight rectangle (+ its dim) across keyframes — the focus that follows the cursor. */
export function rectAt(frame: number, fps: number, kfs: RectKF[]) {
  const f = (k: keyof RectKF) => track(frame, fps, kfs.map((kf) => ({ t: kf.t, v: kf[k] })));
  return { x: f("x"), y: f("y"), w: f("w"), h: f("h"), dim: f("dim") };
}
