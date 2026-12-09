import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { mulberry32, GRAIN } from "./Loop47";
/**
 * P35 PURPLE-PINK aurora curtains. TRUE aurora construction (ref: Adobe Stock aurora borealis
 * stock video — vertical curtains / wavy ribbons rising from the horizon,
 * tops curling + fading into a dark starry sky, bottoms anchored at a
 * horizon glow). NOT horizontal bands: each curtain is an SVG ribbon whose
 * left/right edges are sine-wavy in y and drift with whole-cycle time
 * undulation; width tapers toward the top so the top curls away and fades.
 * One hero curtain (brightest, centre-left), the rest dimmer. Loop:
 * p = frame/600, whole cycles only. Grain: fixed static SVG dither.
 */
const HORIZON = 618;
const rand = mulberry32(3502);
const STARS = Array.from({ length: 90 }, () => ({
  x: rand() * 1280, y: rand() * 470, r: 0.8 + rand() * 2.2,
  ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 3),
}));
type Curtain = { cx: number; w: number; top: number; sp: number; ph: number; sway: number; curl: number; hero: boolean; rays: number[] };
const CURTAINS: Curtain[] = [
  { cx: 480, w: 260, top: 80, sp: 1, ph: 0.6, sway: 34, curl: -70, hero: true, rays: [-0.55, -0.2, 0.15, 0.5] },
  { cx: 130, w: 210, top: 190, sp: 2, ph: 2.0, sway: 26, curl: 55, hero: false, rays: [-0.4, 0.1, 0.45] },
  { cx: 810, w: 190, top: 140, sp: 1, ph: 3.1, sway: 30, curl: -60, hero: false, rays: [-0.5, 0.0, 0.4] },
  { cx: 1070, w: 220, top: 240, sp: 2, ph: 4.4, sway: 22, curl: 70, hero: false, rays: [-0.3, 0.25] },
  { cx: 650, w: 150, top: 270, sp: 1, ph: 0.9, sway: 20, curl: -45, hero: false, rays: [-0.2, 0.3] },
];
const PAL = { deep: "#8b2be2", mid: "#c44dff", bright: "#ff5ec8", core: "#ffd6f2", accent: "#ff7ad9" };

/** Centre x of curtain c at height fraction t (0 = top, 1 = horizon). */
const centreAt = (c: Curtain, t: number, p: number): number => {
  const drift = Math.sin(2 * Math.PI * c.sp * p + c.ph) * c.sway;
  const curl = c.curl * Math.pow(1 - t, 2);
  const wave =
    26 * Math.sin(2 * Math.PI * p + t * 5.2 + c.ph) +
    14 * Math.sin(4 * Math.PI * p + t * 9.0 + c.ph * 1.7);
  return c.cx + drift + curl + wave;
};
/** Half-width at height fraction t: narrow at the curling top, wide at the base. */
const halfAt = (c: Curtain, t: number, scale: number): number =>
  (c.w * scale * 0.5) * (0.08 + 0.92 * Math.pow(t, 0.7));

const curtainPath = (c: Curtain, p: number, scale: number): string => {
  const N = 22;
  let left = "";
  let right = "";
  for (let i = 0; i <= N; i++) {
    const t = i / N;
    const y = c.top + t * (HORIZON - c.top);
    const cx = centreAt(c, t, p);
    const hw = halfAt(c, t, scale);
    left += `${i === 0 ? "M" : "L"}${(cx - hw).toFixed(1)},${y.toFixed(1)} `;
    right = `L${(cx + hw).toFixed(1)},${y.toFixed(1)} ` + right;
  }
  return (left + right + "Z").trim();
};

const rayPath = (c: Curtain, p: number, off: number): string => {
  const N = 14;
  let d = "";
  for (let i = 0; i <= N; i++) {
    const t = i / N;
    const y = c.top + 12 + t * (HORIZON - c.top - 12);
    const cx = centreAt(c, t, p) + off * halfAt(c, t, 1) * 0.9;
    d += `${i === 0 ? "M" : "L"}${cx.toFixed(1)},${y.toFixed(1)} `;
  }
  return d.trim();
};

