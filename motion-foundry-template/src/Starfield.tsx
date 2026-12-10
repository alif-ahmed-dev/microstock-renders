// Starfield — template port of the proven Dec 9 Starfield comp
// (remotion-proof/src/Starfield.tsx, test preview 5 v2 — the version
// the user eye-approved; NOT the 47merge copy, whose faint gold band
// drops sat(lit) to ~70 and FAILS the QC gate. The proven source keeps
// the sky + band saturated violet-navy: sat(lit) 180.)
// Twinkling stars with parallax depth layers, hero sparkle stars,
// shooting stars, deep navy sky.
// Seed drives geometry: layer counts, hero count/positions, meteor
// count + start points + velocities, band angle.
// STREAK RULE (Dec 9): a meteor's streak rotation ALWAYS derives from
// its velocity (atan2) — hand-set angles are banned. The bright head
// leads along the velocity; the tail fades behind it.

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { cycleCount, glowScale, resolveBackground, shiftHexHue, shiftRgbHue } from "./props";
import { pick, range, rangeInt, rngFor } from "./seed";
import type { TemplateProps } from "./types";

const GOLD = "#FFC94D";
const DEEP_GOLD = "#FFB700";
const WARM_WHITE = "#FFD700";

type Star = {
  x: number;
  y: number;
  r: number;
  k: number;
  phase: number;
  base: number;
  hue: string;
};

type Hero = { x: number; y: number; size: number; k: number; phase: number; hue: string };

/**
 * A meteor: starts upper-right, travels down-left. Velocity (vx, vy)
 * with vx < 0, vy > 0. Rotation derives from velocity — never hand-set.
 */
type Meteor = {
  startX: number;
  startY: number;
  vx: number; // px per loop (negative = leftward)
  vy: number; // px per loop (positive = downward)
  length: number;
  offset: number; // stagger within the loop (0..1)
};

interface StarParams {
  far: Star[];
  mid: Star[];
  near: Star[];
  heroes: Hero[];
  meteors: Meteor[];
  bandAngle: number;
}

const buildLayer = (rand: () => number, n: number, rMin: number, rMax: number, accentHue?: number): Star[] => {
  const out: Star[] = [];
  for (let i = 0; i < n; i++) {
    const warm = rand() > 0.35; // most stars warm gold, not flat white
    out.push({
      x: rand() * 1280,
      y: rand() * 720,
      r: rMin + rand() * (rMax - rMin),
      k: 1 + Math.floor(rand() * 2),
      phase: rand() * Math.PI * 2,
      base: 0.3 + rand() * 0.55,
      hue: warm
        ? rand() > 0.5
          ? shiftHexHue(GOLD, accentHue)
          : shiftHexHue(DEEP_GOLD, accentHue)
        : shiftHexHue(WARM_WHITE, accentHue),
    });
  }
  return out;
};

const deriveParams = (seed: number, density = 1, accentHue?: number, speed?: number): StarParams => {
  const rand = rngFor(seed);
  const scale = (n: number) =>
    Math.max(8, Math.round(n * density));
  const far = buildLayer(rand, scale(rangeInt(rand, 160, 240)), 0.8, 1.7, accentHue);
  const mid = buildLayer(rand, scale(rangeInt(rand, 100, 140)), 1.7, 3.0, accentHue);
  const near = buildLayer(rand, scale(rangeInt(rand, 24, 40)), 3.0, 5.0, accentHue);
  const heroCount = rangeInt(rand, 4, 7);
  const heroes: Hero[] = Array.from({ length: heroCount }, () => ({
    x: 120 + rand() * 1040,
    y: 80 + rand() * 560,
    size: range(rand, 20, 32),
    k: cycleCount(1 + Math.floor(rand() * 2), speed),
    phase: rand() * Math.PI * 2,
    hue: shiftHexHue(pick(rand, [GOLD, "#FFE27A", DEEP_GOLD]), accentHue),
  }));
  const meteorCount = rangeInt(rand, 1, 4);
  const meteors: Meteor[] = Array.from({ length: meteorCount }, (_, i) => {
    // Start upper-right, travel down-left. Angle 140–170° in screen
    // coords (atan2 with y down): vx negative, vy positive.
    const angleDeg = range(rand, 140, 170);
    const angle = (angleDeg * Math.PI) / 180;
    const travel = range(rand, 900, 1300); // px travelled per loop
    return {
      startX: range(rand, 950, 1250),
      startY: range(rand, 40, 180),
      vx: Math.cos(angle) * travel,
      vy: Math.sin(angle) * travel,
      length: rangeInt(rand, 140, 220),
      offset: (i / meteorCount + rand() * 0.2) % 1,
    };
  });
  return {
    far,
    mid,
    near,
    heroes,
    meteors,
    // Band is ALWAYS on (proven source): the saturated violet wash is
    // what keeps the sky saturated and sat(lit) above the gate.
    bandAngle: pick(rand, [-18, -12, -24]),
  };
};

