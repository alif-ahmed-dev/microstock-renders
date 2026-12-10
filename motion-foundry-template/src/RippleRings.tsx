// RippleRings — template port of the proven Dec 9 RippleRings comp
// (remotion-47merge/src/RippleRings.tsx, test preview 4). Dual-source
// expanding concentric rings (sonar / radio-wave style): bright CRISP
// ring edges, rings fade as they grow, dark background.
// Seed drives geometry: source count (1–3) + positions, rings per
// source, max radius, sparkle count, palette. Palette stays teal/cyan
// (proven) with a blue variant — geometry differs regardless.

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { cycleCount, glowScale, pickPaletteByHue, resolveBackground } from "./props";
import { pick, range, rangeInt, rngFor } from "./seed";
import type { TemplateProps } from "./types";

interface RipplePalette {
  /** Dominant hue of the first hue — Slice 22: accentHue picks the nearest set. */
  hue: number;
  hues: string[]; // "r,g,b" pairs, one per source (cycled)
  core: string;
}

const PALETTES: RipplePalette[] = [
  { hue: 165, hues: ["0,229,192", "0,216,255"], core: "#C8FFF4" },
  { hue: 200, hues: ["0,180,255", "120,120,255"], core: "#D8E8FF" },
];

type Source = { x: number; y: number; hue: string; offset: number };
type Spark = { x: number; y: number; r: number; k: number; phase: number };

interface RippleParams {
  sources: Source[];
  ringsPerSource: number;
  maxR: number;
  minR: number;
  sparks: Spark[];
  palette: RipplePalette;
}

const deriveParams = (seed: number, density = 1, accentHue?: number, speed?: number): RippleParams => {
  const rand = rngFor(seed);
  // The pick always runs so the rand stream (and the geometry) is
  // identical to before; accentHue only chooses between proven sets.
  const pickedPalette = pick(rand, PALETTES);
  const palette =
    accentHue !== undefined
      ? pickPaletteByHue(PALETTES, accentHue)
      : pickedPalette;
  const sourceCount = rangeInt(rand, 1, 3);
  const sources: Source[] = [];
  // Sources spread horizontally with a minimum separation.
  const slots = [300, 640, 980];
  for (let i = 0; i < sourceCount; i++) {
    sources.push({
      x: slots[i] + range(rand, -70, 70),
      y: rangeInt(rand, 300, 420),
      hue: palette.hues[i % palette.hues.length],
      offset: (i / Math.max(1, sourceCount)) % 1,
    });
  }
  const sparkCount = Math.max(
    8,
    Math.min(22, Math.round(rangeInt(rand, 10, 18) * density)),
  );
  const sparks: Spark[] = Array.from({ length: sparkCount }, () => ({
    x: 120 + rand() * 1040,
    y: 90 + rand() * 540,
    r: 1.5 + rand() * 2.5,
    k: cycleCount(1 + Math.floor(rand() * 2), speed),
    phase: rand() * Math.PI * 2,
  }));
  return {
    sources,
    // Slice 22 — the ring count IS the whole-cycle count: one
    // expansion per ring per loop, so speed scales it directly.
    ringsPerSource: cycleCount(rangeInt(rand, 6, 10), speed),
    maxR: rangeInt(rand, 560, 720),
    minR: 40,
    sparks,
    palette,
  };
};

