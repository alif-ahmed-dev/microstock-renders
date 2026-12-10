// HudRadar — template port of the proven Dec 9 HUD family:
// P44RadarSweep + P45CircularGauges + P48HudTarget
// (remotion-47merge/src/P4*.tsx). Seed picks the layout mode
// (radar sweep | circular gauges | targeting reticle) and drives its
// geometry: blip count/positions, sweep cycles, gauge values, scan
// sweeps. Text rule (Dec 9): scene-naming captions are stripped
// ("RADAR // SCAN" is gone); instrument readouts that ARE the HUD
// design are kept (RNG / SWEEP / TGT / SYS NOMINAL / CH-01 / CH-02 /
// TGT LOCK / AZ / EL / RNG / TRACKING).

import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { TAU, arcPath, clamp, glowBlob, polar, vignette } from "./seed47";
import { cycleCount, glowScale, resolveBackground, shiftHexHue, shiftRgbHue } from "./props";
import { pick, range, rangeInt, rngFor } from "./seed";
import type { TemplateProps } from "./types";

// Slice 22 — HUD tones shifted to accentHue (no hue -> the proven
// greens/cyans, exactly as before). Computed in the main component and
// threaded through the three modes as `tones`.
interface HudTones {
  radar: string;
  radarPale: string;
  radarBright: string;
  radarRgb: string;
  radarDimRgb: string;
  cyan: string;
  cyanPale: string;
  cyanRgb: string;
  cyanDimRgb: string;
  teal: string;
  tealPale: string;
  tealRgb: string;
  tealDimRgb: string;
  tealPaleRgb: string;
}
const hudTones = (hue?: number): HudTones => ({
  radar: shiftHexHue("#00FF66", hue),
  radarPale: shiftHexHue("#7CFFB2", hue),
  radarBright: shiftHexHue("#B8FFD6", hue),
  radarRgb: shiftRgbHue("0,255,102", hue),
  radarDimRgb: shiftRgbHue("0,220,120", hue),
  cyan: shiftHexHue("#00E5FF", hue),
  cyanPale: shiftHexHue("#B8F6FF", hue),
  cyanRgb: shiftRgbHue("0,229,255", hue),
  cyanDimRgb: shiftRgbHue("0,180,255", hue),
  teal: shiftHexHue("#00FFD5", hue),
  tealPale: shiftHexHue("#C8FFF2", hue),
  tealRgb: shiftRgbHue("0,255,213", hue),
  tealDimRgb: shiftRgbHue("0,200,180", hue),
  tealPaleRgb: shiftRgbHue("200,255,242", hue),
});

/* ---------------- radar sweep (P44) ---------------- */

const RADAR_CX = 640;
const RADAR_CY = 360;
const RADAR_R = 290;

type Blip = { ang: number; r: number; size: number };

