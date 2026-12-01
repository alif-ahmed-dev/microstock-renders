// LOOP-SAFE ANIMATED GOLD MARBLE — genuinely 2D base for the FlamePixi
// replacement (Dec 1, 2026). Replaces the raymarched flame corridor, whose
// probe FAILED (run 46679509676: >=300 s/frame on GitHub CPU runners —
// 72-step geometry + 60-step volumetric flame in SwiftShader + fresh compile
// per frame cannot render; 180 frames = 12-18 h vs the 180-min timeout).
//
// WHY THIS IS CHEAP: pure 2D canvas ImageData math — domain-warped simplex
// fBm, 10 noise calls per pixel at 640x360 (230,400 px), no WebGL, no shader
// compile, no raymarch, no SDF. The canvas is CSS-upscaled to 1280x720 and
// the far layer is blurred 5px anyway, so the upscale is invisible.
//
// WHY THE LOOP IS EXACT (by construction, not by luck): every time-dependent
// term is a function of (cos θ, sin θ) with θ = 2π·frame/900 ONLY. At
// frame 0 and frame 900, θ = 0 and 2π → identical inputs → identical pixels.
// NOTE the motion period is the FULL 15 s loop (one circular drift per loop),
// so frame 0 == frame 900 exactly but frame 180 ≠ frame 0 — the 180-frame
// segment trick does NOT apply here. All 900 frames are distinct and the
// workflow renders 0-899. That is affordable because the base is cheap
// (~0.3 s/frame expected → ~5 min for the full loop), and a slow 15 s drift
// reads as continuous flow rather than a repeating 3 s pulse.
//
// WHY THE BACKGROUND VISIBLY MOVES (the PaperWarp hard rule): the sampling
// domain drifts in a CIRCLE of radius 0.22 (normalized units ≈ 141 px at
// 640 wide) once per loop — the veins visibly crawl/flow across the frame —
// AND the domain-warp field itself rotates with θ, so vein shapes morph
// while they drift, AND the vein-band phase shifts by 1.5·sin θ. Nothing in
// the frame is static. This is the direct answer to "the background gives
// no motion."
//
// PALETTE (gold-dominant — fixes PaperWarp's purple/teal dominance and the
// hunt-2 note "teal is loud"): gold #d4a017, deep amber, cream veins, dark
// bronze ground; teal only as a narrow accent band (small share).
// Math adapted from the hunt-2 proof (tools-fetch/hunt2/textures/patterns.html
// — domain-warped fBm marble, verified by eye as the richest texture in
// either hunt round), reworked for loop-safe animation + gold dominance.
import { createNoise2D } from 'simplex-noise';

export const MARBLE_W = 640;
export const MARBLE_H = 360;
export const DURATION = 900; // frames, 15 s at 60 fps

// Deterministic seed (same as the hunt-2 proof) — identical pixels on every
// machine and every run, so frame 900 really equals frame 0.
const noise = createNoise2D(() => 0.42);

function fbm(x: number, y: number, oct: number): number {
  let v = 0;
  let amp = 0.5;
  let f = 1;
  for (let i = 0; i < oct; i++) {
    v += amp * noise(x * f, y * f);
    amp *= 0.5;
    f *= 2.03;
  }
  return v;
}

const GOLD: [number, number, number] = [212, 160, 23];
const AMBER: [number, number, number] = [168, 106, 12];
const TEAL: [number, number, number] = [16, 120, 110];
const CREAM: [number, number, number] = [255, 233, 168];
const DARK: [number, number, number] = [26, 18, 6];

/** Pure function of (x, y, frame) — used by the Node loop-verification too. */
export function marblePixel(x: number, y: number, frame: number): [number, number, number] {
  const p = frame / DURATION;
  const th = 2 * Math.PI * p;
  const cosT = Math.cos(th);
  const sinT = Math.sin(th);
  const nx = x / MARBLE_W;
  const ny = y / MARBLE_H;
  // Circular drift of the sampling domain (radius 0.22 ≈ 141 px at 640 wide).
  const dx = 0.22 * cosT;
  const dy = 0.22 * sinT;
  // Domain warp — warp field itself rotates with θ, so veins morph as they drift.
  const wx = nx + dx + 0.3 * fbm(nx * 3 + 7 + 0.6 * cosT, ny * 3 + 3 + 0.6 * sinT, 3);
  const wy = ny + dy + 0.3 * fbm(nx * 3 + 13 + 0.6 * sinT, ny * 3 + 9 + 0.6 * cosT, 3);
  const v = fbm(wx * 4, wy * 4, 4) * 0.5 + 0.5; // 0..1 marble value
  // Vein bands — band phase shifts with sin θ (periodic).
  const w = Math.abs(Math.sin((wx + wy) * 9 + v * 5 + 1.5 * sinT));
  let c: [number, number, number];
  if (w > 0.88) c = CREAM;
  else if (v > 0.6) c = GOLD;
  else if (v > 0.46) c = AMBER;
  else if (v > 0.4) c = TEAL;
  else c = DARK;
  const t = Math.min(1, Math.max(0, (w - 0.7) / 0.3));
  const lift = 0.55 + 0.45 * t;
  return [
    Math.min(255, c[0] * lift + v * 40),
    Math.min(255, c[1] * lift + v * 30),
    Math.min(255, c[2] * lift),
  ];
}

/** Draw one frame of the animated marble into a 640x360 canvas. */
export function drawMarbleFrame(canvas: HTMLCanvasElement, frame: number): void {
  const ctx = canvas.getContext('2d');
  if (!ctx) {
    throw new Error('2d canvas unavailable — MarblePixi needs a 2D context');
  }
  const img = ctx.createImageData(MARBLE_W, MARBLE_H);
  const d = img.data;
  for (let y = 0; y < MARBLE_H; y++) {
    for (let x = 0; x < MARBLE_W; x++) {
      const [r, g, b] = marblePixel(x, y, frame);
      const i = (y * MARBLE_W + x) * 4;
      d[i] = r;
      d[i + 1] = g;
      d[i + 2] = b;
      d[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
}
