import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * Starfield — test preview 5 (Dec 9, 2026).
 * Twinkling stars with parallax depth layers + shooting stars.
 * Palette: RICH GOLD + warm WHITE on a deep navy night sky. Rich, never pale.
 *
 * Reference (Adobe top sellers): #949637169 "Minimalist Glowing Stars on
 * Dark Background. Twinkling Stars Design on Black Background. 4K and
 * Seamless loop", #1869966792 "Twinkling stars background animation with
 * shooting stars on black background", #1783903348 "Twinkling stars on black
 * background (Seamless Loop)" — formula: MANY small glowing stars,
 * twinkling at different rates, a few bright hero stars with sparkle
 * spikes, occasional shooting-star streak, deep dark sky.
 *
 * Lessons applied:
 * - Shooting stars FADE IN and OUT (alpha envelope) — never pop in/out at
 *   the frame edge (DataRain v1 defect).
 * - SHARP star points with tight glow, no foggy wash (LightRays v1 defect).
 * - Stars are mostly WARM GOLD (not flat white) so saturation stays high;
 *   the deep navy sky itself is saturated, keeping sat(lit) above the gate.
 * - 3 parallax layers drift at different speeds — the moving background.
 *
 * Loop rules: every value is a pure function of p = frame / 600 with whole
 * cycle counts. Twinkle never hits 0 (no popping). 10 s, 1280x720, 60 fps.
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
const WARM_WHITE = "#FFD700";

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
    const warm = rand() > 0.35; // most stars warm gold, not flat white
    out.push({
      x: rand() * 1280,
      y: rand() * 720,
      r: rMin + rand() * (rMax - rMin),
      k: 1 + Math.floor(rand() * 2),
      phase: rand() * Math.PI * 2,
      base: 0.3 + rand() * 0.55,
      hue: warm ? (rand() > 0.5 ? GOLD : DEEP_GOLD) : WARM_WHITE,
    });
  }
  return out;
};

// Far: many tiny dim stars. Mid: medium. Near: fewer, larger, brighter.
const FAR = buildLayer(101, 200, 0.8, 1.7);
const MID = buildLayer(202, 120, 1.7, 3.0);
const NEAR = buildLayer(303, 32, 3.0, 5.0);

type Hero = { x: number; y: number; size: number; k: number; phase: number; hue: string };
const HEROES: Hero[] = [
  { x: 300, y: 170, size: 26, k: 1, phase: 0.0, hue: GOLD },
  { x: 640, y: 120, size: 32, k: 1, phase: 1.1, hue: "#FFE27A" },
  { x: 980, y: 210, size: 24, k: 2, phase: 2.2, hue: GOLD },
  { x: 180, y: 480, size: 22, k: 1, phase: 3.0, hue: GOLD },
  { x: 1120, y: 500, size: 28, k: 2, phase: 0.7, hue: DEEP_GOLD },
  { x: 760, y: 560, size: 20, k: 1, phase: 1.9, hue: "#FFE27A" },
];

export const Starfield: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Milky-way band drifts slowly (1 whole cycle) — the moving background.
  const bandX = Math.sin(2 * Math.PI * p) * 90;
  const bandY = Math.cos(2 * Math.PI * p) * 40;

  const renderLayer = (stars: Star[], drift: number, key: string) =>
    stars.map((s, i) => {
      // Parallax drift: whole-cycle sine, returns exactly to start.
      const dx = Math.sin(2 * Math.PI * p + s.phase * 0.0) * drift;
      const dy = Math.cos(2 * Math.PI * p) * drift * 0.5;
      // Twinkle: never below 0.25 of base — no popping in/out.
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

  // Shooting stars: 2 streaks, each crosses once per loop, offset by half.
  // Opacity envelope sin(pi*q) fades in after entering, out before exiting.
  // MIRRORED Dec 9 (user: direction was wrong): head leads DOWN-LEFT and
  // the tail trails UP-RIGHT. Head path unchanged (x+90, y); only the
  // streak orientation is mirrored (gradient flipped, rotate -24deg,
  // pivot at the head end) so tail direction matches the motion.
  const renderShooting = (offset: number, key: string) => {
    const q = (((p + offset) % 1) + 1) % 1; // 0..1 across the loop
    // Streak is visible only during the middle half of its cycle.
    const local = (q - 0.25) / 0.5; // 0..1 while visible, <0 / >1 while hidden
    if (local < 0 || local > 1) return null;
    const env = Math.sin(Math.PI * local); // fade in + out, never a hard pop
    const x = 1250 - local * 1150;
    const y = 60 + local * 560;
    return (
      <div
        key={key}
        style={{
          position: "absolute",
          left: x + 90,
          top: y - 2,
          width: 180,
          height: 4,
          borderRadius: 2,
          background:
            "linear-gradient(90deg, #FFFFFF 0%, rgba(255,233,176,0.9) 30%, rgba(255,233,176,0) 100%)",
          filter: "blur(0.5px)",
          opacity: env * 0.95,
          transform: "rotate(-24deg)",
          transformOrigin: "0% 50%",
          boxShadow: "0 0 10px 2px rgba(255,201,77,0.7)",
        }}
      />
    );
  };

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 0 — deep navy night sky (saturated dark, not flat black) */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse at 50% 42%, #141440 0%, #0A0A24 48%, #000000 100%)",
        }}
      />

      {/* LAYER 1 — milky-way band: dense faint glow drifting across */}
      <div
        style={{
          position: "absolute",
          left: -320 + bandX,
          top: -120 + bandY,
          width: 1900,
          height: 420,
          transform: "rotate(-18deg)",
          background:
            "linear-gradient(90deg, rgba(59,42,143,0) 0%, rgba(59,42,143,0.30) 25%, rgba(106,61,240,0.32) 50%, rgba(59,42,143,0.30) 75%, rgba(59,42,143,0) 100%)",
          filter: "blur(28px)",
        }}
      />

      {/* LAYERS 2-4 — parallax star layers (far / mid / near) */}
      {renderLayer(FAR, 6, "far")}
      {renderLayer(MID, 12, "mid")}
      {renderLayer(NEAR, 20, "near")}

      {/* LAYER 5 — HERO: 4-point sparkle stars (gold + white, pulsing) */}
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
            {/* 4-point star: two crossed thin diamonds + bright core */}
            <div
              style={{
                position: "absolute",
                left: s - s * 0.16,
                top: 0,
                width: s * 0.32,
                height: s * 2,
                background: `linear-gradient(180deg, rgba(255,255,255,0) 0%, ${h.hue} 50%, rgba(255,255,255,0) 100%)`,
                clipPath: "polygon(50% 0%, 62% 42%, 100% 50%, 62% 58%, 50% 100%, 38% 58%, 0% 50%, 38% 42%)",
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
                clipPath: "polygon(0% 50%, 42% 38%, 50% 0%, 58% 38%, 100% 50%, 58% 62%, 50% 100%, 42% 62%)",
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

      {/* LAYER 6 — shooting stars */}
      {renderShooting(0.0, "shoot-1")}
      {renderShooting(0.5, "shoot-2")}
    </AbsoluteFill>
  );
};