const RadarSweep = ({ p, blips, cycles, tones, gs, bg }: { p: number; blips: Blip[]; cycles: number; tones: HudTones; gs: number; bg: string }) => {
  const sweepDeg = (p * cycles * 360) % 360;
  const sweepRad = (sweepDeg * Math.PI) / 180;
  const tipX = RADAR_CX + RADAR_R * Math.cos(sweepRad);
  const tipY = RADAR_CY + RADAR_R * Math.sin(sweepRad);
  const trailRad = ((sweepDeg - 46) * Math.PI) / 180;
  const trailX = RADAR_CX + RADAR_R * Math.cos(trailRad);
  const trailY = RADAR_CY + RADAR_R * Math.sin(trailRad);
  const ringRot = -p * 360;
  const pulse = (p * cycles) % 1;
  const pulseR = 40 + pulse * (RADAR_R - 40);
  const TICKS = Array.from({ length: 60 }, (_, i) => i * 6);

  return (
    <AbsoluteFill style={{ backgroundColor: bg, overflow: "hidden" }}>
      <div style={glowBlob(380 + Math.cos(TAU * p) * 70, 130 + Math.sin(TAU * p) * 45, 560, 460, `rgba(${tones.radarRgb},${(0.3 * gs).toFixed(3)})`, 1, 80)} />
      <div style={glowBlob(820, 420, 380, 300, `rgba(${tones.radarDimRgb},${(0.2 * gs).toFixed(3)})`, 1, 70)} />
      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        <defs>
          <radialGradient id="p44sweep" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor={tones.radar} stopOpacity="0.55" />
            <stop offset="70%" stopColor={tones.radar} stopOpacity="0.18" />
            <stop offset="100%" stopColor={tones.radar} stopOpacity="0" />
          </radialGradient>
          <linearGradient id="p44fade" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor={tones.radar} stopOpacity="0" />
            <stop offset="15%" stopColor={tones.radar} stopOpacity="0.5" />
            <stop offset="85%" stopColor={tones.radar} stopOpacity="0.5" />
            <stop offset="100%" stopColor={tones.radar} stopOpacity="0" />
          </linearGradient>
        </defs>
        <line x1={0} y1={RADAR_CY} x2={1280} y2={RADAR_CY} stroke="url(#p44fade)" strokeWidth={2} />
        <line x1={RADAR_CX} y1={0} x2={RADAR_CX} y2={720} stroke="url(#p44fade)" strokeWidth={2} opacity={0.7} />
        {[72, 145, 218, 290].map((r, i) => (
          <circle key={r} cx={RADAR_CX} cy={RADAR_CY} r={r} fill="none" stroke={tones.radar} strokeWidth={i === 3 ? 3 : 2} opacity={i === 3 ? 0.9 : 0.55 - i * 0.08} />
        ))}
        {TICKS.map((deg) => {
          const rad = (deg * Math.PI) / 180;
          const major = deg % 30 === 0;
          const r1 = RADAR_R - (major ? 22 : 11);
          return (
            <line key={deg} x1={RADAR_CX + r1 * Math.cos(rad)} y1={RADAR_CY + r1 * Math.sin(rad)} x2={RADAR_CX + RADAR_R * Math.cos(rad)} y2={RADAR_CY + RADAR_R * Math.sin(rad)} stroke={tones.radar} strokeWidth={major ? 3 : 2} opacity={major ? 0.9 : 0.45} />
          );
        })}
        <g transform={`rotate(${ringRot} ${RADAR_CX} ${RADAR_CY})`}>
          <circle cx={RADAR_CX} cy={RADAR_CY} r={182} fill="none" stroke={tones.radarPale} strokeWidth={2.5} strokeDasharray="26 18" opacity={0.65} />
        </g>
        <circle cx={RADAR_CX} cy={RADAR_CY} r={pulseR} fill="none" stroke={tones.radar} strokeWidth={2.5} opacity={0.55 * (1 - pulse)} />
        <path d={`M ${RADAR_CX} ${RADAR_CY} L ${tipX.toFixed(1)} ${tipY.toFixed(1)} A ${RADAR_R} ${RADAR_R} 0 0 0 ${trailX.toFixed(1)} ${trailY.toFixed(1)} Z`} fill="url(#p44sweep)" />
        <line x1={RADAR_CX} y1={RADAR_CY} x2={tipX} y2={tipY} stroke={tones.radarBright} strokeWidth={3} strokeLinecap="round" style={{ filter: `drop-shadow(0 0 8px rgba(${tones.radarRgb},${(0.9 * gs).toFixed(3)}))` }} />
        {blips.map((b, i) => {
          const rad = (b.ang * Math.PI) / 180;
          const x = RADAR_CX + b.r * Math.cos(rad);
          const y = RADAR_CY + b.r * Math.sin(rad);
          const delta = (sweepDeg - b.ang + 360) % 360;
          const lit = clamp(1 - delta / 80, 0, 1);
          return (
            <g key={i} opacity={0.25 + 0.75 * lit}>
              <circle cx={x} cy={y} r={b.size + delta * 0.22} fill="none" stroke={tones.radarPale} strokeWidth={2} opacity={lit * 0.8} />
              <circle cx={x} cy={y} r={b.size} fill={tones.radarBright} style={{ filter: lit > 0.1 ? `drop-shadow(0 0 6px rgba(${tones.radarRgb},${gs.toFixed(3)}))` : undefined }} />
            </g>
          );
        })}
        <circle cx={RADAR_CX} cy={RADAR_CY} r={10} fill={bg} stroke={tones.radar} strokeWidth={3} />
        <circle cx={RADAR_CX} cy={RADAR_CY} r={3.5} fill={tones.radarBright} />
      </svg>
      {/* Readouts only — the "RADAR // SCAN" caption was stripped (Dec 9 text rule). */}
      <div style={{ position: "absolute", right: 34, top: 30, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: tones.radarPale, opacity: 0.85 }}>
        RNG 290
      </div>
      <div style={{ position: "absolute", left: 34, bottom: 28, fontFamily: "monospace", fontSize: 18, letterSpacing: 2, color: tones.radar, opacity: 0.7 }}>
        SWEEP {Math.round(sweepDeg).toString().padStart(3, "0")}°
      </div>
      <div style={{ position: "absolute", right: 34, bottom: 28, fontFamily: "monospace", fontSize: 18, letterSpacing: 2, color: tones.radarPale, opacity: 0.7 }}>
        TGT {String(blips.length).padStart(2, "0")}
      </div>
      <div style={vignette(bg)} />
    </AbsoluteFill>
  );
};

