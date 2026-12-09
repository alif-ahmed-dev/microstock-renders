import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * P30 — 8-Fold Gold Mandala, Slow Morph (builder C, Dec 9, 2026).
 * 8-fold gold mandala with a Flower-of-Life ring of overlapping circles,
 * pointed-arch petals that MORPH in length, and an 8-point star core whose
 * inner radius breathes. SLOW rotation: half a turn per loop (differs
 * from existing 06-KaleidoMandala: full-turn petal/diamond rings, no
 * circle ring, no length morph).
 *
 * Reference (Adobe top sellers): #1381361002 "Luxurious kaleidoscope
 * animation gold ornamental effect for wedding invitation background" and
 * PIXTA "Loop symmetrical gold kaleidoscope mandala pattern abstract
 * endless motion design on black background. 4K seamless loop mandala art
 * animation. Luxury golden mandala" — formula: symmetrical gold mandala
 * centred on black, concentric rings of ornamental motifs, slow rotation
 * + gentle morph, rich metallic gold.
 *
 * Lessons applied:
 * - SHARP SVG geometry: crisp strokes, defined shapes, glow only on the
 *   brightest core.
 * - Art from CORRECT geometry: real 8-point star polygons + overlapping
 *   circles, mathematically exact.
 * - Gold is tonal (bright + deep + highlight), not one flat gold.
 * - Morph is slow and whole-cycle: petal length (2 cycles), star inner
 *   radius (2 cycles), whole-mandala breathe (1 cycle).
 *
 * Loop rules: every value is a pure function of p = frame / 600 with whole
 * cycle counts (rotations are multiples of the 45° symmetry angle).
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const CX = 640;
const CY = 360;

