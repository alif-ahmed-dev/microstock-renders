import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * P26 — Dense Starfield (builder C, Dec 9, 2026).
 * DENSE white+gold starfield, slow whole-cycle drift, no shooting stars
 * (differs from existing 05-Starfield, which has shooting stars + a
 * milky-way band + fewer, larger stars).
 *
 * Reference (Adobe top sellers): "Bright shiny twinkling stars in the
 * night sky. This glittering starry night motion background is full HD
 * and a seamless loop" and "Night stars skies with twinkling or blinking
 * stars motion background. Looping seamless space backdrop" — formula:
 * VERY many small glowing stars filling the frame, twinkling at different
 * rates, a few bright hero sparkles, deep saturated night sky.
 *
 * Lessons applied:
 * - Density is the hero: ~750 stars, frame reads full at thumbnail size.
 * - Warm gold majority keeps sat(lit) high; white stars are the minority.
 * - Twinkle never hits 0 (floor 0.3 of base) — no popping.
 * - Slow drift only (whole-cycle sines) — calm, luxury feel.
 * - Deep navy sky is saturated, never flat black.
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

const GOLD = "#FFC94D";
const DEEP_GOLD = "#FFB700";
const PALE_GOLD = "#FFE27A";
const WHITE_GOLD = "#FFF3D6";

type Star = {
  x: number;
  y: number;
  r: number;
  k: number;
  phase: number;
  base: number;
  hue: string;
};

const buildLayer = (seed: number, n: number, rMin: number, rMax: number): Star[] => {
  const rand = mulberry32(seed);
  const out: Star[] = [];
  for (let i = 0; i < n; i++) {
    const roll = rand();
    // ~70% gold, ~30% warm white — gold majority keeps saturation high.
    const hue =
      roll < 0.4 ? GOLD : roll < 0.7 ? DEEP_GOLD : roll < 0.85 ? PALE_GOLD : WHITE_GOLD;
    out.push({
      x: rand() * 1280,
      y: rand() * 720,
      r: rMin + rand() * (rMax - rMin),
      k: 1 + Math.floor(rand() * 3),
      phase: rand() * Math.PI * 2,
      base: 0.35 + rand() * 0.6,
      hue,
    });
  }
  return out;
};

// Dense: far dust (many tiny), mid field, near bright points.
const FAR = buildLayer(2601, 480, 0.7, 1.5);
const MID = buildLayer(2602, 210, 1.5, 2.7);
const NEAR = buildLayer(2603, 60, 2.7, 4.4);

type Hero = { x: number; y: number; size: number; k: number; phase: number };
const HEROES: Hero[] = [
  { x: 640, y: 150, size: 30, k: 1, phase: 0.0 },
  { x: 240, y: 380, size: 24, k: 2, phase: 1.4 },
  { x: 1040, y: 330, size: 26, k: 1, phase: 2.6 },
  { x: 880, y: 570, size: 22, k: 2, phase: 0.8 },
];

export const P26DenseStarfield: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Slow whole-cycle drift of the whole field (the moving background).
  const driftX = Math.sin(2 * Math.PI * p) * 14;
  const driftY = Math.cos(2 * Math.PI * p) * 8;

  const renderLayer = (stars: Star[], drift: number, key: string) =>
    stars.map((s, i) => {
      // Per-layer parallax: far barely moves, near moves most.
      const dx = driftX * drift + Math.sin(2 * Math.PI * p + s.phase) * drift * 0.4;
      const dy = driftY * drift;
      const tw = s.base * (0.55 + 0.45 * Math.sin(2 * Math.PI * s.k * p + s.phase));
      return (
        <div
          key={`${key}-${i}`}
          style={{
            position: "absolute",
            left: s.x + dx - s.r,
            top: s.y + dy - s.r,
            width: s.r * 2,
            height: s.r * 2,
            borderRadius: "50%",
            backgroundColor: s.hue,
            opacity: tw,
            boxShadow: `0 0 ${Math.max(3, s.r * 2)}px ${Math.max(1, s.r * 0.7)}px ${s.hue}`,
          }}
        />
      );
    });

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 0 — deep saturated navy night sky */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse at 50% 40%, #12123A 0%, #0A0A24 50%, #03030C 100%)",
        }}
      />

      {/* LAYER 1 — faint warm gold haze upper third (depth, lifts lum) */}
      <div
        style={{
          position: "absolute",
          left: 140,
          top: -140,
          width: 1000,
          height: 420,
          borderRadius: "50%",
          background:
            "radial-gradient(ellipse, rgba(255,183,0,0.10) 0%, rgba(255,183,0,0.03) 55%, rgba(0,0,0,0) 75%)",
          filter: "blur(24px)",
        }}
      />

      {/* LAYERS 2-4 — dense parallax star layers */}
      {renderLayer(FAR, 0.3, "far")}
      {renderLayer(MID, 0.7, "mid")}
      {renderLayer(NEAR, 1.2, "near")}

      {/* LAYER 5 — HERO: 4-point sparkle stars (gold, pulsing) */}
      {HEROES.map((h, i) => {
        const pulse = 0.7 + 0.3 * Math.sin(2 * Math.PI * h.k * p + h.phase);
        const s = h.size * (0.9 + 0.15 * pulse);
        return (
          <div
            key={`hero-${i}`}
            style={{
              position: "absolute",
              left: h.x - s,
              top: h.y - s,
              width: s * 2,
              height: s * 2,
              opacity: pulse,
            }}
          >
            <div
              style={{
                position: "absolute",
                left: s - s * 0.16,
                top: 0,
                width: s * 0.32,
                height: s * 2,
                background: `linear-gradient(180deg, rgba(255,255,255,0) 0%, ${GOLD} 50%, rgba(255,255,255,0) 100%)`,
                clipPath:
                  "polygon(50% 0%, 62% 42%, 100% 50%, 62% 58%, 50% 100%, 38% 58%, 0% 50%, 38% 42%)",
              }}
            />
            <div
              style={{
                position: "absolute",
                left: 0,
                top: s - s * 0.16,
                width: s * 2,
                height: s * 0.32,
                background: `linear-gradient(90deg, rgba(255,255,255,0) 0%, ${GOLD} 50%, rgba(255,255,255,0) 100%)`,
                clipPath:
                  "polygon(0% 50%, 42% 38%, 50% 0%, 58% 38%, 100% 50%, 58% 62%, 50% 100%, 42% 62%)",
              }}
            />
            <div
              style={{
                position: "absolute",
                left: s - s * 0.22,
                top: s - s * 0.22,
                width: s * 0.44,
                height: s * 0.44,
                borderRadius: "50%",
                backgroundColor: "#FFFFFF",
                boxShadow: `0 0 ${s * 0.9}px ${s * 0.35}px rgba(255,201,77,0.95)`,
              }}
            />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
