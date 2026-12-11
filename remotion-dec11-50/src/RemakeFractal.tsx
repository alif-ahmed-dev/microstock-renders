import React, { useEffect, useRef } from "react";
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  useCurrentFrame,
  useVideoConfig,
  useCurrentScale,
} from "remotion";
import { GRAIN, TAU, W, H, hsl, mulberry32 } from "./shared";

/**
 * REMAKE previews F01V2 / F02V2 / F03V2 (Dec 11 batch). The originals
 * F01 (small Julia snowflake floating in a smooth rainbow-ring gradient),
 * F02 (Mandelbrot zoom-out with huge flat pink/orange interior) and F03
 * (Apollonian packing of huge flat blue discs) were too plain and empty.
 * These remakes keep the same math families but change the GEOMETRY:
 * tight frame-filling views, banded hard-edged colour with fine contour
 * lines in every region, patterned (never flat/black) interiors, and
 * ring-filled medallion discs. 1280x720, 60fps, 600 frames; every motion
 * is a pure function of p = frame / durationInFrames using WHOLE cycles
 * only (sin/cos of TAU*k*p, integer k), so frame 0 = frame 600 exactly.
 * No text, no six-point stars, no festival/face imagery.
 */

const fract = (x: number) => x - Math.floor(x);

/** Moving saturated background: gradient + two drifting tight glows. */
const BgStage: React.FC<{
  p: number;
  bg: string;
  glowA: string;
  glowB: string;
  children?: React.ReactNode;
}> = ({ p, bg, glowA, glowB, children }) => (
  <AbsoluteFill style={{ background: bg, overflow: "hidden" }}>
    <div
      style={{
        position: "absolute",
        left: 90 + Math.cos(TAU * p) * 150,
        top: -140 + Math.sin(TAU * p) * 90,
        width: 640,
        height: 520,
        borderRadius: "50%",
        background: `radial-gradient(circle, ${glowA} 0%, rgba(0,0,0,0) 68%)`,
        filter: "blur(34px)",
      }}
    />
    <div
      style={{
        position: "absolute",
        left: 640 - Math.cos(TAU * p) * 150,
        top: 330 - Math.sin(TAU * p) * 90,
        width: 680,
        height: 520,
        borderRadius: "50%",
        background: `radial-gradient(circle, ${glowB} 0%, rgba(0,0,0,0) 68%)`,
        filter: "blur(34px)",
      }}
    />
    {children}
    <div
      style={{
        position: "absolute",
        inset: 0,
        backgroundImage: GRAIN,
        opacity: 0.08,
        mixBlendMode: "overlay",
      }}
    />
  </AbsoluteFill>
);

/** Canvas stage: draws inside useEffect([frame]) gated by delayRender. */
const CanvasStage: React.FC<{
  cw: number;
  ch: number;
  bg: string;
  glowA: string;
  glowB: string;
  draw: (ctx: CanvasRenderingContext2D, p: number) => void;
}> = ({ cw, ch, bg, glowA, glowB, draw }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const ref = useRef<HTMLCanvasElement | null>(null);
  const drawRef = useRef(draw);
  drawRef.current = draw;
  const scale = useCurrentScale();
  const isVector = cw >= W;
  const factor = isVector ? scale : Math.min(scale, 2);
  useEffect(() => {
    const handle = delayRender();
    const canvas = ref.current;
    const ctx = canvas ? canvas.getContext("2d") : null;
    if (ctx) {
      if (isVector) ctx.setTransform(scale, 0, 0, scale, 0, 0);
      drawRef.current(ctx, frame / durationInFrames);
    }
    continueRender(handle);
  }, [frame, durationInFrames, scale, isVector]);
  return (
    <BgStage p={p} bg={bg} glowA={glowA} glowB={glowB}>
      <canvas
        ref={ref}
        width={cw * factor}
        height={ch * factor}
        style={{ position: "absolute", inset: 0, width: W, height: H }}
      />
    </BgStage>
  );
};

type RGB = [number, number, number];

