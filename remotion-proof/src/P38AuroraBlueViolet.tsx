import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { mulberry32, GRAIN, MASK_X } from "./Loop47";
/** P38 deep BLUE-VIOLET aurora drift. Ref: Adobe aurora waves purple/blue/cyan on dark — violet ribbons over deep indigo, cyan accents. */
const rand = mulberry32(3805);
const STARS = Array.from({ length: 70 }, () => ({ x: rand() * 1280, y: rand() * 420, r: 1 + rand() * 2.2, ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 2) }));
type Rib = { top: number; h: number; grad: string; op: number; sp: number; ph: number; dx: number };
const RIBS: Rib[] = [
  { top: 110, h: 220, grad: "linear-gradient(90deg, rgba(122,77,255,0) 0%, rgba(122,77,255,0.95) 30%, rgba(0,229,255,0.9) 58%, rgba(46,125,255,0.85) 82%, rgba(122,77,255,0) 100%)", op: 0.85, sp: 1, ph: 0.8, dx: 110 },
  { top: 270, h: 250, grad: "linear-gradient(90deg, rgba(46,125,255,0) 0%, rgba(46,125,255,0.9) 32%, rgba(150,90,255,0.95) 60%, rgba(0,180,255,0.8) 85%, rgba(46,125,255,0) 100%)", op: 0.8, sp: 2, ph: 2.4, dx: -120 },
  { top: 420, h: 160, grad: "linear-gradient(90deg, rgba(0,229,255,0) 0%, rgba(0,229,255,0.85) 40%, rgba(122,77,255,0.9) 65%, rgba(60,90,255,0.75) 85%, rgba(0,229,255,0) 100%)", op: 0.7, sp: 1, ph: 3.4, dx: 80 },
];
export const P38AuroraBlueViolet: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #05001f 0%, #220066 42%, #0a1a66 78%, #000a2e 100%)", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 200 + Math.cos(2 * Math.PI * p) * 65, top: 65 + Math.sin(2 * Math.PI * p) * 32, width: 890, height: 550, borderRadius: "50%", background: "radial-gradient(circle, rgba(122,77,255,0.42) 0%, rgba(46,125,255,0.16) 50%, rgba(0,0,0,0) 70%)", filter: "blur(55px)" }} />
      <div style={{ position: "absolute", left: 715 - Math.cos(2 * Math.PI * p) * 65, top: 335 - Math.sin(2 * Math.PI * p) * 32, width: 550, height: 370, borderRadius: "50%", background: "radial-gradient(circle, rgba(0,229,255,0.38) 0%, rgba(122,77,255,0.15) 55%, rgba(0,0,0,0) 70%)", filter: "blur(50px)" }} />
      {STARS.map((s, i) => (
        <div key={i} style={{ position: "absolute", left: s.x, top: s.y, width: s.r * 2, height: s.r * 2, borderRadius: "50%", background: "#E6E9FF", opacity: 0.35 + 0.55 * (0.5 + 0.5 * Math.sin(2 * Math.PI * s.k * p + s.ph)), boxShadow: "0 0 6px rgba(122,77,255,0.9)" }} />
      ))}
      {RIBS.map((r, i) => {
        const sway = Math.sin(2 * Math.PI * r.sp * p + r.ph) * 24;
        const dx = Math.sin(2 * Math.PI * r.sp * p + r.ph) * r.dx;
        const rot = Math.sin(2 * Math.PI * r.sp * p + r.ph) * 3;
        return (
          <div key={i}>
            <div style={{ position: "absolute", left: -220, top: r.top + sway, width: 1720, height: r.h, borderRadius: "50%", background: r.grad, filter: "blur(19px)", opacity: r.op, transform: `translateX(${dx}px) rotate(${rot}deg)`, maskImage: MASK_X, WebkitMaskImage: MASK_X }} />
            <div style={{ position: "absolute", left: -220, top: r.top + r.h / 2 - 4 + sway, width: 1720, height: 8, borderRadius: 4, background: r.grad, filter: "blur(3px)", opacity: 1, transform: `translateX(${dx}px) rotate(${rot}deg)`, maskImage: MASK_X, WebkitMaskImage: MASK_X }} />
          </div>
        );
      })}
      <div style={{ position: "absolute", left: 530 + Math.sin(2 * Math.PI * p) * 55, top: 295, width: 240, height: 120, borderRadius: "50%", background: "radial-gradient(ellipse, rgba(235,238,255,0.95) 0%, rgba(122,77,255,0.55) 40%, rgba(122,77,255,0) 70%)", filter: "blur(10px)", opacity: 0.85 + 0.15 * Math.sin(2 * Math.PI * 2 * p) }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.09, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
