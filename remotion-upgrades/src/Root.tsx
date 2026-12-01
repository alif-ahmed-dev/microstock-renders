import {
  RemocnTestComposition,
  TestLoopComposition,
  UpgradesTestComposition,
} from "./Composition";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <TestLoopComposition />
      <UpgradesTestComposition />
      <RemocnTestComposition />
    </>
  );
};
