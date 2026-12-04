import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

import { enter, progress } from "../anim";
import { Wordmark } from "../components/Brand";
import { Body, Eyebrow, H, Mono, Panel } from "../components/ui";
import { alpha, C } from "../theme";

// Flat, typography-led look: no glows, no pulsing rings, no gradients. One accent colour, used
// sparingly. Scenes hard-cut or fade quickly so the piece keeps its pace.

const Canvas: React.FC<{ children: React.ReactNode; pad?: string }> = ({ children, pad = "120px 84px" }) => (
  <AbsoluteFill style={{ backgroundColor: C.bg, padding: pad }}>{children}</AbsoluteFill>
);

/** A line that rises out of a mask, the way editorial title cards do. */
const Line: React.FC<{
  delay: number;
  size: number;
  color?: string;
  children: React.ReactNode;
  weight?: number;
}> = ({ delay, size, color = C.ink, children, weight = 700 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = progress(frame, fps, delay, delay + 0.5, Easing.bezier(0.2, 0.8, 0.2, 1));
  return (
    <div style={{ overflow: "hidden", paddingBottom: 6 }}>
      <div
        style={{
          transform: `translateY(${(1 - p) * 110}%)`,
          fontFamily: "inherit",
          fontSize: size,
          fontWeight: weight,
          lineHeight: 1.04,
          letterSpacing: "-0.02em",
          color,
        }}
      >
        {children}
      </div>
    </div>
  );
};

/** Scene 1 — hook. A specific, uncomfortable moment the viewer recognises, then the question. */
export const Hook: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const out = interpolate(frame, [3.4 * fps, 3.9 * fps], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <Canvas>
      <div style={{ opacity: out, height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
        <div style={enter(frame, fps, 0, 0.4, 0)}>
          <Mono size={26} color={C.inkMuted}>
            NIGHT SHIFT · 02:14
          </Mono>
        </div>
        <div>
          <Line delay={0.2} size={150} color={C.ink}>
            It's 2:14 a.m.
          </Line>
          <Line delay={1.0} size={150} color={C.inkMuted}>
            An alert fired.
          </Line>
          <Line delay={2.0} size={150} color={C.accent}>
            Who's on it?
          </Line>
        </div>
      </div>
    </Canvas>
  );
};

/** Scene 2 — the problem, stated plainly. */
export const Problem: React.FC = () => (
  <Canvas>
    <div style={{ height: "100%", display: "flex", flexDirection: "column", justifyContent: "center" }}>
      <Line delay={0} size={104}>
        Alerts arrive
      </Line>
      <Line delay={0.5} size={104}>
        faster than teams
      </Line>
      <Line delay={1.0} size={104} color={C.inkMuted}>
        can investigate.
      </Line>
    </div>
  </Canvas>
);

const EVENTS = [
  { t: "02:14", label: "Sign-in from an unfamiliar country", tech: "T1078" },
  { t: "02:16", label: "Inbox forwarding rule created", tech: "T1114.003" },
  { t: "02:19", label: "Mailbox items read in bulk", tech: "T1114" },
];

/** Scene 3 — the solution: a finished investigation in minutes, read-only, on your own tools. */
export const Solution: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const conf = progress(frame, fps, 1.2, 2.6, Easing.out(Easing.cubic));
  return (
    <Canvas pad="110px 84px">
      <div style={enter(frame, fps, 0, 0.5, 0)}>
        <Eyebrow color={C.accent}>OwlSOC · investigated in minutes</Eyebrow>
      </div>
      <div style={{ marginTop: 22 }}>
        <Line delay={0.1} size={80}>
          Every alert, investigated.
        </Line>
      </div>

      <Panel pad={40} style={{ marginTop: 56, ...enter(frame, fps, 0.6, 0.6, 30) }}>
        <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
          <span style={{ fontSize: 24, fontWeight: 600, color: C.sevHigh }}>▲ High</span>
          <span style={{ color: C.borderStrong }}>|</span>
          <span style={{ fontSize: 24, fontWeight: 600, color: C.danger }}>◉ True positive</span>
        </div>
        <div style={{ fontSize: 44, fontWeight: 700, color: C.ink, marginTop: 20, lineHeight: 1.2, letterSpacing: "-0.01em" }}>
          Suspicious sign-in, then a new inbox rule
        </div>

        <div style={{ marginTop: 34, display: "flex", alignItems: "center", gap: 22 }}>
          <div style={{ flex: 1, height: 6, background: C.surface3, borderRadius: 3 }}>
            <div style={{ width: `${conf * 86}%`, height: "100%", background: C.accent, borderRadius: 3 }} />
          </div>
          <Mono size={24} color={C.ink}>
            {`${Math.round(conf * 86)}% confidence`}
          </Mono>
        </div>

        <div style={{ marginTop: 36, display: "flex", flexDirection: "column", gap: 20 }}>
          {EVENTS.map((e, i) => (
            <div
              key={e.t}
              style={{
                ...enter(frame, fps, 1.8 + i * 0.5, 0.45, 12),
                display: "flex",
                alignItems: "center",
                gap: 20,
                borderTop: `1px solid ${C.border}`,
                paddingTop: 18,
              }}
            >
              <Mono size={22} color={C.accent}>
                {e.t}
              </Mono>
              <span style={{ flex: 1, fontSize: 28, color: C.ink }}>{e.label}</span>
              <Mono size={22} color={C.owl}>
                {e.tech}
              </Mono>
            </div>
          ))}
        </div>
      </Panel>

      <div style={{ ...enter(frame, fps, 3.8, 0.5, 12), marginTop: 44 }}>
        <Body size={34} color={C.ink} style={{ fontWeight: 600 }}>
          Works with Microsoft Sentinel, Defender and AWS Security Hub.
        </Body>
      </div>
    </Canvas>
  );
};

/** Scene 4 — the human gate: nothing is contained without a person. */
export const Approve: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const clickAt = 2.6 * fps;
  const clicked = frame >= clickAt;
  // Cursor centre, in the action card's coordinates (Approve button ≈ x 794, y 291).
  const t = interpolate(frame, [1.0 * fps, clickAt], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });
  const cursorX = 480 + (794 - 480) * t;
  const cursorY = 430 + (291 - 430) * t;

  return (
    <Canvas pad="110px 84px">
      <Line delay={0} size={80}>
        Nothing is contained
      </Line>
      <Line delay={0.4} size={80} color={C.inkMuted}>
        without a person.
      </Line>

      <div style={{ position: "relative", marginTop: 60, ...enter(frame, fps, 0.6, 0.6, 24) }}>
        <Panel pad={40}>
          <Eyebrow>Recommended action</Eyebrow>
          <div style={{ fontSize: 40, fontWeight: 700, color: C.ink, marginTop: 16, lineHeight: 1.25 }}>
            Reset credentials and revoke sessions for j.doe@contoso.example
          </div>
          <div style={{ marginTop: 26 }}>
            <Mono size={22} color={clicked ? C.ok : C.sevMedium}>
              {clicked ? "APPROVED · analyst · logged" : "AWAITING APPROVAL"}
            </Mono>
          </div>
          <div style={{ marginTop: 30, display: "flex", justifyContent: "flex-end", gap: 16 }}>
            <span style={{ fontSize: 28, fontWeight: 600, color: C.ink, border: `1px solid ${C.borderStrong}`, borderRadius: 8, padding: "16px 32px" }}>
              Dismiss
            </span>
            <span
              style={{
                fontSize: 28,
                fontWeight: 700,
                color: C.accentInk,
                background: clicked ? C.ok : C.accent,
                borderRadius: 8,
                padding: "16px 36px",
              }}
            >
              {clicked ? "Approved" : "Approve"}
            </span>
          </div>
        </Panel>
        <div
          style={{
            position: "absolute",
            left: cursorX - 12,
            top: cursorY - 12,
            width: 24,
            height: 24,
            borderRadius: 9999,
            background: C.ink,
            border: `3px solid ${C.bg}`,
            opacity: frame >= 1.0 * fps ? 1 : 0,
          }}
        />
      </div>

      <div style={{ ...enter(frame, fps, clickAt / fps + 0.3, 0.5, 12), marginTop: 46 }}>
        <Body size={34} color={C.ink} style={{ fontWeight: 600 }}>
          Every decision is recorded.
        </Body>
      </div>
    </Canvas>
  );
};

