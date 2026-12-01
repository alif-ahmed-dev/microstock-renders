import { Composition } from "remotion";
import { TestLoop } from "./TestLoop";
import { UpgradesTest } from "./UpgradesTest";
import { RemocnTest } from "./RemocnTest";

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

export const UpgradesTestComposition = () => {
  return (
    <Composition
      id="UpgradesTest"
      component={UpgradesTest}
      durationInFrames={900} // 15 s at 60 fps
      fps={60}
      width={1280}
      height={720}
    />
  );
};

export const RemocnTestComposition = () => {
  return (
    <Composition
      id="RemocnTest"
      component={RemocnTest}
      durationInFrames={900} // 15 s at 60 fps
      fps={60}
      width={1280}
      height={720}
    />
  );
};
