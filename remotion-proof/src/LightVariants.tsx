import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * Light variants P12–P16 (Dec 9, 2026). Light-leak / god-rays, 600f/60fps.
 * Reference: Adobe top sellers — defined volumetric beams from one bright
 * source on black, dust/bokeh, warm gold beams, teal graded leak.
 * Must differ from existing 02-LightRays v2 (teal+purple fan from centre):
 * different source positions, fan directions, palettes, ray counts.
 * Loop: pure function of p=frame/600, whole cycles, frame 600 == frame 0.
 * Every beam fades to 0 along its length — nothing hard-clips at an edge.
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

type RaysCfg = {
  seed: number;
  sx: number;
  sy: number;
  orbR: number;
  orbCore: string; // hex centre
  orbMid: string;
  orbEdge: string; // "r,g,b"
  rayCount: number;
  angleMin: number;
  angleMax: number;
  hues: string[]; // "r,g,b" cycle
  rayLenMin: number;
  rayLenMax: number;
  rayWMin: number;
  rayWMax: number;
  swayDeg: number;
  leak: boolean;
  leakY: number;
  leakAngle: number;
  leakHues: [string, string];
  bokeh: number;
  bokehHues: string[];
  dust: number;
  glowHues: [string, string];
  leakOp: number; // leak-band peak opacity
  blobOp: number; // back-glow blob peak opacity
};

type Ray = { angle: number; len: number; w: number; hue: string; k: number; phase: number; base: number };
type Dot = { x: number; y: number; r: number; k: number; phase: number; hue: string };

const buildRays = (cfg: RaysCfg): Ray[] => {
  const rand = mulberry32(cfg.seed);
  const rays: Ray[] = [];
  for (let i = 0; i < cfg.rayCount; i++) {
    const angle =
      cfg.rayCount === 1
        ? (cfg.angleMin + cfg.angleMax) / 2
        : cfg.angleMin + (i / (cfg.rayCount - 1)) * (cfg.angleMax - cfg.angleMin);
    rays.push({
      angle,
      len: cfg.rayLenMin + rand() * (cfg.rayLenMax - cfg.rayLenMin),
      w: cfg.rayWMin + rand() * (cfg.rayWMax - cfg.rayWMin),
      hue: cfg.hues[i % cfg.hues.length],
      k: 1 + Math.floor(rand() * 3),
      phase: rand() * Math.PI * 2,
      base: 0.65 + rand() * 0.3,
    });
  }
  return rays;
};

const buildDots = (seed: number, n: number, hues: string[]): Dot[] => {
  const rand = mulberry32(seed);
  const dots: Dot[] = [];
  for (let i = 0; i < n; i++) {
    dots.push({
      x: rand() * 1280,
      y: rand() * 720,
      r: 3 + rand() * 8,
      k: 1 + Math.floor(rand() * 2),
      phase: rand() * Math.PI * 2,
      hue: hues[i % hues.length],
    });
  }
  return dots;
};

