import { FPS } from "./theme";

// Single source of truth for scene timing so scenes + captions never drift. Durations in frames.
export const TRANSITION = 18; // crossfade length between scenes (0.6s)

export const SCENES = {
  problem: 8 * FPS, // 240
  connect: 9 * FPS, // 270
  investigate: 23 * FPS, // 690 — the showpiece
  approve: 10 * FPS, // 300
  cta: 8 * FPS, // 240
} as const;

export const SCENE_LIST = [
  SCENES.problem,
  SCENES.connect,
  SCENES.investigate,
  SCENES.approve,
  SCENES.cta,
];

// TransitionSeries overlaps adjacent scenes, so the total is shorter than the sum.
export const TOTAL_FRAMES =
  SCENE_LIST.reduce((a, b) => a + b, 0) - (SCENE_LIST.length - 1) * TRANSITION;
