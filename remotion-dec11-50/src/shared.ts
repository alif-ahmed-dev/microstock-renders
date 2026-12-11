// Shared helpers for the Dec 11 50-preview batch. All motion is a pure
// function of p = frame / durationInFrames with WHOLE cycles only, so
// frame 0 and frame N match exactly (seamless loop).
export const TAU = Math.PI * 2;
export const W = 1280;
export const H = 720;

export function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Deterministic value-noise-ish smooth field from layered sines. */
export function field(x: number, y: number, seed = 0): number {
  return (
    Math.sin(x * 1.7 + seed) * 0.5 +
    Math.sin(y * 2.3 - seed * 1.3) * 0.3 +
    Math.sin((x + y) * 1.1 + seed * 2.1) * 0.2
  );
}

export const GRAIN =
  "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23n)' opacity='0.55'/%3E%3C/svg%3E\")";

export const MASK_X =
  "linear-gradient(90deg, transparent 0%, black 14%, black 86%, transparent 100%)";

/** hsl string helper */
export const hsl = (h: number, s: number, l: number, a = 1) =>
  `hsla(${((h % 360) + 360) % 360}, ${s}%, ${l}%, ${a})`;
