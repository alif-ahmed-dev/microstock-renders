import { AbsoluteFill, continueRender, delayRender, useCurrentFrame } from "remotion";
import { useEffect, useRef, useState } from "react";
import {
  ShaderMount,
  getShaderColorFromString as C,
  getShaderNoiseTexture,
  warpFragmentShader,
  type ShaderMountUniforms,
  type WarpUniforms,
} from "@paper-design/shaders";

/**
 * PaperWarp — rich dense background from Paper Shaders (warp marble),
 * proven in tools-fetch/hunt (proof-paper-shaders.png): gold/purple/teal
 * full-bleed marble. The user rejected EVERY video so far for looking
 * thin/sparse — this scene's whole job is DENSITY.
 *
 * JOB: luxury / wedding / Ramadan-Eid greeting-video background,
 * YouTube intro / slide background — a buyer drops a title over it.
 * FULL-SCREEN background (the warp field IS the design), so the
 * black-corner gate does NOT apply here.
 *
 * LOOP DECISION (critical): paper shaders animate on u_time and are NOT
 * periodic. The warp is therefore rendered STATIC — speed 0, frame 0,
 * repainted deterministically with setFrame(0) after every React
 * commit — so the background is pixel-identical on all 900 frames.
 * ALL motion lives in the layers above, as pure functions of
 * p = frame/900 with whole cycles only (sin/cos), so frame 0 ==
 * frame 900 exactly and velocity is continuous at the joint.
 *
 * GOTCHAS (from the hunt + ShaderMount source):
 * - speed 0 means the mount NEVER starts rAF and never paints on its
 *   own — you MUST call mount.setFrame(0) to force the first paint.
 * - u_noiseTexture must be FULLY LOADED before mounting, or the mount
 *   throws and kills everything after it. Await img.onload first.
 * - `remotion still` does NOT capture effect-driven scenes — verify
 *   from VIDEO frames (ffmpeg-extracted), never from stills.
 * - minPixelRatio 1: halves SwiftShader fragment cost on CPU runners
 *   (720p output needs no 2x supersampling).
 *
 * 15 s, 60 fps, 900 frames, 1280x720.
 * All randomness is seeded (mulberry32) at module scope.
 */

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

const N = 900;
const W = 1280;
const H = 720;
const CX = 640;
const CY = 360;

// ---- warp uniforms: exactly the hunt's proven rich set (paper.html c4) ----
const buildWarpUniforms = (noise: HTMLImageElement): WarpUniforms => ({
  u_fit: 0,
  u_scale: 1,
  u_rotation: 0,
  u_originX: 0.5,
  u_originY: 0.5,
  u_offsetX: 0,
  u_offsetY: 0,
  u_worldWidth: W,
  u_worldHeight: H,
  u_colors: [C("#d4a017"), C("#7c3aed"), C("#2dd4bf")],
  u_colorsCount: 3,
  u_proportion: 0.5,
  u_softness: 0.4,
  u_shape: 1, // stripes
  u_shapeScale: 1,
  u_distortion: 0.6,
  u_swirl: 0.6,
  u_swirlIterations: 2,
  u_noiseTexture: noise,
});

// ---- gold dust particles (seeded) ----
type Dust = { x0: number; y0: number; r: number; ph: number; color: string };
const buildDust = (): Dust[] => {
  const rand = mulberry32(20261201);
  const colors = ["#ffd76a", "#ffe9a8", "#ffffff", "#2dd4bf", "#c4b5fd"];
  const out: Dust[] = [];
  for (let i = 0; i < 110; i++) {
    out.push({
      x0: 20 + rand() * (W - 40),
      y0: 20 + rand() * (H - 40),
      r: 1.5 + rand() * 3,
      ph: rand() * Math.PI * 2,
      color: colors[Math.floor(rand() * colors.length)],
    });
  }
  return out;
};
const DUST = buildDust();

