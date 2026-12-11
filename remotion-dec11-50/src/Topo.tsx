import { useEffect, useMemo, useRef, type FC } from "react";
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  useCurrentFrame,
  useVideoConfig,
  useCurrentScale,
} from "remotion";
import { GRAIN, TAU, mulberry32 } from "./shared";

/**
 * TP01..TP06 — topographic contour-flow variants.
 * Deliberately NOT the flooded Adobe look (thin white/grey/red outline
 * contours on flat black, or black-and-white line art): these are FILLED
 * saturated colour bands between contours, with a dark contour line on
 * every band boundary, a within-band relief bevel, and a drifting sheen,
 * so they read as coloured terrain, never a static map.
 * Height fields flow on whole cycles (orbiting peaks, phase-shifted
 * waves, meandering river, pulsing rim) so contour lines migrate and
 * frame 0 === frame 600 exactly. Per-pixel on a 640x360 canvas,
 * CSS-scaled to 1280x720. No text, no stars.
 */

const CW = 640;
const CH = 360;

/** Scratch output [height01, hueOverrideDeg or -1, lightBoost]. */
type Out = [number, number, number];
type HeightField = (u: number, v: number, p: number, out: Out) => void;
type Ramp = { hueLo: number; hueHi: number; bands: number };

const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);

/** Fast HSL -> RGB bytes (no trig), guarantees saturated output. */
function hslBytes(h: number, sPct: number, lPct: number, data: Uint8ClampedArray, i: number) {
  const s = sPct / 100;
  const l = lPct / 100;
  const c = (1 - Math.abs(2 * l - 1)) * s;
  const hp = (((h % 360) + 360) % 360) / 60;
  const x = c * (1 - Math.abs((hp % 2) - 1));
  const m = l - c / 2;
  let r = 0;
  let g = 0;
  let b = 0;
  if (hp < 1) { r = c; g = x; }
  else if (hp < 2) { r = x; g = c; }
  else if (hp < 3) { g = c; b = x; }
  else if (hp < 4) { g = x; b = c; }
  else if (hp < 5) { r = x; b = c; }
  else { r = c; b = x; }
  data[i] = (r + m) * 255;
  data[i + 1] = (g + m) * 255;
  data[i + 2] = (b + m) * 255;
  data[i + 3] = 255;
}

