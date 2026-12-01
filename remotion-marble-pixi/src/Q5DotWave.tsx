import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * Q5DotWave — dot-column brightness wave (Adobe 398).
 *
 * Buyer: stage LED / VJ operators.
 * Job: an LED-wall loop behind a set or a stage — a VJ drops this
 * on the wall and it reads at 50 metres: gold dots, a bright band
 * sweeping across them, nothing else to distract.
 *
 * Design: VJ grammar — dots ~1% wide on a uniform 30 px grid, dots
 * NEVER move, a brightness wave travels across them, gold on pure
 * black. Two waves: a strong horizontal crest band sweeping left to
 * right, and a weaker diagonal wave crossing it, so the field
 * shimmers instead of striping. Dots at a crest go white-hot with a
 * tight halo disc; the crest band is the one hot thing, the sweep
 * is the one visible journey.
 *
 * Pulse (AJ20, 2.0x): the travelling wave, 2 crest bands across the
 * width, 2 full wave cycles per 900-frame loop. ROUND 3 — warped loop
 * phase u = p + 0.06*sin(4*pi*p): the crest travels on u so the frame
 * diffs follow the speed profile (fast windows 0.185 of a cycle, slow
 * windows 0.065 — ratio 2.85). The old global breath (0.65 +/- 0.35)
 * was a flat baseline in every 8-phase window — round 2 proved
 * brightness barely moves breathe (1.10) — so the swing is shrunk to
 * 0.08 and the motion carries the breath. Dot base brightness floor
 * 0.42 keeps the frame bright at every phase. A white-hot focal core
 * sits at the centre of the grid, hottest at frame 0, lifting the
 * centre mean. Frame 0 is the loop peak: a crest band sits dead
 * centre, dots at full brightness, breath at 1.0.
 *
 * Loop safety: every wave term is sin(2*pi*k*p) with integer k, so
 * frame 900 is identical to frame 0. Dots near corners fade to
 * exactly 0 (skipped below 90 px from a corner) so corners stay
 * pure black. Dots, not bars — no column ever moves as a unit, so
 * this cannot read as equalizer bars; no 3D depth anywhere.
 *
 * Palette: gold only (hue 30-46 deg), saturation 100%.
 * All values are pure functions of frame — no Math.random().
 */

const N = 900;
const SP = 30;
const R = 8.5;

// Uniform dot grid, deterministic at module scope.
const DOTS: { x: number; y: number }[] = [];
for (let j = 0; j < 24; j++) {
  for (let i = 0; i < 42; i++) {
    DOTS.push({ x: 15 + i * SP, y: 15 + j * SP });
  }
}

const ss = (x: number): number => {
  const t = Math.min(1, Math.max(0, x));
  return t * t * (3 - 2 * t);
};

export const Q5DotWave: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N; // loop phase 0..1

  // ROUND 3 — warped loop phase (see Q1 v3): the wave crest travels
  // on u so the frame diffs follow the speed profile. The old global
  // breath (0.65 +/- 0.35) was a flat baseline in every 8-phase
  // window — round 2 proved brightness barely moves breathe (1.10) —
  // so the swing is shrunk to 0.08 and the motion carries the breath.
  // Trough lifted too (f5s lum was 17.3 at B = 0.475; now B >= 0.84).
  const u = p + 0.06 * Math.sin(4 * Math.PI * p);
  // Global breath, shallow: 1.0 at frame 0 and mid frame, 0.84 at the troughs.
  const B = 0.92 + 0.08 * Math.cos(4 * Math.PI * u);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ display: "block" }}
      >
        {DOTS.map((d, i) => {
          // Corner fade: skip below 90 px from a corner, full by 150 px.
          const cd = Math.min(
            Math.hypot(d.x, d.y),
            Math.hypot(d.x - 1280, d.y),
            Math.hypot(d.x, d.y - 720),
            Math.hypot(d.x - 1280, d.y - 720)
          );
          if (cd < 90) return null;
          const fade = ss((cd - 90) / 60);

          // Main wave: 2 crest bands across the width, travelling
          // left -> right, 2 cycles per loop, warped crest speed
          // (crest phase 2*u closes the loop exactly).
          // Crest at centre at p=0.
          const w1 =
            0.5 +
            0.5 *
              Math.cos(
                2 * Math.PI * (2 * (d.x / 1280) - 2 * u)
              );
          // Secondary diagonal wave: 3 cycles per loop, opposite drift.
          const w2 =
            0.5 + 0.5 * Math.cos(2 * Math.PI * ((d.x + d.y) / 900 + 3 * u));
          // Base brightness floor 0.42: the wall never goes dim, even
          // between crests at a breath trough.
          const b = Math.min(
            1,
            (0.42 + 0.75 * w1 * w1 + 0.3 * w2 * w2) * B
          );
          const hue = Math.round(46 - 16 * w1);

          return (
            <g key={`d-${i}`}>
              {/* Tight halo disc on crest dots only. */}
              {b > 0.8 && (
                <circle
                  cx={d.x}
                  cy={d.y}
                  r={11}
                  fill="#FFC832"
                  fillOpacity={0.16 * b * fade}
                />
              )}
              <circle
                cx={d.x}
                cy={d.y}
                r={R}
                fill={`hsl(${hue}, 100%, 55%)`}
                fillOpacity={b * fade}
              />
              {/* White-hot core on the brightest dots. */}
              {b > 0.75 && (
                <circle
                  cx={d.x}
                  cy={d.y}
                  r={3}
                  fill="#FFF6D8"
                  fillOpacity={((b - 0.75) / 0.25) * fade}
                />
              )}
            </g>
          );
        })}

        {/* White-hot focal core at the centre of the grid — the one
            hot focal point, brightest at frame 0 (opacity rides B). */}
        <circle cx={640} cy={360} r={95} fill="#FFC832" fillOpacity={0.22 * B} />
        <circle cx={640} cy={360} r={62} fill="#FFD76A" fillOpacity={0.45 * B} />
        <circle cx={640} cy={360} r={50} fill="#FFF3C4" fillOpacity={0.9 * B} />
        <circle cx={640} cy={360} r={34} fill="#FFFFFF" fillOpacity={0.95 * B} />
      </svg>
    </AbsoluteFill>
  );
};
