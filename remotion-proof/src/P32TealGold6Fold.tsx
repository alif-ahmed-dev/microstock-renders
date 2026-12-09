import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * P32 — 6-Fold Teal + Gold Mandala (builder C, Dec 9, 2026).
 * 6-fold mandala in TEAL + GOLD: six large teal petals with gold outlines,
 * a gold diamond ring, a hexagon core with a teal inner hexagon. Two hues
 * only (differs from existing 06-KaleidoMandala: 8-fold, gold only, star
 * core; differs from P30/P31: 6-fold geometry + teal second hue).
 *
 * Reference (Adobe top sellers): "Golden kaleidoscope mandala VJ loop
 * with radiant pulsing stars and depth" and "Golden kaleidoscopic mandala
 * VJ loop with pulsing emerald and crimson glow" (PIXTA) — formula:
 * symmetrical mandala centred on black, a second jewel hue accenting the
 * gold, slow rotation + pulse.
 *
 * Lessons applied:
 * - SHARP SVG geometry: crisp strokes, defined shapes, glow only on the
 *   brightest core.
 * - Art from CORRECT geometry: true regular hexagons + pointed petals +
 *   diamonds. NO six-point/hexagram stars anywhere.
 * - Teal is RICH (#00E5C8 / #007A6B), gold is RICH (#FFD700 / #C98A1B) —
 *   never pale.
 *
 * Loop rules: every value is a pure function of p = frame / 600 with whole
 * cycle counts (rotations are whole turns; 6-fold identity is every 60°).
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const CX = 640;
const CY = 360;

// Regular hexagon points around the mandala centre.
const hexPoints = (r: number, rotDeg: number): string => {
  const pts: string[] = [];
  for (let k = 0; k < 6; k++) {
    const ang = (k * Math.PI) / 3 + (rotDeg * Math.PI) / 180 - Math.PI / 2;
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

// Pointed petal, tip up (tip y=-100, base y=44).
const PETAL_PATH = "M 0 -100 C 34 -62, 36 8, 0 44 C -36 8, -34 -62, 0 -100 Z";
// Diamond around origin.
const DIAMOND_PATH = "M 0 -24 L 16 0 L 0 24 L -16 0 Z";

const SPARKLES: { x: number; y: number; s: number; k: number; phase: number }[] = [];
for (let i = 0; i < 6; i++) {
  const ang = (i * Math.PI) / 3 + Math.PI / 6;
  SPARKLES.push({
    x: CX + 255 * Math.cos(ang),
    y: CY + 255 * Math.sin(ang),
    s: 10 + (i % 2) * 4,
    k: 1 + (i % 2),
    phase: (i * Math.PI) / 3,
  });
}

export const P32TealGold6Fold: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Whole-turn rotations: petals -1 turn, diamonds +1 turn, core +1 turn.
  const rotOuter = p * 360;
  const rotCore = -p * 360;
  // Petal breathing (2 cycles) + whole-mandala breathe (1 cycle).
  const petalScale = 1 + 0.06 * Math.sin(2 * Math.PI * 2 * p);
  const breathe = 1 + 0.015 * Math.sin(2 * Math.PI * p);
  const glowPulse = 0.9 + 0.1 * Math.sin(2 * Math.PI * 2 * p);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 1 — faint teal back glow behind the mandala */}
      <div
        style={{
          position: "absolute",
          left: CX - 380,
          top: CY - 380,
          width: 760,
          height: 760,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(0,229,200,0.13) 0%, rgba(0,229,200,0.04) 45%, rgba(0,0,0,0) 70%)",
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
          <linearGradient id="p32tealPetal" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#7DF9E8" />
            <stop offset="55%" stopColor="#00E5C8" />
            <stop offset="100%" stopColor="#007A6B" />
          </linearGradient>
          <radialGradient id="p32goldHex" cx="50%" cy="42%" r="65%">
            <stop offset="0%" stopColor="#FFF3B0" />
            <stop offset="45%" stopColor="#FFD700" />
            <stop offset="80%" stopColor="#FFB700" />
            <stop offset="100%" stopColor="#C98A1B" />
          </radialGradient>
          <radialGradient id="p32tealDisc" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#00E5C8" stopOpacity="0.12" />
            <stop offset="60%" stopColor="#00E5C8" stopOpacity="0.05" />
            <stop offset="100%" stopColor="#00E5C8" stopOpacity="0" />
          </radialGradient>
        </defs>

        <g transform={`translate(${CX} ${CY}) scale(${breathe.toFixed(4)}) translate(${-CX} ${-CY})`}>
          <circle cx={CX} cy={CY} r={350} fill="url(#p32tealDisc)" />
          <circle cx={CX} cy={CY} r={348} fill="none" stroke="#7DF9E8" strokeWidth={2} opacity={0.55} />
          <circle cx={CX} cy={CY} r={322} fill="none" stroke="#00E5C8" strokeWidth={1.5} opacity={0.4} />

          {/* Dot ring at R=335 — 12 dots alternating teal/gold */}
          {Array.from({ length: 12 }).map((_, i) => {
            const ang = (i * Math.PI) / 6;
            return (
              <circle
                key={`dot-${i}`}
                cx={CX + 335 * Math.cos(ang)}
                cy={CY + 335 * Math.sin(ang)}
                r={i % 2 === 0 ? 5 : 3.5}
                fill={i % 2 === 0 ? "#00E5C8" : "#FFD700"}
                opacity={0.9}
              />
            );
          })}

          {/* Gold diamond ring at R=300 — rotates +1 turn */}
          <g transform={`rotate(${rotOuter.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 12 }).map((_, i) => {
              const ang = (i * Math.PI) / 6;
              const x = CX + 300 * Math.cos(ang);
              const y = CY + 300 * Math.sin(ang);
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

          {/* Twinkling sparkles at R=255, between petals */}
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

          {/* Teal petal ring — 6 petals at R=180, breathing scale, -1 turn */}
          <g transform={`rotate(${rotCore.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 6 }).map((_, i) => {
              const ang = (i * Math.PI) / 3;
              const x = CX + 180 * Math.cos(ang);
              const y = CY + 180 * Math.sin(ang);
              return (
                <g
                  key={`petal-${i}`}
                  transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${((ang * 180) / Math.PI + 90).toFixed(1)}) scale(${petalScale.toFixed(4)})`}
                >
                  <path d={PETAL_PATH} fill="url(#p32tealPetal)" stroke="#FFD700" strokeWidth={1.5} />
                  <path d="M 0 -82 L 0 28" stroke="#E6FFF9" strokeWidth={2} opacity={0.7} fill="none" />
                </g>
              );
            })}
          </g>

          {/* Annulus bands */}
          <circle cx={CX} cy={CY} r={150} fill="none" stroke="#00E5C8" strokeWidth={5} opacity={0.4} />
          <circle cx={CX} cy={CY} r={118} fill="none" stroke="#FFB700" strokeWidth={1.5} opacity={0.5} />

          {/* CORE — gold hexagon + teal inner hexagon, counter-rotating */}
          <g transform={`rotate(${rotOuter.toFixed(2)} ${CX} ${CY})`}>
            <polygon points={hexPoints(92, 0)} fill="url(#p32goldHex)" stroke="#FFF3B0" strokeWidth={2} />
            <polygon points={hexPoints(52, 30)} fill="#00C8B8" stroke="#FFD700" strokeWidth={1.5} />
            <polygon points={hexPoints(26, 0)} fill="#007A6B" stroke="#7DF9E8" strokeWidth={1} />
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
