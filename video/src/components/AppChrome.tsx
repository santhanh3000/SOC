import { bodyFont } from "../fonts";
import { alpha, C } from "../theme";
import { Lockup } from "./Brand";

const NAV = ["Overview", "Cases", "Attack surface", "Posture", "Sources", "Settings"];

/** The real app header: owl lockup + primary nav + tenant/role chips. Frames the in-product scenes
 *  so they read as the actual console (portal layout), not a mockup. */
export const AppChrome: React.FC<{ children: React.ReactNode; activeNav?: string }> = ({
  children,
  activeNav = "Cases",
}) => (
  <div
    style={{
      position: "absolute",
      inset: 48,
      borderRadius: 22,
      background: alpha(C.surface, 0.55),
      border: `1px solid ${C.border}`,
      overflow: "hidden",
      boxShadow: `0 40px 120px ${alpha("#000000", 0.45)}`,
    }}
  >
    {/* top bar */}
    <div
      style={{
        height: 84,
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        padding: "0 32px",
        borderBottom: `1px solid ${C.border}`,
        background: alpha(C.bg, 0.4),
      }}
    >
      <Lockup markSize={34} wordSize={28} />
      <nav style={{ display: "flex", gap: 30 }}>
        {NAV.map((n) => (
          <span
            key={n}
            style={{
              fontFamily: bodyFont,
              fontSize: 20,
              fontWeight: n === activeNav ? 600 : 500,
              color: n === activeNav ? C.ink : C.inkFaint,
              paddingBottom: 4,
              borderBottom: n === activeNav ? `2px solid ${C.accent}` : "2px solid transparent",
            }}
          >
            {n}
          </span>
        ))}
      </nav>
      <div style={{ display: "flex", gap: 10 }}>
        {["acme-corp", "client"].map((chip, i) => (
          <span
            key={chip}
            style={{
              fontFamily: bodyFont,
              fontSize: 17,
              color: C.inkMuted,
              background: C.surface2,
              border: `1px solid ${C.border}`,
              borderRadius: 9999,
              padding: "5px 13px",
            }}
          >
            {i === 0 ? <span style={{ color: C.accent }}>● </span> : null}
            {chip}
          </span>
        ))}
      </div>
    </div>
    {/* body */}
    <div style={{ padding: 32, height: "calc(100% - 84px)" }}>{children}</div>
  </div>
);
