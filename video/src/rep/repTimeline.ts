import { FPS } from "../theme";

// Rep induction video — the scene plan.
//
// Audience is a NEW SELF-EMPLOYED SALES REP on their first day, not a prospect. It answers, in
// order: what am I selling, what must I never claim, what does it cost, how do I get paid, and
// where do I find the materials.
//
// Kept to ~95s. This plays inside the CRM onboarding page; anything longer gets skipped.

export const sec = (s: number) => Math.round(s * FPS);

export interface RepScene {
  id: string;
  start: number;
  duration: number;
}

const plan: Array<[string, number]> = [
  ["title", 6],
  ["problem", 14],
  ["layer", 14],
  ["rules", 14],
  ["tiers", 15],
  ["commission", 18],
  ["neverSay", 10],
  ["cta", 6],
];

export const REP_SCENES: RepScene[] = (() => {
  let cursor = 0;
  return plan.map(([id, seconds]) => {
    const scene = { id, start: cursor, duration: sec(seconds) };
    cursor += scene.duration;
    return scene;
  });
})();

export const scene = (id: string): RepScene => {
  const found = REP_SCENES.find((s) => s.id === id);
  if (!found) throw new Error(`unknown rep scene: ${id}`);
  return found;
};

export const REP_TOTAL_FRAMES = REP_SCENES.reduce((total, s) => total + s.duration, 0);
