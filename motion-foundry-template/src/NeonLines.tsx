// NeonLines — template port of the proven Dec 9 neon family:
// P49NeonLines + P50LightTrails + P52NeonGrid + P53NeonWave
// (remotion-47merge/src/P4*.tsx, P5*.tsx). Glowing neon geometry on
// black: flowing wave lines, gold spiral trails, pulse grid, neon waves.
// Seed picks the mode (lines | trails | grid | wave) and drives its
// geometry: line count/amplitude, spiral arms, grid step, wave count.
// Text rule (Dec 9): scene-naming captions are stripped — the wave
// mode's "NEON WAVE" / "GREEN // CYAN" labels are gone.

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { TAU, clamp, glowBlob, mulberry32, vignette } from "./seed47";
import { pick, rangeInt, rngFor } from "./seed";
import type { TemplateProps } from "./types";

/* ---------------- flowing neon lines (P49) ---------------- */

type NeonLine = {
  base: number;
  amp: number;
  lambda: number;
  k: number;
  phase: number;
  pink: boolean;
  width: number;
};

const NeonLinesMode = ({ p, lines }: { p: number; lines: NeonLine[] }) => {
  const dots = useMemo(() => {
    const rand = mulberry32(4902);
    return Array.from({ length: 7 }, (_, i) => ({
      line: i % lines.length,
      x0: rand(),
      speed: 1 + Math.floor(rand() * 2),
    }));
  }, [lines.length]);
  const waveY = (l: NeonLine, x: number, pp: number) =>
    l.base + l.amp * Math.sin(TAU * (x / l.lambda - l.k * pp) + l.phase);
  const pathFor = (l: NeonLine, pp: number) => {
    let d = "";
    for (let x = 0; x <= 1280; x += 16) {
      d += `${x === 0 ? "M" : "L"} ${x} ${waveY(l, x, pp).toFixed(1)} `;
    }
    return d;
  };

  return (
    <AbsoluteFill style={{ backgroundColor: "#0D0010", overflow: "hidden" }}>
      <div style={glowBlob(300, 140, 560, 420, "rgba(255,43,214,0.26)", 1, 90)} />
      <div style={glowBlob(780, 300, 480, 360, "rgba(0,229,255,0.22)", 1, 80)} />
      <div
        style={{
          position: "absolute",
          inset: 0,
          maskImage: "radial-gradient(ellipse 88% 82% at 50% 50%, black 52%, transparent 98%)",
          WebkitMaskImage: "radial-gradient(ellipse 88% 82% at 50% 50%, black 52%, transparent 98%)",
        }}
      >
        <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
          {lines.map((l, i) => {
            const d = pathFor(l, p);
            const col = l.pink ? "#FF2BD6" : "#00E5FF";
            const pale = l.pink ? "#FFB3F0" : "#B8F6FF";
            return (
              <g key={i}>
                <path d={d} fill="none" stroke={col} strokeWidth={l.width + 7} opacity={0.22} strokeLinecap="round" />
                <path d={d} fill="none" stroke={pale} strokeWidth={l.width} strokeLinecap="round" style={{ filter: `drop-shadow(0 0 7px ${col})` }} />
              </g>
            );
          })}
          {dots.map((dt, i) => {
            const l = lines[dt.line];
            const x = ((dt.x0 + p * dt.speed) % 1) * 1280;
            const y = waveY(l, x, p);
            const col = l.pink ? "#FF2BD6" : "#00E5FF";
            return (
              <circle key={i} cx={x} cy={y} r={5} fill="#FFFFFF" style={{ filter: `drop-shadow(0 0 12px ${col})` }} />
            );
          })}
        </svg>
      </div>
      <div style={vignette("#0D0010")} />
    </AbsoluteFill>
  );
};

/* ---------------- gold spiral light trails (P50) ---------------- */