/**
 * Banded (posterised) palette paint — the anti-rainbow-gradient tool.
 * t is in palette cycles; the cycle is cut into `bands` hard-edged bands,
 * each band a flat saturated stop with alternating luminance, a thin dark
 * contour line at its leading edge and a bright lip at its trailing edge.
 * Every region the field t varies across therefore carries fine contour
 * texture instead of a smooth wash. Writes straight into ImageData.
 */
function paintBand(
  data: Uint8ClampedArray,
  o: number,
  stops: RGB[],
  t: number,
  lumBase: number,
  bands: number,
) {
  const pos = fract(t) * bands;
  const band = Math.floor(pos);
  const f = pos - band;
  const stop = stops[Math.floor((band / bands) * stops.length) % stops.length];
  let lum = lumBase * (band % 2 === 0 ? 1.07 : 0.9);
  if (f < 0.15) lum *= 0.55; // dark contour line
  else if (f > 0.85) lum *= 1.24; // bright contour lip
  data[o] = Math.min(255, stop[0] * lum);
  data[o + 1] = Math.min(255, stop[1] * lum);
  data[o + 2] = Math.min(255, stop[2] * lum);
  data[o + 3] = 255;
}

/* ------------------------------------------------------------------ */
/* F01V2 — "Julia lace, frame-filling". True Julia iteration, view     */
/* cropped TIGHT (half-height 0.66 vs the original 1.28) so the lace   */
/* fills the frame edge-to-edge — no floating island, no empty wash.   */
/* c orbits a SMALL circle (r=0.018) around c0=-0.82+0.14i once per    */
/* loop: numerically checked, interior share stays ~39-52% and median  */
/* escape 18-35 all loop (a big orbit crosses the Mandelbrot boundary  */
/* and the set collapses to dust half the time). Colour: orbit-trap    */
/* distance to TWO trap points + escape-time, both cut into 36 narrow  */
/* bands per palette cycle with contour lines — jewel indigo/teal/     */
/* emerald/amber/magenta, never a smooth rainbow, never black inside.  */
/* Traps are seeded with z0 so even the fast-escaping corners carry    */
/* contour texture. Breathing zoom + sway, whole cycles.               */
/* ------------------------------------------------------------------ */
const JULIA_V2_PALETTE: RGB[] = [
  [72, 64, 255], // indigo
  [0, 205, 200], // teal
  [20, 225, 120], // emerald
  [255, 176, 16], // amber
  [244, 44, 164], // magenta
];
function drawJuliaV2(ctx: CanvasRenderingContext2D, p: number) {
  const cw = ctx.canvas.width;
  const ch = ctx.canvas.height;
  const img = ctx.createImageData(cw, ch);
  const data = img.data;
  const cx = -0.82 + 0.018 * Math.cos(TAU * p);
  const cy = 0.14 + 0.018 * Math.sin(TAU * p);
  const halfH = 0.66 * (1 + 0.07 * Math.sin(TAU * p + 1.3));
  const halfW = halfH * (cw / ch);
  const rot = 0.16 * Math.sin(TAU * p);
  const cosR = Math.cos(rot);
  const sinR = Math.sin(rot);
  const ox = 0.05 * Math.sin(TAU * p + 0.6);
  const oy = 0.04 * Math.cos(TAU * p);
  const MAX = 84;
  for (let y = 0; y < ch; y++) {
    const v = ((y / ch) * 2 - 1) * halfH;
    for (let x = 0; x < cw; x++) {
      const u = ((x / cw) * 2 - 1) * halfW;
      let zx = ox + u * cosR - v * sinR;
      let zy = oy + u * sinR + v * cosR;
      // Two orbit traps, seeded with z0 for corner texture.
      let trapA2 = (zx - 0.42) * (zx - 0.42) + (zy - 0.18) * (zy - 0.18);
      let trapB2 = (zx + 0.42) * (zx + 0.42) + (zy + 0.18) * (zy + 0.18);
      let i = 0;
      let r2 = zx * zx + zy * zy;
      while (i < MAX && r2 < 16) {
        const nzx = zx * zx - zy * zy + cx;
        zy = 2 * zx * zy + cy;
        zx = nzx;
        r2 = zx * zx + zy * zy;
        const da = (zx - 0.42) * (zx - 0.42) + (zy - 0.18) * (zy - 0.18);
        if (da < trapA2) trapA2 = da;
        const db = (zx + 0.42) * (zx + 0.42) + (zy + 0.18) * (zy + 0.18);
        if (db < trapB2) trapB2 = db;
        i++;
      }
      const trapA = Math.sqrt(trapA2);
      const trapB = Math.sqrt(trapB2);
      const trapMin = Math.min(trapA, trapB);
      const o = (y * cw + x) * 4;
      if (i >= MAX) {
        // Interior: jewel lace from the two traps, banded, bright.
        const t = 0.35 + trapA * 1.15 - trapB * 0.75 + trapMin * 0.6;
        paintBand(data, o, JULIA_V2_PALETTE, t, 0.88 + 0.45 * Math.exp(-trapMin * 2.6), 36);
      } else {
        const nu = i + 1 - Math.log2(Math.max(1e-9, Math.log(Math.sqrt(r2))));
        const t = nu * 0.042 + trapA * 0.38 - trapB * 0.22;
        paintBand(data, o, JULIA_V2_PALETTE, t, 0.92 + 0.38 * Math.exp(-trapMin * 2.2), 36);
      }
    }
  }
  ctx.putImageData(img, 0, 0);
}
export const F01V2: React.FC = () => (
  <CanvasStage
    cw={512}
    ch={288}
    bg="linear-gradient(140deg, #12064e 0%, #063b3a 55%, #4a0530 100%)"
    glowA="rgba(0,220,200,0.5)"
    glowB="rgba(244,44,164,0.45)"
    draw={drawJuliaV2}
  />
);

