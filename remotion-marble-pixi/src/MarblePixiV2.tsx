// MARBLE + 2D — MarblePixi v2 (Dec 2 2026).
//
// Same scene as MarblePixi v1, with the PixiJS WebGL layer rebuilt in plain
// 2D canvas (src/lib/twoDScene.ts): v1 corrupted ~0.2–1% of frames in a
// deterministic wrong state (WebGL-compositor capture race — doubled core,
// displaced embers/rings; preserveDrawingBuffer did NOT fix it; see
// MARBLE_PIXI_AUDIT.md §8). This version screenshots only 2D canvases.
//
// LAYERS: FAR — live loop-safe animated gold marble (2D canvas fBm, same as
// v1; the BACKGROUND ITSELF visibly flows — circular domain drift + morphing
// warp + shifting vein phase). MID (0.7x) — 2D nebula + stackblur-glowed
// rings. NEAR (1.4x) — 2D sparkles + analytic ember fountain + pulsing core
// + hero ring. 15 s, 60 fps, 900 frames, 1280x720. Full-screen background
// (no black-corner or focal gates — same as the v1 proof).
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
  createTwoDScene,
  driveAt,
} from './lib/twoDScene';
import { MARBLE_H, MARBLE_W, drawMarbleFrame } from './lib/marbleCanvas';

export const MarblePixiV2: React.FC = () => {
  const frame = useCurrentFrame();
  const marbleRef = useRef<HTMLCanvasElement>(null);
  const layerRef = useRef<HTMLCanvasElement>(null);
  const p = frame / DURATION_FRAMES;
  const drive = driveAt(p);
  // Far layer: 0.35x parallax + 4px micro-drift (recipe hold drift, 1 cycle).
  const farX = -drive * 0.35 + 4 * Math.sin(2 * Math.PI * p);

  useEffect(() => {
    const marbleCanvas = marbleRef.current;
    const layerCanvas = layerRef.current;
    if (!marbleCanvas || !layerCanvas) return;
    const handle = delayRender();
    drawMarbleFrame(marbleCanvas, frame);
    const scene = createTwoDScene(layerCanvas);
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
      {/* MID + NEAR — 2D canvas layer (1760x1080, 240px overscan margins) */}
      <canvas
        ref={layerRef}
        width={APP_W}
        height={APP_H}
        style={{
          position: 'absolute',
          left: -OX,
          top: -OY,
          width: APP_W,
          height: APP_H,
        }}
      />
    </AbsoluteFill>
  );
};