const LightTrailsMode = ({ p, arms, dotsPerArm, turns }: { p: number; arms: number; dotsPerArm: number; turns: number }) => {
  const CX = 640;
  const CY = 360;
  const THETA_MAX = 4.6 * Math.PI;
  const spiralPoint = (theta: number, arm: number, rot: number) => {
    const r = 26 + (theta / THETA_MAX) * 300;
    const a = theta + (arm * TAU) / arms + rot;
    return { x: CX + r * Math.cos(a), y: CY + r * Math.sin(a) };
  };
  const spiralPath = (arm: number, rot: number) => {
    let d = "";
    for (let i = 0; i <= 120; i++) {
      const th = (i / 120) * THETA_MAX;
      const pt = spiralPoint(th, arm, rot);
      d += `${i === 0 ? "M" : "L"} ${pt.x.toFixed(1)} ${pt.y.toFixed(1)} `;
    }
    return d;
  };
  const rot = TAU * turns * p; // whole turns per loop

  return (
    <AbsoluteFill style={{ backgroundColor: "#0A0600", overflow: "hidden" }}>
      <div style={glowBlob(440, 160, 460, 420, "rgba(255,196,0,0.42)", 1, 80)} />
      <div style={glowBlob(760, 380, 340, 300, "rgba(255,140,0,0.30)", 1, 70)} />
      <div
        style={{
          position: "absolute",
          left: 190,
          top: -30,
          width: 900,
          height: 780,
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(255,180,0,0.20) 0%, rgba(255,150,0,0.08) 55%, rgba(0,0,0,0) 75%)",
          filter: "blur(40px)",
        }}
      />
      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        {Array.from({ length: arms }, (_, a) => (
          <path key={a} d={spiralPath(a, rot)} fill="none" stroke="#FFC400" strokeWidth={3} opacity={0.45} />
        ))}
        {Array.from({ length: arms }, (_, a) =>
          Array.from({ length: dotsPerArm }, (_, i) => {
            const t = i / (dotsPerArm - 1); // 0 tail → 1 head
            const th = t * THETA_MAX;
            const pt = spiralPoint(th, a, rot);
            const size = 2 + t * 6.5;
            const op = clamp(0.12 + t * 0.95, 0, 1);
            const isHead = i >= dotsPerArm - 3;
            return (
              <circle
                key={`${a}-${i}`}
                cx={pt.x}
                cy={pt.y}
                r={size}
                fill={isHead ? "#FFF3B0" : "#FFC400"}
                opacity={op}
                style={
                  isHead
                    ? { filter: "drop-shadow(0 0 14px rgba(255,196,0,1))" }
                    : t > 0.75
                      ? { filter: "drop-shadow(0 0 6px rgba(255,196,0,0.8))" }
                      : undefined
                }
              />
            );
          }),
        )}
        <circle cx={CX} cy={CY} r={18} fill="#FFF3B0" style={{ filter: "drop-shadow(0 0 26px rgba(255,196,0,1))" }} />
        <circle cx={CX} cy={CY} r={30} fill="none" stroke="#FFC400" strokeWidth={3} opacity={0.9} />
        <circle cx={CX} cy={CY} r={46} fill="none" stroke="#FFC400" strokeWidth={2.5} opacity={0.55} strokeDasharray="4 10" />
      </svg>
      <div style={vignette("#0A0600")} />
    </AbsoluteFill>
  );
};

/* ---------------- neon pulse grid (P52) ---------------- */

