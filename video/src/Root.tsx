import { Composition } from "remotion";

import { Demo, DemoProps } from "./Demo";
import { LinkedInPromo } from "./linkedin/LinkedInPromo";
import { LI_FPS, LI_HEIGHT, LI_TOTAL_FRAMES, LI_WIDTH } from "./linkedin/timeline";
import { RepInduction } from "./rep/RepInduction";
import { REP_TOTAL_FRAMES } from "./rep/repTimeline";
import { FPS, HEIGHT, WIDTH } from "./theme";
import { TOTAL_FRAMES } from "./timeline";
import { Tour, TourProps } from "./tour/Tour";
import { TOUR_TOTAL_FRAMES } from "./tour/tourTimeline";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      {/* Primary deliverable: burned-in captions, ideal for a muted-autoplay hero. */}
      <Composition
        id="Demo"
        component={Demo}
        durationInFrames={TOTAL_FRAMES}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ captions: true } satisfies DemoProps}
      />
      {/* Clean variant (no burned captions) — for click-to-play with sound, or your own track. */}
      <Composition
        id="DemoClean"
        component={Demo}
        durationInFrames={TOTAL_FRAMES}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ captions: false } satisfies DemoProps}
      />

      {/* Guided cursor tour over the REAL captured app screens (burned-in captions). */}
      <Composition
        id="Tour"
        component={Tour}
        durationInFrames={TOUR_TOTAL_FRAMES}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ captions: true } satisfies TourProps}
      />
      {/* Clean variant (no burned captions) — for click-to-play with sound or a separate track. */}
      <Composition
        id="TourClean"
        component={Tour}
        durationInFrames={TOUR_TOTAL_FRAMES}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
        defaultProps={{ captions: false } satisfies TourProps}
      />

      {/* LinkedIn feed promo — 4:5 portrait, ~31s, no client-specific data. */}
      <Composition
        id="LinkedInPromo"
        component={LinkedInPromo}
        durationInFrames={LI_TOTAL_FRAMES}
        fps={LI_FPS}
        width={LI_WIDTH}
        height={LI_HEIGHT}
      />

      {/* INTERNAL — induction for newly-signed sales reps. Not client-facing: it covers commission
          and the claims reps must not make. Played on the CRM onboarding page. */}
      <Composition
        id="RepInduction"
        component={RepInduction}
        durationInFrames={REP_TOTAL_FRAMES}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
    </>
  );
};
