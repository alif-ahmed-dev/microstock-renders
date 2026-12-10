// BokehField — template port of the proven Dec 9 bokeh family
// (P39–P43, remotion-47merge/src/P3*.tsx). Blurred glowing dots in
// flowing wave rows, bright white-gold cores, deep saturated base.
// Seed drives geometry: dot count (30–46), row count (3–5), wave
// amplitude/frequency, hero dot positions, palette. Palettes are the
// proven P39–P43 sets (gold, multicolour, cyan, pink-gold).

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { GRAIN, edgeFade } from "./loop47";
import { cycleCount, glowScale, pickPaletteByHue, resolveBackground } from "./props";
import { pick, range, rangeInt, rngFor } from "./seed";
import type { TemplateProps } from "./types";

interface BokehPalette {
  name: string;
  /** Dominant hue of the glow — Slice 22: accentHue picks the nearest set. */
  hue: number;
  sky: string;
  hues: string[];
  core: string;
  glow: string; // "r,g,b" for the back glow + hero
  heroCore: string;
}

const PALETTES: BokehPalette[] = [
  {
    name: "gold",
    hue: 45,
    sky: "linear-gradient(180deg, #140d00 0%, #3a2400 45%, #241500 75%, #0d0700 100%)",
    hues: ["#FFC21A", "#FF8A00", "#FFE14D", "#FFB700"],
    core: "#FFF6D8",
    glow: "255,194,26",
    heroCore: "#FFE14D",
  },
  {
    name: "multicolour",
    hue: 168,
    sky: "linear-gradient(180deg, #0a0024 0%, #1e0050 45%, #002a3a 78%, #05001a 100%)",
    hues: ["#00E5C8", "#A64DFF", "#FFFFFF", "#00E5C8", "#A64DFF"],
    core: "#FFFFFF",
    glow: "0,229,200",
    heroCore: "#A64DFF",
  },
  {
    name: "cyan",
    hue: 190,
    sky: "linear-gradient(180deg, #00141f 0%, #003a52 45%, #002033 78%, #000e18 100%)",
    hues: ["#00FFB3", "#00D5FF", "#00FFB3", "#00D5FF"],
    core: "#EAFDFF",
    glow: "0,213,255",
    heroCore: "#00D5FF",
  },
  {
    name: "pink-gold",
    hue: 335,
    sky: "linear-gradient(180deg, #1f0016 0%, #4d0033 45%, #2b0a1e 78%, #12000c 100%)",
    hues: ["#FFC21A", "#FF4D9D", "#FFE14D", "#FF4D9D"],
    core: "#FFF6D8",
    glow: "255,77,157",
    heroCore: "#FFC21A",
  },
];

type Dot = { x: number; row: number; r: number; hue: string; ph: number; k: number; hero: boolean };

interface BokehParams {
  palette: BokehPalette;
  dots: Dot[];
  rowY: number[];
  waveAmp: number;
  waveFreq: number;
  heroX: number;
  heroY: number;
}

const deriveParams = (seed: number, density = 1, accentHue?: number, speed?: number): BokehParams => {
  const rand = rngFor(seed);
  // The pick always runs so the rand stream (and the geometry) is
  // identical to before; accentHue only chooses between proven sets.
  const pickedPalette = pick(rand, PALETTES);
  const palette =
    accentHue !== undefined
      ? pickPaletteByHue(PALETTES, accentHue)
      : pickedPalette;
  const rows = rangeInt(rand, 3, 5);
  const rowY = Array.from({ length: rows }, (_, i) =>
    Math.round(110 + (i * 480) / Math.max(1, rows - 1) + range(rand, -24, 24)),
  );
  const count = Math.max(
    24,
    Math.min(52, Math.round(rangeInt(rand, 30, 46) * density)),
  );
  const heroA = rangeInt(rand, 0, count - 1);
  const heroB = rangeInt(rand, 0, count - 1);
  const dots: Dot[] = Array.from({ length: count }, (_, i) => ({
    x: 40 + rand() * 1200,
    row: Math.floor(rand() * rows),
    r: 14 + rand() * 42,
    hue: palette.hues[Math.floor(rand() * palette.hues.length)],
    ph: rand() * Math.PI * 2,
    k: cycleCount(1 + Math.floor(rand() * 2), speed),
    hero: i === heroA || i === heroB,
  }));
  return {
    palette,
    dots,
    rowY,
    waveAmp: range(rand, 26, 44),
    waveFreq: pick(rand, [3, 4, 5]),
    heroX: rangeInt(rand, 560, 720),
    heroY: rangeInt(rand, 300, 380),
  };
};

export const BokehField: React.FC<TemplateProps> = ({ seed, density, speed, accentHue, background, glow }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(
    () => deriveParams(seed, density ?? 1, accentHue, speed),
    [seed, density, accentHue, speed],
  );
  const { palette, dots, rowY, waveAmp, waveFreq, heroX, heroY } = params;
  // Slice 22 — glow strength: 1 at the studio default (0.45).
  const gs = glowScale(glow);

  return (
    <AbsoluteFill style={{ background: resolveBackground(background, palette.sky), overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 220 + Math.cos(2 * Math.PI * p) * 60, top: 120, width: 840, height: 480, borderRadius: "50%", background: `radial-gradient(circle, rgba(${palette.glow},${(0.35 * gs).toFixed(3)}) 0%, rgba(${palette.glow},${(0.12 * gs).toFixed(3)}) 55%, rgba(0,0,0,0) 70%)`, filter: "blur(55px)" }} />
      {dots.map((b, i) => {
        const wave = Math.sin((b.x / 1280) * Math.PI * waveFreq + 2 * Math.PI * b.k * p + b.ph) * waveAmp;
        const y = rowY[b.row] + wave;
        const x = b.x + Math.sin(2 * Math.PI * p + b.ph) * 26;
        const pulse = 0.6 + 0.4 * (0.5 + 0.5 * Math.sin(2 * Math.PI * b.k * p + b.ph));
        const op = pulse * edgeFade(x, y);
        const s = 1 + 0.12 * Math.sin(2 * Math.PI * b.k * p + b.ph);
        return (
          <div key={i} style={{ position: "absolute", left: x - b.r, top: y - b.r, width: b.r * 2, height: b.r * 2, borderRadius: "50%", background: `radial-gradient(circle, ${palette.core} 0%, ${b.hue} 30%, ${b.hue}55 58%, rgba(0,0,0,0) 72%)`, boxShadow: `0 0 ${b.hero ? 34 : 20}px ${b.hue}99`, opacity: op, transform: `scale(${s})`, border: b.hero ? `2px solid ${palette.core}` : "none" }} />
        );
      })}
      {/* Hero large crisp bokeh, centre */}
      <div style={{ position: "absolute", left: heroX - 62 + Math.sin(2 * Math.PI * p) * 30, top: heroY - 62, width: 124, height: 124, borderRadius: "50%", background: `radial-gradient(circle, #FFFFFF 0%, ${palette.heroCore} 26%, rgba(${palette.glow},${(0.6 * gs).toFixed(3)}) 55%, rgba(0,0,0,0) 72%)`, boxShadow: `0 0 44px rgba(${palette.glow},${(0.9 * gs).toFixed(3)})`, border: "2px solid rgba(255,255,255,0.9)", opacity: 0.95 }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.07, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