const TopoCanvas: FC<{ field: HeightField; ramp: Ramp; label: string }> = ({
  field,
  ramp,
  label,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const ref = useRef<HTMLCanvasElement>(null);
  const scale = useCurrentScale();
  const factor = Math.min(scale, 2);
  const CW2 = CW * factor;
  const CH2 = CH * factor;
  // One delay handle per frame; drawing is synchronous in the effect,
  // then the handle is released so capture happens after the paint.
  const handle = useMemo(() => delayRender(label), [label, frame]);

  useEffect(() => {
    const canvas = ref.current;
    if (canvas) {
      const ctx = canvas.getContext("2d");
      if (ctx) {
        const img = ctx.createImageData(CW2, CH2);
        const data = img.data;
        const out: Out = [0, -1, 0];
        let i = 0;
        for (let y = 0; y < CH2; y++) {
          const v = y / CH2 - 0.5;
          for (let x = 0; x < CW2; x++) {
            const u = (x / CW2 - 0.5) * (CW2 / CH2);
            out[1] = -1;
            out[2] = 0;
            field(u, v, p, out);
            const h = clamp01(out[0]);
            // Filled bands: quantise height; hue follows the band index.
            const scaled = h * ramp.bands;
            const band = Math.min(ramp.bands - 1, Math.floor(scaled));
            const frac = scaled - Math.floor(scaled);
            const t = ramp.bands <= 1 ? 0 : band / (ramp.bands - 1);
            let hue = ramp.hueLo + (ramp.hueHi - ramp.hueLo) * t;
            if (out[1] >= 0) hue = out[1];
            // Relief bevel inside each band + drifting sheen (whole cycles).
            const bevel = (frac - 0.5) * 13;
            const sheen = 6.5 * Math.sin((u * 2.1 + v * 3.2) * 2.6 - TAU * 2 * p);
            let light = 36 + 20 * t + bevel + sheen + out[2];
            let sat = 94;
            // Dark contour line on every band boundary.
            const dEdge = Math.min(frac, 1 - frac);
            const line = clamp01(1 - dEdge / 0.075);
            if (line > 0) {
              light = light * (1 - 0.62 * line) + 13 * line;
              sat = sat * (1 - 0.25 * line);
            }
            hslBytes(hue, sat, Math.max(12, Math.min(68, light)), data, i);
            i += 4;
          }
        }
        ctx.putImageData(img, 0, 0);
      }
    }
    continueRender(handle);
  }, [field, handle, p, ramp, CW2, CH2]);

  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#0a1030" }}>
      <canvas
        ref={ref}
        width={CW2}
        height={CH2}
        style={{ width: "100%", height: "100%", display: "block" }}
      />
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage: GRAIN,
          opacity: 0.07,
          mixBlendMode: "overlay",
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};

/** Rational (exp-free) peak falloff, cheap on GitHub runners. */
const peak = (dx: number, dy: number, sharp: number) => {
  const q = 1 / (1 + (dx * dx + dy * dy) * sharp);
  return q * q;
};

/* ------------------------------------------------------------------ */
/* TP01 — Twin peaks: two summits orbit slowly around each other,   */
/* saddle between them rises/falls; contours migrate as peaks move. */
/* ------------------------------------------------------------------ */
const tp01: HeightField = (u, v, p, out) => {
  const ax = -0.42 + 0.13 * Math.cos(TAU * p);
  const ay = -0.08 + 0.09 * Math.sin(TAU * p);
  const bx = 0.44 + 0.13 * Math.cos(TAU * p + Math.PI);
  const by = 0.1 + 0.09 * Math.sin(TAU * p + Math.PI);
  const saddle = 0.16 + 0.07 * Math.sin(TAU * 2 * p);
  out[0] =
    0.08 +
    0.92 * peak(u - ax, (v - ay) * 1.3, 7.5) +
    0.8 * peak(u - bx, (v - by) * 1.3, 9.5) +
    saddle * peak(u, v * 1.3, 3.2) +
    0.05 * Math.sin(u * 6 + v * 4 - TAU * p);
};

/* ------------------------------------------------------------------ */
/* TP02 — Canyon: a meandering river valley cuts top-to-bottom;      */
/* contour bands parallel the river, walls rise on both sides, and   */
/* a downstream phase ripple makes the valley floor flow.            */
/* ------------------------------------------------------------------ */
const tp02: HeightField = (u, v, p, out) => {
  const riverX =
    0.34 * Math.sin(v * 4.4 + TAU * p) + 0.14 * Math.sin(v * 9.2 - TAU * 2 * p);
  const d = Math.abs(u - riverX);
  const wall = clamp01(d * 1.25);
  const strata = 0.07 * Math.sin(v * 13 - TAU * 3 * p + d * 6);
  const side = 0.08 * Math.sin(u * 5.2 + TAU * p) * wall;
  out[0] = 0.04 + 0.88 * wall * wall + strata + side;
  if (d < 0.055) {
    // Bright teal river ribbon on the valley floor.
    out[1] = 178;
    out[2] = 14 + 6 * Math.sin(v * 16 - TAU * 3 * p);
  }
};

/* ------------------------------------------------------------------ */
/* TP03 — Archipelago: six islands of different heights bob on       */
/* whole cycles over a banded sea; coastlines expand and shrink.     */
/* ------------------------------------------------------------------ */
const isleRand = mulberry32(4103);
const ISLES = Array.from({ length: 6 }, (_, i) => ({
  x: (isleRand() - 0.5) * 1.6,
  y: (isleRand() - 0.5) * 0.78,
  sharp: 14 + isleRand() * 26,
  amp: 0.55 + isleRand() * 0.5,
  k: i % 2 === 0 ? 1 : 2,
  ph: isleRand() * TAU,
}));
const tp03: HeightField = (u, v, p, out) => {
  let h = 0.1 + 0.05 * Math.sin(u * 5 - TAU * 2 * p) * Math.sin(v * 7 + TAU * p);
  for (let i = 0; i < ISLES.length; i++) {
    const s = ISLES[i];
    const bob = 0.82 + 0.3 * Math.sin(TAU * s.k * p + s.ph);
    h += s.amp * bob * peak(u - s.x, (v - s.y) * 1.35, s.sharp);
  }
  out[0] = h;
};

/* ------------------------------------------------------------------ */
/* TP04 — Wave-interference terrain: two crossing wave trains plus   */
/* a diagonal third; crests travel in opposite directions, contour   */
/* cells open, close and migrate. No peaks at all — pure interference*/
/* ------------------------------------------------------------------ */
const tp04: HeightField = (u, v, p, out) => {
  out[0] =
    0.5 +
    0.24 * Math.sin(u * 8.6 - TAU * 2 * p + Math.sin(v * 4.2 + TAU * p) * 1.4) +
    0.24 * Math.sin(v * 11.4 + TAU * 2 * p + Math.sin(u * 3.6 - TAU * p) * 1.4) +
    0.13 * Math.sin((u + v) * 6.8 - TAU * 3 * p);
};

/* ------------------------------------------------------------------ */
/* TP05 — Crater: a ring rim orbits gently, rim height pulses, the   */
/* caldera floor glows magenta-orange and breathes. Ring topology.   */
/* ------------------------------------------------------------------ */
const tp05: HeightField = (u, v, p, out) => {
  const cx = 0.16 * Math.cos(TAU * p);
  const cy = 0.09 * Math.sin(TAU * p);
  const dx = u - cx;
  const dy = (v - cy) * 1.3;
  const r = Math.sqrt(dx * dx + dy * dy);
  const rimR = 0.42 + 0.03 * Math.sin(TAU * 2 * p);
  const rimD = (r - rimR) * 4.6;
  const rimQ = 1 / (1 + rimD * rimD);
  const rim = rimQ * rimQ * (0.86 + 0.14 * Math.sin(TAU * 2 * p + Math.atan2(dy, dx) * 3));
  const outer = 0.34 * peak(dx, dy, 1.6);
  out[0] = 0.06 + rim + outer + 0.04 * Math.sin(r * 16 - TAU * 2 * p);
  if (r < rimR - 0.13) {
    // Breathing caldera floor inside the rim.
    out[1] = 18 + 26 * (0.5 + 0.5 * Math.sin(r * 12 - TAU * 2 * p));
    out[2] = 10 + 8 * Math.sin(TAU * 2 * p - r * 9);
  }
};

/* ------------------------------------------------------------------ */
/* TP06 — Terraced escarpment: a diagonal ramp cut by travelling     */
/* ridge waves; terrace bands march steadily across the frame and    */
/* loop by whole phase cycles.                                       */
/* ------------------------------------------------------------------ */
const tp06: HeightField = (u, v, p, out) => {
  const rampCoord = u * 0.62 + v * 0.78;
  const ridge = Math.sin(
    (u - v) * 7.8 - TAU * 2 * p + Math.sin(rampCoord * 5 + TAU * p) * 1.6,
  );
  out[0] =
    0.5 +
    0.42 * rampCoord +
    0.17 * ridge +
    0.06 * Math.sin(u * 9 + v * 6 - TAU * 3 * p);
};

export const TP01: FC = () => (
  <TopoCanvas field={tp01} ramp={{ hueLo: 205, hueHi: 348, bands: 15 }} label="TP01" />
);
export const TP02: FC = () => (
  <TopoCanvas field={tp02} ramp={{ hueLo: 168, hueHi: 322, bands: 14 }} label="TP02" />
);
export const TP03: FC = () => (
  <TopoCanvas field={tp03} ramp={{ hueLo: 212, hueHi: 28, bands: 15 }} label="TP03" />
);
export const TP04: FC = () => (
  <TopoCanvas field={tp04} ramp={{ hueLo: 258, hueHi: 392, bands: 14 }} label="TP04" />
);
export const TP05: FC = () => (
  <TopoCanvas field={tp05} ramp={{ hueLo: 196, hueHi: 96, bands: 15 }} label="TP05" />
);
export const TP06: FC = () => (
  <TopoCanvas field={tp06} ramp={{ hueLo: 152, hueHi: 318, bands: 16 }} label="TP06" />
);
