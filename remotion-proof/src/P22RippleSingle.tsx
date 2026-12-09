import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { Core, GlowBlob, Rings, Sparks, buildSparks } from "./RippleShared";

/**
 * P22 — Ripple Rings: SINGLE source, centre, TEAL.
 * Hero: one pulsing white-hot core at frame centre; 6 crisp teal rings
 * expand and fade out as they grow (never hard-clip at the edge).
 * Palette: deep rich TEAL on near-black. 1 hue.
 * Reference: Adobe Stock #2098521682 (glowing rings on black),
 * #873573228 (outlined circles on black).
 * Differs from RippleRings (dual source, teal+cyan): single centre source.
 *
 * Loop: every value a pure function of p = frame / 600, whole cycles.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const TEAL = "0,229,192";
const SPARKS = buildSparks(22222, 14);

export const P22RippleSingle: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  return (
    <AbsoluteFill style={{ backgroundColor: "#03161A", overflow: "hidden" }}>
      {/* LAYER 1 — drifting back glow (moving background, low + soft) */}
      <GlowBlob x={330} y={180} w={560} h={420} hue={TEAL} p={p} dx={70} dy={46} alpha={0.26} />
      <GlowBlob x={700} y={320} w={520} h={400} hue={TEAL} p={p} dx={-70} dy={-46} alpha={0.20} />

      {/* LAYER 2 — 6 expanding rings from the centre source */}
      <Rings cx={640} cy={360} count={6} maxR={720} minR={30} hue={TEAL} p={p} offset={0} underlay={26} />

      {/* LAYER 3 — twinkling sparkle dust */}
      <Sparks sparks={SPARKS} p={p} hue={TEAL} />

      {/* LAYER 4 — HERO: the pulsing source core */}
      <Core cx={640} cy={360} hue={TEAL} p={p} cycles={6} size={52} phase={0} />
    </AbsoluteFill>
  );
};
