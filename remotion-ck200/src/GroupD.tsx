import {
  TAU, W, H, CX, CY, SAFE_R, hb, pulse, fract, mulberry32, hsl, bgGrad, glows,
  pixelField, hslRgb, comp, DrawFn,
} from "./shared";

/* -------- Delaunay: Bowyer-Watson triangulation, moving points ------ */
const delSeeds = (() => {
  const rnd = mulberry32(9021);
  const cols = 11, rows = 7, out = [];
  for (let r = 0; r < rows; r++)
    for (let c = 0; c < cols; c++)
      out.push({
        x: ((c + 0.5) / cols) * (W + 260) - 130 + (rnd() - 0.5) * 56,
        y: ((r + 0.5) / rows) * (H + 260) - 130 + (rnd() - 0.5) * 56,
        ph: rnd(), amp: 20 + rnd() * 26,
      });
  return out;
})();

type P2 = [number, number];
function circumcircle(a: P2, b: P2, c: P2) {
  const d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]));
  if (Math.abs(d) < 1e-9) return null;
  const ux = ((a[0] ** 2 + a[1] ** 2) * (b[1] - c[1]) + (b[0] ** 2 + b[1] ** 2) * (c[1] - a[1]) + (c[0] ** 2 + c[1] ** 2) * (a[1] - b[1])) / d;
  const uy = ((a[0] ** 2 + a[1] ** 2) * (c[0] - b[0]) + (b[0] ** 2 + b[1] ** 2) * (a[0] - c[0]) + (c[0] ** 2 + c[1] ** 2) * (b[0] - a[0])) / d;
  return { x: ux, y: uy, r2: (a[0] - ux) ** 2 + (a[1] - uy) ** 2 };
}

const drawDelaunay: DrawFn = (ctx, p) => {
  const pts: P2[] = delSeeds.map((s) => [
    s.x + Math.cos(TAU * (hb(p) + s.ph)) * s.amp,
    s.y + Math.sin(TAU * (hb(p) + s.ph * 1.31)) * s.amp * 0.8,
  ]);
  const superTri: P2[] = [[-900, -700], [W + 900, -700], [CX, H + 1100]];
  const all = [...pts, ...superTri];
  let tris: Array<[number, number, number]> = [[pts.length, pts.length + 1, pts.length + 2]];
  for (let i = 0; i < pts.length; i++) {
    const bad = tris.filter((t) => {
      const cc = circumcircle(all[t[0]], all[t[1]], all[t[2]]);
      return cc && (pts[i][0] - cc.x) ** 2 + (pts[i][1] - cc.y) ** 2 < cc.r2;
    });
    const edgeCount = new Map<string, [number, number]>();
    for (const t of bad)
      for (const [u, v] of [[t[0], t[1]], [t[1], t[2]], [t[2], t[0]]] as const) {
        const key = u < v ? `${u}-${v}` : `${v}-${u}`;
        if (edgeCount.has(key)) edgeCount.delete(key);
        else edgeCount.set(key, [u, v]);
      }
    tris = tris.filter((t) => !bad.includes(t));
    for (const [u, v] of edgeCount.values()) tris.push([u, v, i]);
  }
  tris = tris.filter((t) => t.every((i) => i < pts.length));
  bgGrad(ctx, [[0, hsl(238, 90, 18)], [1, hsl(282, 88, 22)]]);
  for (const t of tris) {
    const [a, b, c] = [all[t[0]], all[t[1]], all[t[2]]];
    const mx = (a[0] + b[0] + c[0]) / 3, my = (a[1] + b[1] + c[1]) / 3;
    const wave = pulse(p, fract(Math.hypot(mx - CX, my - CY) / 1100));
    const hue = 176 + fract(Math.sin(mx * 0.011 + my * 0.017) * 7.3) * 170 + wave * 22;
    ctx.beginPath();
    ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]);
    ctx.closePath();
    ctx.fillStyle = hsl(hue, 92, 30 + wave * 24);
    ctx.fill();
    ctx.strokeStyle = hsl(hue + 60, 96, 74, 0.8);
    ctx.lineWidth = 1.7;
    ctx.stroke();
  }
  for (const [x, y] of pts) {
    ctx.beginPath(); ctx.arc(x, y, 3.6, 0, TAU);
    ctx.fillStyle = hsl(48, 100, 78, 0.95); ctx.fill();
  }
};

