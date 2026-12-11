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
 * Fractal-zoom niche, 7 variants (F01..F07). 1280x720, 60fps, 600 frames.
 * Every motion is a pure function of p = frame / durationInFrames using
 * WHOLE cycles only (sin/cos of TAU*k*p, integer k; F05 zooms by exactly
 * 8 = 2^3 so the Sierpinski pattern maps onto itself), so frame 0 and
 * frame 600 match exactly — seamless loop.
 * Adobe's flooded fractal look (golden kaleidoscope, purple/copper space
 * universe, rainbow-on-black Mandelbrot, spiral stained glass) is avoided:
 * these are filled, saturated, full-frame geometric/math fractals.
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
/** Cyclic palette lookup, t wraps. Stops are saturated, never near-black. */
function paletteAt(stops: RGB[], t: number): RGB {
  const n = stops.length;
  const u = fract(t) * n;
  const i = Math.floor(u) % n;
  const f = u - Math.floor(u);
  const a = stops[i];
  const b = stops[(i + 1) % n];
  return [
    a[0] + (b[0] - a[0]) * f,
    a[1] + (b[1] - a[1]) * f,
    a[2] + (b[2] - a[2]) * f,
  ];
}

/* ------------------------------------------------------------------ */
/* F01 — Julia set morph: c travels once around the circle |c|=0.7885, */
/* orbit-trap colouring fills the whole frame (no black interior).    */
/* ------------------------------------------------------------------ */
const JULIA_PALETTE: RGB[] = [
  [0, 196, 186], // teal
  [24, 224, 118], // emerald
  [255, 176, 16], // amber
  [244, 44, 164], // magenta
  [124, 64, 255], // violet
];
function drawJulia(ctx: CanvasRenderingContext2D, p: number) {
  const cw = ctx.canvas.width;
  const ch = ctx.canvas.height;
  const img = ctx.createImageData(cw, ch);
  const data = img.data;
  const cx = 0.7885 * Math.cos(TAU * p);
  const cy = 0.7885 * Math.sin(TAU * p);
  const halfH = 1.28 * (1 + 0.1 * Math.sin(TAU * p));
  const halfW = halfH * (cw / ch);
  const rot = 0.3 * Math.sin(TAU * p);
  const cosR = Math.cos(rot);
  const sinR = Math.sin(rot);
  const MAX = 72;
  for (let y = 0; y < ch; y++) {
    const v = ((y / ch) * 2 - 1) * halfH;
    for (let x = 0; x < cw; x++) {
      const u = ((x / cw) * 2 - 1) * halfW;
      let zx = u * cosR - v * sinR;
      let zy = u * sinR + v * cosR;
      let trap = 1e9;
      let i = 0;
      let r2 = zx * zx + zy * zy;
      while (i < MAX && r2 < 16) {
        const nzx = zx * zx - zy * zy + cx;
        zy = 2 * zx * zy + cy;
        zx = nzx;
        r2 = zx * zx + zy * zy;
        if (r2 < trap) trap = r2;
        i++;
      }
      trap = Math.sqrt(trap);
      let t: number;
      if (i >= MAX) {
        t = 0.6 + trap * 0.85; // interior coloured by orbit trap, bright
      } else {
        const nu = i + 1 - Math.log2(Math.max(1e-9, Math.log(Math.sqrt(r2))));
        t = nu * 0.05 + trap * 0.2;
      }
      const col = paletteAt(JULIA_PALETTE, t);
      const lum = 0.72 + 0.5 * Math.exp(-trap * 1.15);
      const o = (y * cw + x) * 4;
      data[o] = Math.min(255, col[0] * lum);
      data[o + 1] = Math.min(255, col[1] * lum);
      data[o + 2] = Math.min(255, col[2] * lum);
      data[o + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
}
export const F01: React.FC = () => (
  <CanvasStage
    cw={480}
    ch={270}
    bg="linear-gradient(140deg, #063b3a 0%, #2a0a4a 55%, #4a0530 100%)"
    glowA="rgba(0,220,200,0.5)"
    glowB="rgba(244,44,164,0.45)"
    draw={drawJulia}
  />
);

/* ------------------------------------------------------------------ */
/* F02 — Mandelbrot seahorse-valley zoom, in then back out (whole     */
/* cosine cycle), filled plum interior, coral/emerald/violet bands.   */
/* ------------------------------------------------------------------ */
const MANDEL_PALETTE: RGB[] = [
  [255, 92, 64], // coral
  [255, 176, 16], // amber
  [24, 224, 140], // emerald
  [0, 180, 230], // azure
  [140, 64, 255], // violet
  [244, 44, 164], // magenta
];
function drawMandel(ctx: CanvasRenderingContext2D, p: number) {
  const cw = ctx.canvas.width;
  const ch = ctx.canvas.height;
  const img = ctx.createImageData(cw, ch);
  const data = img.data;
  const zoomPhase = 0.5 - 0.5 * Math.cos(TAU * p); // 0 -> 1 -> 0
  const width = Math.exp(
    Math.log(2.7) + (Math.log(0.035) - Math.log(2.7)) * zoomPhase,
  );
  const halfW = width / 2;
  const halfH = halfW * (ch / cw);
  const centreX = -0.743643887;
  const centreY = 0.131825904;
  const rot = 0.16 * Math.sin(TAU * p);
  const cosR = Math.cos(rot);
  const sinR = Math.sin(rot);
  const MAX = 190;
  for (let y = 0; y < ch; y++) {
    const v = ((y / ch) * 2 - 1) * halfH;
    for (let x = 0; x < cw; x++) {
      const u = ((x / cw) * 2 - 1) * halfW;
      const cx = centreX + u * cosR - v * sinR;
      const cy = centreY + u * sinR + v * cosR;
      let zx = 0;
      let zy = 0;
      let trap = 1e9;
      let i = 0;
      let r2 = 0;
      while (i < MAX && r2 < 65536) {
        const nzx = zx * zx - zy * zy + cx;
        zy = 2 * zx * zy + cy;
        zx = nzx;
        r2 = zx * zx + zy * zy;
        if (r2 < trap) trap = r2;
        i++;
      }
      trap = Math.sqrt(trap);
      const o = (y * cw + x) * 4;
      if (i >= MAX) {
        const g = Math.exp(-trap * 2.2);
        data[o] = 96 + 140 * g;
        data[o + 1] = 14 + 34 * g;
        data[o + 2] = 118 + 44 * g;
      } else {
        const nu = i + 1 - Math.log2(Math.max(1e-9, Math.log(Math.sqrt(r2))));
        const col = paletteAt(MANDEL_PALETTE, nu * 0.038 + trap * 0.14);
        const lum = 0.78 + 0.42 * Math.exp(-trap * 1.3);
        data[o] = Math.min(255, col[0] * lum);
        data[o + 1] = Math.min(255, col[1] * lum);
        data[o + 2] = Math.min(255, col[2] * lum);
      }
      data[o + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
}
export const F02: React.FC = () => (
  <CanvasStage
    cw={480}
    ch={270}
    bg="linear-gradient(140deg, #2a0a4a 0%, #063b3a 60%, #4a1a05 100%)"
    glowA="rgba(255,92,64,0.5)"
    glowB="rgba(24,224,140,0.45)"
    draw={drawMandel}
  />
);

/* ------------------------------------------------------------------ */
/* F03 — Apollonian circle packing (Descartes' theorem), filled       */
/* circles, slow zoom into an off-centre gap and back, hue by depth.  */
/* ------------------------------------------------------------------ */
type Circ = { k: number; x: number; y: number; depth: number };
function soddyCandidates(a: Circ, b: Circ, c: Circ): Circ[] {
  const ks = a.k + b.k + c.k;
  const disc = 2 * Math.sqrt(Math.abs(a.k * b.k + b.k * c.k + c.k * a.k));
  const sx = a.k * a.x + b.k * b.x + c.k * c.x;
  const sy = a.k * a.y + b.k * b.y + c.k * c.y;
  // complex sqrt of k1k2 z1z2 + k2k3 z2z3 + k3k1 z3z1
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
const APOLLONIAN: Circ[] = (() => {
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
      if (same(cand, parent) || cand.k <= 0 || 1 / cand.k < 0.009) continue;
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
    .sort((a, b) => 1 / b.k - 1 / a.k)
    .slice(0, 420);
})();
export const F03: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const zoomPhase = 0.5 - 0.5 * Math.cos(TAU * p);
  const scale = 450 + 300 * zoomPhase;
  const sway = 16 * Math.sin(TAU * p);
  const hueShift = 55 * Math.sin(TAU * p);
  const fx = 0.14 * zoomPhase;
  const fy = -0.1 * zoomPhase;
  return (
    <BgStage
      p={p}
      bg="linear-gradient(150deg, #1a0650 0%, #063b4a 55%, #3a0650 100%)"
      glowA="rgba(0,200,230,0.5)"
      glowB="rgba(160,64,255,0.5)"
    >
      <svg
        width={W}
        height={H}
        viewBox={`0 0 ${W} ${H}`}
        style={{ position: "absolute", inset: 0 }}
      >
        <defs>
          <radialGradient id="f03disc" cx="42%" cy="38%" r="75%">
            <stop offset="0%" stopColor="#5a1a9e" />
            <stop offset="70%" stopColor="#2a0a5e" />
            <stop offset="100%" stopColor="#18043e" />
          </radialGradient>
        </defs>
        <g
          transform={`translate(${W / 2} ${H / 2}) rotate(${sway}) scale(${scale}) translate(${-fx} ${-fy})`}
        >
          <circle cx={0} cy={0} r={1} fill="url(#f03disc)" />
          {APOLLONIAN.map((c, i) => (
            <circle
              key={i}
              cx={c.x}
              cy={c.y}
              r={1 / c.k}
              fill={hsl(186 + c.depth * 47 + hueShift, 88, 54 - (c.depth % 3) * 7)}
              stroke="rgba(18,2,46,0.55)"
              strokeWidth={0.007}
            />
          ))}
        </g>
      </svg>
    </BgStage>
  );
};

/* ------------------------------------------------------------------ */
/* F04 — Quadratic Koch island (Minkowski), nested filled layers      */
/* counter-swaying, plus two satellite islands filling the frame.     */
/* ------------------------------------------------------------------ */
const KOCH_PATH: string = (() => {
  const gen: [number, number][] = [
    [0, 0],
    [0.25, 0],
    [0.25, 0.25],
    [0.5, 0.25],
    [0.5, -0.25],
    [0.75, -0.25],
    [0.75, 0],
    [1, 0],
  ];
  let pts: [number, number][] = [
    [-1, -1],
    [1, -1],
    [1, 1],
    [-1, 1],
  ];
  for (let depth = 0; depth < 3; depth++) {
    const out: [number, number][] = [];
    for (let i = 0; i < pts.length; i++) {
      const [x1, y1] = pts[i];
      const [x2, y2] = pts[(i + 1) % pts.length];
      const dx = x2 - x1;
      const dy = y2 - y1;
      for (let g = 0; g < gen.length - 1; g++) {
        out.push([x1 + dx * gen[g][0] - dy * gen[g][1], y1 + dy * gen[g][0] + dx * gen[g][1]]);
      }
    }
    pts = out;
  }
  return (
    pts.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(3)},${y.toFixed(3)}`).join(" ") +
    " Z"
  );
})();
const KOCH_LAYERS = [
  { s: 1, hue: 318 },
  { s: 0.8, hue: 24 },
  { s: 0.62, hue: 174 },
  { s: 0.46, hue: 262 },
  { s: 0.32, hue: 140 },
  { s: 0.2, hue: 44 },
];
export const F04: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const driftX = 30 * Math.sin(TAU * p);
  const driftY = 20 * Math.cos(TAU * p);
  const hueShift = 40 * Math.sin(TAU * p);
  const island = (cx: number, cy: number, base: number, phase: number, key: string) => (
    <g key={key}>
      {KOCH_LAYERS.map((layer, i) => {
        const dir = i % 2 === 0 ? 1 : -1;
        const rot = dir * (8 + i * 2.5) * Math.sin(TAU * p + phase + i * 0.7);
        const pulse = 1 + 0.045 * Math.sin(TAU * 2 * p + phase + i * 0.9);
        return (
          <path
            key={i}
            d={KOCH_PATH}
            transform={`translate(${cx + driftX} ${cy + driftY}) rotate(${rot}) scale(${base * layer.s * pulse})`}
            fill={hsl(layer.hue + hueShift, 90, 50 + (i % 2) * 6, 0.94)}
            stroke="rgba(16,2,40,0.5)"
            strokeWidth={0.012}
          />
        );
      })}
    </g>
  );
  return (
    <BgStage
      p={p}
      bg="linear-gradient(145deg, #063b3a 0%, #1a0650 52%, #4a0530 100%)"
      glowA="rgba(244,44,164,0.45)"
      glowB="rgba(0,220,180,0.45)"
    >
      <svg
        width={W}
        height={H}
        viewBox={`0 0 ${W} ${H}`}
        style={{ position: "absolute", inset: 0 }}
      >
        {island(168, 360, 118, 2.1, "left")}
        {island(1112, 360, 118, 4.2, "right")}
        {island(W / 2, H / 2, 208, 0, "main")}
      </svg>
    </BgStage>
  );
};

/* ------------------------------------------------------------------ */
/* F05 — Sierpinski triangle, EXACT self-similar zoom: scale = 8^p   */
/* about the apex (8 = 2^3, hole colours cycle with period 3 in       */
/* depth, so frame 600 is pixel-identical to frame 0).                */
/* ------------------------------------------------------------------ */
const SIERP_HUES = [318, 38, 174];
function drawSierpinski(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  const scale = Math.pow(8, p);
  const apex: [number, number] = [W / 2, 26];
  const zoom = (pt: [number, number]): [number, number] => [
    apex[0] + (pt[0] - apex[0]) * scale,
    apex[1] + (pt[1] - apex[1]) * scale,
  ];
  const A = zoom([W / 2, 26]);
  const B = zoom([-190, 772]);
  const C = zoom([W + 190, 772]);
  const mid = (a: [number, number], b: [number, number]): [number, number] => [
    (a[0] + b[0]) / 2,
    (a[1] + b[1]) / 2,
  ];
  const recurse = (
    a: [number, number],
    b: [number, number],
    c: [number, number],
    depth: number,
  ) => {
    const minX = Math.min(a[0], b[0], c[0]);
    const maxX = Math.max(a[0], b[0], c[0]);
    const minY = Math.min(a[1], b[1], c[1]);
    const maxY = Math.max(a[1], b[1], c[1]);
    if (maxX < 0 || minX > W || maxY < 0 || minY > H) return;
    const width = maxX - minX;
    if (width < 10 || depth > 14) return;
    const ab = mid(a, b);
    const bc = mid(b, c);
    const ca = mid(c, a);
    ctx.fillStyle = hsl(SIERP_HUES[depth % 3], 92, depth % 3 === 1 ? 55 : 50, 0.94);
    ctx.beginPath();
    ctx.moveTo(ab[0], ab[1]);
    ctx.lineTo(bc[0], bc[1]);
    ctx.lineTo(ca[0], ca[1]);
    ctx.closePath();
    ctx.fill();
    recurse(a, ab, ca, depth + 1);
    recurse(ab, b, bc, depth + 1);
    recurse(ca, bc, c, depth + 1);
  };
  recurse(A, B, C, 1);
}
export const F05: React.FC = () => (
  <CanvasStage
    cw={W}
    ch={H}
    bg="linear-gradient(150deg, #04503e 0%, #0a2a6e 48%, #3a065e 100%)"
    glowA="rgba(24,224,140,0.55)"
    glowB="rgba(124,64,255,0.55)"
    draw={drawSierpinski}
  />
);

/* ------------------------------------------------------------------ */
/* F06 — Fractal spiral of recursive squares: 96 squares growing      */
/* along a logarithmic spiral, one full revolution per loop.          */
/* ------------------------------------------------------------------ */
const SPIRAL_SQUARES = Array.from({ length: 96 }, (_, i) => {
  const t = i / 95;
  const angle = i * 0.46;
  const radius = 16 + 565 * Math.pow(t, 1.35);
  return {
    cx: W / 2 + Math.cos(angle) * radius,
    cy: H / 2 + Math.sin(angle) * radius * 0.82,
    size: 13 + 195 * Math.pow(t, 1.6),
    rot: (angle * 180) / Math.PI + 45 * t,
    hue: 168 + t * 262,
    t,
  };
});
export const F06: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const spin = 360 * p;
  const breathe = 1 + 0.06 * Math.sin(TAU * 2 * p);
  const hueShift = 45 * Math.sin(TAU * p);
  return (
    <BgStage
      p={p}
      bg="linear-gradient(145deg, #12064e 0%, #063b4a 55%, #2a0650 100%)"
      glowA="rgba(0,200,230,0.5)"
      glowB="rgba(244,44,164,0.45)"
    >
      <svg
        width={W}
        height={H}
        viewBox={`0 0 ${W} ${H}`}
        style={{ position: "absolute", inset: 0 }}
      >
        <g transform={`translate(${W / 2} ${H / 2}) rotate(${spin}) scale(${breathe}) translate(${-W / 2} ${-H / 2})`}>
          {[...SPIRAL_SQUARES].reverse().map((s, i) => (
            <rect
              key={i}
              x={s.cx - s.size / 2}
              y={s.cy - s.size / 2}
              width={s.size}
              height={s.size}
              rx={s.size * 0.14}
              transform={`rotate(${s.rot} ${s.cx} ${s.cy})`}
              fill={hsl(s.hue + hueShift, 90, 46 + s.t * 14, 0.92)}
              stroke="rgba(14,2,40,0.45)"
              strokeWidth={2}
            />
          ))}
        </g>
      </svg>
    </BgStage>
  );
};

/* ------------------------------------------------------------------ */
/* F07 — Branching fractal coral trees, swaying with whole-cycle      */
/* sine per depth, violet trunk to orange tips, teal tip buds.        */
/* ------------------------------------------------------------------ */
type Branch = {
  len: number;
  ang: number;
  width: number;
  depth: number;
  phase: number;
  children: Branch[];
};
function buildTree(seed: number, maxDepth: number, len: number, width: number): Branch {
  const rand = mulberry32(seed);
  const build = (depth: number, l: number, w: number): Branch => {
    const node: Branch = {
      len: l,
      ang: 0,
      width: w,
      depth,
      phase: rand() * TAU,
      children: [],
    };
    if (depth < maxDepth) {
      const spread = 0.34 + rand() * 0.22;
      for (const dir of [-1, 1]) {
        const child = build(depth + 1, l * (0.72 + rand() * 0.1), Math.max(1.1, w * 0.68));
        child.ang = dir * spread * (0.75 + rand() * 0.5);
        node.children.push(child);
      }
    }
    return node;
  };
  return build(0, len, width);
}
const TREES = [
  { root: buildTree(7101, 11, 205, 27), x: 470, y: 738, lean: -0.05 },
  { root: buildTree(7202, 10, 162, 21), x: 905, y: 738, lean: 0.07 },
  { root: buildTree(7303, 9, 118, 15), x: 175, y: 738, lean: -0.1 },
];
const LEAF_DRIFT = (() => {
  const rand = mulberry32(7404);
  return Array.from({ length: 64 }, () => ({
    x: rand() * W,
    seed: rand(),
    speed: 1 + Math.floor(rand() * 2),
    r: 2.5 + rand() * 4,
    hue: 140 + rand() * 190,
    sway: 18 + rand() * 34,
  }));
})();
function drawTrees(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  ctx.lineCap = "round";
  const walk = (node: Branch, x: number, y: number, angle: number) => {
    const sway = 0.05 * Math.sin(TAU * p + node.depth * 0.55 + node.phase) * (node.depth / 11 + 0.15);
    const a = angle + sway;
    const ex = x + Math.cos(a) * node.len;
    const ey = y + Math.sin(a) * node.len;
    ctx.strokeStyle = hsl(268 + node.depth * 11, 90, 34 + node.depth * 3.1);
    ctx.lineWidth = node.width;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(ex, ey);
    ctx.stroke();
    if (node.children.length === 0) {
      const pulse = 1 + 0.3 * Math.sin(TAU * 2 * p + node.phase);
      ctx.fillStyle = hsl(158 + (node.phase / TAU) * 60, 95, 58, 0.95);
      ctx.beginPath();
      ctx.arc(ex, ey, 4.6 * pulse, 0, TAU);
      ctx.fill();
    }
    for (const child of node.children) walk(child, ex, ey, a + child.ang);
  };
  for (const tree of TREES) walk(tree.root, tree.x, tree.y, -Math.PI / 2 + tree.lean);
  for (const leaf of LEAF_DRIFT) {
    const fall = fract(leaf.seed + leaf.speed * p);
    const y = -20 + fall * (H + 40);
    const x = leaf.x + Math.sin(TAU * 2 * p + leaf.seed * TAU) * leaf.sway;
    ctx.fillStyle = hsl(leaf.hue, 92, 60, 0.55 * Math.sin(Math.PI * fall));
    ctx.beginPath();
    ctx.arc(x, y, leaf.r, 0, TAU);
    ctx.fill();
  }
}
export const F07: React.FC = () => (
  <CanvasStage
    cw={W}
    ch={H}
    bg="linear-gradient(180deg, #2a065e 0%, #6e0a4e 46%, #04503e 100%)"
    glowA="rgba(255,120,40,0.5)"
    glowB="rgba(0,220,180,0.45)"
    draw={drawTrees}
  />
);
