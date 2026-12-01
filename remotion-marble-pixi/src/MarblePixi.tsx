// MARBLE + PIXI — layered proof scene, flame-corridor REPLACEMENT (Dec 1 2026).
//
// The flame probe FAILED (run 46679509676: >=300 s/frame — the 72-step +
// 60-step raymarch cannot render on GitHub CPU runners). This scene keeps the
// PixiJS stack + shotcraft recipe EXACTLY and swaps ONLY the base: a genuinely
// 2D, loop-safe animated gold marble (2D canvas fBm, ~10 noise calls/px at
// 640x360, no WebGL, no shader compile, no raymarch).
//
// HARD RULE (user verdict on PaperWarp, Dec 1 2026 ~21:20): the BACKGROUND
// ITSELF must move visibly through the whole loop — no frozen/static
// background layer, ever. This base obeys it: the marble domain drifts in a
// circle (radius 0.22 ≈ 141 px) once per 15 s loop, the warp field rotates
// so veins morph while they drift, and the vein-band phase shifts —
// see marbleCanvas.ts. Loop: every time term is (cos θ, sin θ) with
// θ = 2π·frame/900 → frame 0 == frame 900 exactly (verified in Node).
//
// LAYERS (video-shotcraft camera/depth-layer-moves — MultiplaneReal ratios):
// FAR (0.35x): live marble, 640x360 canvas CSS-upscaled to 1280x720
//   (blur(5px) saturate(0.7) far treatment; 4px micro-drift). The upscale is
//   invisible — the marble is soft and the far layer is blurred anyway.
// MID (0.7x): PixiJS nebula + glowing rings (additive over the marble).
// NEAR (1.4x): PixiJS sparkles + analytic ember fountain + pulsing core.
// 15 s, 60 fps, 900 frames, 1280x720. Full-screen background (no black-corner
// or focal gates — same as the PaperWarp proof).
// GOTCHA (proven): `remotion still` does NOT capture effect-driven scenes —
// verify ONLY from VIDEO frames (ffmpeg-extracted), never from stills.
import React, { useEffect, useRef } from 'react';
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  useCurrentFrame,
} from 'remotion';
import {
  APP_H,
  APP_W,
  DURATION_FRAMES,
  OX,
  OY,
  createPixiScene,
  driveAt,
} from './lib/pixiScene';
import { MARBLE_H, MARBLE_W, drawMarbleFrame } from './lib/marbleCanvas';

export const MarblePixi: React.FC = () => {
  const frame = useCurrentFrame();
  const marbleRef = useRef<HTMLCanvasElement>(null);
  const pixiHost = useRef<HTMLDivElement>(null);
  const p = frame / DURATION_FRAMES;
  const drive = driveAt(p);
  // Far layer: 0.35x parallax + 4px micro-drift (recipe hold drift, 1 cycle).
  const farX = -drive * 0.35 + 4 * Math.sin(2 * Math.PI * p);

  useEffect(() => {
    const marbleCanvas = marbleRef.current;
    const host = pixiHost.current;
    if (!marbleCanvas || !host) return;
    const handle = delayRender();
    drawMarbleFrame(marbleCanvas, frame);
    // filters:false — the three PixiJS filter passes (Displacement /
    // Glow / Blur) HANG Remotion on GitHub CPU: the full scene sat at
    // "Rendered 0/3" for 36 min with no frame and no error (runs
    // 46690284091 + 46685056040, cancelled), while PixiMinimal (no
    // filters) and PixiFullNoFilters rendered in ~50 s. The scene keeps
    // everything else — the look without filters is proven (probe
    // PixiFullNoFilters-f0: nebula + rings + sparkles still read rich).
    const scene = createPixiScene(host, { filters: false });
    scene.update(frame);
    continueRender(handle);
    return () => scene.destroy();
  }, [frame]);

  return (
    <AbsoluteFill style={{ background: '#000000', overflow: 'hidden' }}>
      {/* FAR — live gold marble (640x360 backing store, CSS-upscaled to 1280x720) */}
      <canvas
        ref={marbleRef}
        width={MARBLE_W}
        height={MARBLE_H}
        style={{
          position: 'absolute',
          left: -96,
          top: -54,
          width: 1280,
          height: 720,
          transform: `translateX(${farX.toFixed(2)}px) scale(1.15)`,
          transformOrigin: '0 0',
          filter: 'blur(5px) saturate(0.7)',
        }}
      />
      {/* MID + NEAR — PixiJS app (1760x1080, 240px overscan margins) */}
      <div
        ref={pixiHost}
        style={{
          position: 'absolute',
          left: -OX,
          top: -OY,
          width: APP_W,
          height: APP_H,
          overflow: 'hidden',
        }}
      />
    </AbsoluteFill>
  );
};
