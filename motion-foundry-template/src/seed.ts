// Seeded derivation helpers for the Motion Foundry template library.
// Every template derives its geometry/motion from (seed, props) through
// these helpers only — never Math.random, never Date.now. Same seed +
// same props = byte-identical frames (Remotion determinism).
// Shared low-level helpers live in ./seed47.ts (mulberry32, clamp, ramp,
// polar, arcPath, glowBlob, vignette) and ./loop47.ts (GRAIN, MASK_X).

import { mulberry32 } from "./seed47";

/** One RNG stream per template instance, seeded by the render seed. */
export const rngFor = (seed: number) => mulberry32(seed | 0);

/** Pick one element of an array with the seeded RNG. */
export function pick<T>(rand: () => number, arr: readonly T[]): T {
  return arr[Math.floor(rand() * arr.length)];
}

/** Seeded float in [lo, hi). */
export function range(rand: () => number, lo: number, hi: number): number {
  return lo + rand() * (hi - lo);
}

/** Seeded integer in [lo, hi] inclusive. */
export function rangeInt(
  rand: () => number,
  lo: number,
  hi: number,
): number {
  return lo + Math.floor(rand() * (hi - lo + 1));
}

/**
 * Normalise a caller-supplied seed. The dispatch contract sends seed as a
 * string; the workflow merges it into props as a number. Non-finite values
 * fall back to 0 (a valid seed — mulberry32(0) is a real stream).
 */
export function resolveSeed(value: unknown): number {
  const n = typeof value === "number" ? value : Number(value);
  return Number.isFinite(n) ? Math.trunc(n) : 0;
}