/* -------- SoapFilm: iridescent bubbles, thin-film hue drift --------- */
const bubbles = (() => {
  const rnd = mulberry32(3317);
  return Array.from({ length: 34 }, () => ({
    x: rnd() * W, y: rnd() * H,
    r: 46 + rnd() * 128, ph: rnd(), hue: rnd() * 360, amp: 14 + rnd() * 30,
  })).sort((a, b) => b.r - a.r);
})();

const drawSoapFilm: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(232, 92, 17)], [0.55, hsl(262, 90, 21)], [1, hsl(302, 88, 24)]]);
  glows(ctx, p, [hsl(188, 96, 54, 0.28), hsl(322, 94, 56, 0.28)]);
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (const b of bubbles) {
    const x = b.x + Math.cos(TAU * (hb(p) + b.ph)) * b.amp;
    const y = b.y + Math.sin(TAU * (hb(p) + b.ph * 1.43)) * b.amp * 0.75;
    const r = b.r * (0.94 + pulse(p, b.ph) * 0.1);
    const hue = b.hue + p * 360; // thin-film colours cycle once per loop
    const g = ctx.createRadialGradient(x - r * 0.38, y - r * 0.38, r * 0.08, x, y, r);
    g.addColorStop(0, hsl(hue, 98, 76, 0.5));
    g.addColorStop(0.45, hsl(hue + 90, 96, 58, 0.16));
    g.addColorStop(0.82, hsl(hue + 180, 96, 56, 0.3));
    g.addColorStop(1, hsl(hue + 260, 98, 70, 0.62));
    ctx.beginPath(); ctx.arc(x, y, r, 0, TAU);
    ctx.fillStyle = g; ctx.fill();
    ctx.strokeStyle = hsl(hue + 40, 98, 80, 0.9);
    ctx.lineWidth = 2.6;
    ctx.stroke();
    // specular highlight travelling the rim
    const ha = TAU * (hb(p) + b.ph);
    const hx = x + Math.cos(ha) * r * 0.62, hy = y + Math.sin(ha) * r * 0.62;
    const hg = ctx.createRadialGradient(hx, hy, 0, hx, hy, r * 0.34);
    hg.addColorStop(0, "rgba(255,255,255,0.9)");
    hg.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = hg;
    ctx.beginPath(); ctx.arc(hx, hy, r * 0.34, 0, TAU); ctx.fill();
  }
  ctx.restore();
};

/* -------- Plasma (black base, neon plasma, overlay-ready) ----------- */
const drawPlasma: DrawFn = (ctx, p) => {
  const t = TAU * hb(p);
  pixelField(ctx, 480, 270, (u, v) => {
    const x = u * 17, y = v * 9.6;
    let f =
      Math.sin(x + t) +
      Math.sin(y - t) +
      Math.sin((x + y) * 0.7 + t) +
      Math.sin(Math.hypot(x - 8.5 + Math.cos(t) * 3, y - 4.8 + Math.sin(t) * 1.9) * 2.3 - t * 2);
    f /= 4; // -1..1
    const v01 = (f + 1) / 2;
    const hue = 272 - v01 * 224 + Math.sin(TAU * p) * 22; // violet troughs -> cyan/green/gold crests
    const lit = 5 + Math.pow(v01, 1.45) * 64; // near-black troughs for overlay use
    return hslRgb(hue, 98, Math.min(70, lit));
  });
};

