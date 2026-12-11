import { useEffect, useRef } from "react";
import { AbsoluteFill, continueRender, delayRender, useCurrentFrame, useVideoConfig, useCurrentScale } from "remotion";
import { GRAIN, H, TAU, W, hsl, mulberry32 } from "./shared";

/**
 * REMAKE previews HT02V2 + SG02V2 (1280x720, 60fps, 600 frames).
 * These replace the two weak previews (originals untouched):
 *  - HT02 was sparse tiny dots over a mostly empty backdrop (product of two
 *    sine sheets is near zero over most of the frame). HT02V2 keeps the
 *    plaid idea but makes it bold: finer 58x33 grid, a clearly visible
 *    minimum radius, near-touching maximum radius, a square-root remap of
 *    the plaid product plus a diagonal travelling wave so cells drift,
 *    merge and never leave empty troughs, and two-tone dots (saturated
 *    halo disc + bright offset core) over a jewel-like moving backdrop
 *    with large soft blobs and faint large rings.
 *  - SG02 was fine, noisy outline-only scale lines with no filled colour.
 *    SG02V2 keeps the outline identity and the sideways travel, but the
 *    scales are medium-large (R=92), FILLED with 4 gradient colour bands,
 *    and the bright arc outlines + inner-ring detail are drawn on top of
 *    the fills. Dense and saturated like SG01/SG04.
 *
 * Loop rule (both): pure function of p = frame / durationInFrames, whole
 * cycles only. HT02V2 field phases are TAU*(spatial -/+ 2p); backdrop
 * orbits/oscillations are sin/cos(TAU*k*p), integer k. SG02V2 rows travel
 * exactly +1*dx per loop (one full pattern period, so the scale set at
 * p=1 is identical to p=0), per-row sway and inner-ring pulse are
 * whole-cycle, row colours are static per row (no vertical travel, so no
 * palette-period shift is needed), and the row/column ranges plus
 * bbox culling cover every scale that intersects the frame at any p.
 * The sheen band is fully off-frame at p=0 and p=1. Frame 0 == frame 600.
 * No text, no stars. Canvas + delayRender like the sibling files;
 * no shadowBlur (tight glow only, under the largest dots).
 */

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
const mod = (n: number, m: number) => ((n % m) + m) % m;

/** Rich moving backdrop: shifting saturated gradient + orbiting colour blobs. */
function drawBackdrop(
  ctx: CanvasRenderingContext2D,
  p: number,
  bg: [number, number, number],
  seed: number,
) {
  const shift = Math.sin(TAU * p + seed) * 220;
  const grad = ctx.createLinearGradient(-260 + shift, 0, W + 260 - shift, H);
  grad.addColorStop(0, hsl(bg[0] + 16 * Math.sin(TAU * p), 90, 20));
  grad.addColorStop(0.52, hsl(bg[1] + 16 * Math.cos(TAU * p), 94, 31));
  grad.addColorStop(1, hsl(bg[2] + 16 * Math.sin(TAU * p + 2.1), 88, 19));
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, H);

  for (let i = 0; i < 4; i++) {
    const ph = seed + i * 1.63;
    const bx = W * (0.14 + 0.24 * i) + Math.cos(TAU * p + ph) * 180;
    const by = H * (0.24 + 0.19 * i) + Math.sin(TAU * p + ph) * 125;
    const br = 360 + i * 55;
    const blob = ctx.createRadialGradient(bx, by, 0, bx, by, br);
    blob.addColorStop(0, hsl(bg[i % 3] + 55, 97, 46, 0.44));
    blob.addColorStop(1, hsl(bg[i % 3] + 55, 97, 46, 0));
    ctx.fillStyle = blob;
    ctx.fillRect(bx - br, by - br, br * 2, br * 2);
  }
}

/** Soft diagonal light band sweeping across; fully off-frame at p=0 and p=1. */
function drawSheen(ctx: CanvasRenderingContext2D, p: number) {
  ctx.save();
  ctx.globalCompositeOperation = "soft-light";
  ctx.translate(W / 2, H / 2);
  ctx.rotate(-0.46);
  const x = -1150 + 2300 * p;
  const grad = ctx.createLinearGradient(x - 260, 0, x + 260, 0);
  grad.addColorStop(0, "rgba(255,255,255,0)");
  grad.addColorStop(0.5, "rgba(255,255,255,0.85)");
  grad.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = grad;
  ctx.fillRect(x - 260, -900, 520, 1800);
  ctx.restore();
}

