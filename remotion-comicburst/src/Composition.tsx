import { Composition } from "remotion";
import { ComicBurst } from "./ComicBurst";

// ComicBurst — purple/orange comic burst remake of the user's reference.
// 15 s, 60 fps, 900 frames, 1280x720, full-screen background.
export const QSetComposition = () => {
  return (
    <>
      <Composition
        id="ComicBurst"
        component={ComicBurst}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
    </>
  );
};
