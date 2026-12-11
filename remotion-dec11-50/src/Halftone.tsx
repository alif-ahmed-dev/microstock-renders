import { useEffect, useRef } from "react";
import { AbsoluteFill, continueRender, delayRender, useCurrentFrame, useVideoConfig, useCurrentScale } from "remotion";
import { GRAIN, H, TAU, W, hsl, mulberry32 } from "./shared";

/**
 * Halftone dot-matrix previews HT01–HT05 (1280x720, 60fps, 600 frames).
 * Adobe's halftone shelf is dominated by grunge/comic textures, minimal
 * grey diagonal stripes, alpha-channel rhombus gradients and random-dot
 * 3D renders. These are the opposite: a fixed, full-frame dot grid whose
 * radius/colour morphs through a precise implicit field (elliptical
 * pulse, standing-wave plaid, two-arm spiral, two-source interference,
 * chevron sweep) over a moving saturated backdrop. Dots never move —
 * only radius and colour change — so the structure reads as pure halftone.
 *
 * Loop rule: every field is a pure function of p = frame / durationInFrames
 * with whole-cycle phases (TAU*k*p, integer k; spiral arm count integer so
 * the phase is continuous across the atan2 wrap). Frame 0 == frame 600.
 * Canvas: ~1,000–1,700 dots per frame, no shadowBlur; a soft halo pass is
 * drawn only under the largest dots (tight glow).
 */

type Field = (x: number, y: number, p: number) => number; // returns 0..1

type HTConfig = {
  spacing: number; // dot grid pitch, px
  hueBase: number;
  hueSpan: number; // hue advance from smallest to largest dot
  bg: [number, number, number];
  seed: number;
  field: Field;
};

type Dot = { x: number; y: number; hueJitter: number; rJitter: number };

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));

/** Moving vivid backdrop: shifting gradient + orbiting colour blobs. */
function drawBackground(ctx: CanvasRenderingContext2D, p: number, cfg: HTConfig) {
  const shift = Math.sin(TAU * p + cfg.seed) * 220;
  const grad = ctx.createLinearGradient(-260 + shift, 0, W + 260 - shift, H);
  grad.addColorStop(0, hsl(cfg.bg[0] + 16 * Math.sin(TAU * p), 88, 20));
  grad.addColorStop(0.52, hsl(cfg.bg[1] + 16 * Math.cos(TAU * p), 92, 29));
  grad.addColorStop(1, hsl(cfg.bg[2] + 16 * Math.sin(TAU * p + 2.1), 86, 18));
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, H);

  for (let i = 0; i < 3; i++) {
    const ph = cfg.seed + i * 2.09;
    const bx = W * (0.22 + 0.28 * i) + Math.cos(TAU * p + ph) * 190;
    const by = H * (0.3 + 0.22 * i) + Math.sin(TAU * p + ph) * 130;
    const br = 340 + i * 70;
    const blob = ctx.createRadialGradient(bx, by, 0, bx, by, br);
    blob.addColorStop(0, hsl(cfg.bg[i] + 55, 96, 45, 0.4));
    blob.addColorStop(1, hsl(cfg.bg[i] + 55, 96, 45, 0));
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
  grad.addColorStop(0.5, "rgba(255,255,255,0.8)");
  grad.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = grad;
  ctx.fillRect(x - 260, -900, 520, 1800);
  ctx.restore();
}

