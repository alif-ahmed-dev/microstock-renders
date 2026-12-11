import React, { useEffect, useMemo, useRef } from "react";
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  useCurrentFrame,
  useVideoConfig,
  useCurrentScale,
} from "remotion";
import { GRAIN, TAU, W, H, hsl, mulberry32 } from "./shared";

/**
 * OP05V2 / DC05V2 / LQ03V2 — remakes of the three weak Dec 11 previews
 * (flat rainbow stripes, sparse medallions on empty cells, few droplets
 * on a flat red field). Originals in OpArt.tsx / Deco.tsx / Liquid.tsx
 * are untouched; these are denser, layered, full-frame replacements.
 *
 * Hard rules kept from the batch: 1280x720, 60 fps, 600 frames, pure
 * function of p = frame/durationInFrames, WHOLE cycles only so frame 0
 * == frame 600, moving background, tight glow only, no text, no star
 * polygons, deep saturated colour edge to edge (no flat/dead areas),
 * fastest temporal cycle 2 per 10 s (flicker-safe).
 *
 * Similar-content stance (Adobe, Dec 11 check): op-art there is B/W
 * hypnosis spirals, deco is gold ornament on black / comic sunbursts,
 * liquid is blurred pastel/holographic soup. All three remakes stay
 * coloured, structured and filled — none is a twin of the flooded look.
 */

type Ctx = CanvasRenderingContext2D;
type Draw = (ctx: Ctx, p: number) => void;

const frac = (x: number) => x - Math.floor(x);

/** Moving diagonal background gradient (background itself always shifts). */
function bgGrad(ctx: Ctx, p: number, h1: number, h2: number, l1 = 16, l2 = 23) {
  const dx = Math.cos(TAU * p) * 260;
  const dy = Math.sin(TAU * p) * 160;
  const g = ctx.createLinearGradient(-dx, -dy, W + dx, H + dy);
  g.addColorStop(0, hsl(h1, 88, l1));
  g.addColorStop(0.55, hsl((h1 + h2) / 2, 90, (l1 + l2) / 2 + 3));
  g.addColorStop(1, hsl(h2, 88, l2));
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
}

