import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { TAU, clamp, glowBlob, mulberry32, vignette } from "./seed47";

/**
 * P44 RadarSweep — green radar, hero centre scope.
 * Top-seller pattern: dark green-black field, glowing sweep, concentric
 * rings + grid, target blips that flash as the sweep passes.
 * Loop: 2 sweep rotations per 10 s; frame 600 == frame 0.
 */

const CX = 640;
const CY = 360;
const R = 290;
const BG = "#001208";

type Blip = { ang: number; r: number; size: number };

const buildBlips = (): Blip[] => {
  const rand = mulberry32(4401);
  const out: Blip[] = [];
  for (let i = 0; i < 9; i++) {
    out.push({
      ang: rand() * 360,
      r: 52 + rand() * 218,
      size: 4 + rand() * 4,
    });
  }
  return out;
};
const BLIPS = buildBlips();

// 60 tick marks around the outer ring.
const TICKS = Array.from({ length: 60 }, (_, i) => i * 6);

export const P44RadarSweep: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  const sweepDeg = (p * 2 * 360) % 360; // 2 rotations / loop
  const sweepRad = (sweepDeg * Math.PI) / 180;
  const tipX = CX + R * Math.cos(sweepRad);
  const tipY = CY + R * Math.sin(sweepRad);
  // Trailing wedge edge (46 deg behind the leading line).
  const trailRad = ((sweepDeg - 46) * Math.PI) / 180;
  const trailX = CX + R * Math.cos(trailRad);
  const trailY = CY + R * Math.sin(trailRad);
  // Slow counter-rotating dashed ring.
  const ringRot = -p * 360;
  // Range pulse: expanding ring, 2 per loop, fades out.
  const pulse = (p * 2) % 1;
  const pulseR = 40 + pulse * (R - 40);

  return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      {/* moving background glow field */}
      <div
        style={glowBlob(
          380 + Math.cos(TAU * p) * 70,
          130 + Math.sin(TAU * p) * 45,
          560,
          460,
          "rgba(0,255,102,0.30)",
          1,
          80,
        )}
      />
      <div
        style={glowBlob(820, 420, 380, 300, "rgba(0,220,120,0.20)", 1, 70)}
      />

      <svg
        width={1280}
        height={720}
        style={{ position: "absolute", left: 0, top: 0 }}
      >
        <defs>
          <radialGradient id="p44sweep" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#00FF66" stopOpacity="0.55" />
            <stop offset="70%" stopColor="#00FF66" stopOpacity="0.18" />
            <stop offset="100%" stopColor="#00FF66" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="p44fade" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#00FF66" stopOpacity="0" />
            <stop offset="15%" stopColor="#00FF66" stopOpacity="0.5" />
            <stop offset="85%" stopColor="#00FF66" stopOpacity="0.5" />
            <stop offset="100%" stopColor="#00FF66" stopOpacity="0" />
          </linearGradient>
        </defs>

        {/* crosshair lines, faded at the ends */}
        <line x1={0} y1={CY} x2={1280} y2={CY} stroke="url(#p44fade)" strokeWidth={2} />
        <line x1={CX} y1={0} x2={CX} y2={720} stroke="url(#p44fade)" strokeWidth={2} opacity={0.7} />

        {/* concentric rings */}
        {[72, 145, 218, 290].map((r, i) => (
          <circle
            key={r}
            cx={CX}
            cy={CY}
            r={r}
            fill="none"
            stroke="#00FF66"
            strokeWidth={i === 3 ? 3 : 2}
            opacity={i === 3 ? 0.9 : 0.55 - i * 0.08}
          />
        ))}

        {/* tick ring */}
        {TICKS.map((deg) => {
          const rad = (deg * Math.PI) / 180;
          const major = deg % 30 === 0;
          const r1 = R - (major ? 22 : 11);
          return (
            <line
              key={deg}
              x1={CX + r1 * Math.cos(rad)}
              y1={CY + r1 * Math.sin(rad)}
              x2={CX + R * Math.cos(rad)}
              y2={CY + R * Math.sin(rad)}
              stroke="#00FF66"
              strokeWidth={major ? 3 : 2}
              opacity={major ? 0.9 : 0.45}
            />
          );
        })}

        {/* counter-rotating dashed ring */}
        <g transform={`rotate(${ringRot} ${CX} ${CY})`}>
          <circle
            cx={CX}
            cy={CY}
            r={182}
            fill="none"
            stroke="#7CFFB2"
            strokeWidth={2.5}
            strokeDasharray="26 18"
            opacity={0.65}
          />
        </g>

        {/* expanding range pulse */}
        <circle
          cx={CX}
          cy={CY}
          r={pulseR}
          fill="none"
          stroke="#00FF66"
          strokeWidth={2.5}
          opacity={0.55 * (1 - pulse)}
        />

        {/* sweep wedge + leading line */}
        <path
          d={`M ${CX} ${CY} L ${tipX.toFixed(1)} ${tipY.toFixed(1)} A ${R} ${R} 0 0 0 ${trailX.toFixed(1)} ${trailY.toFixed(1)} Z`}
          fill="url(#p44sweep)"
        />
        <line
          x1={CX}
          y1={CY}
          x2={tipX}
          y2={tipY}
          stroke="#B8FFD6"
          strokeWidth={3}
          strokeLinecap="round"
          style={{ filter: "drop-shadow(0 0 8px rgba(0,255,102,0.9))" }}
        />

        {/* blips flash as the sweep passes */}
        {BLIPS.map((b, i) => {
          const rad = (b.ang * Math.PI) / 180;
          const x = CX + b.r * Math.cos(rad);
          const y = CY + b.r * Math.sin(rad);
          const delta = (sweepDeg - b.ang + 360) % 360;
          const lit = clamp(1 - delta / 80, 0, 1);
          return (
            <g key={i} opacity={0.25 + 0.75 * lit}>
              <circle
                cx={x}
                cy={y}
                r={b.size + delta * 0.22}
                fill="none"
                stroke="#7CFFB2"
                strokeWidth={2}
                opacity={lit * 0.8}
              />
              <circle
                cx={x}
                cy={y}
                r={b.size}
                fill="#B8FFD6"
                style={{
                  filter:
                    lit > 0.1
                      ? "drop-shadow(0 0 6px rgba(0,255,102,1))"
                      : undefined,
                }}
              />
            </g>
          );
        })}

        {/* centre hub */}
        <circle cx={CX} cy={CY} r={10} fill="#001208" stroke="#00FF66" strokeWidth={3} />
        <circle cx={CX} cy={CY} r={3.5} fill="#B8FFD6" />
      </svg>

      {/* HUD labels */}
      <div
        style={{
          position: "absolute",
          left: 34,
          top: 30,
          fontFamily: "monospace",
          fontSize: 20,
          letterSpacing: 3,
          color: "#00FF66",
          opacity: 0.9,
        }}
      >
        RADAR // SCAN
      </div>
      <div
        style={{
          position: "absolute",
          right: 34,
          top: 30,
          fontFamily: "monospace",
          fontSize: 20,
          letterSpacing: 3,
          color: "#7CFFB2",
          opacity: 0.85,
        }}
      >
        RNG 290
      </div>
      <div
        style={{
          position: "absolute",
          left: 34,
          bottom: 28,
          fontFamily: "monospace",
          fontSize: 18,
          letterSpacing: 2,
          color: "#00FF66",
          opacity: 0.7,
        }}
      >
        SWEEP {Math.round(sweepDeg).toString().padStart(3, "0")}°
      </div>
      <div
        style={{
          position: "absolute",
          right: 34,
          bottom: 28,
          fontFamily: "monospace",
          fontSize: 18,
          letterSpacing: 2,
          color: "#7CFFB2",
          opacity: 0.7,
        }}
      >
        TGT 09
      </div>

      <div style={vignette(BG)} />
    </AbsoluteFill>
  );
};
