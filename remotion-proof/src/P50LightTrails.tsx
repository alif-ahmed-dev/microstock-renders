import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { TAU, clamp, glowBlob, vignette } from "./seed47";

/**
 * P50 LightTrails — gold spiral light trails.
 * Top-seller pattern: glowing golden trails spiralling on black, bright
 * heads with fading tails, luxury feel. Three arms rotate 2 whole turns
 * per loop; dots along each arm fade from head to tail.
 */

const BG = "#0A0600";
const CX = 640;
const CY = 360;
const ARMS = 3;
const DOTS_PER_ARM = 90;
const THETA_MAX = 4.6 * Math.PI;

const spiralPoint = (theta: number, arm: number, rot: number) => {
  const r = 26 + (theta / THETA_MAX) * 300;
  const a = theta + (arm * TAU) / ARMS + rot;
  return { x: CX + r * Math.cos(a), y: CY + r * Math.sin(a), r };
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

export const P50LightTrails: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  const rot = TAU * 2 * p; // 2 whole turns per loop

  return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      <div style={glowBlob(440, 160, 460, 420, "rgba(255,196,0,0.42)", 1, 80)} />
      <div style={glowBlob(760, 380, 340, 300, "rgba(255,140,0,0.30)", 1, 70)} />
      {/* broad gold wash so the field is never near-black */}
      <div
        style={{
          position: "absolute",
          left: 190,
          top: -30,
          width: 900,
          height: 780,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(255,180,0,0.20) 0%, rgba(255,150,0,0.08) 55%, rgba(0,0,0,0) 75%)",
          filter: "blur(40px)",
        }}
      />

      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        {/* faint guide spirals */}
        {[0, 1, 2].map((a) => (
          <path
            key={a}
            d={spiralPath(a, rot)}
            fill="none"
            stroke="#FFC400"
            strokeWidth={3}
            opacity={0.45}
          />
        ))}

        {/* trail dots: head bright + large, tail dim + small */}
        {[0, 1, 2].map((a) =>
          Array.from({ length: DOTS_PER_ARM }, (_, i) => {
            const t = i / (DOTS_PER_ARM - 1); // 0 tail → 1 head
            const th = t * THETA_MAX;
            const pt = spiralPoint(th, a, rot);
            const size = 2 + t * 6.5;
            const op = clamp(0.12 + t * 0.95, 0, 1);
            const isHead = i >= DOTS_PER_ARM - 3;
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

        {/* centre star */}
        <circle cx={CX} cy={CY} r={18} fill="#FFF3B0" style={{ filter: "drop-shadow(0 0 26px rgba(255,196,0,1))" }} />
        <circle cx={CX} cy={CY} r={30} fill="none" stroke="#FFC400" strokeWidth={3} opacity={0.9} />
        <circle cx={CX} cy={CY} r={46} fill="none" stroke="#FFC400" strokeWidth={2.5} opacity={0.55} strokeDasharray="4 10" />
      </svg>

      <div style={{ position: "absolute", left: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 4, color: "#FFC400" }}>
        LIGHT TRAILS
      </div>
      <div style={{ position: "absolute", right: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: "#FFE082", opacity: 0.9 }}>
        GOLD SPIRAL
      </div>

      <div style={vignette(BG)} />
    </AbsoluteFill>
  );
};
