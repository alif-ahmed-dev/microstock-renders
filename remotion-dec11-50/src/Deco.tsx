import React, { useEffect, useRef } from "react";
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  useCurrentFrame,
  useVideoConfig,
  useCurrentScale,
} from "remotion";
import { TAU, W, H, hsl, mulberry32 } from "./shared";

/**
 * DC01–DC06 — art-deco sunburst / fan / arch pattern variants.
 * Adobe's deco video shelf is flooded with gold ornament building up
 * on black (Gatsby frames, wavy gold lines) and comic pop-art centre
 * sunbursts. Every piece here is a filled-frame, deep-colour pattern
 * (emerald / teal / burgundy / navy) with gold only as an accent line,
 * and each differs in geometry + motion: scallop fan wall, arch
 * colonnade, horizon fan, scrolling tapestry bands, fan-medallion
 * grid, stepped skyline. No star polygons, no text.
 *
 * Loop rule: pure function of p = frame/durationInFrames, whole
 * cycles only; scrolling bands wrap by exactly one pattern period.
 * Canvas 1280x720, crisp edges, tight gold linework only.
 */

type Ctx = CanvasRenderingContext2D;
type Draw = (ctx: Ctx, p: number) => void;

const frac = (x: number) => x - Math.floor(x);
const GOLD = hsl(45, 95, 58);
const GOLD_DIM = hsl(42, 88, 46);

/** Moving diagonal background gradient (background itself always shifts). */
function bgGrad(ctx: Ctx, p: number, h1: number, h2: number, l1 = 16, l2 = 23) {
  const dx = Math.cos(TAU * p) * 260;
  const dy = Math.sin(TAU * p) * 160;
  const g = ctx.createLinearGradient(-dx, -dy, W + dx, H + dy);
  g.addColorStop(0, hsl(h1, 85, l1));
  g.addColorStop(0.55, hsl((h1 + h2) / 2, 88, (l1 + l2) / 2 + 3));
  g.addColorStop(1, hsl(h2, 85, l2));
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

/** Gold chevron stripe scrolling horizontally, wrapping by its period. */
function chevronBand(
  ctx: Ctx, p: number, y: number, h: number, dir: 1 | -1,
  bg: string, stripe: string,
) {
  const period = 96;
  const off = frac(p) * period * dir;
  ctx.fillStyle = bg;
  ctx.fillRect(0, y, W, h);
  ctx.strokeStyle = stripe;
  ctx.lineWidth = h * 0.3;
  ctx.lineJoin = "miter";
  ctx.beginPath();
  let k = 0;
  for (let x = -period * 2 + off; x <= W + period * 2; x += period / 2, k++) {
    const yy = y + (k % 2 === 0 ? h * 0.28 : h * 0.72);
    if (k === 0) ctx.moveTo(x, yy);
    else ctx.lineTo(x, yy);
  }
  ctx.stroke();
  ctx.fillStyle = GOLD;
  ctx.fillRect(0, y, W, 4);
  ctx.fillRect(0, y + h - 4, W, 4);
}

/* ------------------------------------------------------------------ */
/* DC01 — Scallop fan wall: overlapping rows of deco fan scallops
 * (emerald / teal / burgundy) with gold ray spokes and arc rings,
 * a breathing wave running diagonally across the wall (2 cycles).   */
const SCALLOP_FILLS = [hsl(158, 85, 31), hsl(190, 90, 35), hsl(345, 80, 33)];
const drawDC01: Draw = (ctx, p) => {
  bgGrad(ctx, p, 168, 196, 13, 19);
  const r0 = 92;
  const stepX = 128;
  const stepY = 74;
  for (let row = -1; row < 11; row++) {
    for (let col = -1; col < 12; col++) {
      const wave = Math.sin(TAU * (2 * p - row * 0.22 - col * 0.11));
      const cx = col * stepX + (row % 2 === 0 ? 0 : stepX / 2);
      const cy = row * stepY + wave * 9;
      const r = r0 + wave * 6;
      ctx.fillStyle = SCALLOP_FILLS[((row + col) % 3 + 3) % 3];
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = GOLD;
      ctx.lineWidth = 3;
      for (const rr of [r, r * 0.72, r * 0.45]) {
        ctx.beginPath();
        ctx.arc(cx, cy, rr, 0, Math.PI);
        ctx.stroke();
      }
      ctx.strokeStyle = hsl(45, 95, 58, 0.55);
      ctx.lineWidth = 2.5;
      for (let s = 1; s < 7; s++) {
        const a = (s / 7) * Math.PI;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r);
        ctx.stroke();
      }
      ctx.fillStyle = GOLD;
      ctx.beginPath();
      ctx.arc(cx, cy, 7, 0, Math.PI);
      ctx.fill();
    }
  }
};
export const DC01: React.FC = () => <CanvasArt draw={drawDC01} bg="#06302a" />;

