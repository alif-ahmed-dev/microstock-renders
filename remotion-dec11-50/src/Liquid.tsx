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
 * LQ01..LQ07 — liquid iridescent fluid / premium gradient-mesh variants.
 * Deliberately NOT the flooded Adobe look (soft pastel mesh, blurred
 * holographic colour soup): these are vivid jewel tones (saturation
 * 88-100%) with hard visible structure — marble veins, ribbons, droplet
 * rings, woven lattice, ripple crests — drawn per-pixel on a 512x288
 * canvas (CSS-scaled to 1280x720) so veins stay tight, never washed out.
 * Every variant differs in GEOMETRY / flow topology, not just palette.
 * Loop: all motion is sin/cos of TAU*k*p with integer k, or orbits on
 * whole cycles, so frame 0 === frame 600 exactly. No text, no stars.
 */

const CW = 512;
const CH = 288;

/** Scratch output [hueDeg, saturationPct, lightnessPct] reused per pixel. */
type Out = [number, number, number];
type Field = (u: number, v: number, p: number, out: Out) => void;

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

const LiquidCanvas: FC<{ field: Field; label: string }> = ({ field, label }) => {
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
        const out: Out = [0, 95, 48];
        let i = 0;
        for (let y = 0; y < CH2; y++) {
          const v = y / CH2 - 0.5;
          for (let x = 0; x < CW2; x++) {
            const u = (x / CW2 - 0.5) * (CW2 / CH2);
            field(u, v, p, out);
            hslBytes(out[0], out[1], out[2], data, i);
            i += 4;
          }
        }
        ctx.putImageData(img, 0, 0);
      }
    }
    continueRender(handle);
  }, [field, handle, p, CW2, CH2]);

  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#12002e" }}>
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

/* ------------------------------------------------------------------ */
/* LQ01 — Marble vortex: off-centre whirlpool, spiral marble veins.   */
/* Adobe twin avoided: flooded results are centreless blurred mesh;   */
/* this has a single orbiting vortex core with hard spiral veining.  */
/* ------------------------------------------------------------------ */
const lq01: Field = (u, v, p, out) => {
  const cx = 0.22 * Math.cos(TAU * p);
  const cy = 0.13 * Math.sin(TAU * p);
  const dx = u - cx;
  const dy = v - cy;
  const r = Math.sqrt(dx * dx + dy * dy);
  const th = Math.atan2(dy, dx);
  const swirl = Math.sin(th * 3 + r * 13 - TAU * 2 * p + Math.sin(r * 6 - TAU * p) * 1.3);
  const veinS = Math.sin(th * 2 + r * 19 - TAU * 2 * p + swirl * 1.6);
  const vein = Math.pow(1 - Math.abs(veinS), 7);
  out[0] = 272 + 88 * swirl + 26 * Math.sin(r * 5 - TAU * p);
  out[1] = 96 - 34 * vein;
  out[2] = 40 + 13 * (0.5 + 0.5 * swirl) + 30 * vein - 8 * clamp01(r - 0.55);
};

/* ------------------------------------------------------------------ */
/* LQ02 — Diagonal ribbon currents: sharp parallel streams flowing   */
/* corner-to-corner, warped by a cross-current. Not a mesh: distinct */
/* ribbon bands with bright crests and deep troughs.                  */
/* ------------------------------------------------------------------ */
const lq02: Field = (u, v, p, out) => {
  const s = u * 0.78 + v * 1.18; // along-flow coordinate
  const c = -u * 1.18 + v * 0.78; // across-flow coordinate
  const warp = Math.sin(c * 4.6 + TAU * p) * 0.55 + Math.sin(c * 9.5 - TAU * 2 * p) * 0.18;
  const band = Math.sin((s + warp * 0.28) * 11 - TAU * 3 * p);
  const crest = Math.pow(0.5 + 0.5 * band, 3);
  const fine = Math.sin((s - warp * 0.2) * 27 - TAU * 3 * p + c * 2.2);
  const vein = Math.pow(1 - Math.abs(fine), 9);
  out[0] = 196 + 74 * band + 30 * Math.sin(c * 3.1 + TAU * p);
  out[1] = 97 - 30 * vein;
  out[2] = 34 + 24 * crest + 26 * vein;
};

