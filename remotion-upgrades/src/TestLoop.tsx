import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * TestLoop — Remotion proof composition.
 *
 * 15 s, 1280x720, 60 fps, 900 frames. Pure black overlay background.
 * Loop rules (skill §1): every animated value is a pure function of
 * loop phase p = frame / 900; every periodic motion completes a whole
 * number of cycles per loop. Pulse (AJ20) drives the scene: 2 pulses
 * per loop, peak at frame 0 AND at the midpoint (so the t=5s Adobe
 * preview frame is also at peak). Springs are used for the burst dots,
 * hidden behind a raised-cosine envelope that is 0 at both cycle
 * boundaries, so the spring reset at the cycle boundary is invisible
 * and the seam is exact.
 */

// Deterministic seeded RNG — precomputed once at module scope, never
// Math.random() at render time.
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

type DustDot = { x: number; y: number; r: number; k: number; phase: number };
type BurstDot = { angle: number; maxR: number; size: number; gold: boolean };

const buildDust = (count: number): DustDot[] => {
  const rand = mulberry32(1234);
  const dots: DustDot[] = [];
  for (let i = 0; i < count; i++) {
    dots.push({
      x: rand() * 1280,
      y: rand() * 720,
      r: 1.5 + rand() * 3,
      k: 2 + Math.floor(rand() * 4), // whole cycles per loop: 2..5
      phase: rand() * Math.PI * 2,
    });
  }
  return dots;
};

const buildBurst = (count: number): BurstDot[] => {
  const rand = mulberry32(987);
  const dots: BurstDot[] = [];
  for (let i = 0; i < count; i++) {
    dots.push({
      angle: rand() * Math.PI * 2,
      maxR: 170 + rand() * 160,
      size: 6 + rand() * 9,
      gold: rand() > 0.35,
    });
  }
  return dots;
};

const DUST = buildDust(46);
const BURST = buildBurst(14);

const CX = 640;
const CY = 360;
const GOLD = "#FFD27A";
const GOLD_DEEP = "#FFB347";
const TEAL = "#4DD8C8";
const CYCLE = 450; // frames per burst cycle; 2 cycles per 900-frame loop

