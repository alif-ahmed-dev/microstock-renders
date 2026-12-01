// 2D-CANVAS REBUILD of the PixiJS layer — MarblePixi v2 (Dec 2 2026).
//
// WHY: v1's live WebGL PixiJS canvas corrupted ~0.2–1% of frames in a
// deterministic wrong state (doubled additive core, displaced embers/rings —
// a WebGL-compositor capture race; preserveDrawingBuffer did NOT fix it;
// see MARBLE_PIXI_AUDIT.md §8). This module ports pixiScene.ts math 1:1 —
// same constants, seeds, positions, motion — onto a plain 2D canvas, so
// Remotion screenshots only 2D canvases, which have never shown this race.
// It also kills the other v1 failure mode (the PixiJS filter passes that
// HUNG SwiftShader) — glow is done with stackblur-canvas on CPU instead.
//
// PORTING NOTES (vs pixiScene.ts):
// - Nebula canvas, soft discs, sparkle/ember math, drive/parallax, core
//   pulse, hero ring: verbatim. The scene at frame N is pixel-identical in
//   geometry to v1; only the renderer changed.
// - two.js was the audit's named tool for this layer, but raw Canvas 2D was
//   chosen instead: the exact v1 scene math ports line-for-line (same seeds
//   and positions), while two.js would re-express it in a different scene
//   graph with no fidelity benefit and new API risk. two.js stays a proven
//   tool for future scenes; it is not needed to reproduce this one.
// - Glow: rings are drawn to a half-res offscreen canvas and blurred with
//   stackblur-canvas (radius 8 at half res ≈ GlowFilter distance 16), then
//   composited 'lighter' under the crisp rings. The core needs no extra glow
//   pass — it is already a soft radial disc.
// - The PixiJS DisplacementFilter on the nebula is dropped (it was one of the
//   hanging passes, and v1 filters-off already shipped without it): the
//   ±30px drift it applied is kept as a plain translation of the nebula.
// - The near-layer SpeedBlur is dropped: its value was ≤ ~0.1px at peak
//   drive velocity (0.2 × |vNear|, vNear ≤ ~0.5 px/frame) — invisible.
// - Rings rotate around the APP ORIGIN (0,0), exactly as in v1: PixiJS
//   container rotation pivots at (0,0), not at the ring centre. Do not
//   "fix" this — it is part of the proven look.
// - Frame purity (same as v1): update(frame) is a pure function of frame;
//   all motion is sin/cos with INTEGER cycles per 900-frame loop, or modulo
//   arithmetic with periods dividing 15 s exactly. No ticker, no
//   Math.random at update time.
import { canvasRGBA as stackBlurCanvasRGBA } from 'stackblur-canvas';

export const VIEW_W = 1280;
export const VIEW_H = 720;
export const APP_W = 1760;
export const APP_H = 1080;
export const OX = (APP_W - VIEW_W) / 2; // 240 — overscan offset x
export const OY = (APP_H - VIEW_H) / 2; // 180 — overscan offset y
export const DURATION_FRAMES = 900; // 15 s at 60 fps

// --- shotcraft MultiplaneReal numbers (verbatim from pixiScene.ts) ---
const DRIVE = 110; // mid-layer travel, px
const MID_K = 0.7;
const NEAR_K = 1.4;
const HERO_SCALE = 1.035; // recipe hero lift scale
const HERO_RING_PX = 2.5; // recipe hero accent ring width

// --- cubic bezier (shotcraft _fixtures/Polish.tsx bezier, verbatim) ---
function cubicBezier(x1: number, y1: number, x2: number, y2: number) {
  const cx = 3 * x1;
  const bx = 3 * (x2 - x1) - cx;
  const ax = 1 - cx - bx;
  const cy = 3 * y1;
  const by = 3 * (y2 - y1) - cy;
  const ay = 1 - cy - by;
  const sampleX = (t: number) => ((ax * t + bx) * t + cx) * t;
  const sampleY = (t: number) => ((ay * t + by) * t + cy) * t;
  const sampleDX = (t: number) => (3 * ax * t + 2 * bx) * t + cx;
  return (x: number) => {
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    let t = x;
    for (let i = 0; i < 8; i++) {
      const err = sampleX(t) - x;
      if (Math.abs(err) < 1e-6) break;
      const d = sampleDX(t);
      if (Math.abs(d) < 1e-6) break;
      t -= err / d;
    }
    if (t < 0 || t > 1) {
      let lo = 0;
      let hi = 1;
      t = x;
      while (hi - lo > 1e-6) {
        if (sampleX(t) < x) lo = t;
        else hi = t;
        t = (lo + hi) / 2;
      }
    }
    return sampleY(t);
  };
}
const DRIVE_EASE = cubicBezier(0.45, 0, 0.18, 1); // MultiplaneReal DRIVE_EASE, verbatim

