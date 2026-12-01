import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * Q7BinaryFall — Binary code waterfall gold (Remotion, 2D only).
 *
 * Buyer: cybersecurity / tech YouTubers. Job: tech intro background —
 * a cybersecurity YouTuber puts this full-screen behind their intro
 * titles. Use sentence: "A tech YouTuber puts this behind the titles
 * of a cybersecurity intro video."
 *
 * FLOW loop (not CYCLE): glyph columns fall at CONSTANT velocity —
 * no forced breathing. Loop by pattern periodicity: each column holds
 * a 16-glyph tile (56 px cells, 896 px tile); the fall shifts exactly
 * 448 px per loop = 8 whole cells, so frame 900 is identical to
 * frame 0. A global brightness pulse with period 450 frames (2 cycles
 * per loop, peak at frame 0) rides on top of the flow.
 *
 * Glyphs are VECTOR SHAPES, never font text: 0 = stroked ellipse,
 * 1 = stroked vertical bar with a small foot. Gold only (hue 27-60),
 * NO green matrix look. Each column has a white-hot leading ("head")
 * glyph with a fading trail above it — one hot thing + one visible
 * journey per column; the centre column's head is the frame's
 * white-hot focal point. A second layer of large dim ghost glyphs
 * drifts at half speed underneath.
 *
 * 15 s, 1280x720, 60 fps, 900 frames. Pure black ground; glyphs fade
 * out near the top/bottom edges so corners stay exactly 0.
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
const CELL = 56; // glyph cell height (px)
const PL = 16; // glyphs per repeating tile
const TILE = PL * CELL; // 896 px — pattern repeats every TILE
const FALL = 8 * CELL; // 448 px fallen per loop = 8 whole cells
const COLS = 20;
const X0 = 96; // first column x (>= 80 px from corners)
const XSTEP = 56; // 96..1160
const HEAD_GLOW_R = 34;

type Glyph = { value: 0 | 1; head: number };

const buildColumns = (): Glyph[][] => {
  const rand = mulberry32(20261207);
  const cols: Glyph[][] = [];
  for (let c = 0; c < COLS; c++) {
    const col: Glyph[] = [];
    for (let i = 0; i < PL; i++) {
      col.push({ value: rand() < 0.5 ? 0 : 1, head: 0 });
    }
    // One head index per column: the white-hot leading glyph.
    const head = Math.floor(rand() * PL);
    for (let i = 0; i < PL; i++) {
      col[i].head = head;
    }
    cols.push(col);
  }
  return cols;
};

const COLUMNS = buildColumns();

type Ghost = { x: number; y0: number; value: 0 | 1; s: number };

const buildGhosts = (): Ghost[] => {
  const rand = mulberry32(20261208);
  const ghosts: Ghost[] = [];
  for (let i = 0; i < 10; i++) {
    ghosts.push({
      x: 120 + rand() * 1040,
      y0: rand() * TILE,
      value: rand() < 0.5 ? 0 : 1,
      s: 2.6 + rand() * 0.9,
    });
  }
  return ghosts;
};

const GHOSTS = buildGhosts();

// Fade glyphs out near the top/bottom edges so nothing lit sits
// within ~80 px of a corner.
const edgeFade = (y: number): number => {
  const t = Math.min(y, H - y) / 70;
  const c = Math.max(0, Math.min(1, t));
  return c * c * (3 - 2 * c);
};

const GlyphShape: React.FC<{
  value: 0 | 1;
  x: number;
  y: number;
  scale: number;
  stroke: string;
  strokeWidth: number;
  fill: string;
  fillOpacity: number;
  opacity: number;
}> = ({ value, x, y, scale, stroke, strokeWidth, fill, fillOpacity, opacity }) => {
  if (value === 0) {
    return (
      <ellipse
        cx={x}
        cy={y}
        rx={10 * scale}
        ry={14 * scale}
        fill={fill}
        fillOpacity={fillOpacity}
        stroke={stroke}
        strokeWidth={strokeWidth}
        opacity={opacity}
      />
    );
  }
  // "1": vertical bar with a small foot and a small top tick.
  return (
    <g opacity={opacity} stroke={stroke} strokeWidth={strokeWidth} strokeLinecap="round">
      <line x1={x} y1={y - 14 * scale} x2={x} y2={y + 14 * scale} />
      <line x1={x - 7 * scale} y1={y + 14 * scale} x2={x + 7 * scale} y2={y + 14 * scale} />
      <line x1={x - 6 * scale} y1={y - 8 * scale} x2={x} y2={y - 14 * scale} />
      {fillOpacity > 0 ? (
        <circle cx={x} cy={y} r={2.5 * scale} fill={fill} fillOpacity={fillOpacity} stroke="none" />
      ) : null}
    </g>
  );
};