/** Canvas scene shell, same pattern as Halftone.tsx / Seigaiha.tsx. */
function makeScene(draw: (ctx: CanvasRenderingContext2D, p: number) => void, bgHue: number): React.FC {
  const Component: React.FC = () => {
    const frame = useCurrentFrame();
    const { durationInFrames } = useVideoConfig();
    const p = frame / durationInFrames;
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const scale = useCurrentScale();

    useEffect(() => {
      const handle = delayRender();
      const canvas = canvasRef.current;
      const ctx = canvas?.getContext("2d");
      if (ctx) { ctx.setTransform(scale, 0, 0, scale, 0, 0); draw(ctx, p); }
      continueRender(handle);
    }, [frame, p, scale]);

    return (
      <AbsoluteFill style={{ background: hsl(bgHue, 90, 20), overflow: "hidden" }}>
        <canvas ref={canvasRef} width={W * scale} height={H * scale} style={{ width: W, height: H }} />
        <div
          style={{
            position: "absolute",
            inset: 0,
            backgroundImage: GRAIN,
            opacity: 0.05,
            mixBlendMode: "overlay",
          }}
        />
      </AbsoluteFill>
    );
  };
  return Component;
}

/* ------------------------------------------------------------------ */
/* HT02V2 — Bold plaid dot lattice                                     */
/* ------------------------------------------------------------------ */

// 58x33 grid (~22px pitch), centres spread edge to edge so the lattice
// fills the frame symmetrically with no empty margins.
const HT_COLS = 58;
const HT_ROWS = 33;
const HT_R_MIN = 3.4; // clearly visible even in the field troughs
const HT_R_MAX = 10.6; // diameter 21.2 on a ~22px pitch: near-touching

type HTDot = { x: number; y: number; hueJitter: number; rJitter: number };

const htDots: HTDot[] = (() => {
  const rand = mulberry32(23017);
  const dots: HTDot[] = [];
  for (let row = 0; row < HT_ROWS; row++) {
    for (let col = 0; col < HT_COLS; col++) {
      dots.push({
        x: ((col + 0.5) * W) / HT_COLS,
        y: ((row + 0.5) * H) / HT_ROWS,
        hueJitter: (rand() - 0.5) * 12,
        rJitter: 0.97 + rand() * 0.06,
      });
    }
  }
  return dots;
})();

/**
 * Plaid field, remapped so it is never sparse: sqrt of the two-sheet
 * product lifts the mid-tones (the original a*b sat near zero over most
 * of the frame), a 0.16 floor keeps trough dots bold, and a diagonal
 * travelling wave (+/-0.18) suppresses some plaid cells while boosting
 * their neighbours, so cells visibly drift and merge instead of sitting
 * in a static checkerboard. All phases travel 2 whole cycles per loop.
 */
function htField(x: number, y: number, p: number): number {
  const a = 0.5 + 0.5 * Math.sin(TAU * ((4 * x) / W - 2 * p));
  const b = 0.5 + 0.5 * Math.sin(TAU * ((3 * y) / H + 2 * p));
  const diag = 0.5 + 0.5 * Math.sin(TAU * ((x + 0.8 * y) / 470 - 2 * p));
  return clamp01(0.16 + 0.74 * Math.sqrt(a * b) + 0.36 * (diag - 0.5));
}

/** Faint large rings drifting over the backdrop, under the dots. */
function drawBackdropRings(ctx: CanvasRenderingContext2D, p: number) {
  ctx.lineWidth = 30;
  for (let i = 0; i < 5; i++) {
    const cx = W * (0.16 + 0.17 * i) + Math.cos(TAU * p + i * 1.7) * 90;
    const cy = H * (0.22 + 0.15 * i) + Math.sin(TAU * p + i * 1.7) * 64;
    const r = 150 + i * 78 + 16 * Math.sin(TAU * 2 * p + i);
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, TAU);
    ctx.strokeStyle = hsl(160 + i * 42 + 14 * Math.sin(TAU * p), 95, 52, 0.1);
    ctx.stroke();
  }
}

function drawHT02V2(ctx: CanvasRenderingContext2D, p: number) {
  drawBackdrop(ctx, p, [158, 232, 282], 2.3);
  drawBackdropRings(ctx, p);

  const hueDrift = 14 * Math.sin(TAU * p);
  // Evaluate the field once per dot; three passes share the result.
  const states = htDots.map((d) => {
    const f = htField(d.x, d.y, p);
    const r = (HT_R_MIN + (HT_R_MAX - HT_R_MIN) * Math.pow(f, 1.12)) * d.rJitter;
    // Emerald (152) -> cobalt -> violet -> magenta (320) as the field rises.
    const hue = 152 + 168 * f + hueDrift + d.hueJitter;
    return { d, f, r, hue };
  });

  // Pass 1: tight glow under the largest dots only.
  for (const s of states) {
    if (s.f > 0.66) {
      ctx.beginPath();
      ctx.arc(s.d.x, s.d.y, s.r * 1.8, 0, TAU);
      ctx.fillStyle = hsl(s.hue, 100, 55, 0.15);
      ctx.fill();
    }
  }
  // Pass 2: saturated halo disc (the dot body).
  for (const s of states) {
    ctx.beginPath();
    ctx.arc(s.d.x, s.d.y, s.r, 0, TAU);
    ctx.fillStyle = hsl(s.hue, 97, 30 + 17 * s.f);
    ctx.fill();
  }
  // Pass 3: bright core, offset up-left for jewel-like depth. Lightness
  // caps at 66 so the core stays fully saturated, never washed white.
  for (const s of states) {
    ctx.beginPath();
    ctx.arc(s.d.x - s.r * 0.1, s.d.y - s.r * 0.1, s.r * 0.54, 0, TAU);
    ctx.fillStyle = hsl(s.hue + 20, 100, 54 + 12 * s.f);
    ctx.fill();
  }

  drawSheen(ctx, p);
}

