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
import { cycleCount, glowScale, resolveBackground, shiftHexHue, shiftRgbHue } from "./props";
import { pick, rangeInt, rngFor } from "./seed";
import type { TemplateProps } from "./types";

// Slice 22 — neon tones shifted to the hues (no hues -> the proven
// pink/cyan/gold/purple/green, exactly as before). Accent hue drives the
// first colour of each mode, secondary hue the second. Threaded through
// the four modes as `tones`.
interface NeonTones {
  pink: string; pinkPale: string; pinkRgb: string;
  cyan: string; cyanPale: string; cyanRgb: string;
  gold: string; goldLight: string; goldRgb: string; goldDimRgb: string; goldSoftRgb: string; goldFaintRgb: string;
  purple: string; purpleRgb: string; purpleDimRgb: string;
  green: string; greenPale: string; greenRgb: string;
}
const neonTones = (accentHue?: number, secondaryHue?: number): NeonTones => ({
  pink: shiftHexHue("#FF2BD6", accentHue),
  pinkPale: shiftHexHue("#FFB3F0", accentHue),
  pinkRgb: shiftRgbHue("255,43,214", accentHue),
  cyan: shiftHexHue("#00E5FF", secondaryHue),
  cyanPale: shiftHexHue("#B8F6FF", secondaryHue),
  cyanRgb: shiftRgbHue("0,229,255", secondaryHue),
  gold: shiftHexHue("#FFC400", accentHue),
  goldLight: shiftHexHue("#FFF3B0", accentHue),
  goldRgb: shiftRgbHue("255,196,0", accentHue),
  goldDimRgb: shiftRgbHue("255,140,0", accentHue),
  goldSoftRgb: shiftRgbHue("255,180,0", accentHue),
  goldFaintRgb: shiftRgbHue("255,150,0", accentHue),
  purple: shiftHexHue("#B537F2", accentHue),
  purpleRgb: shiftRgbHue("181,55,242", accentHue),
  purpleDimRgb: shiftRgbHue("150,40,220", accentHue),
  green: shiftHexHue("#00FF88", accentHue),
  greenPale: shiftHexHue("#C8FFE4", accentHue),
  greenRgb: shiftRgbHue("0,255,136", accentHue),
});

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

const NeonLinesMode = ({ p, lines, tones, gs, bg, speed }: { p: number; lines: NeonLine[]; tones: NeonTones; gs: number; bg: string; speed?: number }) => {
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
    <AbsoluteFill style={{ backgroundColor: bg, overflow: "hidden" }}>
      <div style={glowBlob(300, 140, 560, 420, `rgba(${tones.pinkRgb},${(0.26 * gs).toFixed(3)})`, 1, 90)} />
      <div style={glowBlob(780, 300, 480, 360, `rgba(${tones.cyanRgb},${(0.22 * gs).toFixed(3)})`, 1, 80)} />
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
            const col = l.pink ? tones.pink : tones.cyan;
            const pale = l.pink ? tones.pinkPale : tones.cyanPale;
            return (
              <g key={i}>
                <path d={d} fill="none" stroke={col} strokeWidth={l.width + 7} opacity={0.22} strokeLinecap="round" />
                <path d={d} fill="none" stroke={pale} strokeWidth={l.width} strokeLinecap="round" style={{ filter: `drop-shadow(0 0 7px ${col})` }} />
              </g>
            );
          })}
          {dots.map((dt, i) => {
            const l = lines[dt.line];
            const x = ((dt.x0 + p * cycleCount(dt.speed, speed)) % 1) * 1280;
            const y = waveY(l, x, p);
            const col = l.pink ? tones.pink : tones.cyan;
            return (
              <circle key={i} cx={x} cy={y} r={5} fill="#FFFFFF" style={{ filter: `drop-shadow(0 0 12px ${col})` }} />
            );
          })}
        </svg>
      </div>
      <div style={vignette(bg)} />
    </AbsoluteFill>
  );
};

/* ---------------- gold spiral light trails (P50) ---------------- */