function makeHT(cfg: HTConfig): React.FC {
  // Static grid precomputed once at module level (deterministic seed).
  const rand = mulberry32(cfg.seed * 1000 + 17);
  const dots: Dot[] = [];
  for (let y = cfg.spacing / 2; y < H; y += cfg.spacing) {
    for (let x = cfg.spacing / 2; x < W; x += cfg.spacing) {
      dots.push({
        x,
        y,
        hueJitter: (rand() - 0.5) * 14,
        rJitter: 0.96 + rand() * 0.08,
      });
    }
  }
  const rMax = cfg.spacing * 0.52;
  const rMin = 1.5;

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
        const hueDrift = 18 * Math.sin(TAU * p);

        // Pass 1: tight halo under the largest dots only.
        for (const d of dots) {
          const f = clamp01(cfg.field(d.x, d.y, p));
          if (f > 0.72) {
            const r = (rMin + (rMax - rMin) * Math.pow(f, 1.35)) * d.rJitter;
            ctx.beginPath();
            ctx.arc(d.x, d.y, r * 1.9, 0, TAU);
            ctx.fillStyle = hsl(cfg.hueBase + cfg.hueSpan * f + hueDrift + d.hueJitter, 100, 55, 0.15);
            ctx.fill();
          }
        }
        // Pass 2: the dots themselves. Radius and colour both ride the field,
        // so wavefronts read as bands of large bright dots.
        for (const d of dots) {
          const f = clamp01(cfg.field(d.x, d.y, p));
          const r = (rMin + (rMax - rMin) * Math.pow(f, 1.35)) * d.rJitter;
          ctx.beginPath();
          ctx.arc(d.x, d.y, r, 0, TAU);
          ctx.fillStyle = hsl(
            cfg.hueBase + cfg.hueSpan * f + hueDrift + d.hueJitter,
            96,
            34 + 32 * f,
          );
          ctx.fill();
        }
        drawSheen(ctx, p);
      }
      continueRender(handle);
    }, [frame, p, scale]);

    return (
      <AbsoluteFill style={{ background: hsl(cfg.bg[0], 88, 19), overflow: "hidden" }}>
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

/** HT01 — Elliptical radial pulse with a rotating three-lobed modulation (not plain rings). */
export const HT01 = makeHT({
  spacing: 26, hueBase: 185, hueSpan: 130, bg: [230, 265, 190], seed: 11,
  field: (x, y, p) => {
    const ex = (x - W / 2) / 1.55;
    const ey = y - H / 2;
    const dist = Math.hypot(ex, ey);
    const theta = Math.atan2(ey, ex);
    return 0.5 + 0.5 * Math.sin(TAU * (dist / 175 - 2 * p) + 0.55 * Math.sin(3 * theta + TAU * p));
  },
});

/** HT02 — Standing-wave plaid: product of two travelling sine sheets, swelling dot lattice cells drift across. */
export const HT02 = makeHT({
  spacing: 30, hueBase: 150, hueSpan: 110, bg: [210, 160, 260], seed: 23,
  field: (x, y, p) => {
    const a = 0.5 + 0.5 * Math.sin(TAU * ((3 * x) / W - 2 * p));
    const b = 0.5 + 0.5 * Math.sin(TAU * ((2 * y) / H + p));
    return 0.1 + 0.9 * a * b;
  },
});

/** HT03 — Two-arm spiral: dot-size arms rotate around the centre (integer arm count keeps the phase seamless). */
export const HT03 = makeHT({
  spacing: 24, hueBase: 265, hueSpan: 120, bg: [250, 300, 200], seed: 37,
  field: (x, y, p) => {
    const dx = x - W / 2;
    const dy = y - H / 2;
    const dist = Math.hypot(dx, dy);
    const theta = Math.atan2(dy, dx);
    const wave = 0.5 + 0.5 * Math.sin(TAU * (dist / 230 - 2 * p) - 2 * theta);
    const envelope = 0.35 + 0.65 * Math.min(1, dist / 170);
    return wave * envelope;
  },
});

/** HT04 — Two-source interference: hyperbolic dot fringes from two sources oscillating in opposite phase. */
export const HT04 = makeHT({
  spacing: 26, hueBase: 200, hueSpan: 140, bg: [225, 190, 285], seed: 41,
  field: (x, y, p) => {
    const s1y = H / 2 + 90 * Math.sin(TAU * p);
    const s2y = H / 2 - 90 * Math.sin(TAU * p);
    const d1 = Math.hypot(x - 390, y - s1y);
    const d2 = Math.hypot(x - 890, y - s2y);
    const f = 0.5 + 0.5 * Math.cos(TAU * ((d1 - d2) / 165 - p));
    return Math.pow(f, 1.2);
  },
});

/** HT05 — Chevron sweep: V-shaped dot wavefronts travel downward, with a faint counter-diagonal ripple. */
export const HT05 = makeHT({
  spacing: 28, hueBase: 330, hueSpan: 170, bg: [260, 320, 210], seed: 53,
  field: (x, y, p) => {
    const phase = (Math.abs(x - W / 2) * 0.62 + y) / 215 - 2 * p;
    const chevron = Math.pow(0.5 + 0.5 * Math.sin(TAU * phase), 1.4);
    const ripple = 0.13 * Math.sin(TAU * ((x - y) / 520 + p));
    return chevron + ripple;
  },
});
