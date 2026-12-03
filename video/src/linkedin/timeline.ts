// LinkedIn promo timeline (4:5 feed format). Scene lengths in frames at 30 fps. Each boundary
// is a 12-frame crossfade, so the total is the sum of scenes minus the overlaps.

import { FPS } from "../theme";

export const LI_FPS = FPS;
export const LI_WIDTH = 1080;
export const LI_HEIGHT = 1350;

export const LI_TRANSITION = 12;

export const LI_SCENES = {
  hook: 135, // 4.5s  — the flood
  flow: 165, // 5.5s  — connect + pipeline
  case: 240, // 8s    — the investigation
  approve: 180, // 6s — human approval gate
  proof: 120, // 4s    — trust pillars
  cta: 150, // 5s     — payoff + pilot
} as const;

const SCENE_COUNT = Object.keys(LI_SCENES).length;

/** Total frames after the crossfades (each of the SCENE_COUNT - 1 boundaries overlaps). */
export const LI_TOTAL_FRAMES =
  Object.values(LI_SCENES).reduce((a, b) => a + b, 0) - LI_TRANSITION * (SCENE_COUNT - 1);
