import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { TAU, clamp, mulberry32, vignette } from "./seed47";

/**
 * P47 DataTunnel — blue perspective grid floor rushing toward the viewer.
 * Top-seller pattern: dark sky, glowing horizon, grid floor with lines
 * that converge on a vanishing point and flow forward. Floor lines move
 * with whole-cycle wraps; a bottom gradient fades them before the edge.
 */

const BG = "#000814";
const HORIZON = 330;
const VP_X = 640;

type Star = { x: number; y: number; r: number; ph: number; k: number };
const STARS: Star[] = (() => {
  const rand = mulberry32(4701);
  return Array.from({ length: 70 }, () => ({
    x: rand() * 1280,
    y: rand() * (HORIZON - 40),
    r: 1 + rand() * 2,
    ph: rand() * TAU,
    k: 1 + Math.floor(rand() * 3),
  }));
})();

export const P47DataTunnel: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Floor rows: 12 rows, 2 full passes per loop.
  const rows = Array.from({ length: 12 }, (_, i) => {
    const z = (i / 12 + p * 2) % 1;
    const y = HORIZON + (720 - HORIZON) * Math.pow(z, 2.1);
    const op = clamp(z * 1.15, 0, 1) * clamp((720 - y) / 70, 0, 1);
    return { y, op, z };
  });

  // Verticals converge on the vanishing point.
  const verticals = Array.from({ length: 21 }, (_, i) => i - 10);

  // Horizon sun pulse (whole cycles).
  const sunR = 62 + 8 * Math.sin(TAU * 2 * p);
  const sunOp = 0.75 + 0.25 * Math.sin(TAU * 3 * p);

  return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      {/* sky gradient */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          width: 1280,
          height: HORIZON,
          background: "linear-gradient(180deg, #000814 0%, #001A3D 100%)",
        }}
      />
      {/* floor gradient */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: HORIZON,
          width: 1280,
          height: 720 - HORIZON,
          background: "linear-gradient(180deg, #001233 0%, #000814 100%)",
        }}
      />

      {/* stars */}
      {STARS.map((s, i) => (
        <div
          key={i}
          style={{
            position: "absolute",
            left: s.x,
            top: s.y,
            width: s.r * 2,
            height: s.r * 2,
            borderRadius: "50%",
            background: "#BFE6FF",
            opacity: 0.25 + 0.55 * (0.5 + 0.5 * Math.sin(TAU * s.k * p + s.ph)),
          }}
        />
      ))}

      {/* horizon sun */}
      <div
        style={{
          position: "absolute",
          left: VP_X - sunR,
          top: HORIZON - sunR,
          width: sunR * 2,
          height: sunR * 2,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(120,220,255,0.95) 0%, rgba(0,166,255,0.55) 45%, rgba(0,166,255,0) 70%)",
          opacity: sunOp,
          filter: "blur(6px)",
        }}
      />
      {/* horizon line */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: HORIZON - 2,
          width: 1280,
          height: 4,
          background:
            "linear-gradient(90deg, rgba(0,166,255,0) 0%, rgba(120,220,255,0.95) 50%, rgba(0,166,255,0) 100%)",
          boxShadow: "0 0 24px 6px rgba(0,166,255,0.55)",
        }}
      />

      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        {/* vertical converging lines */}
        {verticals.map((k) => {
          const xb = VP_X + k * 150;
          return (
            <line
              key={k}
              x1={VP_X}
              y1={HORIZON}
              x2={xb}
              y2={720}
              stroke="#00A6FF"
              strokeWidth={2.5}
              opacity={k === 0 ? 0.7 : 0.5}
            />
          );
        })}
        {/* moving horizontal rows */}
        {rows.map((r, i) => (
          <line
            key={i}
            x1={0}
            y1={r.y}
            x2={1280}
            y2={r.y}
            stroke="#00BFFF"
            strokeWidth={2.5}
            opacity={r.op * 0.85}
            style={{ filter: "drop-shadow(0 0 6px rgba(0,166,255,0.7))" }}
          />
        ))}
      </svg>

      {/* bottom fade: floor lines dissolve before the frame edge */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 600,
          width: 1280,
          height: 120,
          background: `linear-gradient(180deg, rgba(0,8,20,0) 0%, ${BG} 100%)`,
        }}
      />
      {/* side fades for the verticals */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: HORIZON,
          width: 120,
          height: 720 - HORIZON,
          background: `linear-gradient(90deg, ${BG} 0%, rgba(0,8,20,0) 100%)`,
        }}
      />
      <div
        style={{
          position: "absolute",
          right: 0,
          top: HORIZON,
          width: 120,
          height: 720 - HORIZON,
          background: `linear-gradient(270deg, ${BG} 0%, rgba(0,8,20,0) 100%)`,
        }}
      />

      {/* HUD labels */}
      <div style={{ position: "absolute", left: 40, top: 32, fontFamily: "monospace", fontSize: 20, letterSpacing: 4, color: "#00BFFF" }}>
        DATA TUNNEL
      </div>
      <div style={{ position: "absolute", right: 40, top: 32, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: "#7DD8FF", opacity: 0.9 }}>
        GRID // FLOW
      </div>
      <div style={{ position: "absolute", left: 40, bottom: 28, fontFamily: "monospace", fontSize: 17, letterSpacing: 2, color: "#00BFFF", opacity: 0.75 }}>
        VEL {Math.round(120 + 40 * Math.sin(TAU * 2 * p))} KM/H
      </div>

      <div style={vignette(BG)} />
    </AbsoluteFill>
  );
};
