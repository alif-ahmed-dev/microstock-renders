// DataRain — template port of the proven Dec 9 DataRain comp
// (remotion-47merge/src/DataRain.tsx, test preview 1 v2).
// Falling code streams, HUD feel. Seed drives geometry + motion:
// column count, trail length, hero column, scan sweeps, palette.
// Two renders with different seeds differ in geometry/motion, never
// palette only. Loop: every value is a pure function of p = frame / 600
// with whole cycle counts; frame 600 == frame 0.

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { cycleCount, glowScale, pickPaletteByHue, resolveBackground } from "./props";
import { pick, rangeInt, rngFor } from "./seed";
import type { TemplateProps } from "./types";

const CHARS = "01<>[]{}#$%&*+=/\\|01ABCDEFXYZ0189";

interface Palette {
  name: string;
  /** Dominant hue of the mid colour — Slice 22: accentHue picks the nearest set. */
  hue: number;
  head: string;
  mid: string;
  tail: string;
  glow: string; // "r,g,b" for rgba() glows
  glowSoft: string;
}

// Palettes proven in DataRainVariants (Dec 9): head/mid/trail per variant.
const PALETTES: Palette[] = [
  { name: "cyan", hue: 187, head: "#EAFDFF", mid: "#00E5FF", tail: "#00D8C8", glow: "0,229,255", glowSoft: "0,255,200" },
  { name: "green", hue: 140, head: "#EFFFF0", mid: "#00FF66", tail: "#00E676", glow: "0,255,102", glowSoft: "0,255,150" },
  { name: "blue", hue: 205, head: "#EAF4FF", mid: "#33B8FF", tail: "#2E7FFF", glow: "51,184,255", glowSoft: "0,213,255" },
  { name: "purple", hue: 275, head: "#F5EAFF", mid: "#C07DFF", tail: "#9D4DFF", glow: "192,125,255", glowSoft: "166,77,255" },
  { name: "red", hue: 350, head: "#FFECEE", mid: "#FF5566", tail: "#FF3355", glow: "255,85,102", glowSoft: "255,51,85" },
];

type Col = {
  x: number;
  k: number; // whole falls per loop: 1 or 2
  phase: number;
  glyphs: string[];
  flick: number;
  bright: boolean; // hero column
};

interface RainParams {
  cols: number;
  colW: number;
  lineH: number;
  trail: number;
  scanSweeps: number;
  palette: Palette;
  columns: Col[];
}

const deriveParams = (seed: number, density = 1, accentHue?: number, speed?: number): RainParams => {
  const rand = rngFor(seed);
  const cols = Math.max(
    24,
    Math.min(56, Math.round(rangeInt(rand, 32, 48) * density)),
  );
  const trail = rangeInt(rand, 12, 20);
  const heroCol = rangeInt(rand, 0, cols - 1);
  // Slice 22 — speed scales whole cycle counts only (loop seam survives).
  const scanSweeps = cycleCount(pick(rand, [1, 2, 3]), speed);
  // The pick always runs so the rand stream (and the geometry) is
  // identical to before; accentHue only chooses between proven sets.
  const pickedPalette = pick(rand, PALETTES);
  const palette =
    accentHue !== undefined
      ? pickPaletteByHue(PALETTES, accentHue)
      : pickedPalette;
  const colW = 1280 / cols;
  const lineH = 28;
  const columns: Col[] = [];
  for (let i = 0; i < cols; i++) {
    const glyphs: string[] = [];
    for (let j = 0; j < trail; j++) {
      glyphs.push(CHARS[Math.floor(rand() * CHARS.length)]);
    }
    columns.push({
      x: i * colW + 6,
      k: cycleCount(1 + Math.floor(rand() * 2), speed),
      phase: rand(),
      glyphs,
      flick: rand() * Math.PI * 2,
      bright: i === heroCol,
    });
  }
  return { cols, colW, lineH, trail, scanSweeps, palette, columns };
};

const Corner = ({
  top,
  left,
  color,
}: {
  top?: number;
  left?: number;
  color: string;
}) => (
  <div
    style={{
      position: "absolute",
      top,
      left,
      right: left === undefined ? 26 : undefined,
      bottom: top === undefined ? 26 : undefined,
      width: 34,
      height: 34,
      borderTop: top !== undefined ? `3px solid ${color}` : undefined,
      borderBottom: top === undefined ? `3px solid ${color}` : undefined,
      borderLeft: left !== undefined ? `3px solid ${color}` : undefined,
      borderRight: left === undefined ? `3px solid ${color}` : undefined,
    }}
  />
);

