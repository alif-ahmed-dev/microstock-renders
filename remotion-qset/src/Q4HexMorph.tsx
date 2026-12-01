import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * Q4HexMorph — hexagon tessellation morph (Adobe narrow 33).
 *
 * Buyer: tech presenters / YouTubers.
 * Job: a tech presenter drops this behind a title slide or a
 * YouTube intro — a full-bleed gold geometry field that is already
 * moving, with the centre hero tile as the focal point.
 *
 * Design: full-bleed flat-top hexagon tile field (alternating
 * filled / outline-only tiles so black ground still shows through),
 * every tile morphing in unison hexagon -> circle -> triangle ->
 * hexagon. A gold -> amber colour-state wave travels
 * left to right across the field (NO lattice rotation since round 3
 * — see below), and a white-hot hero tile pulses at the centre.
 *
 * Pulse (AJ20, 2.0x): morph sequence, 450 frames per cycle, 2
 * cycles per 900-frame loop; colour wave 2 cycles per loop;
 * hero pulse 2 cycles per loop. Frame 0 is the loop peak: hexagon
 * state, colour wave crest at centre, hero at full white-hot,
 * global breath at 1.0.
 *
 * Loop safety: morph is a pure function of the warped cycle phase
 * q (derived from u, see below); colour wave and hero pulse use
 * whole cycles of u. Frame 900 is identical to frame 0. ROUND 3 —
 * lattice rotation DROPPED: the "60 deg per loop = identity" claim
 * was FALSE — the rotation centre (640, 360) is not a lattice point
 * (nearest tile centre (638, 351.8)), so a 60 deg turn displaced
 * tiles up to ~17 px and the rectangular frame breaks 60 deg
 * symmetry anyway; the loop joint was 42.820. Morph + colour wave
 * + hero pulse already carry the motion. Tiles near corners fade
 * to exactly 0 (skipped below 120 px from a corner) so corners
 * stay pure black. No star-shaped stage anywhere: the middle stage
 * is a plain circle (all 12 radii equal, zero points), so no frame
 * can read as a star — hexagon, circle and triangle only.
 *
 * Palette: gold only (hue 28-46 deg), saturation 100%.
 * All values are pure functions of frame — no Math.random().
 */

const CX = 640;
const CY = 360;
const N = 900;
const CYCLE = 450;
const S = 58;

// Morph states: 12 radii at 30-degree steps, normalised to S.
// HEX: vertices at 1.0, edge midpoints at cos(30) = 0.866.
// CIR: all radii 1.0 — a plain circle, zero points, so no stage
//   can read as a star.
// TRI: vertices (0/120/240 deg) at 1.15, edge midpoints at 0.575,
//   quarter points at 0.66 (triangle polar radius, apothem 0.575).
const HEX = [1, 0.866, 1, 0.866, 1, 0.866, 1, 0.866, 1, 0.866, 1, 0.866];
const CIR = [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1];
const TRI = [1.15, 0.66, 0.575, 0.66, 1.15, 0.66, 0.575, 0.66, 1.15, 0.66, 0.575, 0.66];
const STATES = [HEX, CIR, TRI];
const ROUND = [0.12, 1.0, 0.15]; // spline roundness per state

const ss = (x: number): number => {
  const t = Math.min(1, Math.max(0, x));
  return t * t * (3 - 2 * t);
};

// Rotate point (x, y) about the frame centre by angle a (radians).
const rot = (x: number, y: number, a: number): [number, number] => {
  const c = Math.cos(a);
  const s = Math.sin(a);
  const dx = x - CX;
  const dy = y - CY;
  return [CX + dx * c - dy * s, CY + dx * s + dy * c];
};

// Closed Catmull-Rom spline through 12 polar points. round = 0 gives
// straight polygon edges, round = 1 gives fully rounded shapes.
const morphPath = (
  cx: number,
  cy: number,
  radii: number[],
  round: number,
  scale: number,
  base: number
): string => {
  const n = radii.length;
  const f = round / 6;
  const pts: [number, number][] = radii.map((r, k) => {
    const a = base + (k * 30 * Math.PI) / 180;
    return [cx + Math.cos(a) * r * scale, cy + Math.sin(a) * r * scale];
  });
  let d = `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
  for (let k = 0; k < n; k++) {
    const p0 = pts[(k - 1 + n) % n];
    const p1 = pts[k];
    const p2 = pts[(k + 1) % n];
    const p3 = pts[(k + 2) % n];
    const c1x = p1[0] + (p2[0] - p0[0]) * f;
    const c1y = p1[1] + (p2[1] - p0[1]) * f;
    const c2x = p2[0] - (p3[0] - p1[0]) * f;
    const c2y = p2[1] - (p3[1] - p1[1]) * f;
    d += ` C ${c1x.toFixed(1)} ${c1y.toFixed(1)} ${c2x.toFixed(1)} ${c2y.toFixed(1)} ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
  }
  return d + " Z";
};