/* ------------------------------------------------------------------ */
/* LQ03 — Oil-droplet metaballs: seven droplets orbit on whole       */
/* cycles, merge and split; iridescent rings contour the merged      */
/* field. Geometry is cellular/blob topology, unlike mesh gradients. */
/* ------------------------------------------------------------------ */
const dropRand = mulberry32(7301);
const DROPS = Array.from({ length: 7 }, (_, i) => ({
  bx: (dropRand() - 0.5) * 1.55,
  by: (dropRand() - 0.5) * 0.72,
  ox: 0.1 + dropRand() * 0.16,
  oy: 0.06 + dropRand() * 0.1,
  k: i % 3 === 0 ? 2 : 1,
  dir: i % 2 === 0 ? 1 : -1,
  ph: dropRand() * TAU,
  amp: 0.75 + dropRand() * 0.65,
  sharp: 26 + dropRand() * 30,
}));
const lq03: Field = (u, v, p, out) => {
  let f = 0;
  for (let i = 0; i < DROPS.length; i++) {
    const d = DROPS[i];
    const cx = d.bx + d.ox * Math.cos(d.dir * TAU * d.k * p + d.ph);
    const cy = d.by + d.oy * Math.sin(d.dir * TAU * d.k * p + d.ph);
    const dx = u - cx;
    const dy = (v - cy) * 1.35;
    const q = 1 / (1 + (dx * dx + dy * dy) * d.sharp);
    f += d.amp * q * q;
  }
  const ring = Math.sin(f * 16 - TAU * 2 * p);
  const edge = Math.pow(1 - Math.abs(Math.sin(f * 8 - TAU * p)), 6);
  out[0] = 318 - 150 * clamp01(f * 0.85) + 34 * ring;
  out[1] = 97 - 36 * edge;
  out[2] = 36 + 20 * clamp01(f) + 9 * ring + 24 * edge;
};

/* ------------------------------------------------------------------ */
/* LQ04 — Lava columns: vertical molten streams rising, pinched by   */
/* horizontal strata. Flow direction is straight up — the opposite   */
/* of the diagonal/horizontal waves flooding Adobe.                   */
/* ------------------------------------------------------------------ */
const lq04: Field = (u, v, p, out) => {
  const pinch = Math.sin(v * 8.5 - TAU * 2 * p) * 0.16 + Math.sin(v * 3.4 + TAU * p) * 0.1;
  const col = Math.sin((u + pinch) * 15.5);
  const rise = Math.sin(v * 12 - TAU * 3 * p + col * 2.4);
  const core = Math.pow(0.5 + 0.5 * col, 2.4);
  const vein = Math.pow(1 - Math.abs(Math.sin((u - pinch) * 31 + rise * 1.8)), 8);
  out[0] = 348 + 52 * col + 30 * rise; // ruby -> magenta -> violet, orange crests
  out[1] = 98 - 28 * vein;
  out[2] = 33 + 23 * core + 8 * (0.5 + 0.5 * rise) + 24 * vein;
};

