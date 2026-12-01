import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * Q8Waveform — Audio waveform gold bars, mirrored (Remotion, 2D only).
 *
 * Buyer: musicians / podcasters. Job: audio-visualizer background for
 * music & podcast videos — a podcaster drops this full-screen behind
 * their episode audio so the video reads as "playing now".
 *
 * CYCLE loop. Bars are MIRRORED above AND below a centre line (the
 * mandatory shape — a bottom-anchored row would copy batch 2's
 * equalizer bars). PULSE: amplitude breathes with 2 cycles per loop
 * (breath = 0.86 + 0.14*cos(4*pi*u), 1 at frame 0 = loop peak,
 * 0.72 at the troughs so the bars stay visible — round 3 halved the
 * swing: brightness barely moves breathe) + a travelling brightness
 * wave sweeping left -> right twice per loop with WARPED crest speed
 * (crest phase 2*u, u = p + 0.06*sin(4*pi*p)) so the frame diffs
 * follow the speed profile. Peak bar half-height 195 px.
 * Every bar's oscillation completes 2 whole cycles per loop, so
 * frame 900 = frame 0.
 *
 * One white-hot focal point: the glowing node at the centre of the
 * centre line, where the brightest bars converge. Second layer: a
 * faint oversized ghost waveform behind the main bars, phase-shifted.
 *
 * Gold only (hue 27-60). 15 s, 1280x720, 60 fps, 900 frames. Pure
 * black ground; bars span x 96..1200 and stay well clear of corners.
 */

const mulberry32 = (seed: number) => {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

const N = 900; // frames per loop
const W = 1280;
const H = 720;
const CX = 640;
const CY = 360;
const BARS = 48;
const X0 = 96;
const XSTEP = 23; // 96..1181
const BAR_W = 15;
const MAXH = 195; // max half-height of a bar (y 165..555, clear of corners)
const CYCLES = 2; // pulse cycles per loop (2.0x speed)

type Bar = { env: number; phase: number };

const buildBars = (): Bar[] => {
  const rand = mulberry32(20261208);
  const bars: Bar[] = [];
  for (let i = 0; i < BARS; i++) {
    // Smooth seeded envelope: louder in the middle, quieter at the ends,
    // with a few seeded bumps so no two bars match.
    const u = i / (BARS - 1);
    const base =
      0.45 +
      0.3 * Math.sin(Math.PI * u) +
      0.18 * Math.sin(2 * Math.PI * 3 * u + 1.2) +
      0.12 * (rand() - 0.5);
    const env = Math.max(0.15, Math.min(1, base));
    // Travelling-wave phase: 2 full waves across the row, so the
    // brightness crest sweeps left -> right.
    const phase = -2 * Math.PI * CYCLES * u;
    bars.push({ env, phase });
  }
  return bars;
};

const BARS_DATA = buildBars();

export const Q8Waveform: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N; // loop phase 0..1
  // ROUND 3 — warped loop phase (see Q1 v3): bar oscillation, crest
  // travel and breath all run on u. Round 2 proved brightness barely
  // moves breathe (1.29), so the breath swing is halved (0.28 -> 0.14).
  const u = p + 0.06 * Math.sin(4 * Math.PI * p);
  // Global breath: 2 cycles per loop, 1.0 at frame 0 (loop peak),
  // floor 0.72 so trough bars stay visible (f5s lum >= 17).
  const breath = 0.86 + 0.14 * Math.cos(4 * Math.PI * u);
  // Brightness-wave crest position: travels left -> right twice per
  // loop with warped speed (never stalls, closes the loop exactly).
  const crestU = CYCLES * u;
  const crestX = X0 + (crestU % 1) * (XSTEP * (BARS - 1));

  const heights = BARS_DATA.map((b) => {
    const osc = 0.5 + 0.5 * Math.sin(2 * Math.PI * CYCLES * u + b.phase);
    return MAXH * b.env * (0.35 + 0.65 * osc) * breath;
  });

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg width={W} height={H} viewBox="0 0 1280 720" style={{ display: "block" }}>
        <defs>
          <radialGradient id="q8NodeGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFE9A8" stopOpacity="0.6" />
            <stop offset="100%" stopColor="#FFE9A8" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="q8BarGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#FFF3C4" />
            <stop offset="45%" stopColor="#FFC832" />
            <stop offset="100%" stopColor="#E8A800" />
          </linearGradient>
        </defs>

        {/* LAYER 0 — second layer: faint oversized ghost waveform, phase-shifted */}
        <g opacity={0.1}>
          {BARS_DATA.map((b, i) => {
            const osc = 0.5 + 0.5 * Math.sin(2 * Math.PI * CYCLES * u + b.phase + Math.PI);
            const h = MAXH * 1.35 * b.env * (0.35 + 0.65 * osc) * breath;
            const x = X0 + i * XSTEP;
            return (
              <rect key={`gh-${i}`} x={x - 2} y={CY - h} width={BAR_W + 4} height={2 * h} rx={5} fill="#FFC832" />
            );
          })}
        </g>

        {/* Tight glow: blurred duplicate of the main bars (no diffuse haze) */}
        <g opacity={0.45} style={{ filter: "blur(5px)" }}>
          {heights.map((h, i) => {
            const x = X0 + i * XSTEP;
            return <rect key={`gl-${i}`} x={x} y={CY - h} width={BAR_W} height={2 * h} rx={4} fill="#FFC832" />;
          })}
        </g>

        {/* LAYER 1 — mirrored gold bars above AND below the centre line */}
        {heights.map((h, i) => {
          const x = X0 + i * XSTEP;
          const dx = (x + BAR_W / 2 - crestX) / 90;
          const bright = 0.45 + 0.55 * Math.exp(-dx * dx);
          const fill =
            bright > 0.85 ? "#FFF3C4" : bright > 0.65 ? "#FFE9A8" : "#FFC832";
          const op = 0.65 + 0.35 * bright;
          return (
            <g key={`b-${i}`} opacity={op}>
              <rect x={x} y={CY - h} width={BAR_W} height={h} rx={4} fill="url(#q8BarGrad)" />
              <rect x={x} y={CY} width={BAR_W} height={h} rx={4} fill="url(#q8BarGrad)" />
              {bright > 0.85 ? (
                <rect x={x} y={CY - h} width={BAR_W} height={2 * h} rx={4} fill={fill} fillOpacity={0.55} />
              ) : null}
            </g>
          );
        })}

        {/* LAYER 2 — centre line + white-hot focal node at its centre */}
        <rect x={80} y={CY - 2} width={1120} height={4} fill="#FFD700" opacity={0.9} />
        <rect x={80} y={CY - 1} width={1120} height={2} fill="#FFF3C4" opacity={0.7} />
        <circle cx={CX} cy={CY} r={24} fill="url(#q8NodeGlow)" opacity={0.9 * breath} />
        <circle cx={CX} cy={CY} r={10} fill="#FFFFFF" />
        <circle cx={CX} cy={CY} r={10} fill="none" stroke="#FFE9A8" strokeWidth={2} />
        <circle cx={CX} cy={CY} r={16} fill="none" stroke="#FFD700" strokeWidth={1.5} opacity={0.8 * breath} />
      </svg>
    </AbsoluteFill>
  );
};
