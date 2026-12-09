import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { mulberry32, GRAIN, edgeFade } from "./Loop47";
/** P39 GOLD bokeh waves. Ref: Adobe golden bokeh on black — blurred gold dots in flowing wave rows, bright white-gold cores, deep amber base. */
const rand = mulberry32(3901);
type B = { x: number; row: number; r: number; hue: string; core: string; ph: number; k: number; hero: boolean };
const HUES = ["#FFC21A", "#FF8A00", "#FFE14D", "#FFB700"];
const DOTS: B[] = Array.from({ length: 38 }, (_, i) => ({
  x: 40 + rand() * 1200, row: Math.floor(rand() * 4), r: 14 + rand() * 42,
  hue: HUES[Math.floor(rand() * HUES.length)], core: "#FFF6D8",
  ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 2), hero: i === 10 || i === 24,
}));
const ROWY = [130, 270, 420, 560];
export const P39BokehGoldWaves: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #140d00 0%, #3a2400 45%, #241500 75%, #0d0700 100%)", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 220 + Math.cos(2 * Math.PI * p) * 60, top: 120, width: 840, height: 480, borderRadius: "50%", background: "radial-gradient(circle, rgba(255,194,26,0.35) 0%, rgba(255,138,0,0.12) 55%, rgba(0,0,0,0) 70%)", filter: "blur(55px)" }} />
      {DOTS.map((b, i) => {
        const wave = Math.sin((b.x / 1280) * Math.PI * 4 + 2 * Math.PI * b.k * p + b.ph) * 34;
        const y = ROWY[b.row] + wave;
        const x = b.x + Math.sin(2 * Math.PI * p + b.ph) * 26;
        const pulse = 0.6 + 0.4 * (0.5 + 0.5 * Math.sin(2 * Math.PI * b.k * p + b.ph));
        const op = pulse * edgeFade(x, y);
        const s = 1 + 0.12 * Math.sin(2 * Math.PI * b.k * p + b.ph);
        return (
          <div key={i} style={{ position: "absolute", left: x - b.r, top: y - b.r, width: b.r * 2, height: b.r * 2, borderRadius: "50%", background: `radial-gradient(circle, ${b.core} 0%, ${b.hue} 30%, ${b.hue}55 58%, rgba(0,0,0,0) 72%)`, boxShadow: `0 0 ${b.hero ? 34 : 20}px ${b.hue}99`, opacity: op, transform: `scale(${s})`, border: b.hero ? "2px solid rgba(255,246,216,0.85)" : "none" }} />
        );
      })}
      {/* Hero large crisp bokeh, centre */}
      <div style={{ position: "absolute", left: 640 - 62 + Math.sin(2 * Math.PI * p) * 30, top: 330 - 62, width: 124, height: 124, borderRadius: "50%", background: "radial-gradient(circle, #FFFFFF 0%, #FFE14D 26%, rgba(255,194,26,0.6) 55%, rgba(0,0,0,0) 72%)", boxShadow: "0 0 44px rgba(255,194,26,0.9)", border: "2px solid rgba(255,255,255,0.9)", opacity: 0.95 }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.07, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