/* -------- GravityOrbits: Kepler ellipses + moons, integer periods --- */
const drawGravity: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(238, 92, 15)], [0.6, hsl(262, 90, 19)], [1, hsl(296, 88, 22)]]);
  // aligned star grid, twinkling whole-cycle
  const rnd = mulberry32(6121);
  for (let i = 0; i < 190; i++) {
    const x = rnd() * W, y = rnd() * H, ph = rnd();
    ctx.beginPath();
    ctx.arc(x, y, 0.9 + pulse(p, ph) * 1.7, 0, TAU);
    ctx.fillStyle = hsl(196 + ph * 140, 96, 76, 0.35 + pulse(p, ph) * 0.6);
    ctx.fill();
  }
  const planets = [
    { a: 118, e: 0.32, laps: 3, hue: 24, size: 19, tilt: 0.24, moon: true },
    { a: 196, e: 0.22, laps: 2, hue: 188, size: 25, tilt: -0.16, moon: true },
    { a: 272, e: 0.14, laps: 1, hue: 322, size: 30, tilt: 0.1, moon: false },
  ];
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (const pl of planets) {
    const b = pl.a * Math.sqrt(1 - pl.e * pl.e);
    const focus = pl.a * pl.e;
    const posAt = (phase: number): [number, number] => {
      // Kepler-ish: faster near periapsis via eccentric-anomaly approximation
      const M = phase * TAU;
      const E = M + pl.e * Math.sin(M);
      const ex = pl.a * Math.cos(E) - focus, ey = b * Math.sin(E);
      const ct = Math.cos(pl.tilt), st = Math.sin(pl.tilt);
      return [CX + (ex * ct - ey * st) * 1.62, CY + (ex * st + ey * ct)];
    };
    // orbit path
    ctx.beginPath();
    for (let i = 0; i <= 160; i++) {
      const [x, y] = posAt(i / 160);
      i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    }
    ctx.closePath();
    ctx.strokeStyle = hsl(pl.hue, 95, 66, 0.62);
    ctx.lineWidth = 2.8;
    ctx.stroke();
    // glowing trail behind planet
    const head = fract(hb(p) * pl.laps + pl.hue / 360);
    let prev = posAt(head - 0.14);
    for (let i = 1; i <= 44; i++) {
      const pt = posAt(head - 0.14 + (i / 44) * 0.14);
      ctx.beginPath();
      ctx.moveTo(prev[0], prev[1]); ctx.lineTo(pt[0], pt[1]);
      ctx.strokeStyle = hsl(pl.hue, 98, 66, (i / 44) * 0.85);
      ctx.lineWidth = 4.6;
      ctx.lineCap = "round";
      ctx.stroke();
      prev = pt;
    }
    const [px, py] = posAt(head);
    if (pl.moon) {
      const ma = TAU * hb(p) * pl.laps * 4 + pl.hue;
      const mx = px + Math.cos(ma) * (pl.size + 22);
      const my = py + Math.sin(ma) * (pl.size + 22) * 0.62;
      ctx.beginPath(); ctx.arc(px, py, pl.size + 22, 0, TAU);
      ctx.strokeStyle = hsl(pl.hue + 60, 94, 72, 0.35);
      ctx.lineWidth = 1.3; ctx.stroke();
      ctx.beginPath(); ctx.arc(mx, my, 5.4, 0, TAU);
      ctx.fillStyle = hsl(pl.hue + 90, 98, 76); ctx.fill();
    }
    const g = ctx.createRadialGradient(px - pl.size * 0.4, py - pl.size * 0.4, 2, px, py, pl.size * 1.5);
    g.addColorStop(0, hsl(pl.hue, 100, 84));
    g.addColorStop(0.55, hsl(pl.hue, 96, 56));
    g.addColorStop(1, hsl(pl.hue + 40, 94, 30, 0.25));
    ctx.beginPath(); ctx.arc(px, py, pl.size, 0, TAU);
    ctx.fillStyle = g; ctx.fill();
  }
  ctx.restore();
  // central star with heartbeat corona
  const sr = 30 + pulse(p) * 7;
  const sg = ctx.createRadialGradient(CX, CY, 0, CX, CY, 120);
  sg.addColorStop(0, hsl(48, 100, 88));
  sg.addColorStop(0.3, hsl(36, 100, 64, 0.9));
  sg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = sg;
  ctx.beginPath(); ctx.arc(CX, CY, 120, 0, TAU); ctx.fill();
  ctx.beginPath(); ctx.arc(CX, CY, sr, 0, TAU);
  ctx.fillStyle = hsl(46, 100, 74); ctx.fill();
  void SAFE_R;
};

