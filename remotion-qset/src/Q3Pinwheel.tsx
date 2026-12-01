import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * Q3Pinwheel — pinwheel light streaks (Remotion 2D, code-only).
 *
 * BUYER: stage LED / concert VJ + YouTube intro makers.
 * JOB: "A VJ puts this on the LED wall behind a set / a YouTuber
 * puts it behind an energetic intro." Energetic intro / LED-wall
 * background. Adobe "pinwheel light streaks" 14 videos. 15 s,
 * 1280x720, 60 fps, 900 frames, CYCLE loop, 2.0x (energetic),
 * pure black ground, corners exactly 0.
 *
 * DESIGN: 8-fold symmetric pinwheel — 8 wide translucent gold
 * blades (16.6% of frame width) each carrying a bright thin tapered
 * streak, interleaved with 8 shorter amber accent blades, a
 * counter-rotating inner amber swirl, a translucent gold swirl disc
 * underneath (the dense field), a dot ring, and a white-hot centre.
 * Gold + one accent hue (amber, hue ~30 deg; gold hue ~48 deg).
 * Top sellers are magenta/cyan/silver-blue — ours is gold, a
 * distinct hue family. NO wrap-flow streaks, NO long-band streaks
 * (max streak 212 px = 16.6% FW, far under 48% FW), NO
 * moving-centre tunnels. No banned star motifs anywhere.
 *
 * PULSE (AJ20, symmetric return): the 8-fold form rotates exactly
 * 360/8 = 45 deg per loop (one symmetry step = identical at the
 * seam). ROUND 3 — warped loop phase u = p + 0.06*sin(4*pi*p): EVERY
 * cyclic motion (main form, inner swirl, dots, comet heads, blade
 * length, brightness) runs on u, so the 8-phase frame diffs follow
 * the speed profile (fast windows 0.185 of a cycle, slow windows
 * 0.065 — ratio 2.85). Round 2 proved brightness barely moves
 * breathe (1.73 was a near miss): the brightness swing is shrunk
 * (B 0.95 +/- 0.05) and the motion carries the breath. A bright
 * comet head on every arm travels out-and-back along its streak
 * twice per loop (radius 130 -> 260 -> 130, 2 cycles) — the visible
 * journey. Blade length breathes at 2 cycles (scale 1 at frame 0,
 * 0.98 at the quarters). The inner swirl counter-rotates exactly
 * -45 deg per loop. Every animated value is a pure function of
 * p = frame/900 with whole cycles only; u(0) = 0, u(1) = 1.
 *
 * All values are pure functions of frame — no Math.random() at render
 * time (seeded RNG precomputed at module scope for the dust).
 */

