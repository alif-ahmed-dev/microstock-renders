// PIXI FULL, NO FILTERS — isolation probe #3 (video self-upgrade, Dec 1 2026).
//
// Results so far: MarbleOnly renders (~50 s for 3 frames). PixiMinimal
// (one sprite, no filters) renders (~50 s). The FULL MarblePixi scene
// (1760x1080 antialiased app + DisplacementFilter + GlowFilter +
// BlurFilter + 660 sprites) HUNG at frame 0 for 36 min with no error.
// This composition is the full PixiJS scene with ONLY the three filter
// passes disabled (createPixiScene filters:false) — no marble base.
// If it renders, the filters are the hang (and the design can drop them:
// glow faked with layered sprites, displacement dropped, blur baked into
// textures). If it hangs, the culprit is the 1760x1080 antialiased
// context or the sprite count / per-frame app creation.
import React, { useEffect, useRef } from 'react';
import { AbsoluteFill, continueRender, delayRender, useCurrentFrame } from 'remotion';
import { createPixiScene } from './lib/pixiScene';

export const PixiFullNoFilters: React.FC = () => {
  const frame = useCurrentFrame();
  const host = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = host.current;
    if (!el) return;
    const handle = delayRender();
    const scene = createPixiScene(el, { filters: false });
    scene.update(frame);
    continueRender(handle);
    return () => scene.destroy();
  }, [frame]);

  return (
    <AbsoluteFill style={{ background: '#000000', overflow: 'hidden' }}>
      <div
        ref={host}
        style={{
          position: 'absolute',
          left: -240,
          top: -180,
          width: 1760,
          height: 1080,
          overflow: 'hidden',
        }}
      />
    </AbsoluteFill>
  );
};