export const DataRain: React.FC<TemplateProps> = ({ seed, density, speed, accentHue, background, glow }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(
    () => deriveParams(seed, density ?? 1, accentHue, speed),
    [seed, density, accentHue, speed],
  );
  const { colW, lineH, trail, scanSweeps, palette, columns } = params;
  // Slice 22 — glow strength: 1 at the studio default (0.45).
  const gs = glowScale(glow);

  // Scanline: whole sweeps per loop, phase-offset so it never sits on the top edge.
  const scanY = ((p * scanSweeps + 0.25) % 1) * 720;

  // Drifting back-glow field (whole-cycle circular drift).
  const glowX = Math.cos(2 * Math.PI * p) * 90;
  const glowY = Math.sin(2 * Math.PI * p) * 50;

  return (
    <AbsoluteFill style={{ backgroundColor: resolveBackground(background, "#000000"), overflow: "hidden" }}>
      {/* LAYER 1 — drifting glow field (the moving background) */}
      <div
        style={{
          position: "absolute",
          left: 320 + glowX,
          top: 120 + glowY,
          width: 780,
          height: 580,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${palette.glow},${(0.5 * gs).toFixed(3)}) 0%, rgba(${palette.glowSoft},${(0.2 * gs).toFixed(3)}) 45%, rgba(0,0,0,0) 70%)`,
          filter: "blur(60px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 760 - glowX,
          top: 380 - glowY,
          width: 420,
          height: 320,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${palette.glowSoft},${(0.44 * gs).toFixed(3)}) 0%, rgba(${palette.glow},${(0.16 * gs).toFixed(3)}) 50%, rgba(0,0,0,0) 70%)`,
          filter: "blur(54px)",
        }}
      />

      {/* LAYER 1b — bottom pool glow: streams arrive here and dissolve */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 648,
          width: 1280,
          height: 72,
          background: `linear-gradient(180deg, rgba(${palette.glow},0) 0%, rgba(${palette.glow},${(0.1 * gs).toFixed(3)}) 100%)`,
        }}
      />

      {/* LAYER 2 — falling code columns */}
      {columns.map((c, i) => {
        const travel = 720 + trail * lineH;
        const headY = ((c.phase + p * c.k) % 1) * travel - trail * lineH;
        const flick = 0.75 + 0.25 * Math.sin(2 * Math.PI * 2 * p + c.flick);
        return (
          <div key={`col-${i}`} style={{ position: "absolute", left: c.x, top: 0 }}>
            {c.glyphs.map((g, j) => {
              const y = headY - j * lineH;
              const isHead = j === 0;
              // Trail fades upward; hero column is brighter + thicker.
              const fade = isHead ? 1 : Math.max(0.25, 0.88 - j * 0.05);
              // BOTTOM FLOW (v2 fix): glyphs dissolve over the last ~180px
              // instead of vanishing hard at the edge.
              const bottomFade = Math.min(1, Math.max(0, (740 - y) / 180));
              const op = fade * flick * (c.bright ? 1 : 0.92) * bottomFade;
              return (
                <div
                  key={`g-${j}`}
                  style={{
                    position: "absolute",
                    left: 0,
                    top: y,
                    width: colW,
                    fontFamily: "'DejaVu Sans Mono', monospace",
                    fontSize: c.bright ? 30 : 26,
                    fontWeight: isHead ? 700 : 400,
                    lineHeight: `${lineH}px`,
                    color: isHead
                      ? palette.head
                      : j < 3
                        ? palette.mid
                        : palette.tail,
                    opacity: op,
                    textShadow: isHead
                      ? `0 0 14px rgba(${palette.glow},1), 0 0 30px rgba(${palette.glow},0.7)`
                      : c.bright
                        ? `0 0 8px rgba(${palette.glow},0.8)`
                        : "none",
                  }}
                >
                  {g}
                </div>
              );
            })}
            {/* Hero column head glow */}
            {c.bright && (
              <div
                style={{
                  position: "absolute",
                  left: -8,
                  top: headY - 10,
                  width: 56,
                  height: 56,
                  borderRadius: "50%",
                  background: `radial-gradient(circle, rgba(${palette.glow},0.85) 0%, rgba(${palette.glow},0.15) 55%, rgba(0,0,0,0) 75%)`,
                  filter: "blur(6px)",
                  opacity:
                    0.9 * Math.min(1, Math.max(0, (740 - headY) / 180)),
                }}
              />
            )}
          </div>
        );
      })}

      {/* LAYER 3 — HUD scanline (loop-safe) */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: scanY,
          width: 1280,
          height: 3,
          background: `linear-gradient(90deg, rgba(${palette.glow},0) 0%, rgba(${palette.glow},0.85) 20%, rgba(${palette.glowSoft},0.85) 80%, rgba(${palette.glow},0) 100%)`,
          boxShadow: `0 0 18px 4px rgba(${palette.glow},0.55)`,
          opacity: 0.75,
        }}
      />

      {/* LAYER 4 — HUD corner brackets */}
      <Corner top={26} left={26} color={`rgba(${palette.glow},0.75)`} />
      <Corner top={26} color={`rgba(${palette.glow},0.75)`} />
      <Corner left={26} color={`rgba(${palette.glow},0.75)`} />
      <Corner color={`rgba(${palette.glow},0.75)`} />
    </AbsoluteFill>
  );
};
