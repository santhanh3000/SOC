import { AbsoluteFill, Sequence, useCurrentFrame, useVideoConfig } from "remotion";

import { enter, progress } from "../anim";
import { Backdrop } from "../components/Backdrop";
import { Lockup, OwlMark } from "../components/Brand";
import { Body, Eyebrow, H, Panel } from "../components/ui";
import { alpha, C } from "../theme";
import { REP_SCENES, scene } from "./repTimeline";

// Rep induction — internal, for newly-signed sales representatives.
//
// Every claim here is traceable to docs/COMMERCIAL_TIERS.md and docs/overview.md, the same
// discipline the client-facing Demo and Tour follow. In particular the two "hard rules" scene
// exists because those are the two things reps most often get wrong: that OwlSOC replaces a SIEM
// (it does not) and that it acts by itself (it does not).

const PAD = 120;

const Stage: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill
    style={{ padding: PAD, justifyContent: "center", alignItems: "flex-start", gap: 28 }}
  >
    {children}
  </AbsoluteFill>
);

/** Scene-local frame, so each scene animates from its own zero. */
const useLocal = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return { frame, fps };
};

const Title: React.FC = () => {
  const { frame, fps } = useLocal();
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", gap: 30 }}>
      <div style={enter(frame, fps, 0.1, 0.7)}>
        <Lockup markSize={92} wordSize={76} gap={26} />
      </div>
      <div style={{ ...enter(frame, fps, 0.5, 0.7), textAlign: "center" }}>
        <H size={58}>Selling OwlSOC</H>
      </div>
      <div style={{ ...enter(frame, fps, 0.8, 0.7), textAlign: "center" }}>
        <Body size={28}>What you&rsquo;re selling, and how you get paid</Body>
      </div>
      <div style={{ ...enter(frame, fps, 1.2, 0.7), marginTop: 10 }}>
        <Eyebrow>For OwlSOC sales representatives</Eyebrow>
      </div>
    </AbsoluteFill>
  );
};

const Problem: React.FC = () => {
  const { frame, fps } = useLocal();
  const hours = ["22:00", "01:00", "03:00", "05:00", "07:00"];
  return (
    <Stage>
      <div style={enter(frame, fps, 0.1)}>
        <Eyebrow color={C.sevHigh}>The problem you are solving</Eyebrow>
      </div>
      <div style={enter(frame, fps, 0.35)}>
        <H size={54}>Their tools raise alerts all night.</H>
      </div>
      <div style={enter(frame, fps, 0.6)}>
        <H size={54} style={{ color: C.inkMuted }}>
          Nobody reads them until Monday.
        </H>
      </div>

      <div style={{ display: "flex", gap: 16, marginTop: 26 }}>
        {hours.map((hour, i) => (
          <div key={hour} style={enter(frame, fps, 1.1 + i * 0.14, 0.5)}>
            <Panel pad={20} style={{ minWidth: 168 }}>
              <div style={{ fontSize: 21, color: C.inkFaint, fontVariantNumeric: "tabular-nums" }}>
                {hour}
              </div>
              <div style={{ marginTop: 8, display: "flex", alignItems: "center", gap: 9 }}>
                <span
                  style={{
                    width: 9,
                    height: 9,
                    borderRadius: 9999,
                    background: i === 2 ? C.sevCritical : C.sevMedium,
                  }}
                />
                <span style={{ fontSize: 20, color: C.ink }}>
                  {i === 2 ? "unread" : "unread"}
                </span>
              </div>
            </Panel>
          </div>
        ))}
      </div>

      <div style={{ ...enter(frame, fps, 2.0), marginTop: 22 }}>
        <Body size={26}>
          It isn&rsquo;t that they can&rsquo;t investigate. It&rsquo;s that nobody has the hours.
        </Body>
      </div>
    </Stage>
  );
};

