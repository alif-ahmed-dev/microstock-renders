import React, { useEffect, useRef } from "react";
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  useCurrentFrame,
  useVideoConfig,
  useCurrentScale,
} from "remotion";

// CK20 preview batch: 1280x720, 60fps, 600 frames (10s).
// Every draw is a pure function of p = frame / durationInFrames with WHOLE
// cycles only, so frame 0 and frame 600 match exactly (seamless loop).
// Heartbeat easing: hb(p) advances with a smooth sinusoidal speed
// variation (+-28%), never a sudden fast/slow jump, and hb(1)=1 exactly.
export const TAU = Math.PI * 2;
export const W = 1280;
export const H = 720;
export const CX = W / 2;
export const CY = H / 2;
// Safe margin 8%: centred hero elements stay inside this radius.
export const SAFE_R = (H / 2) * 0.84; // 302.4

export const hb = (p: number) => p + (0.28 * Math.sin(TAU * p)) / TAU;
export const pulse = (p: number, phase = 0) =>
  0.5 + 0.5 * Math.sin(TAU * (p - phase));
export const fract = (x: number) => x - Math.floor(x);
export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

export function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const hsl = (h: number, s: number, l: number, a = 1) =>
  `hsla(${(((h % 360) + 360) % 360).toFixed(1)}, ${s}%, ${l}%, ${a})`;

/** Rich saturated vertical/diagonal background gradient, edge to edge. */
export function bgGrad(
  ctx: CanvasRenderingContext2D,
  stops: Array<[number, string]>,
  angle = 0.6,
) {
  const dx = Math.cos(angle) * W;
  const dy = Math.sin(angle) * H;
  const g = ctx.createLinearGradient(CX - dx / 2, CY - dy / 2, CX + dx / 2, CY + dy / 2);
  for (const [t, c] of stops) g.addColorStop(t, c);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
}

/** Soft moving colour glows (whole-cycle Lissajous) over a rich bg. */
export function glows(
  ctx: CanvasRenderingContext2D,
  p: number,
  cols: [string, string],
) {
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  const spots: Array<[number, number, string]> = [
    [CX + Math.cos(TAU * p) * 340, CY + Math.sin(TAU * p) * 170, cols[0]],
    [CX - Math.cos(TAU * p) * 340, CY - Math.sin(TAU * p) * 170, cols[1]],
  ];
  for (const [x, y, c] of spots) {
    const g = ctx.createRadialGradient(x, y, 0, x, y, 520);
    g.addColorStop(0, c);
    g.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);
  }
  ctx.restore();
}

/** Low-res pixel field rendered offscreen then scaled up smoothly. */
let off: HTMLCanvasElement | null = null;
export function pixelField(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  shade: (u: number, v: number) => [number, number, number],
) {
  if (!off) off = document.createElement("canvas");
  off.width = w;
  off.height = h;
  const octx = off.getContext("2d")!;
  const img = octx.createImageData(w, h);
  const d = img.data;
  let i = 0;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const [r, g, b] = shade(x / w, y / h);
      d[i++] = r;
      d[i++] = g;
      d[i++] = b;
      d[i++] = 255;
    }
  }
  octx.putImageData(img, 0, 0);
  ctx.save();
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(off, 0, 0, W, H);
  ctx.restore();
}

/** HSL -> RGB bytes for pixel fields. h in degrees. */
export function hslRgb(h: number, s: number, l: number): [number, number, number] {
  h = (((h % 360) + 360) % 360) / 360;
  s /= 100;
  l /= 100;
  const f = (n: number) => {
    const k = (n + h * 12) % 12;
    const a = s * Math.min(l, 1 - l);
    return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1))));
  };
  return [f(0), f(8), f(4)];
}

export type DrawFn = (ctx: CanvasRenderingContext2D, p: number) => void;

// Variant system: 5 versions per niche. Each variant differs in palette
// (hue rotation, black stays black for overlay niches), geometry
// (mirror / zoom), phase offset and cycle count, while staying seamless:
// p2 = fract(p*laps + phase) and every draw is periodic in p2.
export const VARIANTS = [
  { hue: 0, sx: 1, sy: 1, scale: 1.0, laps: 1, phase: 0 },
  { hue: 47, sx: -1, sy: 1, scale: 1.05, laps: 1, phase: 0.37 },
  { hue: 94, sx: 1, sy: 1, scale: 1.15, laps: 2, phase: 0.19 },
  { hue: 141, sx: 1, sy: -1, scale: 1.07, laps: 1, phase: 0.53 },
  { hue: 188, sx: -1, sy: -1, scale: 1.22, laps: 2, phase: 0.71 },
];

/** Full-res canvas stage; draws in useEffect([frame]) with delayRender. */
export const Stage: React.FC<{ draw: DrawFn; variant?: number; upright?: boolean }> = ({ draw, variant = 0, upright = false }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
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
      const v = VARIANTS[variant % VARIANTS.length];
      const p = frame / durationInFrames;
      ctx.translate(CX, CY);
      // Upright (gravity) scenes must never flip Y: V4 mirrors X instead,
      // V5 keeps mirror X only. Hue/phase/scale/laps still differentiate.
      const sx = upright && variant % VARIANTS.length === 3 ? -1 : v.sx;
      const sy = upright ? 1 : v.sy;
      ctx.scale(sx * v.scale, sy * v.scale);
      ctx.translate(-CX, -CY);
      drawRef.current(ctx, fract(p * v.laps + v.phase));
    }
    continueRender(handle);
  }, [frame, durationInFrames, scale, variant, upright]);
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      <canvas
        ref={ref}
        width={W * scale}
        height={H * scale}
        style={{
          position: "absolute", inset: 0, width: W, height: H,
          // CSS filter on the element: compositor applies once per frame,
          // far cheaper than ctx.filter per draw op at 4K.
          filter: VARIANTS[variant % VARIANTS.length].hue
            ? `hue-rotate(${VARIANTS[variant % VARIANTS.length].hue}deg) saturate(1.07)`
            : undefined,
        }}
      />
    </AbsoluteFill>
  );
};

export const comp = (draw: DrawFn, variant = 0, upright = false): React.FC => {
  const C: React.FC = () => <Stage draw={draw} variant={variant} upright={upright} />;
  return C;
};
