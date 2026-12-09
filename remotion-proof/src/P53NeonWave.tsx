import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { TAU, glowBlob, mulberry32, vignette } from "./seed47";

/**
 * P53 NeonWave — green/cyan horizontal wave lines.
 * Top-seller pattern: glowing fluorescent wave lines flowing across a
 * black field, like fibre-optic / hyperspace lines. Each line breathes
 * with whole-cycle sines; a radial mask fades lines before the edge.
 */

const BG = "#00100A";
const N = 14;

type Wave = { base: number; amp: number; k: number; phase: number; green: boolean };
const WAVES: Wave[] = (() => {
  const rand = mulberry32(5301);
  return Array.from({ length: N }, (_, i) => ({
    base: 58 + i * 47 + rand() * 8,
    amp: 16 + rand() * 18,
    k: 2 + Math.floor(rand() * 2),
    phase: rand() * TAU,
    green: i % 2 === 0,
  }));
})();

const DOTS = (() => {
  const rand = mulberry32(5302);
  return Array.from({ length: 6 }, (_, i) => ({
    line: (i * 2 + 1) % N,
    x0: rand(),
    speed: 1 + Math.floor(rand() * 2),
  }));
})();

const waveY = (w: Wave, x: number, p: number) => {
  const breathe = 1 + 0.45 * Math.sin(TAU * (2 * p) + w.phase);
  return w.base + w.amp * breathe * Math.sin(TAU * (x / 260 - w.k * p) + w.phase);
};

const pathFor = (w: Wave, p: number) => {
  let d = "";
  for (let x = 0; x <= 1280; x += 16) {
    d += `${x === 0 ? "M" : "L"} ${x} ${waveY(w, x, p).toFixed(1)} `;
  }
  return d;
};

export const P53NeonWave: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      <div style={glowBlob(320, 130, 560, 440, "rgba(0,255,136,0.24)", 1, 90)} />
      <div style={glowBlob(800, 320, 460, 340, "rgba(0,229,255,0.20)", 1, 80)} />

<div
        style={{
          position: "absolute",
          inset: 0,
          maskImage:
            "radial-gradient(ellipse 88% 82% at 50% 50%, black 52%, transparent 98%)",
          WebkitMaskImage:
            "radial-gradient(ellipse 88% 82% at 50% 50%, black 52%, transparent 98%)",
        }}
      >
        <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
          {WAVES.map((w, i) => {
            const d = pathFor(w, p);
            const col = w.green ? "#00FF88" : "#00E5FF";
            const pale = w.green ? "#C8FFE4" : "#B8F6FF";
            return (
              <g key={i}>
                <path d={d} fill="none" stroke={col} strokeWidth={9} opacity={0.18} strokeLinecap="round" />
                <path
                  d={d}
                  fill="none"
                  stroke={pale}
                  strokeWidth={3}
                  strokeLinecap="round"
                  style={{ filter: `drop-shadow(0 0 7px ${col})` }}
                />
              </g>
            );
          })}
          {DOTS.map((dt, i) => {
            const w = WAVES[dt.line];
            const x = ((dt.x0 + p * dt.speed) % 1) * 1280;
            const y = waveY(w, x, p);
            const col = w.green ? "#00FF88" : "#00E5FF";
            return (
              <circle
                key={i}
                cx={x}
                cy={y}
                r={5}
                fill="#FFFFFF"
                style={{ filter: `drop-shadow(0 0 12px ${col})` }}
              />
            );
          })}
        </svg>
      </div>

<div style={vignette(BG)} />
    </AbsoluteFill>
  );
};

/**
 * P53 v2 — NEON INTERFERENCE, gold-amber (Dec 9, 2026, similar-content
 * remake). v1 was the same travelling-sine construction as p49 (green+cyan
 * vs pink+cyan — colour-only difference). v2 changes the MOTION itself:
 * each line is the SUM of two counter-travelling waves (one moving right,
 * one moving left), so the lines form a drifting interference pattern —
 * nodes and antinodes travel along the line instead of the whole sine
 * sliding sideways. Gold-amber colour identity (neither p49's pink/cyan
 * nor v1's green/cyan). 10 lines, travelling pulse dots ride the lines.
 * Loop: both wave components use whole cycles per loop (k1=2, k2=3).
 */
const V2_BG = "#140B00";
const V2_N = 10;

type V2Wave = { base: number; a1: number; a2: number; lam1: number; lam2: number; k1: number; k2: number; phase: number };
const V2_WAVES: V2Wave[] = (() => {
  const rand = mulberry32(5303);
  return Array.from({ length: V2_N }, (_, i) => ({
    base: 74 + i * 62 + rand() * 10,
    a1: 20 + rand() * 14,
    a2: 14 + rand() * 12,
    lam1: 300 + rand() * 120,
    lam2: 240 + rand() * 100,
    k1: 2,
    k2: 3,
    phase: rand() * TAU,
  }));
})();

const V2_DOTS = (() => {
  const rand = mulberry32(5304);
  return Array.from({ length: 5 }, (_, i) => ({
    line: (i * 2 + 1) % V2_N,
    x0: rand(),
    speed: 1 + Math.floor(rand() * 2),
  }));
})();

const v2WaveY = (w: V2Wave, x: number, p: number) =>
  w.base +
  w.a1 * Math.sin(TAU * (x / w.lam1 - w.k1 * p) + w.phase) +
  w.a2 * Math.sin(TAU * (x / w.lam2 + w.k2 * p) + w.phase * 1.7);

const v2PathFor = (w: V2Wave, p: number) => {
  let d = "";
  for (let x = 0; x <= 1280; x += 16) {
    d += `${x === 0 ? "M" : "L"} ${x} ${v2WaveY(w, x, p).toFixed(1)} `;
  }
  return d;
};

export const P53NeonWaveV2: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

return (
    <AbsoluteFill style={{ backgroundColor: V2_BG, overflow: "hidden" }}>
      <div style={glowBlob(320, 130, 560, 440, "rgba(255,176,32,0.24)", 1, 90)} />
      <div style={glowBlob(800, 320, 460, 340, "rgba(255,140,0,0.20)", 1, 80)} />

<div
        style={{
          position: "absolute",
          inset: 0,
          maskImage:
            "radial-gradient(ellipse 88% 82% at 50% 50%, black 52%, transparent 98%)",
          WebkitMaskImage:
            "radial-gradient(ellipse 88% 82% at 50% 50%, black 52%, transparent 98%)",
        }}
      >
        <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
          {V2_WAVES.map((w, i) => {
            const d = v2PathFor(w, p);
            return (
              <g key={i}>
                <path d={d} fill="none" stroke="#FFB020" strokeWidth={9} opacity={0.18} strokeLinecap="round" />
                <path
                  d={d}
                  fill="none"
                  stroke="#FFE9B0"
                  strokeWidth={3}
                  strokeLinecap="round"
                  style={{ filter: "drop-shadow(0 0 7px #FFB020)" }}
                />
              </g>
            );
          })}
          {V2_DOTS.map((dt, i) => {
            const w = V2_WAVES[dt.line];
            const x = ((dt.x0 + p * dt.speed) % 1) * 1280;
            const y = v2WaveY(w, x, p);
            return (
              <circle
                key={i}
                cx={x}
                cy={y}
                r={5}
                fill="#FFFFFF"
                style={{ filter: "drop-shadow(0 0 12px #FFB020)" }}
              />
            );
          })}
        </svg>
      </div>

<div style={vignette(V2_BG)} />
    </AbsoluteFill>
  );
};