/** Out-and-back drive, px (mid layer). 0 at p=0, DRIVE at p=0.5, 0 at p=1. */
export function driveAt(p: number): number {
  const u = p < 0.5 ? p * 2 : (1 - p) * 2;
  return DRIVE * DRIVE_EASE(u);
}

// --- seeded RNG (same LCG as the hunt-2 proof, verbatim) ---
function makeRnd(seed: number) {
  let s = seed;
  return () => (s = (s * 16807) % 2147483647) / 2147483647;
}

function softDisc(size: number, inner: string, outer: string): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d')!;
  const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grad.addColorStop(0, inner);
  grad.addColorStop(1, outer);
  g.fillStyle = grad;
  g.fillRect(0, 0, size, size);
  return c;
}

function cssRgb(hex: number): [number, number, number] {
  return [(hex >> 16) & 255, (hex >> 8) & 255, hex & 255];
}

// Nebula blobs + dust, ADDITIVE (verbatim from pixiScene.ts).
function nebulaCanvas(): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = APP_W;
  c.height = APP_H;
  const g = c.getContext('2d')!;
  g.globalCompositeOperation = 'lighter';
  const cols = [
    'rgba(212,160,23,',
    'rgba(255,205,90,',
    'rgba(140,90,10,',
    'rgba(20,90,80,',
    'rgba(120,40,120,',
  ];
  const rnd = makeRnd(12345);
  for (let i = 0; i < 110; i++) {
    const x = rnd() * APP_W;
    const y = rnd() * APP_H;
    const r = 60 + rnd() * 260;
    const col = cols[Math.floor(rnd() * cols.length)];
    const grad = g.createRadialGradient(x, y, 0, x, y, r);
    grad.addColorStop(0, col + (0.1 + rnd() * 0.22) + ')');
    grad.addColorStop(1, col + '0)');
    g.fillStyle = grad;
    g.beginPath();
    g.arc(x, y, r, 0, 7);
    g.fill();
  }
  for (let i = 0; i < 900; i++) {
    g.fillStyle = 'rgba(255,215,120,' + (0.15 + rnd() * 0.5) + ')';
    g.fillRect(rnd() * APP_W, rnd() * APP_H, 1.5, 1.5);
  }
  return c;
}

// --- analytic ember field (verbatim values from pixiScene.ts) ---
interface Ember {
  sx: number;
  sy: number;
  theta: number;
  life: number;
  off: number;
  mult: number;
}
const EMBER_COUNT = 240;
function lerpColor(a: number, b: number, t: number): number {
  const ar = (a >> 16) & 255;
  const ag = (a >> 8) & 255;
  const ab = a & 255;
  const br = (b >> 16) & 255;
  const bg = (b >> 8) & 255;
  const bb = b & 255;
  const r = Math.round(ar + (br - ar) * t);
  const g = Math.round(ag + (bg - ag) * t);
  const bl = Math.round(ab + (bb - ab) * t);
  return (r << 16) | (g << 8) | bl;
}

/** Ember colour at age fraction q — same two-segment ramp as v1. */
function emberColorAt(q: number): [number, number, number] {
  const hex =
    q < 0.6
      ? lerpColor(0xffd76a, 0xd4a017, q / 0.6)
      : lerpColor(0xd4a017, 0x7a3d00, (q - 0.6) / 0.4);
  return cssRgb(hex);
}

// --- rings geometry (verbatim from pixiScene.ts) ---
const RING_CX = 880 + OX; // 1120
const RING_CY = 330 + OY; // 510
const RING_COLS = [0xffd76a, 0xd4a017, 0x8a5a10, 0x2a9d8f, 0xffc94d];
const RING2_CX = 300 + OX; // 540
const RING2_CY = 480 + OY; // 660

