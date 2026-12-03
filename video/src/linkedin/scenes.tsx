import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

import { enter, progress } from "../anim";
import { Backdrop } from "../components/Backdrop";
import { Lockup, OwlMark, Wordmark } from "../components/Brand";
import { Body, Eyebrow, H, IllustrativeTag, Mono, Panel } from "../components/ui";
import { alpha, C } from "../theme";

// Deterministic pseudo-random so the alert flood is identical on every render.
const rand = (i: number) => {
  const x = Math.sin(i * 12.9898) * 43758.5453;
  return x - Math.floor(x);
};

const SEV = [C.sevCritical, C.sevHigh, C.sevMedium, C.sevLow, C.sevInfo];

/** Scene 1 — hook: an alert flood, then the line that lands. */
export const Hook: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const dim = interpolate(frame, [2.2 * fps, 3.2 * fps], [1, 0.25], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <Backdrop>
      <AbsoluteFill style={{ padding: "150px 60px 0", opacity: dim }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {Array.from({ length: 16 }).map((_, i) => {
            const r = rand(i + 1);
            const appear = progress(frame, fps, r * 1.6, r * 1.6 + 0.4);
            const sev = SEV[Math.min(4, Math.floor(r * 5))];
            return (
              <div
                key={i}
                style={{
                  opacity: appear,
                  transform: `translateX(${(1 - appear) * -40}px)`,
                  display: "flex",
                  alignItems: "center",
                  gap: 16,
                  height: 58,
                  borderRadius: 12,
                  padding: "0 20px",
                  background: C.surface,
                  border: `1px solid ${alpha(sev, 0.35)}`,
                }}
              >
                <span style={{ width: 12, height: 12, borderRadius: 9999, background: sev }} />
                <span style={{ flex: 1, height: 8, borderRadius: 9999, background: alpha(C.inkFaint, 0.4) }} />
                <span style={{ width: 120, height: 8, borderRadius: 9999, background: alpha(C.inkFaint, 0.25) }} />
              </div>
            );
          })}
        </div>
      </AbsoluteFill>

      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: 70 }}>
        <div
          style={{
            ...enter(frame, fps, 2.6, 0.7),
            textAlign: "center",
            background: alpha(C.bg, 0.82),
            borderRadius: 28,
            padding: "56px 60px",
            boxShadow: `0 0 120px 60px ${alpha(C.bg, 0.82)}`,
          }}
        >
          <H size={112} style={{ lineHeight: 1.04 }}>
            Thousands of alerts.
          </H>
          <H size={112} style={{ lineHeight: 1.04, color: C.inkMuted }}>
            Not enough analysts.
          </H>
          <Body size={36} style={{ marginTop: 30 }}>
            Most never get a real investigation.
          </Body>
        </div>
      </AbsoluteFill>
    </Backdrop>
  );
};

const SOURCES = ["Microsoft Sentinel", "Microsoft Defender", "AWS Security Hub"];