/* ------------------------------------------------------------------ */
/* DC02 — Arch colonnade: seven tall nested deco arches (teal / navy
 * / emerald, gold inlay lines) rising and settling in staggered
 * phase over a burgundy ground with scrolling gold pinstripes.      */
const ARCH_FILLS = [hsl(186, 88, 32), hsl(224, 85, 34), hsl(158, 85, 30)];
const drawDC02: Draw = (ctx, p) => {
  bgGrad(ctx, p, 345, 322, 18, 25);
  const period = 48;
  const off = frac(p) * period;
  ctx.fillStyle = hsl(45, 95, 58, 0.16);
  for (let x = -period + off; x < W + period; x += period) ctx.fillRect(x, 0, 3, H);
  const n = 7;
  const aw = W / n;
  for (let i = 0; i < n; i++) {
    const cx = i * aw + aw / 2;
    const bob = Math.sin(TAU * (p + i / n)) * 20;
    const top = 118 + (i % 2) * 46 + bob;
    const half = aw * 0.44;
    for (let layer = 0; layer < 3; layer++) {
      const inset = layer * 22;
      const hw = half - inset;
      const ty = top + inset * 1.15;
      ctx.fillStyle =
        layer === 0
          ? ARCH_FILLS[i % 3]
          : layer === 1
            ? hsl(345, 80, 30)
            : hsl(45, 90, 50);
      ctx.beginPath();
      ctx.moveTo(cx - hw, H + 10);
      ctx.lineTo(cx - hw, ty + hw);
      ctx.arc(cx, ty + hw, hw, Math.PI, 0);
      ctx.lineTo(cx + hw, H + 10);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = GOLD;
      ctx.lineWidth = 3;
      ctx.stroke();
    }
    // stepped capital blocks at the spring line
    ctx.fillStyle = GOLD_DIM;
    ctx.fillRect(cx - half - 8, top + half - 6, 20, 12);
    ctx.fillRect(cx + half - 12, top + half - 6, 20, 12);
    ctx.fillRect(cx - 16, top - 22, 32, 12);
    ctx.fillRect(cx - 9, top - 36, 18, 14);
  }
};
export const DC02: React.FC = () => <CanvasArt draw={drawDC02} bg="#3d0a1e" />;

/* ------------------------------------------------------------------ */
/* DC03 — Horizon sunburst fan: alternating teal/navy/emerald wedges
 * fanning from below the frame (never a centre comic burst), rocking
 * by less than one wedge, crossed by pulsing concentric arch bands
 * and a scrolling burgundy chevron base.                            */
const FAN_FILLS = [hsl(186, 90, 34), hsl(226, 85, 32), hsl(156, 85, 30)];
const drawDC03: Draw = (ctx, p) => {
  bgGrad(ctx, p, 222, 186, 15, 22);
  const cx = W / 2;
  const cy = 870;
  const rock = Math.sin(TAU * p) * 0.032;
  const wedge = 0.14;
  let k = 0;
  for (let a = -Math.PI + 0.18; a < -0.17; a += wedge, k++) {
    ctx.fillStyle = FAN_FILLS[k % 3];
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, 1010, a + rock, a + wedge + rock);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = GOLD;
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(cx + Math.cos(a + rock) * 1010, cy + Math.sin(a + rock) * 1010);
    ctx.stroke();
  }
  const pulse = Math.sin(TAU * 2 * p) * 11;
  for (const [r, wdt, col] of [
    [300, 20, hsl(345, 80, 36, 0.9)],
    [438, 6, GOLD],
    [566, 20, hsl(345, 80, 36, 0.9)],
    [704, 6, GOLD],
    [832, 14, hsl(45, 90, 50, 0.85)],
  ] as const) {
    ctx.strokeStyle = col;
    ctx.lineWidth = wdt;
    ctx.beginPath();
    ctx.arc(cx, cy, r + pulse, Math.PI, TAU);
    ctx.stroke();
  }
  // central half-disc medallion on the horizon line
  ctx.fillStyle = hsl(45, 92, 52);
  ctx.beginPath();
  ctx.arc(cx, 648, 58 + Math.sin(TAU * 2 * p) * 5, Math.PI, TAU);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = hsl(345, 80, 32);
  ctx.lineWidth = 5;
  ctx.stroke();
  chevronBand(ctx, p, 648, 72, 1, hsl(345, 80, 27), GOLD_DIM);
};
export const DC03: React.FC = () => <CanvasArt draw={drawDC03} bg="#0a1e42" />;

