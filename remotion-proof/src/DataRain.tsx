import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * DataRain — test preview 1 (Dec 9, 2026).
 * Falling code streams, HUD feel. Palette: DEEP RICH CYAN / TEAL on black.
 * NOT gold. Colours deep + saturated (top sellers measure ~5x our old
 * saturation) — bright heads near-white cyan, trails rich teal, never pale.
 *
 * Loop rules: every value is a pure function of p = frame / 600.
 * Fall uses whole cycles per loop with modulo wrap, so frame 600 == frame 0.
 * 10 s, 1280x720, 60 fps, 600 frames.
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

const CHARS = "01<>[]{}#$%&*+=/\\|01ABCDEFXYZ0189";
const COLS = 40; // denser: v1's 30 columns read sparse at the bottom
const COL_W = 1280 / COLS;
const LINE_H = 28;
const TRAIL = 16;

type Col = {
  x: number;
  k: number; // whole falls per loop: 1 or 2
  phase: number;
  glyphs: string[];
  flick: number;
  bright: boolean; // hero column
};

const buildCols = (): Col[] => {
  const rand = mulberry32(20261209);
  const cols: Col[] = [];
  for (let i = 0; i < COLS; i++) {
    const glyphs: string[] = [];
    for (let j = 0; j < TRAIL; j++) {
      glyphs.push(CHARS[Math.floor(rand() * CHARS.length)]);
    }
    cols.push({
      x: i * COL_W + 6,
      k: 1 + Math.floor(rand() * 2),
      phase: rand(),
      glyphs,
      flick: rand() * Math.PI * 2,
      bright: i === 15, // centre column = hero stream
    });
  }
  return cols;
};

const COLS_DATA = buildCols();

// HUD corner brackets — static chrome, the streams are the moving background.
const Corner = ({ top, left }: { top?: number; left?: number }) => (
  <div
    style={{
      position: "absolute",
      top,
      left,
      right: left === undefined ? 26 : undefined,
      bottom: top === undefined ? 26 : undefined,
      width: 34,
      height: 34,
      borderTop: top !== undefined ? "3px solid rgba(0,229,255,0.75)" : undefined,
      borderBottom: top === undefined ? "3px solid rgba(0,229,255,0.75)" : undefined,
      borderLeft: left !== undefined ? "3px solid rgba(0,229,255,0.75)" : undefined,
      borderRight: left === undefined ? "3px solid rgba(0,229,255,0.75)" : undefined,
    }}
  />
);

export const DataRain: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Scanline: 2 whole sweeps per loop, phase-offset so it never sits on the top edge.
  const scanY = ((p * 2 + 0.25) % 1) * 720;

  // Drifting back-glow field (whole-cycle circular drift).
  const glowX = Math.cos(2 * Math.PI * p) * 90;
  const glowY = Math.sin(2 * Math.PI * p) * 50;

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 1 — drifting deep-teal glow field (the moving background) */}
      <div
        style={{
          position: "absolute",
          left: 320 + glowX,
          top: 120 + glowY,
          width: 780,
          height: 580,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(0,229,255,0.50) 0%, rgba(0,255,200,0.20) 45%, rgba(0,0,0,0) 70%)",
          filter: "blur(60px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 760 - glowX,
          top: 380 - glowY,
          width: 420,
          height: 320,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(0,255,200,0.44) 0%, rgba(0,229,255,0.16) 50%, rgba(0,0,0,0) 70%)",
          filter: "blur(54px)",
        }}
      />

      {/* LAYER 1b — bottom pool glow: streams arrive here and dissolve */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 648,
          width: 1280,
          height: 72,
          background:
            "linear-gradient(180deg, rgba(0,229,255,0) 0%, rgba(0,229,255,0.10) 100%)",
        }}
      />

      {/* LAYER 2 — falling code columns */}
      {COLS_DATA.map((c, i) => {
        const travel = 720 + TRAIL * LINE_H;
        const headY = ((c.phase + p * c.k) % 1) * travel - TRAIL * LINE_H;
        const flick = 0.75 + 0.25 * Math.sin(2 * Math.PI * 2 * p + c.flick);
        return (
          <div key={`col-${i}`} style={{ position: "absolute", left: c.x, top: 0 }}>
            {c.glyphs.map((g, j) => {
              const y = headY - j * LINE_H;
              const isHead = j === 0;
              // Trail fades upward; hero column is brighter + thicker.
              const fade = isHead ? 1 : Math.max(0.25, 0.88 - j * 0.05);
              // BOTTOM FLOW (v2 fix — v1 defect, user caught it): glyphs
              // dissolve over the last ~180px instead of vanishing hard
              // at the edge. No hard clip at y=720 any more.
              const bottomFade = Math.min(1, Math.max(0, (740 - y) / 180));
              const op = fade * flick * (c.bright ? 1 : 0.92) * bottomFade;
              return (
                <div
                  key={`g-${j}`}
                  style={{
                    position: "absolute",
                    left: 0,
                    top: y,
                    width: COL_W,
                    fontFamily: "'DejaVu Sans Mono', monospace",
                    fontSize: c.bright ? 30 : 26,
                    fontWeight: isHead ? 700 : 400,
                    lineHeight: `${LINE_H}px`,
                    color: isHead
                      ? "#EAFDFF"
                      : j < 3
                        ? "#00E5FF"
                        : "#00D8C8",
                    opacity: op,
                    textShadow: isHead
                      ? "0 0 14px rgba(0,229,255,1), 0 0 30px rgba(0,229,255,0.7)"
                      : c.bright
                        ? "0 0 8px rgba(0,229,255,0.8)"
                        : "none",
                  }}
                >
                  {g}
                </div>
              );
            })}
            {/* Hero column head glow */}
            {c.bright && (
              <div
                style={{
                  position: "absolute",
                  left: -8,
                  top: headY - 10,
                  width: 56,
                  height: 56,
                  borderRadius: "50%",
                  background:
                    "radial-gradient(circle, rgba(0,229,255,0.85) 0%, rgba(0,229,255,0.15) 55%, rgba(0,0,0,0) 75%)",
                  filter: "blur(6px)",
                  opacity:
                    0.9 * Math.min(1, Math.max(0, (740 - headY) / 180)),
                }}
              />
            )}
          </div>
        );
      })}

      {/* LAYER 3 — HUD scanline (2 sweeps per loop, loop-safe) */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: scanY,
          width: 1280,
          height: 3,
          background:
            "linear-gradient(90deg, rgba(0,229,255,0) 0%, rgba(0,229,255,0.85) 20%, rgba(0,255,200,0.85) 80%, rgba(0,229,255,0) 100%)",
          boxShadow: "0 0 18px 4px rgba(0,229,255,0.55)",
          opacity: 0.75,
        }}
      />

      {/* LAYER 4 — HUD corner brackets */}
      <Corner top={26} left={26} />
      <Corner top={26} />
      <Corner left={26} />
      <Corner />
    </AbsoluteFill>
  );
};
