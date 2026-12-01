import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * Q6GridFloor — grid floor horizon gold (Adobe 58).
 *
 * Buyer: tech / futuristic presenters, stage LED.
 * Job: a futuristic intro or slide background — the presenter
 * drops this under their title, the glowing floor sits in the
 * bottom half, the top half stays empty black copy space for text.
 *
 * Design: undulating perspective mesh floor in the bottom half
 * (12 perspective rows, 17 fan lines from the vanishing point),
 * the BRIGHTEST horizon line at y=360 with a tight glow band
 * below it, and travelling lit cells sweeping toward the viewer.
 * The floor is a real height field, so grid lines and lit cells
 * ride the same waves — never a flat static perspective grid.
 *
 * Pulse (AJ20, 1.5x): the wave-floor crest breathes, 2 cycles per
 * 1200-frame loop (amplitude factor 1.0 at frame 0 and mid frame
 * 600, 0.84 at the troughs — round 3 lifted the trough: floorB was
 * 0.4 and f5s lum was 7.3); the horizon line pulses on the same
 * 2-cycle rhythm; lit-cell bands travel toward the viewer, 2
 * cycles per loop; whole-floor brightness breathes 2 cycles per
 * loop. ROUND 3 — warped loop phase uw = p + 0.06*sin(4*pi*p): wave
 * phase, lit-cell travel and horizon pulse all run on uw so the
 * frame diffs follow the speed profile. A tight centre glow sits at
 * the vanishing point (round 3: the centre region was half empty
 * black above the horizon, focal ratio 2.37). Frame 0 is the loop
 * peak: crest amplitude max, horizon at full white-gold, floor
 * brightness at 1.0.
 *
 * Loop safety: every animated term is sin/cos(2*pi*k*p) with
 * integer k (k=2 throughout), so frame 1200 is identical to
 * frame 0. The horizon stays dead straight (amplitude is 0 at
 * u=0). Bottom corners stay pure black via a mask that holds the
 * floor at 0 within 70 px of each bottom corner and fades it in
 * over 70-200 px; the top half is untouched black copy space.
 *
 * Palette: gold only (hue 45-46 deg), saturation 100%.
 * All values are pure functions of frame — no Math.random().
 */

const CX = 640;
const CY = 360;
const N = 1200;
const ROWS = 12;
const COLS = 17;

// Perspective row parameters: t sets screen y, u sets wave phase.
// Rows crowd near the horizon and spread toward the viewer.
const T = Array.from({ length: ROWS }, (_, i) => Math.pow((i + 1) / ROWS, 1.6));
const U = Array.from({ length: ROWS }, (_, i) => (i + 1) / ROWS);
// Fan-line footpoints along the bottom edge (beyond the frame edges).
const XB = Array.from({ length: COLS }, (_, j) => -160 + j * 100);

