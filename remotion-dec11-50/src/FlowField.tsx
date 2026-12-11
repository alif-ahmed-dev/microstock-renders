import React, { useEffect, useRef } from "react";
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  useCurrentFrame,
  useVideoConfig,
  useCurrentScale,
} from "remotion";
import { GRAIN, TAU, W, H, field, hsl, mulberry32 } from "./shared";

/**
 * Flow-field colour-stream niche, 7 variants (FL01..FL07). 1280x720,
 * 60fps, 600 frames. Motion is a pure function of p = frame /
 * durationInFrames with WHOLE cycles only; particle phase is
 * fract(seed + k*p) with integer k, so every stream wraps exactly and
 * frame 0 matches frame 600 — seamless loop.
 * Adobe's flooded flow look (blue bokeh dust, gold glitter, blue cyber
 * dot-waves, pink/blue streams on near-black) is avoided: these are
 * thick saturated ribbons/streaks on rich moving colour backgrounds,
 * each with a different flow topology. Streak rotation always derives
 * from velocity via Math.atan2(dy, dx).
 */

const fract = (x: number) => x - Math.floor(x);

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
        left: 60 + Math.cos(TAU * p) * 170,
        top: -160 + Math.sin(TAU * p) * 100,
        width: 660,
        height: 540,
        borderRadius: "50%",
        background: `radial-gradient(circle, ${glowA} 0%, rgba(0,0,0,0) 68%)`,
        filter: "blur(34px)",
      }}
    />
    <div
      style={{
        position: "absolute",
        left: 620 - Math.cos(TAU * p) * 170,
        top: 340 - Math.sin(TAU * p) * 100,
        width: 700,
        height: 540,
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

/** Full-res vector canvas; draws in useEffect([frame]) with delayRender. */
const FlowStage: React.FC<{
  bg: string;
  glowA: string;
  glowB: string;
  draw: (ctx: CanvasRenderingContext2D, p: number) => void;
}> = ({ bg, glowA, glowB, draw }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const ref = useRef<HTMLCanvasElement | null>(null);
  const drawRef = useRef(draw);
  drawRef.current = draw;
  const scale = useCurrentScale();
  useEffect(() => {
    const handle = delayRender();
    const canvas = ref.current;
    const ctx = canvas ? canvas.getContext("2d") : null;
    if (ctx) {
      ctx.setTransform(scale, 0, 0, scale, 0, 0);
      drawRef.current(ctx, frame / durationInFrames);
    }
    continueRender(handle);
  }, [frame, durationInFrames, scale]);
  return (
    <BgStage p={p} bg={bg} glowA={glowA} glowB={glowB}>
      <canvas
        ref={ref}
        width={W * scale}
        height={H * scale}
        style={{ position: "absolute", inset: 0, width: W, height: H }}
      />
    </BgStage>
  );
};

type Pt = { x: number; y: number };

/** A streak capsule whose rotation comes from velocity via atan2. */
function drawStreak(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  dx: number,
  dy: number,
  len: number,
  width: number,
  style: string,
) {
  const angle = Math.atan2(dy, dx);
  const hx = (Math.cos(angle) * len) / 2;
  const hy = (Math.sin(angle) * len) / 2;
  ctx.strokeStyle = style;
  ctx.lineWidth = width;
  ctx.beginPath();
  ctx.moveTo(x - hx, y - hy);
  ctx.lineTo(x + hx, y + hy);
  ctx.stroke();
}

/** Integrate a streamline through an angle field. */
function trace(
  start: Pt,
  angleFn: (x: number, y: number) => number,
  steps: number,
  ds: number,
): Pt[] {
  const pts: Pt[] = [{ ...start }];
  let { x, y } = start;
  for (let i = 0; i < steps; i++) {
    const a = angleFn(x, y);
    x += Math.cos(a) * ds;
    y += Math.sin(a) * ds;
    pts.push({ x, y });
  }
  return pts;
}

type Stream = {
  pts: Pt[];
  hue: number;
  width: number;
  seed: number;
  speed: number; // integer cycles per loop, may be negative
};

/** Draw ribbons plus bright pulses travelling along them. */
function drawStreams(ctx: CanvasRenderingContext2D, p: number, streams: Stream[]) {
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  for (const s of streams) {
    ctx.strokeStyle = hsl(s.hue, 90, 52, 0.62);
    ctx.lineWidth = s.width;
    ctx.beginPath();
    s.pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt.x, pt.y) : ctx.lineTo(pt.x, pt.y)));
    ctx.stroke();
  }
  for (const s of streams) {
    for (let j = 0; j < 3; j++) {
      const phase = fract(s.seed + j / 3 + s.speed * p);
      const fIdx = phase * (s.pts.length - 1);
      const i = Math.min(s.pts.length - 2, Math.floor(fIdx));
      const f = fIdx - i;
      const x = s.pts[i].x + (s.pts[i + 1].x - s.pts[i].x) * f;
      const y = s.pts[i].y + (s.pts[i + 1].y - s.pts[i].y) * f;
      const dx = s.pts[i + 1].x - s.pts[i].x;
      const dy = s.pts[i + 1].y - s.pts[i].y;
      const fade = Math.pow(Math.sin(Math.PI * phase), 0.6);
      drawStreak(ctx, x, y, dx, dy, 58, s.width * 0.66, hsl(s.hue + 24, 96, 68, 0.95 * fade));
    }
  }
}

