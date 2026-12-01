import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * ComicBurst — purple/orange comic burst background (Remotion 2D, code-only).
 *
 * REMAKE of the user's reference screenshot (image-901447df.png):
 * deep purple field, huge jagged orange burst in the centre, halftone
 * dot fields, thin radiating speed lines, white swoosh arcs, dark purple
 * curved strokes. Rich, dense, layered — the opposite of our thin
 * sparse gold lines. Palette purple/orange/white ONLY — no gold wash.
 *
 * JOB: comic / pop-art / YouTube intro / stage background — a buyer
 * drops this behind a title, an intro, or a poster-style slide.
 * FULL-SCREEN background (purple field is the design), so the
 * black-corner gate does NOT apply here.
 *
 * v4 (2026-12-01): central radial-gradient disc REMOVED — flat orange,
 * rays converge to a point, no sun. 72 needle rays with mixed valleys
 * (broad spikes + needles) + 3 gap sectors for wide purple wedges;
 * 6 thin white swooshes instead of 3 thick ones.
 * MOTION v4.1: BLAST, not breathe — asymmetric energy e(p): fast
 * smoothstep expansion in the first 12% of the loop, slow cosine
 * settle back; e'(0)=e'(1)=0 so the loop joint stays clean.
 * Burst 1.00->1.20, speed lines streak outward +260px at the peak.
 *
 * LOOP: 15 s, 60 fps, 900 frames. Every animated value is a pure
 * function of p = frame/900 with whole cycles only; warped phase
 * u = p + 0.07*sin(4*pi*p) drives the pulse (u(0)=0, u(1)=1).
 * Burst BLASTS 1.00 -> 1.20 in the first 12% of the loop, then settles
 * slowly back (1 cycle); rays shimmer, halftone patches drift, swoosh
 * arcs rotate a few degrees and return.
 *
 * All randomness is seeded (mulberry32) at module scope — no
 * Math.random() at render time.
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

const CX = 650;
const CY = 350;
const N = 900;

// ---- jagged burst polygon (72 rays, seeded irregular lengths,
// horizontal bias — the reference burst is wider than tall, spikes
// longest left/right).
// v4: NEEDLE rays. Valleys cut DEEP (r 110-200) so the purple wedges
// between ray groups are wide and the rays read sharp, not blunt.
// 3 seeded "gap sectors" cut valleys to r ~65-110, opening big
// purple areas like the reference (top-left / bottom). NO central
// disc — the burst is FLAT orange, rays converging to a point. ----
const buildBurst = (): string => {
  const rand = mulberry32(901447);
  const pts: string[] = [];
  const rays = 72;
  // 3 wide purple gap sectors (seeded centre angles, ~16 deg half-width)
  const gapCenters = [rand() * Math.PI * 2, rand() * Math.PI * 2, rand() * Math.PI * 2];
  const GAP_HALF = 0.14;
  const inGap = (a: number): boolean => {
    for (const g of gapCenters) {
      let d = Math.abs(a - g) % (Math.PI * 2);
      if (d > Math.PI) d = Math.PI * 2 - d;
      if (d < GAP_HALF) return true;
    }
    return false;
  };
  for (let i = 0; i < rays * 2; i++) {
    const a = (i * Math.PI) / rays - Math.PI / 2;
    // Horizontal rays stretch further (reference: wide star, not a sun)
    const hBias = 1 + 0.5 * Math.abs(Math.cos(a));
    let r: number;
    if (i % 2 === 0) {
      // long needle ray — most reach the frame edges, a few hero rays go past
      r = (400 + rand() * 260) * hBias;
      if (rand() < 0.16) r = (620 + rand() * 90) * hBias;
    } else if (inGap(a)) {
      // gap-sector valley — a wide purple wedge, not a hole to the centre
      r = 120 + rand() * 60;
    } else if (rand() < 0.5) {
      // shallow valley — broad triangular spike (the solid orange mass)
      r = 260 + rand() * 80;
    } else {
      // deep valley — thin needle spike between broad ones
      r = 140 + rand() * 80;
    }
    pts.push(
      `${(CX + Math.cos(a) * r).toFixed(1)},${(CY + Math.sin(a) * r).toFixed(1)}`,
    );
  }
  return pts.join(" ");
};
const BURST = buildBurst();

