import { useMemo, useRef } from "react";
import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

/**
 * TorusPhysics v2 — 3D test preview: real Three.js gold torus knot +
 * orbiting gold particles with physics-flavoured motion + shader glow.
 *
 * 10 s, 1280x720, 60 fps, 600 frames.
 *
 * v2 changes (user verdict Dec 10 ~01:55: v1 beautiful, make it EVEN
 * BETTER; eye-check of v1 frames: at frame 150 the knot blew up into a
 * giant diagonal bar clipped by the frame edges, and even good angles
 * filled ~95% of frame height — no copy space, not a sellable background):
 *  1. FRAMING — camera pulled back (base radius 4.3 -> 5.6, dolly 0.9 ->
 *     0.6) and vertical swing cut (0.85 -> 0.45); knot shrunk slightly
 *     (1.12/0.36 -> 1.0/0.33). Hero now spans ~41-51% of frame height
 *     (bounding-sphere math: max projected half-extent 1.33 vs visible
 *     half-height 2.60 at closest approach) — it can NEVER clip an edge
 *     at any orbit angle, and there is generous empty space for titles.
 *     Camera looks at (0, 0.12, 0): hero sits a touch high, more copy
 *     space at the bottom.
 *  2. LUXURY STAGE — a soft gold light-pool sprite under the knot
 *     (static position, opacity breathes 2 cycles) so the scene reads
 *     as a premium title background, not a floating demo object.
 *  3. RICHER GOLD — roughness 0.24 -> 0.20, envMapIntensity 1.15 ->
 *     1.3, warm key 3.4 -> 3.6, cool rim 1.0 -> 1.2.
 *  4. PARTICLES — point-size constant 340 -> 440 to compensate for the
 *     pulled-back camera (apparent particle size same as v1).
 * v2.3 (same render, final gate fix): v2.2 still dipped to 13.6% lit at
 * p 0.7-0.8 (camera then sits on the -x side, where the rotated env's
 * bright strips face away) and its env bump cost a sat point (127 at
 * p 0.1). Fix is targeted, not global: one static warm point light on
 * the -x side [-6, 1.5, 0] fills exactly the dim orientation (and rims
 * the knot from the opposite side of the orbit). If this still misses,
 * stop tweaking — f0/mid gates already pass with margin.
 * All motion still pure functions of p with whole cycle counts — loop
 * seamless, frame 600 == frame 0.
 *
 * Determinism + lighting rules applied (HyperFrames 3D ref + Remotion
 * armory three-d rules):
 *  1. DETERMINISM — particles simulated ONCE at load into arrays
 *     (ALL_POSITIONS), render(t) only LOOKS UP state for frame t.
 *     Every random choice is a seeded hash (mulberry32); NO Math.random()
 *     anywhere — the old glow-texture dither used Math.random(), which
 *     differed per tab/page load. render(t) is a pure function of frame.
 *  2. LIGHTING — warm key + cool rim, dark RoomEnvironment (soft strips
 *     inside it). The ENVIRONMENT turns (scene.environmentRotation, 1 full
 *     turn), NOT the object — highlights sweep across the stationary knot.
 *     Camera orbits 1 turn + flies in/out 1 cycle (dolly).
 *  3. GLOW — tight sprite behind the hero only (brightest area), no
 *     diffuse halo.
 *  4. NaN GUARD — shader clamps depth and point size (a dust mote near
 *     the camera used to be able to blow up to an infinite point size).
 *  5. ONE HERO — the knot. Camera flies into it (dolly) while orbiting.
 *  6. EASE-BY-ROLE — no entrances in this scene (everything is already
 *     in motion at p=0); rotation/orbits are linear, oscillations are
 *     sinusoidal whole-cycle. No springs anywhere (rule 8).
 *  7. ANTI-BANDING — background is a SOLID near-black fill + local glow
 *     (no full-screen gradient); glow texture uses Bayer 4x4 ordered
 *     dither, thresholds (i+0.5)/16.
 *
 * Seamless loop: EVERY animated value is a pure function of
 * p = frame / 600 with WHOLE cycle counts (env rotation 1, camera orbit
 * 1, camera dolly 1, particle angles 1/2/3 by radius band, breathing 3,
 * twinkle + glow pulse 2). Frame 600 == frame 0.
 *
 * v1 defect fixed here: frame 0 rendered DARK (lum 30 vs ~60 for the
 * rest) because the environment was applied in a useEffect behind a
 * delayRender handle and frame 0 was captured before it landed. The env
 * is now built SYNCHRONOUSLY during the first render (module-cached),
 * so frame 0 gets the environment like every other frame.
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

const FRAMES = 600;

// Bayer 4x4 ordered-dither matrix (rule 7). Thresholds (i+0.5)/16.
const BAYER4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];

// Radial glow sprite texture (canvas-generated). Bayer-dithered, fully
// deterministic — identical on every tab and every load.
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
  const img = ctx.getImageData(0, 0, 256, 256);
  for (let y = 0; y < 256; y++) {
    for (let x = 0; x < 256; x++) {
      const b = (BAYER4[(y % 4) * 4 + (x % 4)] + 0.5) / 16 - 0.5; // -0.5..0.5
      const o = (y * 256 + x) * 4;
      const n = b * 7;
      img.data[o] += n;
      img.data[o + 1] += n;
      img.data[o + 2] += n;
    }
  }
  ctx.putImageData(img, 0, 0);
  return new THREE.CanvasTexture(c);
}

let glowTexture: THREE.Texture | null = null;
let envTexture: THREE.Texture | null = null;

// Real metal needs something to reflect: a RoomEnvironment PMREM map.
// Built SYNCHRONOUSLY during the first render (module-cached) — never in
// a useEffect behind delayRender, so frame 0 gets the environment too.
// environmentRotation turns 1 full turn per loop: highlights sweep.
const EnvSetup: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const gl = useThree((s) => s.gl);
  const scene = useThree((s) => s.scene);
  if (!envTexture) {
    const pmrem = new THREE.PMREMGenerator(gl);
    envTexture = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    pmrem.dispose();
  }
  if (scene.environment !== envTexture) {
    scene.environment = envTexture;
  }
  scene.environmentIntensity = 1.7;
  scene.environmentRotation.y = -p * Math.PI * 2; // 1 turn, opposite the camera
  return null;
};

// Camera: 1 full orbit per loop + 1 fly-in/out dolly cycle per loop.
// v2.1: base 5.5, gentle dolly 0.35 (radius 5.15-5.85) — hero stays
// 49-55% of frame height all through the loop, never crowds an edge;
// looks slightly above centre.
const OrbitCamera: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const camera = useThree((s) => s.camera);
  const angle = p * Math.PI * 2;
  const radius = 5.5 - 0.35 * Math.sin(Math.PI * 2 * p); // fly in, then out
  camera.position.set(
    radius * Math.sin(angle),
    0.45 * Math.sin(Math.PI * 4 * p),
    radius * Math.cos(angle),
  );
  camera.lookAt(0, 0.12, 0);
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

const PARTICLES = buildParticles(170, 20261210);

// RULE 1: simulate the whole particle system ONCE at load. render(t)
// only looks up the slice for its frame — no per-frame simulation.
const ALL_POSITIONS = (() => {
  const arr = new Float32Array(FRAMES * PARTICLES.length * 3);
  for (let f = 0; f < FRAMES; f++) {
    const p = f / FRAMES;
    PARTICLES.forEach((pt, i) => {
      const theta = pt.phase + Math.PI * 2 * pt.k * p;
      const breathe = 1 + 0.07 * Math.sin(Math.PI * 6 * p + pt.phase); // 3 cycles
      const r = pt.r * breathe;
      const o = (f * PARTICLES.length + i) * 3;
      arr[o] = r * Math.cos(theta);
      arr[o + 1] = r * Math.sin(theta) * Math.sin(pt.incl);
      arr[o + 2] = r * Math.sin(theta) * Math.cos(pt.incl);
    });
  }
  return arr;
})();

// GLSL point shader: per-point size + twinkle, radial falloff, additive.
// RULE 4 (NaN guard): depth is clamped and point size is clamped — a mote
// drifting onto the camera plane can never divide by ~zero.
const pointsVertex = /* glsl */ `
  attribute float aSize;
  attribute float aPhase;
  attribute float aBright;
  uniform float uP;
  varying float vAlpha;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    float depth = max(-mv.z, 0.5);
    gl_PointSize = clamp(aSize * (440.0 / depth), 0.0, 64.0);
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

function makePointsMaterial() {
  return new THREE.ShaderMaterial({
    vertexShader: pointsVertex,
    fragmentShader: pointsFragment,
    uniforms: { uP: { value: 0 } },
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
}

const OrbitParticles: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const geoRef = useRef<THREE.BufferGeometry>(null);
  const matRef = useRef<THREE.ShaderMaterial>(null);

  const attrs = useMemo(() => {
    const positions = new Float32Array(PARTICLES.length * 3);
    const sizes = new Float32Array(PARTICLES.length);
    const phases = new Float32Array(PARTICLES.length);
    const brights = new Float32Array(PARTICLES.length);
    PARTICLES.forEach((pt, i) => {
      sizes[i] = pt.size;
      phases[i] = pt.phase;
      brights[i] = pt.bright;
    });
    return { positions, sizes, phases, brights };
  }, []);

  const material = useMemo(() => makePointsMaterial(), []);

  // Look up this frame's precomputed state (rule 1).
  const start = frame * PARTICLES.length * 3;
  attrs.positions.set(
    ALL_POSITIONS.subarray(start, start + PARTICLES.length * 3),
  );
  if (geoRef.current) {
    geoRef.current.attributes.position.needsUpdate = true;
  }
  if (matRef.current) {
    matRef.current.uniforms.uP.value = p;
  }

  return (
    <points material={material}>
      <bufferGeometry ref={geoRef}>
        <bufferAttribute attach="attributes-position" args={[attrs.positions, 3]} />
        <bufferAttribute attach="attributes-aSize" args={[attrs.sizes, 1]} />
        <bufferAttribute attach="attributes-aPhase" args={[attrs.phases, 1]} />
        <bufferAttribute attach="attributes-aBright" args={[attrs.brights, 1]} />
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

  const attrs = useMemo(() => {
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

  const material = useMemo(() => makePointsMaterial(), []);

  if (matRef.current) {
    matRef.current.uniforms.uP.value = p;
  }

  return (
    <points material={material}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[attrs.positions, 3]} />
        <bufferAttribute attach="attributes-aSize" args={[attrs.sizes, 1]} />
        <bufferAttribute attach="attributes-aPhase" args={[attrs.phases, 1]} />
        <bufferAttribute attach="attributes-aBright" args={[attrs.brights, 1]} />
      </bufferGeometry>
      <primitive object={material} ref={matRef} attach="material" />
    </points>
  );
};

export const TorusPhysics: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  // Tight glow only (rule 3), breathing 2 cycles.
  // v2.2: base 0.48 — lifts the dim p 0.7-0.8 stretch.
  const glowOpacity = 0.48 + 0.1 * Math.sin(Math.PI * 4 * p);
  // v2: soft gold light-pool under the hero — static position, opacity
  // breathes 2 cycles (loop-safe). Luxury stage for the knot.
  const poolOpacity = 0.16 + 0.05 * Math.sin(Math.PI * 4 * p);

  if (!glowTexture) glowTexture = makeGlowTexture();

  return (
    <AbsoluteFill style={{ backgroundColor: "#030303" }}>
      <ThreeCanvas
        width={1280}
        height={720}
        camera={{ position: [0, 0, 5.5], fov: 55, near: 0.1, far: 60 }}
        gl={{ antialias: true, alpha: false }}
      >
        <color attach="background" args={["#030303"]} />
        <EnvSetup />
        <OrbitCamera />
        <ambientLight intensity={0.6} />
        <directionalLight position={[5, 6, 5]} intensity={3.6} color="#fff1c4" />
        <directionalLight position={[-6, -2, -5]} intensity={1.2} color="#a8c4e8" />
        <pointLight position={[0, 0, 4.5]} intensity={60} color="#ffcf7d" />
        <pointLight position={[0, -4, -3]} intensity={22} color="#ffb84d" />
        {/* v2.3: static warm fill on the -x side — fills the p 0.7-0.8
            dim stretch (camera sits -x then, env strips face away);
            rims the knot from the opposite side of the orbit. */}
        <pointLight position={[-6, 1.5, 0]} intensity={60} color="#ffcf7d" />

        {/* Tight shader glow behind the hero — additive, breathes 2 cycles. */}
        <sprite scale={[4.8, 4.8, 1]}>
          <spriteMaterial
            map={glowTexture}
            transparent
            opacity={glowOpacity}
            depthWrite={false}
            blending={THREE.AdditiveBlending}
          />
        </sprite>

        {/* v2: gold light pool beneath the hero. */}
        <sprite position={[0, -1.9, 0]} scale={[3.6, 1.1, 1]}>
          <spriteMaterial
            map={glowTexture}
            transparent
            opacity={poolOpacity}
            depthWrite={false}
            blending={THREE.AdditiveBlending}
          />
        </sprite>

        {/* Hero: gold metallic torus knot. Fixed tilt — the ENVIRONMENT
            turns instead (rule 2), so highlights sweep across it.
            v2.1: back to v1 size (1.12/0.36) — v2's smaller knot breathed
            too dim at the far end of the dolly. */}
        <mesh rotation={[0.42, 0, 0.12]}>
          <torusKnotGeometry args={[1.12, 0.36, 260, 40]} />
          <meshStandardMaterial
            color="#e2ab2c"
            metalness={0.88}
            roughness={0.2}
            envMapIntensity={1.3}
          />
        </mesh>

        <OrbitParticles />
        <DustField />
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