// Flat-top hex lattice, deterministic at module scope. Columns spaced
// 1.5*S, rows spaced sqrt(3)*S, odd columns offset half a row.
const TILES: { x: number; y: number; filled: boolean }[] = [];
for (let col = 0; col < 17; col++) {
  const x = -58 + col * 87;
  const yOff = col % 2 === 1 ? 50.23 : 0;
  for (let row = 0; row < 9; row++) {
    TILES.push({ x, y: -50 + yOff + row * 100.46, filled: (col + row) % 2 === 0 });
  }
}

export const Q4HexMorph: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N; // loop phase 0..1
  // ROUND 3 — warped loop phase (see Q1 v3): morph, colour wave and
  // hero pulse all run on u so the motion speed breathes (fast
  // windows displace 0.185 of a cycle, slow windows 0.065).
  const u = p + 0.06 * Math.sin(4 * Math.PI * p);
  const q = ((N * u) % CYCLE) / CYCLE; // morph-cycle phase 0..1

  // Morph sequence hex -> circle -> triangle -> hex over one cycle.
  const u2 = q * 3;
  const seg = Math.min(2, Math.floor(u2));
  const e = ss(u2 - seg);
  const to = STATES[(seg + 1) % 3];
  const radii = STATES[seg].map((v, i) => v + (to[i] - v) * e);
  const round = ROUND[seg] + (ROUND[(seg + 1) % 3] - ROUND[seg]) * e;

  // Global breath: 1.0 at frame 0 and mid frame, 0.44 at the troughs.
  const B = 0.72 + 0.28 * Math.cos(4 * Math.PI * u);
  // ROUND 3 — lattice rotation DROPPED (theta = 0). The "60 deg per
  // loop = identity" claim was FALSE: the rotation centre (640, 360)
  // is not a lattice point (nearest tile centre (638, 351.8)), so a
  // 60 deg turn displaced tiles up to ~17 px and the rectangular
  // frame breaks 60 deg symmetry anyway — loop joint was 42.820.
  // Morph + colour wave + hero pulse already carry the motion.
  const theta = 0;
  // Hero tile pulse: max at frame 0 and mid frame. Lifted 1.12 -> 1.30
  // (round 3: focal ratio was 2.65, need >= 3).
  const heroPulse = 1.3 + 0.06 * Math.cos(4 * Math.PI * u);

  const heroD = morphPath(CX, CY, radii, round, S * heroPulse, theta);
  const heroCoreD = morphPath(CX, CY, radii, round, S * heroPulse * 0.45, theta);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ display: "block" }}
      >
        <defs>
          <radialGradient id="heroGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="45%" stopColor="#FFF3C4" />
            <stop offset="80%" stopColor="#FFC832" />
            <stop offset="100%" stopColor="#E8A800" />
          </radialGradient>
        </defs>

        {/* Tile field — colour wave and corner fade are computed from
            the tile's screen position (round 3: no lattice rotation),
            so frame 900 matches frame 0 exactly. */}
        <g>
          {TILES.map((t, i) => {
            const [rx, ry] = rot(t.x, t.y, theta);
            const d = Math.min(
              Math.hypot(rx, ry),
              Math.hypot(rx - 1280, ry),
              Math.hypot(rx, ry - 720),
              Math.hypot(rx - 1280, ry - 720)
            );
            if (d < 120) return null;
            const fade = ss((d - 120) / 120);
            // Colour-state wave: gold -> amber -> gold, 2 waves across
            // the width, travelling 2 cycles per loop (warped speed, round 3).
            const w01 = 0.5 + 0.5 * Math.sin(2 * Math.PI * (rx / 640 - 2 * u));
            const hue = Math.round(46 - 18 * w01);
            // Round 3: field dimmed ~15% (focal lift — hero must dominate).
            const fillOp = t.filled
              ? (0.32 + 0.24 * w01) * B * fade
              : 0.05 * B * fade;
            return (
              <path
                key={`t-${i}`}
                d={morphPath(rx, ry, radii, round, S, theta)}
                fill={`hsl(${hue}, 100%, 54%)`}
                fillOpacity={fillOp}
                stroke="#FFE9A8"
                strokeWidth={1.5}
                strokeOpacity={(t.filled ? 0.6 : 0.9) * B * fade}
              />
            );
          })}
        </g>

        {/* White-hot hero tile at the centre (focal point). */}
        <g>
          <path
            d={heroD}
            fill="#FFC832"
            opacity={0.6 * B}
            style={{ filter: "blur(6px)" }}
          />
          <path
            d={heroD}
            fill="url(#heroGrad)"
            stroke="#FFF3C4"
            strokeWidth={2.5}
            strokeOpacity={0.95 * B}
          />
          <path d={heroCoreD} fill="#FFFFFF" opacity={0.95 * B} />
        </g>
      </svg>
    </AbsoluteFill>
  );
};