// ---- radiating speed lines (seeded) — stored as angle + radii so the
// blast can streak them outward (r1 extends with blast energy e) ----
type SpeedLine = {
  a: number;
  r0: number;
  r1: number;
  w: number;
  color: string;
  o: number;
};
const buildSpeedLines = (): SpeedLine[] => {
  const rand = mulberry32(20261201);
  const lines: SpeedLine[] = [];
  for (let i = 0; i < 140; i++) {
    const a = rand() * Math.PI * 2;
    const r0 = 235 + rand() * 45;
    const r1 = 470 + rand() * 310; // many run off-frame, like the reference
    const pick = rand();
    const color =
      pick < 0.68 ? "#2A0066" : pick < 0.88 ? "#FF9E2E" : "#FFFFFF";
    lines.push({
      a,
      r0,
      r1,
      w: 1 + rand() * 2.2,
      color,
      o: 0.45 + rand() * 0.45,
    });
  }
  return lines;
};
const SPEED_LINES = buildSpeedLines();

export const ComicBurst: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N;

  // BLAST ENERGY e(p) — asymmetric comic-blast cycle, ONE blast per loop.
  // Fast explosive expansion in the first ~12% of the loop, slow settle
  // back over the rest, returning EXACTLY to the start state.
  // C1-continuous by construction: smoothstep rise (e'=0 at both ends)
  // + cosine settle (e'=0 at both ends) => e'(0)=e'(1)=0, so the loop
  // joint has no velocity pop. v4 replaced the slow 2-cycle pulse
  // (1.00->1.11 breathe) — a comic blast must EXPLODE, not breathe.
  const BLAST_T = 0.12;
  let e: number;
  if (p < BLAST_T) {
    const t = p / BLAST_T;
    e = t * t * (3 - 2 * t);
  } else {
    const s = (p - BLAST_T) / (1 - BLAST_T);
    e = (1 + Math.cos(Math.PI * s)) / 2;
  }
  // Burst scale 1.00 -> 1.20 at the blast peak, back to 1.00 at the seam.
  const burstScale = 1 + 0.2 * e;
  // Small rotation that rides the blast out and returns with it.
  const burstRot = 3 * e;
  // Ray shimmer rides the blast (brighter at the peak).
  const shimA = 0.82 + 0.18 * e;
  // Halftone drift — 1 whole cycle, returns exactly.
  const htDx = 12 * Math.sin(2 * Math.PI * p);
  const htDy = 9 * Math.cos(2 * Math.PI * p);
  const htO = 0.7 + 0.3 * e;
  // Swoosh arcs rotate a few degrees and sweep outward with the blast.
  const swooshRot = 6 * Math.sin(2 * Math.PI * p);
  const swooshScale = 1 + 0.06 * e;
  // Dark strokes counter-rotate slightly.
  const strokeRot = -3.5 * Math.sin(2 * Math.PI * p);

  return (
    <AbsoluteFill style={{ backgroundColor: "#5600D8", overflow: "hidden" }}>
      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ display: "block" }}
      >
        <defs>
          {/* Purple field: brighter near the burst, darker at the corners */}
          <radialGradient
            id="cbField"
            cx="50%"
            cy="48%"
            r="75%"
          >
            <stop offset="0%" stopColor="#7A1FE8" />
            <stop offset="45%" stopColor="#5B00E6" />
            <stop offset="80%" stopColor="#3D00A8" />
            <stop offset="100%" stopColor="#2E0085" />
          </radialGradient>
          {/* Soft dark-purple blob (corner depth, no blur filter needed) */}
          <radialGradient id="cbBlob" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#1E004D" stopOpacity="0.85" />
            <stop offset="60%" stopColor="#2A0066" stopOpacity="0.4" />
            <stop offset="100%" stopColor="#2A0066" stopOpacity="0" />
          </radialGradient>
          {/* Halftone dot patterns (cheap: pattern fill, not 800 circles) */}
          <pattern
            id="cbHtPurple"
            width="15"
            height="15"
            patternUnits="userSpaceOnUse"
          >
            <circle cx="7.5" cy="7.5" r="4.6" fill="#4A00B8" />
          </pattern>
          <pattern
            id="cbHtOrange"
            width="14"
            height="14"
            patternUnits="userSpaceOnUse"
          >
            <circle cx="7" cy="7" r="4.4" fill="#FF8C1A" />
          </pattern>
          {/* Halftone fade: dots hidden near the burst centre, shown far out */}
          <radialGradient
            id="cbHtMask"
            cx="50.8%"
            cy="48.6%"
            r="72%"
          >
            <stop offset="0%" stopColor="#000000" />
            <stop offset="52%" stopColor="#000000" />
            <stop offset="78%" stopColor="#FFFFFF" />
            <stop offset="100%" stopColor="#FFFFFF" />
          </radialGradient>
          <mask id="cbHtFade" maskUnits="userSpaceOnUse" x="0" y="0" width="1280" height="720">
            <rect width="1280" height="720" fill="url(#cbHtMask)" />
          </mask>
        </defs>

        {/* LAYER 0 — purple field */}
        <rect width="1280" height="720" fill="url(#cbField)" />

        {/* LAYER 1 — dark purple corner blobs (depth, like the reference) */}
        <ellipse cx="150" cy="110" rx="280" ry="190" fill="url(#cbBlob)" />
        <ellipse cx="1160" cy="640" rx="300" ry="200" fill="url(#cbBlob)" />
        <ellipse cx="1240" cy="60" rx="200" ry="140" fill="url(#cbBlob)" />
        <ellipse cx="60" cy="660" rx="200" ry="140" fill="url(#cbBlob)" />

        {/* LAYER 2 — halftone patch, bottom-left (behind the burst) */}
        <g
          transform={`translate(${htDx * 0.6} ${htDy * 0.6})`}
          opacity={htO}
          mask="url(#cbHtFade)"
        >
          <rect x="0" y="440" width="470" height="280" fill="url(#cbHtPurple)" />
        </g>

        {/* LAYER 3 — the orange jagged burst (pulses + shimmers) */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${burstRot}) scale(${burstScale}) translate(${-CX} ${-CY})`}
        >
          <polygon
            points={BURST}
            fill="#FF8A1A"
            stroke="#E85D04"
            strokeWidth={2.5}
            strokeLinejoin="round"
            opacity={shimA}
          />
          {/* v4: NO central disc — flat orange, rays converge to a point.
              The v3 radial-gradient core read as a sun; deleted. */}
        </g>

        {/* LAYER 4 — radiating speed lines (thin, dense, like the reference).
            Streak outward with the blast: outer ends extend +260*e, inner
            ends +60*e, opacity rides e. */}
        <g opacity={shimA}>
          {SPEED_LINES.map((l, i) => {
            const r0e = l.r0 + 60 * e;
            const r1e = l.r1 + 260 * e;
            return (
              <line
                key={`s-${i}`}
                x1={CX + Math.cos(l.a) * r0e}
                y1={CY + Math.sin(l.a) * r0e}
                x2={CX + Math.cos(l.a) * r1e}
                y2={CY + Math.sin(l.a) * r1e}
                stroke={l.color}
                strokeWidth={l.w}
                strokeLinecap="round"
                opacity={Math.min(1, l.o * (0.75 + 0.45 * e))}
              />
            );
          })}
        </g>

        {/* LAYER 5 — halftone patches over the burst edges (top-right + right) */}
        <g
          transform={`translate(${htDx} ${htDy})`}
          opacity={htO}
          mask="url(#cbHtFade)"
        >
          <rect x="840" y="0" width="440" height="320" fill="url(#cbHtPurple)" />
          <rect x="1040" y="260" width="240" height="300" fill="url(#cbHtOrange)" />
        </g>

        {/* LAYER 6 — dark purple curved strokes (thick, sweeping) */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${strokeRot}) translate(${-CX} ${-CY})`}
          opacity={0.85}
        >
          <path
            d="M -20 130 Q 640 -50 1300 100"
            fill="none"
            stroke="#2A0066"
            strokeWidth={20}
            strokeLinecap="round"
          />
          <path
            d="M 1280 700 Q 950 520 760 720"
            fill="none"
            stroke="#2A0066"
            strokeWidth={16}
            strokeLinecap="round"
          />
          <path
            d="M -20 630 Q 210 480 60 290"
            fill="none"
            stroke="#2A0066"
            strokeWidth={12}
            strokeLinecap="round"
          />
        </g>

        {/* LAYER 7 — white swoosh arcs: THIN, six of them (v4 — the
            reference has several thin swooshes, not 3 thick ones) */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${swooshRot}) scale(${swooshScale}) translate(${-CX} ${-CY})`}
        >
          {/* main sweeping curve across the lower-middle */}
          <path
            d="M 300 260 C 550 430, 850 480, 1090 300"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={3.5}
            strokeLinecap="round"
            opacity={0.95}
          />
          {/* small crescent, bottom-left */}
          <path
            d="M 430 600 C 600 510, 820 500, 990 570"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={3}
            strokeLinecap="round"
            opacity={0.9}
          />
          {/* top-right curve */}
          <path
            d="M 830 110 C 960 170, 1050 260, 1100 370"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={2.5}
            strokeLinecap="round"
            opacity={0.85}
          />
          {/* top-left thin arc */}
          <path
            d="M 120 300 C 260 180, 420 150, 560 200"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={3}
            strokeLinecap="round"
            opacity={0.85}
          />
          {/* bottom-right thin arc */}
          <path
            d="M 900 640 C 1050 580, 1180 560, 1260 480"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={2.5}
            strokeLinecap="round"
            opacity={0.85}
          />
          {/* mid-left thin arc */}
          <path
            d="M 180 500 C 300 420, 420 400, 520 440"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={3}
            strokeLinecap="round"
            opacity={0.9}
          />
        </g>
      </svg>
    </AbsoluteFill>
  );
};
