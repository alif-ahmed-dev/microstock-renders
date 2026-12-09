import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * P33 — 10-Fold Gold Mandala, Slow Rotate + Pulse (builder C, Dec 9, 2026).
 * 10-fold gold mandala: ten pointed petals, a 10-point star core, a ring
 * of 20 diamonds. SLOW rotation (half a turn per loop) + a strong PULSE
 * (whole-mandala scale breathes 2 cycles/loop) as the motion hook
 * (differs from existing 06-KaleidoMandala: 8-fold, full-turn rotation,
 * gentle 1-cycle breathe; differs from P30/P31: 10-fold geometry,
 * pulse-led motion).
 *
 * Reference (Adobe top sellers): #1381361002 "Luxurious kaleidoscope
 * animation gold ornamental effect for wedding invitation background" and
 * PIXTA "Loop symmetrical gold kaleidoscope mandala pattern abstract
 * endless motion design on black background. 4K seamless loop mandala art
 * animation. Luxury golden mandala" + "Golden mandala pulse VJ loop with
 * mirrored petals and radiant center glow" — formula: symmetrical gold
 * mandala centred on black, concentric rings, slow rotation + rhythmic
 * pulse, rich metallic gold.
 *
 * Lessons applied:
 * - SHARP SVG geometry: crisp strokes, defined shapes, glow only on the
 *   brightest core.
 * - Art from CORRECT geometry: real 10-point star polygons (20 vertices)
 *   + pointed petals + diamonds, mathematically exact.
 * - Gold is tonal (bright + deep + highlight), not one flat gold.
 * - Pulse is whole-cycle (2 cycles) so frame 600 == frame 0 exactly.
 *
 * Loop rules: every value is a pure function of p = frame / 600 with whole
 * cycle counts (rotations are multiples of the 36° symmetry angle).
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

// Pointed petal, tip up (tip y=-100, base y=44).
const PETAL_PATH = "M 0 -100 C 34 -62, 36 8, 0 44 C -36 8, -34 -62, 0 -100 Z";
// Diamond around origin.
const DIAMOND_PATH = "M 0 -20 L 14 0 L 0 20 L -14 0 Z";

const SPARKLES: { x: number; y: number; s: number; k: number; phase: number }[] = [];
for (let i = 0; i < 10; i++) {
  const ang = (i * Math.PI) / 5 + Math.PI / 10;
  SPARKLES.push({
    x: CX + 255 * Math.cos(ang),
    y: CY + 255 * Math.sin(ang),
    s: 10 + (i % 2) * 3,
    k: 1 + (i % 2),
    phase: (i * Math.PI) / 5,
  });
}

export const P33Mandala10Fold: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // SLOW rotation: half a turn per loop (180° = 5 x 36° symmetry step).
  const rotSlow = p * 180;
  const rotCore = -p * 180;
  // PULSE: whole mandala scale breathes (2 cycles), petals pulse offset.
  const pulse = 1 + 0.03 * Math.sin(2 * Math.PI * 2 * p);
  const petalPulse = 1 + 0.05 * Math.sin(2 * Math.PI * 2 * p + Math.PI / 2);
  const glowPulse = 0.85 + 0.15 * Math.sin(2 * Math.PI * 2 * p);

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
          <radialGradient id="p33goldCore" cx="50%" cy="42%" r="65%">
            <stop offset="0%" stopColor="#FFF3B0" />
            <stop offset="45%" stopColor="#FFD700" />
            <stop offset="80%" stopColor="#FFB700" />
            <stop offset="100%" stopColor="#C98A1B" />
          </radialGradient>
          <linearGradient id="p33goldPetal" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#FFE27A" />
            <stop offset="55%" stopColor="#FFC21C" />
            <stop offset="100%" stopColor="#C98A1B" />
          </linearGradient>
          <radialGradient id="p33goldDisc" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFB700" stopOpacity="0.12" />
            <stop offset="60%" stopColor="#FFB700" stopOpacity="0.05" />
            <stop offset="100%" stopColor="#FFB700" stopOpacity="0" />
          </radialGradient>
        </defs>

        <g transform={`translate(${CX} ${CY}) scale(${pulse.toFixed(4)}) translate(${-CX} ${-CY})`}>
          <circle cx={CX} cy={CY} r={350} fill="url(#p33goldDisc)" />
          <circle cx={CX} cy={CY} r={348} fill="none" stroke="#FFE27A" strokeWidth={2} opacity={0.55} />
          <circle cx={CX} cy={CY} r={322} fill="none" stroke="#FFB700" strokeWidth={1.5} opacity={0.4} />

          {/* Dot ring at R=340 — 30 dots */}
          {Array.from({ length: 30 }).map((_, i) => {
            const ang = (i * Math.PI) / 15;
            return (
              <circle
                key={`dot-${i}`}
                cx={CX + 340 * Math.cos(ang)}
                cy={CY + 340 * Math.sin(ang)}
                r={i % 2 === 0 ? 5 : 3.5}
                fill={i % 2 === 0 ? "#FFD700" : "#FFE27A"}
                opacity={0.9}
              />
            );
          })}

          {/* Diamond ring at R=305 — 20 diamonds, counter-rotates slowly */}
          <g transform={`rotate(${rotCore.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 20 }).map((_, i) => {
              const ang = (i * Math.PI) / 10;
              const x = CX + 305 * Math.cos(ang);
              const y = CY + 305 * Math.sin(ang);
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

          {/* Petal ring — 10 pointed petals at R=190, pulsing, slow turn */}
          <g transform={`rotate(${rotSlow.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 10 }).map((_, i) => {
              const ang = (i * Math.PI) / 5;
              const x = CX + 190 * Math.cos(ang);
              const y = CY + 190 * Math.sin(ang);
              return (
                <g
                  key={`petal-${i}`}
                  transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${((ang * 180) / Math.PI + 90).toFixed(1)}) scale(${petalPulse.toFixed(4)})`}
                >
                  <path d={PETAL_PATH} fill="url(#p33goldPetal)" stroke="#FFE27A" strokeWidth={1.5} />
                  <path d="M 0 -82 L 0 28" stroke="#FFF3B0" strokeWidth={2} opacity={0.7} fill="none" />
                </g>
              );
            })}
          </g>

          {/* Annulus band at R=140 */}
          <circle cx={CX} cy={CY} r={140} fill="none" stroke="#FFB700" strokeWidth={5} opacity={0.4} />

          {/* Inner dot ring at R=118 — 10 dots */}
          {Array.from({ length: 10 }).map((_, i) => {
            const ang = (i * Math.PI) / 5 + Math.PI / 10;
            return (
              <circle
                key={`idot-${i}`}
                cx={CX + 118 * Math.cos(ang)}
                cy={CY + 118 * Math.sin(ang)}
                r={6}
                fill="#FFD700"
                stroke="#FFF3B0"
                strokeWidth={1}
              />
            );
          })}

          {/* CORE — 10-point star, slow rotation */}
          <g transform={`rotate(${rotSlow.toFixed(2)} ${CX} ${CY})`}>
            <polygon points={starPointsN(10, 92, 38)} fill="url(#p33goldCore)" stroke="#FFF3B0" strokeWidth={2} />
            <polygon points={starPointsN(10, 48, 20)} fill="#C98A1B" stroke="#FFD700" strokeWidth={1.5} />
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