const NeonGridMode = ({ p, step, expansions }: { p: number; step: number; expansions: number }) => {
  const CX = 640;
  const CY = 360;
  const nodes: { x: number; y: number; d: number }[] = [];
  for (let x = 0; x <= 1280; x += step) {
    for (let y = 0; y <= 720; y += step) {
      nodes.push({ x, y, d: Math.hypot(x - CX, y - CY) });
    }
  }
  const rings = [0, 1].map((i) => (((p * expansions + i * 0.5) % 1) * 820));

  return (
    <AbsoluteFill style={{ backgroundColor: "#0D0018", overflow: "hidden" }}>
      <div style={glowBlob(380, 120, 560, 480, "rgba(181,55,242,0.42)", 1, 90)} />
      <div style={glowBlob(820, 380, 420, 340, "rgba(255,43,214,0.30)", 1, 80)} />
      <div
        style={{
          position: "absolute",
          left: 190,
          top: -30,
          width: 900,
          height: 780,
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(181,55,242,0.20) 0%, rgba(150,40,220,0.08) 55%, rgba(0,0,0,0) 75%)",
          filter: "blur(40px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          inset: 0,
          maskImage: "radial-gradient(ellipse 90% 85% at 50% 50%, black 55%, transparent 98%)",
          WebkitMaskImage: "radial-gradient(ellipse 90% 85% at 50% 50%, black 55%, transparent 98%)",
        }}
      >
        <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
          {Array.from({ length: Math.floor(1280 / step) + 1 }, (_, i) => (
            <line key={`v${i}`} x1={i * step} y1={0} x2={i * step} y2={720} stroke="#B537F2" strokeWidth={2.5} opacity={0.55} />
          ))}
          {Array.from({ length: Math.floor(720 / step) + 1 }, (_, i) => (
            <line key={`h${i}`} x1={0} y1={i * step} x2={1280} y2={i * step} stroke="#B537F2" strokeWidth={2.5} opacity={0.55} />
          ))}
          {rings.map((r, i) => (
            <circle key={i} cx={CX} cy={CY} r={r} fill="none" stroke="#FF2BD6" strokeWidth={4} opacity={clamp(0.85 - r / 820, 0, 0.85)} style={{ filter: "drop-shadow(0 0 10px rgba(255,43,214,0.9))" }} />
          ))}
          {nodes.map((n, i) => {
            const flare = Math.max(...rings.map((r) => Math.exp(-Math.pow((n.d - r) / 34, 2))));
            const centre = clamp(1 - n.d / 90, 0, 1);
            const lit = clamp(flare + centre, 0, 1);
            const size = 3.5 + lit * 6;
            return (
              <circle
                key={i}
                cx={n.x}
                cy={n.y}
                r={size}
                fill={lit > 0.5 ? "#FFFFFF" : "#B537F2"}
                opacity={0.55 + 0.45 * lit}
                style={lit > 0.6 ? { filter: "drop-shadow(0 0 10px rgba(255,43,214,1))" } : undefined}
              />
            );
          })}
        </svg>
      </div>
      <div style={vignette("#0D0018")} />
    </AbsoluteFill>
  );
};

/* ---------------- neon wave lines (P53) ---------------- */

type Wave = { base: number; amp: number; k: number; phase: number; green: boolean };

const NeonWaveMode = ({ p, waves }: { p: number; waves: Wave[] }) => {
  const dots = useMemo(() => {
    const rand = mulberry32(5302);
    return Array.from({ length: 6 }, (_, i) => ({
      line: (i * 2 + 1) % waves.length,
      x0: rand(),
      speed: 1 + Math.floor(rand() * 2),
    }));
  }, [waves.length]);
  const waveY = (w: Wave, x: number, pp: number) => {
    const breathe = 1 + 0.45 * Math.sin(TAU * (2 * pp) + w.phase);
    return w.base + w.amp * breathe * Math.sin(TAU * (x / 260 - w.k * pp) + w.phase);
  };
  const pathFor = (w: Wave, pp: number) => {
    let d = "";
    for (let x = 0; x <= 1280; x += 16) {
      d += `${x === 0 ? "M" : "L"} ${x} ${waveY(w, x, pp).toFixed(1)} `;
    }
    return d;
  };

  return (
    <AbsoluteFill style={{ backgroundColor: "#00100A", overflow: "hidden" }}>
      <div style={glowBlob(320, 130, 560, 440, "rgba(0,255,136,0.24)", 1, 90)} />
      <div style={glowBlob(800, 320, 460, 340, "rgba(0,229,255,0.20)", 1, 80)} />
      <div
        style={{
          position: "absolute",
          inset: 0,
          maskImage: "radial-gradient(ellipse 88% 82% at 50% 50%, black 52%, transparent 98%)",
          WebkitMaskImage: "radial-gradient(ellipse 88% 82% at 50% 50%, black 52%, transparent 98%)",
        }}
      >
        <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
          {waves.map((w, i) => {
            const d = pathFor(w, p);
            const col = w.green ? "#00FF88" : "#00E5FF";
            const pale = w.green ? "#C8FFE4" : "#B8F6FF";
            return (
              <g key={i}>
                <path d={d} fill="none" stroke={col} strokeWidth={9} opacity={0.18} strokeLinecap="round" />
                <path d={d} fill="none" stroke={pale} strokeWidth={3} strokeLinecap="round" style={{ filter: `drop-shadow(0 0 7px ${col})` }} />
              </g>
            );
          })}
          {dots.map((dt, i) => {
            const w = waves[dt.line];
            const x = ((dt.x0 + p * dt.speed) % 1) * 1280;
            const y = waveY(w, x, p);
            const col = w.green ? "#00FF88" : "#00E5FF";
            return (
              <circle key={i} cx={x} cy={y} r={5} fill="#FFFFFF" style={{ filter: `drop-shadow(0 0 12px ${col})` }} />
            );
          })}
        </svg>
      </div>
      {/* No captions: the proven "NEON WAVE" / "GREEN // CYAN" labels were
          stripped per the Dec 9 text rule (scene-naming captions). */}
      <div style={vignette("#00100A")} />
    </AbsoluteFill>
  );
};

