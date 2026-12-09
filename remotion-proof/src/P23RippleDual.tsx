import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { Core, GlowBlob, Rings, Sparks, buildSparks } from "./RippleShared";

/**
 * P22 — Ripple Rings: DUAL source, DIAGONAL, CYAN.
 * Hero: two pulsing white-hot cores on a diagonal (upper-left + lower-right);
 * 5 crisp cyan rings each, phase-offset so the wavefronts interleave and
 * overlap. Rings fade out as they grow (never hard-clip at the edge).
 * Palette: deep rich CYAN on near-black. 1 hue.
 * Reference: Adobe Stock #2098521682 (glowing rings on black),
 * #873573228 (outlined circles on black).
 * Differs from RippleRings (horizontal centre pair, teal+cyan, 8 rings):
 * diagonal layout, both sources cyan, 5 rings each.
 *
 * Loop: every value a pure function of p = frame / 600, whole cycles.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const CYAN = "0,216,255";
const SPARKS = buildSparks(23232, 14);

export const P23RippleDual: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  return (
    <AbsoluteFill style={{ backgroundColor: "#03141C", overflow: "hidden" }}>
      {/* LAYER 1 — drifting back glow (moving background, low + soft) */}
      <GlowBlob x={180} y={120} w={520} h={400} hue={CYAN} p={p} dx={60} dy={40} alpha={0.26} />
      <GlowBlob x={660} y={300} w={520} h={400} hue={CYAN} p={p} dx={-60} dy={-40} alpha={0.20} />

      {/* LAYER 2 — 5 expanding rings from each diagonal source */}
      <Rings cx={420} cy={230} count={5} maxR={560} minR={30} hue={CYAN} p={p} offset={0} underlay={24} />
      <Rings cx={860} cy={490} count={5} maxR={560} minR={30} hue={CYAN} p={p} offset={0.5} underlay={24} />

      {/* LAYER 3 — twinkling sparkle dust */}
      <Sparks sparks={SPARKS} p={p} hue={CYAN} />

      {/* LAYER 4 — HERO: the two pulsing source cores */}
      <Core cx={420} cy={230} hue={CYAN} p={p} cycles={5} size={48} phase={0} />
      <Core cx={860} cy={490} hue={CYAN} p={p} cycles={5} size={48} phase={Math.PI} />
    </AbsoluteFill>
  );
};