/* ---------------- circular gauges (P45) ---------------- */


type GaugeProps = {
  cx: number;
  cy: number;
  r: number;
  label: string;
  value: number; // 0..1
  phase: number;
  p: number;
  hero?: boolean;
};

const Gauge = ({ cx, cy, r, label, value, phase, p, hero, tones, gs, bg, speed }: GaugeProps & { tones: HudTones; gs: number; bg: string; speed?: number }) => {
  const start = -225;
  const end = start + 270 * value;
  const needleDeg = start + 270 * value;
  const tip = polar(cx, cy, r - 26, needleDeg);
  const wobble = Math.sin(TAU * cycleCount(2, speed) * p + phase) * 0.5;
  const ticks = Array.from({ length: hero ? 48 : 32 }, (_, i) => i);
  return (
    <g>
      <circle cx={cx} cy={cy} r={r} fill="none" stroke={tones.cyan} strokeWidth={hero ? 3 : 2.5} opacity={0.9} />
      <circle cx={cx} cy={cy} r={r - 14} fill="none" stroke={tones.cyan} strokeWidth={2} opacity={0.35} />
      {ticks.map((i) => {
        const deg = -225 + (270 * i) / (ticks.length - 1);
        const a = polar(cx, cy, r - 4, deg);
        const b = polar(cx, cy, r - (i % 4 === 0 ? 20 : 12), deg);
        return (
          <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke={tones.cyan} strokeWidth={i % 4 === 0 ? 3 : 2} opacity={i % 4 === 0 ? 0.95 : 0.5} />
        );
      })}
      <path d={arcPath(cx, cy, r - 30, start, end)} fill="none" stroke={tones.cyan} strokeWidth={hero ? 10 : 7} strokeLinecap="round" opacity={0.95} style={{ filter: `drop-shadow(0 0 8px rgba(${tones.cyanRgb},${(0.8 * gs).toFixed(3)}))` }} />
      <line x1={cx} y1={cy} x2={tip.x} y2={tip.y} stroke={tones.cyanPale} strokeWidth={hero ? 5 : 4} strokeLinecap="round" />
      <circle cx={cx} cy={cy} r={hero ? 16 : 11} fill={bg} stroke={tones.cyan} strokeWidth={3} />
      <circle cx={cx} cy={cy} r={hero ? 6 : 4} fill={tones.cyanPale} />
      <circle cx={polar(cx, cy, r - 30, needleDeg + wobble * 8).x} cy={polar(cx, cy, r - 30, needleDeg + wobble * 8).y} r={hero ? 7 : 5} fill={tones.cyanPale} />
      {/* Readout BELOW the ring (v2 fix): needle/arc can never cross the text. */}
      <text x={cx} y={cy + r + (hero ? 52 : 26)} textAnchor="middle" fontFamily="monospace" fontSize={hero ? 46 : 30} fontWeight={700} fill={tones.cyanPale}>
        {Math.round(value * 100)}
      </text>
      <text x={cx} y={cy + r + (hero ? 52 : 26) + (hero ? 36 : 28)} textAnchor="middle" fontFamily="monospace" fontSize={hero ? 17 : 13} letterSpacing={4} fill={tones.cyan} opacity={0.85}>
        {label}
      </text>
    </g>
  );
};