export const Q7BinaryFall: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N; // loop phase 0..1
  // Constant-velocity fall: whole cells per loop, identical at the seam.
  const shift = (FALL * frame) / N;
  // Global brightness pulse: 2 cycles per loop, peak (=1) at frame 0.
  const pulse = 0.82 + 0.18 * Math.cos(2 * Math.PI * 2 * p);
  // Ghost layer drifts at half speed: 224 px per loop = 4 whole cells.
  const ghostShift = ((FALL / 2) * frame) / N;

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg width={W} height={H} viewBox="0 0 1280 720" style={{ display: "block" }}>
        <defs>
          <radialGradient id="q7HeadGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFE9A8" stopOpacity="0.55" />
            <stop offset="100%" stopColor="#FFE9A8" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* LAYER 0 — second layer: large dim ghost glyphs, half speed */}
        <g opacity={0.18 * pulse}>
          {GHOSTS.map((g, i) => {
            const y = (((g.y0 + ghostShift) % TILE) + TILE) % TILE - 88;
            return (
              <GlyphShape
                key={`gh-${i}`}
                value={g.value}
                x={g.x}
                y={y}
                scale={g.s}
                stroke="#FFC832"
                strokeWidth={4.5}
                fill="none"
                fillOpacity={0}
                opacity={edgeFade(y)}
              />
            );
          })}
        </g>

        {/* LAYER 1 — faint vertical stream lines behind the glyphs */}
        <g opacity={0.12 * pulse}>
          {COLUMNS.map((_, c) => (
            <line
              key={`sl-${c}`}
              x1={X0 + c * XSTEP}
              y1={40}
              x2={X0 + c * XSTEP}
              y2={680}
              stroke="#FFC832"
              strokeWidth={2}
            />
          ))}
        </g>

        {/* LAYER 2 — the waterfall: 20 columns x 16-glyph tiles */}
        {COLUMNS.map((col, c) => {
          const x = X0 + c * XSTEP;
          const head = col[0].head;
          return (
            <g key={`col-${c}`}>
              {col.map((glyph, i) => {
                const yRaw = (((i * CELL + shift) % TILE) + TILE) % TILE;
                const y = yRaw - CELL;
                if (y < -40 || y > H + 40) {
                  return null;
                }
                // Steps above the head glyph: 0 = head, trail fades above.
                // Two heads per column: the tile head and the glyph 8 cells
                // above it (opposite side of the 16-glyph tile).
                const behind = (head - i + PL * 2) % PL;
                const isHead = behind === 0 || behind === 8;
                const trail =
                  isHead ? 1 : behind <= 3 ? 0.95 : behind <= 7 ? 0.8 : 0.6;
                const op = trail * pulse * edgeFade(y);
                if (op <= 0.01) {
                  return null;
                }
                const isCentre = c === 10;
                return (
                  <g key={`g-${c}-${i}`}>
                    {isHead ? (
                      <circle
                        cx={x}
                        cy={y}
                        r={isCentre ? HEAD_GLOW_R : 20}
                        fill="url(#q7HeadGlow)"
                        opacity={(isCentre ? 1 : 0.55) * pulse}
                      />
                    ) : null}
                    <GlyphShape
                      value={glyph.value}
                      x={x}
                      y={y}
                      scale={isHead ? 1.45 : 1.2}
                      stroke={isHead ? "#FFFFFF" : isCentre ? "#FFE9A8" : "#FFC832"}
                      strokeWidth={isHead ? 7 : 6}
                      fill={isHead ? "#FFF3C4" : "none"}
                      fillOpacity={isHead ? (glyph.value === 0 ? 0.95 : 0.4) : 0}
                      opacity={op}
                    />
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};