export const TestLoop: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames; // loop phase 0..1

  // AJ20 pulse: 2 pulses per loop, peak at frame 0 and at mid-loop.
  const pulse = 0.5 + 0.5 * Math.cos(2 * Math.PI * 2 * p);
  // Rotation: 2 whole turns per loop (720 deg) — loop-safe.
  const rot = 720 * p;

  // --- Spring bursts (2 per loop, 450 frames each) ---
  const localFrame = frame % CYCLE;
  const burstPhase = localFrame / CYCLE;
  // Raised-cosine envelope: 0 at both cycle ends, 1 mid-cycle.
  const env = Math.sin(Math.PI * burstPhase) ** 2;
  const springVal = spring({
    frame: localFrame,
    fps,
    from: 0,
    to: 1,
    config: { damping: 13, stiffness: 110 },
  });

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      {/* LAYER 1 — back glow field (blurred, tied to the hero, pulse-driven) */}
      <div
        style={{
          position: "absolute",
          left: CX - 260,
          top: CY - 260,
          width: 520,
          height: 520,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(255,179,71,0.55) 0%, rgba(255,179,71,0.12) 45%, rgba(0,0,0,0) 70%)",
          filter: "blur(46px)",
          opacity: 0.5 + 0.3 * pulse,
          transform: `scale(${1 + 0.08 * pulse})`,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: CX + 130,
          top: CY - 130,
          width: 260,
          height: 260,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(77,216,200,0.5) 0%, rgba(77,216,200,0.1) 50%, rgba(0,0,0,0) 70%)",
          filter: "blur(40px)",
          opacity: 0.35 + 0.3 * (1 - pulse),
        }}
      />

      {/* LAYER 2 — rotating double ring system + travelling comet head */}
      <div
        style={{
          position: "absolute",
          left: CX - 280,
          top: CY - 280,
          width: 560,
          height: 560,
          borderRadius: "50%",
          border: `2px solid rgba(255,210,122,0.85)`,
          transform: `rotate(${rot}deg)`,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: CX - 210,
          top: CY - 210,
          width: 420,
          height: 420,
          borderRadius: "50%",
          border: `2px dashed rgba(77,216,200,0.7)`,
          transform: `rotate(${-rot}deg)`,
        }}
      />
      {/* Comet head: brightest point, 2 full orbits per loop */}
      <div
        style={{
          position: "absolute",
          left: CX + Math.cos(2 * Math.PI * 2 * p) * 280 - 9,
          top: CY + Math.sin(2 * Math.PI * 2 * p) * 280 - 9,
          width: 18,
          height: 18,
          borderRadius: "50%",
          backgroundColor: "#FFF6DC",
          boxShadow: "0 0 26px 10px rgba(255,210,122,0.9)",
        }}
      />

      {/* LAYER 3 — hero rosette: 8 petals, pulse scale + 2 whole turns */}
      <div
        style={{
          position: "absolute",
          left: CX - 170,
          top: CY - 170,
          width: 340,
          height: 340,
          transform: `rotate(${rot}deg) scale(${1 + 0.1 * pulse})`,
        }}
      >
        {Array.from({ length: 8 }).map((_, i) => (
          <div
            key={i}
            style={{
              position: "absolute",
              left: 145,
              top: 20,
              width: 50,
              height: 130,
              borderRadius: "50%",
              background: `linear-gradient(180deg, ${GOLD} 0%, ${GOLD_DEEP} 100%)`,
              opacity: 0.95,
              transform: `rotate(${i * 45}deg)`,
              transformOrigin: "25px 150px",
            }}
          />
        ))}
        {/* Centre core */}
        <div
          style={{
            position: "absolute",
            left: 125,
            top: 125,
            width: 90,
            height: 90,
            borderRadius: "50%",
            background:
              "radial-gradient(circle, #FFF6DC 0%, #FFD27A 55%, #FFB347 100%)",
            boxShadow: `0 0 ${40 + 30 * pulse}px ${12 + 10 * pulse}px rgba(255,210,122,0.85)`,
          }}
        />
      </div>

      {/* LAYER 4a — spring burst dots (envelope-gated, seam-invisible) */}
      {BURST.map((d, i) => {
        const dist = springVal * d.maxR;
        const x = CX + Math.cos(d.angle) * dist;
        const y = CY + Math.sin(d.angle) * dist;
        return (
          <div
            key={`b-${i}`}
            style={{
              position: "absolute",
              left: x - d.size / 2,
              top: y - d.size / 2,
              width: d.size,
              height: d.size,
              borderRadius: "50%",
              backgroundColor: d.gold ? GOLD : TEAL,
              opacity: env * (1 - 0.45 * springVal),
              boxShadow: `0 0 12px 4px ${d.gold ? "rgba(255,210,122,0.8)" : "rgba(77,216,200,0.8)"}`,
            }}
          />
        );
      })}

      {/* LAYER 4b — twinkling bokeh dust (whole-cycle twinkle only) */}
      {DUST.map((d, i) => {
        const tw = 0.25 + 0.75 * Math.abs(Math.sin(2 * Math.PI * d.k * p + d.phase));
        return (
          <div
            key={`d-${i}`}
            style={{
              position: "absolute",
              left: d.x - d.r,
              top: d.y - d.r,
              width: d.r * 2,
              height: d.r * 2,
              borderRadius: "50%",
              backgroundColor: "#FFE9B8",
              opacity: tw,
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

// Keep interpolate import used (frame-0 peak guard helper, referenced by QC):
export const peakGuard = (v: number) => interpolate(v, [0, 1], [0, 1]);
