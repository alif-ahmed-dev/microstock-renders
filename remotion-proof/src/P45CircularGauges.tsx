import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { TAU, arcPath, glowBlob, polar, vignette } from "./seed47";

/**
 * P45 CircularGauges — cyan HUD gauges, hero centre + two side gauges.
 * Top-seller pattern: dark field, crisp rings, tick marks, sweeping
 * needles, digital readouts. Needles breathe on whole-cycle sines.
 * Loop: every value is a pure function of p; frame 600 == frame 0.
 */

const BG = "#000A12";
const CYAN = "#00E5FF";
const PALE = "#B8F6FF";

type GaugeProps = {
  cx: number;
  cy: number;
  r: number;
  label: string;
  value: number; // 0..1
  phase: number; // needle wobble phase (whole cycles via p)
  p: number;
  hero?: boolean;
};

const Gauge = ({ cx, cy, r, label, value, phase, p, hero }: GaugeProps) => {
  const start = -225;
  const end = start + 270 * value;
  const needleDeg = start + 270 * value;
  const tip = polar(cx, cy, r - 26, needleDeg);
  const wobble = Math.sin(TAU * 2 * p + phase) * 0.5;
  const ticks = Array.from({ length: hero ? 48 : 32 }, (_, i) => i);
  return (
    <g>
      {/* outer rings */}
      <circle cx={cx} cy={cy} r={r} fill="none" stroke={CYAN} strokeWidth={hero ? 3 : 2.5} opacity={0.9} />
      <circle cx={cx} cy={cy} r={r - 14} fill="none" stroke={CYAN} strokeWidth={2} opacity={0.35} />
      {/* ticks */}
      {ticks.map((i) => {
        const deg = -225 + (270 * i) / (ticks.length - 1);
        const a = polar(cx, cy, r - 4, deg);
        const b = polar(cx, cy, r - (i % 4 === 0 ? 20 : 12), deg);
        return (
          <line
            key={i}
            x1={a.x}
            y1={a.y}
            x2={b.x}
            y2={b.y}
            stroke={CYAN}
            strokeWidth={i % 4 === 0 ? 3 : 2}
            opacity={i % 4 === 0 ? 0.95 : 0.5}
          />
        );
      })}
      {/* value arc */}
      <path
        d={arcPath(cx, cy, r - 30, start, end)}
        fill="none"
        stroke={CYAN}
        strokeWidth={hero ? 10 : 7}
        strokeLinecap="round"
        opacity={0.95}
        style={{ filter: "drop-shadow(0 0 8px rgba(0,229,255,0.8))" }}
      />
      {/* needle */}
      <line
        x1={cx}
        y1={cy}
        x2={tip.x}
        y2={tip.y}
        stroke={PALE}
        strokeWidth={hero ? 5 : 4}
        strokeLinecap="round"
      />
      {/* hub */}
      <circle cx={cx} cy={cy} r={hero ? 16 : 11} fill="#000A12" stroke={CYAN} strokeWidth={3} />
      <circle cx={cx} cy={cy} r={hero ? 6 : 4} fill={PALE} />
      {/* wobble marker dot on the arc */}
      <circle
        cx={polar(cx, cy, r - 30, needleDeg + wobble * 8).x}
        cy={polar(cx, cy, r - 30, needleDeg + wobble * 8).y}
        r={hero ? 7 : 5}
        fill={PALE}
      />
      {/* readout — BELOW the ring (v2 fix): the number used to sit inside
          the gauge face at cy+0.52r, exactly on the needle path at low
          values (needle crossed "20") and on the arc radius (arc struck
          through "PRESSURE"/"FLOW"). Below the ring the needle (reach
          r-26) and arc (radius r-30) can never reach the text. Hero sits
          52px below so it also clears the rotating dashed rings (r 222/240). */}
      <text
        x={cx}
        y={cy + r + (hero ? 52 : 26)}
        textAnchor="middle"
        fontFamily="monospace"
        fontSize={hero ? 46 : 30}
        fontWeight={700}
        fill={PALE}
      >
        {Math.round(value * 100)}
      </text>
      <text
        x={cx}
        y={cy + r + (hero ? 52 : 26) + (hero ? 36 : 28)}
        textAnchor="middle"
        fontFamily="monospace"
        fontSize={hero ? 17 : 13}
        letterSpacing={4}
        fill={CYAN}
        opacity={0.85}
      >
        {label}
      </text>
    </g>
  );
};

export const P45CircularGauges: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

const vHero = 0.58 + 0.3 * Math.sin(TAU * 2 * p);
  const vLeft = 0.5 + 0.32 * Math.sin(TAU * 3 * p + 1.2);
  const vRight = 0.62 + 0.28 * Math.sin(TAU * 5 * p + 2.4);

return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      <div style={glowBlob(340, 110, 620, 500, "rgba(0,229,255,0.26)", 1, 80)} />
      <div style={glowBlob(880, 380, 360, 280, "rgba(0,180,255,0.20)", 1, 70)} />

<svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        {/* rotating dashed ring around the hero gauge */}
        <g transform={`rotate(${p * 360} 640 330)`}>
          <circle
            cx={640}
            cy={330}
            r={222}
            fill="none"
            stroke={CYAN}
            strokeWidth={2.5}
            strokeDasharray="30 20"
            opacity={0.55}
          />
        </g>
        <g transform={`rotate(${-p * 360} 640 330)`}>
          <circle
            cx={640}
            cy={330}
            r={240}
            fill="none"
            stroke={CYAN}
            strokeWidth={2}
            strokeDasharray="4 14"
            opacity={0.4}
          />
        </g>

<Gauge cx={640} cy={330} r={196} label="CORE OUTPUT" value={vHero} phase={0} p={p} hero />
        <Gauge cx={215} cy={380} r={112} label="FLOW" value={vLeft} phase={1.2} p={p} />
        <Gauge cx={1065} cy={380} r={112} label="PRESSURE" value={vRight} phase={2.4} p={p} />

{/* connector lines from side gauges to hero */}
        <line x1={330} y1={380} x2={430} y2={345} stroke={CYAN} strokeWidth={2} opacity={0.4} />
        <line x1={950} y1={380} x2={850} y2={345} stroke={CYAN} strokeWidth={2} opacity={0.4} />
      </svg>

{/* header / footer labels */}
            <div style={{ position: "absolute", right: 40, top: 32, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: PALE, opacity: 0.85 }}>
        SYS NOMINAL
      </div>
      <div style={{ position: "absolute", left: 40, bottom: 30, fontFamily: "monospace", fontSize: 17, letterSpacing: 2, color: CYAN, opacity: 0.7 }}>
        CH-01 {Math.round(vLeft * 100)}% &nbsp; CH-02 {Math.round(vRight * 100)}%
      </div>

<div style={vignette(BG)} />
    </AbsoluteFill>
  );
};
