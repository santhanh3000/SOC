import { Caption } from "../captions";
import { startSec, TourSceneId } from "./tourTimeline";

// Captions describe ONLY what is actually on screen, in scene-local seconds → global ms. Voice:
// technical, for a client's own security/IT staff. No claims the demo tier doesn't show (this is
// the deterministic, no-AI-key tier — so nothing here promises an AI timeline / MITRE on the case
// page; the settings line states plainly that AI investigation is switched off here).
const line = (scene: TourSceneId, from: number, to: number, text: string): Caption => ({
  text,
  startMs: Math.round((startSec(scene) + from) * 1000),
  endMs: Math.round((startSec(scene) + to) * 1000),
  timestampMs: null,
  confidence: null,
});

export const CAPTIONS_TOUR: Caption[] = [
  line("overview", 0.5, 4.1, "Your command centre — every open case, by priority, at a glance."),
  line("overview", 4.4, 8.6, "Two read-only connectors, healthy — 15 cases triaged so far."),

  line("cases", 0.4, 3.4, "Open the case list — sorted by priority and severity."),
  line("cases", 3.7, 6.7, "A P1: an unfamiliar sign-in for an admin. Let's open it."),

  line("case", 0.5, 4.4, "Every case opens with a plain-language summary — what happened, why it matters, how sure we are."),
  line("case", 4.8, 9.0, "Triage is transparent: the score is shown with each signal and its weight."),
  line("case", 9.4, 13.8, "The evidence is kept — entities, indicators, and the source IDs to pivot back into your own tool."),
  line("case", 14.2, 18.0, "Containment is only ever recommended — never executed on its own."),
  line("case", 18.4, 22.6, "A human approves each action — then, and only then, it runs. Immutably audited."),

  line("sources", 0.4, 4.6, "Connector health and the live pipeline — what's flowing in, and whether it's alive."),

  line("settings", 0.4, 4.0, "AI investigation is enabled per tenant — off here, so triage stays deterministic."),
  line("settings", 4.3, 7.6, "Email routing, rate limits, residency and audit export — all yours to control."),

  line("cta", 0.6, 4.2, "Investigates every alert in under two minutes — you stay in control."),
  line("cta", 4.5, 7.6, "Start your 30-day refundable pilot — owlsoc.com"),
];
