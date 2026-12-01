import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * Q2InkBleed — gold ink bleed on black (Remotion 2D, code-only).
 *
 * BUYER: wedding invitation / luxury title makers.
 * JOB: "A wedding-title maker puts this behind a gold title in an
 * invitation video — ink spreads, the title sits on it." Elegant
 * ink-bleed title background. Adobe "ink bleed gold black
 * background" 7 videos. 15 s, 1280x720, 60 fps, 900 frames,
 * CYCLE loop, 1.5x (slow), pure black ground, corners exactly 0.
 *
 * DESIGN: a saturated dark-gold ink field (organic blob, lum ~29 at
 * the edge rising to a molten bright-gold pool at the centre) that
 * spreads across black and returns BY COVERAGE — never a bloom,
 * never build-and-drain, never empty black. Inside the ink: bright
 * gold veins, inner bleed-contour rings, a travelling bright bleed
 * front that laps the whole perimeter, satellite ink droplets, and
 * a white-hot molten core. Gold only (hue 27-60 deg). No
 * banned star motifs anywhere.
 *
 * PULSE (AJ20, symmetric return, ONE cycle — 1.5x): morph parameter
 * m = 0.5-0.5*cos(2*pi*p): m = 0 at frame 0, so frame 0 is the loop
 * PEAK (max coverage, veins at full brightness, frame-0 lum >= loop
 * mean); m = 1 at mid-loop (coverage scale 0.85, veins dimmed to
 * 0.45, satellites shrunk to 0.65). The blob edge also carries a
 * slow travelling undulation — lobe phase shifts by exactly 2*pi
 * over the loop, so the edge is identical at the seam. The bleed
 * front travels exactly one full perimeter per loop
 * (stroke-dashoffset = -1000*p on a pathLength=1000 outline).
 * Brightness breath b = 0.5+0.5*cos(2*pi*p) gives a 2:1 breathe
 * ratio on the moving layers. Every animated value is a pure
 * function of p = frame/900 with whole cycles only.
 *
 * All values are pure functions of frame — no Math.random() at render
 * time (seeded RNG precomputed at module scope for veins, droplets
 * and dust).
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

// Organic edge lobes: wavenumber, amplitude, phase, travel direction.
// The travelling phase (+/- 2*pi*p) completes exactly one cycle per loop.
const LOBES: { k: number; amp: number; ph: number; dir: number }[] = [
  { k: 2, amp: 0.03, ph: 0.6, dir: 1 },
  { k: 3, amp: 0.06, ph: 2.1, dir: 1 },
  { k: 5, amp: 0.05, ph: 4.0, dir: -1 },
  { k: 7, amp: 0.035, ph: 1.2, dir: 1 },
];

// Ink blob outline: ellipse (semi-axes a, b) modulated by the lobes,
// scaled by the coverage factor. Sampled densely; the same function
// draws the main field and the inner contour rings.
const blobPath = (a: number, b: number, scale: number, p: number): string => {
  const steps = 120;
  let d = "";
  for (let i = 0; i <= steps; i++) {
    const th = (i / steps) * Math.PI * 2;
    const cos = Math.cos(th);
    const sin = Math.sin(th);
    const rE = (a * b) / Math.sqrt((b * cos) ** 2 + (a * sin) ** 2);
    let wob = 1;
    for (const L of LOBES) {
      wob += L.amp * Math.sin(L.k * th + L.ph + L.dir * 2 * Math.PI * p);
    }
    const r = rE * wob * scale;
    const x = CX + cos * r;
    const y = CY + sin * r;
    d += `${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)} `;
  }
  return d + "Z";
};

// Bright gold veins inside the ink (clipped to the blob at render time).
const buildVeins = (): string[] => {
  const rand = mulberry32(20261202);
  const veins: string[] = [];
  for (let v = 0; v < 7; v++) {
    const y0 = -100 + rand() * 200;
    const dy1 = -35 + rand() * 70;
    const dy2 = -35 + rand() * 70;
    const dy3 = -30 + rand() * 60;
    veins.push(
      `M ${CX - 260} ${CY + y0} ` +
        `C ${CX - 130} ${CY + y0 + dy1}, ${CX + 130} ${CY + y0 + dy2}, ` +
        `${CX + 260} ${CY + y0 + dy3}`,
    );
  }
  return veins;
};

