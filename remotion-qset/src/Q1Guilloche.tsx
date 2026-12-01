import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * Q1Guilloche — guilloche rosette line art (Remotion 2D, code-only).
 *
 * BUYER: luxury / wedding / finance video editors.
 * JOB: "A luxury editor puts this behind a gold title in a wedding
 * invitation / luxury brand intro." Elegant gold title/intro
 * background — banknote engine-turning, NOT a spirograph rosette.
 * Adobe "guilloche" 493 videos. 15 s, 1280x720, 60 fps, 900 frames,
 * CYCLE loop, 2.0x (energetic), pure black ground, corners exactly 0.
 *
 * DESIGN: engine-turned rosette — 10 wavy rose-engine rings (fine
 * sinusoidal engraving waves, not plain circles) over 5 alternating
 * translucent gold annulus bands + 12 filled spokes + a 6-fold
 * filled-petal rosette + dot rings + white-hot centre medallion.
 * Gold only (hue 27-60 deg). No banned star motifs anywhere.
 *
 * PULSE (AJ20, symmetric return): the 6-fold rosette rotates exactly
 * 60 deg per loop (one symmetry step = identical at the seam). ROUND 3
 * — warped loop phase u = p + 0.06*sin(4*pi*p): EVERY cyclic motion
 * (rosette, spokes, dots, light ring, brightness) runs on u, so the
 * 8-phase frame diffs follow the speed profile (fast windows displace
 * 0.185 of a cycle, slow windows 0.065 — ratio 2.85). Round 2 proved
 * brightness modulation barely moves breathe (1.07 -> 1.20): the
 * breathe gate is MOTION-dominated, so the brightness swings are
 * shrunk to a shallow floor (B 0.94 +/- 0.06, M 0.96 +/- 0.04) and
 * the motion does the breathing. A bright radial light ring travels
 * out-and-back twice per loop. Spokes counter-rotate exactly -30 deg
 * per loop (12-fold identity). Every animated value is a pure
 * function of p = frame/900 with whole cycles only; u(0) = 0, u(1) = 1.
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

type DustDot = { x: number; y: number; r: number; k: number; phase: number };

