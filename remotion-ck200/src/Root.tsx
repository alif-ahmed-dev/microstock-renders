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
          component={comp(draw, v)}
          durationInFrames={600}
          fps={60}
          width={1280}
          height={720}
        />
      )),
    )}
  </>
);