/** Scene 2 — connect (read-only) and the pipeline into one AI analyst layer. */
export const Flow: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pulse = 1 + 0.05 * Math.sin((frame / fps) * ((2 * Math.PI) / 1.6));
  const lineP = progress(frame, fps, 1.4, 2.6);
  const outP = progress(frame, fps, 3.2, 4.0);

  return (
    <Backdrop>
      <AbsoluteFill style={{ alignItems: "center", padding: "130px 80px 0" }}>
        <div style={{ ...enter(frame, fps, 0, 0.6, 0), textAlign: "center" }}>
          <Eyebrow color={C.accent}>Connect · read-only</Eyebrow>
          <H size={70} style={{ marginTop: 18 }}>
            Plugs into the tools you already run.
          </H>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 22, marginTop: 60, width: "100%" }}>
          {SOURCES.map((s, i) => (
            <div
              key={s}
              style={{
                ...enter(frame, fps, 0.3 + i * 0.22, 0.5, 14),
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                background: C.surface,
                border: `1px solid ${C.border}`,
                borderRadius: 18,
                padding: "26px 34px",
              }}
            >
              <span style={{ fontFamily: "inherit", fontSize: 34, fontWeight: 600, color: C.ink }}>{s}</span>
              <span
                style={{
                  fontSize: 22,
                  color: C.ok,
                  background: alpha(C.ok, 0.1),
                  borderRadius: 9999,
                  padding: "6px 16px",
                }}
              >
                ● connected
              </span>
            </div>
          ))}
        </div>

        {/* connector line */}
        <div
          style={{
            width: 4,
            height: 110 * lineP,
            background: `linear-gradient(${C.accent}, ${alpha(C.accent, 0.2)})`,
            borderRadius: 4,
            marginTop: 10,
          }}
        />

        <div
          style={{
            position: "relative",
            marginTop: 20,
            opacity: lineP,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            width: 230,
            height: 230,
          }}
        >
          <div
            style={{
              position: "absolute",
              inset: 0,
              borderRadius: 9999,
              border: `2px solid ${alpha(C.accent, 0.5)}`,
              transform: `scale(${pulse})`,
            }}
          />
          <OwlMark size={170} />
        </div>

        <div style={{ ...enter(frame, fps, 2.8, 0.6, 14), marginTop: 26 }}>
          <Wordmark size={60} />
        </div>
        <div style={{ ...enter(frame, fps, 2.8, 0.6, 14), textAlign: "center", marginTop: 6 }}>
          <Body size={34} color={C.inkMuted}>
            Triage · investigation · report — automatically.
          </Body>
        </div>

        <div
          style={{
            opacity: outP,
            transform: `translateY(${(1 - outP) * 16}px)`,
            marginTop: 40,
            display: "flex",
            gap: 14,
          }}
        >
          {["Triage", "Investigate", "Report"].map((t) => (
            <span
              key={t}
              style={{
                fontSize: 26,
                fontWeight: 600,
                color: C.accentInk,
                background: C.accent,
                borderRadius: 12,
                padding: "12px 22px",
              }}
            >
              {t}
            </span>
          ))}
        </div>
      </AbsoluteFill>
    </Backdrop>
  );
};

/** Scene 3 — the investigation: a verdict, calibrated confidence, and an evidence-linked timeline. */
export const Case: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const conf = progress(frame, fps, 1.6, 3.2, Easing.out(Easing.cubic));
  const events = [
    { t: "09:12", label: "Sign-in from an unfamiliar location", tech: "T1078" },
    { t: "09:14", label: "Inbox forwarding rule created", tech: "T1114.003" },
    { t: "09:19", label: "Mailbox items accessed in bulk", tech: "T1114" },
  ];

  return (
    <Backdrop>
      <AbsoluteFill style={{ padding: "120px 80px 0" }}>
        <div style={{ ...enter(frame, fps, 0, 0.6, 0) }}>
          <Eyebrow color={C.accent}>Investigate · automatic</Eyebrow>
          <H size={64} style={{ marginTop: 16 }}>
            From alert to verdict in minutes.
          </H>
        </div>

        <Panel pad={36} style={{ marginTop: 48, ...enter(frame, fps, 0.6, 0.7, 26) }}>
          <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
            <span
              style={{
                fontSize: 22,
                color: C.sevHigh,
                background: alpha(C.sevHigh, 0.12),
                borderRadius: 9999,
                padding: "6px 16px",
                boxShadow: `inset 0 0 0 1px ${alpha(C.sevHigh, 0.35)}`,
              }}
            >
              ▲ High
            </span>
            <span
              style={{
                fontSize: 22,
                color: C.danger,
                background: alpha(C.danger, 0.12),
                borderRadius: 9999,
                padding: "6px 16px",
                boxShadow: `inset 0 0 0 1px ${alpha(C.danger, 0.35)}`,
              }}
            >
              ◉ True positive
            </span>
          </div>
          <div style={{ fontSize: 40, fontWeight: 700, color: C.ink, marginTop: 22, lineHeight: 1.2 }}>
            Suspicious sign-in followed by a new inbox rule
          </div>
          <Mono size={20} color={C.inkMuted}>
            incident · acct j.doe@contoso.example
          </Mono>

          <div style={{ marginTop: 30 }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 24, color: C.inkMuted }}>
              <span>Confidence</span>
              <span style={{ color: C.ink, fontWeight: 600 }}>{Math.round(conf * 86)}%</span>
            </div>
            <div style={{ height: 12, borderRadius: 9999, background: C.surface3, marginTop: 12 }}>
              <div
                style={{
                  width: `${conf * 86}%`,
                  height: "100%",
                  borderRadius: 9999,
                  background: C.accent,
                }}
              />
            </div>
          </div>

          <div style={{ marginTop: 34, display: "flex", flexDirection: "column", gap: 18 }}>
            {events.map((e, i) => {
              const d = 2.0 + i * 0.7;
              return (
                <div
                  key={e.t}
                  style={{
                    ...enter(frame, fps, d, 0.5, 12),
                    display: "flex",
                    alignItems: "center",
                    gap: 18,
                    fontSize: 27,
                    color: C.ink,
                  }}
                >
                  <Mono size={20} color={C.accent}>
                    {e.t}
                  </Mono>
                  <span style={{ flex: 1 }}>{e.label}</span>
                  <Mono size={20} color={C.owl}>
                    {e.tech}
                  </Mono>
                </div>
              );
            })}
          </div>
        </Panel>

        <div style={{ ...enter(frame, fps, 4.6, 0.6, 14), marginTop: 36 }}>
          <Body size={34} color={C.ink} style={{ fontWeight: 600 }}>
            Every claim traces back to its source — so you can verify it in your own tools.
          </Body>
        </div>
        <div style={{ ...enter(frame, fps, 4.6, 0.6, 14), marginTop: 26 }}>
          <IllustrativeTag />
        </div>
      </AbsoluteFill>
    </Backdrop>
  );
};

