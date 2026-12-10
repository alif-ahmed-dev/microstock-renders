// AuroraCurtains — template port of the proven Dec 9 aurora v3 comps
// (P34–P38, remotion-47merge/src/P3*.tsx). Luminous ribbons sweeping a
// dark night sky, twinkling stars, deep saturated base.
// Seed drives geometry + motion: ribbon count (3–5), ribbon tops/heights,
// sway speeds, star count, palette. Palettes are the 5 proven P34–P38
// sets (ribbon gradients + sky + star colours copied verbatim).
// v3 fixes kept: curtains meet the bottom edge (horizon at y=720, no dark
// ground band) and edge curtains at x=0 / x=1280 fill both sides.

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { GRAIN, MASK_X } from "./loop47";
import { cycleCount, glowScale, pickPaletteByHue, resolveBackground } from "./props";
import { pick, range, rangeInt, rngFor } from "./seed";
import type { TemplateProps } from "./types";

interface AuroraPalette {
  name: string;
  /** Dominant hue of the ribbon glow — Slice 22: accentHue picks the nearest set. */
  hue: number;
  sky: string;
  glowA: string; // "r,g,b" first glow blob
  glowB: string;
  star: string;
  starGlow: string;
  ribs: string[]; // 3 proven ribbon gradients
  core: string; // hero core glow rgba base
}

