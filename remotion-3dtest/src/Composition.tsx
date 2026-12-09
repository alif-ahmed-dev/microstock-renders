import { Composition } from "remotion";
import { TestLoop } from "./TestLoop";
import { GoldKnot3D } from "./ThreeGold";
import { TorusPhysics } from "./TorusPhysics";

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

export const GoldKnot3DComposition = () => {
  return (
    <Composition
      id="GoldKnot3D"
      component={GoldKnot3D}
      durationInFrames={900} // 15 s at 60 fps
      fps={60}
      width={1280}
      height={720}
    />
  );
};

export const TorusPhysicsComposition = () => {
  return (
    <Composition
      id="TorusPhysics"
      component={TorusPhysics}
      durationInFrames={600} // 10 s at 60 fps
      fps={60}
      width={1280}
      height={720}
    />
  );
};
