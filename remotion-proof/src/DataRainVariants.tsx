import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * DataRain variants P07–P11 (Dec 9, 2026). Falling code streams, 600f/60fps.
 * Reference: Adobe top sellers — dense glowing glyph columns on black,
 * near-white head, long saturated trail. Loop: pure function of p=frame/600,
 * whole fall cycles, modulo wrap, frame 600 == frame 0. Seeded mulberry32.
 * Glyphs fade over last ~180px at the bottom — never hard-clip.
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

type RainCfg = {
  seed: number;
  cols: number;
  trail: number;
  chars: string;
  lineH: number;
  fontSize: number;
  head: string;
  mid: string;
  trailCol: string;
  glowA: string; // "r,g,b" glow 1
  glowB: string; // "r,g,b" glow 2
  kMin: number;
  kMax: number; // whole falls per loop, inclusive range
  heroIdx: number; // -1 = none
  scanSweeps: number; // 0 = no scanline
  scanCol: string;
  heroBoost: number;
  fadeFloor: number; // minimum trail-glyph opacity (lifts mean luminance)
  glowMul: number; // multiplier on the back-glow opacities
  bgTint: string; // "r,g,b" full-frame dark tint (0 opacity = none)
  bgTintOp: number;
  gapFrom?: number; // column index range skipped = clear copy-space gap
  gapTo?: number;
};

type Col = {
  x: number;
  k: number;
  phase: number;
  glyphs: string[];
  flick: number;
  bright: boolean;
};

const buildCols = (cfg: RainCfg): Col[] => {
  const rand = mulberry32(cfg.seed);
  const cols: Col[] = [];
  const colW = 1280 / cfg.cols;
  for (let i = 0; i < cfg.cols; i++) {
    const glyphs: string[] = [];
    for (let j = 0; j < cfg.trail; j++) {
      glyphs.push(cfg.chars[Math.floor(rand() * cfg.chars.length)]);
    }
    cols.push({
      x: i * colW + 5,
      k: cfg.kMin + Math.floor(rand() * (cfg.kMax - cfg.kMin + 1)),
      phase: rand(),
      glyphs,
      flick: rand() * Math.PI * 2,
      bright: i === cfg.heroIdx,
    });
  }
  return cols;
};

