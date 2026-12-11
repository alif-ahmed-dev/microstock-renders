import { useEffect, useRef } from "react";
import { AbsoluteFill, continueRender, delayRender, useCurrentFrame, useVideoConfig, useCurrentScale } from "remotion";
import { GRAIN, H, TAU, W, hsl } from "./shared";

/**
 * Seigaiha wave-pattern previews SG01–SG06 (1280x720, 60fps, 600 frames).
 * Adobe's seigaiha shelf is mostly static navy/white vectors plus a few
 * minimalist white wave-line loops, so these are full-frame, vivid,
 * multi-hue animated scale fields whose GEOMETRY/MOTION differs per
 * variant (flow direction, outline vs filled, inverted domes, breathing
 * rings, counter-flowing rows, sideways scales) — never colour-only.
 *
 * Loop rule: motion is a pure function of p = frame / durationInFrames.
 * Translations move by exact pattern periods (dx horizontally, 2*dy
 * vertically so the alternate-row offset parity is preserved), and every
 * oscillation is sin/cos of TAU*k*p with integer k. Frame 0 == frame 600.
 * Canvas drawing: a few hundred arc fills/strokes per frame, no shadowBlur.
 */

type Mode = "filled" | "outline" | "mixed";

type SGConfig = {
  R: number; // scale (dome) radius, px
  rings: number; // concentric semicircles per scale
  mode: Mode;
  flip: boolean; // domes point down instead of up
  flowX: number; // whole dx periods travelled over the loop
  flowY: number; // whole 2*dy periods travelled over the loop
  shear: boolean; // alternate rows travel in opposite x directions
  breathe: number; // dome-radius oscillation amplitude (fraction)
  ringPulse: number; // inner-ring radius pulse amplitude (fraction)
  rowWave: number; // per-row horizontal sway amplitude, px
  hueBase: number;
  hueStep: number; // hue advance per row
  palettePeriod: number; // rows before the hue sequence repeats
  accentEvery: number; // every Nth row is an accent row
  accentHue: number;
  lightBase: number;
  lightStep: number; // lightness advance per inner ring
  bg: [number, number, number]; // background gradient hues
  seed: number; // phase offset for the moving background blobs
};

const mod = (n: number, m: number) => ((n % m) + m) % m;