/* ------------------------------------------------------------------ */
/* FL01 — Horizontal river delta: thick ribbons flowing left to       */
/* right through a morphing noise field, teal to magenta across.      */
/* ------------------------------------------------------------------ */
function drawRiver(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  const morph = 0.9 * Math.sin(TAU * p);
  const streams: Stream[] = [];
  const N = 38;
  for (let i = 0; i < N; i++) {
    const y0 = 14 + i * ((H - 28) / (N - 1));
    streams.push({
      pts: trace(
        { x: -60, y: y0 },
        (x, y) => field(x * 0.0015, y * 0.0021, 3 + morph) * 0.82,
        78,
        19,
      ),
      hue: 168 + (i / (N - 1)) * 192,
      width: 12.5,
      seed: fract(i * 0.618),
      speed: 2,
    });
  }
  drawStreams(ctx, p, streams);
}
export const FL01: React.FC = () => (
  <FlowStage
    bg="linear-gradient(140deg, #06304e 0%, #1a0650 52%, #4a0530 100%)"
    glowA="rgba(0,210,200,0.5)"
    glowB="rgba(244,44,164,0.45)"
    draw={drawRiver}
  />
);

/* ------------------------------------------------------------------ */
/* FL02 — Twin counter-rotating vortices: streaks orbit two centres   */
/* in opposite directions on elliptical paths, magenta vs teal.       */
/* ------------------------------------------------------------------ */
const VORTEX_PARTICLES = (() => {
  const rand = mulberry32(2101);
  return Array.from({ length: 300 }, () => {
    const radius = 36 + 305 * Math.pow(rand(), 0.8);
    return {
      side: rand() < 0.5 ? 0 : 1,
      radius,
      phase: rand(),
      cycles: radius < 155 ? 2 : 1,
      width: 5 + rand() * 6.5,
      len: 36 + rand() * 48,
    };
  });
})();
const VORTEX_CENTRES: Pt[] = [
  { x: 415, y: 360 },
  { x: 865, y: 360 },
];
function vortexPos(
  part: (typeof VORTEX_PARTICLES)[number],
  p: number,
): Pt {
  const dir = part.side === 0 ? 1 : -1;
  const angle = TAU * (part.phase + dir * part.cycles * p);
  const r = part.radius * (1 + 0.05 * Math.sin(TAU * p + part.phase * TAU));
  const c = VORTEX_CENTRES[part.side];
  return { x: c.x + Math.cos(angle) * r, y: c.y + Math.sin(angle) * r * 0.72 };
}
function drawVortices(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  ctx.lineCap = "round";
  VORTEX_CENTRES.forEach((c, side) => {
    for (const r of [72, 132, 196, 264, 336]) {
      ctx.strokeStyle = hsl(side === 0 ? 322 - r * 0.22 : 168 + r * 0.12, 90, 50, 0.34);
      ctx.lineWidth = 8;
      ctx.beginPath();
      ctx.ellipse(c.x, c.y, r, r * 0.72, 0, 0, TAU);
      ctx.stroke();
    }
  });
  for (const part of VORTEX_PARTICLES) {
    const pos = vortexPos(part, p);
    const ahead = vortexPos(part, p + 0.002);
    const behind = vortexPos(part, p - 0.002);
    const hue =
      part.side === 0
        ? 322 - (part.radius / 341) * 78
        : 168 + (part.radius / 341) * 52;
    drawStreak(
      ctx,
      pos.x,
      pos.y,
      ahead.x - behind.x,
      ahead.y - behind.y,
      part.len,
      part.width,
      hsl(hue, 94, 60, 0.92),
    );
  }
}
export const FL02: React.FC = () => (
  <FlowStage
    bg="linear-gradient(145deg, #2a0650 0%, #063b4a 55%, #3a0a2e 100%)"
    glowA="rgba(244,44,164,0.5)"
    glowB="rgba(0,220,180,0.5)"
    draw={drawVortices}
  />
);