export const RippleRings: React.FC<TemplateProps> = ({ seed, density, speed, accentHue, background, glow }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(
    () => deriveParams(seed, density ?? 1, accentHue, speed),
    [seed, density, accentHue, speed],
  );
  const { sources, ringsPerSource, maxR, minR, sparks, palette } = params;
  // Slice 22 — glow strength: 1 at the studio default (0.45).
  const gs = glowScale(glow);

  // Back glow blobs drift in whole-cycle circles (the moving background).
  const blobX = Math.cos(2 * Math.PI * p) * 70;
  const blobY = Math.sin(2 * Math.PI * p) * 46;

  return (
    <AbsoluteFill style={{ backgroundColor: resolveBackground(background, "#000000"), overflow: "hidden" }}>
      {/* LAYER 1 — drifting back glow (moving background, low + soft) */}
      <div
        style={{
          position: "absolute",
          left: 240 + blobX,
          top: 330 + blobY,
          width: 560,
          height: 420,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${palette.hues[0]},${(0.26 * gs).toFixed(3)}) 0%, rgba(${palette.hues[0]},${(0.08 * gs).toFixed(3)}) 50%, rgba(0,0,0,0) 70%)`,
          filter: "blur(24px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 640 - blobX,
          top: 300 - blobY,
          width: 520,
          height: 400,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${palette.hues[1 % palette.hues.length]},${(0.26 * gs).toFixed(3)}) 0%, rgba(${palette.hues[1 % palette.hues.length]},${(0.08 * gs).toFixed(3)}) 50%, rgba(0,0,0,0) 70%)`,
          filter: "blur(24px)",
        }}
      />

      {/* LAYER 2 — expanding rings from each source */}
      {sources.map((s, si) =>
        Array.from({ length: ringsPerSource }).map((_, i) => {
          // phase 0..1 across the loop; seamless: p=0 and p=1 give the same set.
          const phase = (((p * ringsPerSource + i / ringsPerSource + s.offset) % 1) + 1) % 1;
          const r = minR + phase * (maxR - minR);
          // Fade OUT as the ring grows — never a hard vanish at the edge.
          const fade = Math.pow(1 - phase, 1.8);
          const op = 0.95 * fade;
          const w = 7 - 3 * phase; // stroke thins as the ring expands
          return (
            <div key={`ring-${si}-${i}`}>
              {/* Soft underlay — faint body so the ring reads + lifts lit% */}
              <div
                style={{
                  position: "absolute",
                  left: s.x - r,
                  top: s.y - r,
                  width: r * 2,
                  height: r * 2,
                  borderRadius: "50%",
                  border: `22px solid rgba(${s.hue},${(0.24 * fade).toFixed(3)})`,
                  opacity: op,
                }}
              />
              {/* Sharp core — the defined crisp ring */}
              <div
                style={{
                  position: "absolute",
                  left: s.x - r,
                  top: s.y - r,
                  width: r * 2,
                  height: r * 2,
                  borderRadius: "50%",
                  border: `${w.toFixed(1)}px solid rgba(${s.hue},1)`,
                  filter: "blur(1px)",
                  opacity: op,
                  boxShadow: `0 0 10px 2px rgba(${s.hue},${(0.55 * gs).toFixed(3)})`,
                }}
              />
            </div>
          );
        }),
      )}

      {/* LAYER 3 — twinkling sparkle dust (whole-cycle twinkle, never pops) */}
      {sparks.map((d, i) => {
        const tw = 0.25 + 0.75 * Math.abs(Math.sin(2 * Math.PI * d.k * p + d.phase));
        return (
          <div
            key={`sp-${i}`}
            style={{
              position: "absolute",
              left: d.x - d.r,
              top: d.y - d.r,
              width: d.r * 2,
              height: d.r * 2,
              borderRadius: "50%",
              backgroundColor: palette.core,
              opacity: tw * 0.85,
              boxShadow: `0 0 6px 2px rgba(${palette.hues[0]},${(0.8 * gs).toFixed(3)})`,
            }}
          />
        );
      })}

      {/* LAYER 4 — HERO: the source cores (only motivated glow) */}
      {sources.map((s, si) => {
        // Core pulses in sync with ring emission.
        const pulse = 1 + 0.18 * Math.sin(2 * Math.PI * ringsPerSource * p + si * Math.PI);
        return (
          <div key={`core-${si}`}>
            <div
              style={{
                position: "absolute",
                left: s.x - 26 * pulse,
                top: s.y - 26 * pulse,
                width: 52 * pulse,
                height: 52 * pulse,
                borderRadius: "50%",
                background:
                  "radial-gradient(circle, #FFFFFF 0%, #C8FFF4 45%, rgba(0,229,192,0.9) 100%)",
                boxShadow: `0 0 36px 12px rgba(${s.hue},${(0.85 * gs).toFixed(3)}), 0 0 70px 22px rgba(${s.hue},${(0.3 * gs).toFixed(3)})`,
              }}
            />
            <div
              style={{
                position: "absolute",
                left: s.x - 44,
                top: s.y - 44,
                width: 88,
                height: 88,
                borderRadius: "50%",
                border: `2px solid rgba(${s.hue},0.75)`,
                opacity: 0.55 + 0.25 * Math.sin(2 * Math.PI * ringsPerSource * p + si * Math.PI),
              }}
            />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