/** Moving vivid backdrop: shifting gradient + orbiting colour blobs. */
function drawBackground(ctx: CanvasRenderingContext2D, p: number, cfg: SGConfig) {
  const shift = Math.sin(TAU * p + cfg.seed) * 220;
  const grad = ctx.createLinearGradient(-260 + shift, 0, W + 260 - shift, H);
  grad.addColorStop(0, hsl(cfg.bg[0] + 16 * Math.sin(TAU * p), 88, 21));
  grad.addColorStop(0.52, hsl(cfg.bg[1] + 16 * Math.cos(TAU * p), 92, 30));
  grad.addColorStop(1, hsl(cfg.bg[2] + 16 * Math.sin(TAU * p + 2.1), 86, 19));
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, H);

  for (let i = 0; i < 3; i++) {
    const ph = cfg.seed + i * 2.09;
    const bx = W * (0.22 + 0.28 * i) + Math.cos(TAU * p + ph) * 190;
    const by = H * (0.3 + 0.22 * i) + Math.sin(TAU * p + ph) * 130;
    const br = 330 + i * 70;
    const blob = ctx.createRadialGradient(bx, by, 0, bx, by, br);
    blob.addColorStop(0, hsl(cfg.bg[i] + 55, 96, 46, 0.42));
    blob.addColorStop(1, hsl(cfg.bg[i] + 55, 96, 46, 0));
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

/**
 * One seigaiha field in a viewW x viewH box whose top-left is the current
 * origin. Domes are semicircles of radius R on a grid dx = 1.55R,
 * dy = 0.52R, alternate rows offset by dx/2, painted so each row overlaps
 * the previous one — the classic overlapping-scale look.
 */
function drawSeigaiha(
  ctx: CanvasRenderingContext2D,
  p: number,
  cfg: SGConfig,
  viewW: number,
  viewH: number,
) {
  const R = cfg.R * (1 + cfg.breathe * Math.sin(TAU * 2 * p));
  const dx = cfg.R * 1.55;
  const dy = cfg.R * 0.52;
  const flowX = cfg.flowX * dx * p;
  const flowY = cfg.flowY * 2 * dy * p;
  const cols = Math.ceil(viewW / dx) + 3;
  const rows = Math.ceil(viewH / dy) + 5;

  // Painter order: upright domes top row first (lower rows overlap them);
  // inverted domes bottom row first (upper rows overlap them).
  const order: number[] = [];
  // Cover the full vertical travel: the field shifts by 2*flowY rows over
  // the loop, so draw that many extra rows beyond both edges or the top
  // (or bottom) of the frame empties out near p=1 and the seam breaks.
  const extra = Math.ceil(Math.abs(cfg.flowY) * 2) + 3;
  for (let j = -extra; j < rows + extra; j++) order.push(j);
  if (cfg.flip) order.reverse();

  for (const j of order) {
    const cy = j * dy + flowY;
    const shear = cfg.shear ? (mod(j, 2) === 0 ? dx * p : -dx * p) : 0;
    const sway = cfg.rowWave * Math.sin(TAU * p + mod(j, cfg.palettePeriod) * 0.62);
    const offset = mod(j, 2) * (dx / 2);

    const isAccent = mod(j, cfg.accentEvery) === 2;
    const rowHue = isAccent
      ? cfg.accentHue
      : cfg.hueBase + mod(j, cfg.palettePeriod) * cfg.hueStep;
    const hueDrift = 13 * Math.sin(TAU * p + mod(j, cfg.palettePeriod) * 0.55);

    for (let i = -2; i < cols; i++) {
      const cx = i * dx + offset + flowX + shear + sway;
      for (let ring = 0; ring < cfg.rings; ring++) {
        const frac = 1 - ring / cfg.rings;
        const pulse =
          ring === 0
            ? 1
            : 1 + cfg.ringPulse * Math.sin(TAU * 2 * p - mod(j, cfg.palettePeriod) * 0.85 - ring * 0.6);
        const rr = R * frac * pulse;
        const hue = rowHue + hueDrift + ring * 9;
        const light = cfg.lightBase + ring * cfg.lightStep;

        const willFill =
          cfg.mode === "filled" ||
          (cfg.mode === "mixed" && ring === 0) ||
          (cfg.mode === "outline" && ring === 0);
        ctx.beginPath();
        if (cfg.flip) ctx.arc(cx, cy, rr, 0, Math.PI);
        else ctx.arc(cx, cy, rr, Math.PI, TAU);
        // Close only for fills; stroked rings stay pure arcs (no diameter line).
        if (willFill) ctx.closePath();

        if (cfg.mode === "filled" || (cfg.mode === "mixed" && ring === 0)) {
          ctx.fillStyle = hsl(hue, 92, light, 0.96);
          ctx.fill();
        } else {
          if (cfg.mode === "outline" && ring === 0) {
            ctx.fillStyle = hsl(hue, 92, light + 6, 0.13);
            ctx.fill();
            // Rebuild as an open arc so the stroke has no diameter line.
            ctx.beginPath();
            if (cfg.flip) ctx.arc(cx, cy, rr, 0, Math.PI);
            else ctx.arc(cx, cy, rr, Math.PI, TAU);
          }
          ctx.strokeStyle = hsl(hue, 98, Math.min(light + 24, 64));
          ctx.lineWidth = cfg.mode === "outline" ? 5 : 4;
          ctx.stroke();
        }
      }
    }
  }
}

function makeSG(cfg: SGConfig, rotated = false): React.FC {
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
      if (ctx) {
        ctx.setTransform(scale, 0, 0, scale, 0, 0);
        drawBackground(ctx, p, cfg);
        if (rotated) {
          // Sideways scales: draw the field in a 720x1280 box rotated 90°,
          // so domes point right and the local downward flow runs across
          // the screen horizontally.
          ctx.save();
          ctx.translate(W / 2, H / 2);
          ctx.rotate(Math.PI / 2);
          ctx.translate(-H / 2, -W / 2);
          drawSeigaiha(ctx, p, cfg, H, W);
          ctx.restore();
        } else {
          drawSeigaiha(ctx, p, cfg, W, H);
        }
        drawSheen(ctx, p);
      }
      continueRender(handle);
    }, [frame, p, scale]);

    return (
      <AbsoluteFill style={{ background: hsl(cfg.bg[0], 88, 20), overflow: "hidden" }}>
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

/** SG01 — Large filled scales flowing downward through teal→violet row bands, coral accent rows. */
export const SG01 = makeSG({
  R: 118, rings: 4, mode: "filled", flip: false,
  flowX: 0, flowY: 7, shear: false, breathe: 0, ringPulse: 0, rowWave: 5,
  hueBase: 168, hueStep: 16, palettePeriod: 7, accentEvery: 7, accentHue: 10,
  lightBase: 30, lightStep: 8, bg: [222, 186, 258], seed: 0.4,
});

/** SG02 — Fine outline-only scales travelling sideways over a moving indigo/teal/magenta backdrop. */
export const SG02 = makeSG({
  R: 80, rings: 4, mode: "outline", flip: false,
  flowX: 1, flowY: 0, shear: false, breathe: 0, ringPulse: 0.05, rowWave: 7,
  hueBase: 160, hueStep: 20, palettePeriod: 7, accentEvery: 6, accentHue: 14,
  lightBase: 34, lightStep: 6, bg: [232, 190, 268], seed: 1.7,
});

/** SG03 — Inverted (downward) domes in magenta→coral→amber rows, diagonal down-right flow, cyan accents. */
export const SG03 = makeSG({
  R: 92, rings: 4, mode: "filled", flip: true,
  flowX: 1, flowY: 6, shear: false, breathe: 0, ringPulse: 0, rowWave: 0,
  hueBase: 285, hueStep: 24, palettePeriod: 6, accentEvery: 6, accentHue: 190,
  lightBase: 32, lightStep: 9, bg: [262, 318, 205], seed: 2.9,
});

/** SG04 — Breathing emerald scales: dome radius oscillates while inner rings pulse down the rows. */
export const SG04 = makeSG({
  R: 96, rings: 4, mode: "filled", flip: false,
  flowX: 0, flowY: 0, shear: false, breathe: 0.18, ringPulse: 0.13, rowWave: 0,
  hueBase: 135, hueStep: 14, palettePeriod: 6, accentEvery: 6, accentHue: 8,
  lightBase: 30, lightStep: 8, bg: [205, 158, 248], seed: 4.1,
});

/** SG05 — Counter-flowing rows: alternate scale rows slide in opposite directions (shear), filled domes with outline rings. */
export const SG05 = makeSG({
  R: 84, rings: 3, mode: "mixed", flip: false,
  flowX: 0, flowY: 0, shear: true, breathe: 0, ringPulse: 0, rowWave: 0,
  hueBase: 205, hueStep: 18, palettePeriod: 7, accentEvery: 7, accentHue: 38,
  lightBase: 30, lightStep: 10, bg: [238, 205, 292], seed: 5.3,
});

/** SG06 — Sideways macro scales: domes point right and stream across the frame in columns. */
export const SG06 = makeSG(
  {
    R: 100, rings: 4, mode: "filled", flip: false,
    flowX: 0, flowY: 7, shear: false, breathe: 0, ringPulse: 0.04, rowWave: 6,
    hueBase: 150, hueStep: 18, palettePeriod: 7, accentEvery: 7, accentHue: 14,
    lightBase: 29, lightStep: 8, bg: [215, 172, 262], seed: 0.9,
  },
  true,
);
