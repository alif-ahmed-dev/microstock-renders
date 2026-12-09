// Shared helpers for P34-P43 (builder D). Seeded RNG, static grain, edge fade.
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
// FIXED static dither grain — same every frame, never flickers.
export const GRAIN =
  "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix type='saturate' values='0'/></filter><rect width='240' height='240' filter='url(%23n)' opacity='0.5'/></svg>\")";
export const edgeFade = (x: number, y: number) => {
  const fx = Math.min(1, Math.min(x, 1280 - x) / 110 + 0.15);
  const fy = Math.min(1, Math.min(y, 720 - y) / 90 + 0.15);
  return Math.min(1, Math.min(fx, fy));
};
export const MASK_X =
  "linear-gradient(90deg, transparent 0%, black 12%, black 88%, transparent 100%)";
