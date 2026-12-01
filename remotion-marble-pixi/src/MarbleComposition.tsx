import { Composition } from 'remotion';
import { MarblePixi } from './MarblePixi';
import { MarblePixiV2 } from './MarblePixiV2';

// MARBLE + PIXI — flame-corridor replacement (Dec 1 2026). 15 s, 60 fps,
// 1280x720. Live loop-safe animated gold marble (2D canvas fBm) + PixiJS
// layers. Render: FULL 900 frames (frames 0-899) — the marble's motion period
// is the full 15 s loop, so the 180-frame segment trick does NOT apply.
// See remotion-marble-pixi.yml. Never `remotion still` (effect-driven scene).
export const MarblePixiComposition = () => {
  return (
    <>
      <Composition
        id="MarblePixi"
        component={MarblePixi}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
      <Composition
        id="MarblePixiV2"
        component={MarblePixiV2}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
    </>
  );
};
