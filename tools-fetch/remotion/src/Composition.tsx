import { Composition } from "remotion";
import { FetchAurora, FetchFireworks, FetchInk } from "./FetchScenes";
import { FetchParticles } from "./FetchParticles";
import { FetchDrawOn } from "./FetchDrawOn";

export const FetchCompositions = () => {
  return (
    <>
      <Composition
        id="FetchAurora"
        component={FetchAurora}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="FetchFireworks"
        component={FetchFireworks}
        durationInFrames={900}
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="FetchInk"
        component={FetchInk}
        durationInFrames={900}
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="FetchParticles"
        component={FetchParticles}
        durationInFrames={900}
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="FetchDrawOn"
        component={FetchDrawOn}
        durationInFrames={900}
        fps={60}
        width={1280}
        height={720}
      />
    </>
  );
};