const Layer: React.FC = () => {
  const { frame, fps } = useLocal();
  const rows: Array<[string, string]> = [
    ["They bring", "Sentinel · Defender · AWS Security Hub"],
    ["OwlSOC adds", "Triage · investigation · timeline · report"],
  ];
  return (
    <Stage>
      <div style={enter(frame, fps, 0.1)}>
        <Eyebrow color={C.accent}>What OwlSOC is</Eyebrow>
      </div>
      <div style={enter(frame, fps, 0.3)}>
        <H size={54}>An AI analyst layer on top of the tools they already run.</H>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 18, marginTop: 30, width: "100%" }}>
        {rows.map(([label, value], i) => (
          <div key={label} style={enter(frame, fps, 0.9 + i * 0.35, 0.6)}>
            <Panel
              pad={26}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 30,
                borderColor: i === 1 ? alpha(C.accent, 0.45) : C.border,
              }}
            >
              <div style={{ width: 210 }}>
                <Eyebrow color={i === 1 ? C.accent : C.inkFaint}>{label}</Eyebrow>
              </div>
              <div style={{ fontSize: 30, color: C.ink }}>{value}</div>
            </Panel>
          </div>
        ))}
      </div>

      <div style={{ ...enter(frame, fps, 2.0), marginTop: 26 }}>
        <Body size={26}>
          Every alert investigated, in minutes, to the same standard &mdash; at 3am on a Sunday.
        </Body>
      </div>
    </Stage>
  );
};

const Rules: React.FC = () => {
  const { frame, fps } = useLocal();
  const rules: Array<[string, string]> = [
    [
      "It does not replace their SIEM.",
      "Detection and storage stay where they are. OwlSOC reads the output.",
    ],
    [
      "It never acts without human approval.",
      "It recommends containment. A person approves before anything runs.",
    ],
  ];
  return (
    <Stage>
      <div style={enter(frame, fps, 0.1)}>
        <Eyebrow color={C.sevCritical}>The two things reps get wrong</Eyebrow>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 22, marginTop: 14, width: "100%" }}>
        {rules.map(([title, detail], i) => (
          <div key={title} style={enter(frame, fps, 0.4 + i * 0.55, 0.6)}>
            <Panel pad={30} style={{ borderColor: alpha(C.sevCritical, 0.35) }}>
              <H size={40}>{title}</H>
              <Body size={26} style={{ marginTop: 12 }}>
                {detail}
              </Body>
            </Panel>
          </div>
        ))}
      </div>

      <div style={{ ...enter(frame, fps, 1.9), marginTop: 24 }}>
        <Body size={26} color={C.ink}>
          Both are selling points. Lead with them.
        </Body>
      </div>
    </Stage>
  );
};