/** Scene 4 — the human gate: AI recommends, a person approves, the action is audited. */
export const Approve: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const clickAt = 2.8 * fps;
  const clicked = frame >= clickAt;
  // Cursor centre, in the action container's coordinates (Approve button ≈ x 794, y 291).
  const cursorX = interpolate(frame, [1.2 * fps, clickAt], [480, 794], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });
  const cursorY = interpolate(frame, [1.2 * fps, clickAt], [430, 291], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });
  const pressed = clicked && frame < clickAt + 6;

  return (
    <Backdrop>
      <AbsoluteFill style={{ padding: "120px 80px 0" }}>
        <div style={enter(frame, fps, 0, 0.6, 0)}>
          <Eyebrow color={C.accent}>Respond · human approval</Eyebrow>
          <H size={64} style={{ marginTop: 16 }}>
            Nothing is contained without a person.
          </H>
        </div>

        <div style={{ position: "relative", marginTop: 52, ...enter(frame, fps, 0.5, 0.7, 26) }}>
          <Panel pad={36}>
            <div style={{ fontSize: 22, color: C.inkFaint, letterSpacing: "0.12em", textTransform: "uppercase" }}>
              Recommended action
            </div>
            <div style={{ fontSize: 38, fontWeight: 700, color: C.ink, marginTop: 14, lineHeight: 1.25 }}>
              Reset credentials and revoke active sessions for j.doe@contoso.example
            </div>
            <div style={{ marginTop: 22, display: "flex", gap: 14, alignItems: "center" }}>
              <span
                style={{
                  fontSize: 22,
                  color: clicked ? C.ok : C.sevMedium,
                  background: alpha(clicked ? C.ok : C.sevMedium, 0.12),
                  borderRadius: 9999,
                  padding: "6px 16px",
                }}
              >
                {clicked ? "✓ Approved by analyst" : "◆ Awaiting approval"}
              </span>
            </div>
            <div
              style={{
                marginTop: 28,
                display: "flex",
                justifyContent: "flex-end",
                gap: 16,
              }}
            >
              <span
                style={{
                  fontSize: 28,
                  fontWeight: 600,
                  color: C.ink,
                  border: `1px solid ${C.borderStrong}`,
                  borderRadius: 14,
                  padding: "16px 32px",
                }}
              >
                Dismiss
              </span>
              <span
                style={{
                  fontSize: 28,
                  fontWeight: 700,
                  color: C.accentInk,
                  background: clicked ? C.ok : C.accent,
                  borderRadius: 14,
                  padding: "16px 36px",
                  transform: pressed ? "scale(0.96)" : "scale(1)",
                }}
              >
                {clicked ? "Approved" : "Approve"}
              </span>
            </div>
          </Panel>

          {/* cursor */}
          <div
            style={{
              position: "absolute",
              left: cursorX - 17,
              top: cursorY - 17,
              width: 34,
              height: 34,
              borderRadius: 9999,
              background: alpha("#FFFFFF", 0.9),
              boxShadow: `0 0 0 6px ${alpha(C.accent, pressed ? 0.5 : 0.2)}`,
              opacity: frame >= 1.2 * fps ? 1 : 0,
            }}
          />
        </div>

        <div style={{ ...enter(frame, fps, clickAt / fps + 0.4, 0.6, 14), marginTop: 44 }}>
          <Body size={34} color={C.ink} style={{ fontWeight: 600 }}>
            One click — and every action is immutably audited.
          </Body>
        </div>
      </AbsoluteFill>
    </Backdrop>
  );
};

