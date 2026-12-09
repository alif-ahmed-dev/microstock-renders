import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { mulberry32, GRAIN, edgeFade, MASK_X } from "./Loop47";
/** P41 LARGE soft bokeh + light streaks, gold. Ref: Adobe golden bokeh blurred circles on black — few huge soft discs, diagonal light streaks, one crisp hero. */
const rand = mulberry32(4103);
type B = { x: number; y: number; r: number; hue: string; ph: number; k: number };
const DOTS: B[] = Array.from({ length: 14 }, () => ({
  x: 80 + rand() * 1120, y: 60 + rand() * 600, r: 55 + rand() * 60,
  hue: rand() > 0.5 ? "#FFC21A" : "#FF8A00",
  ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 2),
}));
const SMALL = Array.from({ length: 18 }, () => ({
  x: rand() * 1280, y: rand() * 720, r: 6 + rand() * 14, ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 2),
}));
export const P41BokehLargeGold: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #120c00 0%, #332000 45%, #1c1000 78%, #0c0600 100%)", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 240, top: 100, width: 800, height: 520, borderRadius: "50%", background: "radial-gradient(circle, rgba(255,194,26,0.32) 0%, rgba(255,138,0,0.12) 55%, rgba(0,0,0,0) 70%)", filter: "blur(60px)" }} />
      {/* Diagonal light streaks, edge-faded */}
      {[0, 1, 2].map((i) => (
        <div key={i} style={{ position: "absolute", left: -200, top: 120 + i * 170 + Math.sin(2 * Math.PI * p + i * 2) * 18, width: 1680, height: 5, background: "linear-gradient(90deg, rgba(255,225,77,0) 0%, rgba(255,225,77,0.9) 45%, rgba(255,255,255,0.95) 50%, rgba(255,194,26,0.9) 55%, rgba(255,225,77,0) 100%)", transform: `rotate(${-14 + i * 4}deg)`, filter: "blur(2px)", opacity: 0.75, maskImage: MASK_X, WebkitMaskImage: MASK_X }} />
      ))}
      {DOTS.map((b, i) => {
        const x = b.x + Math.sin(2 * Math.PI * b.k * p + b.ph) * 36;
        const y = b.y + Math.cos(2 * Math.PI * b.k * p + b.ph) * 24;
        const pulse = 0.6 + 0.4 * (0.5 + 0.5 * Math.sin(2 * Math.PI * b.k * p + b.ph));
        return (
          <div key={i} style={{ position: "absolute", left: x - b.r, top: y - b.r, width: b.r * 2, height: b.r * 2, borderRadius: "50%", background: `radial-gradient(circle, #FFF6D8 0%, ${b.hue} 30%, ${b.hue}66 55%, rgba(0,0,0,0) 72%)`, boxShadow: `0 0 40px ${b.hue}88`, opacity: pulse * edgeFade(x, y) }} />
        );
      })}
      {SMALL.map((b, i) => (
        <div key={`s${i}`} style={{ position: "absolute", left: b.x, top: b.y, width: b.r * 2, height: b.r * 2, borderRadius: "50%", background: "radial-gradient(circle, #FFFFFF 0%, #FFC21A 45%, rgba(0,0,0,0) 75%)", opacity: (0.5 + 0.5 * (0.5 + 0.5 * Math.sin(2 * Math.PI * b.k * p + b.ph))) * edgeFade(b.x + b.r, b.y + b.r), boxShadow: "0 0 12px rgba(255,194,26,0.9)" }} />
      ))}
      <div style={{ position: "absolute", left: 640 - 70 + Math.sin(2 * Math.PI * p) * 26, top: 320 - 70, width: 140, height: 140, borderRadius: "50%", background: "radial-gradient(circle, #FFFFFF 0%, #FFE14D 26%, rgba(255,194,26,0.6) 55%, rgba(0,0,0,0) 72%)", boxShadow: "0 0 50px rgba(255,194,26,0.95)", border: "2px solid rgba(255,255,255,0.9)", opacity: 0.96 }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.07, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