/* ---------------- template entry ---------------- */

type NeonMode = "lines" | "trails" | "grid" | "wave";

interface NeonParams {
  mode: NeonMode;
  lines: NeonLine[];
  arms: number;
  dotsPerArm: number;
  turns: number;
  gridStep: number;
  gridExpansions: number;
  waves: Wave[];
}

const deriveParams = (seed: number, density = 1): NeonParams => {
  const rand = rngFor(seed);
  const mode = pick(rand, ["lines", "trails", "grid", "wave"] as NeonMode[]);
  const lineCount = Math.max(
    6,
    Math.min(14, Math.round(rangeInt(rand, 7, 12) * density)),
  );
  const lines: NeonLine[] = Array.from({ length: lineCount }, (_, i) => ({
    base: 80 + i * (560 / Math.max(1, lineCount - 1)) + rand() * 14,
    amp: 26 + rand() * 42,
    lambda: 300 + rand() * 220,
    k: 2 + Math.floor(rand() * 3),
    phase: rand() * TAU,
    pink: i % 2 === 0,
    width: 2.5 + rand() * 1.5,
  }));
  const waveCount = Math.max(
    8,
    Math.min(20, Math.round(rangeInt(rand, 10, 18) * density)),
  );
  const waves: Wave[] = Array.from({ length: waveCount }, (_, i) => ({
    base: 58 + i * (620 / Math.max(1, waveCount - 1)) + rand() * 8,
    amp: 16 + rand() * 18,
    k: 2 + Math.floor(rand() * 2),
    phase: rand() * TAU,
    green: i % 2 === 0,
  }));
  return {
    mode,
    lines,
    arms: pick(rand, [3, 4, 5]),
    dotsPerArm: rangeInt(rand, 70, 110),
    turns: pick(rand, [1, 2, 3]),
    gridStep: pick(rand, [64, 80, 96]),
    gridExpansions: pick(rand, [1, 2, 3]),
    waves,
  };
};

export const NeonLines: React.FC<TemplateProps> = ({ seed, density }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(
    () => deriveParams(seed, density ?? 1),
    [seed, density],
  );

  if (params.mode === "trails") {
    return <LightTrailsMode p={p} arms={params.arms} dotsPerArm={params.dotsPerArm} turns={params.turns} />;
  }
  if (params.mode === "grid") {
    return <NeonGridMode p={p} step={params.gridStep} expansions={params.gridExpansions} />;
  }
  if (params.mode === "wave") {
    return <NeonWaveMode p={p} waves={params.waves} />;
  }
  return <NeonLinesMode p={p} lines={params.lines} />;
};
