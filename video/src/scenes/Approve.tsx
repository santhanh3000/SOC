import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

import { enter, progress } from "../anim";
import { AppChrome } from "../components/AppChrome";
import { Backdrop } from "../components/Backdrop";
import { Body, Eyebrow, H, IllustrativeTag, Mono } from "../components/ui";
import { alpha, C } from "../theme";

const PANEL_W = 1320;
// Coordinates (panel-relative) of row 1's Approve button — the one the cursor clicks + the one
// that flips to "approved", kept consistent.
const APPROVE_X = 1132;
const APPROVE_Y = 108;

const ActionRow: React.FC<{
  type: string;
  target: string;
  approved: boolean;
  approveOpacity: number;
}> = ({ type, target, approved, approveOpacity }) => (
  <div
    style={{
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      padding: "22px 26px",
      borderTop: `1px solid ${C.border}`,
    }}
  >
    <div style={{ display: "flex", alignItems: "baseline", gap: 14 }}>
      <Mono size={22} color={C.ink}>{type}</Mono>
      <span style={{ color: C.inkFaint, fontSize: 22 }}>→</span>
      <span style={{ fontSize: 23, color: C.ink }}>{target}</span>
      <span style={{ fontSize: 17, color: C.inkFaint }}>· reversible</span>
    </div>
    <div style={{ display: "flex", alignItems: "center", gap: 12, position: "relative" }}>
      {/* status pill: pending → approved */}
      <span style={{ position: "relative", width: 168, height: 34 }}>
        <span
          style={{
            position: "absolute",
            inset: 0,
            opacity: 1 - approveOpacity,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            borderRadius: 9999,
            fontSize: 18,
            color: C.warn,
            background: alpha(C.warn, 0.1),
            border: `1px solid ${alpha(C.warn, 0.3)}`,
          }}
        >
          pending approval
        </span>
        <span
          style={{
            position: "absolute",
            inset: 0,
            opacity: approveOpacity,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            borderRadius: 9999,
            fontSize: 18,
            color: C.ok,
            background: alpha(C.ok, 0.1),
            border: `1px solid ${alpha(C.ok, 0.3)}`,
          }}
        >
          ✓ approved
        </span>
      </span>
      <button
        style={{
          fontFamily: "inherit",
          fontSize: 19,
          fontWeight: 600,
          color: approved ? C.inkFaint : C.accentInk,
          background: approved ? C.surface2 : C.accent,
          border: "none",
          borderRadius: 10,
          padding: "9px 18px",
        }}
      >
        Approve
      </button>
      <button
        style={{
          fontFamily: "inherit",
          fontSize: 19,
          color: C.inkMuted,
          background: "transparent",
          border: `1px solid ${C.borderStrong}`,
          borderRadius: 10,
          padding: "9px 18px",
        }}
      >
        Reject
      </button>
    </div>
  </div>
);

const Cursor: React.FC<{ x: number; y: number; press: number; opacity: number }> = ({
  x,
  y,
  press,
  opacity,
}) => (
  <div style={{ position: "absolute", left: x, top: y, opacity, transform: `scale(${1 - press * 0.18})`, zIndex: 5 }}>
    {/* click ripple */}
    <div
      style={{
        position: "absolute",
        left: -6,
        top: -6,
        width: 44,
        height: 44,
        borderRadius: 9999,
        border: `2px solid ${C.accent}`,
        opacity: press * (1 - press) * 4,
        transform: `scale(${0.4 + press * 1.4})`,
      }}
    />
    <svg width="30" height="30" viewBox="0 0 24 24" style={{ filter: "drop-shadow(0 2px 4px rgba(0,0,0,0.5))" }}>
      <path d="M4 2 L4 20 L9 15 L12.5 22 L15.5 20.5 L12 13.5 L19 13.5 Z" fill={C.ink} stroke={C.bg} strokeWidth="1" />
    </svg>
  </div>
);

/** Scene 4 — human in control: containment is recommend-only; a person approves; it is audited. */
export const Approve: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // cursor travels to row 1's Approve button (2.0–3.4s), presses at 3.5s, then fades out
  const travel = progress(frame, fps, 2.0, 3.4, Easing.bezier(0.5, 0, 0.2, 1));
  const cursorX = interpolate(travel, [0, 1], [PANEL_W - 60, APPROVE_X]);
  const cursorY = interpolate(travel, [0, 1], [300, APPROVE_Y]);
  const press = interpolate(frame, [3.5 * fps, 3.62 * fps, 3.8 * fps], [0, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const cursorOpacity = interpolate(
    frame,
    [1.6 * fps, 2.0 * fps, 3.9 * fps, 4.5 * fps],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );
  const approve1 = progress(frame, fps, 3.7, 4.3); // pending → approved
  const trail = enter(frame, fps, 4.5, 0.6);

  return (
    <Backdrop>
      <AppChrome activeNav="Cases">
        <div style={{ ...enter(frame, fps, 0.2, 0.5), display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <H size={48}>Recommended — never executed on its own.</H>
          <IllustrativeTag />
        </div>
        <Body size={26} style={{ ...enter(frame, fps, 0.5, 0.5), marginTop: 12 }}>
          OwlSOC proposes containment. A human approves each action — then, and only then, it runs.
        </Body>

        <div style={{ position: "relative", margin: "30px auto 0", width: PANEL_W }}>
          <div
            style={{
              ...enter(frame, fps, 0.8, 0.6),
              background: C.surface,
              border: `1px solid ${C.border}`,
              borderRadius: 18,
              overflow: "hidden",
            }}
          >
            <div style={{ padding: "20px 26px" }}>
              <Eyebrow>Containment actions · human approval required · action trail</Eyebrow>
              <div style={{ marginTop: 10, fontSize: 18, color: C.inkFaint }}>
                Execution happens via a least-privilege write connector ONLY after a human approves —
                the API enforces this regardless of the UI.
              </div>
            </div>
            <ActionRow type="revoke_session" target="admin@northwind.example" approved={approve1 > 0.5} approveOpacity={approve1} />
            <ActionRow type="block_ip" target="203.0.113.42" approved={false} approveOpacity={0} />
          </div>

          {/* audit trail line */}
          <div
            style={{
              ...trail,
              marginTop: 18,
              display: "flex",
              alignItems: "center",
              gap: 12,
              background: alpha(C.ok, 0.06),
              border: `1px solid ${alpha(C.ok, 0.25)}`,
              borderRadius: 12,
              padding: "14px 20px",
            }}
          >
            <span style={{ color: C.ok, fontSize: 20 }}>✓</span>
            <span style={{ fontFamily: "monospace", fontSize: 19, color: C.ink }}>
              02:24:31 · approved · revoke_session · by approver@acme-corp · immutably audited
            </span>
          </div>

          <Cursor x={cursorX} y={cursorY} press={press} opacity={cursorOpacity} />
        </div>
      </AppChrome>
    </Backdrop>
  );
};
