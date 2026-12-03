import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

import { enter } from "../../anim";
import { Backdrop } from "../../components/Backdrop";
import { Lockup } from "../../components/Brand";
import { Body, H } from "../../components/ui";
import { alpha, C } from "../../theme";

const Proof: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <span
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 9,
      fontFamily: "inherit",
      fontSize: 23,
      color: C.inkMuted,
      background: C.surface,
      border: `1px solid ${C.border}`,
      borderRadius: 9999,
      padding: "9px 18px",
    }}
  >
    <span style={{ color: C.accent }}>✓</span>
    {children}
  </span>
);

/** End card — the tour's payoff. The time claim is a product characteristic, paired with the
 *  control promise the whole tour just demonstrated. */
export const TourCTA: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <Backdrop>
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: 80 }}>
        <div style={enter(frame, fps, 0.3, 0.7, 0)}>
          <Lockup markSize={88} wordSize={64} gap={22} />
        </div>

        <div style={{ ...enter(frame, fps, 0.9, 0.7), textAlign: "center", marginTop: 44, maxWidth: 1560 }}>
          <H size={70} style={{ lineHeight: 1.12 }}>
            Investigates every alert in under two minutes
            <br />
            <span style={{ color: C.accent }}>— you stay in control.</span>
          </H>
        </div>

        <div style={{ ...enter(frame, fps, 1.8, 0.6), display: "flex", gap: 16, marginTop: 38 }}>
          <Proof>Read-only</Proof>
          <Proof>Human-approved</Proof>
          <Proof>Fully audited</Proof>
        </div>

        <div style={{ ...enter(frame, fps, 2.7, 0.6, 22), marginTop: 50, textAlign: "center" }}>
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 14,
              fontFamily: "inherit",
              fontSize: 32,
              fontWeight: 700,
              color: C.accentInk,
              background: C.accent,
              borderRadius: 14,
              padding: "18px 36px",
              boxShadow: `0 0 70px ${alpha(C.accent, 0.3)}`,
            }}
          >
            Start your 30-day refundable pilot
            <span>→</span>
          </div>
          <Body size={30} color={C.ink} style={{ marginTop: 22, fontWeight: 600 }}>
            owlsoc.com
          </Body>
        </div>
      </AbsoluteFill>
    </Backdrop>
  );
};
