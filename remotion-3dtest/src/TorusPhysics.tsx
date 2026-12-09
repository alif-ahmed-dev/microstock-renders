import { useEffect, useMemo, useRef, useState } from "react";
import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import { AbsoluteFill, delayRender, continueRender, useCurrentFrame, useVideoConfig } from "remotion";
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

/**
 * TorusPhysics — 3D test preview: real Three.js gold torus knot + orbiting
 * gold particles with physics-flavoured motion + shader glow.
 *
 * 10 s, 1280x720, 60 fps, 600 frames. EVERY animated value is a pure
 * function of p = frame / 600 with WHOLE cycle counts, so frame 600 ==
 * frame 0 (seamless loop):
 *   knot rotation.y: 1 turn | knot tilt: 2 cycles | camera orbit: 1 turn,
 *   camera bob: 2 cycles | particle angles: 1/2/3 cycles by radius band
 *   (Kepler flavour: inner particles orbit faster) | radial breathing:
 *   3 cycles (harmonic-oscillator flavour) | twinkle + glow pulse: 2 cycles.
 * No matter.js — a 2D rigid-body engine forced onto 3D orbits would be
 * fake; orbital mechanics + harmonic oscillation ARE the physics here.
 */

// Deterministic seeded RNG — module scope, never Math.random() at render.
const mulberry32 = (seed: number) => {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

// Radial glow sprite texture (canvas-generated, with a little noise so the
// gradient never bands). Built once at module scope.
function makeGlowTexture(): THREE.Texture {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d")!;
  const g = ctx.createRadialGradient(128, 128, 0, 128, 128, 128);
  g.addColorStop(0, "rgba(255, 214, 130, 0.85)");
  g.addColorStop(0.25, "rgba(255, 190, 90, 0.38)");
  g.addColorStop(0.6, "rgba(200, 140, 40, 0.10)");
  g.addColorStop(1, "rgba(0, 0, 0, 0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 256);
  // Static dither against banding.
  const img = ctx.getImageData(0, 0, 256, 256);
  for (let i = 0; i < img.data.length; i += 4) {
    const n = (Math.random() - 0.5) * 6;
    img.data[i] += n;
    img.data[i + 1] += n;
    img.data[i + 2] += n;
  }
  ctx.putImageData(img, 0, 0);
  return new THREE.CanvasTexture(c);
}

let glowTexture: THREE.Texture | null = null;
let envTexture: THREE.Texture | null = null;

// Real metal needs something to reflect: a RoomEnvironment PMREM map.
// Cached at module scope so it is built once, not per frame.
const EnvSetup: React.FC = () => {
  const gl = useThree((s) => s.gl);
  const scene = useThree((s) => s.scene);
  const [handle] = useState(() => delayRender("room-environment"));
  useEffect(() => {
    try {
      if (!envTexture) {
        const pmrem = new THREE.PMREMGenerator(gl);
        envTexture = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
        pmrem.dispose();
      }
      scene.environment = envTexture;
      scene.environmentIntensity = 1.45;
    } catch (e) {
      // Fall back to lights-only (proven Dec 1) if env fails.
      // eslint-disable-next-line no-console
      console.warn("RoomEnvironment failed, lights-only fallback", e);
    }
    continueRender(handle);
  }, [gl, scene, handle]);
  return null;
};

// Slow camera orbit — 1 full turn per loop, gentle 2-cycle height bob.
const OrbitCamera: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const camera = useThree((s) => s.camera);
  const angle = p * Math.PI * 2;
  camera.position.set(
    4.3 * Math.sin(angle),
    0.85 * Math.sin(Math.PI * 4 * p),
    4.3 * Math.cos(angle),
  );
  camera.lookAt(0, 0, 0);
  camera.updateProjectionMatrix();
  return null;
};

type Particle = {
  r: number;
  incl: number;
  k: number; // whole orbit cycles per loop (Kepler flavour: inner = faster)
  phase: number;
  size: number;
  bright: number;
};

function buildParticles(count: number, seed: number): Particle[] {
  const rand = mulberry32(seed);
  const out: Particle[] = [];
  for (let i = 0; i < count; i++) {
    const r = 1.75 + rand() * 1.75; // 1.75 – 3.5
    const k = r < 2.3 ? 3 : r < 2.9 ? 2 : 1;
    out.push({
      r,
      incl: (rand() - 0.5) * 1.0,
      k,
      phase: rand() * Math.PI * 2,
      size: 0.05 + rand() * 0.075,
      bright: 0.55 + rand() * 0.45,
    });
  }
  return out;
}

// GLSL point shader: per-point size + twinkle, radial falloff, additive.
const pointsVertex = /* glsl */ `
  attribute float aSize;
  attribute float aPhase;
  attribute float aBright;
  uniform float uP;
  varying float vAlpha;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    gl_PointSize = aSize * (340.0 / -mv.z);
    float tw = 0.55 + 0.45 * sin(6.28318 * (2.0 * uP) + aPhase);
    vAlpha = aBright * tw;
    gl_Position = projectionMatrix * mv;
  }
`;
const pointsFragment = /* glsl */ `
  varying float vAlpha;
  void main() {
    float d = length(gl_PointCoord - vec2(0.5));
    float a = smoothstep(0.5, 0.05, d) * vAlpha;
    if (a < 0.01) discard;
    gl_FragColor = vec4(1.0, 0.83, 0.45, a);
  }
`;

const OrbitParticles: React.FC<{ particles: Particle[] }> = ({ particles }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const geoRef = useRef<THREE.BufferGeometry>(null);
  const matRef = useRef<THREE.ShaderMaterial>(null);

  const { positions, sizes, phases, brights } = useMemo(() => {
    const positions = new Float32Array(particles.length * 3);
    const sizes = new Float32Array(particles.length);
    const phases = new Float32Array(particles.length);
    const brights = new Float32Array(particles.length);
    particles.forEach((pt, i) => {
      sizes[i] = pt.size;
      phases[i] = pt.phase;
      brights[i] = pt.bright;
    });
    return { positions, sizes, phases, brights };
  }, [particles]);

  // Recompute positions every frame — pure function of p.
  useMemo(() => {
    particles.forEach((pt, i) => {
      const theta = pt.phase + Math.PI * 2 * pt.k * p;
      const breathe = 1 + 0.07 * Math.sin(Math.PI * 6 * p + pt.phase); // 3 cycles
      const r = pt.r * breathe;
      positions[i * 3] = r * Math.cos(theta);
      positions[i * 3 + 1] = r * Math.sin(theta) * Math.sin(pt.incl);
      positions[i * 3 + 2] = r * Math.sin(theta) * Math.cos(pt.incl);
    });
    if (geoRef.current) {
      geoRef.current.attributes.position.needsUpdate = true;
    }
    if (matRef.current) {
      matRef.current.uniforms.uP.value = p;
    }
  }, [p, particles, positions]);

  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: pointsVertex,
        fragmentShader: pointsFragment,
        uniforms: { uP: { value: 0 } },
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    [],
  );

  return (
    <points material={material}>
      <bufferGeometry ref={geoRef}>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
        <bufferAttribute attach="attributes-aSize" args={[sizes, 1]} />
        <bufferAttribute attach="attributes-aPhase" args={[phases, 1]} />
        <bufferAttribute attach="attributes-aBright" args={[brights, 1]} />
      </bufferGeometry>
      <primitive object={material} ref={matRef} attach="material" />
    </points>
  );
};

