import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

import { enter, progress } from "../anim";
import { AiBadge, PriorityBadge, SeverityBadge, StatusBadge, UncertainBadge } from "../components/Badge";
import { AppChrome } from "../components/AppChrome";
import { Backdrop } from "../components/Backdrop";
import { Body, Eyebrow, H, IllustrativeTag, Mono, Panel } from "../components/ui";
import { alpha, C } from "../theme";

const Section: React.FC<{ label: string; style?: React.CSSProperties; children: React.ReactNode }> = ({
  label,
  style,
  children,
}) => (
  <Panel pad={22} style={style}>
    <Eyebrow>{label}</Eyebrow>
    <div style={{ marginTop: 14 }}>{children}</div>
  </Panel>
);

const KV: React.FC<{ k: string; children: React.ReactNode }> = ({ k, children }) => (
  <div style={{ display: "flex", gap: 10, alignItems: "baseline", marginBottom: 6 }}>
    <span style={{ fontFamily: "inherit", fontSize: 18, color: C.inkFaint, minWidth: 130 }}>{k}</span>
    <span style={{ fontSize: 21, color: C.ink }}>{children}</span>
  </div>
);

const Signal: React.FC<{ name: string; pts: string }> = ({ name, pts }) => (
  <span
    style={{
      display: "inline-flex",
      gap: 8,
      alignItems: "center",
      fontFamily: "monospace",
      fontSize: 18,
      color: C.inkMuted,
      background: C.surface2,
      border: `1px solid ${C.border}`,
      borderRadius: 8,
      padding: "5px 11px",
      marginRight: 8,
      marginBottom: 8,
    }}
  >
    {name} <span style={{ color: C.accent }}>{pts}</span>
  </span>
);

/** Scene 3 — the showpiece: an alert becomes an analyst-grade investigation, mirroring the real
 *  case page (plain-language verdict, triage signals, evidence-linked timeline, ATT&CK, actions). */
