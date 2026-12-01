import { ThreeCanvas } from "@remotion/three";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import "@react-three/fiber";

/**
 * GoldKnot3D — 3D alternative test scene (Candidate 1).
 *
 * Gold torus knot on pure black, 15 s, 60 fps, 900 frames.
 * Rotation is a pure function of frame: exactly one whole turn per loop,
 * so frame 900 == frame 0 (seamless). Animation is driven by
 * useCurrentFrame() only — useFrame() is forbidden in Remotion.
 * Material: metalness 0.85 (the ToolsTest precedent — renders visibly gold
 * with lights alone, no env map needed).
 */
export const GoldKnot3D: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const rotY = p * Math.PI * 2; // one whole turn per loop

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000" }}>
      <ThreeCanvas
        width={1280}
        height={720}
        camera={{ position: [0, 0, 4.2], fov: 60 }}
      >
        <color attach="background" args={["#000000"]} />
        <ambientLight intensity={0.5} />
        <directionalLight
          position={[5, 6, 5]}
          intensity={2.5}
          color="#fff2cc"
        />
        <directionalLight
          position={[-6, -3, -4]}
          intensity={1.2}
          color="#bcd8ff"
        />
        <pointLight position={[0, 0, 5]} intensity={50} color="#ffd27a" />
        <mesh rotation={[0.35, rotY, 0]}>
          <torusKnotGeometry args={[1.05, 0.34, 220, 36]} />
          <meshStandardMaterial
            color="#d4af37"
            metalness={0.85}
            roughness={0.18}
          />
        </mesh>
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
