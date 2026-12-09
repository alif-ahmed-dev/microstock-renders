import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * LightRays — test preview 2 (Dec 9, 2026).
 * Light-leak / rays fan from one bright source. Palette: DEEP RICH TEAL +
 * PURPLE on black. NOT gold. Colours deep + saturated, glow tight and
 * motivated by the visible source orb only.
 *
 * Loop rules: every value is a pure function of p = frame / 600.
 * Fan sways with sin(2π·p) — whole cycles, seam-safe. Rays pulse with
 * whole-cycle counts. 10 s, 1280x720, 60 fps, 600 frames.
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

const SX = 640; // source x
const SY = 250; // source y
const TEAL = "0,245,212";
const PURPLE = "181,55,242";
const VIOLET = "123,47,255";

type Ray = { angle: number; len: number; w: number; hue: string; k: number; phase: number; base: number };
type Bokeh = { x: number; y: number; r: number; k: number; phase: number; hue: string };

const buildRays = (): Ray[] => {
  const rand = mulberry32(777);
  const rays: Ray[] = [];
  const N = 13; // v2.1: more beams = more light + more definition
  for (let i = 0; i < N; i++) {
    const angle = 20 + (i / (N - 1)) * 140; // fan 20°..160° (downward)
    rays.push({
      angle,
      len: 640 + rand() * 220,
      w: 30 + rand() * 40, // narrower in v2: defined beams, not fat fog bars
      hue: i % 3 === 2 ? VIOLET : i % 2 === 0 ? TEAL : PURPLE,
      k: 1 + Math.floor(rand() * 3), // whole pulse cycles per loop
      phase: rand() * Math.PI * 2,
      base: 0.65 + rand() * 0.3,
    });
  }
  return rays;
};

const buildBokeh = (): Bokeh[] => {
  const rand = mulberry32(555);
  const dots: Bokeh[] = [];
  for (let i = 0; i < 10; i++) {
    dots.push({
      x: rand() * 1280,
      y: rand() * 720,
      r: 3 + rand() * 7,
      k: 1 + Math.floor(rand() * 2),
      phase: rand() * Math.PI * 2,
      hue: rand() > 0.5 ? TEAL : PURPLE,
    });
  }
  return dots;
};

const RAYS = buildRays();
const BOKEH = buildBokeh();

export const LightRays: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Whole fan sways ±7° (eased sine, 1 cycle per loop).
  const sway = Math.sin(2 * Math.PI * p) * 7;
  // Leak band drifts across the frame (1 whole cycle).
  const leakX = Math.sin(2 * Math.PI * p) * 260;
  // Back blobs drift in whole-cycle circles.
  const blobX = Math.cos(2 * Math.PI * p) * 60;
  const blobY = Math.sin(2 * Math.PI * p) * 40;
  // Source pulse: shallow (0.8–1.0) so brightness never dips below the gate.
  const corePulse = 0.9 + 0.1 * Math.cos(2 * Math.PI * 2 * p);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 1 — drifting back glow blobs (the moving background) */}
      <div
        style={{
          position: "absolute",
          left: 60 + blobX,
          top: 420 + blobY,
          width: 480,
          height: 360,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(0,245,212,0.22) 0%, rgba(0,245,212,0.07) 50%, rgba(0,0,0,0) 70%)",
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
          background:
            "radial-gradient(circle, rgba(181,55,242,0.22) 0%, rgba(181,55,242,0.07) 50%, rgba(0,0,0,0) 70%)",
          filter: "blur(40px)",
        }}
      />

      {/* LAYER 2 — drifting light-leak band */}
      <div
        style={{
          position: "absolute",
          left: -80 + leakX,
          top: 170,
          width: 1440,
          height: 240,
          transform: "rotate(-16deg)",
          background:
            "linear-gradient(90deg, rgba(0,245,212,0) 0%, rgba(0,245,212,0.20) 30%, rgba(181,55,242,0.20) 70%, rgba(181,55,242,0) 100%)",
          filter: "blur(14px)",
        }}
      />

      {/* LAYER 3 — rays fan (hero layer, all rays from the source orb) */}
      <div
        style={{
          position: "absolute",
          left: SX,
          top: SY,
          transform: `rotate(${sway}deg)`,
        }}
      >
        {RAYS.map((r, i) => {
          const pulse = 0.7 + 0.3 * Math.sin(2 * Math.PI * r.k * p + r.phase);
          const coreW = Math.max(7, r.w * 0.45); // v2.1: wider core lifts lum
          return (
            <div key={`ray-${i}`}>
              {/* Soft underlay — faint halo, low opacity (v2: was the fog) */}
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
              {/* Sharp core — the defined beam (v2 fix for the hazy look) */}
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

      {/* LAYER 4 — drifting bokeh dust (whole-cycle vertical wrap) */}
      {BOKEH.map((d, i) => {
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

      {/* LAYER 5 — HERO: the source orb (only motivated glow in the scene) */}
      <div
        style={{
          position: "absolute",
          left: SX - 30,
          top: SY - 30,
          width: 60,
          height: 60,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, #FFFFFF 0%, #C8FFF4 45%, #00F5D4 100%)",
          boxShadow: `0 0 ${44 * corePulse}px ${16 * corePulse}px rgba(0,245,212,0.95), 0 0 ${60 * corePulse}px ${20 * corePulse}px rgba(181,55,242,0.30)`,
          transform: `scale(${0.96 + 0.06 * corePulse})`,
        }}
      />
      {/* Thin bright ring around the source */}
      <div
        style={{
          position: "absolute",
          left: SX - 52,
          top: SY - 52,
          width: 104,
          height: 104,
          borderRadius: "50%",
          border: "2px solid rgba(0,245,212,0.8)",
          opacity: 0.7 * corePulse,
        }}
      />
    </AbsoluteFill>
  );
};