const mulberry32 = (seed: number) => {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

const CX = 640;
const CY = 360;
const N = 900;

// Pinwheel skew: every blade is canted 28 deg off radial so the form
// reads as a spinning pinwheel, not a starburst.
const SKEW = 28;

// Wide translucent under-blade: 212 px long (16.6% FW), ~46 px wide.
const WIDE_BLADE =
  "M 80 -26 C 150 -30 220 -18 292 -2 C 220 12 150 22 80 20 Z";
// Bright thin tapered streak riding the blade: ~196 px long, ~18 px wide.
const BRIGHT_STREAK =
  "M 92 -9 C 160 -12 225 -7 288 0 C 225 6 160 10 92 8 Z";
// Shorter amber accent blade between the main arms: ~150 px long.
const ACCENT_BLADE =
  "M 88 -16 C 140 -18 185 -10 232 -1 C 185 8 140 13 88 11 Z";
// Small curved inner-swirl streak: ~95 px long.
const INNER_STREAK =
  "M 42 -7 C 70 -10 100 -6 132 0 C 100 6 70 8 42 6 Z";

// 8-pointed star polygon (16 vertices, alternating outer/inner radius).
const star8Points = (outer: number, inner: number): string => {
  const pts: string[] = [];
  for (let i = 0; i < 16; i++) {
    const r = i % 2 === 0 ? outer : inner;
    const a = (i * 22.5 * Math.PI) / 180 - Math.PI / 2;
    pts.push(`${(Math.cos(a) * r).toFixed(1)},${(Math.sin(a) * r).toFixed(1)}`);
  }
  return pts.join(" ");
};

type DustDot = { x: number; y: number; r: number; k: number; phase: number };

const buildDust = (count: number): DustDot[] => {
  const rand = mulberry32(20261205);
  const dots: DustDot[] = [];
  let guard = 0;
  while (dots.length < count && guard < 800) {
    guard++;
    // Keep dust >= 80 px from every corner so corner means stay exactly 0.
    const x = 80 + rand() * 1120;
    const y = 80 + rand() * 560;
    dots.push({
      x,
      y,
      r: 1.5 + rand() * 2,
      k: 2 + Math.floor(rand() * 4), // whole twinkle cycles per loop: 2..5
      phase: rand() * Math.PI * 2,
    });
  }
  return dots;
};

const DUST = buildDust(36);

export const Q3Pinwheel: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N; // loop phase 0..1

  // ROUND 3 — warped loop phase (see Q1 v3): every cyclic motion runs
  // on u; brightness swings shrunk (round 2: brightness barely moved
  // breathe, 1.73 was a near miss — motion-speed modulation must
  // carry it). u(0) = 0, u(1) = 1, du/dp in [0.25, 1.75].
  const u = p + 0.06 * Math.sin(4 * Math.PI * p);
  // 2-cycle global breath, shallow: 1 at frame 0 (loop peak), 0.90 at quarters.
  const B = 0.95 + 0.05 * Math.cos(4 * Math.PI * u);
  // 8-fold form: exactly 45 deg per loop, warped speed (never stalls).
  const mainRot = 45 * u;
  // Inner swirl counter-rotates exactly -45 deg per loop.
  const innerRot = -45 * u;
  // Blade length breathes at 2 cycles: longest at frame 0, min 0.98.
  const bladeScale = 1 - 0.02 * (0.5 - 0.5 * Math.cos(4 * Math.PI * u));
  const innerScale = 1 - 0.02 * (0.5 - 0.5 * Math.cos(4 * Math.PI * u));
  // Comet heads: out-and-back along each arm, twice per loop.
  const cometR = 130 + 130 * (0.5 - 0.5 * Math.cos(4 * Math.PI * u));
  // Dot ring drifts a whole symmetry step per loop.
  const dotRot = 15 * u; // 24-dot ring: 15 deg = identity

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ display: "block" }}
      >
        <defs>
          <radialGradient id="q3discGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFC832" stopOpacity="0.3" />
            <stop offset="55%" stopColor="#E8A800" stopOpacity="0.2" />
            <stop offset="85%" stopColor="#C89000" stopOpacity="0.1" />
            <stop offset="100%" stopColor="#C89000" stopOpacity="0" />
          </radialGradient>
          <radialGradient id="q3coreGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="45%" stopColor="#FFF3C4" />
            <stop offset="80%" stopColor="#FFC832" />
            <stop offset="100%" stopColor="#E8A800" />
          </radialGradient>
          <radialGradient id="q3coreGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFC832" stopOpacity="0.55" />
            <stop offset="60%" stopColor="#FFB347" stopOpacity="0.18" />
            <stop offset="100%" stopColor="#FFB347" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="q3streakGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#FFE9A8" />
            <stop offset="55%" stopColor="#FFD700" />
            <stop offset="100%" stopColor="#FFB347" />
          </linearGradient>
        </defs>

        {/* LAYER 0 — translucent gold swirl disc (dense field, fades by r=340) */}
        <circle
          cx={CX}
          cy={CY}
          r={340}
          fill="url(#q3discGrad)"
          opacity={0.9 + 0.1 * B}
        />

        {/* LAYER 1 — outer frame ring + dot ring (second moving layer) */}
        <g transform={`translate(${CX} ${CY}) rotate(${dotRot})`} opacity={0.9 * B}>
          <circle
            r={340}
            fill="none"
            stroke="#C89000"
            strokeWidth={2}
            strokeDasharray="100 88.4"
            opacity={0.6}
          />
          {Array.from({ length: 24 }).map((_, i) => {
            const a = (i * 15 * Math.PI) / 180;
            const x = Math.cos(a) * 315;
            const y = Math.sin(a) * 315;
            return (
              <g key={`d-${i}`}>
                <circle cx={x} cy={y} r={7} fill="#FFD700" opacity={0.22} />
                <circle cx={x} cy={y} r={3.5} fill="#FFE9B8" opacity={0.95} />
              </g>
            );
          })}
        </g>

        {/* LAYER 2 — 8 wide translucent blades + bright streaks + comet heads */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${mainRot}) scale(${bladeScale})`}
          opacity={B}
        >
          {Array.from({ length: 8 }).map((_, i) => (
            <g key={`arm-${i}`} transform={`rotate(${i * 45 + SKEW})`}>
              {/* Tight glow: blurred duplicate of the bright streak */}
              <path
                d={BRIGHT_STREAK}
                fill="url(#q3streakGrad)"
                opacity={0.4}
                style={{ filter: "blur(2px)" }}
              />
              <path
                d={WIDE_BLADE}
                fill="#FFC832"
                fillOpacity={0.2}
                stroke="#FFD700"
                strokeWidth={1}
                strokeOpacity={0.5}
              />
              <path
                d={BRIGHT_STREAK}
                fill="url(#q3streakGrad)"
                stroke="#FFE9A8"
                strokeWidth={1}
                strokeOpacity={0.9}
              />
              {/* Comet head travelling out-and-back along the streak */}
              <g transform={`translate(${cometR} 0)`}>
                <ellipse rx={14} ry={11} fill="#FFC832" opacity={0.35} style={{ filter: "blur(2px)" }} />
                <ellipse rx={15} ry={5} fill="#FFF3C4" />
                <circle r={4} fill="#FFFFFF" />
              </g>
            </g>
          ))}
        </g>

        {/* LAYER 3 — 8 amber accent blades between the main arms */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${mainRot}) scale(${bladeScale})`}
          opacity={0.9 * B}
        >
          {Array.from({ length: 8 }).map((_, i) => (
            <path
              key={`ac-${i}`}
              d={ACCENT_BLADE}
              fill="#FF9A2E"
              fillOpacity={0.55}
              stroke="#FFC06A"
              strokeWidth={1.5}
              transform={`rotate(${i * 45 + 22.5 + SKEW})`}
            />
          ))}
        </g>

        {/* LAYER 4 — counter-rotating inner amber swirl */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${innerRot}) scale(${innerScale})`}
          opacity={0.95 * B}
        >
          {Array.from({ length: 8 }).map((_, i) => (
            <path
              key={`in-${i}`}
              d={INNER_STREAK}
              fill="#FF9A2E"
              fillOpacity={0.55}
              stroke="#FFD76A"
              strokeWidth={1.5}
              transform={`rotate(${i * 45 + 12})`}
            />
          ))}
          <circle
            r={118}
            fill="none"
            stroke="#FFD700"
            strokeWidth={1.5}
            strokeDasharray="40 46.4"
            opacity={0.7}
          />
        </g>

        {/* LAYER 5 — white-hot centre (focal point, full at frame 0) */}
        <g transform={`translate(${CX} ${CY})`}>
          <circle r={95} fill="url(#q3coreGlow)" opacity={0.7 + 0.3 * B} />
          <polygon
            points={star8Points(62, 28)}
            fill="#FFC832"
            fillOpacity={0.3}
            stroke="#FFE9A8"
            strokeWidth={2}
          />
          <circle r={52} fill="#B57E00" />
          <circle r={52} fill="none" stroke="#FFD700" strokeWidth={3} />
          <circle r={38} fill="url(#q3coreGrad)" />
          <circle
            r={38}
            fill="none"
            stroke="#FFF3C4"
            strokeWidth={1.5}
            opacity={0.9}
          />
          <circle r={12} fill="#FFFFFF" opacity={0.95} />
        </g>

        {/* LAYER 6 — sparse drifting gold dust sparkles */}
        {DUST.map((d, i) => {
          const tw =
            0.25 + 0.75 * Math.abs(Math.sin(2 * Math.PI * d.k * p + d.phase));
          const dx = 12 * Math.sin(2 * Math.PI * d.k * p + d.phase);
          const dy = 8 * Math.cos(2 * Math.PI * d.k * p + d.phase);
          return (
            <circle
              key={`u-${i}`}
              cx={d.x + dx}
              cy={d.y + dy}
              r={d.r}
              fill="#FFE9B8"
              opacity={tw}
            />
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};
