import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { Core, GlowBlob, Rings, buildSparks, Sparks } from "./RippleShared";

/**
 * P24 v2 — Ripple Rings: VERTICAL dual sources + reactive dot grid
 * (Dec 9, 2026, similar-content remake).
 * v1 was rings from the top-left corner — an exact composition match for
 * Adobe ID 2253243715 ("Sonar pulse rings expanding from one corner, teal
 * radar waves"). v2 changes the origin completely: TWO sources stacked
 * vertically (top-centre + bottom-centre), blue rings expanding and
 * crossing in the middle, over a reactive DOT GRID — every dot flashes
 * bright as a ring front passes over it. No corner origin anywhere.
 * Differs from 04 (left-right dual teal/cyan), p22 (single centre teal),
 * p23 (left-right dual): vertical stacking + dot-grid reaction.
 * Palette: deep rich BLUE on near-black. 1 hue.
 *
 * Loop: every value a pure function of p = frame / 600, whole cycles.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const BLUE = "0,150,255";
const SOURCES = [
  { cx: 640, cy: 180, offset: 0 },
  { cx: 640, cy: 540, offset: 0.5 },
];
const RING_COUNT = 6;
const MAX_R = 860;
const MIN_R = 30;
const SPARKS = buildSparks(24242, 10);

// Reactive dot grid: 16 x 9 dots, 80px pitch.
const DOTS: { x: number; y: number }[] = (() => {
  const out: { x: number; y: number }[] = [];
  for (let j = 0; j < 9; j++) {
    for (let i = 0; i < 16; i++) {
      out.push({ x: 40 + i * 80, y: 40 + j * 80 });
    }
  }
  return out;
})();

const ringRadius = (k: number, p: number, offset: number) => {
  const phase = (((p * RING_COUNT + k / RING_COUNT + offset) % 1) + 1) % 1;
  return MIN_R + phase * (MAX_R - MIN_R);
};

export const P24RippleDualVertical: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  return (
    <AbsoluteFill style={{ backgroundColor: "#020F1E", overflow: "hidden" }}>
      {/* LAYER 1 — drifting back glows near the two sources */}
      <GlowBlob x={380} y={40} w={560} h={400} hue={BLUE} p={p} dx={60} dy={40} alpha={0.26} />
      <GlowBlob x={420} y={380} w={520} h={380} hue={BLUE} p={p} dx={-60} dy={-40} alpha={0.18} />

      {/* LAYER 2 — reactive dot grid: dots flash as a ring front passes */}
      {DOTS.map((d, i) => {
        let flash = 0;
        for (const s of SOURCES) {
          const dist = Math.hypot(d.x - s.cx, d.y - s.cy);
          for (let k = 0; k < RING_COUNT; k++) {
            const r = ringRadius(k, p, s.offset);
            const dd = Math.abs(dist - r);
            flash += Math.exp(-(dd * dd) / (2 * 20 * 20));
          }
        }
        const tw = 0.12 + 0.1 * Math.abs(Math.sin(2 * Math.PI * p + i * 0.7));
        const op = Math.min(1, tw + Math.min(1, flash) * 0.9);
        const size = 2 + Math.min(1, flash) * 3.5;
        return (
          <div
            key={`dot-${i}`}
            style={{
              position: "absolute",
              left: d.x - size / 2,
              top: d.y - size / 2,
              width: size,
              height: size,
              borderRadius: "50%",
              backgroundColor: "#D8F2FF",
              opacity: op,
              boxShadow: `0 0 ${4 + Math.min(1, flash) * 10}px ${2 + Math.min(1, flash) * 4}px rgba(${BLUE},${(0.35 + Math.min(1, flash) * 0.55).toFixed(2)})`,
            }}
          />
        );
      })}

      {/* LAYER 3 — expanding rings from the two vertical sources */}
      {SOURCES.map((s) => (
        <Rings
          key={`rings-${s.cy}`}
          cx={s.cx}
          cy={s.cy}
          count={RING_COUNT}
          maxR={MAX_R}
          minR={MIN_R}
          hue={BLUE}
          p={p}
          offset={s.offset}
          underlay={22}
        />
      ))}

      {/* LAYER 4 — twinkling sparkle dust */}
      <Sparks sparks={SPARKS} p={p} hue={BLUE} />

      {/* LAYER 5 — HERO: two pulsing cores, top-centre + bottom-centre */}
      {SOURCES.map((s, i) => (
        <Core key={`core-${i}`} cx={s.cx} cy={s.cy} hue={BLUE} p={p} cycles={6} size={56} phase={i * Math.PI} />
      ))}
    </AbsoluteFill>
  );
};