/* ------------------------------------------------------------------ */
/* FL03 — Vertical falls: wavy columns streaming top to bottom,       */
/* violet through magenta to amber across the frame.                  */
/* ------------------------------------------------------------------ */
function drawFalls(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  const morph = 0.9 * Math.sin(TAU * p + 1.3);
  const streams: Stream[] = [];
  const N = 46;
  for (let i = 0; i < N; i++) {
    const x0 = 14 + i * ((W - 28) / (N - 1));
    streams.push({
      pts: trace(
        { x: x0, y: -60 },
        (x, y) => Math.PI / 2 + field(x * 0.0021, y * 0.0015, 11 + morph) * 0.66,
        48,
        19,
      ),
      hue: 264 - (i / (N - 1)) * 232,
      width: 15,
      seed: fract(i * 0.618),
      speed: 2,
    });
  }
  drawStreams(ctx, p, streams);
}
export const FL03: React.FC = () => (
  <FlowStage
    bg="linear-gradient(180deg, #1a0650 0%, #4a0530 52%, #4a2405 100%)"
    glowA="rgba(140,64,255,0.5)"
    glowB="rgba(255,150,20,0.45)"
    draw={drawFalls}
  />
);

/* ------------------------------------------------------------------ */
/* FL04 — Radial fountain: streams fan out of a low-left source with  */
/* a curl bias, pulses racing outward along each spoke.               */
/* ------------------------------------------------------------------ */
function drawFountain(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  const source: Pt = { x: 250, y: 592 };
  const morph = 0.8 * Math.sin(TAU * p + 2.6);
  const streams: Stream[] = [];
  const N = 44;
  for (let i = 0; i < N; i++) {
    const a0 = -2.92 + (i / (N - 1)) * 3.42;
    streams.push({
      pts: trace(
        { x: source.x + Math.cos(a0) * 38, y: source.y + Math.sin(a0) * 38 },
        (x, y) =>
          Math.atan2(y - source.y, x - source.x) +
          0.18 +
          field(x * 0.0018, y * 0.0018, 7 + morph) * 0.5,
        66,
        19,
      ),
      hue: 150 + (i / (N - 1)) * 205,
      width: 11.5,
      seed: fract(i * 0.618),
      speed: 2,
    });
  }
  drawStreams(ctx, p, streams);
  const pulse = 1 + 0.16 * Math.sin(TAU * 2 * p);
  ctx.fillStyle = hsl(44, 100, 62, 0.95);
  ctx.beginPath();
  ctx.arc(source.x, source.y, 26 * pulse, 0, TAU);
  ctx.fill();
  ctx.fillStyle = hsl(24, 100, 55, 0.9);
  ctx.beginPath();
  ctx.arc(source.x, source.y, 15 * pulse, 0, TAU);
  ctx.fill();
}
export const FL04: React.FC = () => (
  <FlowStage
    bg="linear-gradient(150deg, #063b3a 0%, #12064e 55%, #3a0650 100%)"
    glowA="rgba(24,224,140,0.5)"
    glowB="rgba(255,150,20,0.45)"
    draw={drawFountain}
  />
);

