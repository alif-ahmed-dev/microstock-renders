import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import {
  Chain,
  EightStar,
  Fanoos,
  Sparkle,
  TwinkleDots,
  buildTwStars,
} from "./RamadanShared";

/**
 * P18 — Ramadan Flat: row of hanging lanterns, NO arch.
 * Hero: a row of five small slim fanoos at varied heights, thin chains
 * fading in from the top edge, gentle whole-cycle swing, warm flicker.
 * The centre lantern is slightly larger = the hero; the rest frame it.
 * Palette: rich GOLD + deep TEAL on dark blue. 40%+ empty frame.
 * Reference: Adobe Stock #1913050095 (small slim lanterns, 2 hues only).
 * Differs from 03-RamadanFlat v2 (arch + left-side lanterns only).
 *
 * Loop: every value a pure function of p = frame / 600, whole cycles.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const STARS = buildTwStars(18181, [
  [980, 90], [1090, 130], [1180, 80], [1030, 210], [1150, 250],
  [960, 320], [1220, 170], [1080, 330], [340, 420], [140, 330],
  [520, 90], [700, 70], [1240, 420], [60, 480], [900, 60],
], 20);

type Lantern = { x: number; w: number; h: number; chain: number; k: number; phase: number };

const LANTERNS: Lantern[] = [
  { x: 150, w: 46, h: 89, chain: 60, k: 1, phase: 0 },
  { x: 360, w: 40, h: 78, chain: 160, k: 1, phase: 2.1 },
  { x: 640, w: 64, h: 124, chain: 96, k: 1, phase: 4.2 },
  { x: 920, w: 42, h: 82, chain: 170, k: 2, phase: 1.3 },
  { x: 1130, w: 48, h: 93, chain: 70, k: 2, phase: 3.4 },
];

export const P18RamadanLanternRow: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  const lanternGlow = 0.85 + 0.15 * Math.sin(2 * Math.PI * p + 1.2);
  // Faint glow pool on the floor under the hero lantern, breathing gently.
  const poolOp = 0.55 + 0.25 * Math.sin(2 * Math.PI * p + 1.2);

  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(180deg, #0D3636 0%, #082830 55%, #06222C 100%)",
        overflow: "hidden",
      }}
    >
      {/* LAYER 0 — soft floor glow pool under the hero lantern */}
      <div
        style={{
          position: "absolute",
          left: 440,
          top: 560,
          width: 400,
          height: 160,
          borderRadius: "50%",
          background:
            "radial-gradient(ellipse, rgba(255,194,26,0.14) 0%, rgba(255,194,26,0.04) 55%, rgba(0,0,0,0) 75%)",
          filter: "blur(24px)",
          opacity: poolOp,
        }}
      />

      {/* LAYER 1 — twinkling stars */}
      <TwinkleDots stars={STARS} p={p} />

      {/* LAYER 2 — gold 8-point stars between lanterns */}
      <div style={{ position: "absolute", left: 255, top: 300 }}>
        <EightStar size={34} glow={0.9} />
      </div>
      <div style={{ position: "absolute", left: 1010, top: 320 }}>
        <EightStar size={30} glow={0.85} />
      </div>
      <div style={{ position: "absolute", left: 760, top: 210 }}>
        <Sparkle size={22} glow={0.85} />
      </div>
      <div style={{ position: "absolute", left: 480, top: 420 }}>
        <Sparkle size={18} glow={0.8} />
      </div>

      {/* LAYER 3 — row of swinging fanoos lanterns */}
      {LANTERNS.map((L, i) => {
        const swing = Math.sin(2 * Math.PI * L.k * p + L.phase) * 3;
        return (
          <div
            key={`ln-${i}`}
            style={{
              position: "absolute",
              left: L.x - L.w / 2,
              top: 0,
              width: L.w,
              transformOrigin: "50% 0",
              transform: `rotate(${swing}deg)`,
            }}
          >
            <Chain h={L.chain} />
            <Fanoos w={L.w} h={L.h} glow={lanternGlow} />
          </div>
        );
      })}

      {/* LAYER 4 — thin gold floor line */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 652,
          width: 1280,
          height: 3,
          backgroundColor: "#FFD21A",
          opacity: 0.9,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 655,
          width: 1280,
          height: 14,
          backgroundColor: "rgba(255,210,26,0.08)",
        }}
      />
    </AbsoluteFill>
  );
};