const PILLARS = ["Read-only.", "Human-approved.", "Audited."];

/** Scene 5 — trust, as three plain statements. */
export const Proof: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <Canvas>
      <div style={{ height: "100%", display: "flex", flexDirection: "column", justifyContent: "center" }}>
        {PILLARS.map((p, i) => (
          <div key={p} style={{ borderTop: `1px solid ${C.border}`, padding: "26px 0" }}>
            <div style={{ ...enter(frame, fps, 0.2 + i * 0.45, 0.5, 18) }}>
              <H size={104} style={{ color: i === 1 ? C.accent : C.ink }}>
                {p}
              </H>
            </div>
          </div>
        ))}
      </div>
    </Canvas>
  );
};

/** Scene 6 — end card. Pilot offer stated without price or refund terms (not yet confirmed). */
export const CTA: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <Canvas>
      <div style={{ height: "100%", display: "flex", flexDirection: "column", justifyContent: "center" }}>
        <div style={enter(frame, fps, 0, 0.5, 0)}>
          <Wordmark size={64} />
        </div>
        <div style={{ marginTop: 64 }}>
          <Line delay={0.4} size={92}>
            Investigations in minutes.
          </Line>
          <Line delay={0.9} size={92} color={C.accent}>
            24/7.
          </Line>
        </div>
        <div style={{ ...enter(frame, fps, 1.8, 0.5, 14), marginTop: 56 }}>
          <Body size={36} color={C.ink} style={{ fontWeight: 600 }}>
            Request a pilot at owlsoc.com
          </Body>
        </div>
      </div>
    </Canvas>
  );
};
