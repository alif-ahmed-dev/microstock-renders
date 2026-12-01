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
 * LOOP: 15 s, 60 fps, 900 frames. Every animated value is a pure
 * function of p = frame/900 with whole cycles only; warped phase
 * u = p + 0.07*sin(4*pi*p) drives the pulse (u(0)=0, u(1)=1).
 * Burst pulses scale 1.00 -> 1.11 -> 1.00 (2 cycles), rays shimmer,
 * halftone patches drift, swoosh arcs rotate a few degrees and return.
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

// ---- jagged burst polygon (56 rays, seeded irregular lengths,
// horizontal bias — the reference burst is wider than tall, spikes
// longest left/right) ----
const buildBurst = (): string => {
  const rand = mulberry32(901447);
  const pts: string[] = [];
  const rays = 56;
  for (let i = 0; i < rays * 2; i++) {
    const a = (i * Math.PI) / rays - Math.PI / 2;
    // Horizontal rays stretch further (reference: wide star, not a sun)
    const hBias = 1 + 0.38 * Math.abs(Math.cos(a));
    let r: number;
    if (i % 2 === 0) {
      // long ray — most reach the frame edges, a few hero rays go past
      r = (400 + rand() * 240) * hBias;
      if (rand() < 0.16) r = (640 + rand() * 80) * hBias;
    } else {
      // short valley between rays
      r = (280 + rand() * 100) * hBias;
    }
    pts.push(
      `${(CX + Math.cos(a) * r).toFixed(1)},${(CY + Math.sin(a) * r).toFixed(1)}`,
    );
  }
  return pts.join(" ");
};
const BURST = buildBurst();

// ---- radiating speed lines (seeded) ----
type SpeedLine = {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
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
      x1: CX + Math.cos(a) * r0,
      y1: CY + Math.sin(a) * r0,
      x2: CX + Math.cos(a) * r1,
      y2: CY + Math.sin(a) * r1,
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

  // Warped loop phase — every cyclic motion runs on u (u(0)=0, u(1)=1).
  // Warp 0.07: du/dp stays > 0 always (0.09 briefly reversed the
  // phase — sloppy). Breathe now comes from a bigger pulse instead.
  const u = p + 0.07 * Math.sin(4 * Math.PI * p);
  // Burst pulse: 1.00 at frame 0, 1.11 at the quarters, 1.00 at the seam.
  const burstScale = 1 + 0.055 * (1 - Math.cos(4 * Math.PI * u));
  // Tiny rotation that returns to 0 at the seam.
  const burstRot = 2 * Math.sin(2 * Math.PI * p);
  // Ray shimmer — 2 whole cycles, two phase groups.
  const shimA = 0.85 + 0.15 * Math.sin(4 * Math.PI * u);
  const shimB = 0.85 + 0.15 * Math.sin(4 * Math.PI * u + Math.PI);
  // Halftone drift — 1 whole cycle, returns exactly.
  const htDx = 12 * Math.sin(2 * Math.PI * p);
  const htDy = 9 * Math.cos(2 * Math.PI * p);
  const htO = 0.82 + 0.18 * Math.sin(4 * Math.PI * u + Math.PI / 2);
  // Swoosh arcs rotate a few degrees and return.
  const swooshRot = 6 * Math.sin(2 * Math.PI * p);
  const swooshScale = 1 + 0.03 * Math.sin(2 * Math.PI * p);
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
          {/* Orange core: lighter in the middle, deep orange at the edge */}
          <radialGradient id="cbCore" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFB347" />
            <stop offset="55%" stopColor="#FF8C1A" />
            <stop offset="100%" stopColor="#FF7A1A" />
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
            strokeWidth={3}
            strokeLinejoin="round"
            opacity={shimA}
          />
          {/* Smaller, hotter core — the burst must read as a star, not a sun */}
          <ellipse
            cx={CX}
            cy={CY}
            rx={190}
            ry={140}
            fill="url(#cbCore)"
            opacity={0.85 * shimB}
          />
        </g>

        {/* LAYER 4 — radiating speed lines (thin, dense, like the reference) */}
        <g opacity={shimA}>
          {SPEED_LINES.map((l, i) => (
            <line
              key={`s-${i}`}
              x1={l.x1}
              y1={l.y1}
              x2={l.x2}
              y2={l.y2}
              stroke={l.color}
              strokeWidth={l.w}
              strokeLinecap="round"
              opacity={l.o}
            />
          ))}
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

        {/* LAYER 7 — white swoosh arcs: thin diagonal brush strokes,
            NOT concentric rings (the v1 rings read as a smile) */}
        <g
          transform={`translate(${CX} ${CY}) rotate(${swooshRot}) scale(${swooshScale}) translate(${-CX} ${-CY})`}
        >
          {/* main sweeping curve across the lower-middle */}
          <path
            d="M 300 260 C 550 430, 850 480, 1090 300"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={7}
            strokeLinecap="round"
            opacity={0.95}
          />
          {/* small crescent, bottom-left */}
          <path
            d="M 430 600 C 600 510, 820 500, 990 570"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={5}
            strokeLinecap="round"
            opacity={0.9}
          />
          {/* top-right curve */}
          <path
            d="M 830 110 C 960 170, 1050 260, 1100 370"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={5}
            strokeLinecap="round"
            opacity={0.85}
          />
        </g>
      </svg>
    </AbsoluteFill>
  );
};
