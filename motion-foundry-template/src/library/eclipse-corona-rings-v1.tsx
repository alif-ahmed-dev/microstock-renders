// Generated composition slot (Slice 14) — overwritten per generation.
// This file is the live slot: every validated generation (fresh or
// improved) is written here before its GitHub validate run, and the
// latest validated version is what Export renders.
//
// SHIPPED DEFAULT: "Eclipse Corona" v1 — the first library mold
// (golden eclipse corona rings pulsing on black). A dark disc eclipses
// the centre; 48 corona rays breathe outward and sparks orbit it.
// Every motion is a pure function of p = frame / 600 with whole cycle
// counts only, so the 10 s loop is seamless. Hues: gold/amber on
// warm near-black (2 hues). No title text; the disc is the single hero.
// Warm near-black (#0a0603, not blue-black): gold composited over a
// blue floor desaturates at low alpha and fails the QC saturation
// gate — over warm black every gold pixel keeps sat ~180 (validate
// run 48482876097: sat 95 on #050510; run 48483592462: sat 103).
//
// PATCH SEMANTICS (user clarification Dec 10 ~11:42): an improvement
// is a patch applied ONTO this file, in place — the old lines are
// swapped for the improved lines and the same file becomes the new
// version (v2). Nothing is appended alongside the old code. The old
// version is kept in the library (src/library/*-v1.tsx) only as a
// backup to roll back to.

import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { rngFor } from '../seed';
import type { TemplateProps } from '../types';

const W = 1280;
const H = 720;
const CX = W / 2;
const CY = H / 2;
const DISC_R = 150;
const RAY_COUNT = 48;
const SPARK_COUNT = 90;

export const Generated: React.FC<TemplateProps> = ({ seed }) => {
  const frame = useCurrentFrame();
  const p = frame / 600;
  const cycle = Math.PI * 2 * p;
  const rng = rngFor(seed);

  // Corona rays: length breathes with whole-cycle sine, each ray offset.
  const rays = Array.from({ length: RAY_COUNT }, (_, i) => {
    const angle = (i / RAY_COUNT) * 360;
    const phase = (i / RAY_COUNT) * Math.PI * 2;
    const len = 150 + 90 * (0.5 + 0.5 * Math.sin(cycle + phase));
    const width = 4 + rng() * 3;
    return { angle, len, width, opacity: 0.85 + 0.15 * Math.sin(cycle * 2 + phase) };
  });

  // Orbiting sparks: integer orbits per loop (1–3) so the loop is seamless.
  const sparks = Array.from({ length: SPARK_COUNT }, (_, i) => {
    const orbit = 210 + rng() * 260;
    const a0 = rng() * Math.PI * 2;
    const speed = 1 + Math.floor(rng() * 3);
    const angle = a0 + cycle * speed;
    const twinkle = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(cycle * 2 + i));
    return {
      x: CX + Math.cos(angle) * orbit,
      y: CY + Math.sin(angle) * orbit * 0.62,
      s: 3 + rng() * 5,
      opacity: twinkle,
    };
  });

  // Faint dust: fixed positions, twinkling opacity only (seamless).
  const dust = Array.from({ length: 60 }, (_, i) => {
    const x = rng() * W;
    const y = rng() * H;
    const twinkle = 0.25 + 0.35 * (0.5 + 0.5 * Math.sin(cycle + i * 1.7));
    return { x, y, opacity: twinkle };
  });

  const discScale = 1 + 0.02 * Math.sin(cycle);
  const poolOpacity = 0.85 + 0.15 * Math.sin(cycle);

  return (
    <AbsoluteFill style={{ backgroundColor: '#0a0603' }}>
      {/* Light pool behind the disc — tight gold glow, motivated by the corona. */}
      <div
        style={{
          position: 'absolute',
          left: CX - 340,
          top: CY - 340,
          width: 680,
          height: 680,
          borderRadius: '50%',
          background:
            'radial-gradient(circle, rgba(245,185,66,0.6) 0%, rgba(245,185,66,0.18) 45%, rgba(245,185,66,0) 70%)',
          opacity: poolOpacity,
        }}
      />
      {/* Dust */}
      {dust.map((d, i) => (
        <div
          key={`d${i}`}
          style={{
            position: 'absolute',
            left: d.x,
            top: d.y,
            width: 2,
            height: 2,
            borderRadius: '50%',
            backgroundColor: '#f5b942',
            opacity: d.opacity,
          }}
        />
      ))}
      {/* Corona rays — each ray rotates around the disc centre. */}
      {rays.map((r, i) => (
        <div
          key={`r${i}`}
          style={{
            position: 'absolute',
            left: CX,
            top: CY,
            width: 0,
            height: 0,
            transform: `rotate(${r.angle}deg)`,
          }}
        >
          <div
            style={{
              position: 'absolute',
              left: -r.width / 2,
              top: DISC_R - 10,
              width: r.width,
              height: r.len,
              background:
                'linear-gradient(to bottom, rgba(245,185,66,1), rgba(255,140,26,0.4) 70%, rgba(255,140,26,0))',
              borderRadius: 2,
              opacity: Math.max(0.15, r.opacity),
            }}
          />
        </div>
      ))}
      {/* Orbiting sparks */}
      {sparks.map((s, i) => (
        <div
          key={`s${i}`}
          style={{
            position: 'absolute',
            left: s.x,
            top: s.y,
            width: s.s,
            height: s.s,
            borderRadius: '50%',
            backgroundColor: '#ffe9a8',
            opacity: s.opacity,
          }}
        />
      ))}
      {/* Eclipse disc — the single hero. */}
      <div
        style={{
          position: 'absolute',
          left: CX - DISC_R - 22,
          top: CY - DISC_R - 22,
          width: (DISC_R + 22) * 2,
          height: (DISC_R + 22) * 2,
          borderRadius: '50%',
          border: '10px solid rgba(255,200,80,0.9)',
          boxShadow: '0 0 30px rgba(255,200,80,0.5)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: CX - DISC_R,
          top: CY - DISC_R,
          width: DISC_R * 2,
          height: DISC_R * 2,
          borderRadius: '50%',
          backgroundColor: '#02020a',
          border: '3px solid rgba(245,185,66,1)',
          boxShadow: '0 0 46px rgba(245,185,66,0.6)',
          transform: `scale(${discScale})`,
        }}
      />
    </AbsoluteFill>
  );
};