/** Stroke the 7 concentric rings + the 3 second-group rings onto ctx. */
function drawRings(g: CanvasRenderingContext2D): void {
  for (let i = 0; i < 7; i++) {
    const [r, gg, b] = cssRgb(RING_COLS[i % RING_COLS.length]);
    g.strokeStyle = `rgba(${r},${gg},${b},${(0.9 - i * 0.08).toFixed(3)})`;
    g.lineWidth = i % 2 ? 3 : 7;
    g.beginPath();
    g.arc(RING_CX, RING_CY, 60 + i * 42, 0, 7);
    g.stroke();
  }
  g.strokeStyle = 'rgba(212,160,23,0.7)';
  g.lineWidth = 5;
  g.beginPath();
  g.arc(RING2_CX, RING2_CY, 150, 0, 7);
  g.stroke();
  g.strokeStyle = 'rgba(42,157,143,0.8)';
  g.lineWidth = 3;
  g.beginPath();
  g.arc(RING2_CX, RING2_CY, 110, 0, 7);
  g.stroke();
  g.strokeStyle = 'rgba(255,215,106,0.9)';
  g.lineWidth = 9;
  g.beginPath();
  g.arc(RING2_CX, RING2_CY, 70, 0, 7);
  g.stroke();
}

export interface TwoDScene {
  update(frame: number): void;
  destroy(): void;
}