export const Investigate: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const conf = Math.round(interpolate(progress(frame, fps, 4.0, 5.6), [0, 1], [0, 86]));

  return (
    <Backdrop>
      <AppChrome activeNav="Cases">
        {/* title + badges */}
        <div style={{ ...enter(frame, fps, 0.3, 0.6), display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <H size={40}>Impossible-travel sign-in for a privileged admin (+1 correlated)</H>
            <div style={{ display: "flex", gap: 10, marginTop: 14, flexWrap: "wrap" }}>
              <PriorityBadge p="P1" />
              <SeverityBadge s="high" />
              <StatusBadge label="needs confirmation" />
              <UncertainBadge />
              <AiBadge />
            </div>
          </div>
          <IllustrativeTag style={{ flexShrink: 0, marginTop: 6 }} />
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1.45fr 1fr", gap: 22, marginTop: 22 }}>
          {/* LEFT column */}
          <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
            <div style={enter(frame, fps, 1.6, 0.55)}>
              <Section label="Plain-language summary" style={{ borderColor: alpha(C.accent, 0.35) }}>
                <Body size={22} color={C.ink}>
                  <b>What happened.</b> admin@northwind.example signed in from London, GB and then
                  Manila, PH just 8 minutes later — physically impossible. A privileged account; MFA
                  was satisfied on both.
                </Body>
                <Body size={22} style={{ marginTop: 10 }}>
                  <b style={{ color: C.ink }}>Why it matters.</b> A global admin with impossible-travel
                  sign-ins is a classic account-takeover signal.
                </Body>
              </Section>
            </div>

            <div style={enter(frame, fps, 4.0, 0.55)}>
              <Section label="Triage verdict">
                <div style={{ display: "flex", gap: 36, marginBottom: 14 }}>
                  <div>
                    <div style={{ fontSize: 16, color: C.inkFaint }}>CONFIDENCE</div>
                    <div style={{ fontSize: 40, fontWeight: 700, color: C.accent, fontFamily: "inherit" }}>{conf}%</div>
                  </div>
                  <div>
                    <div style={{ fontSize: 16, color: C.inkFaint }}>SCORE</div>
                    <div style={{ fontSize: 40, fontWeight: 700, color: C.ink }}>95.0</div>
                  </div>
                  <div>
                    <div style={{ fontSize: 16, color: C.inkFaint }}>BLAST RADIUS</div>
                    <div style={{ fontSize: 26, color: C.ink, marginTop: 10 }}>tenant-wide · global admin</div>
                  </div>
                </div>
                <div style={{ fontSize: 16, color: C.inkFaint, marginBottom: 8 }}>SIGNALS (TRANSPARENT, EXPLAINABLE)</div>
                <div>
                  <Signal name="impossible_travel" pts="+35" />
                  <Signal name="privileged_identity" pts="+20" />
                  <Signal name="mfa_fatigue_pattern" pts="+15" />
                  <Signal name="new_asn" pts="+10" />
                </div>
              </Section>
            </div>

            <div style={enter(frame, fps, 8.0, 0.55)}>
              <Section label="Investigation timeline">
                {[
                  ["02:14:08", "Sign-in succeeded — London, GB", "SA-9F3C"],
                  ["02:22:41", "Sign-in succeeded — Manila, PH", "SA-9F3D"],
                  ["02:23:05", "OAuth consent granted to “Mailbox Sync”", "SA-9F3E"],
                ].map(([t, what, ref], i) => (
                  <div
                    key={i}
                    style={{
                      ...enter(frame, fps, 8.4 + i * 0.5, 0.5, 12),
                      display: "flex",
                      gap: 14,
                      alignItems: "baseline",
                      padding: "9px 0",
                      borderTop: i ? `1px solid ${C.border}` : "none",
                    }}
                  >
                    <span style={{ fontFamily: "monospace", fontSize: 19, color: C.inkFaint }}>{t}</span>
                    <span style={{ flex: 1, fontSize: 21, color: C.ink }}>{what}</span>
                    <Mono size={17} color={C.inkMuted}>src {ref}</Mono>
                  </div>
                ))}
              </Section>
            </div>
          </div>

          {/* RIGHT column */}
          <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
            <div style={enter(frame, fps, 5.6, 0.55)}>
              <Section label="Entities, indicators & source IDs">
                <KV k="account">admin@northwind.example</KV>
                <KV k="ipv4"><Mono size={19}>203.0.113.42</Mono></KV>
                <KV k="ipv4"><Mono size={19}>198.51.100.20</Mono></KV>
                <div style={{ marginTop: 12, fontSize: 16, color: C.inkFaint }}>SOURCE FINDINGS (PIVOT)</div>
                <div style={{ marginTop: 8, display: "flex", flexWrap: "wrap", gap: 8 }}>
                  <span style={{ fontSize: 18, color: C.inkMuted }}>azure_sentinel</span>
                  <Mono size={18} color={C.accent}>SA-9F3C</Mono>
                  <Mono size={18} color={C.accent}>SA-9F3D</Mono>
                </div>
              </Section>
            </div>

            <div style={enter(frame, fps, 11.0, 0.55)}>
              <Section label="MITRE ATT&CK">
                {[
                  ["T1078", "Valid Accounts"],
                  ["T1078.004", "Cloud Accounts"],
                  ["T1098", "Account Manipulation"],
                ].map(([id, name]) => (
                  <div key={id} style={{ display: "flex", gap: 12, alignItems: "baseline", marginBottom: 7 }}>
                    <Mono size={18} color={C.accent}>{id}</Mono>
                    <span style={{ fontSize: 21, color: C.ink }}>{name}</span>
                  </div>
                ))}
              </Section>
            </div>

            <div style={enter(frame, fps, 13.5, 0.55)}>
              <Section label="Recommended actions">
                {[
                  "Revoke active sessions for admin@northwind.example",
                  "Block 203.0.113.42 at the identity provider",
                ].map((a, i) => (
                  <div
                    key={i}
                    style={{
                      display: "flex",
                      gap: 10,
                      alignItems: "baseline",
                      padding: "9px 0",
                      borderTop: i ? `1px solid ${C.border}` : "none",
                    }}
                  >
                    <span style={{ color: C.accent, fontSize: 20 }}>→</span>
                    <span style={{ flex: 1, fontSize: 21, color: C.ink }}>
                      {a}{" "}
                      <span style={{ color: C.warn, fontSize: 17 }}>(requires human approval)</span>
                    </span>
                  </div>
                ))}
              </Section>
            </div>
          </div>
        </div>
      </AppChrome>
    </Backdrop>
  );
};
