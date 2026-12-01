// PIXIJS LAYER STACK — adapted from hunt-2 proof (templates/pixi-test/src/main.js).
// Pinned: pixi.js 7.4.2, @pixi/particle-emitter 5.0.10, @pixi/filter-glow 5.2.1.
// PIN Pixi 7 — Pixi 8 renders black with these peers.
//
// REMOTION RULE (frame purity): every rendered frame is a fresh mount, so NOTHING
// here accumulates state across frames. update(frame) is a pure function of frame:
// all motion is sin/cos with INTEGER cycles per 900-frame loop, or modulo arithmetic
// with periods that divide 15 s exactly. No ticker, no Math.random at update time.
// The proof's live @pixi/particle-emitter fountain is NOT used directly: an emitter
// keeps wall-clock particle state, so frame 900 never equals frame 0. Its look is
// reproduced EXACTLY as an analytic ember field below (same spawn torus, speed,
// color, alpha and scale curves), with lifetimes restricted to {1.5, 2.5} s — both
// divide 15 s, so the field is loop-exact. The emitter package stays installed
// (hunt record) for a non-looping fallback, but it is not imported here.
//
// LAYERING ADAPTATION vs the proof: the proof's nebula was an OPAQUE #05030a fill,
// which would hide the marble base completely. Here the nebula is ADDITIVE over a
// transparent app background (backgroundAlpha 0), so gold/teal blobs add glow on
// top of the marble instead of covering it.
//
// PARALLAX (video-shotcraft camera/depth-layer-moves, MultiplaneReal.tsx):
// far 0.35x / mid 0.7x / near 1.4x, one drive. The recipe's drive is a one-way
// dolly (165f @ 30fps, mid travel 1020px) — adapted to a loop as an OUT-AND-BACK
// sway: drive goes 0 -> DRIVE -> 0 with the recipe's DRIVE_EASE on each leg, so
// drive(0) = drive(900) = 0 and velocity is 0 at both ends (bezier is flat at
// both ends) — exact loop + C1 continuity at the seam.
// Overscan: the PixiJS app is 1760x1080 (viewport 1280x720 + 240px margins), so
// the largest (near, 1.4x * 110px = 154px) translation never reveals an edge.
import * as PIXI from 'pixi.js';
import { GlowFilter } from '@pixi/filter-glow';

export const VIEW_W = 1280;
export const VIEW_H = 720;
export const APP_W = 1760;
export const APP_H = 1080;
export const OX = (APP_W - VIEW_W) / 2; // 240 — overscan offset x
export const OY = (APP_H - VIEW_H) / 2; // 180 — overscan offset y
export const DURATION_FRAMES = 900; // 15 s at 60 fps

// --- shotcraft MultiplaneReal numbers (verbatim) ---
const DRIVE = 110; // mid-layer travel, px (recipe: 1020px @ 1920w; scaled to our frame)
const MID_K = 0.7;
const NEAR_K = 1.4;
// (Far-layer recipe numbers — blur 5px, saturate 0.7, 0.35x — live in FlamePixi.tsx,
// where the live marble canvas is rendered; they are not needed here.)
const SPEED_BLUR_AMOUNT = 0.2; // recipe SpeedBlur amount
const SPEED_BLUR_MAX = 10; // recipe SpeedBlur max
const HERO_SCALE = 1.035; // recipe hero lift scale
const HERO_RING_PX = 2.5; // recipe hero accent ring width

// --- cubic bezier (shotcraft _fixtures/Polish.tsx bezier) ---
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
      // bisection fallback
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

// --- seeded RNG (same LCG as the hunt-2 proof) ---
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

// Nebula blobs + dust, ADDITIVE (transparent base — see header note).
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

function noiseCanvas(): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d')!;
  const rnd = makeRnd(999);
  for (let i = 0; i < 260; i++) {
    const x = rnd() * 256;
    const y = rnd() * 256;
    const r = 12 + rnd() * 40;
    const grad = g.createRadialGradient(x, y, 0, x, y, r);
    grad.addColorStop(0, 'rgba(128,128,128,0.8)');
    grad.addColorStop(1, 'rgba(128,128,128,0)');
    g.fillStyle = grad;
    g.beginPath();
    g.arc(x, y, r, 0, 7);
    g.fill();
  }
  return c;
}

// --- analytic ember field (replaces the live emitter; loop-exact) ---
// Proof emitter config, verbatim values: pos (640,715), torus spawn radius 220 /
// inner 40, lifetime 1.2–2.6 s, frequency 0.008, maxParticles 900, moveSpeed
// 260 -> 60, scale 0.9 -> 0.15 (minMult 0.5), color ffd76a -> d4a017 -> 7a3d00,
// alpha 1 -> 0.8 -> 0, blend ADD. Loop adaptation: lifetime in {1.5, 2.5} s only
// (both divide 15 s), speed profile integrated analytically.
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