/* ------------------------------------------------------------------ */
/* DC04 — Tapestry bands: six full-width deco bands (chevron, diamond
 * lattice, stepped meander) in teal/emerald/burgundy/navy with gold
 * rules, neighbouring bands scrolling in opposite directions, each
 * wrapping by exactly one pattern period.                           */
const drawDC04: Draw = (ctx, p) => {
  bgGrad(ctx, p, 180, 210, 15, 21);
  const bh = H / 6;
  // band 0 + 3: chevrons
  chevronBand(ctx, p, 0, bh, 1, hsl(186, 88, 27), hsl(158, 85, 42));
  chevronBand(ctx, p, bh * 3, bh, -1, hsl(226, 85, 28), hsl(345, 80, 42));
  // band 1 + 4: diamond rows scrolling opposite ways
  for (const [band, dir, bg, fill] of [
    [1, -1, hsl(345, 80, 26), hsl(186, 90, 40)],
    [4, 1, hsl(158, 85, 24), hsl(45, 92, 52)],
  ] as const) {
    const y = band * bh;
    const period = 120;
    const off = frac(p) * period * dir;
    ctx.fillStyle = bg;
    ctx.fillRect(0, y, W, bh);
    for (let x = -period + off; x < W + period; x += period) {
      ctx.fillStyle = fill;
      ctx.strokeStyle = GOLD;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(x, y + bh / 2);
      ctx.lineTo(x + 42, y + 14);
      ctx.lineTo(x + 84, y + bh / 2);
      ctx.lineTo(x + 42, y + bh - 14);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = hsl(345, 80, 40);
      ctx.beginPath();
      ctx.arc(x + 42, y + bh / 2, 8, 0, TAU);
      ctx.fill();
    }
    ctx.fillStyle = GOLD;
    ctx.fillRect(0, y, W, 4);
    ctx.fillRect(0, y + bh - 4, W, 4);
  }
  // band 2 + 5: stepped meander blocks
  for (const [band, dir, bg, fill] of [
    [2, 1, hsl(226, 85, 26), hsl(186, 90, 38)],
    [5, -1, hsl(186, 88, 24), hsl(345, 80, 40)],
  ] as const) {
    const y = band * bh;
    const period = 96;
    const off = frac(p) * period * dir;
    ctx.fillStyle = bg;
    ctx.fillRect(0, y, W, bh);
    ctx.fillStyle = fill;
    for (let x = -period * 2 + off; x < W + period * 2; x += period) {
      ctx.fillRect(x, y + bh - 30, 64, 30);
      ctx.fillRect(x + 12, y + bh - 56, 40, 26);
      ctx.fillRect(x + 24, y + 18, 16, bh - 74);
    }
    ctx.fillStyle = GOLD;
    ctx.fillRect(0, y, W, 4);
    ctx.fillRect(0, y + bh - 4, W, 4);
  }
};
export const DC04: React.FC = () => <CanvasArt draw={drawDC04} bg="#07333a" />;

/* ------------------------------------------------------------------ */
/* DC05 — Fan medallion grid: 4×3 tiled semicircle fans alternating
 * up/down in checker rhythm; inside each, turquoise/navy/burgundy
 * wedges rock gently behind gold arc rings, on deep emerald with
 * scrolling diagonal pinstripes.                                    */
const MEDAL_FILLS = [hsl(186, 90, 38), hsl(226, 85, 34), hsl(345, 80, 36)];
const drawDC05: Draw = (ctx, p) => {
  bgGrad(ctx, p, 158, 186, 13, 19);
  const period = 56;
  const off = frac(p) * period;
  ctx.strokeStyle = hsl(45, 95, 58, 0.13);
  ctx.lineWidth = 3;
  for (let x = -H + off; x < W + period; x += period) {
    ctx.beginPath();
    ctx.moveTo(x, H);
    ctx.lineTo(x + H, 0);
    ctx.stroke();
  }
  const cols = 4;
  const rows = 3;
  const cw = W / cols;
  const ch = H / rows;
  const R = 132;
  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < cols; i++) {
      const cx = i * cw + cw / 2;
      const cy = j * ch + ch / 2;
      const flip = (i + j) % 2 === 0 ? 1 : -1;
      const rock = Math.sin(TAU * (p + (i + j) / 7)) * 0.055;
      ctx.save();
      ctx.translate(cx, cy);
      ctx.scale(1, flip);
      ctx.beginPath();
      ctx.arc(0, 0, R, Math.PI, TAU);
      ctx.closePath();
      ctx.clip();
      const wedge = Math.PI / 13;
      for (let s = 0; s < 13; s++) {
        ctx.fillStyle = MEDAL_FILLS[s % 3];
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.arc(0, 0, R + 4, Math.PI + s * wedge + rock, Math.PI + (s + 1) * wedge + rock);
        ctx.closePath();
        ctx.fill();
      }
      ctx.strokeStyle = GOLD;
      for (const [rr, wdt] of [[R - 3, 5], [R * 0.68, 3.5], [R * 0.4, 3.5]] as const) {
        ctx.lineWidth = wdt;
        ctx.beginPath();
        ctx.arc(0, 0, rr, Math.PI, TAU);
        ctx.stroke();
      }
      ctx.fillStyle = hsl(45, 92, 52);
      ctx.beginPath();
      ctx.arc(0, 0, 30, Math.PI, TAU);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
      ctx.strokeStyle = hsl(45, 95, 58, 0.5);
      ctx.lineWidth = 2.5;
      ctx.strokeRect(i * cw + 10, j * ch + 10, cw - 20, ch - 20);
    }
  }
};
export const DC05: React.FC = () => <CanvasArt draw={drawDC05} bg="#06302a" />;

