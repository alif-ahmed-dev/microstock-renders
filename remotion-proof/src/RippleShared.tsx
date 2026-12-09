/**
 * Shared ripple helpers for P22–P25 (builder B, Dec 9, 2026).
 * Expanding concentric rings that FADE OUT as they grow (never hard-clip
 * at the frame edge), sharp crisp cores, deep saturated hues on near-black.
 * Reference: Adobe Stock #2098521682 (radio-wave glowing rings on black),
 * #873573228 (outlined circles on black), #381645285 (clean white ripple).
 * Loop rules: every value a pure function of p = frame / 600, whole cycles.
 */

export const mulberry32 = (seed: number) => {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

/** Expanding rings from one source. hue = "r,g,b". */
export const Rings = ({
  cx,
  cy,
  count,
  maxR,
  minR,
  hue,
  p,
  offset,
  underlay,
}: {
  cx: number;
  cy: number;
  count: number;
  maxR: number;
  minR: number;
  hue: string;
  p: number;
  offset: number;
  underlay: number; // blurred underlay border width (lifts lit%)
}) => (
  <>
    {Array.from({ length: count }).map((_, i) => {
      const phase = (((p * count + i / count + offset) % 1) + 1) % 1;
      const r = minR + phase * (maxR - minR);
      const fade = Math.pow(1 - phase, 1.8);
      const op = 0.95 * fade;
      const w = 7 - 3 * phase;
      return (
        <div key={`ring-${i}`}>
          <div
            style={{
              position: "absolute",
              left: cx - r,
              top: cy - r,
              width: r * 2,
              height: r * 2,
              borderRadius: "50%",
              border: `${underlay}px solid rgba(${hue},${(0.24 * fade).toFixed(3)})`,
              filter: "blur(6px)",
              opacity: op,
            }}
          />
          <div
            style={{
              position: "absolute",
              left: cx - r,
              top: cy - r,
              width: r * 2,
              height: r * 2,
              borderRadius: "50%",
              border: `${w.toFixed(1)}px solid rgba(${hue},1)`,
              filter: "blur(1px)",
              opacity: op,
              boxShadow: `0 0 10px 2px rgba(${hue},0.55)`,
            }}
          />
        </div>
      );
    })}
  </>
);

export type Spark = { x: number; y: number; r: number; k: number; phase: number };

export const buildSparks = (seed: number, n: number): Spark[] => {
  const rand = mulberry32(seed);
  const out: Spark[] = [];
  for (let i = 0; i < n; i++) {
    out.push({
      x: 120 + rand() * 1040,
      y: 90 + rand() * 540,
      r: 1.5 + rand() * 2.5,
      k: 1 + Math.floor(rand() * 2),
      phase: rand() * Math.PI * 2,
    });
  }
  return out;
};

/** Twinkling sparkle dust in the source hue. */
export const Sparks = ({ sparks, p, hue }: { sparks: Spark[]; p: number; hue: string }) => (
  <>
    {sparks.map((d, i) => {
      const tw = 0.25 + 0.75 * Math.abs(Math.sin(2 * Math.PI * d.k * p + d.phase));
      return (
        <div
          key={`sp-${i}`}
          style={{
            position: "absolute",
            left: d.x - d.r,
            top: d.y - d.r,
            width: d.r * 2,
            height: d.r * 2,
            borderRadius: "50%",
            backgroundColor: "#D8FFF6",
            opacity: tw * 0.85,
            boxShadow: `0 0 6px 2px rgba(${hue},0.8)`,
          }}
        />
      );
    })}
  </>
);

/** Pulsing hero core at a ring source. cycles = pulses per loop (whole). */
export const Core = ({
  cx,
  cy,
  hue,
  p,
  cycles,
  size,
  phase,
}: {
  cx: number;
  cy: number;
  hue: string;
  p: number;
  cycles: number;
  size: number;
  phase: number;
}) => {
  const pulse = 1 + 0.18 * Math.sin(2 * Math.PI * cycles * p + phase);
  const ringOp = 0.55 + 0.25 * Math.sin(2 * Math.PI * cycles * p + phase);
  return (
    <div key={`core-${cx}-${cy}`}>
      <div
        style={{
          position: "absolute",
          left: cx - (size / 2) * pulse,
          top: cy - (size / 2) * pulse,
          width: size * pulse,
          height: size * pulse,
          borderRadius: "50%",
          background: `radial-gradient(circle, #FFFFFF 0%, #C8FFF4 45%, rgba(${hue},0.9) 100%)`,
          boxShadow: `0 0 36px 12px rgba(${hue},0.85), 0 0 70px 22px rgba(${hue},0.30)`,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: cx - size * 0.85,
          top: cy - size * 0.85,
          width: size * 1.7,
          height: size * 1.7,
          borderRadius: "50%",
          border: `2px solid rgba(${hue},0.75)`,
          opacity: ringOp,
        }}
      />
    </div>
  );
};

/** Soft drifting back-glow blob (moving background, low + soft). */
export const GlowBlob = ({
  x,
  y,
  w,
  h,
  hue,
  p,
  dx,
  dy,
  alpha,
}: {
  x: number;
  y: number;
  w: number;
  h: number;
  hue: string;
  p: number;
  dx: number;
  dy: number;
  alpha: number;
}) => (
  <div
    style={{
      position: "absolute",
      left: x + Math.cos(2 * Math.PI * p) * dx,
      top: y + Math.sin(2 * Math.PI * p) * dy,
      width: w,
      height: h,
      borderRadius: "50%",
      background: `radial-gradient(circle, rgba(${hue},${alpha}) 0%, rgba(${hue},${(alpha * 0.3).toFixed(3)}) 50%, rgba(0,0,0,0) 70%)`,
      filter: "blur(46px)",
    }}
  />
);
