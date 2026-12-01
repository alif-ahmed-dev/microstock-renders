import { Composition } from 'remotion';
import { FlamePixi } from './FlamePixi';

// FLAME + PIXI — layered proof scene (hunt round 2, reworked after PaperWarp).
// 15 s, 60 fps, 1280x720. Live loop-by-design flame corridor + PixiJS layers.
// Render: 180-frame segment (frames 0-179 = one 3 s cycle) then ffmpeg 5x concat
// — see remotion-flame-pixi.yml. Never `remotion still` (effect-driven scene).
export const FlamePixiComposition = () => {
  return (
    <>
      <Composition
        id="FlamePixi"
        component={FlamePixi}
        durationInFrames={900} // 15 s at 60 fps
        fps={60}
        width={1280}
        height={720}
      />
    </>
  );
};
