/** Shared helpers for builder-E comps P44–P53 (Dec 9, 2026). */

export const TAU = Math.PI * 2;

export const mulberry32 = (seed: number) => {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

export const clamp = (v: number, lo: number, hi: number) =>
  Math.min(hi, Math.max(lo, v));

/** Smooth 0→1 ramp over [a,b]. */
export const ramp = (v: number, a: number, b: number) =>
  clamp((v - a) / (b - a), 0, 1);

/** Fade factor for something near a frame edge (1 inside, 0 at the edge). */
export const edgeFade = (x: number, y: number, w: number, h: number, m: number) =>
  ramp(x, 0, m) *
  ramp(w - x, 0, m) *
  ramp(y, 0, m) *
  ramp(h - y, 0, m);

export const polar = (cx: number, cy: number, r: number, deg: number) => {
  const rad = ((deg - 90) * Math.PI) / 180;
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
};

/** SVG arc path from startDeg to endDeg (degrees, 0 = top, clockwise). */
export const arcPath = (
  cx: number,
  cy: number,
  r: number,
  startDeg: number,
  endDeg: number,
) => {
  const s = polar(cx, cy, r, startDeg);
  const e = polar(cx, cy, r, endDeg);
  const large = endDeg - startDeg > 180 ? 1 : 0;
  return `M ${s.x.toFixed(1)} ${s.y.toFixed(1)} A ${r} ${r} 0 ${large} 1 ${e.x.toFixed(1)} ${e.y.toFixed(1)}`;
};

/** Soft radial glow blob (div style). */
export const glowBlob = (
  left: number,
  top: number,
  w: number,
  h: number,
  color: string,
  opacity: number,
  blur = 70,
): React.CSSProperties => ({
  position: "absolute",
  left,
  top,
  width: w,
  height: h,
  borderRadius: "50%",
  background: `radial-gradient(circle, ${color} 0%, rgba(0,0,0,0) 70%)`,
  opacity,
  filter: `blur(${blur}px)`,
});

/** Full-frame vignette: edges fall to the bg colour, never hard-clip. */
export const vignette = (color: string): React.CSSProperties => ({
  position: "absolute",
  inset: 0,
  background: `radial-gradient(ellipse 78% 72% at 50% 50%, rgba(0,0,0,0) 55%, ${color} 100%)`,
  pointerEvents: "none",
});