const PILLARS = [
  { h: "Read-only", s: "Least-privilege connectors. No write access by default." },
  { h: "Human-approved", s: "A hard rule, not a setting. Containment waits for a person." },
  { h: "Audited", s: "Every connector call, model action and response is recorded." },
];

/** Scene 5 — trust pillars. */
export const Proof: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <Backdrop>
      <AbsoluteFill style={{ padding: "130px 80px 0", justifyContent: "flex-start" }}>
        <div style={enter(frame, fps, 0, 0.6, 0)}>
          <Eyebrow color={C.accent}>Built to be trusted</Eyebrow>
          <H size={66} style={{ marginTop: 16 }}>
            Your SOC, under your control.
          </H>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 26, marginTop: 56 }}>
          {PILLARS.map((p, i) => (
            <Panel key={p.h} pad={34} style={enter(frame, fps, 0.5 + i * 0.4, 0.6, 22)}>
              <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
                <span
                  style={{
                    width: 56,
                    height: 56,
                    borderRadius: 9999,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontSize: 28,
                    color: C.accentInk,
                    background: C.accent,
                    flexShrink: 0,
                  }}
                >
                  ✓
                </span>
                <div>
                  <div style={{ fontSize: 40, fontWeight: 700, color: C.ink }}>{p.h}</div>
                  <div style={{ fontSize: 26, color: C.inkMuted, marginTop: 6, lineHeight: 1.4 }}>{p.s}</div>
                </div>
              </div>
            </Panel>
          ))}
        </div>
      </AbsoluteFill>
    </Backdrop>
  );
};

/** Scene 6 — payoff + pilot CTA. No price or refund terms: those are not yet confirmed in writing. */
export const CTA: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <Backdrop>
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: 80 }}>
        <div style={enter(frame, fps, 0.2, 0.7, 0)}>
          <Lockup markSize={120} wordSize={88} gap={26} />
        </div>
        <div style={{ ...enter(frame, fps, 0.8, 0.7), textAlign: "center", marginTop: 56 }}>
          <H size={80} style={{ lineHeight: 1.12 }}>
            Analyst-grade investigations
            <br />
            <span style={{ color: C.accent }}>in minutes — 24/7.</span>
          </H>
        </div>
        <div style={{ ...enter(frame, fps, 1.8, 0.6, 22), marginTop: 60 }}>
          <span
            style={{
              display: "inline-block",
              fontSize: 38,
              fontWeight: 700,
              color: C.accentInk,
              background: C.accent,
              borderRadius: 16,
              padding: "24px 50px",
              boxShadow: `0 0 80px ${alpha(C.accent, 0.3)}`,
            }}
          >
            Book a pilot →
          </span>
        </div>
        <div style={{ ...enter(frame, fps, 2.4, 0.6, 10), marginTop: 30 }}>
          <Body size={34} color={C.ink} style={{ fontWeight: 600 }}>
            owlsoc.com
          </Body>
        </div>
      </AbsoluteFill>
    </Backdrop>
  );
};
