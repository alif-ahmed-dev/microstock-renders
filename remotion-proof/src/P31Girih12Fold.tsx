import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * P31 — 12-Fold Girih Star Morph, Gold (builder C, Dec 9, 2026).
 * 12-fold Islamic girih mandala: a 12-point star core whose inner radius
 * MORPHS, a ring of 12 girih kite rhombi breathing in radius, a ring of
 * 12 small 12-point stars, and thin radial rays. Gold only, tonal
 * (differs from existing 06-KaleidoMandala: 8-fold, petal/diamond rings;
 * differs from P30: 12-fold geometry, kite + ray motifs, radius morph).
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
 * - Art from CORRECT geometry: real 12-point star polygons (24 vertices)
 *   + true girih kite rhombi, mathematically exact. NO hexagram anywhere.
 * - Gold is tonal (bright + deep + highlight), not one flat gold.
 * - Morph is whole-cycle: star inner radius (2 cycles), kite-ring radius
 *   (1 cycle), whole-mandala breathe (1 cycle).
 *
 * Loop rules: every value is a pure function of p = frame / 600 with whole
 * cycle counts (rotations are multiples of the 30° symmetry angle).
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const CX = 640;
const CY = 360;

// N-point star polygon points (outer r1, inner r2) — 2N vertices.
const starPointsN = (n: number, rOuter: number, rInner: number): string => {
  const pts: string[] = [];
  for (let k = 0; k < 2 * n; k++) {
    const ang = (k * Math.PI) / n - Math.PI / 2;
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

// Girih kite rhombus (long axis vertical, tip up) around origin.
const KITE_PATH = "M 0 -36 L 13 0 L 0 36 L -13 0 Z";

const SPARKLES: { x: number; y: number; s: number; k: number; phase: number }[] = [];
for (let i = 0; i < 12; i++) {
  const ang = (i * Math.PI) / 6 + Math.PI / 12;
  SPARKLES.push({
    x: CX + 240 * Math.cos(ang),
    y: CY + 240 * Math.sin(ang),
    s: 9 + (i % 2) * 3,
    k: 1 + (i % 2),
    phase: (i * Math.PI) / 6,
  });
}

export const P31Girih12Fold: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Rotations are multiples of the 30° symmetry step (120° = 4 x 30°).
  const rotA = p * 120;
  const rotB = -p * 120;
  // Morph: core star inner radius (2 cycles), kite-ring radius (1 cycle).
  const starInner = 46 + 12 * Math.sin(2 * Math.PI * 2 * p);
  const kiteR = 185 + 10 * Math.sin(2 * Math.PI * p);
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
          <radialGradient id="p31goldCore" cx="50%" cy="42%" r="65%">
            <stop offset="0%" stopColor="#FFF3B0" />
            <stop offset="45%" stopColor="#FFD700" />
            <stop offset="80%" stopColor="#FFB700" />
            <stop offset="100%" stopColor="#C98A1B" />
          </radialGradient>
          <radialGradient id="p31goldDisc" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFB700" stopOpacity="0.24" />
            <stop offset="60%" stopColor="#FFB700" stopOpacity="0.11" />
            <stop offset="100%" stopColor="#FFB700" stopOpacity="0" />
          </radialGradient>
        </defs>

        <g transform={`translate(${CX} ${CY}) scale(${breathe.toFixed(4)}) translate(${-CX} ${-CY})`}>
          <circle cx={CX} cy={CY} r={350} fill="url(#p31goldDisc)" />
          <circle cx={CX} cy={CY} r={348} fill="none" stroke="#FFE27A" strokeWidth={2} opacity={0.55} />
          <circle cx={CX} cy={CY} r={318} fill="none" stroke="#FFB700" strokeWidth={1.5} opacity={0.4} />

          {/* Dot ring at R=318 — 36 dots */}
          {Array.from({ length: 36 }).map((_, i) => {
            const ang = (i * Math.PI) / 18;
            return (
              <circle
                key={`dot-${i}`}
                cx={CX + 318 * Math.cos(ang)}
                cy={CY + 318 * Math.sin(ang)}
                r={i % 3 === 0 ? 5 : 3.5}
                fill={i % 3 === 0 ? "#FFD700" : "#FFE27A"}
                opacity={0.9}
              />
            );
          })}

          {/* Ring of 12 small 12-point stars at R=282 — counter-rotates */}
          <g transform={`rotate(${rotB.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 12 }).map((_, i) => {
              const ang = (i * Math.PI) / 6;
              const x = CX + 282 * Math.cos(ang);
              const y = CY + 282 * Math.sin(ang);
              const rO = i % 2 === 0 ? 12 : 8.5;
              const pts: string[] = [];
              for (let k = 0; k < 24; k++) {
                const a = (k * Math.PI) / 12 - Math.PI / 2;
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

          {/* Thin radial rays R=222..262, between kites and mini stars */}
          <g transform={`rotate(${rotA.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 12 }).map((_, i) => {
              const ang = (i * Math.PI) / 6 + Math.PI / 12;
              const x1 = CX + 222 * Math.cos(ang);
              const y1 = CY + 222 * Math.sin(ang);
              const x2 = CX + 262 * Math.cos(ang);
              const y2 = CY + 262 * Math.sin(ang);
              return (
                <line
                  key={`ray-${i}`}
                  x1={x1.toFixed(1)}
                  y1={y1.toFixed(1)}
                  x2={x2.toFixed(1)}
                  y2={y2.toFixed(1)}
                  stroke="#FFD700"
                  strokeWidth={2.5}
                  opacity={0.6}
                />
              );
            })}
          </g>

          {/* Twinkling sparkles at R=240 */}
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

          {/* Girih kite ring — 12 kites, radius breathes, rotates +120° */}
          <g transform={`rotate(${rotA.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 12 }).map((_, i) => {
              const ang = (i * Math.PI) / 6;
              const x = CX + kiteR * Math.cos(ang);
              const y = CY + kiteR * Math.sin(ang);
              return (
                <path
                  key={`kite-${i}`}
                  d={KITE_PATH}
                  transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${((ang * 180) / Math.PI + 90).toFixed(1)})`}
                  fill={i % 2 === 0 ? "#FFC21C" : "#FFB700"}
                  stroke="#FFE27A"
                  strokeWidth={1.2}
                  opacity={0.95}
                />
              );
            })}
          </g>

          {/* Annulus bands — widened + extra band to lift luminance */}
          <circle cx={CX} cy={CY} r={150} fill="none" stroke="#FFB700" strokeWidth={12} opacity={0.55} />
          <circle cx={CX} cy={CY} r={215} fill="none" stroke="#FFB700" strokeWidth={6} opacity={0.45} />
          <circle cx={CX} cy={CY} r={120} fill="none" stroke="#FFD700" strokeWidth={1.5} opacity={0.5} />

          {/* Filled dot ring at R=262 — 12 gold dots */}
          {Array.from({ length: 12 }).map((_, i) => {
            const ang = (i * Math.PI) / 6 + Math.PI / 12;
            return (
              <circle
                key={`mdot-${i}`}
                cx={CX + 262 * Math.cos(ang)}
                cy={CY + 262 * Math.sin(ang)}
                r={7}
                fill="#FFD700"
                stroke="#FFF3B0"
                strokeWidth={1}
              />
            );
          })}

          {/* CORE — 12-point star, inner radius morphs, counter-rotates */}
          <g transform={`rotate(${rotB.toFixed(2)} ${CX} ${CY})`}>
            <polygon points={starPointsN(12, 100, starInner)} fill="url(#p31goldCore)" stroke="#FFF3B0" strokeWidth={2} />
            <polygon points={starPointsN(12, 54, 22)} fill="#C98A1B" stroke="#FFD700" strokeWidth={1.5} />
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