const VEINS = buildVeins();

// Small organic satellite ink droplets on a ring around the main field.
type Sat = { x: number; y: number; d: string; k: number; ph: number };
const buildSats = (): Sat[] => {
  const rand = mulberry32(20261203);
  const sats: Sat[] = [];
  const angles = [20, 65, 110, 155, 200, 245, 290, 335];
  angles.forEach((deg, idx) => {
    const a = (deg * Math.PI) / 180;
    const x = CX + 480 * Math.cos(a);
    const y = CY + 285 * Math.sin(a);
    const r = 18 + rand() * 22;
    const lobes = 3 + Math.floor(rand() * 3);
    const ph = rand() * Math.PI * 2;
    const amp = 0.12 + rand() * 0.1;
    let d = "";
    for (let i = 0; i <= 48; i++) {
      const th = (i / 48) * Math.PI * 2;
      const rr = r * (1 + amp * Math.sin(lobes * th + ph));
      const px = x + Math.cos(th) * rr;
      const py = y + Math.sin(th) * rr;
      d += `${i === 0 ? "M" : "L"} ${px.toFixed(1)} ${py.toFixed(1)} `;
    }
    sats.push({
      x,
      y,
      d: d + "Z",
      k: 2 + (idx % 3), // whole twinkle cycles per loop
      ph: rand() * Math.PI * 2,
    });
  });
  return sats;
};

const SATS = buildSats();

type DustDot = { x: number; y: number; r: number; k: number; phase: number };

const buildDust = (count: number): DustDot[] => {
  const rand = mulberry32(20261204);
  const dots: DustDot[] = [];
  let guard = 0;
  while (dots.length < count && guard < 800) {
    guard++;
    // Dust lives inside the ink field (central ellipse, well clear of corners).
    const x = CX - 200 + rand() * 400;
    const y = CY - 120 + rand() * 240;
    dots.push({
      x,
      y,
      r: 1.5 + rand() * 2,
      k: 2 + Math.floor(rand() * 4),
      phase: rand() * Math.PI * 2,
    });
  }
  return dots;
};

const DUST = buildDust(30);

