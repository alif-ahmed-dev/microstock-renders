import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * RippleRings — test preview 4 (Dec 9, 2026).
 * Dual-source expanding concentric rings (sonar / radio-wave style).
 * Palette: DEEP RICH TEAL + CYAN on black, white-hot cores. NOT gold.
 *
 * Reference (Adobe top sellers): #873573228 "Looping circles like a
 * kaleidoscope. White outlined circles on black background" and
 * #2098521682 "radio wave signal animated on black background. glowing
 * digital circles expanding outward" — formula: bright CRISP ring edges,
 * rings fade as they grow, dual sources overlap, dark background.
 *
 * Lessons applied:
 * - Rings FADE OUT as they expand (opacity -> 0 at max radius) — nothing
 *   hard-clips at the frame edge (DataRain v1 defect).
 * - SHARP rings: thin crisp stroke + small glow, no foggy wash
 *   (LightRays v1 defect).
 * - Colours deep + saturated (sat gate), one hero per source (the cores).
 *
 * Loop rules: every value is a pure function of p = frame / 600 with whole
 * cycle counts. 10 s, 1280x720, 60 fps, 600 frames.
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

const TEAL = "0,229,192";
const CYAN = "0,216,255";
const SOURCES = [
  { x: 440, y: 360, hue: TEAL, offset: 0 },
  { x: 840, y: 360, hue: CYAN, offset: 0.5 },
];

const RINGS_PER_SOURCE = 8;
const MAX_R = 660;
const MIN_R = 40;

type Spark = { x: number; y: number; r: number; k: number; phase: number };

const buildSparks = (): Spark[] => {
  const rand = mulberry32(4242);
  const out: Spark[] = [];
  for (let i = 0; i < 14; i++) {
    out.push({
      x: 120 + rand() * 1040,
      y: 90 + rand() * 540,
      r: 1.5 + rand() * 2.5,
      k: 1 + Math.floor(rand() * 2),
      phase: rand() * Math.PI * 2,
    });
  }
  return out;
};

const SPARKS = buildSparks();

export const RippleRings: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Back glow blobs drift in whole-cycle circles (the moving background).
  const blobX = Math.cos(2 * Math.PI * p) * 70;
  const blobY = Math.sin(2 * Math.PI * p) * 46;

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 1 — drifting back glow (moving background, low + soft) */}
      <div
        style={{
          position: "absolute",
          left: 240 + blobX,
          top: 330 + blobY,
          width: 560,
          height: 420,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(0,229,192,0.26) 0%, rgba(0,229,192,0.08) 50%, rgba(0,0,0,0) 70%)",
          filter: "blur(24px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 640 - blobX,
          top: 300 - blobY,
          width: 520,
          height: 400,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(0,216,255,0.26) 0%, rgba(0,216,255,0.08) 50%, rgba(0,0,0,0) 70%)",
          filter: "blur(24px)",
        }}
      />

      {/* LAYER 2 — expanding rings from both sources */}
      {SOURCES.map((s, si) =>
        Array.from({ length: RINGS_PER_SOURCE }).map((_, i) => {
          // phase 0..1 across the loop; seamless: p=0 and p=1 give the same set.
          const phase = (((p * RINGS_PER_SOURCE + i / RINGS_PER_SOURCE + s.offset) % 1) + 1) % 1;
          const r = MIN_R + phase * (MAX_R - MIN_R);
          // Fade OUT as the ring grows — never a hard vanish at the edge.
          const fade = Math.pow(1 - phase, 1.8);
          const op = 0.95 * fade;
          const w = 7 - 3 * phase; // stroke thins as the ring expands
          return (
            <div key={`ring-${si}-${i}`}>
              {/* Soft underlay — faint body so the ring reads + lifts lit% */}
              <div
                style={{
                  position: "absolute",
                  left: s.x - r,
                  top: s.y - r,
                  width: r * 2,
                  height: r * 2,
                  borderRadius: "50%",
                  border: `22px solid rgba(${s.hue},${(0.24 * fade).toFixed(3)})`,
                  opacity: op,
                }}
              />
              {/* Sharp core — the defined crisp ring */}
              <div
                style={{
                  position: "absolute",
                  left: s.x - r,
                  top: s.y - r,
                  width: r * 2,
                  height: r * 2,
                  borderRadius: "50%",
                  border: `${w.toFixed(1)}px solid rgba(${s.hue},1)`,
                  filter: "blur(1px)",
                  opacity: op,
                  boxShadow: `0 0 10px 2px rgba(${s.hue},0.55)`,
                }}
              />
            </div>
          );
        }),
      )}

      {/* LAYER 3 — twinkling sparkle dust (whole-cycle twinkle, never pops) */}
      {SPARKS.map((d, i) => {
        const tw = 0.25 + 0.75 * Math.abs(Math.sin(2 * Math.PI * d.k * p + d.phase));
        return (
          <div
            key={`sp-${i}`}
            style={{
              position: "absolute",
              left: d.x - d.r,
              top: d.y - d.r,
              width: d.r * 2,
              height: d.r * 2,
              borderRadius: "50%",
              backgroundColor: "#D8FFF6",
              opacity: tw * 0.85,
              boxShadow: "0 0 6px 2px rgba(0,229,192,0.8)",
            }}
          />
        );
      })}

      {/* LAYER 4 — HERO: the two source cores (only motivated glow) */}
      {SOURCES.map((s, si) => {
        // Core pulses in sync with ring emission (6 cycles per loop).
        const pulse = 1 + 0.18 * Math.sin(2 * Math.PI * RINGS_PER_SOURCE * p + si * Math.PI);
        return (
          <div key={`core-${si}`}>
            <div
              style={{
                position: "absolute",
                left: s.x - 26 * pulse,
                top: s.y - 26 * pulse,
                width: 52 * pulse,
                height: 52 * pulse,
                borderRadius: "50%",
                background:
                  "radial-gradient(circle, #FFFFFF 0%, #C8FFF4 45%, rgba(0,229,192,0.9) 100%)",
                boxShadow: `0 0 36px 12px rgba(${s.hue},0.85), 0 0 70px 22px rgba(${s.hue},0.30)`,
              }}
            />
            <div
              style={{
                position: "absolute",
                left: s.x - 44,
                top: s.y - 44,
                width: 88,
                height: 88,
                borderRadius: "50%",
                border: `2px solid rgba(${s.hue},0.75)`,
                opacity: 0.55 + 0.25 * Math.sin(2 * Math.PI * RINGS_PER_SOURCE * p + si * Math.PI),
              }}
            />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