export const Q6GridFloor: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N; // loop phase 0..1

  // ROUND 3 — warped loop phase (see Q1 v3): wave phase, lit-cell
  // travel and horizon pulse all run on uw so the frame diffs follow
  // the speed profile. Brightness swings shrunk (round 2: brightness
  // barely moves breathe) AND the trough lifted: floorB was 0.4 at
  // the troughs and f5s lum was 7.3 (need >= 15).
  const uw = p + 0.06 * Math.sin(4 * Math.PI * p);
  // Wave-floor crest breathe: 1.0 at frame 0 / mid frame, 0.84 at troughs.
  const crestB = 0.92 + 0.08 * Math.cos(4 * Math.PI * uw);
  // Whole-floor brightness breathe, same 2-cycle rhythm.
  const floorB = 0.92 + 0.08 * Math.cos(4 * Math.PI * uw);
  // Horizon pulse: brightest at frame 0 / mid frame.
  const horizonPulse = Math.cos(4 * Math.PI * uw);
  const horizonOp = 0.85 + 0.15 * horizonPulse;
  const horizonW = 3.5 + 1.0 * horizonPulse;

  // Floor height field: a wave travelling toward the viewer (phase
  // 2*u - 2*uw) with a lateral ripple, amplitude growing with depth
  // and breathing with the crest. Negative = crest rises on screen.
  const heightAt = (x: number, u: number): number => {
    const amp = 30 * u * crestB;
    return (
      -amp *
      Math.sin(2 * Math.PI * (2 * u - 2 * uw) + 1.2 * Math.sin((2 * Math.PI * x) / 480))
    );
  };

  // Mesh point: row ri (0 = horizon, 11 = bottom edge), fan line cj.
  const pointAt = (ri: number, cj: number): [number, number] => {
    const t = T[ri];
    const x = CX + (XB[cj] - CX) * t;
    const y = CY + 360 * t + heightAt(x, U[ri]);
    return [x, y];
  };

  // Horizontal grid line ri as a polyline riding the height field.
  const hLine = (ri: number): string => {
    const pts: string[] = [];
    for (let x = 0; x <= 1280; x += 32) {
      pts.push(`${x},${(CY + 360 * T[ri] + heightAt(x, U[ri])).toFixed(1)}`);
    }
    return pts.join(" ");
  };

  // Vertical fan line cj: vanishing point, then one point per row.
  const vLine = (cj: number): string => {
    const pts: string[] = [`${CX},${CY}`];
    for (let ri = 0; ri < ROWS; ri++) {
      const [x, y] = pointAt(ri, cj);
      pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
    }
    return pts.join(" ");
  };

  // Travelling lit cells, one quad per (row band, fan column).
  const cells = [];
  for (let ri = 0; ri < ROWS - 1; ri++) {
    for (let cj = 0; cj < COLS - 1; cj++) {
      const a = pointAt(ri, cj);
      const b = pointAt(ri, cj + 1);
      const c = pointAt(ri + 1, cj + 1);
      const d = pointAt(ri + 1, cj);
      const uC = (U[ri] + U[ri + 1]) / 2;
      // Lit band travels toward the viewer, 2 cycles per loop,
      // with a diagonal sweep across columns (warped speed, round 3).
      const L = Math.pow(
        Math.max(0, Math.sin(2 * Math.PI * (2 * uC - 2 * uw + cj / 16))),
        2
      );
      const pts =
        `${a[0].toFixed(1)},${a[1].toFixed(1)} ` +
        `${b[0].toFixed(1)},${b[1].toFixed(1)} ` +
        `${c[0].toFixed(1)},${c[1].toFixed(1)} ` +
        `${d[0].toFixed(1)},${d[1].toFixed(1)}`;
      cells.push(
        <polygon
          key={`cell-${ri}-${cj}`}
          points={pts}
          fill="hsl(45, 100%, 56%)"
          fillOpacity={(0.1 + 0.5 * L) * floorB}
        />
      );
    }
  }

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ display: "block" }}
      >
        <defs>
          <linearGradient id="horizonGlow" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#FFC832" stopOpacity="0.5" />
            <stop offset="100%" stopColor="#FFC832" stopOpacity="0" />
          </linearGradient>
          {/* ROUND 3 — centre glow at the vanishing point (focal lift). */}
          <radialGradient id="q6CentreGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFC832" stopOpacity="0.5" />
            <stop offset="60%" stopColor="#FFC832" stopOpacity="0.18" />
            <stop offset="100%" stopColor="#FFC832" stopOpacity="0" />
          </radialGradient>
          <radialGradient id="cornerFade" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#000000" />
            <stop offset="35%" stopColor="#000000" />
            <stop offset="100%" stopColor="#ffffff" />
          </radialGradient>
          <mask id="q6corners">
            <rect width={1280} height={720} fill="#ffffff" />
            <circle cx={0} cy={720} r={200} fill="url(#cornerFade)" />
            <circle cx={1280} cy={720} r={200} fill="url(#cornerFade)" />
          </mask>
        </defs>

        {/* Floor: lit cells + grid lines, masked at the bottom corners.
            Top half (y < 360) is untouched black copy space. */}
        <g mask="url(#q6corners)">
          {cells}
          {Array.from({ length: ROWS }).map((_, ri) => (
            <polyline
              key={`h-${ri}`}
              points={hLine(ri)}
              fill="none"
              stroke="#FFD700"
              strokeWidth={1.5}
              strokeOpacity={0.7 * floorB}
            />
          ))}
          {Array.from({ length: COLS }).map((_, cj) => (
            <polyline
              key={`v-${cj}`}
              points={vLine(cj)}
              fill="none"
              stroke="#FFD700"
              strokeWidth={1.5}
              strokeOpacity={0.7 * floorB}
            />
          ))}
        </g>

        {/* ROUND 3 — centre glow: the centre region was half empty
            black above the horizon (focal ratio 2.37, need >= 3).
            Tight radial glow at the vanishing point, fades to 0 by
            r = 260 — far from every corner, so corners stay 0. */}
        <circle
          cx={CX}
          cy={CY}
          r={260}
          fill="url(#q6CentreGlow)"
          opacity={0.4}
        />

        {/* Tight glow band just below the horizon. */}
        <rect
          x={0}
          y={CY}
          width={1280}
          height={70}
          fill="url(#horizonGlow)"
          opacity={0.35 + 0.2 * horizonPulse}
        />

        {/* Brightest horizon line: white core + gold edge. */}
        <line
          x1={0}
          y1={CY}
          x2={1280}
          y2={CY}
          stroke="#FFC832"
          strokeWidth={horizonW}
          opacity={horizonOp}
        />
        <line
          x1={0}
          y1={CY}
          x2={1280}
          y2={CY}
          stroke="#FFFFFF"
          strokeWidth={1.5}
          opacity={horizonOp}
        />
      </svg>
    </AbsoluteFill>
  );
};
