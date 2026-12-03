// Burned-in captions for muted autoplay (the hero use-case). Hand-authored to the composition
// timeline in GLOBAL milliseconds. Every line is specific + defensible — no "100%", no "never
// misses". Also the single source for the .srt sidecar (see README).
//
// Caption shape matches @remotion/captions' Caption type.
export type Caption = {
  text: string;
  startMs: number;
  endMs: number;
  timestampMs: number | null;
  confidence: number | null;
};

const s = (sec: number) => Math.round(sec * 1000);
const cap = (text: string, from: number, to: number): Caption => ({
  text,
  startMs: s(from),
  endMs: s(to),
  timestampMs: null,
  confidence: null,
});

export const CAPTIONS: Caption[] = [
  // Problem
  cap("Security teams face thousands of alerts a day.", 0.5, 4.0),
  cap("Most never get a real investigation.", 4.3, 7.1),
  // Connect
  cap("OwlSOC connects to Sentinel, Defender and AWS —", 7.9, 11.6),
  cap("read-only, no agents, set up in minutes.", 11.8, 15.5),
  // Investigate
  cap("An alert fires — OwlSOC investigates it automatically.", 16.3, 20.3),
  cap("A plain-language verdict, with calibrated confidence.", 20.7, 24.6),
  cap("An evidence-linked timeline and MITRE ATT&CK mapping.", 25.0, 29.2),
  cap("Every claim traces to the source — verify it in your own tools.", 29.6, 33.9),
  cap("And clear, recommended actions.", 34.4, 37.7),
  // Approve
  cap("Nothing is contained without a human approval.", 38.7, 43.1),
  cap("One click — and every action is immutably audited.", 43.6, 47.3),
  // CTA
  cap("From alert to analyst-grade investigation in minutes, 24/7.", 48.1, 52.1),
  cap("Start your 30-day refundable pilot at owlsoc.com.", 52.6, 55.4),
];
