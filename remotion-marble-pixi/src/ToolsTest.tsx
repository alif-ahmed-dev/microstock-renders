import { AbsoluteFill, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { SoftBlurIn } from "./components/remocn/soft-blur-in";
import { ShaderGodRays } from "./components/remocn/shader-god-rays";
import { ShaderMeshGradient } from "./components/remocn/shader-mesh-gradient";

/**
 * ToolsTest — verifies the extra free tools in one composition:
 * 1. Remocn ShaderMeshGradient (animated background)
 * 2. Remocn ShaderGodRays (light rays layer)
 * 3. Remocn SoftBlurIn (gold title text)
 * 4. @remotion/three ThreeCanvas (rotating gold torus knot, 2 whole turns
 *    per 900-frame loop — loop-safe, frame-driven via useCurrentFrame).
 *
 * 15 s, 1280x720, 60 fps, 900 frames. Pure black base; layers stack.
 */

const GoldTorusKnot: React.FC = () => {
  const frame = useCurrentFrame();
  const rot = (frame / 900) * Math.PI * 4; // 2 whole turns per loop
  return (
    <mesh rotation={[0.4, rot, 0]}>
      <torusKnotGeometry args={[1.05, 0.32, 220, 36]} />
      <meshStandardMaterial color="#FFD27A" metalness={0.85} roughness={0.25} />
    </mesh>
  );
};

export const ToolsTest: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 1 — Remocn mesh-gradient background (dark gold/teal) */}
      <div style={{ position: "absolute", inset: 0 }}>
        <ShaderMeshGradient
          colors={["#0a0a12", "#3a2a10", "#0f2a28", "#6b4d12"]}
          distortion={0.6}
          swirl={0.15}
        />
      </div>

      {/* LAYER 2 — Remocn god rays (gold), soft opacity */}
      <div style={{ position: "absolute", inset: 0, opacity: 0.55 }}>
        <ShaderGodRays
          colorBack="#0a0a12"
          colorBloom="#FFD27A"
          colors={["#FFD27A", "#FFB347", "#FFF6DC", "#3a2a10"]}
          intensity={0.8}
          density={0.3}
          bloom={0.4}
        />
      </div>

      {/* LAYER 3 — Three.js gold torus knot, transparent canvas */}
      <div style={{ position: "absolute", inset: 0 }}>
        <ThreeCanvas
          width={1280}
          height={720}
          gl={{ alpha: true, antialias: true }}
          camera={{ position: [0, 0, 5], fov: 45 }}
        >
          <ambientLight intensity={0.5} />
          <directionalLight position={[5, 5, 5]} intensity={1.2} />
          <pointLight position={[-5, -3, 3]} intensity={0.6} color="#4DD8C8" />
          <GoldTorusKnot />
        </ThreeCanvas>
      </div>

      {/* LAYER 4 — Remocn soft-blur gold title */}
      <div style={{ position: "absolute", inset: 0 }}>
        <SoftBlurIn
          text="GOLD"
          fontSize={150}
          color="#FFD27A"
          fontWeight={700}
          blur={12}
        />
      </div>
    </AbsoluteFill>
  );
};
