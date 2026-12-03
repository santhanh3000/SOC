import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

import { enter, progress } from "../anim";
import { Backdrop } from "../components/Backdrop";
import { OwlMark, Wordmark } from "../components/Brand";
import { Body, Eyebrow, H } from "../components/ui";
import { alpha, C } from "../theme";

const SOURCES = [
  { name: "Microsoft Sentinel", note: "Log Analytics / Sentinel Reader" },
  { name: "Microsoft Defender", note: "Defender for Endpoint (read)" },
  { name: "AWS Security Hub", note: "SecurityHub ReadOnly + GuardDuty" },
];

const Lock: React.FC = () => (
  <span
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 6,
      fontSize: 17,
      color: C.accent,
      background: alpha(C.accent, 0.1),
      border: `1px solid ${alpha(C.accent, 0.3)}`,
      borderRadius: 9999,
      padding: "3px 12px",
      fontWeight: 500,
    }}
  >
    read-only
  </span>
);

/** Scene 2 — connect: read-only connectors into the tools you already run, set up in minutes. */
export const Connect: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const title = enter(frame, fps, 0.2, 0.6);

  return (
    <Backdrop>
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
        <div style={{ ...title, textAlign: "center", marginBottom: 8 }}>
          <Eyebrow color={C.accent}>Connect</Eyebrow>
          <H size={62} style={{ marginTop: 14 }}>
            Plugs into the tools you already run
          </H>
          <Body size={28} style={{ marginTop: 14 }}>
            Read-only. No agents, no endpoints to deploy. Live in minutes.
          </Body>
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 64,
            marginTop: 70,
          }}
        >
          {/* sources */}
          <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
            {SOURCES.map((s, i) => {
              const st = enter(frame, fps, 0.7 + i * 0.28, 0.55, 24);
              const connected = progress(frame, fps, 1.7 + i * 0.28, 2.1 + i * 0.28);
              return (
                <div
                  key={s.name}
                  style={{
                    ...st,
                    width: 460,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 18,
                    background: C.surface,
                    border: `1px solid ${C.border}`,
                    borderRadius: 14,
                    padding: "18px 22px",
                  }}
                >
                  <div>
                    <div style={{ fontFamily: "inherit", fontSize: 25, fontWeight: 600, color: C.ink }}>
                      {s.name}
                    </div>
                    <div style={{ fontSize: 17, color: C.inkFaint, marginTop: 4 }}>{s.note}</div>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                    <Lock />
                    <span style={{ color: C.ok, fontSize: 22, opacity: connected }}>✓</span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* connecting beam → OwlSOC */}
          <div style={{ display: "flex", alignItems: "center" }}>
            <div
              style={{
                width: 120,
                height: 3,
                borderRadius: 9999,
                background: `linear-gradient(90deg, ${alpha(C.accent, 0.1)}, ${C.accent})`,
                transform: `scaleX(${progress(frame, fps, 1.6, 2.6)})`,
                transformOrigin: "left",
              }}
            />
          </div>

          {/* OwlSOC hub */}
          <div
            style={{
              ...enter(frame, fps, 0.5, 0.6, 0),
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: 16,
              background: alpha(C.surface, 0.7),
              border: `1px solid ${C.borderStrong}`,
              borderRadius: 24,
              padding: "36px 44px",
              boxShadow: `0 0 80px ${alpha(C.accent, 0.12)}`,
            }}
          >
            <OwlMark size={104} />
            <Wordmark size={34} />
            <div style={{ fontSize: 18, color: C.inkMuted }}>the AI analyst layer</div>
          </div>
        </div>
      </AbsoluteFill>
    </Backdrop>
  );
};
