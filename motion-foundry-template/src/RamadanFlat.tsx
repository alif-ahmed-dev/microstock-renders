// RamadanFlat — template port of the proven Dec 9 RamadanFlat v2 comp
// (remotion-47merge/src/RamadanFlat.tsx). Flat 2D Ramadan motion:
// one large pointed (ogee) arch hero with empty dark interior (copy
// space), small slender fanoos lanterns on the left, small slim crescent,
// sparse 8-point stars, deep teal wall + rich gold only.
// Seed drives geometry: lantern count/positions/sizes, crescent size +
// position, star count/positions, arch width/apex. Palette stays gold +
// teal (proven reference grammar).

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { cycleCount, glowScale, shiftHexHue, shiftRgbHue } from "./props";
import { range, rangeInt, rngFor } from "./seed";
import type { TemplateProps } from "./types";

// Slice 22 — the gold tones shifted to accentHue (no hue -> the proven
// gold, exactly as before). Threaded through the subcomponents as `hue`.
const goldTones = (hue?: number) => ({
  bright: shiftHexHue("#FFD21A", hue),
  light: shiftHexHue("#FFE066", hue),
  mid: shiftHexHue("#FFC21A", hue),
  deep: shiftHexHue("#E08E00", hue),
  band: shiftHexHue("#C88A00", hue),
  finial: shiftHexHue("#F5A300", hue),
  core: shiftHexHue("#FFF6C8", hue),
  star: shiftHexHue("#FFE9A8", hue),
  brightRgb: shiftRgbHue("255,210,26", hue),
  crescentRgb: shiftRgbHue("255,194,26", hue),
  sparkleRgb: shiftRgbHue("255,233,168", hue),
});

type Star = { x: number; y: number; r: number; k: number; phase: number };
type Lantern = { x: number; w: number; h: number; chain: number; k: number; phase: number };

interface RamadanParams {
  stars: Star[];
  lanterns: Lantern[];
  crescentX: number;
  crescentY: number;
  crescentSize: number;
  halfW: number;
  apexY: number;
}

const deriveParams = (seed: number, density = 1, speed?: number): RamadanParams => {
  const rand = rngFor(seed);
  const stars: Star[] = [];
  // Sparse, mostly upper right (reference layout) + a few on the left.
  const spots: Array<[number, number]> = [
    [980, 90], [1090, 130], [1180, 80], [1030, 210], [1150, 250],
    [960, 320], [1220, 170], [1080, 330], [340, 420], [140, 330],
    [520, 90], [700, 70], [1240, 420], [60, 480], [900, 60],
  ];
  spots.forEach(([x, y]) => {
    stars.push({
      x: x + range(rand, -24, 24),
      y: y + range(rand, -18, 18),
      r: 5 + rand() * 8,
      k: cycleCount(1 + Math.floor(rand() * 3), speed),
      phase: rand() * Math.PI * 2,
    });
  });
  const extra = Math.max(8, Math.round(rangeInt(rand, 18, 30) * density));
  for (let i = 0; i < extra; i++) {
    stars.push({
      x: 40 + rand() * 1200,
      y: 30 + rand() * 420,
      r: 1.2 + rand() * 2.2,
      k: 1 + Math.floor(rand() * 3),
      phase: rand() * Math.PI * 2,
    });
  }
  const lanternCount = rangeInt(rand, 2, 4);
  const lanterns: Lantern[] = Array.from({ length: lanternCount }, (_, i) => ({
    x: 60 + (i * 200) / Math.max(1, lanternCount - 1) + range(rand, -18, 18),
    w: rangeInt(rand, 36, 54),
    h: rangeInt(rand, 72, 102),
    chain: rangeInt(rand, 50, 150),
    k: cycleCount(1 + Math.floor(rand() * 2), speed),
    phase: rand() * Math.PI * 2,
  }));
  return {
    stars,
    lanterns,
    crescentX: rangeInt(rand, 250, 310),
    crescentY: rangeInt(rand, 130, 180),
    crescentSize: rangeInt(rand, 92, 128),
    halfW: rangeInt(rand, 240, 280),
    apexY: rangeInt(rand, 56, 76),
  };
};