const Rain: React.FC<{ cfg: RainCfg }> = ({ cfg }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const cols = buildCols(cfg); // deterministic: same seed every render
  const colW = 1280 / cfg.cols;
  const travel = 720 + cfg.trail * cfg.lineH;
  const scanY =
    cfg.scanSweeps > 0 ? ((p * cfg.scanSweeps + 0.25) % 1) * 720 : -100;
  const glowX = Math.cos(2 * Math.PI * p) * 90;
  const glowY = Math.sin(2 * Math.PI * p) * 50;
  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 0 — dark full-frame hue tint (lifts mean luminance without
          changing the glyphs; stays well below the lit threshold) */}
      {cfg.bgTintOp > 0 && (
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            width: 1280,
            height: 720,
            backgroundColor: `rgba(${cfg.bgTint},${cfg.bgTintOp})`,
          }}
        />
      )}
      <div
        style={{
          position: "absolute",
          left: 300 + glowX,
          top: 100 + glowY,
          width: 760,
          height: 560,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${cfg.glowA},${0.42 * cfg.glowMul}) 0%, rgba(${cfg.glowB},${0.18 * cfg.glowMul}) 45%, rgba(0,0,0,0) 70%)`,
          filter: "blur(60px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 780 - glowX,
          top: 380 - glowY,
          width: 420,
          height: 320,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${cfg.glowB},${0.38 * cfg.glowMul}) 0%, rgba(${cfg.glowA},${0.14 * cfg.glowMul}) 50%, rgba(0,0,0,0) 70%)`,
          filter: "blur(54px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 648,
          width: 1280,
          height: 72,
          background: `linear-gradient(180deg, rgba(${cfg.glowA},0) 0%, rgba(${cfg.glowA},${0.1 * cfg.glowMul}) 100%)`,
        }}
      />
      {cols.map((c, i) => {
        if (cfg.gapFrom !== undefined && cfg.gapTo !== undefined && i >= cfg.gapFrom && i <= cfg.gapTo) {
          return null; // clear copy-space gap: no glyphs in this column band
        }
        const headY = ((c.phase + p * c.k) % 1) * travel - cfg.trail * cfg.lineH;
        const flick = 0.75 + 0.25 * Math.sin(2 * Math.PI * 2 * p + c.flick);
        return (
          <div key={`col-${i}`} style={{ position: "absolute", left: c.x, top: 0 }}>
            {c.glyphs.map((g, j) => {
              const y = headY - j * cfg.lineH;
              const isHead = j === 0;
              const fade = isHead ? 1 : Math.max(cfg.fadeFloor, 0.88 - j * 0.05);
              const bottomFade = Math.min(1, Math.max(0, (740 - y) / 180));
              const op = fade * flick * (c.bright ? cfg.heroBoost : 0.92) * bottomFade;
              return (
                <div
                  key={`g-${j}`}
                  style={{
                    position: "absolute",
                    left: 0,
                    top: y,
                    width: colW,
                    fontFamily: "monospace",
                    fontSize: c.bright ? cfg.fontSize + 4 : cfg.fontSize,
                    fontWeight: isHead ? 700 : 400,
                    lineHeight: `${cfg.lineH}px`,
                    color: isHead ? cfg.head : j < 3 ? cfg.mid : cfg.trailCol,
                    opacity: op,
                    textShadow: isHead
                      ? `0 0 14px rgba(${cfg.glowA},1), 0 0 30px rgba(${cfg.glowA},0.7)`
                      : c.bright
                        ? `0 0 8px rgba(${cfg.glowA},0.8)`
                        : "none",
                  }}
                >
                  {g}
                </div>
              );
            })}
            {c.bright && (
              <div
                style={{
                  position: "absolute",
                  left: -8,
                  top: headY - 10,
                  width: 56,
                  height: 56,
                  borderRadius: "50%",
                  background: `radial-gradient(circle, rgba(${cfg.glowA},0.85) 0%, rgba(${cfg.glowA},0.15) 55%, rgba(0,0,0,0) 75%)`,
                  filter: "blur(6px)",
                  opacity: 0.9 * Math.min(1, Math.max(0, (740 - headY) / 180)),
                }}
              />
            )}
          </div>
        );
      })}
      {cfg.scanSweeps > 0 && (
        <div
          style={{
            position: "absolute",
            left: 0,
            top: scanY,
            width: 1280,
            height: 3,
            background: `linear-gradient(90deg, rgba(${cfg.glowA},0) 0%, rgba(${cfg.glowA},0.85) 20%, rgba(${cfg.glowB},0.85) 80%, rgba(${cfg.glowA},0) 100%)`,
            boxShadow: `0 0 18px 4px rgba(${cfg.glowA},0.55)`,
            opacity: 0.75,
          }}
        />
      )}
      {/* soft vignette so nothing reads hard-clipped at the frame edges */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          width: 1280,
          height: 720,
          background:
            "linear-gradient(180deg, rgba(0,0,0,0.35) 0%, rgba(0,0,0,0) 12%, rgba(0,0,0,0) 88%, rgba(0,0,0,0.35) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};

const LATIN = "01<>[]{}#$%&*+=/\\|01ABCDEFXYZ0189";
const KATAKANA =
  "アイウエオカキクケコサシスセソタチツテト0123456789ABCDEFXYZ<>#*+=";

export const P07DataRainCyan: React.FC = () => (
  <Rain
    cfg={{
      seed: 7007, cols: 40, trail: 16, chars: LATIN, lineH: 28, fontSize: 26,
      head: "#EAFDFF", mid: "#00E5FF", trailCol: "#00D8C8",
      glowA: "0,229,255", glowB: "0,255,200", kMin: 1, kMax: 2,
      heroIdx: 15, scanSweeps: 2, scanCol: "0,229,255", heroBoost: 1,
      fadeFloor: 0.22, glowMul: 1, bgTint: "0,229,255", bgTintOp: 0,
    }}
  />
);

export const P08DataRainGreenMatrix: React.FC = () => (
  <Rain
    cfg={{
      seed: 7008, cols: 48, trail: 18, chars: KATAKANA, lineH: 26, fontSize: 25,
      head: "#EFFFF0", mid: "#00FF66", trailCol: "#00E676",
      glowA: "0,255,65", glowB: "0,200,80", kMin: 2, kMax: 3,
      heroIdx: 24, scanSweeps: 0, scanCol: "0,255,65", heroBoost: 1,
      fadeFloor: 0.45, glowMul: 1.3, bgTint: "0,255,65", bgTintOp: 0,
    }}
  />
);

export const P09DataRainBlueSparse: React.FC = () => (
  <Rain
    cfg={{
      seed: 7009, cols: 30, trail: 18, chars: LATIN, lineH: 30, fontSize: 30,
      head: "#EAF4FF", mid: "#33B8FF", trailCol: "#2E7FFF",
      glowA: "0,168,255", glowB: "0,87,255", kMin: 1, kMax: 1,
      heroIdx: 15, scanSweeps: 0, scanCol: "0,168,255", heroBoost: 1.25,
      fadeFloor: 0.6, glowMul: 1.7, bgTint: "0,110,255", bgTintOp: 0.05,
    }}
  />
);

export const P10DataRainPurpleSlow: React.FC = () => (
  <Rain
    cfg={{
      seed: 7010, cols: 36, trail: 24, chars: LATIN, lineH: 26, fontSize: 25,
      head: "#F5EAFF", mid: "#C07DFF", trailCol: "#9D4DFF",
      glowA: "179,102,255", glowB: "123,47,255", kMin: 1, kMax: 1,
      heroIdx: 18, scanSweeps: 0, scanCol: "179,102,255", heroBoost: 1,
      fadeFloor: 0.6, glowMul: 1.6, bgTint: "140,60,255", bgTintOp: 0.05,
    }}
  />
);

export const P11DataRainRedDense: React.FC = () => (
  <Rain
    cfg={{
      seed: 7011, cols: 52, trail: 15, chars: LATIN, lineH: 26, fontSize: 24,
      head: "#FFECEE", mid: "#FF5566", trailCol: "#FF3355",
      glowA: "255,42,60", glowB: "255,0,68", kMin: 2, kMax: 3,
      heroIdx: 26, scanSweeps: 3, scanCol: "255,42,60", heroBoost: 1,
      fadeFloor: 0.6, glowMul: 1.7, bgTint: "255,40,60", bgTintOp: 0.05,
    }}
  />
);

/**
 * P07 v2 — SCAN-GLOW data stream (Dec 9, 2026, similar-content remake).
 * v1 was a plain cyan rain — a twin of Adobe's "Falling cyan binary code
 * digital rain" (niche 37,005). v2 flips the hierarchy: the rain is now a
 * SPARSE, DIM, SLOW background texture, and the HERO is the scan system —
 * three bright horizontal scan bands sweeping down the frame (whole-cycle
 * sweeps) with trailing glow wedges, over a fine static CRT scanline
 * texture. Reads as a scan-line data stream, not a plain rain.
 * Loop: every value a pure function of p, whole cycles.
 */
export const P07DataRainCyanV2: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const bands = [
    { sweeps: 1, offset: 0.0, h: 34, core: "rgba(234,253,255,0.95)", glow: "0,229,255" },
    { sweeps: 2, offset: 0.33, h: 22, core: "rgba(190,245,255,0.90)", glow: "0,255,200" },
    { sweeps: 3, offset: 0.66, h: 14, core: "rgba(160,235,255,0.85)", glow: "0,229,255" },
  ];
  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* background: sparse dim slow cyan rain — texture only, not the hero */}
      <Rain
        cfg={{
          seed: 7077, cols: 26, trail: 10, chars: LATIN, lineH: 30, fontSize: 26,
          head: "#D8F6FF", mid: "#00C8E8", trailCol: "#0090A8",
          glowA: "0,229,255", glowB: "0,255,200", kMin: 1, kMax: 1,
          heroIdx: -1, scanSweeps: 0, scanCol: "0,229,255", heroBoost: 1,
          fadeFloor: 0.1, glowMul: 0.6, bgTint: "0,229,255", bgTintOp: 0.03,
        }}
      />
      {/* fine static CRT scanline texture across the whole frame */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "repeating-linear-gradient(180deg, rgba(0,229,255,0.055) 0px, rgba(0,229,255,0.055) 1px, rgba(0,0,0,0) 1px, rgba(0,0,0,0) 5px)",
        }}
      />
      {/* HERO: bright sweeping scan bands with trailing glow wedges */}
      {bands.map((b, i) => {
        const y = (((p * b.sweeps + b.offset) % 1) * (720 + 160)) - 80;
        return (
          <div key={`band-${i}`}>
            <div
              style={{
                position: "absolute",
                left: 0,
                top: y - 220,
                width: 1280,
                height: 220,
                background: `linear-gradient(180deg, rgba(${b.glow},0) 0%, rgba(${b.glow},0.22) 100%)`,
              }}
            />
            <div
              style={{
                position: "absolute",
                left: 0,
                top: y,
                width: 1280,
                height: b.h,
                background: `linear-gradient(180deg, rgba(${b.glow},0.15) 0%, ${b.core} 50%, rgba(${b.glow},0.15) 100%)`,
                boxShadow: `0 0 30px 10px rgba(${b.glow},0.55), 0 0 80px 24px rgba(${b.glow},0.25)`,
              }}
            />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

/**
 * P11 v2 — red data rain with a clear CENTRE copy-space gap (Dec 9, 2026,
 * similar-content remake). v1 was a dense red wall — a literal match for
 * Adobe's "Dynamic digital rain with glowing red binary code falling
 * down". v2 keeps the dense red rain at the SIDES but leaves the centre
 * (~440px) completely empty of glyphs: a dark copy-space column with only
 * a soft ambient glow. Same palette, different composition.
 */
export const P11DataRainRedDenseV2: React.FC = () => (
  <Rain
    cfg={{
      seed: 7111, cols: 52, trail: 15, chars: LATIN, lineH: 26, fontSize: 24,
      head: "#FFECEE", mid: "#FF5566", trailCol: "#FF3355",
      glowA: "255,42,60", glowB: "255,0,68", kMin: 2, kMax: 3,
      heroIdx: 8, scanSweeps: 3, scanCol: "255,42,60", heroBoost: 1,
      fadeFloor: 0.6, glowMul: 1.7, bgTint: "255,40,60", bgTintOp: 0.05,
      gapFrom: 17, gapTo: 34,
    }}
  />
);
