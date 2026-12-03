import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { AbsoluteFill } from "remotion";

import { C } from "../theme";
import { Case } from "./scenes/Case";
import { Cases } from "./scenes/Cases";
import { Overview } from "./scenes/Overview";
import { Settings } from "./scenes/Settings";
import { Sources } from "./scenes/Sources";
import { TourCTA } from "./scenes/TourCTA";
import { TourCaptions } from "./TourCaptions";
import { TFADE, TOUR_SCENES } from "./tourTimeline";

export type TourProps = { captions: boolean };

const dur = (id: string) => TOUR_SCENES.find((s) => s.id === id)!.dur;

const xfade = (
  <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: TFADE })} />
);

/** Guided product tour: a human cursor moving over the REAL captured app screens — overview →
 *  case list → investigation + human approval → connector health → settings → end card. The cross-
 *  fades read as page navigations; the caption track is laid over the whole timeline. */
export const Tour: React.FC<TourProps> = ({ captions }) => (
  <AbsoluteFill style={{ backgroundColor: C.bg }}>
    <TransitionSeries>
      <TransitionSeries.Sequence durationInFrames={dur("overview")}>
        <Overview />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={dur("cases")}>
        <Cases />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={dur("case")}>
        <Case />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={dur("sources")}>
        <Sources />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={dur("settings")}>
        <Settings />
      </TransitionSeries.Sequence>
      {xfade}
      <TransitionSeries.Sequence durationInFrames={dur("cta")}>
        <TourCTA />
      </TransitionSeries.Sequence>
    </TransitionSeries>
    {captions ? <TourCaptions /> : null}
  </AbsoluteFill>
);
