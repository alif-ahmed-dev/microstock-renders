import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { clamp, glowBlob, ramp, vignette } from "./seed47";

/**
 * P51 Honeycomb — teal hex grid with a radiating pulse wave.
 * Top-seller pattern: dark hexagons, glowing neon light travelling
 * across the surface. Pulse front expands 3× per loop; hexes light up
 * as the front passes, then cool back down. Centre hex stays lit.
 */

const BG = "#00100E";
const S = 52; // hex circumradius
const DX = Math.sqrt(3) * S; // horizontal spacing
const DY = 1.5 * S; // vertical spacing

const hexPoints = (cx: number, cy: number, r: number) => {
  const pts: string[] = [];
  for (let i = 0; i < 6; i++) {
    const a = (Math.PI / 180) * (60 * i - 30);
    pts.push(`${(cx + r * Math.cos(a)).toFixed(1)},${(cy + r * Math.sin(a)).toFixed(1)}`);
  }
  return pts.join(" ");
};

// Build the grid once (module scope — static geometry).
type Hex = { cx: number; cy: number; d: number };
const HEXES: Hex[] = (() => {
  const out: Hex[] = [];
  let row = 0;
  for (let y = -S; y < 720 + S; y += DY, row++) {
    for (let x = -S; x < 1280 + S; x += DX) {
      const cx = x + (row % 2 === 1 ? DX / 2 : 0);
      const cy = y;
      const d = Math.hypot(cx - 640, cy - 360);
      out.push({ cx, cy, d });
    }
  }
  return out;
})();

export const P51Honeycomb: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  // Pulse front: 3 expansions per loop, max radius ~740.
  const front = ((p * 3) % 1) * 740;

  return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      <div style={glowBlob(400, 130, 500, 440, "rgba(0,255,200,0.20)", 1, 90)} />
      <div style={glowBlob(820, 400, 380, 300, "rgba(0,200,170,0.14)", 1, 70)} />

      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }}>
        {HEXES.map((h, i) => {
          // Gaussian band around the travelling front.
          const band = Math.exp(-Math.pow((h.d - front) / 55, 2));
          const centre = clamp(1 - h.d / 130, 0, 1); // hero centre stays lit
          const lit = clamp(band + centre * 0.85, 0, 1);
          // Fade hexes near the frame edges.
          const edge =
            ramp(h.cx, 0, 70) *
            ramp(1280 - h.cx, 0, 70) *
            ramp(h.cy, 0, 70) *
            ramp(720 - h.cy, 0, 70);
          const fill = lit > 0.55 ? `rgba(0,255,200,${(0.28 * lit).toFixed(2)})` : "#00231E";
          const stroke = lit > 0.55 ? "#7CFFDF" : "#00C8A0";
          return (
            <polygon
              key={i}
              points={hexPoints(h.cx, h.cy, S - 3)}
              fill={fill}
              stroke={stroke}
              strokeWidth={lit > 0.55 ? 3 : 2}
              opacity={0.35 + 0.65 * edge * (0.45 + 0.55 * lit)}
              style={
                lit > 0.7
                  ? { filter: "drop-shadow(0 0 8px rgba(0,255,200,0.8))" }
                  : undefined
              }
            />
          );
        })}
      </svg>

      <div style={{ position: "absolute", left: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 4, color: "#00FFC8" }}>
        HONEYCOMB
      </div>
      <div style={{ position: "absolute", right: 44, top: 34, fontFamily: "monospace", fontSize: 20, letterSpacing: 3, color: "#7CFFDF", opacity: 0.9 }}>
        PULSE // TEAL
      </div>

      <div style={vignette(BG)} />
    </AbsoluteFill>
  );
};