/**
 * HT02V2 — Bold plaid dot lattice: finer grid, bold two-tone dots
 * (emerald->cobalt->violet->magenta), plaid cells drifting/merging via a
 * diagonal wave, jewel backdrop with blobs + faint rings. Unlike Adobe's
 * grunge/comic halftone and LED dot-matrix loops, this is a precise
 * saturated implicit field on a fixed full-frame lattice.
 */
export const HT02V2 = makeScene(drawHT02V2, 232);

/* ------------------------------------------------------------------ */
/* SG02V2 — Filled outline-led seigaiha                                */
/* ------------------------------------------------------------------ */

const SG_R = 92; // medium-large scales, like SG03/SG04
const SG_DX = SG_R * 1.55; // 142.6 — one full period travelled per loop
const SG_DY = SG_R * 0.52; // 47.84 row pitch
const SG_RINGS = 4; // filled gradient bands per dome
const SG_PALETTE = 6; // rows per colour cycle: emerald -> violet + coral

function drawSG02V2(ctx: CanvasRenderingContext2D, p: number) {
  // Moving gradient backdrop, visible in the scallop gaps.
  drawBackdrop(ctx, p, [225, 185, 275], 1.7);

  const flowX = SG_DX * p; // exactly 1 period over the loop: seamless

  // Rows top-first so each row overlaps the one above (classic scales).
  // Range covers the frame with margin; bbox culling skips the rest.
  for (let j = -2; j <= 18; j++) {
    const cy = j * SG_DY;
    if (cy + 8 < 0 || cy - SG_R - 8 > H) continue;

    const rowIndex = mod(j, SG_PALETTE);
    const isAccent = rowIndex === 3; // coral accent row every 6 rows
    // Emerald 150 -> teal -> cobalt -> violet 270 across the cycle.
    const rowHue = isAccent ? 14 : 150 + rowIndex * 24;
    const hueDrift = 10 * Math.sin(TAU * p + rowIndex * 0.55);
    const sway = 6 * Math.sin(TAU * p + rowIndex * 0.62);
    const offset = mod(j, 2) * (SG_DX / 2);

    // Scale centres in this row that intersect the frame. Culling by
    // bbox keeps the seam exact: at p=1 the whole set has shifted by
    // one period, so the intersecting subset draws the identical image.
    const centres: number[] = [];
    for (let i = -2; i <= 10; i++) {
      const cx = i * SG_DX + offset + flowX + sway;
      if (cx + SG_R + 8 >= 0 && cx - SG_R - 8 <= W) centres.push(cx);
    }

    const ringRadius = (ring: number) => {
      const frac = 1 - ring * 0.24;
      // Subtle inner-ring pulse (whole cycles); outer ring fixed so the
      // tiling and the sideways seam stay exact.
      const pulse =
        ring === 0
          ? 1
          : 1 + 0.045 * Math.sin(TAU * 2 * p - rowIndex * 0.85 - ring * 0.6);
      return SG_R * frac * pulse;
    };

    // Pass 1: filled gradient bands, outer -> inner, all scales in row.
    for (const cx of centres) {
      for (let ring = 0; ring < SG_RINGS; ring++) {
        ctx.beginPath();
        ctx.arc(cx, cy, ringRadius(ring), Math.PI, TAU);
        ctx.closePath();
        ctx.fillStyle = hsl(rowHue + hueDrift + ring * 10, 94, 29 + ring * 8.5);
        ctx.fill();
      }
    }
    // Pass 2: bright arc outlines + inner-ring detail on top of the
    // fills (per row, so neighbouring scales never paint over an
    // outline; the next row still overlaps the lower arc, as scales do).
    for (const cx of centres) {
      for (let ring = 0; ring < SG_RINGS; ring++) {
        ctx.beginPath();
        ctx.arc(cx, cy, ringRadius(ring), Math.PI, TAU);
        ctx.strokeStyle = hsl(
          rowHue + hueDrift + 16 + ring * 10,
          100,
          ring === 0 ? 63 : 60,
          ring === 0 ? 0.95 : 0.85,
        );
        ctx.lineWidth = ring === 0 ? 6 : 3.5;
        ctx.stroke();
      }
    }
  }

  drawSheen(ctx, p);
}

/**
 * SG02V2 — Filled outline-led seigaiha: R=92 scales filled with 4
 * gradient bands (emerald->teal->violet rows, coral accent rows) plus
 * bright arc outlines and inner-ring detail, rows travelling sideways
 * exactly 1*dx per loop with a slight per-row sway. Sideways filled
 * travel differs from SG01 (downward), SG05 (shear) and SG06 (rotated);
 * unlike Adobe's static navy/white seigaiha vectors this is a vivid
 * multi-hue animated scale field.
 */
export const SG02V2 = makeScene(drawSG02V2, 225);
