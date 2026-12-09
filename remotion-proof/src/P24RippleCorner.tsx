import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { Core, GlowBlob, Rings, Sparks, buildSparks } from "./RippleShared";

/**
 * P24 — Ripple Rings: rings from a CORNER, BLUE.
 * Hero: a glowing quarter-core anchored in the top-left corner; 7 crisp
 * blue quarter-rings sweep out across the whole frame and fade to nothing
 * long before the far edge (never hard-clip). The corner source makes the
 * composition read completely differently from centre sources.
 * Palette: deep rich BLUE on near-black. 1 hue.
 * Reference: Adobe Stock #2098521682 (glowing rings on black),
 * #1611119440 (blue concentric circles, ripple dynamics).
 * Differs from RippleRings (centre sources): single corner source.
 *
 * Loop: every value a pure function of p = frame / 600, whole cycles.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const BLUE = "0,168,255";
const SPARKS = buildSparks(24242, 14);

export const P24RippleCorner: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  return (
    <AbsoluteFill style={{ backgroundColor: "#020F1E", overflow: "hidden" }}>
      {/* LAYER 1 — drifting back glow near the corner (moving background) */}
      <GlowBlob x={-80} y={-60} w={560} h={420} hue={BLUE} p={p} dx={60} dy={40} alpha={0.28} />
      <GlowBlob x={620} y={320} w={520} h={400} hue={BLUE} p={p} dx={-60} dy={-40} alpha={0.16} />

      {/* LAYER 2 — 7 expanding quarter-rings from the top-left corner */}
      <Rings cx={0} cy={0} count={7} maxR={1560} minR={40} hue={BLUE} p={p} offset={0} underlay={26} />

      {/* LAYER 3 — twinkling sparkle dust */}
      <Sparks sparks={SPARKS} p={p} hue={BLUE} />

      {/* LAYER 4 — HERO: the glowing corner core (quarter disc + halo) */}
      <Core cx={0} cy={0} hue={BLUE} p={p} cycles={7} size={64} phase={0} />
    </AbsoluteFill>
  );
};
