import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import {
  Chain,
  Fanoos,
  Sparkle,
  TwinkleDots,
  buildTwStars,
  mulberry32,
} from "./RamadanShared";

/**
 * P20 — Ramadan Flat: lantern CLOSE-UP swinging + bokeh stars.
 * Hero: ONE large fanoos, centre, close-up — domed cap, arched glass
 * panels, finial all readable; gentle whole-cycle swing, warm flicker.
 * Background: sparse soft bokeh dots (distinct small circles, never a
 * foggy wash) drifting slowly + sharp tiny twinkle stars.
 * Palette: rich GOLD + deep TEAL on dark blue. 2 hues only.
 * Reference: Adobe Stock #1913050095 (slim fanoos, warm window glow).
 * Differs from 03-RamadanFlat v2 (small side lanterns) and P18 (row).
 *
 * Loop: every value a pure function of p = frame / 600, whole cycles.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const STARS = buildTwStars(20201, [
  [980, 90], [1090, 130], [1180, 80], [1030, 210], [1150, 250],
  [960, 320], [1220, 170], [1080, 330], [340, 420], [140, 330],
  [520, 90], [700, 70], [1240, 420], [60, 480], [900, 60],
], 18);

type Bokeh = { x: number; y: number; r: number; k: number; phase: number; gold: boolean };

const buildBokeh = (): Bokeh[] => {
  const rand = mulberry32(20202);
  const out: Bokeh[] = [];
  for (let i = 0; i < 12; i++) {
    out.push({
      x: 80 + rand() * 1120,
      y: 70 + rand() * 560,
      r: 9 + rand() * 20,
      k: 1 + Math.floor(rand() * 2),
      phase: rand() * Math.PI * 2,
      gold: rand() > 0.4,
    });
  }
  return out;
};

const BOKEH = buildBokeh();

export const P20RamadanLanternCloseup: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  const lanternGlow = 0.88 + 0.12 * Math.sin(2 * Math.PI * p + 1.2);
  const swing = Math.sin(2 * Math.PI * p + 0.6) * 2.5;
  // Warm glow behind the hero lantern breathes with its flicker.
  const haloOp = 0.75 + 0.25 * Math.sin(2 * Math.PI * p + 1.2);

  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(180deg, #0B3238 0%, #082830 55%, #06222C 100%)",
        overflow: "hidden",
      }}
    >
      {/* LAYER 0 — warm halo behind the hero lantern (tight, motivated) */}
      <div
        style={{
          position: "absolute",
          left: 480,
          top: 170,
          width: 320,
          height: 380,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(255,194,26,0.20) 0%, rgba(255,194,26,0.06) 55%, rgba(0,0,0,0) 75%)",
          filter: "blur(28px)",
          opacity: haloOp,
        }}
      />

      {/* LAYER 1 — soft bokeh dots drifting in whole-cycle circles */}
      {BOKEH.map((b, i) => {
        const bx = Math.cos(2 * Math.PI * b.k * p + b.phase) * 26;
        const by = Math.sin(2 * Math.PI * b.k * p + b.phase) * 18;
        const bop = 0.22 + 0.18 * Math.abs(Math.sin(2 * Math.PI * b.k * p + b.phase));
        return (
          <div
            key={`bk-${i}`}
            style={{
              position: "absolute",
              left: b.x + bx - b.r,
              top: b.y + by - b.r,
              width: b.r * 2,
              height: b.r * 2,
              borderRadius: "50%",
              background: b.gold
                ? "radial-gradient(circle, rgba(255,210,26,0.85) 0%, rgba(255,210,26,0.25) 60%, rgba(255,210,26,0) 100%)"
                : "radial-gradient(circle, rgba(0,229,192,0.7) 0%, rgba(0,229,192,0.2) 60%, rgba(0,229,192,0) 100%)",
              filter: "blur(5px)",
              opacity: bop,
            }}
          />
        );
      })}

      {/* LAYER 2 — sharp tiny twinkle stars */}
      <TwinkleDots stars={STARS} p={p} />

      {/* LAYER 3 — small gold sparkles flanking the hero */}
      <div style={{ position: "absolute", left: 400, top: 260 }}>
        <Sparkle size={26} glow={0.9} />
      </div>
      <div style={{ position: "absolute", left: 850, top: 300 }}>
        <Sparkle size={22} glow={0.85} />
      </div>

      {/* LAYER 4 — HERO: one large swinging fanoos, centre */}
      <div
        style={{
          position: "absolute",
          left: 640 - 75,
          top: 0,
          width: 150,
          transformOrigin: "50% 0",
          transform: `rotate(${swing}deg)`,
        }}
      >
        <Chain h={96} />
        <Fanoos w={150} h={290} glow={lanternGlow} />
      </div>

      {/* LAYER 5 — soft glow pool on the floor under the lantern */}
      <div
        style={{
          position: "absolute",
          left: 460,
          top: 560,
          width: 360,
          height: 150,
          borderRadius: "50%",
          background:
            "radial-gradient(ellipse, rgba(255,194,26,0.16) 0%, rgba(255,194,26,0.04) 55%, rgba(0,0,0,0) 75%)",
          filter: "blur(22px)",
          opacity: haloOp,
        }}
      />
    </AbsoluteFill>
  );
};
