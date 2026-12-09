import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { TAU, glowBlob, mulberry32, vignette } from "./seed47";

/**
 * P49 NeonLines — pink/cyan flowing neon waves.
 * Top-seller pattern: diagonal glowing neon lines streaming across a
 * black field, bright cores with soft halos. Lines flow with whole-cycle
 * phase shifts; a radial mask fades every line before the frame edge.
 */

const BG = "#0D0010";

type Line = {
  base: number;
  amp: number;
  lambda: number;
  k: number; // whole flow cycles per loop
  phase: number;
  pink: boolean;
  width: number;
};

const LINES: Line[] = (() => {
  const rand = mulberry32(4901);
  return Array.from({ length: 9 }, (_, i) => ({
    base: 80 + i * 70 + rand() * 14,
    amp: 26 + rand() * 42,
    lambda: 300 + rand() * 220,
    k: 2 + Math.floor(rand() * 3),
    phase: rand() * TAU,
    pink: i % 2 === 0,
    width: 2.5 + rand() * 1.5,
  }));
})();

// Travelling bright dots riding the waves.
const DOTS = (() => {
  const rand = mulberry32(4902);
  return Array.from({ length: 7 }, (_, i) => ({
    line: i % LINES.length,
    x0: rand(),
    speed: 1 + Math.floor(rand() * 2),
  }));
})();

const waveY = (l: Line, x: number, p: number) =>
  l.base + l.amp * Math.sin(TAU * (x / l.lambda - l.k * p) + l.phase);

const pathFor = (l: Line, p: number) => {
  let d = "";
  for (let x = 0; x <= 1280; x += 16) {
    d += `${x === 0 ? "M" : "L"} ${x} ${waveY(l, x, p).toFixed(1)} `;
  }
  return d;
};

export const P49NeonLines: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      <div style={glowBlob(300, 140, 560, 420, "rgba(255,43,214,0.26)", 1, 90)} />
      <div style={glowBlob(780, 300, 480, 360, "rgba(0,229,255,0.22)", 1, 80)} />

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
          {LINES.map((l, i) => {
            const d = pathFor(l, p);
            const col = l.pink ? "#FF2BD6" : "#00E5FF";
            const pale = l.pink ? "#FFB3F0" : "#B8F6FF";
            return (
              <g key={i}>
                {/* halo */}
                <path d={d} fill="none" stroke={col} strokeWidth={l.width + 7} opacity={0.22} strokeLinecap="round" />
                {/* core */}
                <path
                  d={d}
                  fill="none"
                  stroke={pale}
                  strokeWidth={l.width}
                  strokeLinecap="round"
                  style={{ filter: `drop-shadow(0 0 7px ${col})` }}
                />
              </g>
            );
          })}
          {/* travelling dots */}
          {DOTS.map((dt, i) => {
            const l = LINES[dt.line];
            const x = ((dt.x0 + p * dt.speed) % 1) * 1280;
            const y = waveY(l, x, p);
            const col = l.pink ? "#FF2BD6" : "#00E5FF";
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

      <div style={{ position: "absolute", left: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 4, color: "#FF2BD6" }}>
        NEON FLOW
      </div>
      <div style={{ position: "absolute", right: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: "#00E5FF", opacity: 0.9 }}>
        PINK // CYAN
      </div>

      <div style={vignette(BG)} />
    </AbsoluteFill>
  );
};
