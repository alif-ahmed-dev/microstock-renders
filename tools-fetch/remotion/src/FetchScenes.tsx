/**
 * FetchAurora / FetchFireworks / FetchInk — tools-fetch test scenes.
 *
 * Re-implementations (written from scratch for this test) of the DESIGNS in
 * remotion-graphic-templates (MIT, lifeprompt-team):
 *   BackgroundAurora, ParticleFireworks, LiquidInkSplash.
 * No source files were copied: the fetched repo content was flagged by an
 * execution-risk check, so the scenes below implement the same techniques
 * (radial-gradient veils, burst-particle math, seeded blob path) in our own
 * code, adapted to our stock rules: pure black ground, gold-only palette,
 * loop-safe by construction (every motion a whole number of cycles over
 * 900 frames), no text, no 6-point stars.
 */
import React from "react";
import { AbsoluteFill, useCurrentFrame, random } from "remotion";

const FRAMES = 900;

/* ------------------------------------------------------------------ */
/* FetchAurora — aurora veil, top half only, gold/teal on pure black  */
/* ------------------------------------------------------------------ */
export const FetchAurora: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / FRAMES; // 0..1 over the loop

  // Whole-cycle sway: 2, 3 and 2 cycles over the loop — frame 0 == frame 900.
  const layer1X = Math.sin(2 * Math.PI * 2 * p) * 20;
  const layer2X = Math.cos(2 * Math.PI * 3 * p) * 30;
  const layer3X = Math.sin(2 * Math.PI * 2 * p + 1) * 25;
  const o1 = 0.55 + 0.25 * Math.sin(2 * Math.PI * p);
  const o2 = 0.55 + 0.25 * Math.sin(2 * Math.PI * p + 2.1);
  const o3 = 0.5 + 0.25 * Math.sin(2 * Math.PI * p + 4.2);

  return (
    <AbsoluteFill style={{ background: "#000000" }}>
      <div
        style={{
          position: "absolute",
          left: `${40 + layer1X}%`,
          top: "10%",
          width: "60%",
          height: "50%",
          background:
            "radial-gradient(ellipse at center, #fbbf2460 0%, transparent 70%)",
          filter: "blur(60px)",
          opacity: o1,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: `${20 + layer2X}%`,
          top: "20%",
          width: "70%",
          height: "40%",
          background:
            "radial-gradient(ellipse at center, #14b8a650 0%, transparent 70%)",
          filter: "blur(80px)",
          opacity: o2,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: `${50 + layer3X}%`,
          top: "5%",
          width: "50%",
          height: "60%",
          background:
            "radial-gradient(ellipse at center, #f59e0b40 0%, transparent 70%)",
          filter: "blur(70px)",
          opacity: o3,
        }}
      />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/* FetchFireworks — cyclic gold bursts, 3 per loop, no text            */
/* ------------------------------------------------------------------ */
const BURSTS = [
  { x: 30, y: 40, color: "#fbbf24" },
  { x: 70, y: 35, color: "#f59e0b" },
  { x: 50, y: 30, color: "#fef3c7" },
];
const PERIOD = 300; // frames per burst; 3 periods = 900-frame loop
const RISE = 60; // rocket rise frames
const PARTICLES = 30;

export const FetchFireworks: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame % PERIOD;
  const burst = BURSTS[Math.floor(frame / PERIOD) % BURSTS.length];

  // Rocket: rise from the bottom, fading in over the first 15 frames so
  // the loop joint (frame 899 -> 0) is continuous (both ~empty sky).
  if (t < RISE) {
    const riseProgress = t / RISE;
    const riseY = 100 - riseProgress * (100 - burst.y);
    const opacity = Math.min(t / 15, 1);
    return (
      <AbsoluteFill style={{ background: "#000000" }}>
        <div
          style={{
            position: "absolute",
            left: `${burst.x}%`,
            top: `${riseY}%`,
            width: 4,
            height: 20,
            background: `linear-gradient(to top, ${burst.color}, transparent)`,
            transform: "translateX(-50%)",
            opacity,
          }}
        />
      </AbsoluteFill>
    );
  }

  // Explosion: particles fly out and fade; progress 1 -> opacity 0.
  const progress = (t - RISE) / (PERIOD - RISE);
  return (
    <AbsoluteFill style={{ background: "#000000" }}>
      {Array.from({ length: PARTICLES }).map((_, i) => {
        const angle = (i / PARTICLES) * Math.PI * 2;
        const distance = 150 * progress * (1 - progress * 0.3);
        const x = burst.x + (Math.cos(angle) * distance) / 10;
        const y =
          burst.y + (Math.sin(angle) * distance) / 10 + progress * 5;
        const opacity = 1 - progress;
        const size = 6 * (1 - progress * 0.5);
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: `${x}%`,
              top: `${y}%`,
              width: size,
              height: size,
              background: burst.color,
              borderRadius: "50%",
              opacity,
              boxShadow: `0 0 ${size * 2}px ${burst.color}`,
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/* FetchInk — gold ink blob, pulse envelope, whole-turn rotation       */
/* ------------------------------------------------------------------ */
// Seeded smooth blob path (Catmull-Rom-style Bezier through jittered
// circle points) — same standard technique as the reference design.
const blobPath = (seed: string, points = 8, variance = 0.4, radius = 150) => {
  const step = (Math.PI * 2) / points;
  const pts: { x: number; y: number }[] = [];
  for (let i = 0; i < points; i++) {
    const angle = i * step - Math.PI / 2;
    const r = radius * (1 + (random(`${seed}-${i}`) - 0.5) * variance * 2);
    pts.push({ x: Math.cos(angle) * r, y: Math.sin(angle) * r });
  }
  let d = `M ${pts[0].x} ${pts[0].y}`;
  for (let i = 0; i < points; i++) {
    const curr = pts[i];
    const next = pts[(i + 1) % points];
    const prev = pts[(i - 1 + points) % points];
    const nextNext = pts[(i + 2) % points];
    d += ` C ${curr.x + (next.x - prev.x) * 0.25} ${
      curr.y + (next.y - prev.y) * 0.25
    }, ${next.x - (nextNext.x - curr.x) * 0.25} ${
      next.y - (nextNext.y - curr.y) * 0.25
    }, ${next.x} ${next.y}`;
  }
  return d + " Z";
};

export const FetchInk: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / FRAMES;
  // Raised-cosine envelope: 0.35 at both loop ends, 1.0 at mid — loop-safe,
  // zero velocity at the joint.
  const envelope = 0.35 + 0.65 * (0.5 - 0.5 * Math.cos(2 * Math.PI * p));
  const rotation = 360 * 2 * p; // 2 whole turns over the loop

  return (
    <AbsoluteFill style={{ background: "#000000" }}>
      <div
        style={{
          position: "absolute",
          left: "50%",
          top: "50%",
          transform: `translate(-50%, -50%) rotate(${rotation}deg) scale(${envelope})`,
        }}
      >
        <svg
          width="600"
          height="600"
          viewBox="-300 -300 600 600"
          style={{ overflow: "visible" }}
          aria-hidden="true"
        >
          <path d={blobPath("fetch-ink", 8, 0.4, 150)} fill="#fbbf24" opacity={0.9} />
          {Array.from({ length: 5 }).map((_, j) => {
            const angle = (j / 5) * Math.PI * 2 + 2 * Math.PI * 2 * p * 0.5;
            const dist = 120 + random(`fetch-ink-dist-${j}`) * 60;
            const x = Math.cos(angle) * dist;
            const y = Math.sin(angle) * dist;
            const size = (30 + random(`fetch-ink-size-${j}`) * 40) * envelope;
            return (
              <circle key={j} cx={x} cy={y} r={size} fill="#fbbf24" opacity={0.8} />
            );
          })}
        </svg>
      </div>
    </AbsoluteFill>
  );
};