/** Proper small fanoos lantern as SVG: ring, domed cap, arched windows, finial. */
const Fanoos = ({ w, h, glow, hue, gs = 1 }: { w: number; h: number; glow: number; hue?: number; gs?: number }) => {
  const g = goldTones(hue);
  return (
  <svg
    width={w}
    height={h}
    viewBox="0 0 60 116"
    style={{ filter: `drop-shadow(0 0 ${10 * glow}px rgba(${g.brightRgb},${(0.75 * gs).toFixed(3)}))` }}
  >
    <defs>
      <linearGradient id="fanoosGold" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor={g.light} />
        <stop offset="55%" stopColor={g.mid} />
        <stop offset="100%" stopColor={g.deep} />
      </linearGradient>
    </defs>
    {/* Hanging ring */}
    <circle cx="30" cy="5" r="3.5" fill="none" stroke={g.bright} strokeWidth="2" />
    {/* Domed cap */}
    <path d="M16,26 Q30,6 44,26 Z" fill="url(#fanoosGold)" />
    {/* Cap band */}
    <rect x="14" y="26" width="32" height="6" rx="2" fill={g.band} />
    {/* Body */}
    <path
      d="M14,32 L46,32 L46,80 Q46,90 36,90 L24,90 Q14,90 14,80 Z"
      fill="url(#fanoosGold)"
    />
    {/* Pointed-arch windows — bright warm core */}
    <path d="M18,68 L18,46 Q18,40 21,36 Q24,40 24,46 L24,68 Z" fill={g.core} />
    <path d="M27,68 L27,46 Q27,40 30,36 Q33,40 33,46 L33,68 Z" fill={g.core} />
    <path d="M36,68 L36,46 Q36,40 39,36 Q42,40 42,46 L42,68 Z" fill={g.core} />
    {/* Ribs between windows */}
    <line x1="25.5" y1="34" x2="25.5" y2="88" stroke="rgba(140,80,0,0.5)" strokeWidth="1.2" />
    <line x1="34.5" y1="34" x2="34.5" y2="88" stroke="rgba(140,80,0,0.5)" strokeWidth="1.2" />
    {/* Bottom finial */}
    <polygon points="30,90 34,97 30,104 26,97" fill={g.finial} />
    <circle cx="30" cy="109" r="2.5" fill={g.bright} />
  </svg>
  );
};

/** Slim crescent — tight drop-shadow glow ONLY, no background blob (v1 defect). */
const Crescent = ({ size, glow, hue, gs = 1 }: { size: number; glow: number; hue?: number; gs?: number }) => {
  const g = goldTones(hue);
  return (
  <svg
    width={size}
    height={size}
    viewBox="0 0 120 120"
    style={{ filter: `drop-shadow(0 0 ${12 * glow}px rgba(${g.crescentRgb},${(0.85 * gs).toFixed(3)}))` }}
  >
    <defs>
      <mask id="crescentCut2">
        <rect width="120" height="120" fill="white" />
        <circle cx="78" cy="46" r="37" fill="black" />
      </mask>
      <radialGradient id="goldGrad2" cx="38%" cy="38%" r="75%">
        <stop offset="0%" stopColor={g.light} />
        <stop offset="55%" stopColor={g.mid} />
        <stop offset="100%" stopColor={g.finial} />
      </radialGradient>
    </defs>
    <circle cx="60" cy="60" r="40" fill="url(#goldGrad2)" mask="url(#crescentCut2)" />
  </svg>
  );
};

/** Eight-pointed star (two rotated squares). */
const EightStar = ({ size, glow, hue, gs = 1 }: { size: number; glow: number; hue?: number; gs?: number }) => {
  const g = goldTones(hue);
  return (
  <svg
    width={size}
    height={size}
    viewBox="0 0 100 100"
    style={{ filter: `drop-shadow(0 0 ${8 * glow}px rgba(${g.brightRgb},${(0.9 * gs).toFixed(3)}))` }}
  >
    <polygon points="50,2 60,40 98,50 60,60 50,98 40,60 2,50 40,40" fill={g.bright} />
    <polygon
      points="50,14 57,43 86,50 57,57 50,86 43,57 14,50 43,43"
      fill={g.core}
    />
  </svg>
  );
};

/** Four-point sparkle star. */
const Sparkle = ({ size, glow, hue, gs = 1 }: { size: number; glow: number; hue?: number; gs?: number }) => {
  const g = goldTones(hue);
  return (
  <svg
    width={size}
    height={size}
    viewBox="0 0 100 100"
    style={{ filter: `drop-shadow(0 0 ${8 * glow}px rgba(${g.sparkleRgb},${(0.9 * gs).toFixed(3)}))` }}
  >
    <polygon points="50,0 62,38 100,50 62,62 50,100 38,62 0,50 38,38" fill={g.star} />
  </svg>
  );
};

