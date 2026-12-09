import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { TAU, clamp, glowBlob, ramp, vignette } from "./seed47";

/**
 * P46 Equalizer — purple/cyan audio spectrum bars.
 * Top-seller pattern: dense glowing bars on a near-black field, bright
 * caps, mirrored reflection below the baseline. Bar heights are sums of
 * whole-cycle sines per column, so the loop is seamless.
 */

const BG = "#0A0014";
const N = 48;
const BAR_W = 16;
const GAP = (1280 - N * BAR_W) / (N + 1);
const BASE_Y = 540;
const MAX_H = 380;

export const P46Equalizer: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

// Global pulse: whole-cycle breathing of the whole field.
  const pulse = 0.9 + 0.1 * Math.sin(TAU * 2 * p);

const bars = Array.from({ length: N }, (_, i) => {
    const h01 = clamp(
      0.52 +
        0.34 * Math.sin(TAU * (3 * p + i * 0.13)) +
        0.16 * Math.sin(TAU * (7 * p - i * 0.071)),
      0.08,
      1,
    );
    const x = GAP + i * (BAR_W + GAP);
    const h = h01 * MAX_H * pulse;
    // Fade bars out toward the left/right edges — never hard-clip.
    const edge = ramp(x, 0, 130) * ramp(1280 - x - BAR_W, 0, 130);
    const cyan = i % 5 === 0; // every 5th bar is the cyan accent
    return { x, h, edge, cyan };
  });

// Scanline sweeping down the bars, 2 sweeps per loop.
  const scanY = 120 + ((p * 2 + 0.2) % 1) * 460;

return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      <div style={glowBlob(330, 120, 640, 460, "rgba(181,55,242,0.30)", 1, 90)} />
      <div style={glowBlob(820, 300, 420, 320, "rgba(0,229,255,0.20)", 1, 80)} />

{/* bars */}
      {bars.map((b, i) => (
        <div key={i}>
          <div
            style={{
              position: "absolute",
              left: b.x,
              top: BASE_Y - b.h,
              width: BAR_W,
              height: b.h,
              background: b.cyan
                ? "linear-gradient(180deg, #7DF9FF 0%, #00E5FF 45%, #7B2FF7 100%)"
                : "linear-gradient(180deg, #E0AFFF 0%, #B537F2 45%, #5B21B6 100%)",
              borderRadius: 3,
              opacity: 0.55 + 0.45 * b.edge,
              boxShadow: b.cyan
                ? "0 0 14px rgba(0,229,255,0.55)"
                : "0 0 12px rgba(181,55,242,0.5)",
            }}
          />
          {/* bright cap */}
          <div
            style={{
              position: "absolute",
              left: b.x - 1,
              top: BASE_Y - b.h - 3,
              width: BAR_W + 2,
              height: 6,
              borderRadius: 3,
              background: b.cyan ? "#D9FBFF" : "#F3D9FF",
              opacity: b.edge,
              boxShadow: b.cyan
                ? "0 0 16px rgba(0,229,255,0.95)"
                : "0 0 16px rgba(224,175,255,0.95)",
            }}
          />
          {/* mirrored reflection, fading to black at the bottom */}
          <div
            style={{
              position: "absolute",
              left: b.x,
              top: BASE_Y + 14,
              width: BAR_W,
              height: Math.min(b.h * 0.42, 110),
              background: b.cyan
                ? "linear-gradient(180deg, rgba(0,229,255,0.35) 0%, rgba(0,229,255,0) 100%)"
                : "linear-gradient(180deg, rgba(181,55,242,0.35) 0%, rgba(181,55,242,0) 100%)",
              borderRadius: 3,
              opacity: b.edge,
            }}
          />
        </div>
      ))}

{/* baseline */}
      <div
        style={{
          position: "absolute",
          left: 44,
          top: BASE_Y + 4,
          width: 1192,
          height: 3,
          background:
            "linear-gradient(90deg, rgba(181,55,242,0) 0%, rgba(181,55,242,0.9) 15%, rgba(0,229,255,0.9) 85%, rgba(0,229,255,0) 100%)",
          boxShadow: "0 0 12px rgba(181,55,242,0.6)",
        }}
      />

{/* scanline */}
      <div
        style={{
          position: "absolute",
          left: 44,
          top: scanY,
          width: 1192,
          height: 2,
          background:
            "linear-gradient(90deg, rgba(0,229,255,0) 0%, rgba(0,229,255,0.5) 20%, rgba(0,229,255,0.5) 80%, rgba(0,229,255,0) 100%)",
          opacity: 0.6,
        }}
      />

<div style={vignette(BG)} />
    </AbsoluteFill>
  );
};

/**
 * P46 v2 — MIRRORED waveform (Dec 9, 2026, similar-content remake).
 * v1 was 48 bottom-anchored bars — the most generic equalizer form
 * (circular equalizer niche 8,392); the Dec 1 plan specified a MIRRORED
 * waveform and v1 did not follow it. v2 rebuilds it properly: bars extend
 * ABOVE and BELOW a centre line (y=360), equal heights both ways, bright
 * caps on both ends. Same purple/cyan palette and height function, so the
 * motion language stays — the composition is now a symmetric waveform.
 * Loop: bar heights are sums of whole-cycle sines per column.
 */
