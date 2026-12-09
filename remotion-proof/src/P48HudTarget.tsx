import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { TAU, glowBlob, vignette } from "./seed47";

/**
 * P48 HudTarget — teal targeting reticle + scanning line.
 * Top-seller pattern: concentric target rings, crosshair, rotating
 * dashed rings, corner brackets, a horizontal scan sweeping the frame.
 * Loop: rings rotate whole turns, scan sweeps 2× per loop.
 */

const BG = "#00100C";
const CX = 640;
const CY = 360;
const TEAL = "#00FFD5";
const PALE = "#C8FFF2";

const Corner = ({ top, left }: { top?: number; left?: number }) => (
  <div
    style={{
      position: "absolute",
      top,
      left,
      right: left === undefined ? 30 : undefined,
      bottom: top === undefined ? 30 : undefined,
      width: 36,
      height: 36,
      borderTop: top !== undefined ? `3px solid ${TEAL}` : undefined,
      borderBottom: top === undefined ? `3px solid ${TEAL}` : undefined,
      borderLeft: left !== undefined ? `3px solid ${TEAL}` : undefined,
      borderRight: left === undefined ? `3px solid ${TEAL}` : undefined,
      opacity: 0.85,
    }}
  />
);

export const P48HudTarget: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Horizontal scan: 2 sweeps per loop.
  const scanY = ((p * 2 + 0.15) % 1) * 720;
  // Lock brackets breathe (whole cycles).
  const lockOp = 0.55 + 0.45 * Math.sin(TAU * 2 * p);
  // Target rings counter-rotate whole turns.
  const rotA = p * 360;
  const rotB = -p * 360;
  // Lock-on pulse ring around the centre.
  const pulse = (p * 2) % 1;

  const az = Math.round((p * 360 * 2) % 360);
  const el = Math.round(42 + 18 * Math.sin(TAU * 2 * p));

  return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      <div style={glowBlob(390, 130, 520, 460, "rgba(0,255,213,0.24)", 1, 80)} />
      <div style={glowBlob(820, 400, 360, 280, "rgba(0,200,180,0.18)", 1, 70)} />

      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        <defs>
          <linearGradient id="p48h" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor={TEAL} stopOpacity="0" />
            <stop offset="20%" stopColor={TEAL} stopOpacity="0.6" />
            <stop offset="80%" stopColor={TEAL} stopOpacity="0.6" />
            <stop offset="100%" stopColor={TEAL} stopOpacity="0" />
          </linearGradient>
          <linearGradient id="p48v" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={TEAL} stopOpacity="0" />
            <stop offset="20%" stopColor={TEAL} stopOpacity="0.6" />
            <stop offset="80%" stopColor={TEAL} stopOpacity="0.6" />
            <stop offset="100%" stopColor={TEAL} stopOpacity="0" />
          </linearGradient>
        </defs>

        {/* crosshair, faded at the ends */}
        <line x1={0} y1={CY} x2={1280} y2={CY} stroke="url(#p48h)" strokeWidth={2.5} />
        <line x1={CX} y1={0} x2={CX} y2={720} stroke="url(#p48v)" strokeWidth={2.5} />

        {/* target rings */}
        {[62, 118, 178, 238].map((r, i) => (
          <circle
            key={r}
            cx={CX}
            cy={CY}
            r={r}
            fill="none"
            stroke={TEAL}
            strokeWidth={i === 2 ? 3 : 2}
            opacity={i === 2 ? 0.95 : 0.6 - i * 0.07}
          />
        ))}

        {/* rotating dashed rings */}
        <g transform={`rotate(${rotA} ${CX} ${CY})`}>
          <circle cx={CX} cy={CY} r={148} fill="none" stroke={TEAL} strokeWidth={2.5} strokeDasharray="34 20" opacity={0.7} />
        </g>
        <g transform={`rotate(${rotB} ${CX} ${CY})`}>
          <circle cx={CX} cy={CY} r={208} fill="none" stroke={PALE} strokeWidth={2} strokeDasharray="6 16" opacity={0.5} />
        </g>

        {/* lock-on pulse ring */}
        <circle
          cx={CX}
          cy={CY}
          r={62 + pulse * 116}
          fill="none"
          stroke={TEAL}
          strokeWidth={2.5}
          opacity={0.7 * (1 - pulse)}
        />

        {/* lock brackets around the 178 ring */}
        <g opacity={lockOp}>
          {[
            { x: CX - 178, y: CY - 178, sx: 1, sy: 1 },
            { x: CX + 178, y: CY - 178, sx: -1, sy: 1 },
            { x: CX - 178, y: CY + 178, sx: 1, sy: -1 },
            { x: CX + 178, y: CY + 178, sx: -1, sy: -1 },
          ].map((b, i) => (
            <path
              key={i}
              d={`M ${b.x + b.sx * 44} ${b.y} L ${b.x} ${b.y} L ${b.x} ${b.y + b.sy * 44}`}
              fill="none"
              stroke={PALE}
              strokeWidth={4}
              strokeLinecap="round"
              style={{ filter: "drop-shadow(0 0 6px rgba(0,255,213,0.9))" }}
            />
          ))}
        </g>

        {/* centre cross + dot */}
        <line x1={CX - 26} y1={CY} x2={CX + 26} y2={CY} stroke={PALE} strokeWidth={3} />
        <line x1={CX} y1={CY - 26} x2={CX} y2={CY + 26} stroke={PALE} strokeWidth={3} />
        <circle cx={CX} cy={CY} r={8} fill={PALE} style={{ filter: "drop-shadow(0 0 10px rgba(0,255,213,1))" }} />
      </svg>

      {/* scanning line */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: scanY,
          width: 1280,
          height: 3,
          background:
            "linear-gradient(90deg, rgba(0,255,213,0) 0%, rgba(0,255,213,0.9) 25%, rgba(200,255,242,0.9) 75%, rgba(0,255,213,0) 100%)",
          boxShadow: "0 0 18px 4px rgba(0,255,213,0.5)",
          opacity: 0.8,
        }}
      />

      <Corner top={30} left={30} />
      <Corner top={30} />
      <Corner left={30} />
      <Corner />

      {/* readouts */}
      <div style={{ position: "absolute", left: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 4, color: TEAL }}>
        TGT LOCK
      </div>
      <div style={{ position: "absolute", right: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: PALE, opacity: 0.9 }}>
        AZ {az.toString().padStart(3, "0")}°
      </div>
      <div style={{ position: "absolute", left: 44, bottom: 32, fontFamily: "monospace", fontSize: 17, letterSpacing: 2, color: TEAL, opacity: 0.8 }}>
        EL {el}° // RNG 1.2 KM
      </div>
      <div style={{ position: "absolute", right: 44, bottom: 32, fontFamily: "monospace", fontSize: 17, letterSpacing: 2, color: PALE, opacity: 0.8 }}>
        TRACKING
      </div>

      <div style={vignette(BG)} />
    </AbsoluteFill>
  );
};
