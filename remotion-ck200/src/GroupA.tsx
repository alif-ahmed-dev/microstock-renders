import {
  TAU, W, H, CX, CY, SAFE_R, hb, pulse, fract, mulberry32, hsl, bgGrad, glows,
  pixelField, hslRgb, comp, DrawFn,
} from "./shared";

/* ---------------- Voronoi: exact cells by half-plane clipping -------- */
const vorSeeds = (() => {
  const rnd = mulberry32(1101);
  const cols = 9, rows = 6, out = [];
  for (let r = 0; r < rows; r++)
    for (let c = 0; c < cols; c++)
      out.push({
        x: ((c + 0.5) / cols) * (W + 240) - 120 + (rnd() - 0.5) * 90,
        y: ((r + 0.5) / rows) * (H + 240) - 120 + (rnd() - 0.5) * 90,
        ph: rnd(), amp: 26 + rnd() * 30, hue: rnd(),
      });
  return out;
})();

const drawVoronoi: DrawFn = (ctx, p) => {
  const pts = vorSeeds.map((s) => ({
    x: s.x + Math.cos(TAU * (hb(p) + s.ph)) * s.amp,
    y: s.y + Math.sin(TAU * (hb(p) * 1 + s.ph * 1.7)) * s.amp * 0.8,
    hue: s.hue, ph: s.ph,
  }));
  const bounds: Array<[number, number]> = [[-40, -40], [W + 40, -40], [W + 40, H + 40], [-40, H + 40]];
  pts.forEach((s, i) => {
    let poly = bounds.slice();
    for (let j = 0; j < pts.length && poly.length; j++) {
      if (j === i) continue;
      const o = pts[j];
      const mx = (s.x + o.x) / 2, my = (s.y + o.y) / 2;
      const dx = o.x - s.x, dy = o.y - s.y;
      const next: Array<[number, number]> = [];
      for (let k = 0; k < poly.length; k++) {
        const a = poly[k], b = poly[(k + 1) % poly.length];
        const da = (a[0] - mx) * dx + (a[1] - my) * dy;
        const db = (b[0] - mx) * dx + (b[1] - my) * dy;
        if (da <= 0) next.push(a);
        if ((da < 0 && db > 0) || (da > 0 && db < 0)) {
          const t = da / (da - db);
          next.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
        }
      }
      poly = next;
    }
    if (poly.length < 3) return;
    const wave = pulse(p, s.ph);
    const hue = 168 + s.hue * 150 + wave * 26; // teal -> violet -> magenta family
    ctx.beginPath();
    poly.forEach(([x, y], k) => (k ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
    ctx.closePath();
    const g = ctx.createRadialGradient(s.x, s.y, 4, s.x, s.y, 190);
    g.addColorStop(0, hsl(hue, 92, 46 + wave * 14));
    g.addColorStop(1, hsl(hue + 34, 88, 26));
    ctx.fillStyle = g;
    ctx.fill();
    ctx.strokeStyle = hsl(hue + 60, 95, 72, 0.9);
    ctx.lineWidth = 2.4;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(s.x, s.y, 3.4 + wave * 3.4, 0, TAU);
    ctx.fillStyle = hsl(48, 100, 76, 0.95);
    ctx.fill();
  });
};

/* ---------------- Moire: rotating gratings + ring interference ------- */
const drawMoire: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(186, 94, 14)], [0.55, hsl(222, 92, 17)], [1, hsl(262, 90, 19)]]);
  const grating = (angle: number, gap: number, col: string, lw: number, off: number) => {
    ctx.save();
    ctx.translate(CX, CY);
    ctx.rotate(angle);
    ctx.strokeStyle = col;
    ctx.lineWidth = lw;
    ctx.beginPath();
    for (let k = -64; k <= 64; k++) {
      const x = off + k * gap;
      ctx.moveTo(x, -620);
      ctx.lineTo(x, 620);
    }
    ctx.stroke();
    ctx.restore();
  };
  const a = TAU * hb(p);
  // Rocking (oscillating) gratings instead of full spins: seamless and
  // slow enough for 25 Mbps CBR to hold the fine lines at the loop point.
  const rock = Math.sin(a);
  grating(rock * 0.38, 27, hsl(322, 100, 52, 1), 15, 0);
  grating(-rock * 0.38 + 0.42, 27, hsl(42, 100, 50, 0.96), 15, 13.5);
  grating(0.9 + Math.sin(a + 1.3) * 0.55, 43, hsl(172, 100, 52, 0.66), 8.5, 0);
  // concentric ring moire, centre orbiting on a whole-cycle path
  const ox = CX + Math.cos(a) * 150, oy = CY + Math.sin(a) * 84;
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (const [cx, cy, hue] of [[CX, CY, 196], [ox, oy, 322]] as const) {
    for (let r = 18; r < 760; r += 31) {
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, TAU);
      ctx.strokeStyle = hsl(hue, 97, 60, 0.34);
      ctx.lineWidth = 4.6;
      ctx.stroke();
    }
  }
  ctx.restore();
  glows(ctx, p, [hsl(322, 96, 56, 0.3), hsl(186, 96, 52, 0.3)]);
};