const LightTrailsMode = ({ p, arms, dotsPerArm, turns, tones, gs, bg }: { p: number; arms: number; dotsPerArm: number; turns: number; tones: NeonTones; gs: number; bg: string }) => {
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
    <AbsoluteFill style={{ backgroundColor: bg, overflow: "hidden" }}>
      <div style={glowBlob(440, 160, 460, 420, `rgba(${tones.goldRgb},${(0.42 * gs).toFixed(3)})`, 1, 80)} />
      <div style={glowBlob(760, 380, 340, 300, `rgba(${tones.goldDimRgb},${(0.3 * gs).toFixed(3)})`, 1, 70)} />
      <div
        style={{
          position: "absolute",
          left: 190,
          top: -30,
          width: 900,
          height: 780,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${tones.goldSoftRgb},${(0.2 * gs).toFixed(3)}) 0%, rgba(${tones.goldFaintRgb},${(0.08 * gs).toFixed(3)}) 55%, rgba(0,0,0,0) 75%)`,
          filter: "blur(40px)",
        }}
      />
      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        {Array.from({ length: arms }, (_, a) => (
          <path key={a} d={spiralPath(a, rot)} fill="none" stroke={tones.gold} strokeWidth={3} opacity={0.45} />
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
                fill={isHead ? tones.goldLight : tones.gold}
                opacity={op}
                style={
                  isHead
                    ? { filter: `drop-shadow(0 0 14px rgba(${tones.goldRgb},${gs.toFixed(3)}))` }
                    : t > 0.75
                      ? { filter: `drop-shadow(0 0 6px rgba(${tones.goldRgb},${(0.8 * gs).toFixed(3)}))` }
                      : undefined
                }
              />
            );
          }),
        )}
        <circle cx={CX} cy={CY} r={18} fill={tones.goldLight} style={{ filter: `drop-shadow(0 0 26px rgba(${tones.goldRgb},${gs.toFixed(3)}))` }} />
        <circle cx={CX} cy={CY} r={30} fill="none" stroke={tones.gold} strokeWidth={3} opacity={0.9} />
        <circle cx={CX} cy={CY} r={46} fill="none" stroke={tones.gold} strokeWidth={2.5} opacity={0.55} strokeDasharray="4 10" />
      </svg>
      <div style={vignette(bg)} />
    </AbsoluteFill>
  );
};

/* ---------------- neon pulse grid (P52) ---------------- */

const NeonGridMode = ({ p, step, expansions, tones, gs, bg }: { p: number; step: number; expansions: number; tones: NeonTones; gs: number; bg: string }) => {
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
    <AbsoluteFill style={{ backgroundColor: bg, overflow: "hidden" }}>
      <div style={glowBlob(380, 120, 560, 480, `rgba(${tones.purpleRgb},${(0.42 * gs).toFixed(3)})`, 1, 90)} />
      <div style={glowBlob(820, 380, 420, 340, `rgba(${tones.pinkRgb},${(0.3 * gs).toFixed(3)})`, 1, 80)} />
      <div
        style={{
          position: "absolute",
          left: 190,
          top: -30,
          width: 900,
          height: 780,
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(${tones.purpleRgb},${(0.2 * gs).toFixed(3)}) 0%, rgba(${tones.purpleDimRgb},${(0.08 * gs).toFixed(3)}) 55%, rgba(0,0,0,0) 75%)`,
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
            <line key={`v${i}`} x1={i * step} y1={0} x2={i * step} y2={720} stroke={tones.purple} strokeWidth={2.5} opacity={0.55} />
          ))}
          {Array.from({ length: Math.floor(720 / step) + 1 }, (_, i) => (
            <line key={`h${i}`} x1={0} y1={i * step} x2={1280} y2={i * step} stroke={tones.purple} strokeWidth={2.5} opacity={0.55} />
          ))}
          {rings.map((r, i) => (
            <circle key={i} cx={CX} cy={CY} r={r} fill="none" stroke={tones.pink} strokeWidth={4} opacity={clamp(0.85 - r / 820, 0, 0.85)} style={{ filter: `drop-shadow(0 0 10px rgba(${tones.pinkRgb},${(0.9 * gs).toFixed(3)}))` }} />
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
                fill={lit > 0.5 ? "#FFFFFF" : tones.purple}
                opacity={0.55 + 0.45 * lit}
                style={lit > 0.6 ? { filter: `drop-shadow(0 0 10px rgba(${tones.pinkRgb},${gs.toFixed(3)}))` } : undefined}
              />
            );
          })}
        </svg>
      </div>
      <div style={vignette(bg)} />
    </AbsoluteFill>
  );
};

/* ---------------- neon wave lines (P53) ---------------- */

