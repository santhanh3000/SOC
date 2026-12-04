// LinkedIn promo timeline (4:5 feed format). Scene lengths in frames at 30 fps. Each boundary
// is a short crossfade, so the total is the sum of scenes minus the overlaps.

import { FPS } from "../theme";

export const LI_FPS = FPS;
export const LI_WIDTH = 1080;
export const LI_HEIGHT = 1350;

export const LI_TRANSITION = 8;

export const LI_SCENES = {
  hook: 120, // 4.0s — 2:14 a.m., who's on it?
  problem: 105, // 3.5s — the backlog
  solution: 210, // 7.0s — a finished investigation
  approve: 165, // 5.5s — nothing without a person
  proof: 105, // 3.5s — read-only, human-approved, audited
  cta: 150, // 5.0s — end card
} as const;

const SCENE_COUNT = Object.keys(LI_SCENES).length;

/** Total frames after the crossfades (each of the SCENE_COUNT - 1 boundaries overlaps). */
export const LI_TOTAL_FRAMES =
  Object.values(LI_SCENES).reduce((a, b) => a + b, 0) - LI_TRANSITION * (SCENE_COUNT - 1);