/* -------- ReactionDiffusion: Turing spots from 3-wave interference --- */
const drawReaction: DrawFn = (ctx, p) => {
  const a = TAU * hb(p);
  pixelField(ctx, 480, 270, (u, v) => {
    const x = (u - 0.5) * 3.4, y = (v - 0.5) * 1.92;
    // domain warp, whole-cycle
    const wx = x + 0.34 * Math.sin(y * 2.6 + a);
    const wy = y + 0.34 * Math.cos(x * 2.6 - a);
    let f = 0;
    for (let k = 0; k < 3; k++) {
      const th = (k * TAU) / 3 + 0.32 * Math.sin(a);
      f += Math.cos((wx * Math.cos(th) + wy * Math.sin(th)) * 10.5 + a * (k % 2 ? -1 : 1));
    }
    f /= 3; // -1..1 hexagonal Turing field
    const band = Math.abs(fract(f * 2.2 + p) - 0.5) * 2; // travelling contour bands
    const core = Math.pow(Math.max(0, f), 2.4);
    const hue = 268 - core * 120 - band * 40; // violet ground -> coral/gold cores
    const lit = 20 + core * 46 + Math.pow(1 - band, 6) * 26;
    return hslRgb(hue, 94, Math.min(72, lit));
  });
  glows(ctx, p, [hsl(24, 96, 54, 0.22), hsl(286, 94, 54, 0.26)]);
};

/* -------- Chladni: nodal-line plate figures, modes morphing --------- */
const drawChladni: DrawFn = (ctx, p) => {
  const morph = 0.5 + 0.5 * Math.sin(TAU * hb(p)); // 0..1..0 smooth mode morph
  const n = 3 + morph * 3;   // 3 -> 6
  const m = 6 - morph * 2;   // 6 -> 4
  const breathe = 1 + 0.05 * Math.sin(TAU * p * 2);
  pixelField(ctx, 480, 270, (u, v) => {
    const x = ((u - 0.5) * 2 * 1.12) / breathe;
    const y = ((v - 0.5) * 2) / breathe;
    if (Math.abs(x) > 1.02 || Math.abs(y) > 1.02) {
      // deep indigo surround, still saturated
      const d = Math.hypot(x, y);
      return hslRgb(248 + d * 18, 88, 17 + 8 * Math.max(0, 1 - d / 2));
    }
    const f =
      Math.cos(n * Math.PI * x) * Math.cos(m * Math.PI * y) -
      Math.cos(m * Math.PI * x) * Math.cos(n * Math.PI * y);
    const node = Math.exp(-Math.abs(f) * 5.2); // sand collects on nodal lines
    const lobe = Math.abs(f) * 0.5;
    const hue = 262 - node * 218 + lobe * 46; // violet plate -> gold nodal sand
    const lit = 21 + lobe * 17 + node * 47;
    return hslRgb(hue, 94, Math.min(74, lit));
  });
};