type Wave = { base: number; amp: number; k: number; phase: number; green: boolean };

const NeonWaveMode = ({ p, waves, tones, gs, bg, speed }: { p: number; waves: Wave[]; tones: NeonTones; gs: number; bg: string; speed?: number }) => {
  const dots = useMemo(() => {
    const rand = mulberry32(5302);
    return Array.from({ length: 6 }, (_, i) => ({
      line: (i * 2 + 1) % waves.length,
      x0: rand(),
      speed: 1 + Math.floor(rand() * 2),
    }));
  }, [waves.length]);
  const waveY = (w: Wave, x: number, pp: number) => {
    const breathe = 1 + 0.45 * Math.sin(TAU * (cycleCount(2, speed) * pp) + w.phase);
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
    <AbsoluteFill style={{ backgroundColor: bg, overflow: "hidden" }}>
      <div style={glowBlob(320, 130, 560, 440, `rgba(${tones.greenRgb},${(0.24 * gs).toFixed(3)})`, 1, 90)} />
      <div style={glowBlob(800, 320, 460, 340, `rgba(${tones.cyanRgb},${(0.2 * gs).toFixed(3)})`, 1, 80)} />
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
            const col = w.green ? tones.green : tones.cyan;
            const pale = w.green ? tones.greenPale : tones.cyanPale;
            return (
              <g key={i}>
                <path d={d} fill="none" stroke={col} strokeWidth={9} opacity={0.18} strokeLinecap="round" />
                <path d={d} fill="none" stroke={pale} strokeWidth={3} strokeLinecap="round" style={{ filter: `drop-shadow(0 0 7px ${col})` }} />
              </g>
            );
          })}
          {dots.map((dt, i) => {
            const w = waves[dt.line];
            const x = ((dt.x0 + p * cycleCount(dt.speed, speed)) % 1) * 1280;
            const y = waveY(w, x, p);
            const col = w.green ? tones.green : tones.cyan;
            return (
              <circle key={i} cx={x} cy={y} r={5} fill="#FFFFFF" style={{ filter: `drop-shadow(0 0 12px ${col})` }} />
            );
          })}
        </svg>
      </div>
      {/* No captions: the proven "NEON WAVE" / "GREEN // CYAN" labels were
          stripped per the Dec 9 text rule (scene-naming captions). */}
      <div style={vignette(bg)} />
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

const deriveParams = (seed: number, density = 1, speed?: number): NeonParams => {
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
    k: cycleCount(2 + Math.floor(rand() * 3), speed),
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
    k: cycleCount(2 + Math.floor(rand() * 2), speed),
    phase: rand() * TAU,
    green: i % 2 === 0,
  }));
  return {
    mode,
    lines,
    arms: pick(rand, [3, 4, 5]),
    dotsPerArm: rangeInt(rand, 70, 110),
    turns: cycleCount(pick(rand, [1, 2, 3]), speed),
    gridStep: pick(rand, [64, 80, 96]),
    gridExpansions: cycleCount(pick(rand, [1, 2, 3]), speed),
    waves,
  };
};

export const NeonLines: React.FC<TemplateProps> = ({ seed, density, speed, accentHue, secondaryHue, background, glow }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(
    () => deriveParams(seed, density ?? 1, speed),
    [seed, density, speed],
  );

  // Slice 22 — neon tones for this render; glow strength 1 at the
  // studio default (0.45); the prompt's background wins.
  const tones = neonTones(accentHue, secondaryHue);
  const gs = glowScale(glow);
  if (params.mode === "trails") {
    return <LightTrailsMode p={p} arms={params.arms} dotsPerArm={params.dotsPerArm} turns={params.turns} tones={tones} gs={gs} bg={resolveBackground(background, "#0A0600")} />;
  }
  if (params.mode === "grid") {
    return <NeonGridMode p={p} step={params.gridStep} expansions={params.gridExpansions} tones={tones} gs={gs} bg={resolveBackground(background, "#0D0018")} />;
  }
  if (params.mode === "wave") {
    return <NeonWaveMode p={p} waves={params.waves} tones={tones} gs={gs} bg={resolveBackground(background, "#00100A")} speed={speed} />;
  }
  return <NeonLinesMode p={p} lines={params.lines} tones={tones} gs={gs} bg={resolveBackground(background, "#0D0010")} speed={speed} />;
};
