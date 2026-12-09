import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * P27 — Sparse Blue Starfield + Shooting Stars (builder C, Dec 9, 2026).
 * SPARSE icy-blue stars on a deep saturated blue sky, FOUR shooting stars
 * at staggered offsets/angles (differs from 05-Starfield: dense gold,
 * 2 shooting stars, navy sky; differs from P26: sparse, blue, meteors
 * are the hero).
 *
 * Reference (Adobe top sellers): "Stars in sky, starry night starlight
 * shine in space universe. Twinkling and blinking stars glimmer, blue
 * light shine in dark starry sky galaxy, seamless loop background" and
 * "Twinkling stars background animation with shooting stars on black
 * background" — formula: deep blue sky, few but bright blue-white stars,
 * frequent shooting-star streaks as the motion hook.
 *
 * Lessons applied:
 * - Sparse does NOT mean empty: sky itself is saturated deep blue (lum
 *   ~25-35, sat ~220) so lit% and sat(lit) stay above the gates.
 * - Stars are ICY BLUE (#4D8DFF / #66A3FF, sat ~150-180), never flat
 *   white — pure white stars would drag sat(lit) down.
 * - Shooting stars fade in AND out (sin envelope) — never pop at edges.
 * - One hero star with a cross flare anchors the frame centre-left.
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

const ICE = "#66A3FF";
const DEEP_BLUE = "#4D8DFF";
const PALE_ICE = "#BFD9FF";
const WHITE_BLUE = "#EAF2FF";

type Star = {
  x: number;
  y: number;
  r: number;
  k: number;
  phase: number;
  base: number;
  hue: string;
};

const buildStars = (seed: number, n: number): Star[] => {
  const rand = mulberry32(seed);
  const out: Star[] = [];
  for (let i = 0; i < n; i++) {
    const roll = rand();
    const hue =
      roll < 0.45 ? DEEP_BLUE : roll < 0.75 ? ICE : roll < 0.92 ? PALE_ICE : WHITE_BLUE;
    out.push({
      x: rand() * 1280,
      y: rand() * 720,
      r: 0.9 + rand() * 2.6,
      k: 1 + Math.floor(rand() * 3),
      phase: rand() * Math.PI * 2,
      base: 0.4 + rand() * 0.55,
      hue,
    });
  }
  return out;
};

const STARS = buildStars(2701, 130);

// Hero star with cross flare, centre-left (rule of thirds).
const HERO = { x: 430, y: 300, size: 34 };

type Meteor = {
  offset: number;
  x0: number;
  y0: number;
  dx: number;
  dy: number;
  len: number;
};
const METEORS: Meteor[] = [
  { offset: 0.0, x0: 1180, y0: 40, dx: -1050, dy: 480, len: 200 },
  { offset: 0.27, x0: 300, y0: 20, dx: 900, dy: 420, len: 170 },
  { offset: 0.52, x0: 1240, y0: 300, dx: -980, dy: 330, len: 190 },
  { offset: 0.76, x0: 700, y0: 10, dx: -820, dy: 520, len: 160 },
];

export const P27SparseBlueMeteors: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Slow whole-cycle drift of the sky glow (the moving background).
  const glowX = Math.sin(2 * Math.PI * p) * 60;
  const glowY = Math.cos(2 * Math.PI * p) * 30;

  const heroPulse = 0.75 + 0.25 * Math.sin(2 * Math.PI * 1 * p + 0.6);

  const renderMeteor = (m: Meteor, key: string) => {
    const q = (((p + m.offset) % 1) + 1) % 1;
    // Visible only during the middle 55% of its cycle.
    const local = (q - 0.225) / 0.55;
    if (local < 0 || local > 1) return null;
    const env = Math.sin(Math.PI * local);
    const x = m.x0 + local * m.dx;
    const y = m.y0 + local * m.dy;
    // ROOT FIX (Dec 9 v2): the streak angle used to be a hand-set `angle`
    // that did not match the velocity, so the tail sat on the wrong side
    // and the bright head flew tail-first. The streak must lie exactly on
    // the velocity line with the tail behind: rotate the div (head at its
    // right end, pivot 100% 50%) by the direction of travel itself, so the
    // tail extends at dir+180, opposite the motion, by construction.
    const dir = (Math.atan2(m.dy, m.dx) * 180) / Math.PI;
    return (
      <div
        key={key}
        style={{
          position: "absolute",
          left: x - m.len,
          top: y - 2,
          width: m.len,
          height: 4,
          borderRadius: 2,
          background:
            "linear-gradient(90deg, rgba(191,217,255,0) 0%, rgba(102,163,255,0.9) 70%, #FFFFFF 100%)",
          filter: "blur(0.5px)",
          opacity: env * 0.95,
          transform: `rotate(${dir}deg)`,
          transformOrigin: "100% 50%",
          boxShadow: "0 0 12px 2px rgba(77,141,255,0.8)",
        }}
      />
    );
  };

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 0 — deep saturated blue night sky (lit everywhere) */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(ellipse at 50% 42%, #0B1E5C 0%, #071343 52%, #020617 100%)",
        }}
      />

      {/* LAYER 1 — drifting blue glow field */}
      <div
        style={{
          position: "absolute",
          left: 180 + glowX,
          top: 60 + glowY,
          width: 900,
          height: 560,
          borderRadius: "50%",
          background:
            "radial-gradient(ellipse, rgba(77,141,255,0.22) 0%, rgba(77,141,255,0.07) 50%, rgba(0,0,0,0) 72%)",
          filter: "blur(40px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 780 - glowX,
          top: 380 - glowY,
          width: 520,
          height: 380,
          borderRadius: "50%",
          background:
            "radial-gradient(ellipse, rgba(102,163,255,0.16) 0%, rgba(0,0,0,0) 70%)",
          filter: "blur(36px)",
        }}
      />

      {/* LAYER 2 — sparse icy-blue twinkling stars */}
      {STARS.map((s, i) => {
        const tw = s.base * (0.55 + 0.45 * Math.sin(2 * Math.PI * s.k * p + s.phase));
        return (
          <div
            key={`star-${i}`}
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
      })}

      {/* LAYER 3 — HERO: one bright star with cross flare */}
      <div
        style={{
          position: "absolute",
          left: HERO.x - HERO.size,
          top: HERO.y - HERO.size,
          width: HERO.size * 2,
          height: HERO.size * 2,
          opacity: heroPulse,
        }}
      >
        <div
          style={{
            position: "absolute",
            left: HERO.size - HERO.size * 0.14,
            top: 0,
            width: HERO.size * 0.28,
            height: HERO.size * 2,
            background:
              "linear-gradient(180deg, rgba(255,255,255,0) 0%, #BFD9FF 50%, rgba(255,255,255,0) 100%)",
            clipPath:
              "polygon(50% 0%, 62% 42%, 100% 50%, 62% 58%, 50% 100%, 38% 58%, 0% 50%, 38% 42%)",
          }}
        />
        <div
          style={{
            position: "absolute",
            left: 0,
            top: HERO.size - HERO.size * 0.14,
            width: HERO.size * 2,
            height: HERO.size * 0.28,
            background:
              "linear-gradient(90deg, rgba(255,255,255,0) 0%, #BFD9FF 50%, rgba(255,255,255,0) 100%)",
            clipPath:
              "polygon(0% 50%, 42% 38%, 50% 0%, 58% 38%, 100% 50%, 58% 62%, 50% 100%, 42% 62%)",
          }}
        />
        <div
          style={{
            position: "absolute",
            left: HERO.size - HERO.size * 0.2,
            top: HERO.size - HERO.size * 0.2,
            width: HERO.size * 0.4,
            height: HERO.size * 0.4,
            borderRadius: "50%",
            backgroundColor: "#FFFFFF",
            boxShadow: `0 0 ${HERO.size}px ${HERO.size * 0.4}px rgba(102,163,255,0.95)`,
          }}
        />
      </div>

      {/* LAYER 4 — four staggered shooting stars */}
      {METEORS.map((m, i) => renderMeteor(m, `meteor-${i}`))}
    </AbsoluteFill>
  );
};
