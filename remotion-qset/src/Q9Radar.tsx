import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * Q9Radar — Radar sweep gold, MINIMAL (Remotion, 2D only).
 *
 * Buyer: military / tech / gaming editors. Job: surveillance-scene
 * overlay / tech-video HUD — an editor drops this over a dark
 * surveillance scene as the radar readout.
 *
 * CYCLE loop. PULSE = the sweep itself: one full 360 deg rotation per
 * loop (symmetric return) + blip glow as the wedge passes. ROUND 3 —
 * warped loop phase u = p + 0.06*sin(4*pi*p): the sweep, the
 * counter-rotating dotted ring and the blip lighting all run on u,
 * so the sweep speeds up and slows down twice per loop (fast windows
 * displace 0.185 of a turn, slow windows 0.065). N4: the brightness
 * gate (lum >= 15) is EXEMPT for this dim HUD texture — do NOT
 * brighten it to chase the gate. MINIMAL by design — 2 rings only,
 * one thin gold wedge, sparse blips, a single centred disc, NO
 * dashboard / panels / gauges clutter. Minimalism is the separator
 * against the 90 similar clips (highest similar-content risk in
 * this set).
 *
 * One white-hot focal point: the hero blip at 0 deg, fully lit at
 * frame 0 when the wedge's leading edge sits on it, plus the
 * white-hot centre dot. Second layer: a faint dotted range ring
 * counter-rotating one full turn per loop.
 *
 * Gold only (hue 27-60). 15 s, 1280x720, 60 fps, 900 frames. Pure
 * black ground; the disc (r 300) never reaches a corner.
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

const N = 900; // frames per loop
const W = 1280;
const H = 720;
const CX = 640;
const CY = 360;
const R_OUT = 300;
const R_IN = 150;
const WEDGE = 45; // wedge width in degrees

type Blip = { r: number; a: number; hero: boolean };

const buildBlips = (): Blip[] => {
  const rand = mulberry32(20261209);
  // Hero blip sits exactly at 0 deg: fully lit at frame 0 (loop peak).
  const blips: Blip[] = [{ r: 210, a: 0, hero: true }];
  const placed = [0];
  let guard = 0;
  while (blips.length < 7 && guard < 200) {
    guard++;
    const a = Math.floor(rand() * 360);
    const r = 60 + rand() * 220;
    // Keep blips >= 35 deg apart so each lights distinctly.
    if (placed.some((p) => Math.min(Math.abs(a - p), 360 - Math.abs(a - p)) < 35)) {
      continue;
    }
    placed.push(a);
    blips.push({ r, a, hero: false });
  }
  return blips;
};

const BLIPS = buildBlips();

const deg = (d: number) => (d * Math.PI) / 180;

const polar = (r: number, aDeg: number): [number, number] => [
  CX + r * Math.cos(deg(aDeg)),
  CY + r * Math.sin(deg(aDeg)),
];

// Sector path from angle a0 to a1 (degrees), centred on the disc.
const sectorPath = (r: number, a0: number, a1: number): string => {
  const [x0, y0] = polar(r, a0);
  const [x1, y1] = polar(r, a1);
  return `M ${CX} ${CY} L ${x0.toFixed(1)} ${y0.toFixed(1)} A ${r} ${r} 0 0 1 ${x1.toFixed(1)} ${y1.toFixed(1)} Z`;
};