/** Full-frame 1280x720 canvas, same delayRender pattern as OpArt/Deco. */
const CanvasArt: React.FC<{ draw: Draw; bg: string }> = ({ draw, bg }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const ref = useRef<HTMLCanvasElement>(null);
  const p = frame / durationInFrames;
  const scale = useCurrentScale();
  useEffect(() => {
    const handle = delayRender();
    const ctx = ref.current?.getContext("2d");
    if (ctx) {
      ctx.setTransform(scale, 0, 0, scale, 0, 0);
      draw(ctx, p);
    }
    continueRender(handle);
  }, [frame, p, draw, scale]);
  return (
    <AbsoluteFill style={{ background: bg, overflow: "hidden" }}>
      <canvas ref={ref} width={W * scale} height={H * scale} style={{ width: W, height: H }} />
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/* OP05V2 — Riley stripes with optical bulge + fold shading.
 * Vertical jewel stripes (teal/emerald/amber/coral/magenta/violet,
 * deliberately NOT spectrum order) warped in 2D around two travelling
 * gaussian bulges: the warp magnifies stripe width near each bulge
 * centre (swell) and compresses it in a ring around it, so the whole
 * pleated field bends and breathes as the bulges orbit in opposite
 * phase (1 cycle). Each stripe is built from 8 sub-bands whose
 * lightness follows a fold profile (dark edges, lit centre), giving a
 * 3D pleated-curtain read that follows the warp exactly because the
 * sub-band edges share one warped point grid. Thin dark separators,
 * pale quarter-stripe pinstripes and faint contour rings around each
 * bulge (also pushed through the same warp) layer the detail. The
 * Riley wave runs downward, 2 cycles; a soft sheen band travels with
 * it. Vs Adobe: coloured pleated bulge geometry, no B/W spiral.      */
/* ------------------------------------------------------------------ */
const OP05_JEWELS: ReadonlyArray<readonly [number, number, number]> = [
  [178, 96, 42], // teal
  [152, 92, 38], // emerald
  [42, 100, 52], // amber
  [14, 100, 54], // coral
  [328, 96, 48], // magenta
  [268, 92, 50], // violet
];
const drawOP05V2: Draw = (ctx, p) => {
  bgGrad(ctx, p, 252, 318, 15, 22);
  const stripeW = 48;
  const subs = 8; // fold sub-bands per stripe
  const subW = stripeW / subs;
  const stripes = 30; // x0 from -112 to 1344: covers warp + wave swing
  const cols = stripes * subs + 1;
  const y0 = -42;
  const yStep = 12;
  const rows = Math.floor((H + 84) / yStep) + 1;

  // Two bulges orbiting in opposite phase, whole cycles only.
  const bulges = [
    {
      x: 640 + Math.cos(TAU * p) * 370,
      y: 360 + Math.sin(TAU * p) * 205,
      sigma: 172 + 12 * Math.sin(TAU * 2 * p),
      strength: 0.95,
    },
    {
      x: 640 - Math.cos(TAU * p) * 370,
      y: 360 - Math.sin(TAU * p) * 205,
      sigma: 156 - 12 * Math.sin(TAU * 2 * p),
      strength: 0.82,
    },
  ];

  // One shared warped point grid: adjacent sub-bands/stripes share edge
  // points exactly, so the field can never tear or leave gaps.
  const warp = (x0: number, y: number): readonly [number, number] => {
    let x =
      x0 +
      30 * Math.sin(TAU * (2 * (y / H) - 2 * p) + (x0 / stripeW) * 0.5);
    let yy = y;
    for (const b of bulges) {
      const dx = x0 - b.x;
      const dy = y - b.y;
      const g = Math.exp(-(dx * dx + dy * dy) / (2 * b.sigma * b.sigma));
      x += dx * b.strength * g;
      yy += dy * b.strength * 0.5 * g;
    }
    return [x, yy];
  };
  const gx = new Float32Array(cols * rows);
  const gy = new Float32Array(cols * rows);
  for (let c = 0; c < cols; c++) {
    const x0 = -112 + c * subW;
    for (let r = 0; r < rows; r++) {
      const [x, y] = warp(x0, y0 + r * yStep);
      gx[c * rows + r] = x;
      gy[c * rows + r] = y;
    }
  }
  const traceCol = (c: number, reverse: boolean) => {
    if (!reverse) {
      for (let r = 0; r < rows; r++) {
        if (r === 0) ctx.moveTo(gx[c * rows + r], gy[c * rows + r]);
        else ctx.lineTo(gx[c * rows + r], gy[c * rows + r]);
      }
    } else {
      for (let r = rows - 1; r >= 0; r--) {
        ctx.lineTo(gx[c * rows + r], gy[c * rows + r]);
      }
    }
  };

  // Pleated stripe fills: fold profile dark -> lit centre -> dark.
  const hueBreathe = 7 * Math.sin(TAU * p);
  for (let s = 0; s < stripes; s++) {
    const [hue, sat, baseL] = OP05_JEWELS[s % OP05_JEWELS.length];
    for (let b = 0; b < subs; b++) {
      const t = (b + 0.5) / subs;
      const fold = Math.pow(Math.sin(Math.PI * t), 0.75);
      ctx.fillStyle = hsl(
        hue + hueBreathe + 6 * fold,
        sat,
        baseL - 23 + 46 * fold,
      );
      ctx.beginPath();
      traceCol(s * subs + b, false);
      traceCol(s * subs + b + 1, true);
      ctx.closePath();
      ctx.fill();
    }
  }

  // Travelling sheen: two soft light bands running downward with the
  // wave (2 cycles, wrap by one band spacing; gradient is zero well
  // before either edge, so the wrap is invisible).
  const sheenSpan = H + 320;
  for (let k = 0; k < 2; k++) {
    const cy = frac(2 * p + k / 2) * sheenSpan - 160;
    const g = ctx.createLinearGradient(0, cy - 95, 0, cy + 95);
    g.addColorStop(0, "rgba(255,255,255,0)");
    g.addColorStop(0.5, "rgba(255,255,255,0.10)");
    g.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, cy - 95, W, 190);
  }

  // Fine contour overlay, all following the same warp:
  // (a) pale quarter-stripe pinstripes inside every pleat;
  ctx.strokeStyle = "rgba(255,255,255,0.20)";
  ctx.lineWidth = 2;
  ctx.beginPath();
  for (let c = 2; c < cols - 1; c += 2) {
    if (c % subs === 0) continue; // stripe boundaries get separators
    for (let r = 0; r < rows; r++) {
      if (r === 0) ctx.moveTo(gx[c * rows + r], gy[c * rows + r]);
      else ctx.lineTo(gx[c * rows + r], gy[c * rows + r]);
    }
  }
  ctx.stroke();
  // (b) faint contour rings around each bulge, distorted by the warp.
  ctx.strokeStyle = "rgba(255,255,255,0.13)";
  ctx.lineWidth = 2;
  for (const b of bulges) {
    for (let rad = 62; rad <= 302; rad += 48) {
      ctx.beginPath();
      for (let a = 0; a <= 64; a++) {
        const th = (a / 64) * TAU;
        const [x, y] = warp(b.x + Math.cos(th) * rad, b.y + Math.sin(th) * rad);
        if (a === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.closePath();
      ctx.stroke();
    }
  }

  // Thin dark separators on every stripe boundary, on top.
  ctx.strokeStyle = hsl(268, 72, 13, 0.88);
  ctx.lineWidth = 3;
  ctx.beginPath();
  for (let s = 0; s <= stripes; s++) {
    const c = s * subs;
    for (let r = 0; r < rows; r++) {
      if (r === 0) ctx.moveTo(gx[c * rows + r], gy[c * rows + r]);
      else ctx.lineTo(gx[c * rows + r], gy[c * rows + r]);
    }
  }
  ctx.stroke();
};
export const OP05V2: React.FC = () => <CanvasArt draw={drawOP05V2} bg="#1c0b3a" />;

/* ------------------------------------------------------------------ */
/* DC05V2 — Deco fan medallion wall, dense.
 * The medallion identity of DC05 (concentric arch bands, radial gold
 * spokes, centre sun dot) rebuilt at DC01 wall density: big
 * overlapping semicircle fans (R 162) in offset rows cover ~78% of
 * the frame, alternating up/down by row, and every gap between fans
 * is filled with a filled diamond-lattice (alternating jewel
 * diamonds, gold rules, diagonal lattice lines, centre dots) over a
 * moving navy->burgundy ground — no empty cells anywhere. A diagonal
 * breathing wave (2 cycles) swells each fan and lifts its lightness
 * in turn. Burgundy/teal/emerald/navy with gold linework only.
 * Vs Adobe: filled deep-colour medallion wall, never gold-on-black. */
/* ------------------------------------------------------------------ */
const DC05_GOLD = hsl(45, 95, 58);
const DC05_PALETTE: ReadonlyArray<readonly [number, number, number]> = [
  [345, 82, 34], // burgundy
  [186, 90, 34], // teal
  [158, 85, 32], // emerald
  [226, 85, 36], // navy
];
const drawDC05V2: Draw = (ctx, p) => {
  bgGrad(ctx, p, 226, 345, 17, 24);

  // Diamond-lattice ground: filled diamonds scrolling two periods per
  // loop (colour depends on column parity only, so the wrap is exact),
  // diagonal lattice lines over them.
  const latStep = 76;
  const latOff = frac(p) * latStep * 2;
  for (let row = -1; row < 11; row++) {
    const cy = row * latStep + latStep / 2;
    const rowOff = row % 2 === 0 ? 0 : latStep / 2;
    for (let col = -3; col < 19; col++) {
      const cx = col * latStep + rowOff + latOff;
      const [hue, sat] = DC05_PALETTE[((row + (col & 1) * 2) % 4 + 4) % 4];
      ctx.fillStyle = hsl(hue, sat, 25 + ((row + col) % 2 === 0 ? 4 : 0), 0.92);
      ctx.beginPath();
      ctx.moveTo(cx, cy - 40);
      ctx.lineTo(cx + 40, cy);
      ctx.lineTo(cx, cy + 40);
      ctx.lineTo(cx - 40, cy);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = hsl(45, 95, 58, 0.45);
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = hsl(45, 95, 58, 0.65);
      ctx.beginPath();
      ctx.arc(cx, cy, 3.2, 0, TAU);
      ctx.fill();
    }
  }
  ctx.strokeStyle = hsl(45, 95, 58, 0.16);
  ctx.lineWidth = 2;
  ctx.beginPath();
  for (let x = -H + latOff; x < W + latStep; x += latStep / 2) {
    ctx.moveTo(x, H);
    ctx.lineTo(x + H, 0);
    ctx.moveTo(x, 0);
    ctx.lineTo(x + H, H);
  }
  ctx.stroke();

  // Overlapping medallion fans, alternating orientation by row.
  const R0 = 162;
  const stepX = 206;
  const stepY = 118;
  const bandFrac = [1, 0.84, 0.68, 0.52, 0.36];
  const semi = (cx: number, cy: number, r: number, up: boolean) => {
    ctx.beginPath();
    ctx.arc(cx, cy, r, up ? Math.PI : 0, up ? TAU : Math.PI);
    ctx.closePath();
  };
  for (let row = -1; row < 7; row++) {
    const up = row % 2 === 0;
    const rowOff = row % 2 === 0 ? 0 : stepX / 2;
    for (let col = -1; col < 8; col++) {
      const wave = Math.sin(TAU * (2 * p - row * 0.16 - col * 0.08));
      const cx = col * stepX + rowOff + stepX / 2;
      const cy = row * stepY + stepY / 2 + (up ? -1 : 1) * wave * 5;
      const R = R0 * (1 + 0.04 * wave);
      const idx = ((row + col) % 4 + 4) % 4;

      // Concentric arch bands, outer to inner, colours rotating.
      for (let layer = 0; layer < bandFrac.length; layer++) {
        const [hue, sat, lit] = DC05_PALETTE[(idx + layer) % 4];
        ctx.fillStyle = hsl(hue, sat, lit + layer * 2.5 + wave * 4);
        semi(cx, cy, R * bandFrac[layer], up);
        ctx.fill();
      }

      // Pleat shading between spokes + gold spokes, clipped to fan.
      ctx.save();
      semi(cx, cy, R, up);
      ctx.clip();
      const wedges = 12;
      for (let sIdx = 0; sIdx < wedges; sIdx += 2) {
        const a0 = (up ? Math.PI : 0) + (sIdx / wedges) * Math.PI;
        const a1 = (up ? Math.PI : 0) + ((sIdx + 1) / wedges) * Math.PI;
        ctx.fillStyle = "rgba(255,255,255,0.07)";
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.arc(cx, cy, R, a0, a1);
        ctx.closePath();
        ctx.fill();
      }
      ctx.strokeStyle = hsl(45, 95, 58, 0.78);
      ctx.lineWidth = 3;
      ctx.beginPath();
      for (let sIdx = 0; sIdx <= wedges; sIdx++) {
        const a = (up ? Math.PI : 0) + (sIdx / wedges) * Math.PI;
        ctx.moveTo(cx, cy);
        ctx.lineTo(cx + Math.cos(a) * R, cy + Math.sin(a) * R);
      }
      ctx.stroke();
      ctx.restore();

      // Gold arch rings on every band boundary.
      for (let layer = 0; layer < bandFrac.length; layer++) {
        ctx.strokeStyle = DC05_GOLD;
        ctx.lineWidth = layer === 0 ? 6 : 3.5;
        ctx.beginPath();
        ctx.arc(
          cx,
          cy,
          R * bandFrac[layer] - (layer === 0 ? 3 : 0),
          up ? Math.PI : 0,
          up ? TAU : Math.PI,
        );
        ctx.stroke();
      }

      // Gold studs along the outer band, between spokes.
      ctx.fillStyle = DC05_GOLD;
      ctx.beginPath();
      for (let sIdx = 0; sIdx < wedges; sIdx++) {
        const a = (up ? Math.PI : 0) + ((sIdx + 0.5) / wedges) * Math.PI;
        const dx = cx + Math.cos(a) * R * 0.92;
        const dy = cy + Math.sin(a) * R * 0.92;
        ctx.moveTo(dx + 4.5, dy);
        ctx.arc(dx, dy, 4.5, 0, TAU);
      }
      ctx.fill();

      // Diameter rule + centre sun dot (gold disc, jewel core).
      ctx.strokeStyle = DC05_GOLD;
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.moveTo(cx - R, cy);
      ctx.lineTo(cx + R, cy);
      ctx.stroke();
      ctx.fillStyle = hsl(45, 95, 56);
      semi(cx, cy, 34, up);
      ctx.fill();
      ctx.strokeStyle = hsl(345, 82, 30);
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.arc(cx, cy, 34, up ? Math.PI : 0, up ? TAU : Math.PI);
      ctx.stroke();
      const [coreHue, coreSat, coreLit] = DC05_PALETTE[(idx + 2) % 4];
      ctx.fillStyle = hsl(coreHue, coreSat, coreLit + 8);
      semi(cx, cy, 18, up);
      ctx.fill();
      ctx.fillStyle = DC05_GOLD;
      ctx.beginPath();
      ctx.arc(cx, cy, 6, 0, TAU);
      ctx.fill();
    }
  }
};
export const DC05V2: React.FC = () => <CanvasArt draw={drawDC05V2} bg="#141b4d" />;

/* ------------------------------------------------------------------ */
/* LQ03V2 — Metaball reef, full frame.
 * Sixteen droplets of varied size (stratified 4x4 so every corner is
 * alive) orbit on whole cycles, pulse, merge and split over three
 * wide orbiting reef hills plus a travelling base field — so the
 * field gradient never dies anywhere: contour rings and a ringed
 * magenta->violet->cyan->emerald ramp cover the background too, and
 * there is no flat red area left. Iridescent vein lines ignite at
 * field crests. Per-pixel 512x288 canvas like Liquid.tsx, droplet
 * centres cached once per frame (no per-pixel trig for orbits).
 * Vs Adobe: hard cellular reef topology, not blurred pastel soup.  */
/* ------------------------------------------------------------------ */
const CW = 512;
const CH = 288;
type Out = [number, number, number];
type Field = (u: number, v: number, p: number, out: Out) => void;
const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);

/** Fast HSL -> RGB bytes (same as Liquid.tsx), guarantees saturation. */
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

/** Per-pixel field canvas, same delayRender pattern as Liquid.tsx. */
const LiquidCanvas: React.FC<{ field: Field; label: string }> = ({ field, label }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;
  const ref = useRef<HTMLCanvasElement>(null);
  const scale = useCurrentScale();
  const factor = Math.min(scale, 2);
  const CW2 = CW * factor;
  const CH2 = CH * factor;
  const handle = useMemo(() => delayRender(label), [label, frame]);

  useEffect(() => {
    const canvas = ref.current;
    if (canvas) {
      const ctx = canvas.getContext("2d");
      if (ctx) {
        const img = ctx.createImageData(CW2, CH2);
        const data = img.data;
        const out: Out = [300, 96, 44];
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
    <AbsoluteFill style={{ overflow: "hidden", background: "#2b0730" }}>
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

type Drop = {
  bx: number; by: number; ox: number; oy: number;
  k: number; dir: number; ph: number; amp: number; sharp: number;
};
const reefRand = mulberry32(7303);
const REEF_DROPS: Drop[] = [];
for (let row = 0; row < 4; row++) {
  for (let col = 0; col < 4; col++) {
    const idx = row * 4 + col;
    const size = reefRand(); // 0 = small tight droplet, 1 = large soft
    REEF_DROPS.push({
      bx: -0.75 + col * 0.5 + (reefRand() - 0.5) * 0.26,
      by: -0.375 + row * 0.25 + (reefRand() - 0.5) * 0.14,
      ox: 0.07 + reefRand() * 0.09,
      oy: 0.045 + reefRand() * 0.065,
      k: idx % 3 === 0 ? 2 : 1,
      dir: idx % 2 === 0 ? 1 : -1,
      ph: reefRand() * TAU,
      amp: 0.55 + size * 0.85,
      sharp: 95 - 80 * size,
    });
  }
}

/** Jewel ramp: magenta -> violet -> cyan -> emerald by field strength. */
const RAMP: ReadonlyArray<readonly [number, number]> = [
  [0, 322],
  [0.35, 272],
  [0.65, 190],
  [1, 152],
];
function hueRamp(t: number): number {
  for (let i = 0; i < RAMP.length - 1; i++) {
    const [t0, h0] = RAMP[i];
    const [t1, h1] = RAMP[i + 1];
    if (t <= t1) return h0 + ((h1 - h0) * (t - t0)) / (t1 - t0);
  }
  return 152;
}

// Droplet + hill centres for the current p, computed once per frame.
const dropState = new Float64Array(REEF_DROPS.length * 4); // cx, cy, amp, sharp
const hillState = new Float64Array(3 * 2); // cx, cy
let cachedP = -1;
function refreshCentres(p: number) {
  if (p === cachedP) return;
  cachedP = p;
  for (let i = 0; i < REEF_DROPS.length; i++) {
    const d = REEF_DROPS[i];
    dropState[i * 4] = d.bx + d.ox * Math.cos(d.dir * TAU * d.k * p + d.ph);
    dropState[i * 4 + 1] = d.by + d.oy * Math.sin(d.dir * TAU * d.k * p + d.ph);
    dropState[i * 4 + 2] = d.amp * (1 + 0.16 * Math.sin(TAU * 2 * p + d.ph));
    dropState[i * 4 + 3] = d.sharp;
  }
  for (let j = 0; j < 3; j++) {
    const ph = (j * TAU) / 3;
    hillState[j * 2] = 0.48 * Math.cos(TAU * p + ph);
    hillState[j * 2 + 1] = 0.27 * Math.sin(TAU * p + ph);
  }
}

const lq03v2: Field = (u, v, p, out) => {
  refreshCentres(p);
  // Travelling base field + wide reef hills: gradient alive everywhere.
  let f =
    0.16 +
    0.09 * Math.sin(u * 2.3 + v * 3.6 - TAU * p) +
    0.06 * Math.sin(-u * 3.9 + v * 2.1 + TAU * 2 * p);
  for (let j = 0; j < 3; j++) {
    const dx = u - hillState[j * 2];
    const dy = (v - hillState[j * 2 + 1]) * 1.3;
    const q = 1 / (1 + (dx * dx + dy * dy) * 2.4);
    f += 0.5 * q * q;
  }
  for (let i = 0; i < REEF_DROPS.length; i++) {
    const dx = u - dropState[i * 4];
    const dy = (v - dropState[i * 4 + 1]) * 1.25;
    const q = 1 / (1 + (dx * dx + dy * dy) * dropState[i * 4 + 3]);
    f += dropState[i * 4 + 2] * q * q;
  }
  const t = clamp01(f / 1.85);
  // Spatial warp keeps contour rings curving even in the background.
  const warp = 1.7 * Math.sin(u * 4.2 - TAU * p) + 1.3 * Math.sin(v * 5.4 + TAU * p);
  const ring = Math.sin(f * 24 - TAU * 2 * p + warp);
  const contour = Math.pow(1 - Math.abs(Math.sin(f * 12 - TAU * p + warp * 0.5)), 8);
  const vein =
    Math.pow(1 - Math.abs(Math.sin(f * 16 - TAU * 2 * p + warp * 0.7)), 10) *
    clamp01((f - 0.5) / 0.8);
  out[0] = hueRamp(t) + 16 * ring + 64 * vein;
  out[1] = 97 - 30 * contour - 34 * vein;
  const lit = 33 + 23 * t + 6.5 * ring + 16 * contour + 18 * vein;
  out[2] = lit < 10 ? 10 : lit > 86 ? 86 : lit;
};
export const LQ03V2: React.FC = () => <LiquidCanvas field={lq03v2} label="LQ03V2" />;
