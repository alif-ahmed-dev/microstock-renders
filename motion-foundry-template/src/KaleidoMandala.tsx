// KaleidoMandala — template port of the proven Dec 9 KaleidoMandala
// comp (remotion-47merge/src/KaleidoMandala.tsx, test preview 6) +
// the P31–P33 girih fold variants. Gold kaleidoscope mandala morph —
// Islamic geometry, slow rotation + breathing morph. Palette: RICH
// GOLD only, tonal (bright #FFD700, rich #FFB700, deep #C98A1B,
// highlight #FFF3B0). Never pale, never flat.
// Seed drives geometry: fold count (6 / 8 / 10 / 12 — petal, diamond,
// dot and star rings all scale with it), rotation direction, petal
// scale. NO six-point/hexagram stars anywhere — folds only.
//
// Slice 23 — the template is a LATTICE, not a lone medallion: a girih
// tile field of small eight-pointed stars fills the whole frame
// behind the hero (each tile rotating in place, whole turns only),
// plus a warm light band sweeping across once per loop. A prompt for
// an "intricate lattice / star pattern" must preview AND export as a
// pattern filling the frame — the old single medallion on a plain
// field read as one simple star, not the asked design.

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { cycleCount, glowScale, resolveBackground, shiftHexHue, shiftRgbHue } from "./props";
import { pick, rngFor } from "./seed";
import type { TemplateProps } from "./types";

const CX = 640;
const CY = 360;

// N-point star polygon points (outer r1, inner r2) — Rub el Hizb style.
// folds = number of points (6/8/10/12); 2*folds vertices.
const starPoints = (folds: number, rOuter: number, rInner: number): string => {
  const pts: string[] = [];
  for (let k = 0; k < folds * 2; k++) {
    const ang = (k * Math.PI) / folds - Math.PI / 2;
    const r = k % 2 === 0 ? rOuter : rInner;
    pts.push(`${(CX + r * Math.cos(ang)).toFixed(1)},${(CY + r * Math.sin(ang)).toFixed(1)}`);
  }
  return pts.join(" ");
};

// Same star, centred anywhere, rotated by rotationDeg — the girih
// tile field draws one of these per grid cell.
const starPointsAt = (
  cx: number,
  cy: number,
  folds: number,
  rOuter: number,
  rInner: number,
  rotationDeg: number
): string => {
  const rot = (rotationDeg * Math.PI) / 180;
  const pts: string[] = [];
  for (let k = 0; k < folds * 2; k++) {
    const ang = (k * Math.PI) / folds - Math.PI / 2 + rot;
    const r = k % 2 === 0 ? rOuter : rInner;
    pts.push(`${(cx + r * Math.cos(ang)).toFixed(1)},${(cy + r * Math.sin(ang)).toFixed(1)}`);
  }
  return pts.join(" ");
};

// 4-point sparkle points, centred at (x, y) with radius s.
const sparklePoints = (x: number, y: number, s: number): string => {
  const w = s * 0.22;
  return [
    `${x},${y - s}`,
    `${x + w},${y - w}`,
    `${x + s},${y}`,
    `${x + w},${y + w}`,
    `${x},${y + s}`,
    `${x - w},${y + w}`,
    `${x - s},${y}`,
    `${x - w},${y - w}`,
  ].join(" ");
};

// Pointed petal path, tip up, drawn around origin (tip y=-95, base y=40).
const PETAL_PATH = "M 0 -95 C 26 -58, 28 4, 0 40 C -28 4, -26 -58, 0 -95 Z";
// Diamond path around origin.
const DIAMOND_PATH = "M 0 -22 L 15 0 L 0 22 L -15 0 Z";

interface MandalaParams {
  folds: number;
  dir: 1 | -1;
  petalScaleBase: number;
}

const deriveParams = (seed: number, density = 1): MandalaParams => {
  const rand = rngFor(seed);
  // Slice 22 — density nudges the fold count (denser = more points);
  // at density 1 the pick is exactly as before.
  const foldSet =
    density >= 1.25 ? [8, 10, 12] : density <= 0.75 ? [6, 8] : [6, 8, 10, 12];
  return {
    folds: pick(rand, foldSet),
    dir: pick(rand, [1, -1] as const),
    petalScaleBase: 1.08 + rand() * 0.1,
  };
};

