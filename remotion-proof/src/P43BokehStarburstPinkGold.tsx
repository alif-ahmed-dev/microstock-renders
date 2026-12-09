import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { mulberry32, GRAIN, edgeFade } from "./Loop47";
/** P43 bokeh + starburst, pink-gold. Ref: Adobe swirling bokeh + starburst seamless loop, pink & gold — hero starburst centre, pink/gold bokeh swirling around it. */
const rand = mulberry32(4305);
type B = { x: number; y: number; r: number; hue: string; ph: number; k: number };
const DOTS: B[] = Array.from({ length: 30 }, () => ({
  x: 40 + rand() * 1200, y: 40 + rand() * 640, r: 12 + rand() * 40,
  hue: rand() > 0.5 ? "#FF4D9D" : "#FFC21A",
  ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 2),
}));
const RAYS = Array.from({ length: 12 }, (_, i) => i * 30);
export const P43BokehStarburstPinkGold: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const rot = p * 360; // 1 whole turn per loop
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #1f0016 0%, #4d0033 45%, #2b0a1e 78%, #12000c 100%)", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 220 + Math.cos(2 * Math.PI * p) * 55, top: 110, width: 840, height: 500, borderRadius: "50%", background: "radial-gradient(circle, rgba(255,77,157,0.34) 0%, rgba(255,194,26,0.13) 55%, rgba(0,0,0,0) 70%)", filter: "blur(55px)" }} />
      {DOTS.map((b, i) => {
        // Slow swirl around centre (640,360): rotate position by whole-cycle angle.
        const ang = Math.sin(2 * Math.PI * b.k * p + b.ph) * 0.22;
        const cx = 640; const cy = 360;
        const dx = b.x - cx; const dy = b.y - cy;
        const x = cx + dx * Math.cos(ang) - dy * Math.sin(ang);
        const y = cy + dx * Math.sin(ang) + dy * Math.cos(ang);
        const pulse = 0.55 + 0.45 * (0.5 + 0.5 * Math.sin(2 * Math.PI * b.k * p + b.ph));
        return (
          <div key={i} style={{ position: "absolute", left: x - b.r, top: y - b.r, width: b.r * 2, height: b.r * 2, borderRadius: "50%", background: `radial-gradient(circle, #FFFFFF 0%, ${b.hue} 32%, ${b.hue}55 58%, rgba(0,0,0,0) 72%)`, boxShadow: `0 0 22px ${b.hue}99`, opacity: pulse * edgeFade(x, y) }} />
        );
      })}
      {/* Hero starburst, centre — 12 rays, 1 whole turn per loop */}
      <div style={{ position: "absolute", left: 640, top: 360, transform: `rotate(${rot}deg)` }}>
        {RAYS.map((a) => (
          <div key={a} style={{ position: "absolute", left: -3, top: -190, width: 6, height: 380, background: "linear-gradient(180deg, rgba(255,255,255,0) 0%, rgba(255,225,77,0.9) 42%, rgba(255,255,255,1) 50%, rgba(255,77,157,0.9) 58%, rgba(255,255,255,0) 100%)", transform: `rotate(${a}deg)`, transformOrigin: "3px 190px", filter: "blur(1px)", opacity: 0.8 }} />
        ))}
      </div>
      <div style={{ position: "absolute", left: 640 - 52, top: 360 - 52, width: 104, height: 104, borderRadius: "50%", background: "radial-gradient(circle, #FFFFFF 0%, #FFE14D 25%, rgba(255,77,157,0.65) 55%, rgba(0,0,0,0) 72%)", boxShadow: "0 0 50px rgba(255,77,157,0.95), 0 0 90px rgba(255,194,26,0.6)", border: "2px solid rgba(255,255,255,0.95)", opacity: 0.97 }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.07, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
