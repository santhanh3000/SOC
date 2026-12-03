// Tour scene lengths (frames @ 30fps) and the global start offset of each scene once the
// TransitionSeries cross-fades overlap them. Captions read the GLOBAL frame, so they need these
// offsets to line up with what's on screen.
import { FPS } from "../theme";

export const TFADE = 14; // cross-fade length between screens (a "page load" beat)

export const TOUR_SCENES = [
  { id: "overview", dur: 270 },
  { id: "cases", dur: 210 },
  { id: "case", dur: 690 },
  { id: "sources", dur: 150 },
  { id: "settings", dur: 240 },
  { id: "cta", dur: 240 },
] as const;

export type TourSceneId = (typeof TOUR_SCENES)[number]["id"];

// Global start FRAME of each scene (each transition overlaps the previous scene's tail by TFADE).
export const START_FRAME: Record<string, number> = (() => {
  const out: Record<string, number> = {};
  let acc = 0;
  TOUR_SCENES.forEach((s, i) => {
    out[s.id] = acc - i * TFADE;
    acc += s.dur;
  });
  return out;
})();

/** Start time of a scene in SECONDS (for authoring captions in scene-local time). */
export const startSec = (id: TourSceneId): number => START_FRAME[id] / FPS;

export const TOUR_TOTAL_FRAMES =
  TOUR_SCENES.reduce((n, s) => n + s.dur, 0) - (TOUR_SCENES.length - 1) * TFADE;
