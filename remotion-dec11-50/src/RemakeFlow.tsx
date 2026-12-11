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
 * REMAKE previews FL01V2 / FL02V2 / FL06V2 (1280x720, 60fps, 600 frames).
 * These replace the three weak flow-field previews (FL01 one ribbon band
 * with an empty dark bottom half, FL02 two small faint dashed ellipses
 * floating in emptiness, FL06 a partial diagonal lattice with empty dark
 * corners). Originals in FlowField.tsx are untouched.
 *
 * Every remake is dense, full-frame and layered like the strong siblings
 * FL03/FL04/FL05/FL07: thick saturated streamlines/ribbons + bright
 * pulses over a rich moving gradient-blob background, no empty region.
 * Motion is a pure function of p = frame / durationInFrames with WHOLE
 * cycles only (sin/cos of TAU*k*p, integer k; pulse phase
 * fract(seed + k*p) with end-fade where a wrap would be visible), so
 * frame 0 matches frame 600 exactly — seamless loop. Streak rotation
 * always derives from velocity via Math.atan2(dy, dx). No text, no
 * six-point/hexagram stars. Tight glow only (layered strokes, no
 * shadowBlur).
 */

const fract = (x: number) => x - Math.floor(x);

type Pt = { x: number; y: number };

/* ------------------------------------------------------------------ */
/* Stage: rich moving gradient-blob background (three blobs on whole- */
/* cycle orbits) + full-res canvas + grain.                           */
/* ------------------------------------------------------------------ */
const RemakeStage: React.FC<{
  bg: string;
  glowA: string;
  glowB: string;
  glowC: string;
  draw: (ctx: CanvasRenderingContext2D, p: number) => void;
}> = ({ bg, glowA, glowB, glowC, draw }) => {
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
  const blob = (
    left: number,
    top: number,
    size: number,
    colour: string,
  ): React.CSSProperties => ({
    position: "absolute",
    left,
    top,
    width: size,
    height: size * 0.82,
    borderRadius: "50%",
    background: `radial-gradient(circle, ${colour} 0%, rgba(0,0,0,0) 68%)`,
    filter: "blur(34px)",
  });
  return (
    <AbsoluteFill style={{ background: bg, overflow: "hidden" }}>
      <div
        style={blob(
          -140 + Math.cos(TAU * p) * 210,
          -220 + Math.sin(TAU * p) * 130,
          780,
          glowA,
        )}
      />
      <div
        style={blob(
          640 - Math.cos(TAU * p) * 210,
          300 - Math.sin(TAU * p) * 130,
          820,
          glowB,
        )}
      />
      <div
        style={blob(
          330 + Math.sin(TAU * 2 * p) * 260,
          130 + Math.cos(TAU * 2 * p) * 150,
          620,
          glowC,
        )}
      />
      <canvas
        ref={ref}
        width={W * scale}
        height={H * scale}
        style={{ position: "absolute", inset: 0, width: W, height: H }}
      />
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
};

/* ------------------------------------------------------------------ */
/* Shared drawing helpers                                             */
/* ------------------------------------------------------------------ */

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

function strokePts(
  ctx: CanvasRenderingContext2D,
  pts: Pt[],
  width: number,
  style: string,
  close = false,
) {
  ctx.strokeStyle = style;
  ctx.lineWidth = width;
  ctx.beginPath();
  pts.forEach((pt, i) =>
    i === 0 ? ctx.moveTo(pt.x, pt.y) : ctx.lineTo(pt.x, pt.y),
  );
  if (close) ctx.closePath();
  ctx.stroke();
}

/**
 * Bright pulses travelling along a polyline. Phase is fract(seed + k*p)
 * with integer k (may be negative for reverse flow); end-fade hides the
 * wrap. Streak direction comes from the local segment via atan2.
 */
function pulsesAlong(
  ctx: CanvasRenderingContext2D,
  pts: Pt[],
  p: number,
  seed: number,
  speed: number,
  count: number,
  len: number,
  width: number,
  hue: number,
) {
  for (let j = 0; j < count; j++) {
    const phase = fract(seed + j / count + speed * p);
    const fIdx = phase * (pts.length - 1);
    const i = Math.min(pts.length - 2, Math.max(0, Math.floor(fIdx)));
    const f = fIdx - i;
    const x = pts[i].x + (pts[i + 1].x - pts[i].x) * f;
    const y = pts[i].y + (pts[i + 1].y - pts[i].y) * f;
    const dx = (pts[i + 1].x - pts[i].x) * Math.sign(speed || 1);
    const dy = (pts[i + 1].y - pts[i].y) * Math.sign(speed || 1);
    const fade = Math.pow(Math.sin(Math.PI * phase), 0.55);
    // Tight glow: wide soft pass under a bright core.
    drawStreak(ctx, x, y, dx, dy, len, width * 2.1, hsl(hue, 96, 62, 0.28 * fade));
    drawStreak(ctx, x, y, dx, dy, len, width, hsl(hue + 18, 98, 76, 0.96 * fade));
  }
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

/** Piecewise hue ramp through stops (hue may exceed 360 to wrap coral). */
function hueRamp(t: number, stops: number[]): number {
  const clamped = Math.min(1, Math.max(0, t));
  const seg = clamped * (stops.length - 1);
  const i = Math.min(stops.length - 2, Math.floor(seg));
  return stops[i] + (stops[i + 1] - stops[i]) * (seg - i);
}

/* ================================================================== */
/* FL01V2 — Braided river delta, FULL FRAME.                          */
/* Three layered families top-to-bottom: (1) thick filled ribbon      */
/* bands (filled polygons between paired offset centrelines) weaving  */
/* horizontally at seven heights, (2) 72 dense thin streamlines      */
/* through a morphing noise field covering the full height, (3)      */
/* bright pulses travelling along both. Teal -> violet -> magenta ->  */
/* coral by height. Fixes FL01's single top band + empty bottom half: */
/* every row of the frame carries ribbons, streamlines and pulses.    */
/* ================================================================== */
function drawBraidedDelta(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  const morph = 0.9 * Math.sin(TAU * p);
  const heightHue = (t: number) => hueRamp(t, [174, 232, 268, 322, 376]);

  /* Family 2 (drawn first, underneath): dense thin streamlines seeded
     every ~10px over the FULL height, gentle angle so they wave and
     braid without ever converging into one band or vacating a region. */
  const thin: { pts: Pt[]; hue: number; seed: number }[] = [];
  const N_THIN = 72;
  for (let i = 0; i < N_THIN; i++) {
    const t = i / (N_THIN - 1);
    const y0 = -24 + t * (H + 48);
    thin.push({
      pts: trace(
        { x: -90, y: y0 },
        (x, y) => field(x * 0.0013, y * 0.0024, 3 + morph) * 0.36,
        94,
        16,
      ),
      hue: heightHue(t),
      seed: fract(i * 0.618),
    });
  }
  for (const s of thin) {
    strokePts(ctx, s.pts, 6, hsl(s.hue, 92, 52, 0.5));
  }

  /* Family 1: thick filled ribbon bands at seven heights. Each band is
     a filled polygon between paired lines offset along the centreline
     normal; width breathes along its length, waves travel rightward
     (whole cycles), neighbouring bands overlap and weave. */
  const ribbonCentres: { pts: Pt[]; hue: number; seed: number }[] = [];
  const N_BANDS = 7;
  for (let b = 0; b < N_BANDS; b++) {
    const t = b / (N_BANDS - 1);
    const cy = 52 + t * (H - 104);
    const hue = heightHue(t);
    const phase = b * 1.37;
    const amp = 40 + (b % 2) * 14;
    const centre: Pt[] = [];
    for (let x = -90; x <= W + 90; x += 18) {
      const u = x / W;
      const y =
        cy +
        amp * Math.sin(TAU * (u - p) + phase) +
        17 * Math.sin(TAU * (2 * u + 2 * p) + phase * 2.1);
      centre.push({ x, y });
    }
    const upper: Pt[] = [];
    const lower: Pt[] = [];
    centre.forEach((pt, i) => {
      const prev = centre[Math.max(0, i - 1)];
      const next = centre[Math.min(centre.length - 1, i + 1)];
      const dx = next.x - prev.x;
      const dy = next.y - prev.y;
      const len = Math.hypot(dx, dy) || 1;
      const nx = -dy / len;
      const ny = dx / len;
      const half =
        30 + 13 * Math.sin(TAU * (pt.x / W + 2 * p) + phase * 1.7);
      upper.push({ x: pt.x + nx * half, y: pt.y + ny * half });
      lower.push({ x: pt.x - nx * half, y: pt.y - ny * half });
    });
    const grad = ctx.createLinearGradient(-90, 0, W + 90, 0);
    grad.addColorStop(0, hsl(hue - 26, 94, 46, 0.86));
    grad.addColorStop(0.5, hsl(hue, 96, 54, 0.9));
    grad.addColorStop(1, hsl(hue + 32, 96, 58, 0.86));
    ctx.fillStyle = grad;
    ctx.beginPath();
    upper.forEach((pt, i) =>
      i === 0 ? ctx.moveTo(pt.x, pt.y) : ctx.lineTo(pt.x, pt.y),
    );
    for (let i = lower.length - 1; i >= 0; i--) {
      ctx.lineTo(lower[i].x, lower[i].y);
    }
    ctx.closePath();
    ctx.fill();
    // Bright woven edges + a luminous centre thread.
    strokePts(ctx, upper, 3.5, hsl(hue + 34, 98, 72, 0.75));
    strokePts(ctx, lower, 3.5, hsl(hue - 30, 96, 66, 0.65));
    strokePts(ctx, centre, 5, hsl(hue + 22, 98, 70, 0.55));
    ribbonCentres.push({ pts: centre, hue, seed: fract(b * 0.381 + 0.13) });
  }

  /* Sparse bright overlay streamlines above the ribbons for depth. */
  thin.forEach((s, i) => {
    if (i % 3 === 0) strokePts(ctx, s.pts, 3.2, hsl(s.hue + 26, 96, 68, 0.72));
  });

  /* Family 3: pulses — large on ribbon centrelines, smaller on the
     thin streamlines, all flowing left to right. */
  for (const r of ribbonCentres) {
    pulsesAlong(ctx, r.pts, p, r.seed, 2, 4, 76, 7, r.hue + 20);
  }
  thin.forEach((s, i) => {
    if (i % 2 === 0) pulsesAlong(ctx, s.pts, p, s.seed, 2, 2, 46, 4.4, s.hue + 16);
  });
}
export const FL01V2: React.FC = () => (
  <RemakeStage
    bg="linear-gradient(160deg, #073b5e 0%, #2a0a63 38%, #5e0a4a 72%, #6e1a12 100%)"
    glowA="rgba(0,216,205,0.55)"
    glowB="rgba(244,44,164,0.52)"
    glowC="rgba(255,110,64,0.42)"
    draw={drawBraidedDelta}
  />
);

/* ================================================================== */
/* FL02V2 — Twin vortices, FRAME-FILLING.                             */
/* Two LARGE overlapping counter-rotating vortices: 16 thick tapered  */
/* spiral blades + 16 secondary blades each, outer radius 565px so    */
/* arms reach and pass every frame edge and corner; solid orbit rings */
/* out to the corners; 220 thick orbiting streaks; lemniscate         */
/* currents connecting the pair through the waist; bright pulsing     */
/* cores with rotating swirl arcs. Magenta/orange vs teal/emerald.    */
/* Fixes FL02's two small faint dashed ellipses in emptiness —        */
/* nothing here is small, faint or floating. The whole blade pattern  */
/* rotates one full revolution per loop (direction per vortex).       */
/* ================================================================== */
type Vortex = {
  c: Pt;
  dir: 1 | -1;
  hueInner: number;
  hueOuter: number;
};
const VORTICES: Vortex[] = [
  { c: { x: 360, y: 360 }, dir: 1, hueInner: 322, hueOuter: 388 }, // magenta -> orange
  { c: { x: 920, y: 360 }, dir: -1, hueInner: 186, hueOuter: 142 }, // azure-teal -> emerald
];
const VORTEX_R = 565;
const VORTEX_SQUASH = 0.84;

/** Point on a spiral blade: s in [0,1] core -> rim, pattern rotating. */
function bladePos(v: Vortex, baseAngle: number, s: number, p: number): Pt {
  const r = 26 + (VORTEX_R - 26) * Math.pow(s, 0.92);
  const theta = baseAngle + v.dir * TAU * p + v.dir * 1.9 * s;
  return {
    x: v.c.x + Math.cos(theta) * r,
    y: v.c.y + Math.sin(theta) * r * VORTEX_SQUASH,
  };
}

/** Thick orbiting streak particles (deterministic, frame-filling). */
const ORBIT_STREAKS = (() => {
  const rand = mulberry32(90210);
  return Array.from({ length: 220 }, () => {
    const radius = 48 + 497 * Math.pow(rand(), 0.75);
    return {
      side: rand() < 0.5 ? 0 : 1,
      radius,
      phase: rand(),
      cycles: radius < 210 ? 2 : 1,
      width: 6 + rand() * 5.5,
      len: 52 + rand() * 48,
    };
  });
})();

function drawTwinVortices(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  /* Background orbit rings: solid (never dashed/faint), radii out to
     560px so the outer ring passes through the frame corners. */
  for (const v of VORTICES) {
    for (let ring = 0; ring < 11; ring++) {
      const r = 70 + ring * 49;
      const hue = v.hueInner + (v.hueOuter - v.hueInner) * (r / VORTEX_R);
      ctx.strokeStyle = hsl(hue, 92, 54, 0.34);
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.ellipse(v.c.x, v.c.y, r, r * VORTEX_SQUASH, 0, 0, TAU);
      ctx.stroke();
    }
  }

  /* Spiral blades: filled tapered polygons (thick at core, slim at
     rim) with a radial colour gradient, plus a bright centre thread.
     Secondary blades sit half a step between the mains. */
  for (const v of VORTICES) {
    const bladeSets = [
      { count: 16, offset: 0, halfWidth: 21, alpha: 0.8, sMax: 1 },
      { count: 16, offset: 0.5, halfWidth: 11, alpha: 0.52, sMax: 0.92 },
    ];
    for (const set of bladeSets) {
      for (let arm = 0; arm < set.count; arm++) {
        const base = ((arm + set.offset) / set.count) * TAU;
        const centre: Pt[] = [];
        const SEG = 30;
        for (let i = 0; i <= SEG; i++) {
          centre.push(bladePos(v, base, (i / SEG) * set.sMax, p));
        }
        const left: Pt[] = [];
        const right: Pt[] = [];
        centre.forEach((pt, i) => {
          const prev = centre[Math.max(0, i - 1)];
          const next = centre[Math.min(centre.length - 1, i + 1)];
          const dx = next.x - prev.x;
          const dy = next.y - prev.y;
          const len = Math.hypot(dx, dy) || 1;
          const half = set.halfWidth * (1 - 0.72 * (i / SEG)) + 2.5;
          left.push({ x: pt.x + (-dy / len) * half, y: pt.y + (dx / len) * half });
          right.push({ x: pt.x - (-dy / len) * half, y: pt.y - (dx / len) * half });
        });
        const grad = ctx.createLinearGradient(
          v.c.x,
          v.c.y,
          centre[centre.length - 1].x,
          centre[centre.length - 1].y,
        );
        grad.addColorStop(0, hsl(v.hueInner, 96, 56, set.alpha));
        grad.addColorStop(1, hsl(v.hueOuter, 96, 54, set.alpha * 0.92));
        ctx.fillStyle = grad;
        ctx.beginPath();
        left.forEach((pt, i) =>
          i === 0 ? ctx.moveTo(pt.x, pt.y) : ctx.lineTo(pt.x, pt.y),
        );
        for (let i = right.length - 1; i >= 0; i--) {
          ctx.lineTo(right[i].x, right[i].y);
        }
        ctx.closePath();
        ctx.fill();
        if (set.offset === 0) {
          strokePts(ctx, centre, 4.5, hsl(v.hueInner + 34, 98, 72, 0.6));
          pulsesAlong(
            ctx,
            centre,
            p,
            fract(arm * 0.618 + (v.dir > 0 ? 0 : 0.5)),
            v.dir,
            2,
            62,
            6.5,
            v.hueInner + 40,
          );
        }
      }
    }
  }

  /* Connecting currents: nested lemniscate loops threading both
     vortices through the central waist, drawn over the blades, reaching x=80..1200. */
  for (let k = 0; k < 9; k++) {
    const scale = 0.52 + k * 0.075;
    const pts: Pt[] = [];
    for (let i = 0; i <= 72; i++) {
      const theta = (i / 72) * TAU;
      pts.push({
        x: 640 + 560 * scale * Math.cos(theta),
        y: 360 + 315 * scale * Math.sin(theta) * Math.cos(theta),
      });
    }
    const hue = 262 + k * 9;
    strokePts(ctx, pts, 4.6, hsl(hue, 94, 62, 0.42));
    pulsesAlong(ctx, pts, p, fract(k * 0.618), k % 2 === 0 ? 1 : -1, 2, 54, 5, hue + 30);
  }

  /* Thick orbiting streaks, tangent via atan2 of the velocity. */
  for (const part of ORBIT_STREAKS) {
    const v = VORTICES[part.side];
    const posAt = (pp: number): Pt => {
      const angle = TAU * (part.phase + v.dir * part.cycles * pp);
      const r = part.radius * (1 + 0.04 * Math.sin(TAU * pp + part.phase * TAU));
      return {
        x: v.c.x + Math.cos(angle) * r,
        y: v.c.y + Math.sin(angle) * r * VORTEX_SQUASH,
      };
    };
    const pos = posAt(p);
    const ahead = posAt(p + 0.002);
    const behind = posAt(p - 0.002);
    const hue =
      v.hueInner + (v.hueOuter - v.hueInner) * (part.radius / VORTEX_R);
    drawStreak(
      ctx,
      pos.x,
      pos.y,
      ahead.x - behind.x,
      ahead.y - behind.y,
      part.len,
      part.width * 2,
      hsl(hue, 96, 60, 0.26),
    );
    drawStreak(
      ctx,
      pos.x,
      pos.y,
      ahead.x - behind.x,
      ahead.y - behind.y,
      part.len,
      part.width,
      hsl(hue + 16, 97, 68, 0.92),
    );
  }

  /* Bright cores: layered discs + rotating swirl arcs, pulsing on
     whole cycles. */
  for (const v of VORTICES) {
    const pulse = 1 + 0.14 * Math.sin(TAU * 2 * p + (v.dir > 0 ? 0 : Math.PI));
    ctx.fillStyle = hsl(v.hueInner + 20, 96, 58, 0.3);
    ctx.beginPath();
    ctx.arc(v.c.x, v.c.y, 58 * pulse, 0, TAU);
    ctx.fill();
    for (let k = 0; k < 3; k++) {
      const start = v.dir * TAU * p + (k * TAU) / 3;
      ctx.strokeStyle = hsl(v.hueInner + 44, 98, 72, 0.9);
      ctx.lineWidth = 9;
      ctx.beginPath();
      ctx.arc(v.c.x, v.c.y, 44 * pulse, start, start + 1.55);
      ctx.stroke();
    }
    ctx.fillStyle = hsl(v.hueInner + 30, 98, 64, 0.97);
    ctx.beginPath();
    ctx.arc(v.c.x, v.c.y, 30 * pulse, 0, TAU);
    ctx.fill();
    ctx.fillStyle = hsl(48, 100, 88, 0.98);
    ctx.beginPath();
    ctx.arc(v.c.x, v.c.y, 15 * pulse, 0, TAU);
    ctx.fill();
  }
}
export const FL02V2: React.FC = () => (
  <RemakeStage
    bg="linear-gradient(145deg, #4a0a4e 0%, #1a0a5e 42%, #063b4a 78%, #0a4a38 100%)"
    glowA="rgba(244,44,164,0.56)"
    glowB="rgba(0,220,180,0.54)"
    glowC="rgba(255,140,40,0.4)"
    draw={drawTwinVortices}
  />
);

/* ================================================================== */
/* FL06V2 — Woven cross-current lattice, FULL FRAME.                  */
/* Two diagonal streamline families (teal/emerald vs red/magenta)     */
/* seeded along the perpendicular axis out to +/-680px — beyond the   */
/* corner extent of 665px — so the lattice covers ALL corners         */
/* edge-to-edge. Lines are thicker than the original (14px), glowing  */
/* jewel nodes sit where the families cross, and a third faint        */
/* horizontal sine-ribbon family adds depth underneath. Pulses run    */
/* in opposite directions per family. Fixes FL06's partial coverage   */
/* and empty dark corners.                                            */
/* ================================================================== */
const LATTICE_ANGLE = 0.62;
const LATTICE_OFFSETS: number[] = Array.from(
  { length: 41 },
  (_, i) => -680 + i * 34,
);

/** One wavy diagonal streamline, integrated well beyond the frame. */
function latticeLine(
  angle: number,
  offset: number,
  p: number,
  seed: number,
  travel: number,
): Pt[] {
  const dx = Math.cos(angle);
  const dy = Math.sin(angle);
  const nx = -dy;
  const ny = dx;
  const morph = 0.8 * Math.sin(TAU * p + seed);
  const pts: Pt[] = [];
  for (let t = -980; t <= 980; t += 38) {
    const bx = W / 2 + nx * offset + dx * t;
    const by = H / 2 + ny * offset + dy * t;
    const wave =
      15 * Math.sin(TAU * (t / 560 + travel * p) + seed * 3.1) +
      13 * field(bx * 0.0016, by * 0.0016, seed + morph);
    pts.push({ x: bx + nx * wave, y: by + ny * wave });
  }
  return pts;
}

/** Crossing points of the two straight base families (for jewel nodes). */
const LATTICE_NODES: { x: number; y: number; phase: number }[] = (() => {
  const nodes: { x: number; y: number; phase: number }[] = [];
  const dA = { x: Math.cos(-LATTICE_ANGLE), y: Math.sin(-LATTICE_ANGLE) };
  const dB = { x: Math.cos(LATTICE_ANGLE), y: Math.sin(LATTICE_ANGLE) };
  const nA = { x: -dA.y, y: dA.x };
  const nB = { x: -dB.y, y: dB.x };
  const det = dA.x * -dB.y - -dB.x * dA.y;
  LATTICE_OFFSETS.forEach((cA, i) => {
    if (i % 2 !== 0) return;
    LATTICE_OFFSETS.forEach((cB, j) => {
      if (j % 2 !== 0) return;
      // Solve C + nA*cA + dA*t = C + nB*cB + dB*s for t.
      const rx = nB.x * cB - nA.x * cA;
      const ry = nB.y * cB - nA.y * cA;
      const t = (rx * -dB.y - -dB.x * ry) / det;
      const x = W / 2 + nA.x * cA + dA.x * t;
      const y = H / 2 + nA.y * cA + dA.y * t;
      if (x >= -16 && x <= W + 16 && y >= -16 && y <= H + 16) {
        nodes.push({ x, y, phase: fract((i + j) * 0.381) });
      }
    });
  });
  return nodes;
})();

function drawWovenLattice(ctx: CanvasRenderingContext2D, p: number) {
  ctx.clearRect(0, 0, W, H);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  /* Third family (underneath): faint horizontal sine ribbons for depth,
     violet and amber alternating, waves travelling on whole cycles. */
  for (let b = 0; b < 7; b++) {
    const cy = 58 + b * 101;
    const hue = b % 2 === 0 ? 268 : 38;
    const phase = b * 1.13;
    const centre: Pt[] = [];
    for (let x = -90; x <= W + 90; x += 22) {
      centre.push({
        x,
        y: cy + 27 * Math.sin(TAU * (x / W - p) + phase),
      });
    }
    const half = 19;
    ctx.fillStyle = hsl(hue, 92, 52, 0.2);
    ctx.beginPath();
    centre.forEach((pt, i) =>
      i === 0 ? ctx.moveTo(pt.x, pt.y - half) : ctx.lineTo(pt.x, pt.y - half),
    );
    for (let i = centre.length - 1; i >= 0; i--) {
      ctx.lineTo(centre[i].x, centre[i].y + half);
    }
    ctx.closePath();
    ctx.fill();
    strokePts(ctx, centre, 3, hsl(hue + 24, 96, 68, 0.34));
  }

  /* The two diagonal families, interleaved line by line so they weave
     over/under each other in depth. Offsets reach +/-680px along the
     normal — past the 665px corner extent — so no corner is empty. */
  type LatticeStream = { pts: Pt[]; hue: number; seed: number; speed: number };
  const familyA: LatticeStream[] = LATTICE_OFFSETS.map((offset, i) => ({
    pts: latticeLine(-LATTICE_ANGLE, offset, p, 21 + i * 0.07, 2),
    hue: 158 + (i / (LATTICE_OFFSETS.length - 1)) * 40, // teal -> emerald-azure
    seed: fract(i * 0.618),
    speed: 2,
  }));
  const familyB: LatticeStream[] = LATTICE_OFFSETS.map((offset, i) => ({
    pts: latticeLine(LATTICE_ANGLE, offset, p, 31 + i * 0.07, -2),
    hue: 356 - (i / (LATTICE_OFFSETS.length - 1)) * 42, // red -> magenta
    seed: fract(i * 0.381 + 0.5),
    speed: -2,
  }));
  for (let i = 0; i < LATTICE_OFFSETS.length; i++) {
    const a = familyA[i];
    const b = familyB[i];
    strokePts(ctx, b.pts, 14, hsl(b.hue, 94, 52, 0.72));
    strokePts(ctx, a.pts, 14, hsl(a.hue, 94, 50, 0.72));
    // Bright core thread on each line for a woven, lit look.
    strokePts(ctx, b.pts, 4.5, hsl(b.hue + 22, 97, 68, 0.55));
    strokePts(ctx, a.pts, 4.5, hsl(a.hue + 22, 97, 66, 0.55));
  }

  /* Glowing jewel nodes where the families cross, pulsing on a
     two-cycle rhythm with per-node phase. */
  for (const node of LATTICE_NODES) {
    const glow = 0.55 + 0.45 * Math.sin(TAU * 2 * p + node.phase * TAU);
    ctx.fillStyle = hsl(44, 100, 64, 0.2 * glow);
    ctx.beginPath();
    ctx.arc(node.x, node.y, 12, 0, TAU);
    ctx.fill();
    ctx.fillStyle = hsl(46, 100, 76, 0.85 * glow);
    ctx.beginPath();
    ctx.arc(node.x, node.y, 5.5, 0, TAU);
    ctx.fill();
    ctx.fillStyle = hsl(52, 100, 92, 0.95 * glow);
    ctx.beginPath();
    ctx.arc(node.x, node.y, 2.6, 0, TAU);
    ctx.fill();
  }

  /* Pulses run opposite directions: teal family up-right, red family
     down-right (reverse phase), bright white-hot cores. */
  for (const s of familyA) {
    pulsesAlong(ctx, s.pts, p, s.seed, s.speed, 2, 58, 6, s.hue + 24);
  }
  for (const s of familyB) {
    pulsesAlong(ctx, s.pts, p, s.seed, s.speed, 2, 58, 6, s.hue + 24);
  }
}
export const FL06V2: React.FC = () => (
  <RemakeStage
    bg="linear-gradient(150deg, #063b3a 0%, #1e0a63 46%, #4a0a2e 78%, #5e1212 100%)"
    glowA="rgba(24,224,170,0.52)"
    glowB="rgba(255,64,90,0.52)"
    glowC="rgba(150,80,255,0.44)"
    draw={drawWovenLattice}
  />
);