const CircularGauges = ({ p, values, tones, gs, bg, speed }: { p: number; values: [number, number, number]; tones: HudTones; gs: number; bg: string; speed?: number }) => {
  const [vHero, vLeft, vRight] = values;
  return (
    <AbsoluteFill style={{ backgroundColor: bg, overflow: "hidden" }}>
      <div style={glowBlob(340, 110, 620, 500, `rgba(${tones.cyanRgb},${(0.26 * gs).toFixed(3)})`, 1, 80)} />
      <div style={glowBlob(880, 380, 360, 280, `rgba(${tones.cyanDimRgb},${(0.2 * gs).toFixed(3)})`, 1, 70)} />
      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        <g transform={`rotate(${p * 360} 640 330)`}>
          <circle cx={640} cy={330} r={222} fill="none" stroke={tones.cyan} strokeWidth={2.5} strokeDasharray="30 20" opacity={0.55} />
        </g>
        <g transform={`rotate(${-p * 360} 640 330)`}>
          <circle cx={640} cy={330} r={240} fill="none" stroke={tones.cyan} strokeWidth={2} strokeDasharray="4 14" opacity={0.4} />
        </g>
        <Gauge cx={640} cy={330} r={196} label="CORE OUTPUT" value={vHero} phase={0} p={p} hero tones={tones} gs={gs} bg={bg} speed={speed} />
        <Gauge cx={215} cy={380} r={112} label="FLOW" value={vLeft} phase={1.2} p={p} tones={tones} gs={gs} bg={bg} speed={speed} />
        <Gauge cx={1065} cy={380} r={112} label="PRESSURE" value={vRight} phase={2.4} p={p} tones={tones} gs={gs} bg={bg} speed={speed} />
        <line x1={330} y1={380} x2={430} y2={345} stroke={tones.cyan} strokeWidth={2} opacity={0.4} />
        <line x1={950} y1={380} x2={850} y2={345} stroke={tones.cyan} strokeWidth={2} opacity={0.4} />
      </svg>
      <div style={{ position: "absolute", right: 40, top: 32, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: tones.cyanPale, opacity: 0.85 }}>
        SYS NOMINAL
      </div>
      <div style={{ position: "absolute", left: 40, bottom: 30, fontFamily: "monospace", fontSize: 17, letterSpacing: 2, color: tones.cyan, opacity: 0.7 }}>
        CH-01 {Math.round(vLeft * 100)}% &nbsp; CH-02 {Math.round(vRight * 100)}%
      </div>
      <div style={vignette(bg)} />
    </AbsoluteFill>
  );
};

/* ---------------- targeting reticle (P48) ---------------- */


const TargetCorner = ({ top, left, teal }: { top?: number; left?: number; teal: string }) => (
  <div
    style={{
      position: "absolute",
      top,
      left,
      right: left === undefined ? 30 : undefined,
      bottom: top === undefined ? 30 : undefined,
      width: 36,
      height: 36,
      borderTop: top !== undefined ? `3px solid ${teal}` : undefined,
      borderBottom: top === undefined ? `3px solid ${teal}` : undefined,
      borderLeft: left !== undefined ? `3px solid ${teal}` : undefined,
      borderRight: left === undefined ? `3px solid ${teal}` : undefined,
      opacity: 0.85,
    }}
  />
);