// 8-point star polygon points (outer r1, inner r2).
const starPoints = (rOuter: number, rInner: number): string => {
  const pts: string[] = [];
  for (let k = 0; k < 16; k++) {
    const ang = (k * Math.PI) / 8 - Math.PI / 2;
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

// Pointed-arch petal, tip up (tip y=-100, base y=44) — wider arch than 06.
const PETAL_PATH = "M 0 -100 C 34 -62, 36 8, 0 44 C -36 8, -34 -62, 0 -100 Z";

const SPARKLES: { x: number; y: number; s: number; k: number; phase: number }[] = [];
for (let i = 0; i < 8; i++) {
  const ang = (i * Math.PI) / 4 + Math.PI / 8;
  SPARKLES.push({
    x: CX + 258 * Math.cos(ang),
    y: CY + 258 * Math.sin(ang),
    s: 10 + (i % 2) * 4,
    k: 1 + (i % 2),
    phase: (i * Math.PI) / 4,
  });
}

export const P30Mandala8Fold: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // SLOW rotation: half a turn per loop (180° = 4 x 45° symmetry step).
  const rotSlow = p * 180;
  const rotCore = -p * 180;
  // Morph: petal length breathes (2 cycles), core star inner radius (2 cycles).
  const petalMorph = 1 + 0.09 * Math.sin(2 * Math.PI * 2 * p);
  const starInner = 41 + 11 * Math.sin(2 * Math.PI * 2 * p);
  const breathe = 1 + 0.015 * Math.sin(2 * Math.PI * p);
  const glowPulse = 0.9 + 0.1 * Math.sin(2 * Math.PI * 2 * p);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 1 — faint warm back glow behind the mandala */}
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
          <radialGradient id="p30goldCore" cx="50%" cy="42%" r="65%">
            <stop offset="0%" stopColor="#FFF3B0" />
            <stop offset="45%" stopColor="#FFD700" />
            <stop offset="80%" stopColor="#FFB700" />
            <stop offset="100%" stopColor="#C98A1B" />
          </radialGradient>
          <linearGradient id="p30goldPetal" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#FFE27A" />
            <stop offset="55%" stopColor="#FFC21C" />
            <stop offset="100%" stopColor="#C98A1B" />
          </linearGradient>
          <radialGradient id="p30goldDisc" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFB700" stopOpacity="0.12" />
            <stop offset="60%" stopColor="#FFB700" stopOpacity="0.05" />
            <stop offset="100%" stopColor="#FFB700" stopOpacity="0" />
          </radialGradient>
        </defs>

        <g transform={`translate(${CX} ${CY}) scale(${breathe.toFixed(4)}) translate(${-CX} ${-CY})`}>
          <circle cx={CX} cy={CY} r={350} fill="url(#p30goldDisc)" />
          <circle cx={CX} cy={CY} r={348} fill="none" stroke="#FFE27A" strokeWidth={2} opacity={0.55} />
          <circle cx={CX} cy={CY} r={330} fill="none" stroke="#FFB700" strokeWidth={1.5} opacity={0.4} />

          {/* Dot ring at R=330 — 24 dots */}
          {Array.from({ length: 24 }).map((_, i) => {
            const ang = (i * Math.PI) / 12;
            return (
              <circle
                key={`dot-${i}`}
                cx={CX + 330 * Math.cos(ang)}
                cy={CY + 330 * Math.sin(ang)}
                r={i % 2 === 0 ? 5 : 3.5}
                fill={i % 2 === 0 ? "#FFD700" : "#FFE27A"}
                opacity={0.9}
              />
            );
          })}

          {/* Ring of 16 small 8-point stars at R=300 — slow +half turn */}
          <g transform={`rotate(${rotSlow.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 16 }).map((_, i) => {
              const ang = (i * Math.PI) / 8;
              const x = CX + 300 * Math.cos(ang);
              const y = CY + 300 * Math.sin(ang);
              const rO = i % 2 === 0 ? 13 : 9;
              const pts: string[] = [];
              for (let k = 0; k < 16; k++) {
                const a = (k * Math.PI) / 8 - Math.PI / 2;
                const r = k % 2 === 0 ? rO : rO * 0.45;
                pts.push(`${(x + r * Math.cos(a)).toFixed(1)},${(y + r * Math.sin(a)).toFixed(1)}`);
              }
              return (
                <polygon
                  key={`mini-${i}`}
                  points={pts.join(" ")}
                  fill={i % 2 === 0 ? "#FFB700" : "#FFD700"}
                  stroke="#FFE27A"
                  strokeWidth={1}
                  opacity={0.95}
                />
              );
            })}
          </g>

          {/* Twinkling sparkles at R=258 */}
          {SPARKLES.map((s, i) => {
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

          {/* Pointed-arch petal ring — 8 petals at R=195, length morph, slow turn */}
          <g transform={`rotate(${rotSlow.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 8 }).map((_, i) => {
              const ang = (i * Math.PI) / 4;
              const x = CX + 195 * Math.cos(ang);
              const y = CY + 195 * Math.sin(ang);
              return (
                <g
                  key={`petal-${i}`}
                  transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${((ang * 180) / Math.PI + 90).toFixed(1)}) scale(1 ${petalMorph.toFixed(4)})`}
                >
                  <path d={PETAL_PATH} fill="url(#p30goldPetal)" stroke="#FFE27A" strokeWidth={1.5} />
                  <path d="M 0 -82 L 0 28" stroke="#FFF3B0" strokeWidth={2} opacity={0.7} fill="none" />
                </g>
              );
            })}
          </g>

          {/* Annulus band at R=160 */}
          <circle cx={CX} cy={CY} r={160} fill="none" stroke="#FFB700" strokeWidth={6} opacity={0.4} />

          {/* Flower-of-Life ring — 8 overlapping circles, centres at R=128 */}
          <g transform={`rotate(${rotCore.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 8 }).map((_, i) => {
              const ang = (i * Math.PI) / 4;
              return (
                <circle
                  key={`fol-${i}`}
                  cx={CX + 128 * Math.cos(ang)}
                  cy={CY + 128 * Math.sin(ang)}
                  r={64}
                  fill="rgba(255,183,0,0.06)"
                  stroke="#FFC21C"
                  strokeWidth={2}
                  opacity={0.85}
                />
              );
            })}
          </g>
          <circle cx={CX} cy={CY} r={128} fill="none" stroke="#FFB700" strokeWidth={1.5} opacity={0.5} />

          {/* CORE — 8-point star, inner radius morphs, counter-rotates slowly */}
          <g transform={`rotate(${rotCore.toFixed(2)} ${CX} ${CY})`}>
            <polygon points={starPoints(88, starInner)} fill="url(#p30goldCore)" stroke="#FFF3B0" strokeWidth={2} />
            <polygon points={starPoints(46, 19)} fill="#C98A1B" stroke="#FFD700" strokeWidth={1.5} />
          </g>

          <circle cx={CX} cy={CY} r={10} fill="#FFFFFF" />
          <circle cx={CX} cy={CY} r={10} fill="none" stroke="#FFD700" strokeWidth={2} opacity={0.8} />
        </g>
      </svg>

      {/* Centre glow overlay — tight, motivated by the core */}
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
