// KaleidoMandala — template port of the proven Dec 9 KaleidoMandala
// comp (remotion-47merge/src/KaleidoMandala.tsx, test preview 6) +
// the P31–P33 girih fold variants. Gold kaleidoscope mandala morph —
// Islamic geometry, slow rotation + breathing morph. Palette: RICH
// GOLD only, tonal (bright #FFD700, rich #FFB700, deep #C98A1B,
// highlight #FFF3B0). Never pale, never flat.
// Seed drives geometry: fold count (6 / 8 / 10 / 12 — petal, diamond,
// dot and star rings all scale with it), rotation direction, petal
// scale. NO six-point/hexagram stars anywhere — folds only.

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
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

const deriveParams = (seed: number): MandalaParams => {
  const rand = rngFor(seed);
  return {
    folds: pick(rand, [6, 8, 10, 12]),
    dir: pick(rand, [1, -1] as const),
    petalScaleBase: 1.08 + rand() * 0.1,
  };
};

export const KaleidoMandala: React.FC<TemplateProps> = ({ seed }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(() => deriveParams(seed), [seed]);
  const { folds, dir, petalScaleBase } = params;

  // Whole-turn rotations (seamless): outer +1 turn, core -1 turn (or reversed).
  const rotOuter = dir * p * 360;
  const rotCore = -dir * p * 360;
  // Breathing morph: petals scale (2 cycles), whole mandala breathes (1 cycle).
  const petalScale = 1 + 0.06 * Math.sin(2 * Math.PI * 2 * p);
  const breathe = 1 + 0.02 * Math.sin(2 * Math.PI * p);
  // Centre glow pulses gently (2 cycles, shallow so the gate never dips).
  const glowPulse = 0.9 + 0.1 * Math.sin(2 * Math.PI * 2 * p);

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

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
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
            "radial-gradient(circle, rgba(255,183,0,0.12) 0%, rgba(255,183,0,0.04) 45%, rgba(0,0,0,0) 70%)",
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
            <stop offset="0%" stopColor="#FFF3B0" />
            <stop offset="45%" stopColor="#FFD700" />
            <stop offset="80%" stopColor="#FFB700" />
            <stop offset="100%" stopColor="#C98A1B" />
          </radialGradient>
          <linearGradient id="goldPetal" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#FFE27A" />
            <stop offset="55%" stopColor="#FFC21C" />
            <stop offset="100%" stopColor="#C98A1B" />
          </linearGradient>
          <radialGradient id="goldDisc" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFB700" stopOpacity="0.12" />
            <stop offset="60%" stopColor="#FFB700" stopOpacity="0.05" />
            <stop offset="100%" stopColor="#FFB700" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* Whole mandala breathes (1 cycle) */}
        <g transform={`translate(${CX} ${CY}) scale(${breathe.toFixed(4)}) translate(${-CX} ${-CY})`}>
          {/* Soft gold disc behind the mandala — lifts lit% + lum, warm halo */}
          <circle cx={CX} cy={CY} r={350} fill="url(#goldDisc)" />
          {/* Outer thin circles (static — circles show no rotation) */}
          <circle cx={CX} cy={CY} r={348} fill="none" stroke="#FFE27A" strokeWidth={2} opacity={0.55} />
          <circle cx={CX} cy={CY} r={314} fill="none" stroke="#FFB700" strokeWidth={1.5} opacity={0.4} />

          {/* Dot ring at R=314 */}
          {Array.from({ length: folds * 2 + 4 }).map((_, i) => {
            const ang = (i * Math.PI * 2) / (folds * 2 + 4);
            return (
              <circle
                key={`dot-${i}`}
                cx={CX + 314 * Math.cos(ang)}
                cy={CY + 314 * Math.sin(ang)}
                r={i % 2 === 0 ? 5 : 3.5}
                fill={i % 2 === 0 ? "#FFD700" : "#FFE27A"}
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
                  fill={i % 2 === 0 ? "#FFB700" : "#FFD700"}
                  stroke="#FFE27A"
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
                fill="#FFF3B0"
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
                  <path d={PETAL_PATH} fill="url(#goldPetal)" stroke="#FFE27A" strokeWidth={1.5} />
                  {/* Petal inner vein */}
                  <path
                    d="M 0 -78 L 0 26"
                    stroke="#FFF3B0"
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
                fill="#FFD700"
                stroke="#FFF3B0"
                strokeWidth={1}
              />
            );
          })}
          <circle cx={CX} cy={CY} r={126} fill="none" stroke="#FFB700" strokeWidth={1.5} opacity={0.5} />
          {/* Annulus bands — fill the gaps, lift lit% */}
          <circle cx={CX} cy={CY} r={170} fill="none" stroke="#FFB700" strokeWidth={8} opacity={0.45} />
          <circle cx={CX} cy={CY} r={60} fill="none" stroke="#FFD700" strokeWidth={5} opacity={0.5} />

          {/* CORE — N-point star, counter-rotates */}
          <g transform={`rotate(${rotCore.toFixed(2)} ${CX} ${CY})`}>
            <polygon points={starPoints(folds, 92, 36)} fill="url(#goldCore)" stroke="#FFF3B0" strokeWidth={2} />
            <polygon points={starPoints(folds, 50, 20)} fill="#C98A1B" stroke="#FFD700" strokeWidth={1.5} />
          </g>

          {/* Bright centre dot — the only strong glow source */}
          <circle cx={CX} cy={CY} r={11} fill="#FFFFFF" />
          <circle
            cx={CX}
            cy={CY}
            r={11}
            fill="none"
            stroke="#FFD700"
            strokeWidth={2}
            opacity={0.8}
          />
        </g>
      </svg>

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
            "radial-gradient(circle, rgba(255,243,176,0.55) 0%, rgba(255,215,0,0.18) 45%, rgba(0,0,0,0) 70%)",
          filter: "blur(6px)",
          opacity: glowPulse,
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};