const HudTarget = ({ p, scanSweeps, tones, gs, bg, speed }: { p: number; scanSweeps: number; tones: HudTones; gs: number; bg: string; speed?: number }) => {
  const scanY = ((p * scanSweeps + 0.15) % 1) * 720;
  const lockOp = 0.55 + 0.45 * Math.sin(TAU * cycleCount(2, speed) * p);
  const rotA = p * 360;
  const rotB = -p * 360;
  const pulse = (p * scanSweeps) % 1;
  const az = Math.round((p * 360 * scanSweeps) % 360);
  const el = Math.round(42 + 18 * Math.sin(TAU * cycleCount(2, speed) * p));
  const CX = 640;
  const CY = 360;

  return (
    <AbsoluteFill style={{ backgroundColor: bg, overflow: "hidden" }}>
      <div style={glowBlob(390, 130, 520, 460, `rgba(${tones.tealRgb},${(0.24 * gs).toFixed(3)})`, 1, 80)} />
      <div style={glowBlob(820, 400, 360, 280, `rgba(${tones.tealDimRgb},${(0.18 * gs).toFixed(3)})`, 1, 70)} />
      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        <defs>
          <linearGradient id="p48h" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor={tones.teal} stopOpacity="0" />
            <stop offset="20%" stopColor={tones.teal} stopOpacity="0.6" />
            <stop offset="80%" stopColor={tones.teal} stopOpacity="0.6" />
            <stop offset="100%" stopColor={tones.teal} stopOpacity="0" />
          </linearGradient>
          <linearGradient id="p48v" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={tones.teal} stopOpacity="0" />
            <stop offset="20%" stopColor={tones.teal} stopOpacity="0.6" />
            <stop offset="80%" stopColor={tones.teal} stopOpacity="0.6" />
            <stop offset="100%" stopColor={tones.teal} stopOpacity="0" />
          </linearGradient>
        </defs>
        <line x1={0} y1={CY} x2={1280} y2={CY} stroke="url(#p48h)" strokeWidth={2.5} />
        <line x1={CX} y1={0} x2={CX} y2={720} stroke="url(#p48v)" strokeWidth={2.5} />
        {[62, 118, 178, 238].map((r, i) => (
          <circle key={r} cx={CX} cy={CY} r={r} fill="none" stroke={tones.teal} strokeWidth={i === 2 ? 3 : 2} opacity={i === 2 ? 0.95 : 0.6 - i * 0.07} />
        ))}
        <g transform={`rotate(${rotA} ${CX} ${CY})`}>
          <circle cx={CX} cy={CY} r={148} fill="none" stroke={tones.teal} strokeWidth={2.5} strokeDasharray="34 20" opacity={0.7} />
        </g>
        <g transform={`rotate(${rotB} ${CX} ${CY})`}>
          <circle cx={CX} cy={CY} r={208} fill="none" stroke={tones.tealPale} strokeWidth={2} strokeDasharray="6 16" opacity={0.5} />
        </g>
        <circle cx={CX} cy={CY} r={62 + pulse * 116} fill="none" stroke={tones.teal} strokeWidth={2.5} opacity={0.7 * (1 - pulse)} />
        <g opacity={lockOp}>
          {[
            { x: CX - 178, y: CY - 178, sx: 1, sy: 1 },
            { x: CX + 178, y: CY - 178, sx: -1, sy: 1 },
            { x: CX - 178, y: CY + 178, sx: 1, sy: -1 },
            { x: CX + 178, y: CY + 178, sx: -1, sy: -1 },
          ].map((b, i) => (
            <path key={i} d={`M ${b.x + b.sx * 44} ${b.y} L ${b.x} ${b.y} L ${b.x} ${b.y + b.sy * 44}`} fill="none" stroke={tones.tealPale} strokeWidth={4} strokeLinecap="round" style={{ filter: `drop-shadow(0 0 6px rgba(${tones.tealRgb},${(0.9 * gs).toFixed(3)}))` }} />
          ))}
        </g>
        <line x1={CX - 26} y1={CY} x2={CX + 26} y2={CY} stroke={tones.tealPale} strokeWidth={3} />
        <line x1={CX} y1={CY - 26} x2={CX} y2={CY + 26} stroke={tones.tealPale} strokeWidth={3} />
        <circle cx={CX} cy={CY} r={8} fill={tones.tealPale} style={{ filter: `drop-shadow(0 0 10px rgba(${tones.tealRgb},${gs.toFixed(3)}))` }} />
      </svg>
      <div
        style={{
          position: "absolute",
          left: 0,
          top: scanY,
          width: 1280,
          height: 3,
          background: `linear-gradient(90deg, rgba(${tones.tealRgb},0) 0%, rgba(${tones.tealRgb},0.9) 25%, rgba(${tones.tealPaleRgb},0.9) 75%, rgba(${tones.tealRgb},0) 100%)`,
          boxShadow: `0 0 18px 4px rgba(${tones.tealRgb},${(0.5 * gs).toFixed(3)})`,
          opacity: 0.8,
        }}
      />
      <TargetCorner top={30} left={30} teal={tones.teal} />
      <TargetCorner top={30} teal={tones.teal} />
      <TargetCorner left={30} teal={tones.teal} />
      <TargetCorner teal={tones.teal} />
      <div style={{ position: "absolute", left: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 4, color: tones.teal }}>
        TGT LOCK
      </div>
      <div style={{ position: "absolute", right: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: tones.tealPale, opacity: 0.9 }}>
        AZ {az.toString().padStart(3, "0")}°
      </div>
      <div style={{ position: "absolute", left: 44, bottom: 32, fontFamily: "monospace", fontSize: 17, letterSpacing: 2, color: tones.teal, opacity: 0.8 }}>
        EL {el}° // RNG 1.2 KM
      </div>
      <div style={{ position: "absolute", right: 44, bottom: 32, fontFamily: "monospace", fontSize: 17, letterSpacing: 2, color: tones.tealPale, opacity: 0.8 }}>
        TRACKING
      </div>
      <div style={vignette(bg)} />
    </AbsoluteFill>
  );
};

