import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * P29 — Twinkle Starfield + Purple Nebula (builder C, Dec 9, 2026).
 * STRONG twinkle (wide amplitude, up to 4 cycles/loop) over drifting
 * PURPLE nebula clouds — the nebula is the hero background, stars the
 * foreground (differs from 05-Starfield: gold milky-way band, gentle
 * twinkle; differs from P26-P28: purple nebula + hard twinkle).
 *
 * Reference (Adobe top sellers): "Seamless loop of twinkling stars in a
 * dark, starry night sky, glowing with blue starlight, blinking, galaxy"
 * and "Stars in sky, starry night starlight shine in space universe.
 * Twinkling and blinking stars glimmer" — formula: coloured nebula wash
 * behind dense twinkling stars, a few bright hero sparkles.
 *
 * Lessons applied:
 * - Nebula is SATURATED purple (#7B2FFF / #A855F7), never grey fog —
 *   it lifts sat(lit) instead of washing it out.
 * - Nebula clouds are soft background only; stars stay SHARP on top.
 * - Twinkle is strong but floored at 0.18 of base — stars dim, never pop.
 * - Gold stars + lavender stars + purple sky = 2 hues (gold, purple).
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
const LAVENDER = "#C9A6FF";
const PALE_LAVENDER = "#E3D4FF";
const WHITE = "#FFFFFF";

type Star = {
  x: number;
  y: number;
  r: number;
  k: number;
  phase: number;
  base: number;
  hue: string;
};

const buildStars = (seed: number, n: number, rMin: number, rMax: number): Star[] => {
  const rand = mulberry32(seed);
  const out: Star[] = [];
  for (let i = 0; i < n; i++) {
    const roll = rand();
    const hue =
      roll < 0.4 ? GOLD : roll < 0.62 ? DEEP_GOLD : roll < 0.78 ? PALE_GOLD : roll < 0.92 ? LAVENDER : PALE_LAVENDER;
    out.push({
      x: rand() * 1280,
      y: rand() * 720,
      r: rMin + rand() * (rMax - rMin),
      // Strong twinkle: up to 4 cycles per loop.
      k: 1 + Math.floor(rand() * 4),
      phase: rand() * Math.PI * 2,
      base: 0.35 + rand() * 0.6,
      hue,
    });
  }
  return out;
};

const FAR = buildStars(2901, 260, 0.8, 1.6);
const MID = buildStars(2902, 130, 1.6, 2.8);
const NEAR = buildStars(2903, 40, 2.8, 4.4);

type Hero = { x: number; y: number; size: number; k: number; phase: number; hue: string };
const HEROES: Hero[] = [
  { x: 640, y: 200, size: 30, k: 2, phase: 0.0, hue: GOLD },
  { x: 300, y: 500, size: 24, k: 3, phase: 1.5, hue: LAVENDER },
  { x: 1000, y: 460, size: 26, k: 2, phase: 2.8, hue: GOLD },
];

export const P29PurpleNebulaTwinkle: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Nebula clouds drift on whole-cycle circular paths (the moving background).
  const nebX1 = Math.sin(2 * Math.PI * p) * 70;
  const nebY1 = Math.cos(2 * Math.PI * p) * 36;
  const nebX2 = -Math.sin(2 * Math.PI * p + Math.PI / 4) * 55;
  const nebY2 = -Math.cos(2 * Math.PI * p) * 30;
  // Nebula breathing: 1 whole cycle, shallow so gates never dip.
  const nebPulse = 0.9 + 0.1 * Math.sin(2 * Math.PI * p + 1.0);

  const renderLayer = (stars: Star[], key: string) =>
    stars.map((s, i) => {
      // Strong twinkle: deep dim + bright flash, floored at 0.18 of base.
      const tw = s.base * (0.59 + 0.41 * Math.sin(2 * Math.PI * s.k * p + s.phase));
      return (
        <div
          key={`${key}-${i}`}
          style={{
            position: "absolute",
            left: s.x - s.r,
            top: s.y - s.r,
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
      {/* LAYER 0 — deep saturated violet night sky */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse at 50% 42%, #1B0B3D 0%, #12062B 52%, #05010F 100%)",
        }}
      />

      {/* LAYER 1 — purple nebula clouds (saturated, drifting, fading out) */}
      <div
        style={{
          position: "absolute",
          left: 120 + nebX1,
          top: -60 + nebY1,
          width: 880,
          height: 520,
          borderRadius: "50%",
          background:
            "radial-gradient(ellipse, rgba(123,47,255,0.34) 0%, rgba(168,85,247,0.16) 45%, rgba(0,0,0,0) 72%)",
          filter: "blur(34px)",
          opacity: nebPulse,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 620 + nebX2,
          top: 300 + nebY2,
          width: 700,
          height: 460,
          borderRadius: "50%",
          background:
            "radial-gradient(ellipse, rgba(168,85,247,0.30) 0%, rgba(123,47,255,0.12) 50%, rgba(0,0,0,0) 72%)",
          filter: "blur(30px)",
          opacity: nebPulse,
        }}
      />
      {/* Small magenta accent cloud — second hue accent, kept small */}
      <div
        style={{
          position: "absolute",
          left: 900 - nebX1 * 0.6,
          top: 40 - nebY1 * 0.6,
          width: 380,
          height: 260,
          borderRadius: "50%",
          background:
            "radial-gradient(ellipse, rgba(217,70,239,0.22) 0%, rgba(0,0,0,0) 70%)",
          filter: "blur(26px)",
          opacity: nebPulse,
        }}
      />

      {/* LAYERS 2-4 — hard-twinkling stars, sharp on top of the nebula */}
      {renderLayer(FAR, "far")}
      {renderLayer(MID, "mid")}
      {renderLayer(NEAR, "near")}

      {/* LAYER 5 — HERO sparkles (gold + lavender) */}
      {HEROES.map((h, i) => {
        const pulse = 0.65 + 0.35 * Math.sin(2 * Math.PI * h.k * p + h.phase);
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
                background: `linear-gradient(180deg, rgba(255,255,255,0) 0%, ${h.hue} 50%, rgba(255,255,255,0) 100%)`,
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
                background: `linear-gradient(90deg, rgba(255,255,255,0) 0%, ${h.hue} 50%, rgba(255,255,255,0) 100%)`,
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
                backgroundColor: WHITE,
                boxShadow: `0 0 ${s * 0.9}px ${s * 0.35}px ${h.hue}`,
              }}
            />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
