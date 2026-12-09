import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { clamp, glowBlob, vignette } from "./seed47";

/**
 * P52 NeonGrid — purple grid with expanding pulse rings.
 * Top-seller pattern: neon grid on black, energy rings rippling out
 * from the centre, intersection nodes flaring as a ring passes.
 * Rings expand 2× per loop; node flare is a Gaussian band on the ring.
 */

const BG = "#0D0018";
const STEP = 80;
const CX = 640;
const CY = 360;

// Grid intersections (static).
const NODES: { x: number; y: number; d: number }[] = (() => {
  const out: { x: number; y: number; d: number }[] = [];
  for (let x = 0; x <= 1280; x += STEP) {
    for (let y = 0; y <= 720; y += STEP) {
      out.push({ x, y, d: Math.hypot(x - CX, y - CY) });
    }
  }
  return out;
})();

export const P52NeonGrid: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Two rings, offset by half a cycle, 2 expansions per loop.
  const rings = [((p * 2) % 1) * 820, (((p * 2 + 0.5) % 1) * 820)];

  return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      <div style={glowBlob(380, 120, 560, 480, "rgba(181,55,242,0.42)", 1, 90)} />
      <div style={glowBlob(820, 380, 420, 340, "rgba(255,43,214,0.30)", 1, 80)} />
      {/* broad purple wash so the field is never near-black */}
      <div
        style={{
          position: "absolute",
          left: 190,
          top: -30,
          width: 900,
          height: 780,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(181,55,242,0.20) 0%, rgba(150,40,220,0.08) 55%, rgba(0,0,0,0) 75%)",
          filter: "blur(40px)",
        }}
      />

      <div
        style={{
          position: "absolute",
          inset: 0,
          maskImage:
            "radial-gradient(ellipse 90% 85% at 50% 50%, black 55%, transparent 98%)",
          WebkitMaskImage:
            "radial-gradient(ellipse 90% 85% at 50% 50%, black 55%, transparent 98%)",
        }}
      >
        <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
          {/* grid lines */}
          {Array.from({ length: 17 }, (_, i) => (
            <line key={`v${i}`} x1={i * STEP} y1={0} x2={i * STEP} y2={720} stroke="#B537F2" strokeWidth={2.5} opacity={0.55} />
          ))}
          {Array.from({ length: 10 }, (_, i) => (
            <line key={`h${i}`} x1={0} y1={i * STEP} x2={1280} y2={i * STEP} stroke="#B537F2" strokeWidth={2.5} opacity={0.55} />
          ))}

          {/* expanding pulse rings */}
          {rings.map((r, i) => (
            <circle
              key={i}
              cx={CX}
              cy={CY}
              r={r}
              fill="none"
              stroke="#FF2BD6"
              strokeWidth={4}
              opacity={clamp(0.85 - r / 820, 0, 0.85)}
              style={{ filter: "drop-shadow(0 0 10px rgba(255,43,214,0.9))" }}
            />
          ))}

          {/* nodes flare as a ring passes */}
          {NODES.map((n, i) => {
            const flare = Math.max(
              ...rings.map((r) => Math.exp(-Math.pow((n.d - r) / 34, 2))),
            );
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
                style={
                  lit > 0.6
                    ? { filter: "drop-shadow(0 0 10px rgba(255,43,214,1))" }
                    : undefined
                }
              />
            );
          })}
        </svg>
      </div>

      <div style={{ position: "absolute", left: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 4, color: "#C77DFF" }}>
        NEON GRID
      </div>
      <div style={{ position: "absolute", right: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: "#FF2BD6", opacity: 0.9 }}>
        PULSE // PURPLE
      </div>

      <div style={vignette(BG)} />
    </AbsoluteFill>
  );
};