const V2_CENTRE_Y = 360;
const V2_MAX_H = 280;

export const P46EqualizerV2: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

const pulse = 0.9 + 0.1 * Math.sin(TAU * 2 * p);

const bars = Array.from({ length: N }, (_, i) => {
    const h01 = clamp(
      0.52 +
        0.34 * Math.sin(TAU * (3 * p + i * 0.13)) +
        0.16 * Math.sin(TAU * (7 * p - i * 0.071)),
      0.08,
      1,
    );
    const x = GAP + i * (BAR_W + GAP);
    const h = h01 * V2_MAX_H * pulse;
    const edge = ramp(x, 0, 130) * ramp(1280 - x - BAR_W, 0, 130);
    const cyan = i % 5 === 0;
    return { x, h, edge, cyan };
  });

// Scanline sweeping down the whole waveform field, 2 sweeps per loop.
  const scanY = 80 + ((p * 2 + 0.2) % 1) * 560;

return (
    <AbsoluteFill style={{ backgroundColor: BG, overflow: "hidden" }}>
      <div style={glowBlob(330, 120, 640, 460, "rgba(181,55,242,0.30)", 1, 90)} />
      <div style={glowBlob(820, 300, 420, 320, "rgba(0,229,255,0.20)", 1, 80)} />

{/* header */}

{/* mirrored bars: above AND below the centre line */}
      {bars.map((b, i) => (
        <div key={i}>
          {/* upper bar */}
          <div
            style={{
              position: "absolute",
              left: b.x,
              top: V2_CENTRE_Y - b.h,
              width: BAR_W,
              height: b.h,
              background: b.cyan
                ? "linear-gradient(180deg, #7DF9FF 0%, #00E5FF 45%, #7B2FF7 100%)"
                : "linear-gradient(180deg, #E0AFFF 0%, #B537F2 45%, #5B21B6 100%)",
              borderRadius: 3,
              opacity: 0.55 + 0.45 * b.edge,
              boxShadow: b.cyan
                ? "0 0 14px rgba(0,229,255,0.55)"
                : "0 0 12px rgba(181,55,242,0.5)",
            }}
          />
          {/* lower bar (true mirror) */}
          <div
            style={{
              position: "absolute",
              left: b.x,
              top: V2_CENTRE_Y,
              width: BAR_W,
              height: b.h,
              background: b.cyan
                ? "linear-gradient(0deg, #7DF9FF 0%, #00E5FF 45%, #7B2FF7 100%)"
                : "linear-gradient(0deg, #E0AFFF 0%, #B537F2 45%, #5B21B6 100%)",
              borderRadius: 3,
              opacity: 0.55 + 0.45 * b.edge,
              boxShadow: b.cyan
                ? "0 0 14px rgba(0,229,255,0.55)"
                : "0 0 12px rgba(181,55,242,0.5)",
            }}
          />
          {/* bright cap, top end */}
          <div
            style={{
              position: "absolute",
              left: b.x - 1,
              top: V2_CENTRE_Y - b.h - 3,
              width: BAR_W + 2,
              height: 6,
              borderRadius: 3,
              background: b.cyan ? "#D9FBFF" : "#F3D9FF",
              opacity: b.edge,
              boxShadow: b.cyan
                ? "0 0 16px rgba(0,229,255,0.95)"
                : "0 0 16px rgba(224,175,255,0.95)",
            }}
          />
          {/* bright cap, bottom end */}
          <div
            style={{
              position: "absolute",
              left: b.x - 1,
              top: V2_CENTRE_Y + b.h - 3,
              width: BAR_W + 2,
              height: 6,
              borderRadius: 3,
              background: b.cyan ? "#D9FBFF" : "#F3D9FF",
              opacity: b.edge,
              boxShadow: b.cyan
                ? "0 0 16px rgba(0,229,255,0.95)"
                : "0 0 16px rgba(224,175,255,0.95)",
            }}
          />
        </div>
      ))}

{/* centre line */}
      <div
        style={{
          position: "absolute",
          left: 44,
          top: V2_CENTRE_Y - 1,
          width: 1192,
          height: 3,
          background:
            "linear-gradient(90deg, rgba(181,55,242,0) 0%, rgba(181,55,242,0.9) 15%, rgba(0,229,255,0.9) 85%, rgba(0,229,255,0) 100%)",
          boxShadow: "0 0 12px rgba(181,55,242,0.6)",
        }}
      />

{/* scanline */}
      <div
        style={{
          position: "absolute",
          left: 44,
          top: scanY,
          width: 1192,
          height: 2,
          background:
            "linear-gradient(90deg, rgba(0,229,255,0) 0%, rgba(0,229,255,0.5) 20%, rgba(0,229,255,0.5) 80%, rgba(0,229,255,0) 100%)",
          opacity: 0.6,
        }}
      />

<div style={vignette(BG)} />
    </AbsoluteFill>
  );
};
