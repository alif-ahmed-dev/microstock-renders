import React, { useEffect, useRef } from "react";
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  useCurrentFrame,
  useVideoConfig,
  useCurrentScale,
} from "remotion";
import { TAU, W, H, hsl } from "./shared";

/**
 * OP01–OP06 — vividly coloured op-art / moiré optical waves.
 * Adobe's op-art video shelf is dominated by black-and-white hypnosis
 * spirals and twisting circles; every piece here is a full-frame,
 * saturated duotone/tri-colour pattern with a different geometry and
 * motion (twin orbiting ring sources, warped checker, travelling
 * contour bulge, corner ray interference, Riley stripes, tiled
 * expanding diamonds). No centre spiral anywhere.
 *
 * Loop rule: motion is a pure function of p = frame/durationInFrames,
 * whole cycles only (sin/cos of TAU*k*p, integer k; pattern offsets
 * wrap by exactly one pattern period), so frame 0 == frame N.
 * Canvas 1280x720 backing store, one element per frame, crisp edges,
 * slow hypnotic motion (no strobing: fastest cycle is 2 per 10 s).
 */

type Ctx = CanvasRenderingContext2D;
type Draw = (ctx: Ctx, p: number) => void;

const frac = (x: number) => x - Math.floor(x);

/** Moving diagonal background gradient (background itself always shifts). */
function bgGrad(ctx: Ctx, p: number, h1: number, h2: number, l1 = 17, l2 = 24) {
  const dx = Math.cos(TAU * p) * 260;
  const dy = Math.sin(TAU * p) * 160;
  const g = ctx.createLinearGradient(-dx, -dy, W + dx, H + dy);
  g.addColorStop(0, hsl(h1, 88, l1));
  g.addColorStop(0.55, hsl((h1 + h2) / 2, 90, (l1 + l2) / 2 + 3));
  g.addColorStop(1, hsl(h2, 88, l2));
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
}

