import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { mulberry32, GRAIN, edgeFade } from "./Loop47";
/** P40 multicolour bokeh drift — max 3 hues: teal + purple + white. Ref: Adobe festive multicolour bokeh on dark blue — varied sizes, gentle drift, copy space centre. */
const rand = mulberry32(4002);
type B = { x: number; y: number; r: number; hue: string; ph: number; k: number; hero: boolean };
const HUES = ["#00E5C8", "#A64DFF", "#FFFFFF", "#00E5C8", "#A64DFF"];
const DOTS: B[] = Array.from({ length: 34 }, (_, i) => ({
  x: 40 + rand() * 1200, y: 40 + rand() * 640, r: 12 + rand() * 46,
  hue: HUES[Math.floor(rand() * HUES.length)],
  ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 2), hero: i === 7 || i === 20,
}));
export const P40BokehMulticolour: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #0a0024 0%, #1e0050 45%, #002a3a 78%, #05001a 100%)", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 200 + Math.cos(2 * Math.PI * p) * 60, top: 100, width: 860, height: 500, borderRadius: "50%", background: "radial-gradient(circle, rgba(166,77,255,0.35) 0%, rgba(0,229,200,0.14) 55%, rgba(0,0,0,0) 70%)", filter: "blur(55px)" }} />
      {DOTS.map((b, i) => {
        const x = b.x + Math.sin(2 * Math.PI * b.k * p + b.ph) * 44;
        const y = b.y + Math.cos(2 * Math.PI * b.k * p + b.ph) * 30;
        const pulse = 0.55 + 0.45 * (0.5 + 0.5 * Math.sin(2 * Math.PI * b.k * p + b.ph));
        const op = pulse * edgeFade(x, y);
        const s = 1 + 0.14 * Math.sin(2 * Math.PI * b.k * p + b.ph);
        return (
          <div key={i} style={{ position: "absolute", left: x - b.r, top: y - b.r, width: b.r * 2, height: b.r * 2, borderRadius: "50%", background: `radial-gradient(circle, #FFFFFF 0%, ${b.hue} 32%, ${b.hue}55 58%, rgba(0,0,0,0) 72%)`, boxShadow: `0 0 ${b.hero ? 34 : 20}px ${b.hue}99`, opacity: op, transform: `scale(${s})`, border: b.hero ? "2px solid rgba(255,255,255,0.85)" : "none" }} />
        );
      })}
      <div style={{ position: "absolute", left: 640 - 58 + Math.sin(2 * Math.PI * p) * 28, top: 320 - 58, width: 116, height: 116, borderRadius: "50%", background: "radial-gradient(circle, #FFFFFF 0%, #00E5C8 28%, rgba(0,229,200,0.6) 55%, rgba(0,0,0,0) 72%)", boxShadow: "0 0 44px rgba(0,229,200,0.9)", border: "2px solid rgba(255,255,255,0.9)", opacity: 0.95 }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.07, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