/* ---------------- template entry ---------------- */

type HudMode = "radar" | "gauges" | "target";

interface HudParams {
  mode: HudMode;
  blips: Blip[];
  sweepCycles: number;
  gaugeBase: [number, number, number];
  scanSweeps: number;
}

const deriveParams = (seed: number, density = 1, speed?: number): HudParams => {
  const rand = rngFor(seed);
  const mode = pick(rand, ["radar", "gauges", "target"] as HudMode[]);
  const blipCount = Math.max(
    5,
    Math.min(14, Math.round(rangeInt(rand, 6, 12) * density)),
  );
  const blips: Blip[] = Array.from({ length: blipCount }, () => ({
    ang: rand() * 360,
    r: 52 + rand() * 218,
    size: 4 + rand() * 4,
  }));
  return {
    mode,
    blips,
    sweepCycles: cycleCount(pick(rand, [1, 2, 3]), speed),
    gaugeBase: [
      range(rand, 0.45, 0.7),
      range(rand, 0.4, 0.65),
      range(rand, 0.5, 0.72),
    ],
    scanSweeps: cycleCount(pick(rand, [1, 2, 3]), speed),
  };
};

export const HudRadar: React.FC<TemplateProps> = ({ seed, density, speed, accentHue, background, glow }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const params = useMemo(
    () => deriveParams(seed, density ?? 1, speed),
    [seed, density, speed],
  );

  // Slice 22 — HUD tones for this render; glow strength 1 at the
  // studio default (0.45); the prompt's background wins.
  const tones = hudTones(accentHue);
  const gs = glowScale(glow);
  if (params.mode === "gauges") {
    const [b0, b1, b2] = params.gaugeBase;
    // Slice 22 — gauge value cycles are whole counts, scaled by speed.
    const values: [number, number, number] = [
      b0 + 0.3 * Math.sin(TAU * cycleCount(2, speed) * p),
      b1 + 0.32 * Math.sin(TAU * cycleCount(3, speed) * p + 1.2),
      b2 + 0.28 * Math.sin(TAU * cycleCount(5, speed) * p + 2.4),
    ];
    return <CircularGauges p={p} values={values} tones={tones} gs={gs} bg={resolveBackground(background, "#000A12")} speed={speed} />;
  }
  if (params.mode === "target") {
    return <HudTarget p={p} scanSweeps={params.scanSweeps} tones={tones} gs={gs} bg={resolveBackground(background, "#00100C")} speed={speed} />;
  }
  return <RadarSweep p={p} blips={params.blips} cycles={params.sweepCycles} tones={tones} gs={gs} bg={resolveBackground(background, "#001208")} />;
};