const RaysScene: React.FC<{ cfg: RaysCfg }> = ({ cfg }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const rays = buildRays(cfg);
  const bokeh = buildDots(cfg.seed + 100, cfg.bokeh, cfg.bokehHues);
  const dust = buildDots(cfg.seed + 200, cfg.dust, cfg.hues);
  const sway = Math.sin(2 * Math.PI * p) * cfg.swayDeg;
  const leakX = Math.sin(2 * Math.PI * p) * 260;
  const blobX = Math.cos(2 * Math.PI * p) * 60;
  const blobY = Math.sin(2 * Math.PI * p) * 40;
  const corePulse = 0.9 + 0.1 * Math.cos(2 * Math.PI * 2 * p);
  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* back glow blobs */}
      <div
        style={{
          position: "absolute",
          left: 60 + blobX,
          top: 420 + blobY,
          width: 480,
          height: 360,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${cfg.glowHues[0]},${cfg.blobOp}) 0%, rgba(${cfg.glowHues[0]},${cfg.blobOp * 0.3}) 50%, rgba(0,0,0,0) 70%)`,
          filter: "blur(40px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 780 - blobX,
          top: 380 - blobY,
          width: 440,
          height: 340,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${cfg.glowHues[1]},${cfg.blobOp}) 0%, rgba(${cfg.glowHues[1]},${cfg.blobOp * 0.3}) 50%, rgba(0,0,0,0) 70%)`,
          filter: "blur(40px)",
        }}
      />
      {/* drifting light-leak band */}
      {cfg.leak && (
        <div
          style={{
            position: "absolute",
            left: -80 + leakX,
            top: cfg.leakY,
            width: 1440,
            height: 240,
            transform: `rotate(${cfg.leakAngle}deg)`,
            background: `linear-gradient(90deg, rgba(${cfg.leakHues[0]},0) 0%, rgba(${cfg.leakHues[0]},${cfg.leakOp}) 30%, rgba(${cfg.leakHues[1]},${cfg.leakOp}) 70%, rgba(${cfg.leakHues[1]},0) 100%)`,
            filter: "blur(14px)",
          }}
        />
      )}
      {/* ray fan from the source */}
      <div
        style={{
          position: "absolute",
          left: cfg.sx,
          top: cfg.sy,
          transform: `rotate(${sway}deg)`,
        }}
      >
        {rays.map((r, i) => {
          const pulse = 0.7 + 0.3 * Math.sin(2 * Math.PI * r.k * p + r.phase);
          const coreW = Math.max(7, r.w * 0.45);
          return (
            <div key={`ray-${i}`}>
              <div
                style={{
                  position: "absolute",
                  left: 0,
                  top: -r.w / 2,
                  width: r.len,
                  height: r.w,
                  background: `linear-gradient(90deg, rgba(${r.hue},0.5) 0%, rgba(${r.hue},0.22) 35%, rgba(${r.hue},0) 100%)`,
                  filter: "blur(10px)",
                  opacity: r.base * pulse * 0.7,
                  transform: `rotate(${r.angle}deg)`,
                  transformOrigin: "0 50%",
                }}
              />
              <div
                style={{
                  position: "absolute",
                  left: 0,
                  top: -coreW / 2,
                  width: r.len,
                  height: coreW,
                  background: `linear-gradient(90deg, rgba(${r.hue},1) 0%, rgba(${r.hue},0.85) 25%, rgba(${r.hue},0.15) 60%, rgba(${r.hue},0) 100%)`,
                  filter: "blur(1px)",
                  opacity: r.base * pulse,
                  transform: `rotate(${r.angle}deg)`,
                  transformOrigin: "0 50%",
                }}
              />
            </div>
          );
        })}
      </div>
      {/* dust + bokeh */}
      {[...dust, ...bokeh].map((d, i) => {
        const y = ((d.phase / (Math.PI * 2) + p * d.k) % 1) * 720;
        const tw = 0.3 + 0.7 * Math.abs(Math.sin(2 * Math.PI * d.k * p + d.phase));
        return (
          <div
            key={`bk-${i}`}
            style={{
              position: "absolute",
              left: d.x - d.r,
              top: y - d.r,
              width: d.r * 2,
              height: d.r * 2,
              borderRadius: "50%",
              backgroundColor: `rgba(${d.hue},0.9)`,
              opacity: tw,
              boxShadow: `0 0 6px 2px rgba(${d.hue},0.7)`,
            }}
          />
        );
      })}
      {/* HERO source orb */}
      <div
        style={{
          position: "absolute",
          left: cfg.sx - cfg.orbR,
          top: cfg.sy - cfg.orbR,
          width: cfg.orbR * 2,
          height: cfg.orbR * 2,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${cfg.orbCore} 0%, ${cfg.orbMid} 45%, rgba(${cfg.orbEdge},1) 100%)`,
          boxShadow: `0 0 ${44 * corePulse}px ${16 * corePulse}px rgba(${cfg.orbEdge},0.95), 0 0 ${60 * corePulse}px ${20 * corePulse}px rgba(${cfg.glowHues[1]},0.30)`,
          transform: `scale(${0.96 + 0.06 * corePulse})`,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: cfg.sx - cfg.orbR - 22,
          top: cfg.sy - cfg.orbR - 22,
          width: (cfg.orbR + 22) * 2,
          height: (cfg.orbR + 22) * 2,
          borderRadius: "50%",
          border: `2px solid rgba(${cfg.orbEdge},0.8)`,
          opacity: 0.7 * corePulse,
        }}
      />
    </AbsoluteFill>
  );
};

const TEAL = "0,245,212";
const PURPLE = "181,55,242";
const VIOLET = "123,47,255";
const GOLD = "255,190,40";
const AMBER = "255,140,0";
const BLUE = "0,140,255";
const CYAN = "0,200,255";
const PINK = "255,45,149";
const MAGENTA = "255,0,200";
const GREEN = "0,255,120";

export const P12RaysTealPurpleTopLeft: React.FC = () => (
  <RaysScene
    cfg={{
      seed: 7012, sx: 90, sy: 70, orbR: 34,
      orbCore: "#FFFFFF", orbMid: "#C8FFF4", orbEdge: TEAL,
      rayCount: 15, angleMin: 8, angleMax: 82,
      hues: [TEAL, PURPLE, VIOLET],
      rayLenMin: 700, rayLenMax: 1000, rayWMin: 26, rayWMax: 64,
      swayDeg: 6, leak: true, leakY: 200, leakAngle: -12,
      leakHues: [TEAL, PURPLE], bokeh: 10, bokehHues: [TEAL, PURPLE],
      dust: 8, glowHues: [TEAL, PURPLE], leakOp: 0.22, blobOp: 0.24,
    }}
  />
);

export const P13RaysGoldRising: React.FC = () => (
  <RaysScene
    cfg={{
      seed: 7013, sx: 640, sy: 660, orbR: 36,
      orbCore: "#FFF8E0", orbMid: "#FFE08A", orbEdge: GOLD,
      rayCount: 13, angleMin: 195, angleMax: 345,
      hues: [GOLD, AMBER, "255,215,120"],
      rayLenMin: 620, rayLenMax: 900, rayWMin: 28, rayWMax: 66,
      swayDeg: 5, leak: true, leakY: 420, leakAngle: 10,
      leakHues: [GOLD, AMBER], bokeh: 12, bokehHues: [GOLD, AMBER],
      dust: 10, glowHues: [GOLD, AMBER], leakOp: 0.22, blobOp: 0.24,
    }}
  />
);

export const P14LeakBlueBand: React.FC = () => (
  <RaysScene
    cfg={{
      seed: 7014, sx: 1150, sy: 90, orbR: 26,
      orbCore: "#FFFFFF", orbMid: "#D6F0FF", orbEdge: BLUE,
      rayCount: 7, angleMin: 95, angleMax: 165,
      hues: [BLUE, CYAN],
      rayLenMin: 500, rayLenMax: 800, rayWMin: 30, rayWMax: 70,
      swayDeg: 4, leak: true, leakY: 260, leakAngle: -16,
      leakHues: [BLUE, CYAN], bokeh: 8, bokehHues: [BLUE, CYAN],
      dust: 6, glowHues: [BLUE, CYAN], leakOp: 0.34, blobOp: 0.34,
    }}
  />
);

export const P15LeakPinkBokeh: React.FC = () => (
  <RaysScene
    cfg={{
      seed: 7015, sx: 1150, sy: 80, orbR: 32,
      orbCore: "#FFFFFF", orbMid: "#FFD6EC", orbEdge: PINK,
      rayCount: 11, angleMin: 100, angleMax: 175,
      hues: [PINK, MAGENTA, "255,110,190"],
      rayLenMin: 600, rayLenMax: 950, rayWMin: 26, rayWMax: 62,
      swayDeg: 6, leak: true, leakY: 300, leakAngle: 14,
      leakHues: [PINK, MAGENTA], bokeh: 22, bokehHues: [PINK, MAGENTA],
      dust: 10, glowHues: [PINK, MAGENTA], leakOp: 0.22, blobOp: 0.24,
    }}
  />
);

export const P16GodRaysGreenTop: React.FC = () => (
  <RaysScene
    cfg={{
      seed: 7016, sx: 640, sy: 60, orbR: 34,
      orbCore: "#FFFFFF", orbMid: "#D2FFE4", orbEdge: GREEN,
      rayCount: 14, angleMin: 25, angleMax: 155,
      hues: [GREEN, TEAL, "0,220,140"],
      rayLenMin: 650, rayLenMax: 950, rayWMin: 26, rayWMax: 60,
      swayDeg: 5, leak: true, leakY: 180, leakAngle: -8,
      leakHues: [GREEN, TEAL], bokeh: 10, bokehHues: [GREEN, TEAL],
      dust: 12, glowHues: [GREEN, TEAL], leakOp: 0.22, blobOp: 0.24,
    }}
  />
);
