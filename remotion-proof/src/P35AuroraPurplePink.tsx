import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { mulberry32, GRAIN, MASK_X } from "./Loop47";
/** P35 PURPLE-PINK gradient slow drift. Ref: Adobe lime-green/amethyst & purple-pink fluid gradients — slow morphing, rich violet/magenta, deep purple base. */
const rand = mulberry32(3502);
const STARS = Array.from({ length: 60 }, () => ({ x: rand() * 1280, y: rand() * 420, r: 1 + rand() * 2, ph: rand() * Math.PI * 2, k: 1 + Math.floor(rand() * 2) }));
type Rib = { top: number; h: number; grad: string; op: number; sp: number; ph: number; dx: number };
const RIBS: Rib[] = [
  { top: 110, h: 220, grad: "linear-gradient(90deg, rgba(255,46,166,0) 0%, rgba(255,46,166,0.95) 30%, rgba(214,120,255,0.9) 58%, rgba(166,77,255,0.85) 82%, rgba(255,46,166,0) 100%)", op: 0.85, sp: 1, ph: 0.5, dx: 100 },
  { top: 270, h: 250, grad: "linear-gradient(90deg, rgba(166,77,255,0) 0%, rgba(166,77,255,0.9) 32%, rgba(255,122,217,0.95) 60%, rgba(200,60,255,0.8) 85%, rgba(166,77,255,0) 100%)", op: 0.8, sp: 1, ph: 2.1, dx: -120 },
  { top: 420, h: 160, grad: "linear-gradient(90deg, rgba(255,122,217,0) 0%, rgba(255,122,217,0.85) 40%, rgba(255,80,180,0.9) 65%, rgba(140,60,255,0.75) 85%, rgba(255,122,217,0) 100%)", op: 0.7, sp: 2, ph: 3.6, dx: 80 },
];
export const P35AuroraPurplePink: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #16002b 0%, #4d0066 40%, #2b0047 75%, #12001f 100%)", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 200 + Math.cos(2 * Math.PI * p) * 60, top: 70 + Math.sin(2 * Math.PI * p) * 30, width: 880, height: 540, borderRadius: "50%", background: "radial-gradient(circle, rgba(255,46,166,0.4) 0%, rgba(166,77,255,0.18) 50%, rgba(0,0,0,0) 70%)", filter: "blur(55px)" }} />
      <div style={{ position: "absolute", left: 720 - Math.cos(2 * Math.PI * p) * 60, top: 340 - Math.sin(2 * Math.PI * p) * 30, width: 540, height: 360, borderRadius: "50%", background: "radial-gradient(circle, rgba(166,77,255,0.42) 0%, rgba(255,122,217,0.15) 55%, rgba(0,0,0,0) 70%)", filter: "blur(50px)" }} />
      {STARS.map((s, i) => (
        <div key={i} style={{ position: "absolute", left: s.x, top: s.y, width: s.r * 2, height: s.r * 2, borderRadius: "50%", background: "#FFE3F4", opacity: 0.35 + 0.55 * (0.5 + 0.5 * Math.sin(2 * Math.PI * s.k * p + s.ph)), boxShadow: "0 0 6px rgba(255,122,217,0.9)" }} />
      ))}
      {RIBS.map((r, i) => {
        const sway = Math.sin(2 * Math.PI * r.sp * p + r.ph) * 22;
        const dx = Math.sin(2 * Math.PI * r.sp * p + r.ph) * r.dx;
        const rot = Math.sin(2 * Math.PI * r.sp * p + r.ph) * 2.5;
        return (
          <div key={i}>
            <div style={{ position: "absolute", left: -220, top: r.top + sway, width: 1720, height: r.h, borderRadius: "50%", background: r.grad, filter: "blur(20px)", opacity: r.op, transform: `translateX(${dx}px) rotate(${rot}deg)`, maskImage: MASK_X, WebkitMaskImage: MASK_X }} />
            <div style={{ position: "absolute", left: -220, top: r.top + r.h / 2 - 4 + sway, width: 1720, height: 8, borderRadius: 4, background: r.grad, filter: "blur(3px)", opacity: 1, transform: `translateX(${dx}px) rotate(${rot}deg)`, maskImage: MASK_X, WebkitMaskImage: MASK_X }} />
          </div>
        );
      })}
      <div style={{ position: "absolute", left: 540 + Math.sin(2 * Math.PI * p) * 50, top: 290, width: 240, height: 120, borderRadius: "50%", background: "radial-gradient(ellipse, rgba(255,235,248,0.95) 0%, rgba(255,46,166,0.55) 40%, rgba(255,46,166,0) 70%)", filter: "blur(10px)", opacity: 0.85 + 0.15 * Math.sin(2 * Math.PI * 2 * p) }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.09, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