/* -------- Superformula: morphing layered Gielis shapes -------------- */
const drawSuperformula: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(206, 92, 17)], [0.55, hsl(238, 90, 20)], [1, hsl(282, 88, 24)]]);
  glows(ctx, p, [hsl(322, 94, 54, 0.3), hsl(46, 96, 54, 0.26)]);
  const morph = Math.sin(TAU * hb(p));
  const layers = [
    { m: 6, n1: 0.55, n2: 1.4, n3: 1.4, scale: 1.0, hue: 190, dir: 0.5, fillA: 0.34 },
    { m: 8, n1: 0.8, n2: 1.1, n3: 1.7, scale: 0.76, hue: 322, dir: -0.5, fillA: 0.4 },
    { m: 5, n1: 0.42, n2: 1.8, n3: 1.2, scale: 0.52, hue: 46, dir: 1, fillA: 0.48 },
  ];
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  ctx.lineJoin = "round";
  for (const L of layers) {
    const m = L.m + morph * 1.6;
    const n1 = L.n1 + morph * 0.22;
    const rot = TAU * hb(p) * L.dir;
    const N = 720;
    const pts: Array<[number, number]> = [];
    let maxR = 0;
    const raw: number[] = [];
    for (let i = 0; i < N; i++) {
      const t = (i / N) * TAU;
      const c = Math.abs(Math.cos((m * t) / 4));
      const s = Math.abs(Math.sin((m * t) / 4));
      const r = Math.pow(Math.pow(c, L.n2) + Math.pow(s, L.n3), -1 / n1);
      raw.push(r);
      maxR = Math.max(maxR, r);
    }
    for (let i = 0; i < N; i++) {
      const t = (i / N) * TAU + rot;
      const r = (raw[i] / maxR) * SAFE_R * L.scale;
      pts.push([CX + Math.cos(t) * r * 1.52, CY + Math.sin(t) * r]);
    }
    ctx.beginPath();
    pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
    ctx.closePath();
    const g = ctx.createRadialGradient(CX, CY, 10, CX, CY, SAFE_R * L.scale * 1.4);
    g.addColorStop(0, hsl(L.hue + 50, 97, 54, L.fillA + 0.1));
    g.addColorStop(1, hsl(L.hue, 94, 44, L.fillA));
    ctx.fillStyle = g;
    ctx.fill();
    ctx.strokeStyle = hsl(L.hue, 98, 72, 0.95);
    ctx.lineWidth = 3;
    ctx.stroke();
    // travelling vertex sparkle
    const idx = Math.floor(fract(hb(p) * L.dir + 1) * N) % N;
    const [sx, sy] = pts[idx];
    const sg = ctx.createRadialGradient(sx, sy, 0, sx, sy, 26);
    sg.addColorStop(0, hsl(L.hue, 100, 90));
    sg.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = sg;
    ctx.beginPath(); ctx.arc(sx, sy, 26, 0, TAU); ctx.fill();
  }
  ctx.restore();
};

export const Delaunay = comp(drawDelaunay);
export const SoapFilm = comp(drawSoapFilm);
export const Plasma = comp(drawPlasma);
export const GravityOrbits = comp(drawGravity);
export const Superformula = comp(drawSuperformula);

export const drawsD = { Delaunay: drawDelaunay, SoapFilm: drawSoapFilm, Plasma: drawPlasma, GravityOrbits: drawGravity, Superformula: drawSuperformula };
