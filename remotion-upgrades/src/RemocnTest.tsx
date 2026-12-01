import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { ShaderLightTunnel } from "./components/remocn/shader-light-tunnel";
import { ShaderWarpRoseGold } from "./components/remocn/shader-warp-rose-gold";

/**
 * RemocnTest — verifies two MORE Remocn shader components beyond the
 * three already proven (soft-blur-in, shader-god-rays,
 * shader-mesh-gradient):
 * 1. shader-light-tunnel — light tunnel (light-art niche)
 * 2. shader-warp-rose-gold — rose-gold warp (gold scenes)
 *
 * 15 s, 1280x720, 60 fps, 900 frames. Pure black base; shaders stack.
 * Test composition only — verifies the shaders render on GitHub's
 * runner (software WebGL). Not a stock deliverable.
 */
export const RemocnTest: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const pulse = 0.5 + 0.5 * Math.cos(2 * Math.PI * 2 * p);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 1 — rose-gold warp base */}
      <div style={{ position: "absolute", inset: 0 }}>
        <ShaderWarpRoseGold speed={1} />
      </div>

      {/* LAYER 2 — light tunnel on top, pulse-driven opacity */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          opacity: 0.45 + 0.25 * pulse,
        }}
      >
        <ShaderLightTunnel speed={1} twist={1.2} spirals={3} glow={1.2} depth={1} />
      </div>

      {/* LAYER 3 — centre gold glow so the frame has one focal point */}
      <div
        style={{
          position: "absolute",
          left: 640 - 200,
          top: 360 - 200,
          width: 400,
          height: 400,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(255,210,122,0.5) 0%, rgba(255,179,71,0.1) 45%, rgba(0,0,0,0) 70%)",
          filter: "blur(30px)",
          opacity: 0.5 + 0.3 * pulse,
        }}
      />
    </AbsoluteFill>
  );
};
