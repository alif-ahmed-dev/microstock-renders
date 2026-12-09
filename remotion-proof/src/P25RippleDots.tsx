import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { Core, GlowBlob, Rings, Sparks, buildSparks, mulberry32 } from "./RippleShared";

/**
 * P25 — Ripple Rings: concentric rings + PULSING DOTS, PURPLE-TEAL.
 * Hero: one pulsing core at centre; 5 crisp rings alternate saturated
 * purple / teal; 12 dots orbit slowly on a ring around the core (1 whole
 * orbit per loop) and pulse in sequence (3 whole pulses per loop).
 * Palette: rich PURPLE + deep TEAL on near-black. 2 hues.
 * Reference: Adobe Stock #2098521682 (glowing rings on black),
 * #873573228 (outlined circles on black).
 * Differs from RippleRings (dual source, teal+cyan): single source,
 * two-hue alternating rings + orbiting pulsing dot ring.
 *
 * Loop: every value a pure function of p = frame / 600, whole cycles.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const PURPLE = "176,38,255";
const TEAL = "0,229,192";
const SPARKS = buildSparks(25252, 12);

type Dot = { angle: number; r: number; k: number; phase: number };
const buildDots = (): Dot[] => {
  const rand = mulberry32(25253);
  const out: Dot[] = [];
  for (let i = 0; i < 12; i++) {
    out.push({
      angle: (i / 12) * Math.PI * 2,
      r: 7 + rand() * 4,
      k: 3,
      phase: (i / 12) * Math.PI * 2,
    });
  }
  return out;
};
const DOTS = buildDots();
const ORBIT_R = 210;

export const P25RippleDots: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  return (
    <AbsoluteFill style={{ backgroundColor: "#0E0716", overflow: "hidden" }}>
      {/* LAYER 1 — drifting back glow (moving background, low + soft) */}
      <GlowBlob x={330} y={180} w={560} h={420} hue={PURPLE} p={p} dx={70} dy={46} alpha={0.24} />
      <GlowBlob x={700} y={320} w={520} h={400} hue={TEAL} p={p} dx={-70} dy={-46} alpha={0.18} />

      {/* LAYER 2 — 5 expanding rings, alternating purple / teal */}
      <Rings cx={640} cy={360} count={5} maxR={700} minR={30} hue={PURPLE} p={p} offset={0} underlay={24} />
      <Rings cx={640} cy={360} count={5} maxR={700} minR={30} hue={TEAL} p={p} offset={0.1} underlay={24} />

      {/* LAYER 3 — orbiting pulsing dot ring (1 orbit + 3 pulses per loop) */}
      {DOTS.map((d, i) => {
        const a = d.angle + 2 * Math.PI * p;
        const x = 640 + Math.cos(a) * ORBIT_R;
        const y = 360 + Math.sin(a) * ORBIT_R;
        const pulse = 0.55 + 0.45 * Math.sin(2 * Math.PI * d.k * p + d.phase);
        const hue = i % 2 === 0 ? PURPLE : TEAL;
        return (
          <div
            key={`dot-${i}`}
            style={{
              position: "absolute",
              left: x - d.r * pulse,
              top: y - d.r * pulse,
              width: d.r * 2 * pulse,
              height: d.r * 2 * pulse,
              borderRadius: "50%",
              backgroundColor: `rgba(${hue},1)`,
              opacity: 0.65 + 0.35 * pulse,
              boxShadow: `0 0 14px 4px rgba(${hue},0.7)`,
            }}
          />
        );
      })}

      {/* LAYER 4 — twinkling sparkle dust */}
      <Sparks sparks={SPARKS} p={p} hue={PURPLE} />

      {/* LAYER 5 — HERO: the pulsing source core */}
      <Core cx={640} cy={360} hue={PURPLE} p={p} cycles={5} size={52} phase={0} />
    </AbsoluteFill>
  );
};
