import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * KaleidoMandala — test preview 6 (Dec 9, 2026).
 * Gold kaleidoscope mandala morph — Islamic geometry (8-fold girih),
 * slow rotation + breathing morph. Palette: RICH GOLD only, by design —
 * but tonal: bright #FFD700, rich #FFB700, deep #C98A1B, highlight #FFF3B0.
 * Never pale, never flat.
 *
 * Reference (Adobe top sellers): #1381361002 "Luxurious kaleidoscope
 * animation gold ornamental effect for wedding invitation background" and
 * PIXTA "Loop symmetrical gold kaleidoscope mandala pattern abstract
 * endless motion design on black background. 4K seamless loop mandala art
 * animation. Luxury golden mandala" — formula: symmetrical gold mandala
 * centred on black, concentric rings of ornamental motifs, slow rotation
 * + gentle morph/zoom, rich metallic gold, luxury feel.
 *
 * Lessons applied:
 * - SHARP SVG geometry: crisp strokes, defined shapes, glow only on the
 *   brightest core (LightRays v1 defect).
 * - Art from CORRECT geometry: real 8-point star polygons + pointed
 *   petals + diamonds, all mathematically exact (RamadanFlat v1 defect).
 * - NO six-point/hexagram stars anywhere — 8-fold symmetry only.
 * - Gold is tonal (bright + deep + highlight), not one flat gold.
 *
 * Loop rules: every value is a pure function of p = frame / 600 with whole
 * cycle counts (rotations are exact whole turns; pulses are whole sines).
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const CX = 640;
const CY = 360;

// 8-point star polygon points (outer r1, inner r2) — Rub el Hizb style.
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

// Pointed petal path, tip up, drawn around origin (tip y=-95, base y=40).
const PETAL_PATH = "M 0 -95 C 26 -58, 28 4, 0 40 C -28 4, -26 -58, 0 -95 Z";
// Diamond path around origin.
const DIAMOND_PATH = "M 0 -22 L 15 0 L 0 22 L -15 0 Z";

const SPARKLES: { x: number; y: number; s: number; k: number; phase: number }[] = [];
for (let i = 0; i < 8; i++) {
  const ang = (i * Math.PI) / 4 + Math.PI / 8;
  SPARKLES.push({
    x: CX + 252 * Math.cos(ang),
    y: CY + 252 * Math.sin(ang),
    s: 11 + (i % 2) * 4,
    k: 1 + (i % 2),
    phase: (i * Math.PI) / 4,
  });
}

export const KaleidoMandala: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Whole-turn rotations (seamless): outer +1 turn, core -1 turn.
  const rotOuter = p * 360;
  const rotCore = -p * 360;
  // Breathing morph: petals scale (2 cycles), whole mandala breathes (1 cycle).
  const petalScale = 1 + 0.06 * Math.sin(2 * Math.PI * 2 * p);
  const breathe = 1 + 0.02 * Math.sin(2 * Math.PI * p);
  // Centre glow pulses gently (2 cycles, shallow so the gate never dips).
  const glowPulse = 0.9 + 0.1 * Math.sin(2 * Math.PI * 2 * p);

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

          {/* Dot ring at R=314 — 20 small circles */}
          {Array.from({ length: 20 }).map((_, i) => {
            const ang = (i * Math.PI) / 10;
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

          {/* Diamond ring at R=292 — rotates +1 turn, counter to petals */}
          <g transform={`rotate(${rotOuter.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 16 }).map((_, i) => {
              const ang = (i * Math.PI) / 8;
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

          {/* Twinkling sparkles at R=222 (between petals) */}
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

          {/* Petal ring — 8 pointed petals at R=180, breathing scale, +1 turn */}
          <g transform={`rotate(${rotOuter.toFixed(2)} ${CX} ${CY})`}>
            {Array.from({ length: 8 }).map((_, i) => {
              const ang = (i * Math.PI) / 4;
              const x = CX + 205 * Math.cos(ang);
              const y = CY + 205 * Math.sin(ang);
              return (
                <g
                  key={`petal-${i}`}
                  transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${((ang * 180) / Math.PI + 90).toFixed(1)}) scale(${(1.12 * petalScale).toFixed(4)})`}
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
          {Array.from({ length: 8 }).map((_, i) => {
            const ang = (i * Math.PI) / 4 + Math.PI / 8;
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

          {/* CORE — 8-point star, counter-rotates -1 turn */}
          <g transform={`rotate(${rotCore.toFixed(2)} ${CX} ${CY})`}>
            <polygon points={starPoints(92, 36)} fill="url(#goldCore)" stroke="#FFF3B0" strokeWidth={2} />
            <polygon points={starPoints(50, 20)} fill="#C98A1B" stroke="#FFD700" strokeWidth={1.5} />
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