const PALETTES: AuroraPalette[] = [
  {
    name: "green",
    hue: 150,
    sky: "linear-gradient(180deg, #01140a 0%, #034d24 42%, #012a3a 78%, #001a12 100%)",
    glowA: "0,255,150",
    glowB: "0,229,192",
    star: "#D8FFE9",
    starGlow: "0,255,150",
    ribs: [
      "linear-gradient(90deg, rgba(0,255,136,0) 0%, rgba(0,255,136,0.95) 30%, rgba(170,255,0,0.9) 55%, rgba(0,229,192,0.85) 80%, rgba(0,255,136,0) 100%)",
      "linear-gradient(90deg, rgba(0,229,192,0) 0%, rgba(0,229,192,0.9) 35%, rgba(0,255,170,0.95) 60%, rgba(0,180,120,0.8) 85%, rgba(0,229,192,0) 100%)",
      "linear-gradient(90deg, rgba(0,255,120,0) 0%, rgba(0,255,120,0.85) 40%, rgba(120,255,190,0.9) 65%, rgba(0,200,150,0.75) 85%, rgba(0,255,120,0) 100%)",
    ],
    core: "0,255,150",
  },
  {
    name: "purple-pink",
    hue: 320,
    sky: "linear-gradient(180deg, #16002b 0%, #4d0066 40%, #2b0047 75%, #12001f 100%)",
    glowA: "255,46,166",
    glowB: "166,77,255",
    star: "#FFE3F4",
    starGlow: "255,122,217",
    ribs: [
      "linear-gradient(90deg, rgba(255,46,166,0) 0%, rgba(255,46,166,0.95) 30%, rgba(214,120,255,0.9) 58%, rgba(166,77,255,0.85) 82%, rgba(255,46,166,0) 100%)",
      "linear-gradient(90deg, rgba(166,77,255,0) 0%, rgba(166,77,255,0.9) 32%, rgba(255,122,217,0.95) 60%, rgba(200,60,255,0.8) 85%, rgba(166,77,255,0) 100%)",
      "linear-gradient(90deg, rgba(255,122,217,0) 0%, rgba(255,122,217,0.85) 40%, rgba(255,80,180,0.9) 65%, rgba(140,60,255,0.75) 85%, rgba(255,122,217,0) 100%)",
    ],
    core: "255,46,166",
  },
  {
    name: "blue-teal",
    hue: 190,
    sky: "linear-gradient(180deg, #001233 0%, #003a6e 42%, #005a66 78%, #001a33 100%)",
    glowA: "0,213,255",
    glowB: "0,255,179",
    star: "#DFF6FF",
    starGlow: "0,213,255",
    ribs: [
      "linear-gradient(90deg, rgba(0,213,255,0) 0%, rgba(0,213,255,0.95) 30%, rgba(0,255,179,0.9) 58%, rgba(46,125,255,0.85) 82%, rgba(0,213,255,0) 100%)",
      "linear-gradient(90deg, rgba(0,255,179,0) 0%, rgba(0,255,179,0.9) 32%, rgba(0,200,255,0.95) 60%, rgba(0,120,255,0.8) 85%, rgba(0,255,179,0) 100%)",
      "linear-gradient(90deg, rgba(46,125,255,0) 0%, rgba(46,125,255,0.85) 40%, rgba(0,213,255,0.9) 65%, rgba(0,255,200,0.75) 85%, rgba(46,125,255,0) 100%)",
    ],
    core: "0,213,255",
  },
  {
    name: "gold-amber",
    hue: 45,
    sky: "linear-gradient(180deg, #1a0f00 0%, #5c3600 42%, #3d2200 78%, #140a00 100%)",
    glowA: "255,194,26",
    glowB: "255,138,0",
    star: "#FFF3D0",
    starGlow: "255,194,26",
    ribs: [
      "linear-gradient(90deg, rgba(255,194,26,0) 0%, rgba(255,194,26,0.95) 30%, rgba(255,225,77,0.9) 58%, rgba(255,138,0,0.85) 82%, rgba(255,194,26,0) 100%)",
      "linear-gradient(90deg, rgba(255,138,0,0) 0%, rgba(255,138,0,0.9) 32%, rgba(255,194,26,0.95) 60%, rgba(255,180,40,0.8) 85%, rgba(255,138,0,0) 100%)",
      "linear-gradient(90deg, rgba(255,225,77,0) 0%, rgba(255,225,77,0.85) 40%, rgba(255,170,0,0.9) 65%, rgba(255,120,0,0.75) 85%, rgba(255,225,77,0) 100%)",
    ],
    core: "255,194,26",
  },
  {
    name: "blue-violet",
    hue: 260,
    sky: "linear-gradient(180deg, #05001f 0%, #220066 42%, #0a1a66 78%, #000a2e 100%)",
    glowA: "122,77,255",
    glowB: "0,229,255",
    star: "#E6E9FF",
    starGlow: "122,77,255",
    ribs: [
      "linear-gradient(90deg, rgba(122,77,255,0) 0%, rgba(122,77,255,0.95) 30%, rgba(0,229,255,0.9) 58%, rgba(46,125,255,0.85) 82%, rgba(122,77,255,0) 100%)",
      "linear-gradient(90deg, rgba(46,125,255,0) 0%, rgba(46,125,255,0.9) 32%, rgba(150,90,255,0.95) 60%, rgba(0,180,255,0.8) 85%, rgba(46,125,255,0) 100%)",
      "linear-gradient(90deg, rgba(0,229,255,0) 0%, rgba(0,229,255,0.85) 40%, rgba(122,77,255,0.9) 65%, rgba(60,90,255,0.75) 85%, rgba(0,229,255,0) 100%)",
    ],
    core: "122,77,255",
  },
];

type Rib = { top: number; h: number; grad: string; op: number; sp: number; ph: number; dx: number };
type Star = { x: number; y: number; r: number; ph: number; k: number };

interface AuroraParams {
  palette: AuroraPalette;
  stars: Star[];
  ribs: Rib[];
  coreX: number;
  coreY: number;
}