export function createTwoDScene(canvas: HTMLCanvasElement): TwoDScene {
  const ctxRaw = canvas.getContext('2d');
  if (!ctxRaw) {
    throw new Error('2d canvas unavailable — MarblePixi v2 needs a 2D context');
  }
  // Non-null alias: TS narrowing does not persist into the update closure.
  const ctx: CanvasRenderingContext2D = ctxRaw;

  // --- static art, built once per mount (seeded — deterministic) ---
  const nebula = nebulaCanvas();
  const coreDisc = softDisc(256, 'rgba(255,220,130,0.95)', 'rgba(212,160,23,0)');

  // Sparkle discs: v1 multiplied a white soft disc by a tint; a radial
  // gradient in the tint colour is the same thing (white core × tint).
  const SPARKLE_TINTS = [0xffd76a, 0xd4a017, 0xffffff, 0x7fe0d0];
  const sparkleDiscs = SPARKLE_TINTS.map((hex) => {
    const [r, g, b] = cssRgb(hex);
    return softDisc(64, `rgba(${r},${g},${b},1)`, `rgba(${r},${g},${b},0)`);
  });

  // Ember discs: 25 steps across the two-segment colour ramp (q = step/24).
  const EMBER_STEPS = 25;
  const emberDiscs: HTMLCanvasElement[] = [];
  for (let s = 0; s < EMBER_STEPS; s++) {
    const [r, g, b] = emberColorAt(s / (EMBER_STEPS - 1));
    emberDiscs.push(softDisc(64, `rgba(${r},${g},${b},1)`, `rgba(${r},${g},${b},0)`));
  }

  // Sparkles (verbatim positions/scales/phases from pixiScene.ts).
  interface Sparkle {
    x0: number;
    y0: number;
    ph: number;
    sc: number;
    tint: number;
  }
  const sparkles: Sparkle[] = [];
  const rnd2 = makeRnd(4242);
  for (let i = 0; i < 420; i++) {
    sparkles.push({
      x0: rnd2() * APP_W,
      y0: rnd2() * APP_H,
      ph: rnd2() * 6.28,
      sc: 0.15 + rnd2() * 0.6,
      tint: i % 4,
    });
  }

  // Embers (verbatim spawn field from pixiScene.ts).
  const embers: Ember[] = [];
  const rnd3 = makeRnd(777);
  const ex = 640 + OX;
  const ey = 715 + OY;
  for (let i = 0; i < EMBER_COUNT; i++) {
    const theta = (rnd3() - 0.5) * 1.2; // mostly-upward cone, rad
    const r = 40 + rnd3() * 180; // torus radius 40..220
    embers.push({
      sx: ex + Math.sin(theta) * r,
      sy: ey - Math.cos(theta) * r * 0.4,
      theta,
      life: rnd3() < 0.5 ? 1.5 : 2.5, // divides 15 s -> loop-exact
      off: rnd3(),
      mult: 0.5 + rnd3() * 0.5,
    });
  }

  // Glow offscreen (half res) — reused every frame, redrawn per frame.
  const GLOW_W = APP_W / 2;
  const GLOW_H = APP_H / 2;
  const glowCanvas = document.createElement('canvas');
  glowCanvas.width = GLOW_W;
  glowCanvas.height = GLOW_H;
  const glowCtx = glowCanvas.getContext('2d')!;

  const TAU = Math.PI * 2;

  function update(frame: number): void {
    const p = frame / DURATION_FRAMES; // 0..1 over the loop
    const drive = driveAt(p);
    const rot = Math.sin(TAU * p) * 0.12; // rings sway, 1 exact cycle

    ctx.clearRect(0, 0, APP_W, APP_H);

    // --- MID layer (0.7x): nebula + rings ---
    ctx.save();
    ctx.translate(-drive * MID_K, 0);
    // Nebula, additive, with the old displacement drift as a plain
    // translation (±30px, 1 exact cycle). The distortion itself is gone
    // with the dropped DisplacementFilter (see header).
    ctx.globalCompositeOperation = 'lighter';
    ctx.drawImage(
      nebula,
      Math.sin(TAU * p) * 30,
      Math.cos(TAU * p) * 30,
    );
    // Ring glow: rings redrawn at half res, stackblurred, composited
    // 'lighter' under the crisp rings. Radius 8 at half res ≈ the
    // GlowFilter's distance 16 at full res.
    glowCtx.clearRect(0, 0, GLOW_W, GLOW_H);
    glowCtx.save();
    glowCtx.scale(0.5, 0.5);
    glowCtx.rotate(rot);
    drawRings(glowCtx);
    glowCtx.restore();
    stackBlurCanvasRGBA(glowCanvas, 0, 0, GLOW_W, GLOW_H, 8);
    ctx.drawImage(glowCanvas, 0, 0, APP_W, APP_H);
    // Crisp rings (rotation pivots at the app origin, as in v1).
    ctx.save();
    ctx.rotate(rot);
    drawRings(ctx);
    ctx.restore();
    ctx.restore(); // end MID

    // --- NEAR layer (1.4x): sparkles + embers + core + hero ring ---
    ctx.save();
    ctx.translate(-drive * NEAR_K, 0);
    ctx.globalCompositeOperation = 'lighter';

    // Sparkles: bob ±16px (1 cycle) + twinkle (2 cycles).
    for (const s of sparkles) {
      const y = s.y0 + 16 * Math.sin(TAU * p + s.ph);
      const alpha = 0.35 + 0.5 * (0.5 + 0.5 * Math.sin(TAU * 2 * p + s.ph));
      const size = 32 * s.sc;
      ctx.globalAlpha = alpha;
      ctx.drawImage(sparkleDiscs[s.tint], s.x0 - size / 2, y - size / 2, size, size);
    }

    // Embers: analytic fountain. age wraps at life (1.5/2.5 s divide 15 s).
    const t = frame / 60;
    for (let i = 0; i < EMBER_COUNT; i++) {
      const e = embers[i];
      const age = (((t + e.off) % e.life) + e.life) % e.life;
      const q = age / e.life;
      // speed 260 -> 60 linear in q; distance = 260*age - 100*age^2/life
      const d = 260 * age - (100 * age * age) / e.life;
      const x = e.sx + Math.sin(e.theta) * d * 0.3;
      const y = e.sy - Math.cos(e.theta) * d * 0.85;
      // scale 0.9 -> 0.15, alpha 1 -> 0.8 -> 0
      const scale = (0.9 + (0.15 - 0.9) * q) * e.mult;
      const size = 32 * scale;
      const alpha = q < 0.7 ? 1 - (0.2 * q) / 0.7 : 0.8 * (1 - (q - 0.7) / 0.3);
      const step = Math.min(
        EMBER_STEPS - 1,
        Math.max(0, Math.round(q * (EMBER_STEPS - 1))),
      );
      ctx.globalAlpha = alpha;
      ctx.drawImage(emberDiscs[step], x - size / 2, y - size / 2, size, size);
    }

    // Core: 2-cycle pulse × hero-lift breath 1.035 (peaks mid-loop).
    const lift = 1 + (HERO_SCALE - 1) * Math.sin(Math.PI * p);
    const coreScale = (1 + 0.12 * Math.sin(TAU * 2 * p)) * lift;
    const coreSize = 220 * coreScale;
    ctx.globalAlpha = 1;
    ctx.drawImage(
      coreDisc,
      RING_CX - coreSize / 2,
      RING_CY - coreSize / 2,
      coreSize,
      coreSize,
    );

    // Hero ring: fades in to mid-loop, out to the seam.
    ctx.globalAlpha = Math.sin(Math.PI * p);
    ctx.strokeStyle = '#ffd76a';
    ctx.lineWidth = HERO_RING_PX;
    ctx.beginPath();
    ctx.arc(RING_CX, RING_CY, 150, 0, 7);
    ctx.stroke();

    ctx.globalAlpha = 1;
    ctx.restore(); // end NEAR
  }

  function destroy(): void {
    // Nothing to dispose — plain canvases, GC'd with the component.
  }

  return { update, destroy };
}