const Tiers: React.FC = () => {
  const { frame, fps } = useLocal();
  const tiers: Array<[string, string, string]> = [
    ["Standalone", "£495", "Investigation, reports, portal, email alerts"],
    ["Core", "£1,495", "Multi-environment, approvals, audit trail + undo"],
    ["Compliance", "£2,995", "Report + audit export, monthly review, founder access"],
  ];
  return (
    <Stage>
      <div style={enter(frame, fps, 0.1)}>
        <Eyebrow color={C.accent}>What it costs</Eyebrow>
      </div>
      <div style={enter(frame, fps, 0.3)}>
        <H size={50}>Three tiers, per environment, ex VAT.</H>
      </div>

      <div style={{ display: "flex", gap: 22, marginTop: 30, width: "100%" }}>
        {tiers.map(([name, price, detail], i) => (
          <div key={name} style={{ ...enter(frame, fps, 0.8 + i * 0.3, 0.6), flex: 1 }}>
            <Panel pad={28} style={{ height: "100%" }}>
              <Eyebrow color={C.accent}>{name}</Eyebrow>
              <div
                style={{
                  fontSize: 62,
                  fontWeight: 700,
                  color: C.ink,
                  marginTop: 12,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                {price}
              </div>
              <Body size={21} style={{ marginTop: 4 }}>
                per month
              </Body>
              <Body size={22} style={{ marginTop: 18 }}>
                {detail}
              </Body>
            </Panel>
          </div>
        ))}
      </div>

      <div style={{ ...enter(frame, fps, 2.1), marginTop: 26 }}>
        <Body size={25}>
          Per <strong style={{ color: C.ink }}>environment</strong> &mdash; three Core tenants is
          £4,485 a month, not £1,495. Always ask how many.
        </Body>
      </div>
    </Stage>
  );
};

const Commission: React.FC = () => {
  const { frame, fps } = useLocal();
  // Count the headline figure up, so the number is the thing that moves.
  const p = progress(frame, fps, 1.0, 2.2);
  const amount = (149.5 * p).toFixed(2);

  return (
    <Stage>
      <div style={enter(frame, fps, 0.1)}>
        <Eyebrow color={C.ok}>How you get paid</Eyebrow>
      </div>
      <div style={enter(frame, fps, 0.3)}>
        <H size={52}>10% of what OwlSOC collects. Every month they stay.</H>
      </div>

      <div style={{ ...enter(frame, fps, 0.9, 0.6), marginTop: 26, width: "100%" }}>
        <Panel pad={34}>
          <div style={{ display: "flex", alignItems: "center", gap: 46 }}>
            <div>
              <Eyebrow>Core client pays</Eyebrow>
              <div
                style={{
                  fontSize: 52,
                  fontWeight: 700,
                  color: C.inkMuted,
                  marginTop: 10,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                £1,495
              </div>
              <Body size={20} style={{ marginTop: 4 }}>
                net, excluding VAT
              </Body>
            </div>

            <div style={{ fontSize: 46, color: C.inkFaint }}>→</div>

            <div>
              <Eyebrow color={C.ok}>You earn, monthly</Eyebrow>
              <div
                style={{
                  fontSize: 72,
                  fontWeight: 700,
                  color: C.ok,
                  marginTop: 10,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                £{amount}
              </div>
            </div>
          </div>
        </Panel>
      </div>

      <div style={{ ...enter(frame, fps, 2.6), marginTop: 24 }}>
        <Body size={25}>
          Calculated on the <strong style={{ color: C.ink }}>ex-VAT</strong> amount actually
          collected. Held 14 days in case a payment reverses. Reversed if refunded.
        </Body>
      </div>
      <div style={enter(frame, fps, 3.2)}>
        <Body size={25}>
          It keeps paying for as long as their contract is active &mdash;{" "}
          <strong style={{ color: C.ink }}>including after you stop selling.</strong>
        </Body>
      </div>
    </Stage>
  );
};

const NeverSay: React.FC = () => {
  const { frame, fps } = useLocal();
  const items = [
    "“You won’t get breached.”",
    "“You can drop your SIEM.”",
    "“It blocks the attacker automatically.”",
    "“This makes you SOC 2 compliant.”",
  ];
  return (
    <Stage>
      <div style={enter(frame, fps, 0.1)}>
        <Eyebrow color={C.sevCritical}>Never say</Eyebrow>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 14, marginTop: 12 }}>
        {items.map((item, i) => (
          <div
            key={item}
            style={{
              ...enter(frame, fps, 0.35 + i * 0.28, 0.5),
              display: "flex",
              alignItems: "center",
              gap: 18,
            }}
          >
            <span style={{ fontSize: 38, color: C.sevCritical }}>✕</span>
            <span style={{ fontSize: 38, color: C.ink }}>{item}</span>
          </div>
        ))}
      </div>
      <div style={{ ...enter(frame, fps, 1.8), marginTop: 26 }}>
        <Body size={26}>
          If you don&rsquo;t know, say so and refer it. That has never lost a deal &mdash; guessing
          has.
        </Body>
      </div>
    </Stage>
  );
};

const CTA: React.FC = () => {
  const { frame, fps } = useLocal();
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", gap: 26 }}>
      <div style={enter(frame, fps, 0.1, 0.7)}>
        <OwlMark size={86} />
      </div>
      <div style={{ ...enter(frame, fps, 0.4, 0.7), textAlign: "center" }}>
        <H size={50}>Everything you need is in the portal.</H>
      </div>
      <div style={{ ...enter(frame, fps, 0.7, 0.7), textAlign: "center", maxWidth: 1080 }}>
        <Body size={27}>
          One-pager, pricing, objection handling, approved claims, email templates &mdash; and the
          product tour to send prospects.
        </Body>
      </div>
      <div style={{ ...enter(frame, fps, 1.1, 0.7), marginTop: 12 }}>
        <Eyebrow color={C.accent}>Resources → in your rep portal</Eyebrow>
      </div>
    </AbsoluteFill>
  );
};

const SCENE_COMPONENTS: Record<string, React.FC> = {
  title: Title,
  problem: Problem,
  layer: Layer,
  rules: Rules,
  tiers: Tiers,
  commission: Commission,
  neverSay: NeverSay,
  cta: CTA,
};

export const RepInduction: React.FC = () => (
  <Backdrop>
    {REP_SCENES.map((s) => {
      const Component = SCENE_COMPONENTS[s.id]!;
      return (
        <Sequence key={s.id} from={s.start} durationInFrames={s.duration} name={s.id}>
          <Component />
        </Sequence>
      );
    })}

    {/* Persistent lockup, so a frame lifted out of context is still identifiable. */}
    <AbsoluteFill style={{ padding: 54, justifyContent: "flex-end", alignItems: "flex-end" }}>
      <div style={{ opacity: 0.5 }}>
        <Lockup markSize={30} wordSize={24} gap={10} />
      </div>
    </AbsoluteFill>
  </Backdrop>
);

export { scene };
