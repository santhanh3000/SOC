import { TransitionSeries, linearTiming } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { AbsoluteFill } from "remotion";

import { Captions } from "./components/Captions";
import { Connect } from "./scenes/Connect";
import { CTA } from "./scenes/CTA";
import { Investigate } from "./scenes/Investigate";
import { Approve } from "./scenes/Approve";
import { Problem } from "./scenes/Problem";
import { C } from "./theme";
import { SCENES, TRANSITION } from "./timeline";

export type DemoProps = { captions: boolean };

const xfade = (
  <TransitionSeries.Transition
    presentation={fade()}
    timing={linearTiming({ durationInFrames: TRANSITION })}
  />
);

/** The full demo: five componentised scenes crossfaded together, with the caption track laid over
 *  the whole timeline (so it reads global frames and survives the transitions). */
export const Demo: React.FC<DemoProps> = ({ captions }) => (
  <AbsoluteFill style={{ backgroundColor: C.bg }}>
    <TransitionSeries>
      <TransitionSeries.Sequence durationInFrames={SCENES.problem}>
        <Problem />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={SCENES.connect}>
        <Connect />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={SCENES.investigate}>
        <Investigate />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={SCENES.approve}>
        <Approve />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={SCENES.cta}>
        <CTA />
      </TransitionSeries.Sequence>
    </TransitionSeries>
    {captions ? <Captions /> : null}
  </AbsoluteFill>
);