const deriveParams = (seed: number, density = 1, accentHue?: number, speed?: number): AuroraParams => {
  const rand = rngFor(seed);
  // The pick always runs so the rand stream (and the geometry) is
  // identical to before; accentHue only chooses between proven sets.
  const pickedPalette = pick(rand, PALETTES);
  const palette =
    accentHue !== undefined
      ? pickPaletteByHue(PALETTES, accentHue)
      : pickedPalette;
  const starCount = Math.max(
    40,
    Math.min(110, Math.round(rangeInt(rand, 50, 90) * density)),
  );
  const stars: Star[] = Array.from({ length: starCount }, () => ({
    x: rand() * 1280,
    y: rand() * 400,
    r: 1 + rand() * 2.2,
    ph: rand() * Math.PI * 2,
    k: cycleCount(1 + Math.floor(rand() * 2), speed),
  }));
  const ribCount = rangeInt(rand, 3, 5);
  const ribs: Rib[] = Array.from({ length: ribCount }, (_, i) => ({
    // Tops spread down the frame; each ribbon keeps the proven v3 shape.
    top: 90 + (i * 340) / Math.max(1, ribCount - 1) + range(rand, -30, 30),
    h: rangeInt(rand, 150, 260),
    grad: palette.ribs[i % palette.ribs.length],
    op: 0.7 + rand() * 0.15,
    sp: cycleCount(pick(rand, [1, 2]), speed),
    ph: rand() * Math.PI * 2,
    dx: range(rand, 80, 140) * (rand() > 0.5 ? 1 : -1),
  }));
  return {
    palette,
    stars,
    ribs,
    coreX: rangeInt(rand, 480, 580),
    coreY: rangeInt(rand, 280, 320),
  };
};

export const AuroraCurtains: React.FC<TemplateProps> = ({ seed, density, speed, accentHue, background, glow }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(
    () => deriveParams(seed, density ?? 1, accentHue, speed),
    [seed, density, accentHue, speed],
  );
  const { palette, stars, ribs, coreX, coreY } = params;
  // Slice 22 — glow strength: 1 at the studio default (0.45).
  const gs = glowScale(glow);

  return (
    <AbsoluteFill style={{ background: resolveBackground(background, palette.sky), overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 180 + Math.cos(2 * Math.PI * p) * 70, top: 60 + Math.sin(2 * Math.PI * p) * 36, width: 900, height: 560, borderRadius: "50%", background: `radial-gradient(circle, rgba(${palette.glowA},${(0.42 * gs).toFixed(3)}) 0%, rgba(${palette.glowB},${(0.16 * gs).toFixed(3)}) 50%, rgba(0,0,0,0) 70%)`, filter: "blur(55px)" }} />
      <div style={{ position: "absolute", left: 700 - Math.cos(2 * Math.PI * p) * 70, top: 330 - Math.sin(2 * Math.PI * p) * 36, width: 560, height: 380, borderRadius: "50%", background: `radial-gradient(circle, rgba(${palette.glowB},${(0.4 * gs).toFixed(3)}) 0%, rgba(${palette.glowA},${(0.14 * gs).toFixed(3)}) 55%, rgba(0,0,0,0) 70%)`, filter: "blur(50px)" }} />
      {stars.map((s, i) => (
        <div key={i} style={{ position: "absolute", left: s.x, top: s.y, width: s.r * 2, height: s.r * 2, borderRadius: "50%", background: palette.star, opacity: 0.35 + 0.55 * (0.5 + 0.5 * Math.sin(2 * Math.PI * s.k * p + s.ph)), boxShadow: `0 0 6px rgba(${palette.starGlow},0.9)` }} />
      ))}
      {ribs.map((r, i) => {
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
      <div style={{ position: "absolute", left: coreX + Math.sin(2 * Math.PI * p) * 60, top: coreY, width: 240, height: 120, borderRadius: "50%", background: `radial-gradient(ellipse, rgba(255,255,255,0.95) 0%, rgba(${palette.core},${(0.55 * gs).toFixed(3)}) 40%, rgba(${palette.core},0) 70%)`, filter: "blur(10px)", opacity: 0.85 + 0.15 * Math.sin(2 * Math.PI * 2 * p) }} />
      <div style={{ position: "absolute", inset: 0, backgroundImage: GRAIN, opacity: 0.09, mixBlendMode: "overlay" }} />
    </AbsoluteFill>
  );
};
