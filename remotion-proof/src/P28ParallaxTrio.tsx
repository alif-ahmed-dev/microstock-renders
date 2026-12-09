import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * P28 — Parallax Starfield, Gold/White/Cyan (builder C, Dec 9, 2026).
 * THREE parallax layers drifting in DIFFERENT directions at different
 * speeds — far gold drifts left, mid white drifts right, near cyan drifts
 * down-left (differs from 05-Starfield: all layers drift the same sine;
 * differs from P26/P27: direction-split parallax is the motion hook).
 *
 * Reference (Adobe top sellers): "Night starry skies with twinkling and
 * blinking stars seamless loop. Abstract dark 3D animation with glowing
 * stars or particles" — formula: layered depth, coloured star populations
 * per layer, deep dark sky with a coloured glow.
 *
 * Lessons applied:
 * - One hue per layer = clean colour read: gold far, white mid, cyan near.
 * - Cyan stars (#00E5FF, sat 255) + gold stars keep sat(lit) high.
 * - Drift is whole-cycle sine per layer with different phases — frame 600
 *   == frame 0 exactly.
 * - Two coloured glow pools (gold top-right, cyan bottom-left) balance the
 *   frame; both fade to transparent, nothing hard-clips at edges.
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
const WHITE = "#FFFFFF";
const WARM_WHITE = "#FFF3D6";
const CYAN = "#00E5FF";
const PALE_CYAN = "#7DF9FF";

type Star = {
  x: number;
  y: number;
  r: number;
  k: number;
  phase: number;
  base: number;
  hue: string;
};

const buildLayer = (
  seed: number,
  n: number,
  rMin: number,
  rMax: number,
  hues: string[],
): Star[] => {
  const rand = mulberry32(seed);
  const out: Star[] = [];
  for (let i = 0; i < n; i++) {
    out.push({
      x: rand() * 1280,
      y: rand() * 720,
      r: rMin + rand() * (rMax - rMin),
      k: 1 + Math.floor(rand() * 3),
      phase: rand() * Math.PI * 2,
      base: 0.35 + rand() * 0.6,
      hue: hues[Math.floor(rand() * hues.length)],
    });
  }
  return out;
};

// Far: gold, many tiny. Mid: white, medium. Near: cyan, fewer + larger.
const FAR = buildLayer(2801, 300, 0.8, 1.6, [GOLD, DEEP_GOLD, PALE_GOLD]);
const MID = buildLayer(2802, 140, 1.6, 2.8, [WHITE, WARM_WHITE, PALE_GOLD]);
const NEAR = buildLayer(2803, 55, 2.8, 4.6, [CYAN, PALE_CYAN, CYAN, WHITE]);

type Hero = { x: number; y: number; size: number; k: number; phase: number; hue: string };
const HEROES: Hero[] = [
  { x: 640, y: 360, size: 30, k: 1, phase: 0.0, hue: CYAN },
  { x: 220, y: 170, size: 24, k: 2, phase: 1.2, hue: GOLD },
  { x: 1060, y: 540, size: 26, k: 1, phase: 2.4, hue: GOLD },
];

export const P28ParallaxTrio: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Per-layer drift vectors — whole-cycle sines, different directions:
  // far drifts LEFT slowly, mid drifts RIGHT, near drifts DOWN-LEFT fast.
  const farX = -Math.sin(2 * Math.PI * p) * 10;
  const farY = Math.cos(2 * Math.PI * p) * 4;
  const midX = Math.sin(2 * Math.PI * p + Math.PI / 3) * 22;
  const midY = -Math.cos(2 * Math.PI * p) * 8;
  const nearX = -Math.sin(2 * Math.PI * p + Math.PI / 2) * 40;
  const nearY = Math.sin(2 * Math.PI * p) * 26;

  const renderLayer = (
    stars: Star[],
    dx: number,
    dy: number,
    key: string,
  ) =>
    stars.map((s, i) => {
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
      {/* LAYER 0 — deep teal-navy night sky (saturated dark) */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse at 50% 45%, #0A1428 0%, #061020 55%, #010409 100%)",
        }}
      />

      {/* LAYER 1 — gold glow pool top-right + cyan glow pool bottom-left */}
      <div
        style={{
          position: "absolute",
          left: 760,
          top: -120,
          width: 620,
          height: 420,
          borderRadius: "50%",
          background:
            "radial-gradient(ellipse, rgba(255,183,0,0.16) 0%, rgba(255,183,0,0.05) 55%, rgba(0,0,0,0) 75%)",
          filter: "blur(28px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: -80,
          top: 420,
          width: 620,
          height: 420,
          borderRadius: "50%",
          background:
            "radial-gradient(ellipse, rgba(0,229,255,0.16) 0%, rgba(0,229,255,0.05) 55%, rgba(0,0,0,0) 75%)",
          filter: "blur(28px)",
        }}
      />

      {/* LAYERS 2-4 — parallax star layers, one hue per layer */}
      {renderLayer(FAR, farX, farY, "far")}
      {renderLayer(MID, midX, midY, "mid")}
      {renderLayer(NEAR, nearX, nearY, "near")}

      {/* LAYER 5 — HERO sparkles: centre cyan, two gold flanks */}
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
                backgroundColor: "#FFFFFF",
                boxShadow: `0 0 ${s * 0.9}px ${s * 0.35}px ${h.hue}`,
              }}
            />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
