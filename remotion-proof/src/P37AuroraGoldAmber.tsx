import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { mulberry32, GRAIN, MASK_X } from "./Loop47";
/** P37 GOLD-AMBER gradient waves. Ref: Adobe gold glitter / golden bokeh on black — warm gold waves over deep amber-brown, bright gold cores. */
const rand = mulberry32(3704);
const STARS = Array.from({ length: 60 }, () => ({ x: rand() * 1280, y: rand() * 420, r: 1 + rand() * 2.2, ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 2) }));
type Rib = { top: number; h: number; grad: string; op: number; sp: number; ph: number; dx: number };
const RIBS: Rib[] = [
  { top: 120, h: 210, grad: "linear-gradient(90deg, rgba(255,194,26,0) 0%, rgba(255,194,26,0.95) 30%, rgba(255,225,77,0.9) 58%, rgba(255,138,0,0.85) 82%, rgba(255,194,26,0) 100%)", op: 0.85, sp: 1, ph: 0.3, dx: 130 },
  { top: 270, h: 240, grad: "linear-gradient(90deg, rgba(255,138,0,0) 0%, rgba(255,138,0,0.9) 32%, rgba(255,194,26,0.95) 60%, rgba(255,180,40,0.8) 85%, rgba(255,138,0,0) 100%)", op: 0.8, sp: 2, ph: 1.8, dx: -110 },
  { top: 410, h: 170, grad: "linear-gradient(90deg, rgba(255,225,77,0) 0%, rgba(255,225,77,0.85) 40%, rgba(255,170,0,0.9) 65%, rgba(255,120,0,0.75) 85%, rgba(255,225,77,0) 100%)", op: 0.7, sp: 1, ph: 2.9, dx: 90 },
];
export const P37AuroraGoldAmber: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #1a0f00 0%, #5c3600 42%, #3d2200 78%, #140a00 100%)", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 190 + Math.cos(2 * Math.PI * p) * 70, top: 60 + Math.sin(2 * Math.PI * p) * 34, width: 900, height: 550, borderRadius: "50%", background: "radial-gradient(circle, rgba(255,194,26,0.42) 0%, rgba(255,138,0,0.16) 50%, rgba(0,0,0,0) 70%)", filter: "blur(55px)" }} />
      <div style={{ position: "absolute", left: 710 - Math.cos(2 * Math.PI * p) * 70, top: 330 - Math.sin(2 * Math.PI * p) * 34, width: 550, height: 370, borderRadius: "50%", background: "radial-gradient(circle, rgba(255,138,0,0.4) 0%, rgba(255,194,26,0.15) 55%, rgba(0,0,0,0) 70%)", filter: "blur(50px)" }} />
      {STARS.map((s, i) => (
        <div key={i} style={{ position: "absolute", left: s.x, top: s.y, width: s.r * 2, height: s.r * 2, borderRadius: "50%", background: "#FFF3D0", opacity: 0.35 + 0.55 * (0.5 + 0.5 * Math.sin(2 * Math.PI * s.k * p + s.ph)), boxShadow: "0 0 6px rgba(255,194,26,0.9)" }} />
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
      <div style={{ position: "absolute", left: 520 + Math.sin(2 * Math.PI * p) * 60, top: 300, width: 240, height: 120, borderRadius: "50%", background: "radial-gradient(ellipse, rgba(255,246,210,0.95) 0%, rgba(255,194,26,0.55) 40%, rgba(255,194,26,0) 70%)", filter: "blur(10px)", opacity: 0.85 + 0.15 * Math.sin(2 * Math.PI * 2 * p) }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.09, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