export interface PixiScene {
  update(frame: number): void;
  destroy(): void;
}

export function createPixiScene(
  parent: HTMLElement,
  opts?: { filters?: boolean },
): PixiScene {
  // opts.filters === false skips the three filter passes (Displacement /
  // Glow / Blur) — isolation probe: the full MarblePixi scene HUNG at
  // frame 0 while PixiMinimal (no filters) rendered in ~50 s, so the
  // filters (or the 1760x1080 antialiased context) are the prime suspects.
  const useFilters = opts?.filters !== false;
  const app = new PIXI.Application({
    width: APP_W,
    height: APP_H,
    backgroundAlpha: 0,
    antialias: true,
    // REQUIRED for Remotion capture: without preserveDrawingBuffer the
    // WebGL buffer is cleared after compositing and Remotion's screenshot
    // can capture a cleared/stale/partially-presented buffer — the full
    // 900-frame run's frames 0-1 came out wrong (mean diff 29 vs the
    // correct scene) while the 3-frame probe's f0 was correct. Racy,
    // run-dependent; see MARBLE_PIXI_AUDIT.md §8.
    preserveDrawingBuffer: true,
  });
  parent.appendChild(app.view as unknown as Node);

  // --- MID layer (0.7x): nebula bg + displacement ---
  const mid = new PIXI.Container();
  const bgTex = PIXI.Texture.from(nebulaCanvas());
  const bg = new PIXI.Sprite(bgTex);
  bg.blendMode = PIXI.BLEND_MODES.ADD;
  const dispTex = PIXI.Texture.from(noiseCanvas());
  const dispSprite = new PIXI.Sprite(dispTex);
  dispSprite.width = APP_W;
  dispSprite.height = APP_H;
  const disp = new PIXI.DisplacementFilter(dispSprite, 42);
  if (useFilters) {
    bg.filters = [disp];
  }
  mid.addChild(bg);
  mid.addChild(dispSprite);
  dispSprite.visible = false;

  // --- MID layer (0.7x): glowing concentric rings + GlowFilter ---
  const rings = new PIXI.Container();
  const g = new PIXI.Graphics();
  const cx = 880 + OX;
  const cy = 330 + OY;
  const ringCols = [0xffd76a, 0xd4a017, 0x8a5a10, 0x2a9d8f, 0xffc94d];
  for (let i = 0; i < 7; i++) {
    g.lineStyle(i % 2 ? 3 : 7, ringCols[i % ringCols.length], 0.9 - i * 0.08);
    g.drawCircle(cx, cy, 60 + i * 42);
  }
  g.lineStyle(5, 0xd4a017, 0.7);
  g.drawCircle(300 + OX, 480 + OY, 150);
  g.lineStyle(3, 0x2a9d8f, 0.8);
  g.drawCircle(300 + OX, 480 + OY, 110);
  g.lineStyle(9, 0xffd76a, 0.9);
  g.drawCircle(300 + OX, 480 + OY, 70);
  rings.addChild(g);
  // NOTE: filter-glow 5.2.1's TS types do not structurally match pixi.js 7.4.2's
  // Filter (protected _resolution) — a type-level-only mismatch. At runtime this
  // exact combination is proven: the hunt-2 PixiJS proof rendered with it.
  if (useFilters) {
    rings.filters = [
      new GlowFilter({ distance: 16, outerStrength: 2.2, color: 0xd4a017, quality: 0.6 }) as unknown as PIXI.Filter,
    ];
  }
  mid.addChild(rings);

  // --- NEAR layer (1.4x): 420 additive sparkles (bob + twinkle, loop-exact) ---
  const near = new PIXI.Container();
  const dotTex = PIXI.Texture.from(
    softDisc(32, 'rgba(255,255,255,1)', 'rgba(255,255,255,0)'),
  );
  const sparkles: { sp: PIXI.Sprite; x0: number; y0: number; ph: number; sc: number }[] = [];
  const rnd2 = makeRnd(4242);
  for (let i = 0; i < 420; i++) {
    const sp = new PIXI.Sprite(dotTex);
    const x0 = rnd2() * APP_W;
    const y0 = rnd2() * APP_H;
    const sc = 0.15 + rnd2() * 0.6;
    sp.scale.set(sc);
    sp.tint = [0xffd76a, 0xd4a017, 0xffffff, 0x7fe0d0][i % 4];
    sp.blendMode = PIXI.BLEND_MODES.ADD;
    near.addChild(sp);
    sparkles.push({ sp, x0, y0, ph: rnd2() * 6.28, sc });
  }

  // --- NEAR layer (1.4x): analytic ember field (240 embers) ---
  const embers: Ember[] = [];
  const emberSprites: PIXI.Sprite[] = [];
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
    const s = new PIXI.Sprite(dotTex);
    s.blendMode = PIXI.BLEND_MODES.ADD;
    near.addChild(s);
    emberSprites.push(s);
  }

  // --- NEAR layer (1.4x): pulsing core + hero ring ---
  const core = new PIXI.Sprite(
    PIXI.Texture.from(softDisc(220, 'rgba(255,220,130,0.95)', 'rgba(212,160,23,0)')),
  );
  core.anchor.set(0.5);
  core.x = cx;
  core.y = cy;
  core.blendMode = PIXI.BLEND_MODES.ADD;
  near.addChild(core);
  const heroRing = new PIXI.Graphics();
  heroRing.lineStyle(HERO_RING_PX, 0xffd76a, 1);
  heroRing.drawCircle(cx, cy, 150);
  near.addChild(heroRing);

  // Near-layer motion blur (recipe SpeedBlur: amount 0.2, max 10), via PixiJS BlurFilter.
  const nearBlur = new PIXI.BlurFilter();
  nearBlur.blur = 0;
  if (useFilters) {
    near.filters = [nearBlur];
  }

  app.stage.addChild(mid);
  app.stage.addChild(near);

  const TAU = Math.PI * 2;

  function update(frame: number): void {
    const p = frame / DURATION_FRAMES; // 0..1 over the loop
    const drive = driveAt(p);
    // Numerical per-frame velocity (px/frame) for the SpeedBlur.
    const pPlus = (frame + 1) / DURATION_FRAMES;
    const pMinus = (frame - 1 + DURATION_FRAMES) / DURATION_FRAMES;
    const vMid = ((driveAt(pPlus) - driveAt(pMinus)) / 2) * MID_K;
    const vNear = vMid * (NEAR_K / MID_K);
    nearBlur.blur = Math.min(SPEED_BLUR_MAX, SPEED_BLUR_AMOUNT * Math.abs(vNear));

    // Parallax translations (scene slides left as drive grows).
    mid.x = -drive * MID_K;
    near.x = -drive * NEAR_K;
    // Far-layer micro-drift (4px, recipe hold drift) is applied to the marble canvas
    // in FlamePixi.tsx; the mid layer gets no extra drift.

    // Displacement drift: 1 exact cycle per loop (proof: sin(t*0.21)/cos(t*0.17)).
    dispSprite.x = Math.sin(TAU * p) * 30;
    dispSprite.y = Math.cos(TAU * p) * 30;
    // Rings sway: 1 exact cycle (proof: sin(t*0.05)*0.12).
    rings.rotation = Math.sin(TAU * p) * 0.12;

    // Sparkles: bob ±16px (1 cycle) + twinkle (2 cycles). No rise/wrap, no Math.random.
    for (const s of sparkles) {
      s.sp.x = s.x0;
      s.sp.y = s.y0 + 16 * Math.sin(TAU * p + s.ph);
      s.sp.alpha = 0.35 + 0.5 * (0.5 + 0.5 * Math.sin(TAU * 2 * p + s.ph));
    }

    // Embers: analytic fountain. age wraps at life (1.5/2.5 s divide 15 s exactly).
    const t = frame / 60;
    for (let i = 0; i < EMBER_COUNT; i++) {
      const e = embers[i];
      const age = (((t + e.off) % e.life) + e.life) % e.life;
      const q = age / e.life;
      // speed 260 -> 60 linear in q; distance = integral = 260*age - 100*age^2/life
      const d = 260 * age - (100 * age * age) / e.life;
      const s = emberSprites[i];
      s.x = e.sx + Math.sin(e.theta) * d * 0.3;
      s.y = e.sy - Math.cos(e.theta) * d * 0.85;
      // scale 0.9 -> 0.15, alpha 1 -> 0.8 -> 0, color ffd76a -> d4a017 -> 7a3d00
      s.scale.set((0.9 + (0.15 - 0.9) * q) * e.mult);
      s.alpha = q < 0.7 ? 1 - (0.2 * q) / 0.7 : 0.8 * (1 - (q - 0.7) / 0.3);
      s.tint =
        q < 0.6
          ? lerpColor(0xffd76a, 0xd4a017, q / 0.6)
          : lerpColor(0xd4a017, 0x7a3d00, (q - 0.6) / 0.4);
    }

    // Core: 2-cycle pulse (proof: sin(t*1.4)) x hero-lift breath 1.035 (recipe,
    // loop-adapted: sin(pi*p) peaks mid-loop, returns to 1 at both ends).
    const lift = 1 + (HERO_SCALE - 1) * Math.sin(Math.PI * p);
    core.scale.set((1 + 0.12 * Math.sin(TAU * 2 * p)) * lift);
    heroRing.alpha = Math.sin(Math.PI * p);

    app.renderer.render(app.stage);
  }

  function destroy(): void {
    app.destroy(true, { children: true, texture: true });
  }

  return { update, destroy };
}