export const P35AuroraPurplePink: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  return (
    <AbsoluteFill style={{
      background: `linear-gradient(180deg, #0c0118 0%, #1c0330 52%, #2a0440 80%, #2a0440 100%)`,
      overflow: "hidden",
    }}>
      {/* Twinkling stars, upper sky only */}
      {STARS.map((s, i) => (
        <div key={i} style={{
          position: "absolute", left: s.x, top: s.y, width: s.r * 2, height: s.r * 2,
          borderRadius: "50%", background: "#FFFFFF",
          opacity: 0.3 + 0.6 * (0.5 + 0.5 * Math.sin(2 * Math.PI * s.k * p + s.ph)),
          boxShadow: "0 0 6px rgba(255,255,255,0.8)",
        }} />
      ))}
      {/* Soft glow behind the hero curtain (localised, not a band) */}
      <div style={{
        position: "absolute", left: 220, top: 180, width: 560, height: 460, borderRadius: "50%",
        background: `radial-gradient(ellipse, rgba(214,77,255,0.5) 0%, rgba(0,0,0,0) 70%)`,
        filter: "blur(40px)",
      }} />
      {/* Curtains */}
      <svg width="1280" height="720" viewBox="0 0 1280 720" style={{ position: "absolute", inset: 0 }}>
        <defs>
          <filter id="blur14" x="-40%" y="-40%" width="180%" height="180%">
            <feGaussianBlur stdDeviation="14" />
          </filter>
          {CURTAINS.map((c, i) => (
            <linearGradient key={`g${i}`} id={`g${i}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={PAL.deep} stopOpacity="0" />
              <stop offset="22%" stopColor={PAL.mid} stopOpacity="0.5" />
              <stop offset="50%" stopColor={PAL.mid} stopOpacity="0.85" />
              <stop offset="75%" stopColor={PAL.bright} stopOpacity="0.95" />
              <stop offset="92%" stopColor={PAL.bright} stopOpacity="1" />
              <stop offset="100%" stopColor={PAL.core} stopOpacity="1" />
            </linearGradient>
          ))}
          {CURTAINS.map((c, i) => (
            <linearGradient key={`gc${i}`} id={`gc${i}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={PAL.core} stopOpacity="0" />
              <stop offset="35%" stopColor={PAL.bright} stopOpacity="0.55" />
              <stop offset="70%" stopColor={PAL.core} stopOpacity="0.9" />
              <stop offset="100%" stopColor="#FFFFFF" stopOpacity="1" />
            </linearGradient>
          ))}
        </defs>
        {CURTAINS.map((c, i) => (
          <g key={i}>
            <path d={curtainPath(c, p, 1.4)} fill={`url(#g${i})`} opacity="0.5" filter="url(#blur14)" />
            <path d={curtainPath(c, p, 1)} fill={`url(#g${i})`} opacity={c.hero ? 0.95 : 0.8} />
            <path d={curtainPath(c, p, 0.42)} fill={`url(#gc${i})`} opacity={c.hero ? 0.95 : 0.75} />
            {c.rays.map((off, j) => (
              <path key={j} d={rayPath(c, p, off)} fill="none" stroke={PAL.bright}
                strokeWidth={c.hero ? 6 : 4} strokeLinecap="round"
                opacity={0.28 + 0.22 * Math.sin(2 * Math.PI * c.sp * p + c.ph + off * 4)} />
            ))}
          </g>
        ))}
      </svg>
      {/* Horizon glow band (soft, anchored at the curtain bases) */}
      <div style={{
        position: "absolute", left: 0, right: 0, top: 540, height: 150,
        background: `radial-gradient(ellipse 62% 100% at 42% 100%, rgba(214,77,255,0.5) 0%, rgba(0,0,0,0) 70%)`,
        filter: "blur(18px)",
      }} />
      {/* Dark ground silhouette below the horizon */}
      <div style={{
        position: "absolute", left: 0, right: 0, top: HORIZON, height: 102,
        background: `linear-gradient(180deg, #2a0440 0%, #08010f 100%)`,
      }} />
      {/* Fixed static dither grain — same every frame, never flickers */}
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.09, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