export const Q2InkBleed: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N; // loop phase 0..1

  // ONE morph cycle (1.5x): 0 at frame 0 (peak coverage), 1 at mid-loop.
  const m = 0.5 - 0.5 * Math.cos(2 * Math.PI * p);
  const b = 1 - m; // brightness breath: 1 at frame 0, 0 at mid-loop
  const coverage = 1 - 0.15 * m; // ink coverage returns by +/-0.15 in radius
  const veinOpacity = 0.45 + 0.55 * b;
  const rimOpacity = 0.4 + 0.6 * b;
  const poolOpacity = 0.75 + 0.25 * b;
  const satScale = 1 - 0.35 * m;
  // Bleed front: one full perimeter lap per loop.
  const dashOffset = -1000 * p;

  const mainPath = blobPath(380, 250, coverage, p);
  const contour1 = blobPath(380, 250, coverage * 0.68, p);
  const contour2 = blobPath(380, 250, coverage * 0.42, p);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ display: "block" }}
      >
        <defs>
          <radialGradient id="q2inkGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#553A00" />
            <stop offset="55%" stopColor="#3A2A00" />
            <stop offset="100%" stopColor="#2A1C00" />
          </radialGradient>
          <radialGradient id="q2poolGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFF3C4" />
            <stop offset="45%" stopColor="#FFC832" />
            <stop offset="80%" stopColor="#E8A800" />
            <stop offset="100%" stopColor="#8A5A00" />
          </radialGradient>
          <radialGradient id="q2coreGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="55%" stopColor="#FFF3C4" />
            <stop offset="100%" stopColor="#FFC832" />
          </radialGradient>
          <clipPath id="q2clip">
            <path d={mainPath} />
          </clipPath>
        </defs>

        {/* LAYER 0 — satellite ink droplets (second moving layer) */}
        <g opacity={0.95}>
          {SATS.map((s, i) => (
            <g key={`s-${i}`} transform={`translate(${s.x} ${s.y}) scale(${satScale}) translate(${-s.x} ${-s.y})`}>
              <path d={s.d} fill="#332200" stroke="#C89000" strokeWidth={1.5} />
              <path
                d={s.d}
                fill="none"
                stroke="#FFD700"
                strokeWidth={1}
                opacity={0.5 + 0.5 * Math.abs(Math.sin(2 * Math.PI * s.k * p + s.ph))}
              />
            </g>
          ))}
        </g>

        {/* LAYER 1 — the ink field itself (saturated dark gold, lum ~29 edge) */}
        <path d={mainPath} fill="url(#q2inkGrad)" />
        {/* Faint gold rim holding the field's edge */}
        <path
          d={mainPath}
          fill="none"
          stroke="#C89000"
          strokeWidth={2}
          opacity={0.55}
        />

        {/* LAYER 2 — inner bleed-contour rings (layered bleed depth) */}
        <g clipPath="url(#q2clip)">
          <path
            d={contour1}
            fill="none"
            stroke="#FFD700"
            strokeWidth={2}
            opacity={0.35 * b + 0.1}
          />
          <path
            d={contour2}
            fill="none"
            stroke="#FFE9A8"
            strokeWidth={1.5}
            opacity={0.3 * b + 0.1}
          />

          {/* LAYER 3 — bright gold veins across the ink (clipped to field) */}
          <g opacity={veinOpacity}>
            <g style={{ filter: "blur(2px)" }} opacity={0.35}>
              {VEINS.map((v, i) => (
                <path
                  key={`vg-${i}`}
                  d={v}
                  fill="none"
                  stroke="#FFC832"
                  strokeWidth={5}
                />
              ))}
            </g>
            {VEINS.map((v, i) => (
              <path
                key={`v-${i}`}
                d={v}
                fill="none"
                stroke={i % 2 === 0 ? "#FFE9A8" : "#FFD700"}
                strokeWidth={2.5}
              />
            ))}
          </g>

          {/* LAYER 4 — molten bright-gold pool + white-hot core (focal point) */}
          <g opacity={poolOpacity}>
            <ellipse cx={CX} cy={CY} rx={150} ry={95} fill="url(#q2poolGrad)" />
            <ellipse cx={CX} cy={CY} rx={150} ry={95} fill="none" stroke="#FFE9A8" strokeWidth={1.5} opacity={0.7} />
            <ellipse cx={CX} cy={CY} rx={55} ry={34} fill="url(#q2coreGrad)" />
          </g>

          {/* LAYER 5 — gold dust sparkles suspended in the ink */}
          {DUST.map((d, i) => {
            const tw =
              0.25 + 0.75 * Math.abs(Math.sin(2 * Math.PI * d.k * p + d.phase));
            const dx = 10 * Math.sin(2 * Math.PI * d.k * p + d.phase);
            const dy = 7 * Math.cos(2 * Math.PI * d.k * p + d.phase);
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
        </g>

        {/* LAYER 6 — travelling bright bleed front (one full lap per loop) */}
        <g opacity={rimOpacity}>
          <path
            d={mainPath}
            pathLength={1000}
            fill="none"
            stroke="#FFC832"
            strokeWidth={7}
            strokeDasharray="150 850"
            strokeDashoffset={dashOffset}
            opacity={0.3}
            style={{ filter: "blur(2px)" }}
          />
          <path
            d={mainPath}
            pathLength={1000}
            fill="none"
            stroke="#FFF3C4"
            strokeWidth={3}
            strokeDasharray="150 850"
            strokeDashoffset={dashOffset}
          />
          <path
            d={mainPath}
            pathLength={1000}
            fill="none"
            stroke="#FFD700"
            strokeWidth={2}
            strokeDasharray="90 910"
            strokeDashoffset={dashOffset + 500}
            opacity={0.7}
          />
        </g>
      </svg>
    </AbsoluteFill>
  );
};
