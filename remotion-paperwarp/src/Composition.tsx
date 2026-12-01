import { Composition } from "remotion";
import { PaperWarp } from "./PaperWarp";

// PaperWarp — rich dense warp-marble background (Paper Shaders) +
// loop-safe gold dust, light streaks, pulsing hero rings.
// 15 s, 60 fps, 900 frames, 1280x720, full-screen background.
export const QSetComposition = () => {
  return (
    <>
      <Composition
        id="PaperWarp"
        component={PaperWarp}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
    </>
  );
};
