import { Composition } from "remotion";
import { Q1Guilloche } from "./Q1Guilloche";
import { Q2InkBleed } from "./Q2InkBleed";
import { Q3Pinwheel } from "./Q3Pinwheel";
import { Q4HexMorph } from "./Q4HexMorph";
import { Q5DotWave } from "./Q5DotWave";
import { Q6GridFloor } from "./Q6GridFloor";
import { Q7BinaryFall } from "./Q7BinaryFall";
import { Q8Waveform } from "./Q8Waveform";
import { Q9Radar } from "./Q9Radar";
import { Q10HudFrame } from "./Q10HudFrame";

// Q-SET — fresh batch 4, second 10 (Remotion 2D only, no 3D).
// All previews 1280x720, 60 fps, pure black overlay ground.
export const QSetComposition = () => {
  return (
    <>
      <Composition
        id="Q1Guilloche"
        component={Q1Guilloche}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="Q2InkBleed"
        component={Q2InkBleed}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="Q3Pinwheel"
        component={Q3Pinwheel}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="Q4HexMorph"
        component={Q4HexMorph}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="Q5DotWave"
        component={Q5DotWave}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="Q6GridFloor"
        component={Q6GridFloor}
        durationInFrames={1200} // 20 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="Q7BinaryFall"
        component={Q7BinaryFall}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="Q8Waveform"
        component={Q8Waveform}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="Q9Radar"
        component={Q9Radar}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="Q10HudFrame"
        component={Q10HudFrame}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
    </>
  );
};
