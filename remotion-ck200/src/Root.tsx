import { Composition } from "remotion";
import { comp, DrawFn } from "./shared";
import { drawsA } from "./GroupA";
import { drawsB } from "./GroupB";
import { drawsC } from "./GroupC";
import { drawsD } from "./GroupD";
import { drawsE } from "./GroupE";
import { drawsF } from "./GroupF";
import { drawsG } from "./GroupG";
import { drawsH } from "./GroupH";

// 40 niches x 5 variants = 200 compositions. Comp id = <Niche>V<1-5>.
// 1280x720 comp rendered at --scale=3 for 3840x2160 finals; 600 frames
// (10s at 60fps) concatenated x2 = 20s seamless final.
// Gravity/directional scenes: variant flips must not turn them upside down.
const UPRIGHT = new Set([
  "LSystem", "Renewable", "Finance", "Cyber", "Blockchain", "SmartCity",
  "WorldMap", "DataCenter", "Hologram", "EV",
]);

const ALL: Record<string, DrawFn> = {
  ...drawsA, ...drawsB, ...drawsC, ...drawsD,
  ...drawsE, ...drawsF, ...drawsG, ...drawsH,
};

export const RemotionRoot: React.FC = () => (
  <>
    {Object.entries(ALL).flatMap(([name, draw]) =>
      [0, 1, 2, 3, 4].map((v) => (
        <Composition
          key={`${name}V${v + 1}`}
          id={`${name}V${v + 1}`}
          component={comp(draw, v, UPRIGHT.has(name))}
          durationInFrames={600}
          fps={60}
          width={1280}
          height={720}
        />
      )),
    )}
  </>
);