// ---- light streaks (seeded): long thin diagonal beams sweeping slowly ----
type Streak = { x: number; y: number; len: number; w: number; rot: number; ph: number };
const buildStreaks = (): Streak[] => {
  const rand = mulberry32(77123);
  const out: Streak[] = [];
  for (let i = 0; i < 12; i++) {
    out.push({
      x: 60 + rand() * (W - 120),
      y: 40 + rand() * (H - 80),
      len: 260 + rand() * 260,
      w: 2 + rand() * 1.5,
      rot: -24 + rand() * 20,
      ph: rand() * Math.PI * 2,
    });
  }
  return out;
};
const STREAKS = buildStreaks();

// ---- hero ring orbit dots (seeded base angles) ----
const ORBIT = (() => {
  const rand = mulberry32(555);
  return Array.from({ length: 6 }, (_, i) => ({
    base: (i / 6) * Math.PI * 2 + rand() * 0.5,
    r: 3 + rand() * 2.5,
  }));
})();

export const PaperWarp: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N;
  const mountDiv = useRef<HTMLDivElement>(null);
  const mountRef = useRef<ShaderMount | null>(null);
  const [handle] = useState(() => delayRender("paper-warp-mount"));

  // Mount the static warp once; force the first paint with setFrame(0)
  // (speed 0 never starts rAF, so without this the canvas stays blank).
  useEffect(() => {
    let disposed = false;
    let mount: ShaderMount | null = null;
    (async () => {
      try {
        const noise = getShaderNoiseTexture();
        if (noise) {
          await Promise.race([
            new Promise<void>((resolve) => {
              if (noise.complete && noise.naturalWidth) resolve();
              else {
                noise.onload = () => resolve();
                noise.onerror = () => resolve();
              }
            }),
            new Promise<void>((resolve) => setTimeout(resolve, 3000)),
          ]);
        }
        if (disposed) return;
        const el = mountDiv.current;
        if (!el) return;
        mount = new ShaderMount(
          el,
          warpFragmentShader,
          // WarpUniforms has no index signature; ShaderMountUniforms wants one.
          buildWarpUniforms(noise as HTMLImageElement) as unknown as ShaderMountUniforms,
          undefined,
          0, // speed 0 = static
          0, // frame 0 = deterministic u_time
          1, // minPixelRatio 1 = half the SwiftShader cost
        );
        mount.setFrame(0); // force first paint
        mountRef.current = mount;
      } catch (e) {
        // eslint-disable-next-line no-console
        console.error("paper warp mount failed", e);
      } finally {
        continueRender(handle);
      }
    })();
    return () => {
      disposed = true;
      mount?.dispose();
      mountRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Repaint the static shader after every commit so each captured
  // frame has a freshly painted canvas (deterministic, frame 0).
  useEffect(() => {
    mountRef.current?.setFrame(0);
  });

  // ---- loop-safe motion (all whole cycles of p) ----
  const glowO = 0.45 + 0.18 * Math.sin(2 * Math.PI * p);
  const glowS = 1 + 0.04 * Math.sin(2 * Math.PI * p);
  const ringS = 1 + 0.03 * Math.sin(2 * Math.PI * p);
  const sparkO = 0.55 + 0.45 * Math.sin(4 * Math.PI * p + 1);
  const sparkS = 0.9 + 0.15 * Math.sin(4 * Math.PI * p);

  return (
    <AbsoluteFill style={{ background: "#14082a" }}>
      {/* Layer 0 — static warp marble */}
      <div ref={mountDiv} style={{ position: "absolute", inset: 0 }} />

      {/* Layer 1 — vignette (depth/focus) + pulsing centre gold glow */}
      <svg
        width={W}
        height={H}
        style={{ position: "absolute", inset: 0 }}
      >
        <defs>
          <radialGradient id="vig" cx="50%" cy="50%" r="72%">
            <stop offset="55%" stopColor="#0a0312" stopOpacity="0" />
            <stop offset="100%" stopColor="#0a0312" stopOpacity="0.55" />
          </radialGradient>
          <radialGradient id="glow">
            <stop offset="0%" stopColor="#ffdf8a" stopOpacity="0.55" />
            <stop offset="45%" stopColor="#d4a017" stopOpacity="0.22" />
            <stop offset="100%" stopColor="#d4a017" stopOpacity="0" />
          </radialGradient>
          <radialGradient id="stage">
            <stop offset="0%" stopColor="#0c0414" stopOpacity="0.42" />
            <stop offset="70%" stopColor="#0c0414" stopOpacity="0.18" />
            <stop offset="100%" stopColor="#0c0414" stopOpacity="0" />
          </radialGradient>
        </defs>
        <rect width={W} height={H} fill="url(#vig)" />
        {/* dark focal stage: calms the marble at the centre so the hero
            rings read (thin gold is invisible on busy gold marble) and
            gives a buyer a quiet spot for a title */}
        <ellipse cx={CX} cy={CY} rx={330} ry={300} fill="url(#stage)" />
        <ellipse
          cx={CX}
          cy={CY}
          rx={420 * glowS}
          ry={300 * glowS}
          fill="url(#glow)"
          opacity={glowO}
        />
      </svg>

      {/* Layer 2 — hero double gold ring + orbiting dots + centre sparkle */}
      <svg
        width={W}
        height={H}
        style={{ position: "absolute", inset: 0 }}
      >
        <g
          transform={`translate(${CX} ${CY}) scale(${ringS.toFixed(4)}) translate(${-CX} ${-CY})`}
        >
          <circle
            cx={CX}
            cy={CY}
            r={205}
            fill="none"
            stroke="#ffe9a8"
            strokeWidth={3.5}
            opacity={0.95}
          />
          <circle
            cx={CX}
            cy={CY}
            r={224}
            fill="none"
            stroke="#ffd76a"
            strokeWidth={2}
            opacity={0.6}
          />
          {ORBIT.map((d, i) => {
            const a = d.base + 2 * Math.PI * p; // 1 revolution per loop
            return (
              <circle
                key={i}
                cx={CX + Math.cos(a) * 224}
                cy={CY + Math.sin(a) * 224}
                r={d.r}
                fill="#ffe9a8"
                opacity={0.95}
              />
            );
          })}
          <g
            transform={`translate(${CX} ${CY}) scale(${sparkS.toFixed(3)})`}
            opacity={sparkO}
          >
            <path
              d="M0,-16 C2,-2 2,-2 16,0 C2,2 2,2 0,16 C-2,2 -2,2 -16,0 C-2,-2 -2,-2 0,-16 Z"
              fill="#fff7d6"
            />
            <path
              d="M0,-30 C1.5,-3 1.5,-3 30,0 C1.5,3 1.5,3 0,30 C-1.5,3 -1.5,3 -30,0 C-1.5,-3 -1.5,-3 0,-30 Z"
              fill="#ffe9a8"
              opacity={0.35}
            />
          </g>
        </g>
      </svg>

      {/* Layer 3 — gold dust drifting (periodic sin/cos drift + twinkle) */}
      <svg
        width={W}
        height={H}
        style={{ position: "absolute", inset: 0, mixBlendMode: "screen" }}
      >
        {DUST.map((d, i) => {
          const x = d.x0 + 26 * Math.sin(2 * Math.PI * p + d.ph);
          const y = d.y0 + 18 * Math.cos(2 * Math.PI * p + d.ph);
          const o = 0.25 + 0.75 * (0.5 + 0.5 * Math.sin(4 * Math.PI * p + d.ph));
          return (
            <circle key={i} cx={x} cy={y} r={d.r} fill={d.color} opacity={o} />
          );
        })}
      </svg>

      {/* Layer 4 — thin light streaks sweeping slowly */}
      {STREAKS.map((s, i) => {
        const dx = 150 * Math.sin(2 * Math.PI * p + s.ph);
        const o = 0.1 + 0.25 * (0.5 + 0.5 * Math.sin(2 * Math.PI * p + s.ph));
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: s.x,
              top: s.y,
              width: s.len,
              height: s.w,
              borderRadius: s.w,
              background:
                "linear-gradient(90deg, rgba(255,233,168,0) 0%, rgba(255,215,106,0.9) 50%, rgba(255,233,168,0) 100%)",
              transform: `translateX(${dx.toFixed(1)}px) rotate(${s.rot}deg)`,
              transformOrigin: "center",
              opacity: o,
              mixBlendMode: "screen",
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};