/* -------- Magnetic: dipole field lines traced by RK steps ----------- */
const drawMagnetic: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(226, 92, 17)], [0.6, hsl(248, 90, 22)], [1, hsl(282, 88, 25)]]);
  const a = TAU * hb(p);
  const poles = [
    { x: CX + Math.cos(a) * 300, y: CY + Math.sin(a) * 150, q: 1, hue: 188 },
    { x: CX - Math.cos(a) * 300, y: CY - Math.sin(a) * 150, q: -1, hue: 326 },
    { x: CX + Math.cos(a + TAU / 3) * 120, y: CY + Math.sin(a + TAU / 3) * 210, q: 1, hue: 46 },
  ];
  const fieldAt = (x: number, y: number) => {
    let fx = 0, fy = 0;
    for (const s of poles) {
      const dx = x - s.x, dy = y - s.y;
      const d2 = dx * dx + dy * dy + 900;
      const d = Math.sqrt(d2);
      const k = (s.q * 26000) / (d2 * d);
      fx += dx * k; fy += dy * k;
    }
    const m = Math.hypot(fx, fy) || 1;
    return [fx / m, fy / m] as const;
  };
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  ctx.lineCap = "round";
  for (const s of poles) {
    for (let k = 0; k < 26; k++) {
      const th = (k / 26) * TAU;
      let x = s.x + Math.cos(th) * 26, y = s.y + Math.sin(th) * 26;
      const dir = s.q > 0 ? 1 : -1;
      ctx.beginPath();
      ctx.moveTo(x, y);
      for (let step = 0; step < 150; step++) {
        const [fx, fy] = fieldAt(x, y);
        x += fx * dir * 7; y += fy * dir * 7;
        ctx.lineTo(x, y);
        if (x < -60 || x > W + 60 || y < -60 || y > H + 60) break;
      }
      ctx.strokeStyle = hsl(s.hue + (k % 5) * 9, 97, 64, 0.68);
      ctx.lineWidth = 2.9;
      ctx.stroke();
      // flowing charge dot along the line (integer cycles per loop)
      const t = fract(k / 26 + hb(p) * 2);
      let dx2 = s.x + Math.cos(th) * 26, dy2 = s.y + Math.sin(th) * 26;
      const steps = Math.floor(t * 130);
      for (let step = 0; step < steps; step++) {
        const [fx, fy] = fieldAt(dx2, dy2);
        dx2 += fx * dir * 7; dy2 += fy * dir * 7;
      }
      ctx.beginPath();
      ctx.arc(dx2, dy2, 3.6, 0, TAU);
      ctx.fillStyle = hsl(s.hue, 100, 78, 0.95);
      ctx.fill();
    }
  }
  ctx.restore();
  for (const s of poles) {
    const g = ctx.createRadialGradient(s.x, s.y, 0, s.x, s.y, 74);
    g.addColorStop(0, hsl(s.hue, 100, 82));
    g.addColorStop(0.35, hsl(s.hue, 96, 58, 0.85));
    g.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(s.x, s.y, 74, 0, TAU); ctx.fill();
    ctx.beginPath(); ctx.arc(s.x, s.y, 10 + pulse(p) * 4, 0, TAU);
    ctx.fillStyle = "#fff"; ctx.fill();
  }
  void SAFE_R;
};

export const Voronoi = comp(drawVoronoi);
export const Moire = comp(drawMoire);
export const ReactionDiffusion = comp(drawReaction);
export const Chladni = comp(drawChladni);
export const Magnetic = comp(drawMagnetic);

export const drawsA = { Voronoi: drawVoronoi, Moire: drawMoire, ReactionDiffusion: drawReaction, Chladni: drawChladni, Magnetic: drawMagnetic };