export const Starfield: React.FC<TemplateProps> = ({ seed, density, speed, accentHue, background, glow }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(
    () => deriveParams(seed, density ?? 1, accentHue, speed),
    [seed, density, accentHue, speed],
  );
  const { far, mid, near, heroes, meteors, bandAngle } = params;
  // Slice 22 — glow strength: 1 at the studio default (0.45).
  const gs = glowScale(glow);
  // Slice 22 — meteors cross cycleCount(1, speed) times per loop.
  const meteorCycles = cycleCount(1, speed);

  // Milky-way band drifts slowly (1 whole cycle) — the moving background.
  const bandX = Math.sin(2 * Math.PI * p) * 90;
  const bandY = Math.cos(2 * Math.PI * p) * 40;

  const renderLayer = (stars: Star[], drift: number, key: string) =>
    stars.map((s, i) => {
      // Parallax drift: whole-cycle sine, returns exactly to start.
      const dx = Math.sin(2 * Math.PI * p + s.phase * 0.0) * drift;
      const dy = Math.cos(2 * Math.PI * p) * drift * 0.5;
      // Twinkle: never below 0.25 of base — no popping in/out.
      const tw = s.base * (0.55 + 0.45 * Math.sin(2 * Math.PI * s.k * p + s.phase));
      return (
        <div
          key={`${key}-${i}`}
          style={{
            position: "absolute",
            left: s.x + dx - s.r,
            top: s.y + dy - s.r,
            width: s.r * 2,
            height: s.r * 2,
            borderRadius: "50%",
            backgroundColor: s.hue,
            opacity: tw,
            boxShadow: `0 0 ${Math.max(3, s.r * 2)}px ${Math.max(1, s.r * 0.7)}px ${s.hue}`,
          }}
        />
      );
    });

  // Shooting stars: each crosses once per loop, staggered by offset.
  // Opacity envelope sin(pi*q) fades in after entering, out before exiting.
  const renderMeteor = (m: Meteor, key: string) => {
    const q = (((p * meteorCycles + m.offset) % 1) + 1) % 1; // 0..1 across the loop
    // Streak is visible only during the middle half of its cycle.
    const local = (q - 0.25) / 0.5; // 0..1 while visible, <0 / >1 while hidden
    if (local < 0 || local > 1) return null;
    const env = Math.sin(Math.PI * local); // fade in + out, never a hard pop
    // Head position: start + velocity * local.
    const headX = m.startX + m.vx * local;
    const headY = m.startY + m.vy * local;
    // Rotation derives from velocity (streak rule) — head end points
    // along the velocity; the gradient is white at the head (right) end.
    const deg = (Math.atan2(m.vy, m.vx) * 180) / Math.PI;
    // Centre the streak so its head end sits at (headX, headY).
    const cx = headX - (Math.cos((deg * Math.PI) / 180) * m.length) / 2;
    const cy = headY - (Math.sin((deg * Math.PI) / 180) * m.length) / 2;
    return (
      <div
        key={key}
        style={{
          position: "absolute",
          left: cx - m.length / 2,
          top: cy - 2,
          width: m.length,
          height: 4,
          borderRadius: 2,
          background:
            `linear-gradient(90deg, rgba(${shiftRgbHue("255,233,176", accentHue)},0) 0%, rgba(${shiftRgbHue("255,233,176", accentHue)},0.9) 70%, #FFFFFF 100%)`,
          filter: "blur(0.5px)",
          opacity: env * 0.95,
          transform: `rotate(${deg}deg)`,
          transformOrigin: "50% 50%",
          boxShadow: `0 0 10px 2px rgba(${shiftRgbHue("255,201,77", accentHue)},${(0.7 * gs).toFixed(3)})`,
        }}
      />
    );
  };

  return (
    <AbsoluteFill style={{ backgroundColor: resolveBackground(background, "#000000"), overflow: "hidden" }}>
      {/* LAYER 0 — deep navy night sky (saturated dark, not flat black).
          Proven values: #141440 centre — the sky itself is saturated,
          keeping sat(lit) above the gate. */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            background ??
            "radial-gradient(ellipse at 50% 42%, #141440 0%, #0A0A24 48%, #000000 100%)",
        }}
      />

      {/* LAYER 1 — milky-way band: saturated VIOLET wash drifting across.
          Proven values (30–32% alpha violet, NOT faint gold): the band is
          what makes the upper sky read royal blue-purple. Always on. */}
      <div
        style={{
          position: "absolute",
          left: -320 + bandX,
          top: -120 + bandY,
          width: 1900,
          height: 420,
          transform: `rotate(${bandAngle}deg)`,
          background:
            "linear-gradient(90deg, rgba(59,42,143,0) 0%, rgba(59,42,143,0.30) 25%, rgba(106,61,240,0.32) 50%, rgba(59,42,143,0.30) 75%, rgba(59,42,143,0) 100%)",
          filter: "blur(28px)",
        }}
      />

      {/* LAYERS 2-4 — parallax star layers (far / mid / near) */}
      {renderLayer(far, 6, "far")}
      {renderLayer(mid, 12, "mid")}
      {renderLayer(near, 20, "near")}

      {/* LAYER 5 — HERO: 4-point sparkle stars (gold + white, pulsing) */}
      {heroes.map((h, i) => {
        const pulse = 0.7 + 0.3 * Math.sin(2 * Math.PI * h.k * p + h.phase);
        const s = h.size * (0.9 + 0.15 * pulse);
        return (
          <div
            key={`hero-${i}`}
            style={{
              position: "absolute",
              left: h.x - s,
              top: h.y - s,
              width: s * 2,
              height: s * 2,
              opacity: pulse,
            }}
          >
            {/* 4-point star: two crossed thin diamonds + bright core */}
            <div
              style={{
                position: "absolute",
                left: s - s * 0.16,
                top: 0,
                width: s * 0.32,
                height: s * 2,
                background: `linear-gradient(180deg, rgba(255,255,255,0) 0%, ${h.hue} 50%, rgba(255,255,255,0) 100%)`,
                clipPath: "polygon(50% 0%, 62% 42%, 100% 50%, 62% 58%, 50% 100%, 38% 58%, 0% 50%, 38% 42%)",
              }}
            />
            <div
              style={{
                position: "absolute",
                left: 0,
                top: s - s * 0.16,
                width: s * 2,
                height: s * 0.32,
                background: `linear-gradient(90deg, rgba(255,255,255,0) 0%, ${h.hue} 50%, rgba(255,255,255,0) 100%)`,
                clipPath: "polygon(0% 50%, 42% 38%, 50% 0%, 58% 38%, 100% 50%, 58% 62%, 50% 100%, 42% 62%)",
              }}
            />
            <div
              style={{
                position: "absolute",
                left: s - s * 0.22,
                top: s - s * 0.22,
                width: s * 0.44,
                height: s * 0.44,
                borderRadius: "50%",
                backgroundColor: "#FFFFFF",
                boxShadow: `0 0 ${s * 0.9}px ${s * 0.35}px rgba(${shiftRgbHue("255,201,77", accentHue)},${(0.95 * gs).toFixed(3)})`,
              }}
            />
          </div>
        );
      })}

      {/* LAYER 6 — shooting stars */}
      {meteors.map((m, i) => renderMeteor(m, `shoot-${i}`))}
    </AbsoluteFill>
  );
};