export const RamadanFlat: React.FC<TemplateProps> = ({ seed, density, speed, accentHue, background, glow }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(
    () => deriveParams(seed, density ?? 1, speed),
    [seed, density, speed],
  );
  // Slice 22 — the gold tones for this render.
  const g = goldTones(accentHue);
  // Slice 22 — glow strength: 1 at the studio default (0.45).
  const gs = glowScale(glow);
  const { stars, lanterns, crescentX, crescentY, crescentSize, halfW, apexY } =
    params;

  const crescentGlow = 0.92 + 0.08 * Math.cos(2 * Math.PI * cycleCount(2, speed) * p);
  const lanternGlow = 0.85 + 0.15 * Math.sin(2 * Math.PI * cycleCount(1, speed) * p + 1.2);
  // Arch inner glow breathes very gently (whole cycles).
  const archGlow = 0.9 + 0.1 * Math.sin(2 * Math.PI * cycleCount(1, speed) * p);
  // Faint glow behind the arch drifts slowly (whole-cycle circle).
  const haloX = Math.cos(2 * Math.PI * p) * 40;
  const haloY = Math.sin(2 * Math.PI * p) * 24;

  // Pointed (ogee) arch, parameterised: apex (640, apexY), half-width halfW.
  const outerArch = `M${640 - halfW},652 L${640 - halfW},330 C${640 - halfW},190 ${640 - halfW + 110},110 640,${apexY} C${640 + halfW - 110},110 ${640 + halfW},190 ${640 + halfW},330 L${640 + halfW},652`;
  const innerArch = `M${640 - halfW + 26},652 L${640 - halfW + 26},336 C${640 - halfW + 26},206 ${640 - halfW + 125},132 640,${apexY + 26} C${640 + halfW - 125},132 ${640 + halfW - 26},206 ${640 + halfW - 26},336 L${640 + halfW - 26},652`;

  return (
    <AbsoluteFill
      style={{
        background:
          background ??
          "linear-gradient(180deg, #0D3636 0%, #082830 55%, #06222C 100%)",
        overflow: "hidden",
      }}
    >
      {/* LAYER 0 — faint drifting halo behind the arch (moving background) */}
      <div
        style={{
          position: "absolute",
          left: 340 + haloX,
          top: 60 + haloY,
          width: 640,
          height: 560,
          borderRadius: "50%",
          background:
            `radial-gradient(circle, rgba(0,181,140,${(0.1 * gs).toFixed(3)}) 0%, rgba(0,181,140,${(0.04 * gs).toFixed(3)}) 50%, rgba(0,0,0,0) 70%)`,
          filter: "blur(50px)",
        }}
      />

      {/* LAYER 1 — HERO: large pointed arch, double line, empty dark interior */}
      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ position: "absolute", left: 0, top: 0 }}
      >
        <path
          d={outerArch}
          fill="rgba(4,26,30,0.45)"
          stroke={g.bright}
          strokeWidth="7"
          strokeLinejoin="round"
        />
        <path
          d={innerArch}
          fill="none"
          stroke={`rgba(${g.brightRgb},${0.75 * archGlow + 0.1})`}
          strokeWidth="3"
        />
        {/* Thin gold floor line */}
        <rect x="0" y="650" width="1280" height="3" fill={g.bright} opacity="0.9" />
        <rect x="0" y="653" width="1280" height="14" fill={`rgba(${g.brightRgb},0.08)`} />
      </svg>

      {/* LAYER 2 — twinkling stars (sparse, mostly upper right) */}
      {stars.map((s, i) => {
        const tw = 0.25 + 0.75 * Math.abs(Math.sin(2 * Math.PI * s.k * p + s.phase));
        return (
          <div
            key={`st-${i}`}
            style={{
              position: "absolute",
              left: s.x - s.r,
              top: s.y - s.r,
              width: s.r * 2,
              height: s.r * 2,
              borderRadius: "50%",
              backgroundColor: g.star,
              opacity: tw,
              boxShadow: `0 0 8px 2px rgba(${g.sparkleRgb},${(0.7 * gs).toFixed(3)})`,
            }}
          />
        );
      })}

      {/* LAYER 3 — small slim crescent (left, hanging) + 8-point stars */}
      <div style={{ position: "absolute", left: crescentX, top: crescentY, opacity: crescentGlow }}>
        <Crescent size={crescentSize} glow={crescentGlow} hue={accentHue} gs={gs} />
      </div>
      <div style={{ position: "absolute", left: 1050, top: 300, opacity: crescentGlow }}>
        <EightStar size={40} glow={crescentGlow} hue={accentHue} gs={gs} />
      </div>
      <div style={{ position: "absolute", left: 990, top: 180 }}>
        <Sparkle size={26} glow={0.9} hue={accentHue} gs={gs} />
      </div>
      <div style={{ position: "absolute", left: 1160, top: 330 }}>
        <Sparkle size={20} glow={0.8} hue={accentHue} gs={gs} />
      </div>

      {/* LAYER 4 — small swinging fanoos lanterns (left side) */}
      {lanterns.map((L, i) => {
        const swing = Math.sin(2 * Math.PI * L.k * p + L.phase) * 3;
        return (
          <div
            key={`ln-${i}`}
            style={{
              position: "absolute",
              left: L.x - L.w / 2,
              top: 0,
              width: L.w,
              transformOrigin: "50% 0",
              transform: `rotate(${swing}deg)`,
            }}
          >
            {/* Thin chain */}
            <div
              style={{
                width: 2,
                height: L.chain,
                margin: "0 auto",
                backgroundColor: `rgba(${g.brightRgb},0.9)`,
              }}
            />
            <Fanoos w={L.w} h={L.h} glow={lanternGlow} hue={accentHue} gs={gs} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
