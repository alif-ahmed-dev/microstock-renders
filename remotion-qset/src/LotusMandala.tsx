import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * LotusMandala — PROOF VIDEO (Remotion, primary stack), v2.
 *
 * Rebuild of the seller video "Luxury Gold Lotus Mandala Looping
 * Background" (Eko Adi Siswanto, Vecteezy 89894650) — see
 * PROOF_TARGET.md. 15 s, 1280x720, 60 fps, 900 frames, CYCLE loop,
 * pure black overlay ground (corners exactly 0, Screen blend).
 *
 * v2 redesign (after LOOKING at the seller's frame 0): the seller's
 * look is a DENSE LINE-ART LATTICE filling the whole frame — big
 * overlapping circles, arcs, diamonds, translucent gold petals and a
 * warm centre glow — NOT one solid flower on empty black (v1's
 * thin/sparse failure, same as the rejected P-set). v2 rebuilds that
 * lattice: warm glow + 8 big overlapping circles + 8+8 petal lattice
 * (outline + translucent fill) + 8 diamonds + dot ring + 8-point star
 * centre + 12-fold rosette + frame ring + dust. Gold-only palette
 * (hue 27-60 deg), 8-fold (NO 6-point/hexagram stars anywhere),
 * Ramadan/Eid luxury — NOT Diwali.
 *
 * Morph (AJ20 pulse first): states flower -> ring -> burst -> ring ->
 * flower, 5.0 s period x 3 = 15 s (period divides duration exactly,
 * AJ25). Morph parameter m = sin(pi * phase) over each 300-frame
 * period: m=0 flower (brightest, frame 0 = loop peak), m=1 burst
 * (trough, mid-loop). EVERY layer breathes with m (global breath
 * B = 1 - 0.45*m) so the whole frame breathes like the seller's
 * (33 -> 192). dm/dphase is MAXIMUM at the loop boundary, so motion
 * never stops at the seam (velocity gate). Every rotation is a whole
 * number of symmetry steps per period, so the pattern is identical
 * across the loop boundary.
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
const PERIOD = 300; // frames per morph cycle; 3 cycles per 900-frame loop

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

// Petal path: teardrop, base at radius r0 from centre, tip at r0 + L,
// width W. Drawn pointing up (-y); the caller rotates it into place.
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

// Big overlapping lattice circles: 4 axial + 4 diagonal, all clipped by
// the frame edges like the seller's (none reaches a corner).
const CIRCLES: { dx: number; dy: number; r: number }[] = [
  { dx: 170, dy: 0, r: 330 },
  { dx: -170, dy: 0, r: 330 },
  { dx: 0, dy: 170, r: 330 },
  { dx: 0, dy: -170, r: 330 },
  { dx: 120, dy: 120, r: 300 },
  { dx: -120, dy: 120, r: 300 },
  { dx: 120, dy: -120, r: 300 },
  { dx: -120, dy: -120, r: 300 },
];

export const LotusMandala: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / 900; // loop phase 0..1
  const phase = (frame % PERIOD) / PERIOD; // morph-cycle phase 0..1
  // Morph: 0 = flower, 1 = burst; midpoint 0.5 = ring.
  const m = Math.sin(Math.PI * phase);
  const sm = Math.sin(Math.PI * m); // ring-dip shaper (0 at ends, 1 at m=0.5)

  // Petal geometry as functions of m — flower 300/100/20, ring 130/60/130,
  // burst 290/42/50 (L / W / r0).
  const L = 300 - 10 * m - 165 * sm;
  const W = 100 - 58 * m - 11 * sm;
  const r0 = 20 + 30 * m + 95 * sm;

  // Second ring: smaller petals offset half a step, same morph.
  const L2 = L * 0.62;
  const W2 = W * 0.62;
  const r02 = r0 * 0.78;

  // Rotations: whole symmetry steps per period -> identical at boundary.
  const rot = 45 * phase; // 8-fold petals: 45 deg = identity
  const rosetteRot = 30 * phase; // 12-fold rosette: 30 deg = identity
  const dotRot = 22.5 * phase; // 16-dot ring: 22.5 deg = identity
  const diamondRot = 45 * phase; // 8 diamonds: 45 deg = identity
  const frameRot = 45 * phase; // 8-arc frame ring: 45 deg = identity

  // Global breath: the WHOLE frame breathes with the morph (seller 33->192).
  const B = 1 - 0.45 * m;
  const petalOpacity = (1.0 - 0.3 * m) * B;
  const glowOpacity = 0.5 * (1 - 0.35 * m);
  const circleOpacity = 0.55 * B;
  const circleFillOpacity = 0.07 * B;
  const diamondRadius = 235 + 25 * m;
  const dotRadius = 150 + 30 * m;

  const mainPetal = petalPath(r0, L, W);
  const secondPetal = petalPath(r02, L2, W2);
  const rosettePetal = petalPath(272, 62, 24);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ display: "block" }}
      >
        <defs>
          <linearGradient id="petalGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#FFE9A8" stopOpacity="0.55" />
            <stop offset="35%" stopColor="#FFC832" stopOpacity="0.45" />
            <stop offset="75%" stopColor="#E8A800" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#9A6A00" stopOpacity="0.3" />
          </linearGradient>
          <linearGradient id="petalGrad2" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#FFD76A" stopOpacity="0.5" />
            <stop offset="60%" stopColor="#E8A800" stopOpacity="0.4" />
            <stop offset="100%" stopColor="#7A5200" stopOpacity="0.3" />
          </linearGradient>
          <radialGradient id="coreGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="45%" stopColor="#FFF3C4" />
            <stop offset="80%" stopColor="#FFC832" />
            <stop offset="100%" stopColor="#E8A800" />
          </radialGradient>
          <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFC832" stopOpacity="0.55" />
            <stop offset="60%" stopColor="#FFB347" stopOpacity="0.18" />
            <stop offset="100%" stopColor="#FFB347" stopOpacity="0" />
          </radialGradient>
          <radialGradient id="warmGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#8A5A10" stopOpacity="0.55" />
            <stop offset="55%" stopColor="#6A4208" stopOpacity="0.22" />
            <stop offset="100%" stopColor="#6A4208" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* LAYER 0 — warm centre glow (fades to black by r=460; corners stay 0) */}
        <circle cx={CX} cy={CY} r={460} fill="url(#warmGlow)" opacity={glowOpacity} />

        {/* LAYER 1 — big overlapping lattice circles (the seller's arcs) */}
        <g opacity={circleOpacity}>
          {CIRCLES.map((c, i) => (
            <circle
              key={`c-${i}`}
              cx={CX + c.dx}
              cy={CY + c.dy}
              r={c.r}
              fill="#FFC832"
              fillOpacity={circleFillOpacity / Math.max(circleOpacity, 0.01)}
              stroke="#FFD700"
              strokeWidth={2}
            />
          ))}
        </g>

        {/* LAYER 7 — slow outer frame ring (8 long arcs + thin ring) */}
        <g transform={`translate(${CX} ${CY}) rotate(${frameRot})`} opacity={0.55 * B}>
          <circle
            r={338}
            fill="none"
            stroke="#C89000"
            strokeWidth={2}
            strokeDasharray="140 125.4"
          />
          <circle r={350} fill="none" stroke="#FFD700" strokeWidth={1} opacity={0.25} />
        </g>

        {/* LAYER 2 — faint outer 12-fold rosette outline field (depth) */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${rosetteRot})`}
          opacity={0.38 * B}
        >
          {Array.from({ length: 12 }).map((_, i) => (
            <path
              key={`r-${i}`}
              d={rosettePetal}
              fill="none"
              stroke="#FFD700"
              strokeWidth={1.5}
              transform={`rotate(${i * 30})`}
            />
          ))}
        </g>

        {/* Tight glow: blurred duplicate of the hero lattice (no diffuse haze) */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${rot})`}
          opacity={0.55 * (1 - 0.35 * m) * B}
          style={{ filter: "blur(7px)" }}
        >
          {Array.from({ length: 8 }).map((_, i) => (
            <path
              key={`g-${i}`}
              d={mainPetal}
              fill="url(#petalGrad)"
              transform={`rotate(${i * 45})`}
            />
          ))}
        </g>

        {/* LAYER 3 — main lotus petal lattice, 8-fold hero (outline + translucent fill) */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${rot})`}
          opacity={petalOpacity}
        >
          {Array.from({ length: 8 }).map((_, i) => (
            <path
              key={`p-${i}`}
              d={mainPetal}
              fill="url(#petalGrad)"
              stroke="#FFE9A8"
              strokeWidth={2}
              strokeOpacity={0.9}
              transform={`rotate(${i * 45})`}
            />
          ))}
          {/* Second ring: 8 smaller petals offset half a step */}
          {Array.from({ length: 8 }).map((_, i) => (
            <path
              key={`s-${i}`}
              d={secondPetal}
              fill="url(#petalGrad2)"
              stroke="#FFD76A"
              strokeWidth={1.5}
              strokeOpacity={0.85}
              transform={`rotate(${i * 45 + 22.5})`}
            />
          ))}
        </g>

        {/* LAYER 4 — 8 gold diamonds at the lattice crossings (seller motif) */}
        <g transform={`translate(${CX} ${CY}) rotate(${diamondRot})`} opacity={0.9 * B}>
          {Array.from({ length: 8 }).map((_, i) => {
            const a = (i * 45 * Math.PI) / 180;
            const x = Math.cos(a) * diamondRadius;
            const y = Math.sin(a) * diamondRadius;
            return (
              <polygon
                key={`dm-${i}`}
                points="0,-17 17,0 0,17 -17,0"
                fill="#FFC832"
                fillOpacity={0.18}
                stroke="#FFD700"
                strokeWidth={2}
                transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${-diamondRot})`}
              />
            );
          })}
        </g>

        {/* LAYER 5 — inner ring of small gold dots (second moving layer) */}
        <g transform={`translate(${CX} ${CY}) rotate(${dotRot})`} opacity={0.95 * B}>
          {Array.from({ length: 16 }).map((_, i) => {
            const a = (i * 22.5 * Math.PI) / 180;
            const x = Math.cos(a) * dotRadius;
            const y = Math.sin(a) * dotRadius;
            return (
              <g key={`d-${i}`}>
                <circle cx={x} cy={y} r={9} fill="#FFD700" opacity={0.22} />
                <circle cx={x} cy={y} r={5} fill="#FFE9A8" opacity={0.95} />
              </g>
            );
          })}
        </g>

        {/* LAYER 6 — white-hot centre: 8-point star + medallion (focal point, AJ22) */}
        <g transform={`translate(${CX} ${CY})`}>
          <circle r={86} fill="url(#coreGlow)" opacity={1 - 0.25 * m} />
          <polygon
            points={star8Points(66, 30)}
            fill="#FFC832"
            fillOpacity={0.3}
            stroke="#FFE9A8"
            strokeWidth={2}
          />
          <circle r={58} fill="#B57E00" />
          <circle r={58} fill="none" stroke="#FFD700" strokeWidth={3} />
          <circle r={40} fill="url(#coreGrad)" />
          <circle r={40} fill="none" stroke="#FFF3C4" strokeWidth={1.5} opacity={0.9} />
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
