import {
  GoldKnot3DComposition,
  TestLoopComposition,
  TorusPhysicsComposition,
} from "./Composition";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <TestLoopComposition />
      <GoldKnot3DComposition />
      <TorusPhysicsComposition />
    </>
  );
};