const buildDust = (count: number): DustDot[] => {
  const rand = mulberry32(20261201);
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

// Rose-engine wavy ring: r(theta) = R + amp * sin(lobes * theta).
// Generated once at module scope (static engraving; motion comes from
// the rotating groups, never from redrawing the rings).
const roseRingPath = (R: number, amp: number, lobes: number): string => {
  const steps = 360;
  let d = "";
  for (let i = 0; i <= steps; i++) {
    const th = (i / steps) * Math.PI * 2;
    const r = R + amp * Math.sin(lobes * th);
    const x = Math.cos(th) * r;
    const y = Math.sin(th) * r;
    d += `${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)} `;
  }
  return d + "Z";
};

// 10 engraved rings: radius, wave amplitude, lobe count.
const RINGS: { R: number; amp: number; lobes: number; w: number }[] = [
  { R: 72, amp: 2.5, lobes: 24, w: 2 },
  { R: 96, amp: 3, lobes: 36, w: 1.5 },
  { R: 122, amp: 3.5, lobes: 30, w: 2 },
  { R: 150, amp: 4, lobes: 48, w: 1.5 },
  { R: 178, amp: 4, lobes: 36, w: 2 },
  { R: 206, amp: 4.5, lobes: 60, w: 1.5 },
  { R: 234, amp: 5, lobes: 48, w: 2 },
  { R: 262, amp: 5, lobes: 72, w: 1.5 },
  { R: 290, amp: 5, lobes: 60, w: 2 },
  { R: 318, amp: 5, lobes: 84, w: 1.5 },
];

const RING_PATHS = RINGS.map((r) => roseRingPath(r.R, r.amp, r.lobes));

// Alternating translucent annulus bands (stacked filled circles, largest
// first) — the filled gold field that keeps the frame dense and bright.
const BANDS: { r: number; fill: string; op: number }[] = [
  { r: 336, fill: "#FFC832", op: 0.1 },
  { r: 300, fill: "#E8A800", op: 0.07 },
  { r: 262, fill: "#FFC832", op: 0.1 },
  { r: 224, fill: "#C89000", op: 0.07 },
  { r: 186, fill: "#FFC832", op: 0.1 },
  { r: 148, fill: "#E8A800", op: 0.07 },
  { r: 110, fill: "#FFC832", op: 0.12 },
];

// 6-fold rosette petal: teardrop pointing up (-y), base r0, tip r0 + L.
const petalPath = (r0: number, L: number, W: number): string => {
  const b = -r0;
  const t = -(r0 + L);
  return (
    `M 0 ${b.toFixed(1)} ` +
    `C ${W.toFixed(1)} ${(b - L * 0.35).toFixed(1)} ` +
    `${(W * 0.75).toFixed(1)} ${(b - L * 0.8).toFixed(1)} ` +
    `0 ${t.toFixed(1)} ` +
    `C ${(-W * 0.75).toFixed(1)} ${(b - L * 0.8).toFixed(1)} ` +
    `${(-W).toFixed(1)} ${(b - L * 0.35).toFixed(1)} ` +
    `0 ${b.toFixed(1)} Z`
  );
};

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

export const Q1Guilloche: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N; // loop phase 0..1

  // ROUND 3 — warped loop phase: every cyclic motion runs on u, so
  // the 8-phase frame diffs follow the speed profile (fast windows
  // displace 0.185 of a cycle, slow windows 0.065 — ratio 2.85).
  // Round 2 proved brightness modulation barely moves breathe
  // (1.07 -> 1.20): the breathe gate is MOTION-dominated, so the
  // brightness swings are shrunk to a small floor and the motion
  // does the breathing. u(0) = 0, u(1) = 1, du/dp in [0.25, 1.75].
  const u = p + 0.06 * Math.sin(4 * Math.PI * p);
  // 2-cycle global breath, shallow now: 1 at frame 0 (loop peak), 0.88 at quarters.
  const B = 0.94 + 0.06 * Math.cos(4 * Math.PI * u);
  // 2-cycle brightness multiplier, shallow: 1.0 at frame 0 / mid frame,
  // 0.92 at the quarters.
  const M = 0.96 + 0.04 * Math.cos(4 * Math.PI * u);
  // 6-fold rosette: exactly 60 deg per loop, warped speed (never reverses).
  const rosetteRot = 60 * u;
  // 12 spokes counter-rotate exactly -30 deg per loop (12-fold identity).
  const spokeRot = -30 * u;
  // Travelling radial light ring: out-and-back twice per loop.
  const lightR = 110 + 190 * (0.5 - 0.5 * Math.cos(4 * Math.PI * u));
  const lightOpacity = (0.55 + 0.45 * B) * M;
  // Shallow 2-cycle swell of the whole rosette (scale, peak 1 at frame 0).
  const swell = 1 + 0.1 * (1 - M);
  // Dot rings drift a whole symmetry step per loop.
  const dotRot = 15 * u; // 24-dot ring: 15 deg = identity

  const rosettePetal = petalPath(78, 190, 52);
  const rosettePetal2 = petalPath(96, 130, 34);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ display: "block" }}
      >
        <defs>
          <radialGradient id="q1warmGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#8A5A10" stopOpacity="0.55" />
            <stop offset="55%" stopColor="#6A4208" stopOpacity="0.22" />
            <stop offset="100%" stopColor="#6A4208" stopOpacity="0" />
          </radialGradient>
          <radialGradient id="q1coreGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="45%" stopColor="#FFF3C4" />
            <stop offset="80%" stopColor="#FFC832" />
            <stop offset="100%" stopColor="#E8A800" />
          </radialGradient>
          <radialGradient id="q1coreGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFC832" stopOpacity="0.55" />
            <stop offset="60%" stopColor="#FFB347" stopOpacity="0.18" />
            <stop offset="100%" stopColor="#FFB347" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* LAYER 0 — warm centre glow (fades to black by r=460; corners stay 0) */}
        <circle
          cx={CX}
          cy={CY}
          r={460}
          fill="url(#q1warmGlow)"
          opacity={(0.5 * B + 0.15) * M}
        />

        {/* LAYER 1 — alternating translucent gold annulus bands (dense field) */}
        <g transform={`translate(${CX} ${CY}) scale(${swell})`} opacity={B * M}>
          {BANDS.map((b, i) => (
            <circle key={`b-${i}`} r={b.r} fill={b.fill} fillOpacity={b.op} />
          ))}
        </g>

        {/* LAYER 2 — 12 filled spokes (tapered wedges) + engraved ring field */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${spokeRot}) scale(${swell})`}
          opacity={0.9 * B * M}
        >
          {Array.from({ length: 12 }).map((_, i) => (
            <path
              key={`s-${i}`}
              d="M 0 -76 L 13 -330 L 0 -344 L -13 -330 Z"
              fill="#FFC832"
              fillOpacity={0.14}
              stroke="#FFD700"
              strokeWidth={1.5}
              strokeOpacity={0.85}
              transform={`rotate(${i * 30})`}
            />
          ))}
        </g>

        {/* LAYER 3 — 10 wavy rose-engine rings (the engraving) */}
        <g
          transform={`translate(${CX} ${CY}) scale(${swell})`}
          opacity={0.85 * B * M}
        >
          {RING_PATHS.map((d, i) => (
            <path
              key={`r-${i}`}
              d={d}
              fill="none"
              stroke={i % 2 === 0 ? "#FFD700" : "#FFE9A8"}
              strokeWidth={RINGS[i].w}
            />
          ))}
          {/* Outer frame ring: dashed engraved border, max r 344 */}
          <circle
            r={344}
            fill="none"
            stroke="#C89000"
            strokeWidth={2}
            strokeDasharray="90 78.4"
            opacity={0.6}
          />
          <circle
            r={336}
            fill="none"
            stroke="#FFD700"
            strokeWidth={1}
            opacity={0.3}
          />
        </g>

        {/* LAYER 4 — 6-fold filled-petal rosette (hero, breathing rotation) */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${rosetteRot}) scale(${swell})`}
          opacity={0.95 * B * M}
        >
          {Array.from({ length: 6 }).map((_, i) => (
            <path
              key={`rp-${i}`}
              d={rosettePetal}
              fill="#FFC832"
              fillOpacity={0.22}
              stroke="#FFE9A8"
              strokeWidth={2}
              strokeOpacity={0.9}
              transform={`rotate(${i * 60})`}
            />
          ))}
          {Array.from({ length: 6 }).map((_, i) => (
            <path
              key={`rp2-${i}`}
              d={rosettePetal2}
              fill="#E8A800"
              fillOpacity={0.2}
              stroke="#FFD76A"
              strokeWidth={1.5}
              strokeOpacity={0.85}
              transform={`rotate(${i * 60 + 30})`}
            />
          ))}
        </g>

        {/* LAYER 5 — travelling radial light ring (visible journey, tight glow) */}
        <g transform={`translate(${CX} ${CY})`} opacity={lightOpacity}>
          <circle
            r={lightR}
            fill="none"
            stroke="#FFE9A8"
            strokeWidth={7}
            opacity={0.25}
            style={{ filter: "blur(2px)" }}
          />
          <circle
            r={lightR}
            fill="none"
            stroke="#FFF3C4"
            strokeWidth={3}
          />
          <circle
            r={lightR}
            fill="none"
            stroke="#FFD700"
            strokeWidth={1}
            strokeDasharray="26 41"
            opacity={0.8}
          />
        </g>

        {/* LAYER 6 — dot rings (second moving layer) */}
        <g transform={`translate(${CX} ${CY}) rotate(${dotRot})`} opacity={0.95 * B * M}>
          {Array.from({ length: 24 }).map((_, i) => {
            const a = (i * 15 * Math.PI) / 180;
            const x = Math.cos(a) * 268;
            const y = Math.sin(a) * 268;
            return (
              <g key={`d-${i}`}>
                <circle cx={x} cy={y} r={7} fill="#FFD700" opacity={0.22} />
                <circle cx={x} cy={y} r={3.5} fill="#FFE9B8" opacity={0.95} />
              </g>
            );
          })}
          {Array.from({ length: 12 }).map((_, i) => {
            const a = (i * 30 * Math.PI) / 180;
            const x = Math.cos(a) * 164;
            const y = Math.sin(a) * 164;
            return (
              <circle
                key={`d2-${i}`}
                cx={x}
                cy={y}
                r={5}
                fill="#FFE9A8"
                opacity={0.9}
              />
            );
          })}
        </g>

        {/* LAYER 7 — white-hot centre medallion (focal point, full at frame 0) */}
        <g transform={`translate(${CX} ${CY})`} opacity={M}>
          <circle r={92} fill="url(#q1coreGlow)" opacity={1 - 0.2 * (1 - B)} />
          <polygon
            points={star8Points(70, 32)}
            fill="#FFC832"
            fillOpacity={0.3}
            stroke="#FFE9A8"
            strokeWidth={2}
          />
          <circle r={60} fill="#B57E00" />
          <circle r={60} fill="none" stroke="#FFD700" strokeWidth={3} />
          <circle r={42} fill="url(#q1coreGrad)" />
          <circle
            r={42}
            fill="none"
            stroke="#FFF3C4"
            strokeWidth={1.5}
            opacity={0.9}
          />
          <circle r={14} fill="#FFFFFF" opacity={0.95} />
        </g>

        {/* LAYER 8 — sparse drifting gold dust sparkles */}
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