export const KaleidoMandala: React.FC<TemplateProps> = ({ seed, density, speed, accentHue, background, glow }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(() => deriveParams(seed, density ?? 1), [seed, density]);
  const { folds, dir, petalScaleBase } = params;
  // Slice 22 — the gold tones shift to accentHue (emerald prompt ->
  // emerald mandala); no hue -> the proven gold, exactly as before.
  const g = {
    highlight: shiftHexHue("#FFF3B0", accentHue),
    bright: shiftHexHue("#FFD700", accentHue),
    rich: shiftHexHue("#FFB700", accentHue),
    deep: shiftHexHue("#C98A1B", accentHue),
    light: shiftHexHue("#FFE27A", accentHue),
    mid: shiftHexHue("#FFC21C", accentHue),
    backRgb: shiftRgbHue("255,183,0", accentHue),
    coreLightRgb: shiftRgbHue("255,243,176", accentHue),
    coreBrightRgb: shiftRgbHue("255,215,0", accentHue),
  };
  // Slice 22 — glow strength: 1 at the studio default (0.45).
  const gs = glowScale(glow);

  // Whole-turn rotations (seamless): outer +1 turn, core -1 turn (or reversed).
  // Slice 22 — speed scales whole cycle counts only (loop seam survives).
  const rotOuter = dir * cycleCount(1, speed) * p * 360;
  const rotCore = -dir * cycleCount(1, speed) * p * 360;
  // Breathing morph: petals scale (2 cycles), whole mandala breathes (1 cycle).
  const petalScale = 1 + 0.06 * Math.sin(2 * Math.PI * cycleCount(2, speed) * p);
  const breathe = 1 + 0.02 * Math.sin(2 * Math.PI * cycleCount(1, speed) * p);
  // Centre glow pulses gently (2 cycles, shallow so the gate never dips).
  const glowPulse = 0.9 + 0.1 * Math.sin(2 * Math.PI * cycleCount(2, speed) * p);

  const sparkles = Array.from({ length: folds }, (_, i) => {
    const ang = (i * Math.PI * 2) / folds + Math.PI / folds;
    return {
      x: CX + 252 * Math.cos(ang),
      y: CY + 252 * Math.sin(ang),
      s: 11 + (i % 2) * 4,
      k: 1 + (i % 2),
      phase: (i * Math.PI) / folds,
    };
  });

  // Slice 23 — girih tile field geometry: small eight-pointed stars
  // on a grid covering the whole 1280x720 frame, behind the hero.
  // Tiles near the hero are skipped so the medallion stays clean.
  // Density tightens the grid; each tile rotates in place one whole
  // turn (alternating direction), so the loop seam survives.
  const tileDensity = Math.max(0.5, Math.min(1.5, density ?? 1));
  // Same grid as the canvas preview (minDim 720 × 0.13) so the 4K
  // renders the lattice the customer previewed.
  const tileStep = (720 * 0.13) / tileDensity;
  const tileR = tileStep * 0.42;
  const tileCols = Math.ceil(1280 / tileStep) + 1;
  const tileRows = Math.ceil(720 / tileStep) + 1;
  const tileX0 = CX - ((tileCols - 1) * tileStep) / 2;
  const tileY0 = CY - ((tileRows - 1) * tileStep) / 2;
  const tileTurn = cycleCount(1, speed) * p * 360;
  const tiles: Array<{ x: number; y: number; rot: number; even: boolean }> = [];
  for (let gy = 0; gy < tileRows; gy++) {
    for (let gx = 0; gx < tileCols; gx++) {
      const x = tileX0 + gx * tileStep;
      const y = tileY0 + gy * tileStep;
      const dx = x - CX;
      const dy = y - CY;
      if (dx * dx + dy * dy < 380 * 380) continue;
      tiles.push({
        x,
        y,
        rot: ((gx + gy) % 2 === 0 ? 1 : -1) * tileTurn,
        even: (gx + gy) % 2 === 0,
      });
    }
  }
  // Slice 23 — warm light sweep: a diagonal band crossing the frame
  // once per loop. The band centre travels from x=-410 to x=1690
  // (frame centre 640 at p=0.5) so its visible edge clears every
  // frame corner at both ends (checked against the -28° tilt) —
  // p=0 and p=1 are both invisible, so the loop seam survives.
  const sweepX = 490 + (p - 0.5) * 2100;

  return (
    <AbsoluteFill style={{ backgroundColor: resolveBackground(background, "#000000"), overflow: "hidden" }}>
      {/* LAYER 1 — faint warm back glow behind the mandala (depth only) */}
      <div
        style={{
          position: "absolute",
          left: CX - 380,
          top: CY - 380,
          width: 760,
          height: 760,
          borderRadius: "50%",
          background:
            `radial-gradient(circle, rgba(${g.backRgb},${(0.12 * gs).toFixed(3)}) 0%, rgba(${g.backRgb},${(0.04 * gs).toFixed(3)}) 45%, rgba(0,0,0,0) 70%)`,
          filter: "blur(30px)",
          opacity: glowPulse,
        }}
      />

      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ position: "absolute", left: 0, top: 0 }}
      >
        <defs>
          <radialGradient id="goldCore" cx="50%" cy="42%" r="65%">
            <stop offset="0%" stopColor={g.highlight} />
            <stop offset="45%" stopColor={g.bright} />
            <stop offset="80%" stopColor={g.rich} />
            <stop offset="100%" stopColor={g.deep} />
          </radialGradient>
          <linearGradient id="goldPetal" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor={g.light} />
            <stop offset="55%" stopColor={g.mid} />
            <stop offset="100%" stopColor={g.deep} />
          </linearGradient>
          <radialGradient id="goldDisc" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor={g.rich} stopOpacity={(0.12 * gs).toFixed(3)} />
            <stop offset="60%" stopColor={g.rich} stopOpacity={(0.05 * gs).toFixed(3)} />
            <stop offset="100%" stopColor={g.rich} stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* Slice 23 — girih tile field behind the hero: the lattice */}
        <g>
          {tiles.map((t, i) => (
            <polygon
              key={`tile-${i}`}
              points={starPointsAt(t.x, t.y, folds, tileR, tileR * 0.62, t.rot)}
              fill={t.even ? g.rich : 'none'}
              fillOpacity={t.even ? 0.14 : 0}
              stroke={g.light}
              strokeWidth={1}
              opacity={0.6}
            />
          ))}
        </g>

        {/* Whole mandala breathes (1 cycle) */}
        <g transform={`translate(${CX} ${CY}) scale(${breathe.toFixed(4)}) translate(${-CX} ${-CY})`}>
          {/* Soft gold disc behind the mandala — lifts lit% + lum, warm halo */}
          <circle cx={CX} cy={CY} r={350} fill="url(#goldDisc)" />
          {/* Outer thin circles (static — circles show no rotation) */}
          <circle cx={CX} cy={CY} r={348} fill="none" stroke={g.light} strokeWidth={2} opacity={0.55} />
          <circle cx={CX} cy={CY} r={314} fill="none" stroke={g.rich} strokeWidth={1.5} opacity={0.4} />

          {/* Dot ring at R=314 */}
          {Array.from({ length: folds * 2 + 4 }).map((_, i) => {
            const ang = (i * Math.PI * 2) / (folds * 2 + 4);
            return (
              <circle
                key={`dot-${i}`}
                cx={CX + 314 * Math.cos(ang)}
                cy={CY + 314 * Math.sin(ang)}
                r={i % 2 === 0 ? 5 : 3.5}
                fill={i % 2 === 0 ? g.bright : g.light}
                opacity={0.9}
              />
            );
          })}

          {/* Diamond ring at R=292 — rotates, counter to petals */}
          <g transform={`rotate(${rotOuter.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: folds * 2 }).map((_, i) => {
              const ang = (i * Math.PI) / folds;
              const x = CX + 292 * Math.cos(ang);
              const y = CY + 292 * Math.sin(ang);
              return (
                <path
                  key={`dia-${i}`}
                  d={DIAMOND_PATH}
                  transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${((ang * 180) / Math.PI + 90).toFixed(1)})`}
                  fill={i % 2 === 0 ? g.rich : g.bright}
                  stroke={g.light}
                  strokeWidth={1}
                  opacity={0.95}
                />
              );
            })}
          </g>

          {/* Twinkling sparkles at R=252 (between petals) */}
          {sparkles.map((s, i) => {
            const tw = 0.35 + 0.65 * Math.abs(Math.sin(2 * Math.PI * s.k * p + s.phase));
            return (
              <polygon
                key={`spk-${i}`}
                points={sparklePoints(s.x, s.y, s.s)}
                fill={g.highlight}
                opacity={tw}
              />
            );
          })}

          {/* Petal ring — pointed petals at R=205, breathing scale, rotating */}
          <g transform={`rotate(${rotOuter.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: folds }).map((_, i) => {
              const ang = (i * Math.PI * 2) / folds;
              const x = CX + 205 * Math.cos(ang);
              const y = CY + 205 * Math.sin(ang);
              return (
                <g
                  key={`petal-${i}`}
                  transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${((ang * 180) / Math.PI + 90).toFixed(1)}) scale(${(petalScaleBase * petalScale).toFixed(4)})`}
                >
                  <path d={PETAL_PATH} fill="url(#goldPetal)" stroke={g.light} strokeWidth={1.5} />
                  {/* Petal inner vein */}
                  <path
                    d="M 0 -78 L 0 26"
                    stroke={g.highlight}
                    strokeWidth={2}
                    opacity={0.7}
                    fill="none"
                  />
                </g>
              );
            })}
          </g>

          {/* Inner dot ring at R=126 */}
          {Array.from({ length: folds }).map((_, i) => {
            const ang = (i * Math.PI * 2) / folds + Math.PI / folds;
            return (
              <circle
                key={`idot-${i}`}
                cx={CX + 126 * Math.cos(ang)}
                cy={CY + 126 * Math.sin(ang)}
                r={7}
                fill={g.bright}
                stroke={g.highlight}
                strokeWidth={1}
              />
            );
          })}
          <circle cx={CX} cy={CY} r={126} fill="none" stroke={g.rich} strokeWidth={1.5} opacity={0.5} />
          {/* Annulus bands — fill the gaps, lift lit% */}
          <circle cx={CX} cy={CY} r={170} fill="none" stroke={g.rich} strokeWidth={8} opacity={0.45} />
          <circle cx={CX} cy={CY} r={60} fill="none" stroke={g.bright} strokeWidth={5} opacity={0.5} />

          {/* CORE — N-point star, counter-rotates */}
          <g transform={`rotate(${rotCore.toFixed(2)} ${CX} ${CY})`}>
            <polygon points={starPoints(folds, 92, 36)} fill="url(#goldCore)" stroke={g.highlight} strokeWidth={2} />
            <polygon points={starPoints(folds, 50, 20)} fill={g.deep} stroke={g.bright} strokeWidth={1.5} />
          </g>

          {/* Bright centre dot — the only strong glow source */}
          <circle cx={CX} cy={CY} r={11} fill="#FFFFFF" />
          <circle
            cx={CX}
            cy={CY}
            r={11}
            fill="none"
            stroke={g.bright}
            strokeWidth={2}
            opacity={0.8}
          />
        </g>
      </svg>

      {/* Slice 23 — warm light sweep across the tiles, once per loop */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          width: 1280,
          height: 720,
          overflow: "hidden",
          pointerEvents: "none",
        }}
      >
        <div
          style={{
            position: "absolute",
            left: sweepX,
            top: -400,
            width: 300,
            height: 1520,
            transform: "rotate(-28deg)",
            transformOrigin: "150px 760px",
            background:
              "linear-gradient(90deg, rgba(255,244,200,0) 0%, rgba(255,244,200,0.14) 50%, rgba(255,244,200,0) 100%)",
          }}
        />
      </div>

      {/* Centre glow overlay (HTML, above SVG — tight, motivated by the core) */}
      <div
        style={{
          position: "absolute",
          left: CX - 60,
          top: CY - 60,
          width: 120,
          height: 120,
          borderRadius: "50%",
          background:
            `radial-gradient(circle, rgba(${g.coreLightRgb},${(0.55 * gs).toFixed(3)}) 0%, rgba(${g.coreBrightRgb},${(0.18 * gs).toFixed(3)}) 45%, rgba(0,0,0,0) 70%)`,
          filter: "blur(6px)",
          opacity: glowPulse,
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};
