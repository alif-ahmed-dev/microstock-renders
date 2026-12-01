import { QSetComposition } from "./Composition";
import { FlamePixiComposition } from "./FlameComposition";
import { MarblePixiComposition } from "./MarbleComposition";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <QSetComposition />
      <FlamePixiComposition />
      <MarblePixiComposition />
    </>
  );
};
