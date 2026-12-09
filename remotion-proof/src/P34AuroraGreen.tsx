import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { mulberry32, GRAIN, MASK_X } from "./Loop47";
/**
 * P34 GREEN aurora curtains. Ref: Adobe top sellers — dark night sky,
 * luminous green ribbons sweeping across, stars, deep teal base.
 * Palette: emerald + lime + teal on deep green-navy. Loop: p=frame/600,
 * whole cycles only. Grain: fixed static SVG dither.
 */
const rand = mulberry32(3401);
const STARS = Array.from({ length: 70 }, () => ({
  x: rand() * 1280, y: rand() * 400, r: 1 + rand() * 2.2,
  ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 2),
}));
type Rib = { top: number; h: number; grad: string; op: number; sp: number; ph: number; dx: number };
const RIBS: Rib[] = [
  { top: 120, h: 200, grad: "linear-gradient(90deg, rgba(0,255,136,0) 0%, rgba(0,255,136,0.95) 30%, rgba(170,255,0,0.9) 55%, rgba(0,229,192,0.85) 80%, rgba(0,255,136,0) 100%)", op: 0.85, sp: 1, ph: 0, dx: 130 },
  { top: 260, h: 240, grad: "linear-gradient(90deg, rgba(0,229,192,0) 0%, rgba(0,229,192,0.9) 35%, rgba(0,255,170,0.95) 60%, rgba(0,180,120,0.8) 85%, rgba(0,229,192,0) 100%)", op: 0.8, sp: 2, ph: 1.4, dx: -110 },
  { top: 400, h: 170, grad: "linear-gradient(90deg, rgba(0,255,120,0) 0%, rgba(0,255,120,0.85) 40%, rgba(120,255,190,0.9) 65%, rgba(0,200,150,0.75) 85%, rgba(0,255,120,0) 100%)", op: 0.7, sp: 1, ph: 2.6, dx: 90 },
];
export const P34AuroraGreen: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #01140a 0%, #034d24 42%, #012a3a 78%, #001a12 100%)", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 180 + Math.cos(2 * Math.PI * p) * 70, top: 60 + Math.sin(2 * Math.PI * p) * 36, width: 900, height: 560, borderRadius: "50%", background: "radial-gradient(circle, rgba(0,255,150,0.42) 0%, rgba(0,180,120,0.16) 50%, rgba(0,0,0,0) 70%)", filter: "blur(55px)" }} />
      <div style={{ position: "absolute", left: 700 - Math.cos(2 * Math.PI * p) * 70, top: 330 - Math.sin(2 * Math.PI * p) * 36, width: 560, height: 380, borderRadius: "50%", background: "radial-gradient(circle, rgba(0,229,192,0.4) 0%, rgba(0,255,136,0.14) 55%, rgba(0,0,0,0) 70%)", filter: "blur(50px)" }} />
      {STARS.map((s, i) => (
        <div key={i} style={{ position: "absolute", left: s.x, top: s.y, width: s.r * 2, height: s.r * 2, borderRadius: "50%", background: "#D8FFE9", opacity: 0.35 + 0.55 * (0.5 + 0.5 * Math.sin(2 * Math.PI * s.k * p + s.ph)), boxShadow: "0 0 6px rgba(0,255,150,0.9)" }} />
      ))}
      {RIBS.map((r, i) => {
        const sway = Math.sin(2 * Math.PI * r.sp * p + r.ph) * 26;
        const dx = Math.sin(2 * Math.PI * r.sp * p + r.ph) * r.dx;
        const rot = Math.sin(2 * Math.PI * r.sp * p + r.ph) * 3;
        return (
          <div key={i}>
            <div style={{ position: "absolute", left: -220, top: r.top + sway, width: 1720, height: r.h, borderRadius: "50%", background: r.grad, filter: "blur(18px)", opacity: r.op, transform: `translateX(${dx}px) rotate(${rot}deg)`, maskImage: MASK_X, WebkitMaskImage: MASK_X }} />
            <div style={{ position: "absolute", left: -220, top: r.top + r.h / 2 - 4 + sway, width: 1720, height: 8, borderRadius: 4, background: r.grad, filter: "blur(3px)", opacity: 1, transform: `translateX(${dx}px) rotate(${rot}deg)`, maskImage: MASK_X, WebkitMaskImage: MASK_X }} />
          </div>
        );
      })}
      {/* Hero core glow, centre */}
      <div style={{ position: "absolute", left: 520 + Math.sin(2 * Math.PI * p) * 60, top: 300, width: 240, height: 120, borderRadius: "50%", background: "radial-gradient(ellipse, rgba(220,255,230,0.95) 0%, rgba(0,255,150,0.55) 40%, rgba(0,255,150,0) 70%)", filter: "blur(10px)", opacity: 0.85 + 0.15 * Math.sin(2 * Math.PI * 2 * p) }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.09, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
