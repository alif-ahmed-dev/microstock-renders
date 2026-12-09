import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { mulberry32, GRAIN } from "./Loop47";
/** P42 bokeh rain falling, cyan. Ref: Adobe gold glitter dust falling / bokeh rain — small bright discs falling with wrap, fading in at top and dissolving at bottom, deep cyan base. */
const rand = mulberry32(4204);
type B = { x: number; y0: number; r: number; hue: string; ph: number; k: number; sway: number };
const DOTS: B[] = Array.from({ length: 42 }, (_, i) => ({
  x: 20 + rand() * 1240, y0: rand(), r: 8 + rand() * 30,
  hue: rand() > 0.4 ? "#00D5FF" : "#00FFB3",
  ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 2), sway: 18 + rand() * 30,
}));
export const P42BokehRainCyan: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #00141f 0%, #003a52 45%, #002033 78%, #000e18 100%)", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 220 + Math.cos(2 * Math.PI * p) * 55, top: 110, width: 840, height: 500, borderRadius: "50%", background: "radial-gradient(circle, rgba(0,213,255,0.34) 0%, rgba(0,255,179,0.12) 55%, rgba(0,0,0,0) 70%)", filter: "blur(55px)" }} />
      {DOTS.map((b, i) => {
        const travel = 840;
        const y = ((b.y0 + p * b.k) % 1) * travel - 60;
        const x = b.x + Math.sin(2 * Math.PI * b.k * p + b.ph) * b.sway;
        // Fade in over top 120px, dissolve over bottom 160px — never hard-clip.
        const topFade = Math.min(1, Math.max(0, (y - 0) / 120));
        const botFade = Math.min(1, Math.max(0, (740 - y) / 160));
        const edgeX = Math.min(1, Math.min(x, 1280 - x) / 100 + 0.15);
        const pulse = 0.6 + 0.4 * (0.5 + 0.5 * Math.sin(2 * Math.PI * b.k * p + b.ph));
        const op = pulse * topFade * botFade * edgeX;
        return (
          <div key={i} style={{ position: "absolute", left: x - b.r, top: y - b.r, width: b.r * 2, height: b.r * 2, borderRadius: "50%", background: `radial-gradient(circle, #FFFFFF 0%, ${b.hue} 32%, ${b.hue}55 58%, rgba(0,0,0,0) 72%)`, boxShadow: `0 0 20px ${b.hue}99`, opacity: op }} />
        );
      })}
      <div style={{ position: "absolute", left: 640 - 56 + Math.sin(2 * Math.PI * p) * 24, top: 330 - 56, width: 112, height: 112, borderRadius: "50%", background: "radial-gradient(circle, #FFFFFF 0%, #00D5FF 28%, rgba(0,213,255,0.6) 55%, rgba(0,0,0,0) 72%)", boxShadow: "0 0 44px rgba(0,213,255,0.9)", border: "2px solid rgba(255,255,255,0.9)", opacity: 0.95 }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.07, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
