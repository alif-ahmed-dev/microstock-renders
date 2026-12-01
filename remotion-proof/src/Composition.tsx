import { Composition } from "remotion";
import { TestLoop } from "./TestLoop";

export const TestLoopComposition = () => {
  return (
    <Composition
      id="TestLoop"
      component={TestLoop}
      durationInFrames={900} // 15 s at 60 fps
      fps={60}
      width={1280}
      height={720}
    />
  );
};