// Faint static dust field far out — positions fixed, only twinkle moves.
const DustField: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const matRef = useRef<THREE.ShaderMaterial>(null);

  const { positions, sizes, phases, brights } = useMemo(() => {
    const rand = mulberry32(777);
    const n = 260;
    const positions = new Float32Array(n * 3);
    const sizes = new Float32Array(n);
    const phases = new Float32Array(n);
    const brights = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const theta = rand() * Math.PI * 2;
      const phi = Math.acos(2 * rand() - 1);
      const r = 4.2 + rand() * 3.2;
      positions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      positions[i * 3 + 1] = r * Math.cos(phi) * 0.7;
      positions[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
      sizes[i] = 0.02 + rand() * 0.035;
      phases[i] = rand() * Math.PI * 2;
      brights[i] = 0.35 + rand() * 0.45;
    }
    return { positions, sizes, phases, brights };
  }, []);

  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: pointsVertex,
        fragmentShader: pointsFragment,
        uniforms: { uP: { value: 0 } },
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    [],
  );

  useMemo(() => {
    if (matRef.current) matRef.current.uniforms.uP.value = p;
  }, [p]);

  return (
    <points material={material}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
        <bufferAttribute attach="attributes-aSize" args={[sizes, 1]} />
        <bufferAttribute attach="attributes-aPhase" args={[phases, 1]} />
        <bufferAttribute attach="attributes-aBright" args={[brights, 1]} />
      </bufferGeometry>
      <primitive object={material} ref={matRef} attach="material" />
    </points>
  );
};

const PARTICLES = buildParticles(170, 20261210);

export const TorusPhysics: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const rotY = p * Math.PI * 2; // exactly 1 full turn per loop
  const tiltX = 0.42 + 0.14 * Math.sin(Math.PI * 4 * p); // 2 cycles
  const tiltZ = 0.12 * Math.sin(Math.PI * 4 * p + 1.1); // 2 cycles
  const glowOpacity = 0.44 + 0.12 * Math.sin(Math.PI * 4 * p); // 2 cycles

  if (!glowTexture) glowTexture = makeGlowTexture();

  return (
    <AbsoluteFill style={{ backgroundColor: "#030303" }}>
      <ThreeCanvas
        width={1280}
        height={720}
        camera={{ position: [0, 0, 4.3], fov: 55, near: 0.1, far: 60 }}
        gl={{ antialias: true, alpha: false }}
      >
        <color attach="background" args={["#030303"]} />
        <EnvSetup />
        <OrbitCamera />
        <ambientLight intensity={0.6} />
        <directionalLight position={[5, 6, 5]} intensity={3.4} color="#fff1c4" />
        <directionalLight position={[-6, -2, -5]} intensity={1.0} color="#a8c4e8" />
        <pointLight position={[0, 0, 4.5]} intensity={60} color="#ffcf7d" />
        <pointLight position={[0, -4, -3]} intensity={22} color="#ffb84d" />

        {/* Tight shader glow behind the hero — additive, breathes 2 cycles. */}
        <sprite scale={[6.2, 6.2, 1]}>
          <spriteMaterial
            map={glowTexture}
            transparent
            opacity={glowOpacity}
            depthWrite={false}
            blending={THREE.AdditiveBlending}
          />
        </sprite>

        {/* Hero: gold metallic torus knot. */}
        <mesh rotation={[tiltX, rotY, tiltZ]}>
          <torusKnotGeometry args={[1.12, 0.36, 260, 40]} />
          <meshStandardMaterial
            color="#e2ab2c"
            metalness={0.88}
            roughness={0.24}
            envMapIntensity={1.15}
          />
        </mesh>

        <OrbitParticles particles={PARTICLES} />
        <DustField />
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