/* ------------------------------------------------------------------ */
/* F02V2 — "Mandelbrot spiral valley, filled interior". The view NEVER */
/* zooms out: width oscillates 0.06 -> 0.02 -> 0.06 on a cosine cycle  */
/* around a seahorse-valley filament centre (-0.7496, 0.1318), so      */
/* spirals/filaments fill the frame at every instant (the original     */
/* zoomed out to width 2.7 = giant flat interior). Numerically         */
/* checked: interior share runs ~41% -> ~9% across the zoom, median   */
/* escape 28-50 — a patterned interior medallion wrapped in filament   */
/* lace, never a flat wash. Interior coloured by orbit trap (origin    */
/* trap + second trap + closest-approach index) in banded plum/violet; */
/* exterior by banded escape-time + trap with contour lines, palette   */
/* coral/amber/emerald/azure/violet. Iterations capped at 160.         */
/* ------------------------------------------------------------------ */
const MANDEL_V2_PALETTE: RGB[] = [
  [255, 92, 64], // coral
  [255, 176, 16], // amber
  [24, 224, 140], // emerald
  [0, 180, 230], // azure
  [140, 64, 255], // violet
];
const MANDEL_V2_INTERIOR: RGB[] = [
  [122, 28, 168], // plum
  [150, 64, 255], // violet
  [205, 40, 150], // magenta-plum
  [74, 52, 220], // indigo
  [178, 84, 230], // orchid
];
function drawMandelV2(ctx: CanvasRenderingContext2D, p: number) {
  const cw = ctx.canvas.width;
  const ch = ctx.canvas.height;
  const img = ctx.createImageData(cw, ch);
  const data = img.data;
  const zoomPhase = 0.5 - 0.5 * Math.cos(TAU * p); // 0 -> 1 -> 0
  const width = Math.exp(
    Math.log(0.045) + (Math.log(0.015) - Math.log(0.045)) * zoomPhase,
  );
  const halfW = width / 2;
  const halfH = halfW * (ch / cw);
  const centreX = -0.7435 + 0.0012 * Math.cos(TAU * p);
  const centreY = 0.1285 + 0.0012 * Math.sin(TAU * p);
  const rot = 0.1 * Math.sin(TAU * p);
  const cosR = Math.cos(rot);
  const sinR = Math.sin(rot);
  const MAX = 160;
  for (let y = 0; y < ch; y++) {
    const v = ((y / ch) * 2 - 1) * halfH;
    for (let x = 0; x < cw; x++) {
      const u = ((x / cw) * 2 - 1) * halfW;
      const cx = centreX + u * cosR - v * sinR;
      const cy = centreY + u * sinR + v * cosR;
      let zx = 0;
      let zy = 0;
      let trapA2 = 1e9; // origin trap
      let trapB2 = 1e9; // trap at (0.45, 0.30)
      let trapIdx = 0; // iteration of closest origin approach
      let i = 0;
      let r2 = 0;
      while (i < MAX && r2 < 65536) {
        const nzx = zx * zx - zy * zy + cx;
        zy = 2 * zx * zy + cy;
        zx = nzx;
        r2 = zx * zx + zy * zy;
        if (r2 < trapA2) {
          trapA2 = r2;
          trapIdx = i;
        }
        const db = (zx - 0.45) * (zx - 0.45) + (zy - 0.3) * (zy - 0.3);
        if (db < trapB2) trapB2 = db;
        i++;
      }
      const trapA = Math.sqrt(trapA2);
      const trapB = Math.sqrt(trapB2);
      const o = (y * cw + x) * 4;
      if (i >= MAX) {
        // Patterned plum/violet interior — never flat, never black.
        const t = trapA * 5.2 + trapB * 2.1 + (trapIdx % 7) * 0.09;
        paintBand(data, o, MANDEL_V2_INTERIOR, t, 0.82 + 0.5 * Math.exp(-trapA * 3), 30);
      } else {
        const nu = i + 1 - Math.log2(Math.max(1e-9, Math.log(Math.sqrt(r2))));
        const t = nu * 0.085 + trapA * 0.55 - trapB * 0.3;
        paintBand(data, o, MANDEL_V2_PALETTE, t, 0.92 + 0.38 * Math.exp(-trapA * 2), 32);
      }
    }
  }
  ctx.putImageData(img, 0, 0);
}
export const F02V2: React.FC = () => (
  <CanvasStage
    cw={512}
    ch={288}
    bg="linear-gradient(140deg, #2a0a4a 0%, #063b3a 60%, #4a1a05 100%)"
    glowA="rgba(255,92,64,0.5)"
    glowB="rgba(24,224,140,0.45)"
    draw={drawMandelV2}
  />
);