/* ------------------------------------------------------------------ */
/* FL05 — Twin sink spirals: logarithmic spiral arms wind inward to   */
/* two drains, pulses spiralling in and fading at the centre.         */
/* ------------------------------------------------------------------ */
type Sink = { c: Pt; arms: number; rMax: number; wind: number; hueBase: number };
const SINKS: Sink[] = [
  { c: { x: 830, y: 325 }, arms: 30, rMax: 625, wind: 1.6, hueBase: 186 },
  { c: { x: 295, y: 478 }, arms: 18, rMax: 345, wind: -1.9, hueBase: 318 },
];
function sinkPos(sink: Sink, armAngle: number, s: number): Pt {
  const r = sink.rMax * Math.pow(1 - s, 1.15) + 16;
  const a = armAngle + s * TAU * sink.wind;
  return { x: sink.c.x + Math.cos(a) * r, y: sink.c.y + Math.sin(a) * r * 0.8 };
}
function drawSinks(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  for (const sink of SINKS) {
    for (let arm = 0; arm < sink.arms; arm++) {
      const armAngle = (arm / sink.arms) * TAU;
      const hue = sink.hueBase + (arm / sink.arms) * 120;
      ctx.strokeStyle = hsl(hue, 90, 50, 0.5);
      ctx.lineWidth = 9;
      ctx.beginPath();
      for (let i = 0; i <= 56; i++) {
        const pt = sinkPos(sink, armAngle, i / 56);
        if (i === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      }
      ctx.stroke();
      for (let j = 0; j < 4; j++) {
        const s = fract(fract(arm * 0.618) + j / 4 + p);
        const pos = sinkPos(sink, armAngle, s);
        const ahead = sinkPos(sink, armAngle, Math.min(1, s + 0.01));
        const behind = sinkPos(sink, armAngle, Math.max(0, s - 0.01));
        const fade = Math.pow(Math.sin(Math.PI * s), 0.6);
        drawStreak(
          ctx,
          pos.x,
          pos.y,
          ahead.x - behind.x,
          ahead.y - behind.y,
          50,
          6.5,
          hsl(hue + 26, 96, 68, 0.95 * fade),
        );
      }
    }
    const pulse = 1 + 0.18 * Math.sin(TAU * 2 * p);
    ctx.fillStyle = hsl(sink.hueBase + 60, 96, 60, 0.95);
    ctx.beginPath();
    ctx.arc(sink.c.x, sink.c.y, 17 * pulse, 0, TAU);
    ctx.fill();
  }
}
export const FL05: React.FC = () => (
  <FlowStage
    bg="linear-gradient(145deg, #06304e 0%, #2a0650 55%, #4a0530 100%)"
    glowA="rgba(0,200,230,0.5)"
    glowB="rgba(244,44,164,0.5)"
    draw={drawSinks}
  />
);

/* ------------------------------------------------------------------ */
/* FL06 — Cross-current lattice: two diagonal stream families weave   */
/* through each other, teal falling one way, magenta the other.       */
/* ------------------------------------------------------------------ */
function drawCrossCurrent(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  const morph = 0.8 * Math.sin(TAU * p + 0.7);
  const streams: Stream[] = [];
  const N = 26;
  for (let i = 0; i < N; i++) {
    const y0 = -260 + i * 48;
    streams.push({
      pts: trace(
        { x: -70, y: y0 },
        (x, y) => -0.62 + field(x * 0.0016, y * 0.0016, 21 + morph) * 0.42,
        82,
        19,
      ),
      hue: 162 + (i / (N - 1)) * 70,
      width: 11.5,
      seed: fract(i * 0.618),
      speed: 2,
    });
    streams.push({
      pts: trace(
        { x: -70, y: H + 260 - i * 48 },
        (x, y) => 0.62 + field(x * 0.0016, y * 0.0016, 31 - morph) * 0.42,
        82,
        19,
      ),
      hue: 356 - (i / (N - 1)) * 74,
      width: 11.5,
      seed: fract(i * 0.381 + 0.5),
      speed: -2,
    });
  }
  drawStreams(ctx, p, streams);
}
export const FL06: React.FC = () => (
  <FlowStage
    bg="linear-gradient(150deg, #063b3a 0%, #1a0650 55%, #4a0a1e 100%)"
    glowA="rgba(24,224,140,0.48)"
    glowB="rgba(255,64,90,0.48)"
    draw={drawCrossCurrent}
  />
);

/* ------------------------------------------------------------------ */
/* FL07 — Contour loops: closed topographic rings around three        */
/* centres, pulses travelling around each ring, rings breathing.      */
/* ------------------------------------------------------------------ */
const CONTOUR_CENTRES = [
  { c: { x: 355, y: 325 }, hueBase: 168, dir: 1, seed: 41 },
  { c: { x: 925, y: 295 }, hueBase: 262, dir: -1, seed: 53 },
  { c: { x: 645, y: 565 }, hueBase: 322, dir: 1, seed: 67 },
];
function drawContours(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  for (const centre of CONTOUR_CENTRES) {
    for (let ring = 0; ring < 11; ring++) {
      const R = 38 + ring * 35;
      const hue = centre.hueBase + ring * 9;
      const breathe = 1 + 0.035 * Math.sin(TAU * p + ring * 0.6);
      const pts: Pt[] = [];
      const SEG = 56;
      for (let i = 0; i < SEG; i++) {
        const theta = (i / SEG) * TAU;
        const wobble =
          1 +
          0.15 *
            field(
              Math.cos(theta) * 1.4 + centre.c.x * 0.001,
              Math.sin(theta) * 1.4 + centre.c.y * 0.001,
              centre.seed,
            );
        const r = R * wobble * breathe;
        pts.push({
          x: centre.c.x + Math.cos(theta) * r,
          y: centre.c.y + Math.sin(theta) * r * 0.8,
        });
      }
      ctx.strokeStyle = hsl(hue, 90, 52, 0.72);
      ctx.lineWidth = 9.5;
      ctx.beginPath();
      pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt.x, pt.y) : ctx.lineTo(pt.x, pt.y)));
      ctx.closePath();
      ctx.stroke();
      for (let j = 0; j < 2; j++) {
        const phase = fract(fract(ring * 0.618 + centre.seed * 0.01) + j / 2 + centre.dir * (ring % 2 === 0 ? 1 : 2) * p);
        const fIdx = phase * SEG;
        const i = Math.floor(fIdx) % SEG;
        const next = pts[(i + 1) % SEG];
        const prev = pts[(i - 1 + SEG) % SEG];
        drawStreak(
          ctx,
          pts[i].x,
          pts[i].y,
          centre.dir * (next.x - prev.x),
          centre.dir * (next.y - prev.y),
          52,
          6.5,
          hsl(hue + 26, 96, 68, 0.95),
        );
      }
    }
    ctx.fillStyle = hsl(centre.hueBase + 40, 96, 60, 0.95);
    ctx.beginPath();
    ctx.arc(centre.c.x, centre.c.y, 13 + 2.5 * Math.sin(TAU * 2 * p), 0, TAU);
    ctx.fill();
  }
}
export const FL07: React.FC = () => (
  <FlowStage
    bg="linear-gradient(145deg, #12064e 0%, #06304e 52%, #3a0650 100%)"
    glowA="rgba(0,220,180,0.48)"
    glowB="rgba(160,64,255,0.5)"
    draw={drawContours}
  />
);
