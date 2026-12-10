// Honeycomb — template port of the proven Dec 9 P51 comp
// (remotion-47merge/src/P51Honeycomb.tsx). Teal hex grid with a radiating
// pulse wave: hexes light up as the front passes, centre hex stays lit.
// Seed drives geometry: hex cell size, pulse origin, expansions per loop.
// Palette stays teal (proven) with a cyan variant — geometry differs
// regardless of palette.

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { clamp, glowBlob, ramp, vignette } from "./seed47";
import { cycleCount, glowScale, resolveBackground } from "./props";
import { pick, rngFor } from "./seed";
import type { TemplateProps } from "./types";

const BG = "#00100E";

const hexPoints = (cx: number, cy: number, r: number) => {
  const pts: string[] = [];
  for (let i = 0; i < 6; i++) {
    const a = (Math.PI / 180) * (60 * i - 30);
    pts.push(`${(cx + r * Math.cos(a)).toFixed(1)},${(cy + r * Math.sin(a)).toFixed(1)}`);
  }
  return pts.join(" ");
};

type Hex = { cx: number; cy: number; d: number };

interface HoneyParams {
  cell: number;
  originX: number;
  originY: number;
  expansions: number;
  cyan: boolean;
  hexes: Hex[];
}

const deriveParams = (seed: number, density = 1, accentHue?: number, speed?: number): HoneyParams => {
  const rand = rngFor(seed);
  // Slice 22 — density scales the cell size (denser = smaller cells =
  // more hexes); at density 1 the pick is exactly as before.
  const cell = Math.max(
    36,
    Math.min(72, Math.round(pick(rand, [44, 52, 60]) / density)),
  );
  const origin = pick(rand, [
    { x: 640, y: 360 },
    { x: 480, y: 300 },
    { x: 800, y: 420 },
    { x: 640, y: 250 },
  ]);
  // Slice 22 — speed scales whole cycle counts only (loop seam survives).
  const expansions = cycleCount(pick(rand, [2, 3, 4]), speed);
  // The roll always runs so the rand stream (and the geometry) is
  // identical to before; accentHue only chooses between the two proven
  // variants (teal ~160, cyan ~187).
  const cyanRoll = rand();
  const hueDist = (a: number, b: number) =>
    Math.min(Math.abs(a - b), 360 - Math.abs(a - b));
  const cyan =
    accentHue !== undefined
      ? hueDist(accentHue, 187) < hueDist(accentHue, 160)
      : cyanRoll > 0.5;
  const DX = Math.sqrt(3) * cell;
  const DY = 1.5 * cell;
  const hexes: Hex[] = [];
  let row = 0;
  for (let y = -cell; y < 720 + cell; y += DY, row++) {
    for (let x = -cell; x < 1280 + cell; x += DX) {
      const cx = x + (row % 2 === 1 ? DX / 2 : 0);
      const cy = y;
      const d = Math.hypot(cx - origin.x, cy - origin.y);
      hexes.push({ cx, cy, d });
    }
  }
  return { cell, originX: origin.x, originY: origin.y, expansions, cyan, hexes };
};

export const Honeycomb: React.FC<TemplateProps> = ({ seed, density, speed, accentHue, background, glow }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(
    () => deriveParams(seed, density ?? 1, accentHue, speed),
    [seed, density, accentHue, speed],
  );
  // Slice 22 — glow strength: 1 at the studio default (0.45).
  const gs = glowScale(glow);
  // Slice 22 — the prompt's background wins over the template's own.
  const bg = resolveBackground(background, BG);
  const { cell, expansions, cyan, hexes } = params;

  // Pulse front: whole expansions per loop, max radius ~740.
  const front = ((p * expansions) % 1) * 740;
  const litCol = cyan ? "0,229,255" : "0,255,200";
  const litHex = cyan ? "#B8F6FF" : "#7CFFDF";
  const darkFill = "#00231E";
  const darkStroke = cyan ? "#00B8D8" : "#00C8A0";

  return (
    <AbsoluteFill style={{ backgroundColor: bg, overflow: "hidden" }}>
      <div style={glowBlob(400, 130, 500, 440, `rgba(${litCol},${(0.2 * gs).toFixed(3)})`, 1, 90)} />
      <div style={glowBlob(820, 400, 380, 300, `rgba(${litCol},${(0.14 * gs).toFixed(3)})`, 1, 70)} />

      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        {hexes.map((h, i) => {
          // Gaussian band around the travelling front.
          const band = Math.exp(-Math.pow((h.d - front) / 55, 2));
          const centre = clamp(1 - h.d / 130, 0, 1); // hero centre stays lit
          const lit = clamp(band + centre * 0.85, 0, 1);
          // Fade hexes near the frame edges.
          const edge =
            ramp(h.cx, 0, 70) *
            ramp(1280 - h.cx, 0, 70) *
            ramp(h.cy, 0, 70) *
            ramp(720 - h.cy, 0, 70);
          const fill = lit > 0.55 ? `rgba(${litCol},${(0.28 * lit).toFixed(2)})` : darkFill;
          const stroke = lit > 0.55 ? litHex : darkStroke;
          return (
            <polygon
              key={i}
              points={hexPoints(h.cx, h.cy, cell - 3)}
              fill={fill}
              stroke={stroke}
              strokeWidth={lit > 0.55 ? 3 : 2}
              opacity={0.35 + 0.65 * edge * (0.45 + 0.55 * lit)}
              style={
                lit > 0.7
                  ? { filter: `drop-shadow(0 0 8px rgba(${litCol},${(0.8 * gs).toFixed(3)}))` }
                  : undefined
              }
            />
          );
        })}
      </svg>

      <div style={vignette(bg)} />
    </AbsoluteFill>
  );
};