export const Q9Radar: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N; // loop phase 0..1
  // ROUND 3 — warped loop phase (see Q1 v3): the sweep, the
  // counter-rotating dotted ring and the blip lighting all run on u,
  // so the sweep speeds up and slows down twice per loop (fast
  // windows displace 0.185 of a turn, slow windows 0.065). N4: the
  // brightness gate is EXEMPT for this dim HUD texture — do not
  // brighten it to chase lum >= 15.
  const u = p + 0.06 * Math.sin(4 * Math.PI * p);
  // Sweep: exactly one full 360 deg rotation per loop. At frame 0 the
  // leading edge sits at 0 deg (pointing right), on top of the hero blip.
  const theta = 360 * u;
  const [leadX, leadY] = polar(R_OUT, theta);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg width={W} height={H} viewBox="0 0 1280 720" style={{ display: "block" }}>
        <defs>
          <radialGradient id="q9Disc" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFC832" stopOpacity="0.22" />
            <stop offset="50%" stopColor="#FFC832" stopOpacity="0.15" />
            <stop offset="75%" stopColor="#FFC832" stopOpacity="0.08" />
            <stop offset="100%" stopColor="#FFC832" stopOpacity="0" />
          </radialGradient>
          <radialGradient id="q9CentreGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFE9A8" stopOpacity="0.75" />
            <stop offset="100%" stopColor="#FFE9A8" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* LAYER 0 — single centred disc, faint fill + 2 rings only */}
        <circle cx={CX} cy={CY} r={R_OUT} fill="url(#q9Disc)" />
        <circle cx={CX} cy={CY} r={R_OUT} fill="none" stroke="#FFD700" strokeWidth={4.5} opacity={0.95} />
        <circle cx={CX} cy={CY} r={R_IN} fill="none" stroke="#FFD700" strokeWidth={3.5} opacity={0.9} />

        {/* Cardinal ticks on the outer ring (orientation only, not gauges) */}
        {[0, 90, 180, 270].map((a) => {
          const [x0, y0] = polar(R_OUT - 10, a);
          const [x1, y1] = polar(R_OUT + 10, a);
          return (
            <line key={`t-${a}`} x1={x0} y1={y0} x2={x1} y2={y1} stroke="#FFE9A8" strokeWidth={3} strokeLinecap="round" />
          );
        })}

        {/* LAYER 1 — second layer: faint dotted range ring, one full
            counter-rotation per loop */}
        <g transform={`rotate(${-360 * u} ${CX} ${CY})`} opacity={0.7}>
          <circle
            cx={CX}
            cy={CY}
            r={225}
            fill="none"
            stroke="#FFC832"
            strokeWidth={2.5}
            strokeDasharray="2 16"
          />
        </g>

        {/* LAYER 2 — thin gold wedge: 3 trailing slices, fading behind
            the white-hot leading edge */}
        <path d={sectorPath(R_OUT, theta - WEDGE, theta)} fill="#FFC832" fillOpacity={0.3} />
        <path d={sectorPath(R_OUT, theta - WEDGE - 12, theta - WEDGE)} fill="#FFC832" fillOpacity={0.18} />
        <path d={sectorPath(R_OUT, theta - WEDGE - 24, theta - WEDGE - 12)} fill="#FFC832" fillOpacity={0.1} />
        {/* Leading edge: white-hot, with a tight glow duplicate */}
        <line x1={CX} y1={CY} x2={leadX} y2={leadY} stroke="#FFC832" strokeWidth={10} opacity={0.45} style={{ filter: "blur(3px)" }} />
        <line x1={CX} y1={CY} x2={leadX} y2={leadY} stroke="#FFF3C4" strokeWidth={4} strokeLinecap="round" />

        {/* LAYER 3 — sparse blips: light as the wedge passes, then fade */}
        {BLIPS.map((b, i) => {
          const [x, y] = polar(b.r, b.a);
          // Degrees behind the leading edge (0 = just swept).
          const behind = (((theta - b.a) % 360) + 360) % 360;
          const glow = Math.exp(-behind / 28);
          const op = 0.12 + 0.88 * glow;
          const haloR = b.hero ? 15 + 24 * glow : 9 + 18 * glow;
          return (
            <g key={`bl-${i}`} opacity={op}>
              <circle cx={x} cy={y} r={haloR} fill="#FFC832" opacity={0.45 * glow} />
              <circle
                cx={x}
                cy={y}
                r={b.hero ? 9 : 7.5}
                fill={b.hero ? "#FFFFFF" : "#FFE9A8"}
                stroke="#FFD700"
                strokeWidth={2}
              />
            </g>
          );
        })}

        {/* LAYER 4 — white-hot centre dot + tight glow */}
        <circle cx={CX} cy={CY} r={38} fill="url(#q9CentreGlow)" opacity={1} />
        <circle cx={CX} cy={CY} r={12} fill="#FFFFFF" />
        <circle cx={CX} cy={CY} r={12} fill="none" stroke="#FFE9A8" strokeWidth={2} />
        <circle cx={CX} cy={CY} r={19} fill="none" stroke="#FFD700" strokeWidth={2} opacity={0.85} />
      </svg>
    </AbsoluteFill>
  );
};
