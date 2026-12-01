import { Composition } from 'remotion';
import { MarbleOnly } from './MarbleOnly';
import { PixiFullNoFilters } from './PixiFullNoFilters';
import { PixiMinimal } from './PixiMinimal';

// ISOLATION PROBES (video self-upgrade, Dec 1 2026) — see MarbleOnly.tsx /
// PixiMinimal.tsx headers. 15 s, 60 fps, 1280x720. Rendered via the
// remotion-marble-pixi workflow with the `composition` input.
export const ProbeCompositions = () => {
  return (
    <>
      <Composition
        id="MarbleOnly"
        component={MarbleOnly}
        durationInFrames={900}
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="PixiMinimal"
        component={PixiMinimal}
        durationInFrames={900}
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="PixiFullNoFilters"
        component={PixiFullNoFilters}
        durationInFrames={900}
        fps={60}
        width={1280}
        height={720}
      />
    </>
  );
};