/* ------------------------------------------------------------------ */
/* F03V2 — "Apollonian medallion packing". Descartes circle packing,   */
/* but SIX overlapping medallions tile the frame (largest disc radius  */
/* ~126px vs the original's ~210-350px flat blue discs) and NO disc is */
/* flat: every disc is filled with 1-5 concentric ring bands (colour   */
/* by recursion depth + ring), a gold centre dot and a thin gold rim.  */
/* ~270 circles per medallion, ~1600 discs total. Deep violet ground   */
/* with a drifting dot grid + twinkling dot starfield (dots only, no   */
/* star shapes) and moving gradient glows behind. Slow zoom-in-and-    */
/* back + sway rotation + hue drift, whole cycles. Canvas-drawn.       */
/* ------------------------------------------------------------------ */
type Circ = { k: number; x: number; y: number; depth: number };
function soddyCandidates(a: Circ, b: Circ, c: Circ): Circ[] {
  const ks = a.k + b.k + c.k;
  const disc = 2 * Math.sqrt(Math.abs(a.k * b.k + b.k * c.k + c.k * a.k));
  const sx = a.k * a.x + b.k * b.x + c.k * c.x;
  const sy = a.k * a.y + b.k * b.y + c.k * c.y;
  const prod = (p: Circ, q: Circ): [number, number] => [
    p.k * q.k * (p.x * q.x - p.y * q.y),
    p.k * q.k * (p.x * q.y + p.y * q.x),
  ];
  const p1 = prod(a, b);
  const p2 = prod(b, c);
  const p3 = prod(c, a);
  const tx = p1[0] + p2[0] + p3[0];
  const ty = p1[1] + p2[1] + p3[1];
  const tr = Math.hypot(tx, ty);
  const sqrtX = Math.sqrt((tr + tx) / 2);
  const sqrtY = (ty < 0 ? -1 : 1) * Math.sqrt(Math.max(0, (tr - tx) / 2));
  const out: Circ[] = [];
  for (const kk of [ks + disc, ks - disc]) {
    if (Math.abs(kk) < 1e-9) continue;
    for (const sgn of [1, -1]) {
      const x = (sx + sgn * 2 * sqrtX) / kk;
      const y = (sy + sgn * 2 * sqrtY) / kk;
      const tangent = [a, b, c].every(
        (ci) =>
          Math.abs(Math.hypot(x - ci.x, y - ci.y) - Math.abs(1 / kk + 1 / ci.k)) <
          1e-6,
      );
      if (tangent) out.push({ k: kk, x, y, depth: 0 });
    }
  }
  return out;
}
const MEDALLION_PACKING: Circ[] = (() => {
  const r = 1 / (1 + 2 / Math.sqrt(3));
  const k = 1 / r;
  const d = 1 - r;
  const outer: Circ = { k: -1, x: 0, y: 0, depth: -1 };
  const inners: Circ[] = [0, 1, 2].map((i) => {
    const a = Math.PI / 2 + (i * TAU) / 3;
    return { k, x: d * Math.cos(a), y: d * Math.sin(a), depth: 0 };
  });
  const all: Circ[] = [...inners];
  const same = (a: Circ, b: Circ) =>
    Math.abs(a.k - b.k) < 1e-6 && Math.hypot(a.x - b.x, a.y - b.y) < 1e-6;
  const fill = (a: Circ, b: Circ, c: Circ, parent: Circ, depth: number) => {
    for (const cand of soddyCandidates(a, b, c)) {
      if (same(cand, parent) || cand.k <= 0 || 1 / cand.k < 0.0068) continue;
      cand.depth = depth;
      all.push(cand);
      fill(a, b, cand, c, depth + 1);
      fill(b, c, cand, a, depth + 1);
      fill(a, c, cand, b, depth + 1);
    }
  };
  const quad = [outer, ...inners];
  for (let i = 0; i < 4; i++) {
    const triple = quad.filter((_, j) => j !== i);
    fill(triple[0], triple[1], triple[2], quad[i], 1);
  }
  const seen = new Set<string>();
  return all
    .filter((c) => {
      const key = `${c.k.toFixed(3)}|${c.x.toFixed(3)}|${c.y.toFixed(3)}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    })
    .sort((a, b) => 1 / b.k - 1 / a.k);
})();

const MEDALLIONS = [
  { x: 205, y: 185, hue: 186, rot: 0.4 },
  { x: 1075, y: 185, hue: 318, rot: 2.5 },
  { x: 205, y: 545, hue: 140, rot: 4.6 },
  { x: 1075, y: 545, hue: 24, rot: 1.8 },
  { x: 640, y: 150, hue: 262, rot: 3.9 },
  { x: 640, y: 580, hue: 210, rot: 5.7 },
];
const MEDALLION_R = 272;
const STAR_DOTS = (() => {
  const rand = mulberry32(9103);
  return Array.from({ length: 90 }, () => ({
    x: rand() * W,
    y: rand() * H,
    r: 1.6 + rand() * 2.4,
    hue: 160 + rand() * 200,
    phase: rand() * TAU,
  }));
})();

function drawMedallions(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  const hueDrift = 36 * Math.sin(TAU * p);

  // Drifting dot grid on the deep violet ground.
  const gridDx = 18 * Math.sin(TAU * p);
  const gridDy = 14 * Math.cos(TAU * p);
  for (let gy = -1; gy < 17; gy++) {
    for (let gx = -1; gx < 29; gx++) {
      const x = gx * 46 + (gy % 2 === 0 ? 0 : 23) + gridDx;
      const y = gy * 46 + gridDy;
      ctx.fillStyle = hsl(258 + ((gx * 7 + gy * 13) % 90) + hueDrift, 85, 46, 0.5);
      ctx.beginPath();
      ctx.arc(x, y, 2.3, 0, TAU);
      ctx.fill();
    }
  }
  // Twinkling dot starfield (round dots only).
  for (const s of STAR_DOTS) {
    const tw = 0.4 + 0.35 * Math.sin(TAU * 2 * p + s.phase);
    ctx.fillStyle = hsl(s.hue + hueDrift, 92, 66, tw);
    ctx.beginPath();
    ctx.arc(s.x + gridDx * 0.6, s.y + gridDy * 0.6, s.r, 0, TAU);
    ctx.fill();
  }

  // Six overlapping medallions, zooming in-and-back with a sway.
  const zoomPhase = 0.5 - 0.5 * Math.cos(TAU * p);
  const scale = 1.02 + 0.16 * zoomPhase;
  const sway = 0.038 * Math.sin(TAU * p);
  ctx.save();
  ctx.translate(W / 2, H / 2);
  ctx.rotate(sway);
  ctx.scale(scale, scale);
  ctx.translate(-W / 2, -H / 2);

  for (const m of MEDALLIONS) {
    const rot = m.rot + 0.05 * Math.sin(TAU * p + m.rot);
    const cosR = Math.cos(rot);
    const sinR = Math.sin(rot);
    // Outer medallion disc: ring bands + gold rim (visible in the gaps
    // between packing circles, so even the ground of the gasket is
    // textured, never a flat disc).
    const outerRings = [1, 0.8, 0.6, 0.4];
    outerRings.forEach((frac, j) => {
      ctx.fillStyle = hsl(m.hue + 70 + j * 34 + hueDrift, 78, 17 + j * 4);
      ctx.beginPath();
      ctx.arc(m.x, m.y, MEDALLION_R * frac, 0, TAU);
      ctx.fill();
    });
    ctx.strokeStyle = hsl(46, 95, 58, 0.95);
    ctx.lineWidth = 3.4;
    ctx.beginPath();
    ctx.arc(m.x, m.y, MEDALLION_R - 1.7, 0, TAU);
    ctx.stroke();

    for (const c of MEDALLION_PACKING) {
      const px = m.x + (c.x * cosR - c.y * sinR) * MEDALLION_R;
      const py = m.y + (c.x * sinR + c.y * cosR) * MEDALLION_R;
      const pr = (1 / c.k) * MEDALLION_R;
      const rings = pr >= 55 ? 5 : pr >= 30 ? 4 : pr >= 16 ? 3 : pr >= 7 ? 2 : 1;
      for (let j = 0; j < rings; j++) {
        const frac = 1 - (j / rings) * 0.84;
        ctx.fillStyle = hsl(
          m.hue + c.depth * 43 + j * 36 + hueDrift,
          90,
          52 - (j % 2) * 9 + (c.depth % 3) * 4,
        );
        ctx.beginPath();
        ctx.arc(px, py, pr * frac, 0, TAU);
        ctx.fill();
      }
      if (pr >= 5) {
        // Thin gold rim over a dark separator line.
        if (pr >= 10) {
          ctx.strokeStyle = "rgba(18,2,46,0.6)";
          ctx.lineWidth = Math.min(4.6, Math.max(1.6, pr * 0.06));
          ctx.beginPath();
          ctx.arc(px, py, pr - ctx.lineWidth / 2, 0, TAU);
          ctx.stroke();
        }
        ctx.strokeStyle = hsl(46, 95, 58, 0.92);
        ctx.lineWidth = Math.min(3.2, Math.max(1, pr * 0.045));
        ctx.beginPath();
        ctx.arc(px, py, pr - ctx.lineWidth / 2, 0, TAU);
        ctx.stroke();
        // Gold centre dot.
        ctx.fillStyle = hsl(46, 96, 63);
        ctx.beginPath();
        ctx.arc(px, py, Math.max(1.6, pr * 0.13), 0, TAU);
        ctx.fill();
      }
    }
  }
  ctx.restore();
}
export const F03V2: React.FC = () => (
  <CanvasStage
    cw={W}
    ch={H}
    bg="linear-gradient(150deg, #1a0650 0%, #12064e 45%, #3a0650 100%)"
    glowA="rgba(124,64,255,0.5)"
    glowB="rgba(0,200,230,0.45)"
    draw={drawMedallions}
  />
);
