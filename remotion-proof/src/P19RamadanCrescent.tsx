import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import {
  Crescent,
  EightStar,
  Sparkle,
  TwinkleDots,
  buildTwStars,
} from "./RamadanShared";

/**
 * P19 — Ramadan Flat: big slim crescent + stars, MINIMAL.
 * Hero: ONE big slim gold crescent, dead centre, breathing glow.
 * Nothing else competes: a few small 8-point stars, sparse twinkle dots,
 * one thin gold horizon line. ~60% empty dark frame = maximum copy space.
 * Palette: rich GOLD + deep TEAL on dark blue. 2 hues only.
 * Reference: Adobe Stock #1913050095 (slim crescent, sparse 8-point stars).
 * Differs from 03-RamadanFlat v2 (arch + lanterns) and from P17 (skyline).
 *
 * Loop: every value a pure function of p = frame / 600, whole cycles.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const STARS = buildTwStars(19191, [
  [980, 90], [1090, 130], [1180, 80], [1030, 210], [1150, 250],
  [960, 320], [1220, 170], [1080, 330], [340, 420], [140, 330],
  [520, 90], [700, 70], [1240, 420], [60, 480], [900, 60],
], 16);

export const P19RamadanCrescent: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  const crescentGlow = 0.9 + 0.1 * Math.cos(2 * Math.PI * 2 * p);
  // Faint halo behind the crescent drifts in a whole-cycle circle.
  const haloX = Math.cos(2 * Math.PI * p) * 30;
  const haloY = Math.sin(2 * Math.PI * p) * 18;
  // Horizon glow breathes with the crescent.
  const horizonOp = 0.5 + 0.2 * Math.cos(2 * Math.PI * 2 * p);

  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(180deg, #0A2E3D 0%, #082830 55%, #06222C 100%)",
        overflow: "hidden",
      }}
    >
      {/* LAYER 0 — faint drifting halo behind the crescent */}
      <div
        style={{
          position: "absolute",
          left: 430 + haloX,
          top: 110 + haloY,
          width: 420,
          height: 420,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(255,194,26,0.10) 0%, rgba(255,194,26,0.03) 50%, rgba(0,0,0,0) 70%)",
          filter: "blur(50px)",
        }}
      />

      {/* LAYER 1 — sparse twinkling stars */}
      <TwinkleDots stars={STARS} p={p} />

      {/* LAYER 2 — HERO: big slim crescent, centre */}
      <div style={{ position: "absolute", left: 470, top: 150, opacity: crescentGlow }}>
        <Crescent size={340} glow={crescentGlow} />
      </div>

      {/* LAYER 3 — a few small gold 8-point stars */}
      <div style={{ position: "absolute", left: 900, top: 180 }}>
        <EightStar size={38} glow={0.95} />
      </div>
      <div style={{ position: "absolute", left: 330, top: 420 }}>
        <EightStar size={30} glow={0.9} />
      </div>
      <div style={{ position: "absolute", left: 960, top: 420 }}>
        <Sparkle size={24} glow={0.85} />
      </div>
      <div style={{ position: "absolute", left: 300, top: 170 }}>
        <Sparkle size={20} glow={0.8} />
      </div>

      {/* LAYER 4 — thin gold horizon line + soft glow under it */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 640,
          width: 1280,
          height: 2.5,
          backgroundColor: "#FFD21A",
          opacity: horizonOp,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 642,
          width: 1280,
          height: 78,
          background:
            "linear-gradient(180deg, rgba(255,210,26,0.10) 0%, rgba(255,210,26,0) 100%)",
          opacity: horizonOp,
        }}
      />
    </AbsoluteFill>
  );
};