/* ------------------------------------------------------------------ */
/* DC06 — Stepped skyline: deco ziggurat towers in navy/teal/
 * burgundy/emerald with gold-lit windows chasing in whole cycles,
 * expanding concentric arch outlines behind, chevron base band.
 * Editorial poster geometry, frame filled edge to edge.             */
type Tower = { x: number; w: number; h: number; hue: number };
const TOWERS: Tower[] = [
  { x: -30, w: 190, h: 430, hue: 226 },
  { x: 150, w: 150, h: 560, hue: 186 },
  { x: 292, w: 210, h: 470, hue: 345 },
  { x: 492, w: 170, h: 610, hue: 158 },
  { x: 652, w: 200, h: 500, hue: 226 },
  { x: 842, w: 155, h: 585, hue: 345 },
  { x: 987, w: 185, h: 450, hue: 186 },
  { x: 1162, w: 160, h: 540, hue: 158 },
];
const winRand = mulberry32(60606);
const WINDOWS = TOWERS.flatMap((t, ti) => {
  const wins: { x: number; y: number; ph: number; k: number }[] = [];
  for (let y = H - t.h + 64; y < H - 96; y += 34) {
    for (let x = t.x + 22; x < t.x + t.w - 26; x += 32) {
      if (winRand() < 0.62)
        wins.push({ x, y, ph: winRand() * TAU, k: 1 + Math.floor(winRand() * 2) });
    }
  }
  void ti;
  return wins;
});
const drawDC06: Draw = (ctx, p) => {
  bgGrad(ctx, p, 230, 262, 16, 24);
  // expanding arch outlines behind the towers (wrap by one spacing)
  const spacing = 92;
  // wrap by TWO spacings so arch colour parity survives the wrap
  const offset = frac(p) * spacing * 2;
  ctx.lineWidth = 5;
  let ring = 0;
  for (let r = 120 + offset; r < 980; r += spacing, ring++) {
    ctx.strokeStyle = ring % 2 === 0 ? hsl(186, 90, 46, 0.75) : hsl(45, 92, 54, 0.7);
    ctx.beginPath();
    ctx.arc(W / 2, 660, r, Math.PI, TAU);
    ctx.stroke();
  }
  // sun half-disc rising/settling behind the central tower
  ctx.fillStyle = hsl(38, 100, 56);
  ctx.beginPath();
  ctx.arc(400, 172 + Math.sin(TAU * p) * 20, 80, 0, TAU);
  ctx.fill();
  ctx.strokeStyle = hsl(345, 80, 38);
  ctx.lineWidth = 6;
  ctx.stroke();
  for (const t of TOWERS) {
    const baseY = H - 64;
    const tiers: [number, number][] = [
      [t.w, t.h],
      [t.w * 0.72, t.h + 42],
      [t.w * 0.44, t.h + 78],
    ];
    tiers.forEach(([tw, th], idx) => {
      ctx.fillStyle = hsl(t.hue, 85, 30 - idx * 4);
      ctx.fillRect(t.x + (t.w - tw) / 2, baseY - th, tw, th);
      ctx.fillStyle = GOLD;
      ctx.fillRect(t.x + (t.w - tw) / 2, baseY - th, tw, 5);
    });
    ctx.fillStyle = GOLD_DIM;
    ctx.fillRect(t.x + t.w / 2 - 4, baseY - t.h - 118, 8, 42);
  }
  for (const win of WINDOWS) {
    const a = 0.3 + 0.7 * (0.5 + 0.5 * Math.sin(TAU * win.k * p + win.ph));
    ctx.fillStyle = hsl(45, 100, 62, a);
    ctx.fillRect(win.x, win.y, 13, 18);
  }
  chevronBand(ctx, p, H - 64, 64, -1, hsl(345, 80, 26), GOLD_DIM);
};
export const DC06: React.FC = () => <CanvasArt draw={drawDC06} bg="#0c1c46" />;
