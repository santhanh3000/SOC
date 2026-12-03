import { TransitionSeries, linearTiming } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { AbsoluteFill } from "remotion";

import { bodyFont } from "../fonts";
import { C } from "../theme";
import { CTA, Approve, Case, Flow, Hook, Proof } from "./scenes";
import { LI_SCENES, LI_TRANSITION } from "./timeline";

const xfade = (
  <TransitionSeries.Transition
    presentation={fade()}
    timing={linearTiming({ durationInFrames: LI_TRANSITION })}
  />
);

/** LinkedIn feed promo (4:5, 1080×1350). Six scenes crossfaded; no burned captions needed because
 *  every scene carries its own on-screen line. */
export const LinkedInPromo: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: C.bg, fontFamily: bodyFont }}>
    <TransitionSeries>
      <TransitionSeries.Sequence durationInFrames={LI_SCENES.hook}>
        <Hook />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={LI_SCENES.flow}>
        <Flow />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={LI_SCENES.case}>
        <Case />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={LI_SCENES.approve}>
        <Approve />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={LI_SCENES.proof}>
        <Proof />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={LI_SCENES.cta}>
        <CTA />
      </TransitionSeries.Sequence>
    </TransitionSeries>
  </AbsoluteFill>
);
