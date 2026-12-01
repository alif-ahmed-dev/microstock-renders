import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { noise2D } from "@remotion/noise";
import { Star, Triangle } from "@remotion/shapes";
import { getLength, getPointAtLength } from "@remotion/paths";
import { loadFont } from "@remotion/google-fonts/Cinzel";

/**
 * UpgradesTest — tests Remotion's own free packages in ONE richer scene:
 * 1. @remotion/noise — noise2D-driven gold grain field (opacity breathes)
 * 2. @remotion/shapes — <Star> ring + <Triangle> centre rosette
 * 3. @remotion/paths — comet dots travelling a closed circular orbit
 *    via getPointAtLength (exact, deterministic, loop-safe)
 * 4. @remotion/google-fonts — Cinzel "GOLD" title (test scene only,
 *    NOT a stock deliverable — stock videos carry no text)
 *
 * 15 s, 1280x720, 60 fps, 900 frames. Pure black overlay ground,
 * gold-only. Every animated value is a pure function of loop phase
 * p = frame / 900 with whole cycles per loop, so frame 900 == frame 0.
 */

const { fontFamily } = loadFont();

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

type GrainDot = { x: number; y: number; r: number; seed: number };

const buildGrain = (count: number): GrainDot[] => {
  const rand = mulberry32(4242);
  const dots: GrainDot[] = [];
  for (let i = 0; i < count; i++) {
    dots.push({
      x: rand() * 1280,
      y: rand() * 720,
      r: 1 + rand() * 2.5,
      seed: Math.floor(rand() * 1000),
    });
  }
  return dots;
};

const GRAIN = buildGrain(110);

const CX = 640;
const CY = 360;
const GOLD = "#FFD27A";
const GOLD_DEEP = "#FFB347";
const ORBIT_R = 290;

// Closed circular orbit path (two semicircles) — start == end, so the
// comets wrapping from length L back to 0 is seamless.
const ORBIT_PATH = `M ${CX} ${CY - ORBIT_R} A ${ORBIT_R} ${ORBIT_R} 0 1 0 ${CX} ${CY + ORBIT_R} A ${ORBIT_R} ${ORBIT_R} 0 1 0 ${CX} ${CY - ORBIT_R} Z`;
const ORBIT_LEN = getLength(ORBIT_PATH);

// Static Archimedean spiral decoration (3 turns, 60 -> 280 radius).
const buildSpiral = (): string => {
  const turns = 3;
  const steps = 220;
  let d = "";
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const ang = t * turns * Math.PI * 2;
    const r = 60 + t * 220;
    const x = CX + r * Math.cos(ang);
    const y = CY + r * Math.sin(ang);
    d += (i === 0 ? "M " : " L ") + x.toFixed(1) + " " + y.toFixed(1);
  }
  return d;
};
const SPIRAL_PATH = buildSpiral();

const COMETS = 8;
const STARS = 8;

export const UpgradesTest: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames; // loop phase 0..1

  // AJ20 pulse: 2 pulses per loop, peak at frame 0 and at mid-loop.
  const pulse = 0.5 + 0.5 * Math.cos(2 * Math.PI * 2 * p);
  // Star ring: 1 whole turn per loop. Triangle rosette: 1 whole turn back.
  const ringRot = 360 * p;
  const rosetteRot = -360 * p;

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 1 — back glow field (pulse-driven) */}
      <div
        style={{
          position: "absolute",
          left: CX - 260,
          top: CY - 260,
          width: 520,
          height: 520,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(255,179,71,0.55) 0%, rgba(255,179,71,0.12) 45%, rgba(0,0,0,0) 70%)",
          filter: "blur(46px)",
          opacity: 0.5 + 0.3 * pulse,
          transform: `scale(${1 + 0.08 * pulse})`,
        }}
      />

      {/* LAYER 2 — static spiral decoration (low opacity gold) */}
      <svg
        style={{ position: "absolute", inset: 0 }}
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
      >
        <path
          d={SPIRAL_PATH}
          fill="none"
          stroke={GOLD}
          strokeWidth={1.5}
          opacity={0.22}
        />
      </svg>

      {/* LAYER 3 — @remotion/noise grain field: opacity breathes with
          noise2D; the noise coordinates ride cos/sin of phase (2 whole
          cycles), so the grain loops exactly. */}
      {GRAIN.map((dot, i) => {
        const n =
          noise2D(
            dot.seed,
            dot.x * 0.02 + 3 * Math.cos(2 * Math.PI * 2 * p),
            dot.y * 0.02 + 3 * Math.sin(2 * Math.PI * 2 * p),
          ) *
            0.5 +
          0.5;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: dot.x - dot.r,
              top: dot.y - dot.r,
              width: dot.r * 2,
              height: dot.r * 2,
              borderRadius: "50%",
              backgroundColor: GOLD,
              opacity: 0.1 + 0.7 * n,
            }}
          />
        );
      })}

      {/* LAYER 4 — @remotion/shapes: 8-point star ring (rotating).
          <Star> draws at its own origin, so each star sits in a
          positioned wrapper div. */}
      {Array.from({ length: STARS }, (_, i) => {
        const ang = (i / STARS) * Math.PI * 2 + (ringRot * Math.PI) / 180;
        const x = CX + 210 * Math.cos(ang);
        const y = CY + 210 * Math.sin(ang);
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: x - 32,
              top: y - 32,
              width: 64,
              height: 64,
              opacity: 0.55 + 0.35 * pulse,
            }}
          >
            <Star
              points={8}
              innerRadius={13}
              outerRadius={32}
              edgeRoundness={0.3}
              cornerRadius={4}
              fill={GOLD}
            />
          </div>
        );
      })}

      {/* LAYER 5 — @remotion/shapes: triangle rosette at centre */}
      {[0, 120, 240].map((deg) => (
        <div
          key={deg}
          style={{
            position: "absolute",
            left: CX - 75,
            top: CY - 65,
            transform: `rotate(${deg + rosetteRot}deg)`,
            transformOrigin: "75px 65px",
            opacity: 0.5 + 0.3 * pulse,
          }}
        >
          <Triangle length={150} direction="up" fill={GOLD_DEEP} opacity={0.85} />
        </div>
      ))}

      {/* LAYER 6 — @remotion/paths: 8 comet dots on the closed orbit,
          2 whole traversals per loop each. */}
      {Array.from({ length: COMETS }, (_, i) => {
        const len = (((p * 2 + i / COMETS) % 1) + 1) % 1 * ORBIT_LEN;
        const pt = getPointAtLength(ORBIT_PATH, len);
        if (!pt) {
          return null;
        }
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: pt.x - 7,
              top: pt.y - 7,
              width: 14,
              height: 14,
              borderRadius: "50%",
              backgroundColor: "#FFF6DC",
              boxShadow: `0 0 18px 6px rgba(255,210,122,0.9)`,
              opacity: 0.6 + 0.4 * pulse,
            }}
          />
        );
      })}

      {/* LAYER 7 — @remotion/google-fonts Cinzel title (test only) */}
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          bottom: 42,
          textAlign: "center",
          fontFamily,
          fontSize: 58,
          fontWeight: 700,
          letterSpacing: 18,
          color: GOLD,
          opacity: 0.55 + 0.35 * pulse,
        }}
      >
        GOLD
      </div>
    </AbsoluteFill>
  );
};
