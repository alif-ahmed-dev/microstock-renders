// FLAME + PIXI — layered proof scene (hunt round 2, reworked Dec 1 2026 after the
// PaperWarp rejection).
//
// HARD RULE (user verdict on PaperWarp, Dec 1 2026 ~21:20): the BACKGROUND ITSELF
// must move visibly through the whole loop — no frozen/static background layer,
// ever. This scene obeys it: the far layer is a LIVE loop-by-design GLSL shader,
// not a still. What moves (all in the shader, verified by source audit):
//  1. a flame surge RACES down the corridor toward the viewer, once per 3 s cycle
//     (sin(z*WAVE_K - TAU*phase)) — translational motion, impossible to miss;
//  2. fire tongues curl, sway and churn (dual-phase crossfaded curled-fBM);
//  3. ripples run across the wet flagstone floor (TAU*phase and TAU*phase*2);
//  4. the vanishing-point furnace glow breathes (0.88 + 0.12*sin(TAU*phase));
//  5. 42 embers rise and streak (life = fract(seed + phase*speed), speed 1 or 2).
// Loop close: uTime = 3.0*fract(frame/60/3.0) — 15 s = 5x 3 s cycles; frame 0 ==
// frame 180 == frame 900 exactly (uTime enters the shader exactly once, as
// phase = fract(uTime/3.0); every motion term is phase or an integer harmonic).
//
// LAYERS (video-shotcraft camera/depth-layer-moves — MultiplaneReal ratios):
// FAR (0.35x): live flame corridor, 1280x720 canvas, CSS scale(1.15) for overscan
//   (blur(5px) saturate(0.7) far treatment; 4px micro-drift). The canvas is
//   rendered at viewport size, NOT overscan size — the raymarcher is expensive
//   and the far layer is blurred anyway, so the upscale is invisible.
// MID (0.7x): PixiJS nebula + glowing rings (additive over the flame).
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
import { drawFlameFrame } from './lib/flameCanvas';

export const FlamePixi: React.FC = () => {
  const frame = useCurrentFrame();
  const flameRef = useRef<HTMLCanvasElement>(null);
  const pixiHost = useRef<HTMLDivElement>(null);
  const p = frame / DURATION_FRAMES;
  const drive = driveAt(p);
  // Far layer: 0.35x parallax + 4px micro-drift (recipe hold drift, 1 cycle).
  const farX = -drive * 0.35 + 4 * Math.sin(2 * Math.PI * p);

  useEffect(() => {
    const flameCanvas = flameRef.current;
    const host = pixiHost.current;
    if (!flameCanvas || !host) return;
    const handle = delayRender();
    drawFlameFrame(flameCanvas, frame);
    const scene = createPixiScene(host);
    scene.update(frame);
    continueRender(handle);
    return () => scene.destroy();
  }, [frame]);

  return (
    <AbsoluteFill style={{ background: '#000000', overflow: 'hidden' }}>
      {/* FAR — live flame corridor (1280x720, scaled 1.15x for overscan margins) */}
      <canvas
        ref={flameRef}
        width={1280}
        height={720}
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
