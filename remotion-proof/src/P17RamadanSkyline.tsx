import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import {
  Crescent,
  EightStar,
  MosqueSilhouette,
  Sparkle,
  TwinkleDots,
  buildTwStars,
} from "./RamadanShared";

/**
 * P17 — Ramadan Flat: mosque skyline + big slim crescent + twinkling stars.
 * Hero: ONE big slim gold crescent (upper right) over a dark-blue night sky;
 * a gold-rimmed mosque skyline (domes + minarets, glowing windows) grounds
 * the bottom. 40%+ empty sky. Palette: rich GOLD + deep TEAL on dark blue.
 * Reference: Adobe Stock #1913050095 (gold + teal, dark elegant night).
 * Differs from 03-RamadanFlat v2 (pointed-arch hero): no arch here.
 *
 * Loop: every value a pure function of p = frame / 600, whole cycles.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const STARS = buildTwStars(17171, [
  [980, 90], [1090, 130], [1180, 80], [1030, 210], [1150, 250],
  [960, 320], [1220, 170], [1080, 330], [340, 420], [140, 330],
  [520, 90], [700, 70], [1240, 420], [60, 480], [900, 60], [420, 180],
], 22);

export const P17RamadanSkyline: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  const crescentGlow = 0.92 + 0.08 * Math.cos(2 * Math.PI * 2 * p);
  const winOp = 0.75 + 0.25 * Math.sin(2 * Math.PI * p + 0.8);
  // Faint glow behind the crescent drifts in a whole-cycle circle.
  const haloX = Math.cos(2 * Math.PI * p) * 36;
  const haloY = Math.sin(2 * Math.PI * p) * 22;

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
          left: 780 + haloX,
          top: 40 + haloY,
          width: 480,
          height: 480,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(255,194,26,0.12) 0%, rgba(255,194,26,0.04) 50%, rgba(0,0,0,0) 70%)",
          filter: "blur(50px)",
        }}
      />

      {/* LAYER 1 — twinkling stars across the sky */}
      <TwinkleDots stars={STARS} p={p} />

      {/* LAYER 2 — HERO: big slim crescent, upper right */}
      <div style={{ position: "absolute", left: 830, top: 110, opacity: crescentGlow }}>
        <Crescent size={280} glow={crescentGlow} />
      </div>

      {/* LAYER 3 — gold 8-point stars near the crescent */}
      <div style={{ position: "absolute", left: 760, top: 120 }}>
        <EightStar size={44} glow={0.95} />
      </div>
      <div style={{ position: "absolute", left: 1120, top: 380 }}>
        <EightStar size={34} glow={0.9} />
      </div>
      <div style={{ position: "absolute", left: 700, top: 330 }}>
        <Sparkle size={26} glow={0.9} />
      </div>
      <div style={{ position: "absolute", left: 1180, top: 130 }}>
        <Sparkle size={20} glow={0.8} />
      </div>

      {/* LAYER 4 — mosque skyline silhouette, grounded at the bottom */}
      <MosqueSilhouette variant="wide" winOp={winOp} />
    </AbsoluteFill>
  );
};