/* ------------------------------------------------------------------ */
/* LQ05 — Ripple interference: three orbiting sources, concentric    */
/* wavefronts interfere into a moire crest lattice. Ring geometry,   */
/* not blobs or mesh.                                                 */
/* ------------------------------------------------------------------ */
const lq05: Field = (u, v, p, out) => {
  const ax = -0.48 + 0.14 * Math.cos(TAU * p);
  const ay = -0.16 + 0.1 * Math.sin(TAU * p);
  const bx = 0.5 + 0.14 * Math.cos(-TAU * p + 2.1);
  const by = 0.14 + 0.1 * Math.sin(-TAU * p + 2.1);
  const cx = 0.02 + 0.3 * Math.cos(TAU * 2 * p + 4.2);
  const cy = 0.3 * Math.sin(TAU * 2 * p + 4.2);
  const da = Math.sqrt((u - ax) * (u - ax) + (v - ay) * (v - ay));
  const db = Math.sqrt((u - bx) * (u - bx) + (v - by) * (v - by));
  const dc = Math.sqrt((u - cx) * (u - cx) + (v - cy) * (v - cy));
  const s =
    Math.sin(da * 30 - TAU * 3 * p) +
    Math.sin(db * 26 - TAU * 3 * p + 1.7) +
    0.7 * Math.sin(dc * 36 - TAU * 2 * p + 3.9);
  const crest = Math.pow(clamp01(s / 2.7), 2);
  const vein = Math.pow(1 - Math.abs(Math.sin(s * 2.6)), 7);
  out[0] = 222 + 78 * (s / 2.7) + 24 * Math.sin((u + v) * 3 - TAU * p);
  out[1] = 96 - 32 * vein;
  out[2] = 37 + 22 * crest + 10 * (0.5 + 0.5 * (s / 2.7)) + 22 * vein;
};

/* ------------------------------------------------------------------ */
/* LQ06 — Braided weave: interlaced horizontal/vertical liquid       */
/* strands (warped lattice) with magenta seams where strands cross.  */
/* A woven topology — nothing like a gradient mesh.                   */
/* ------------------------------------------------------------------ */
const lq06: Field = (u, v, p, out) => {
  const warpX = Math.sin(v * 7.5 - TAU * 2 * p) * 0.09;
  const warpY = Math.sin(u * 7.5 + TAU * p) * 0.09;
  const strandA = Math.sin((u + warpX) * 17 - TAU * p);
  const strandB = Math.sin((v + warpY) * 17 + TAU * 2 * p);
  const weave = strandA * strandB;
  const seam = Math.pow(1 - Math.abs(weave), 5);
  const flow = Math.sin((u * 1.4 - v) * 4.5 - TAU * 2 * p);
  out[0] = 158 + 62 * weave + 44 * flow + 120 * seam * seam;
  out[1] = 96 - 18 * seam;
  out[2] = 36 + 20 * (0.5 + 0.5 * weave) + 16 * seam;
};

/* ------------------------------------------------------------------ */
/* LQ07 — Three-arm whirlpool: spiral arms rotate around a bright    */
/* tight core, radial marble veins between arms. Rotational motion,  */
/* distinct from LQ01's single off-centre vortex (arm count + core). */
/* ------------------------------------------------------------------ */
const lq07: Field = (u, v, p, out) => {
  const dx = u - 0.1 * Math.sin(TAU * p);
  const dy = (v - 0.06 * Math.cos(TAU * p)) * 1.25;
  const r = Math.sqrt(dx * dx + dy * dy);
  const th = Math.atan2(dy, dx);
  const arm = Math.sin(th * 3 + r * 9.5 - TAU * 2 * p);
  const marble = Math.sin(r * 24 - TAU * 3 * p + arm * 2.6 + Math.sin(th * 5 - TAU * p));
  const vein = Math.pow(1 - Math.abs(marble), 8);
  const coreQ = 1 / (1 + r * r * 55);
  const core = coreQ * coreQ;
  out[0] = 258 + 82 * arm + 30 * marble - 60 * core;
  out[1] = 97 - 38 * vein - 30 * core;
  out[2] = 36 + 16 * (0.5 + 0.5 * arm) + 9 * (0.5 + 0.5 * marble) + 26 * vein + 34 * core;
};

export const LQ01: FC = () => <LiquidCanvas field={lq01} label="LQ01" />;
export const LQ02: FC = () => <LiquidCanvas field={lq02} label="LQ02" />;
export const LQ03: FC = () => <LiquidCanvas field={lq03} label="LQ03" />;
export const LQ04: FC = () => <LiquidCanvas field={lq04} label="LQ04" />;
export const LQ05: FC = () => <LiquidCanvas field={lq05} label="LQ05" />;
export const LQ06: FC = () => <LiquidCanvas field={lq06} label="LQ06" />;
export const LQ07: FC = () => <LiquidCanvas field={lq07} label="LQ07" />;