const CanvasArt: React.FC<{ draw: Draw; bg: string }> = ({ draw, bg }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const ref = useRef<HTMLCanvasElement>(null);
  const p = frame / durationInFrames;
  const scale = useCurrentScale();
  useEffect(() => {
    const handle = delayRender();
    const ctx = ref.current?.getContext("2d");
    if (ctx) {
      ctx.setTransform(scale, 0, 0, scale, 0, 0);
      draw(ctx, p);
    }
    continueRender(handle);
  }, [frame, p, draw, scale]);
  return (
    <AbsoluteFill style={{ background: bg, overflow: "hidden" }}>
      <canvas ref={ref} width={W * scale} height={H * scale} style={{ width: W, height: H }} />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/* OP01 — Twin-source ring moiré: two concentric ring sets (cyan and
 * magenta, screen-blended) whose centres orbit in opposite phase, so
 * interference lobes travel across the frame. Rings expand outward,
 * wrapping by exactly one ring spacing (2 cycles per loop).          */
const drawOP01: Draw = (ctx, p) => {
  bgGrad(ctx, p, 258, 322, 15, 21);
  const spacing = 30;
  const offset = frac(2 * p) * spacing;
  const centres = [
    { x: 430 + Math.cos(TAU * p) * 95, y: 360 + Math.sin(TAU * p) * 72, hue: 186 },
    { x: 850 - Math.cos(TAU * p) * 95, y: 360 - Math.sin(TAU * p) * 72, hue: 328 },
  ];
  ctx.globalCompositeOperation = "lighter";
  ctx.lineWidth = 13;
  for (const c of centres) {
    ctx.strokeStyle = hsl(c.hue, 100, 52, 0.8);
    for (let r = offset - spacing; r < 980; r += spacing) {
      if (r <= 2) continue;
      ctx.beginPath();
      ctx.arc(c.x, c.y, r, 0, TAU);
      ctx.stroke();
    }
    ctx.fillStyle = hsl(c.hue, 100, 68, 0.95);
    ctx.beginPath();
    ctx.arc(c.x, c.y, 13 + 4 * Math.sin(TAU * 2 * p), 0, TAU);
    ctx.fill();
  }
  ctx.globalCompositeOperation = "source-over";
};
export const OP01: React.FC = () => <CanvasArt draw={drawOP01} bg="#1b0b38" />;

/* ------------------------------------------------------------------ */
/* OP02 — Warped checkerboard wave: a blue/orange checker whose grid
 * vertices ride two travelling sine waves (horizontal + vertical),
 * with a magenta diagonal accent band. The board itself breathes.   */
const drawOP02: Draw = (ctx, p) => {
  bgGrad(ctx, p, 230, 280, 20, 26);
  const cols = 32;
  const rows = 18;
  const cell = W / cols;
  const vx = (i: number, j: number) =>
    i * cell + 19 * Math.sin(TAU * (2 * (j / rows) - 2 * p) + i * 0.16);
  const vy = (i: number, j: number) =>
    j * cell + 13 * Math.sin(TAU * (2 * (i / cols) + 2 * p) + j * 0.16);
  ctx.lineWidth = 2;
  ctx.strokeStyle = hsl(262, 85, 20, 0.85);
  for (let j = -1; j < rows + 1; j++) {
    for (let i = -1; i < cols + 1; i++) {
      const diag = ((i - j) % 9 + 9) % 9 === 0;
      ctx.fillStyle = diag
        ? hsl(322, 100, (i + j) % 2 === 0 ? 54 : 44)
        : (i + j) % 2 === 0
          ? hsl(222, 92, 42)
          : hsl(28, 100, 55);
      ctx.beginPath();
      ctx.moveTo(vx(i, j), vy(i, j));
      ctx.lineTo(vx(i + 1, j), vy(i + 1, j));
      ctx.lineTo(vx(i + 1, j + 1), vy(i + 1, j + 1));
      ctx.lineTo(vx(i, j + 1), vy(i, j + 1));
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
  }
};
export const OP02: React.FC = () => <CanvasArt draw={drawOP02} bg="#141b4d" />;

/* ------------------------------------------------------------------ */
/* OP03 — Travelling contour bulge: topographic contour lines in a
 * teal→blue→magenta hue ramp, pushed apart by two gaussian bumps
 * orbiting in opposite phase, so the "hill" travels the frame.      */
const drawOP03: Draw = (ctx, p) => {
  bgGrad(ctx, p, 262, 300, 14, 20);
  const b1 = { x: 640 + Math.cos(TAU * p) * 430, y: 360 + Math.sin(TAU * p) * 225 };
  const b2 = { x: 640 - Math.cos(TAU * p) * 430, y: 360 - Math.sin(TAU * p) * 225 };
  const lines = 34;
  ctx.lineWidth = 9;
  ctx.lineCap = "round";
  for (let i = 0; i < lines; i++) {
    const baseY = -24 + i * 24;
    ctx.strokeStyle = hsl(168 + (i / (lines - 1)) * 175, 100, 57);
    ctx.beginPath();
    for (let x = -16; x <= W + 16; x += 16) {
      const d1 = (x - b1.x) ** 2 + (baseY - b1.y) ** 2;
      const d2 = (x - b2.x) ** 2 + (baseY - b2.y) ** 2;
      const y =
        baseY -
        78 * Math.exp(-d1 / (2 * 185 ** 2)) +
        62 * Math.exp(-d2 / (2 * 185 ** 2));
      if (x === -16) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
};
export const OP03: React.FC = () => <CanvasArt draw={drawOP03} bg="#1d0a3d" />;

/* ------------------------------------------------------------------ */
/* OP04 — Radial line interference: two straight-ray fans fired from
 * the left and right edges (cyan vs magenta, screen-blended) rocking
 * in opposite phase; their crossing makes a travelling diamond
 * moiré down the centre. No sunburst centre, no rotation.           */
const drawOP04: Draw = (ctx, p) => {
  bgGrad(ctx, p, 292, 338, 15, 22);
  const fans = [
    { x: -70, y: 360, base: 0, hue: 190, rock: 0.038 },
    { x: W + 70, y: 360, base: Math.PI, hue: 322, rock: -0.038 },
  ];
  ctx.globalCompositeOperation = "lighter";
  ctx.lineWidth = 10;
  for (const f of fans) {
    ctx.strokeStyle = hsl(f.hue, 100, 53, 0.72);
    const rock = Math.sin(TAU * p) * f.rock;
    for (let a = -1.22; a <= 1.221; a += 0.061) {
      const ang = f.base + a + rock;
      ctx.beginPath();
      ctx.moveTo(f.x, f.y);
      ctx.lineTo(f.x + Math.cos(ang) * 1560, f.y + Math.sin(ang) * 1560);
      ctx.stroke();
    }
  }
  ctx.globalCompositeOperation = "source-over";
};
export const OP04: React.FC = () => <CanvasArt draw={drawOP04} bg="#2b0730" />;

/* ------------------------------------------------------------------ */
/* OP05 — Riley undulating stripes: full-height vertical stripes in
 * an 8-hue saturated cycle, each boundary a travelling sine wave
 * phase-shifted per stripe so widths swell and pinch as the wave
 * runs downward (2 cycles). Hue breathes ±14° once per loop.        */
const RILEY_HUES = [174, 145, 85, 45, 18, 330, 275, 215];
const drawOP05: Draw = (ctx, p) => {
  bgGrad(ctx, p, 240, 300, 18, 24);
  const stripeW = 64;
  const count = 22;
  const hueShift = 14 * Math.sin(TAU * p);
  const bx = (i: number, y: number) =>
    i * stripeW - stripeW +
    34 * Math.sin(TAU * (2 * (y / H) - 2 * p) + i * 0.55);
  for (let i = 0; i < count; i++) {
    ctx.fillStyle = hsl(RILEY_HUES[i % RILEY_HUES.length] + hueShift, 96, 52);
    ctx.beginPath();
    for (let y = -20; y <= H + 20; y += 20) {
      if (y === -20) ctx.moveTo(bx(i, y), y);
      else ctx.lineTo(bx(i, y), y);
    }
    for (let y = H + 20; y >= -20; y -= 20) ctx.lineTo(bx(i + 1, y), y);
    ctx.closePath();
    ctx.fill();
  }
};
export const OP05: React.FC = () => <CanvasArt draw={drawOP05} bg="#101a4a" />;

/* ------------------------------------------------------------------ */
/* OP06 — Expanding diamond lattice: a 4×2 tile grid, each tile a set
 * of concentric diamond outlines expanding and wrapping by one ring
 * spacing; neighbouring tiles run half a cycle out of phase in
 * swapped coral/teal, so the lattice pulses in checker rhythm.      */
const drawOP06: Draw = (ctx, p) => {
  bgGrad(ctx, p, 252, 318, 15, 22);
  const cols = 4;
  const rows = 2;
  const cw = W / cols;
  const ch = H / rows;
  const spacing = 34;
  ctx.lineWidth = 12;
  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < cols; i++) {
      const cx = i * cw + cw / 2;
      const cy = j * ch + ch / 2;
      const checker = (i + j) % 2;
      // wrap by TWO spacings so ring colour parity survives the wrap
      const offset = frac(p + checker * 0.5) * spacing * 2;
      ctx.save();
      ctx.beginPath();
      ctx.rect(i * cw, j * ch, cw, ch);
      ctx.clip();
      let ring = 0;
      for (let r = offset - spacing; r < 330; r += spacing, ring++) {
        if (r <= 4) continue;
        ctx.strokeStyle =
          (ring + checker) % 2 === 0 ? hsl(16, 100, 57) : hsl(174, 100, 47);
        ctx.beginPath();
        ctx.moveTo(cx, cy - r * 0.8);
        ctx.lineTo(cx + r, cy);
        ctx.lineTo(cx, cy + r * 0.8);
        ctx.lineTo(cx - r, cy);
        ctx.closePath();
        ctx.stroke();
      }
      const core = 26 + 9 * Math.sin(TAU * 2 * p + checker * Math.PI);
      ctx.fillStyle = checker === 0 ? hsl(46, 100, 56) : hsl(322, 100, 58);
      ctx.beginPath();
      ctx.moveTo(cx, cy - core * 0.8);
      ctx.lineTo(cx + core, cy);
      ctx.lineTo(cx, cy + core * 0.8);
      ctx.lineTo(cx - core, cy);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }
  }
};
export const OP06: React.FC = () => <CanvasArt draw={drawOP06} bg="#1c0b3a" />;
