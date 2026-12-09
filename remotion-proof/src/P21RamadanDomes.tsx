import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import {
  Chain,
  Crescent,
  EightStar,
  Fanoos,
  MosqueSilhouette,
  Sparkle,
  TwinkleDots,
  buildTwStars,
} from "./RamadanShared";

/**
 * P21 — Ramadan Flat: crescent + mosque domes + lantern glow.
 * Hero: slim gold crescent top-centre over a big centred dome cluster
 * (central onion dome + two side domes + minarets, gold rim, glowing
 * windows), flanked by two small hanging fanoos with warm glow.
 * Palette: rich GOLD + deep TEAL on dark blue. 2 hues only.
 * Reference: Adobe Stock #1913050095 (crescent + domes + lanterns).
 * Differs from 03-RamadanFlat v2 (arch hero) and P17 (wide low skyline).
 *
 * Loop: every value a pure function of p = frame / 600, whole cycles.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const STARS = buildTwStars(21211, [
  [980, 90], [1090, 130], [1180, 80], [1030, 210], [1150, 250],
  [960, 320], [1220, 170], [1080, 330], [340, 420], [140, 330],
  [520, 90], [700, 70], [1240, 420], [60, 480], [900, 60],
], 20);

const SIDE_LANTERNS = [
  { x: 170, w: 48, h: 93, chain: 120, k: 1, phase: 0.8 },
  { x: 1110, w: 48, h: 93, chain: 150, k: 1, phase: 2.9 },
];

export const P21RamadanDomes: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  const crescentGlow = 0.92 + 0.08 * Math.cos(2 * Math.PI * 2 * p);
  const lanternGlow = 0.85 + 0.15 * Math.sin(2 * Math.PI * p + 1.2);
  const winOp = 0.75 + 0.25 * Math.sin(2 * Math.PI * p + 0.8);
  // Faint glow behind the crescent drifts in a whole-cycle circle.
  const haloX = Math.cos(2 * Math.PI * p) * 28;
  const haloY = Math.sin(2 * Math.PI * p) * 16;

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
          left: 490 + haloX,
          top: 10 + haloY,
          width: 300,
          height: 300,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(255,194,26,0.12) 0%, rgba(255,194,26,0.04) 50%, rgba(0,0,0,0) 70%)",
          filter: "blur(44px)",
        }}
      />

      {/* LAYER 1 — twinkling stars */}
      <TwinkleDots stars={STARS} p={p} />

      {/* LAYER 2 — HERO: slim crescent, top centre */}
      <div style={{ position: "absolute", left: 565, top: 60, opacity: crescentGlow }}>
        <Crescent size={150} glow={crescentGlow} />
      </div>

      {/* LAYER 3 — gold 8-point stars */}
      <div style={{ position: "absolute", left: 760, top: 150 }}>
        <EightStar size={36} glow={0.95} />
      </div>
      <div style={{ position: "absolute", left: 470, top: 180 }}>
        <EightStar size={30} glow={0.9} />
      </div>
      <div style={{ position: "absolute", left: 850, top: 300 }}>
        <Sparkle size={22} glow={0.85} />
      </div>

      {/* LAYER 4 — side hanging lanterns */}
      {SIDE_LANTERNS.map((L, i) => {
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

      {/* LAYER 5 — centred dome cluster, grounded at the bottom */}
      <MosqueSilhouette variant="cluster" winOp={winOp} />
    </AbsoluteFill>
  );
};
