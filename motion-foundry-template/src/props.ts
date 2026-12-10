// Shared TemplateProps helpers (Slice 22 — preview == export).
//
// The studio sends hue/energy/complexity/glow/background with every
// dispatch; these helpers apply them to the 4K render the same way the
// live canvas applies them, so what the customer previews is what the
// export renders. Two invariants:
//
// 1. At studio defaults (speed 1, density 1, glow 0.45, no background,
//    no hues) every template renders EXACTLY as before — the helpers are
//    identity at the defaults.
// 2. The loop seam always survives: speed only ever scales WHOLE cycle
//    counts (cycleCount), never a raw phase, so frame N == frame 0.

/** Studio default glow (0.45): at this value glow layers render exactly as designed. */
export const GLOW_DEFAULT = 0.45;

/**
 * Scale factor for glow-layer alphas: 1 at the studio default, 0 with
 * no glow, up to 2×. Multiply the layer's designed alpha by this.
 */
export function glowScale(glow?: number): number {
  if (glow === undefined || !Number.isFinite(glow)) return 1;
  return Math.max(0, Math.min(2, glow / GLOW_DEFAULT));
}

/**
 * Whole-cycle count scaled by speed: the count stays an integer, so
 * the loop still joins seamlessly (frame N == frame 0).
 */
export function cycleCount(base: number, speed?: number): number {
  if (speed === undefined || !Number.isFinite(speed)) return base;
  return Math.max(1, Math.round(base * speed));
}

/** Background override: props.background wins; otherwise the template's own background. */
export function resolveBackground(
  propsBackground: string | undefined,
  fallback: string
): string {
  return propsBackground ?? fallback;
}

/**
 * Pick the palette whose dominant hue is nearest (circular distance)
 * to the requested hue. The palette itself stays a proven set — the
 * hue only chooses between sets, never recolors one.
 */
export function pickPaletteByHue<T extends { hue: number }>(
  palettes: readonly T[],
  hue: number
): T {
  let best = palettes[0];
  let bestD = Infinity;
  for (const p of palettes) {
    const d = Math.min(Math.abs(p.hue - hue), 360 - Math.abs(p.hue - hue));
    if (d < bestD) {
      bestD = d;
      best = p;
    }
  }
  return best;
}

function hexToHsl(hex: string): [number, number, number] {
  const r = parseInt(hex.slice(1, 3), 16) / 255;
  const g = parseInt(hex.slice(3, 5), 16) / 255;
  const b = parseInt(hex.slice(5, 7), 16) / 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const l = (max + min) / 2;
  if (max === min) return [0, 0, l];
  const d = max - min;
  const s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
  let h = 0;
  if (max === r) h = ((g - b) / d + (g < b ? 6 : 0)) * 60;
  else if (max === g) h = ((b - r) / d + 2) * 60;
  else h = ((r - g) / d + 4) * 60;
  return [h, s, l];
}

function hslToHex(h: number, s: number, l: number): string {
  const c = (1 - Math.abs(2 * l - 1)) * s;
  const x = c * (1 - Math.abs(((h / 60) % 2) - 1));
  const m = l - c / 2;
  let r = 0;
  let g = 0;
  let b = 0;
  if (h < 60) [r, g, b] = [c, x, 0];
  else if (h < 120) [r, g, b] = [x, c, 0];
  else if (h < 180) [r, g, b] = [0, c, x];
  else if (h < 240) [r, g, b] = [0, x, c];
  else if (h < 300) [r, g, b] = [x, 0, c];
  else [r, g, b] = [c, 0, x];
  const to = (v: number) =>
    Math.round((v + m) * 255)
      .toString(16)
      .padStart(2, "0");
  return `#${to(r)}${to(g)}${to(b)}`.toUpperCase();
}

/**
 * Shift a #rrggbb colour's hue to `hue`, keeping saturation and
 * lightness. No hue → the colour unchanged. Used for fixed-hue
 * templates (KaleidoMandala gold, Starfield gold stars) where there
 * is no palette set to choose from.
 */
export function shiftHexHue(hex: string, hue?: number): string {
  if (hue === undefined || !Number.isFinite(hue)) return hex;
  const [, s, l] = hexToHsl(hex);
  return hslToHex(((hue % 360) + 360) % 360, s, l);
}

/** Shift an "r,g,b" colour's hue to `hue`. No hue → unchanged. */
export function shiftRgbHue(rgb: string, hue?: number): string {
  if (hue === undefined || !Number.isFinite(hue)) return rgb;
  const parts = rgb.split(",").map((v) => Number(v.trim()));
  if (parts.length !== 3 || parts.some((v) => !Number.isFinite(v))) return rgb;
  const hex = `#${parts.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0")).join("")}`;
  const [, s, l] = hexToHsl(hex);
  const shifted = hslToHex(((hue % 360) + 360) % 360, s, l);
  const r = parseInt(shifted.slice(1, 3), 16);
  const g = parseInt(shifted.slice(3, 5), 16);
  const b = parseInt(shifted.slice(5, 7), 16);
  return `${r},${g},${b}`;
}
