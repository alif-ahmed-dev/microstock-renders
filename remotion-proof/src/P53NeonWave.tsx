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

      <div style={{ position: "absolute", left: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 4, color: "#00FF88" }}>
        NEON WAVE
      </div>
      <div style={{ position: "absolute", right: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: "#00E5FF", opacity: 0.9 }}>
        GREEN // CYAN
      </div>

      <div style={vignette(BG)} />
    </AbsoluteFill>
  );
};
