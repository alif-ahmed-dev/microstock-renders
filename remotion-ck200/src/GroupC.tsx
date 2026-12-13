import {
  TAU, W, H, CX, CY, SAFE_R, hb, pulse, fract, mulberry32, hsl, bgGrad, glows,
  comp, DrawFn,
} from "./shared";

/* -------- CirclePacking: grown packing, heartbeat radii ------------- */
const packed = (() => {
  const rnd = mulberry32(4409);
  const circles: Array<{ x: number; y: number; r: number; hue: number; ph: number }> = [];
  let guard = 0;
  while (circles.length < 210 && guard++ < 9000) {
    const x = rnd() * W, y = rnd() * H;
    let r = 130;
    for (const c of circles) r = Math.min(r, Math.hypot(x - c.x, y - c.y) - c.r - 3);
    r = Math.min(r, x + 30, W - x + 30, y + 30, H - y + 30);
    if (r > 13) circles.push({ x, y, r, hue: rnd(), ph: rnd() });
  }
  return circles.sort((a, b) => b.r - a.r);
})();

const drawCirclePacking: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(252, 90, 18)], [0.6, hsl(282, 88, 21)], [1, hsl(322, 86, 23)]]);
  for (const c of packed) {
    const wave = pulse(p, c.ph + Math.hypot(c.x - CX, c.y - CY) / 1600);
    const r = c.r * (0.86 + wave * 0.14);
    const hue = 168 + c.hue * 190 + wave * 20;
    const g = ctx.createRadialGradient(c.x - r * 0.35, c.y - r * 0.35, r * 0.1, c.x, c.y, r);
    g.addColorStop(0, hsl(hue, 96, 62));
    g.addColorStop(1, hsl(hue + 36, 92, 34));
    ctx.beginPath(); ctx.arc(c.x, c.y, r, 0, TAU);
    ctx.fillStyle = g; ctx.fill();
    ctx.strokeStyle = hsl(hue + 70, 96, 76, 0.85);
    ctx.lineWidth = 2;
    ctx.stroke();
    // rotating inner arc, whole turns
    const a0 = TAU * hb(p) * (c.hue > 0.5 ? 1 : -1) + c.ph * TAU;
    ctx.beginPath();
    ctx.arc(c.x, c.y, r * 0.66, a0, a0 + TAU * 0.62);
    ctx.strokeStyle = hsl(48, 100, 78, 0.75);
    ctx.lineWidth = Math.max(1.6, r * 0.07);
    ctx.stroke();
    ctx.beginPath(); ctx.arc(c.x, c.y, Math.max(2, r * 0.12), 0, TAU);
    ctx.fillStyle = hsl(hue + 90, 100, 80, 0.95); ctx.fill();
  }
};

/* -------- Penrose: Robinson-triangle subdivision tiling ------------ */
type Tri = { type: 0 | 1; a: [number, number]; b: [number, number]; c: [number, number] };
const penrose = (() => {
  const phi = (1 + Math.sqrt(5)) / 2;
  let tris: Tri[] = [];
  for (let i = 0; i < 10; i++) {
    const b: [number, number] = [Math.cos(((2 * i - 1) * Math.PI) / 10), Math.sin(((2 * i - 1) * Math.PI) / 10)];
    const c: [number, number] = [Math.cos(((2 * i + 1) * Math.PI) / 10), Math.sin(((2 * i + 1) * Math.PI) / 10)];
    tris.push(i % 2 ? { type: 0, a: [0, 0], b: c, c: b } : { type: 0, a: [0, 0], b, c });
  }
  const sub = (t: Tri): Tri[] => {
    const { a, b, c } = t;
    if (t.type === 0) {
      const p: [number, number] = [a[0] + (b[0] - a[0]) / phi, a[1] + (b[1] - a[1]) / phi];
      return [
        { type: 0, a: c, b: p, c: b },
        { type: 1, a: p, b: c, c: a },
      ];
    }
    const q: [number, number] = [b[0] + (a[0] - b[0]) / phi, b[1] + (a[1] - b[1]) / phi];
    const r: [number, number] = [b[0] + (c[0] - b[0]) / phi, b[1] + (c[1] - b[1]) / phi];
    return [
      { type: 1, a: r, b: c, c: a },
      { type: 1, a: q, b: r, c: b },
      { type: 0, a: r, b: q, c: a },
    ];
  };
  for (let k = 0; k < 6; k++) tris = tris.flatMap(sub);
  return tris;
})();

const drawPenrose: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(222, 92, 16)], [1, hsl(262, 90, 20)]]);
  const scale = 760 * (1 + 0.035 * Math.sin(TAU * p * 2)); // heartbeat breathing
  const rot = Math.sin(TAU * hb(p)) * 0.07; // gentle sway, returns exactly
  const cos = Math.cos(rot), sin = Math.sin(rot);
  const proj = (pt: [number, number]): [number, number] => [
    CX + (pt[0] * cos - pt[1] * sin) * scale * 1.18,
    CY + (pt[0] * sin + pt[1] * cos) * scale * 0.82,
  ];
  for (const t of penrose) {
    const a = proj(t.a), b = proj(t.b), c = proj(t.c);
    const mx = (a[0] + b[0] + c[0]) / 3, my = (a[1] + b[1] + c[1]) / 3;
    if (mx < -80 || mx > W + 80 || my < -80 || my > H + 80) continue;
    const wave = pulse(p, (Math.hypot(mx - CX, my - CY) / 900 + Math.atan2(my - CY, mx - CX) / TAU + 1) % 1);
    const hue = t.type === 0 ? 196 + wave * 60 : 318 - wave * 54;
    ctx.beginPath();
    ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]);
    ctx.closePath();
    ctx.fillStyle = hsl(hue, 92, (t.type === 0 ? 34 : 40) + wave * 20);
    ctx.fill();
    ctx.strokeStyle = hsl(48, 100, 74, 0.55);
    ctx.lineWidth = 1.3;
    ctx.stroke();
  }
};

/* -------- Spirograph (black): layered hypotrochoids ---------------- */
const drawSpirograph: DrawFn = (ctx, p) => {
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, W, H);
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  ctx.lineCap = "round";
  const layers = [
    { R: 5, r: 3, d: 0.72, hue: 190, scale: 1.0, lw: 4.4, dir: 1 },
    { R: 7, r: 4, d: 0.66, hue: 322, scale: 0.8, lw: 3.8, dir: -1 },
    { R: 4, r: 3, d: 0.85, hue: 46, scale: 0.58, lw: 3.2, dir: 1 },
  ];
  for (const L of layers) {
   for (const pass of [0, 1]) {
    const k = L.r / L.R;
    const norm = (1 - k) + L.d * k;
    const amp = (SAFE_R * L.scale) / norm;
    const phase = TAU * hb(p) * L.dir;
    const turns = L.r; // closes after r revolutions
    const N = 1400;
    let prev: [number, number] | null = null;
    for (let i = 0; i <= N; i++) {
      const t = (i / N) * TAU * turns + phase;
      const x = CX + amp * ((1 - k) * Math.cos(t) + L.d * k * Math.cos(((1 - k) / k) * t)) * 1.5;
      const y = CY + amp * ((1 - k) * Math.sin(t) - L.d * k * Math.sin(((1 - k) / k) * t));
      if (prev) {
        ctx.beginPath();
        ctx.moveTo(prev[0], prev[1]); ctx.lineTo(x, y);
        ctx.strokeStyle = hsl(L.hue + (i / N) * 80, 98, 64, pass ? 0.95 : 0.16);
        ctx.lineWidth = pass ? L.lw : L.lw * 3.2;
        ctx.stroke();
      }
      prev = [x, y];
    }
    // rolling gear + pen, true hypotrochoid mechanics
    const t = TAU * turns * fract(hb(p)) + phase;
    const gx = CX + amp * (1 - k) * Math.cos(t) * 1.5;
    const gy = CY + amp * (1 - k) * Math.sin(t);
    const px = CX + amp * ((1 - k) * Math.cos(t) + L.d * k * Math.cos(((1 - k) / k) * t)) * 1.5;
    const py = CY + amp * ((1 - k) * Math.sin(t) - L.d * k * Math.sin(((1 - k) / k) * t));
    ctx.beginPath(); ctx.arc(gx, gy, amp * k * 0.92, 0, TAU);
    ctx.strokeStyle = hsl(L.hue, 96, 70, 0.4); ctx.lineWidth = 1.6; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(gx, gy); ctx.lineTo(px, py);
    ctx.strokeStyle = hsl(L.hue, 96, 76, 0.65); ctx.stroke();
    const g = ctx.createRadialGradient(px, py, 0, px, py, 26);
    g.addColorStop(0, hsl(L.hue, 100, 90));
    g.addColorStop(1, "rgba(0,0,0,0)");
    if (pass) {
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(px, py, 26, 0, TAU); ctx.fill();
    }
   }
  }
  ctx.restore();
};

/* -------- Fourier (black): epicycles drawing a closed curve -------- */
const fourierCoeffs = (() => {
  // closed star-flower curve sampled, DFT coefficients computed exactly
  const N = 256, pts: Array<[number, number]> = [];
  for (let i = 0; i < N; i++) {
    const t = (i / N) * TAU;
    const r = 0.72 + 0.28 * Math.cos(5 * t) + 0.1 * Math.cos(9 * t + 1.2);
    pts.push([Math.cos(t) * r * 1.45, Math.sin(t) * r]);
  }
  const coeffs: Array<{ freq: number; re: number; im: number; amp: number }> = [];
  for (let f = -14; f <= 14; f++) {
    let re = 0, im = 0;
    for (let i = 0; i < N; i++) {
      const ang = (-f * i * TAU) / N;
      const [x, y] = pts[i];
      re += x * Math.cos(ang) - y * Math.sin(ang);
      im += x * Math.sin(ang) + y * Math.cos(ang);
    }
    coeffs.push({ freq: f, re: re / N, im: im / N, amp: Math.hypot(re, im) / N });
  }
  return coeffs.sort((a, b) => b.amp - a.amp);
})();

const drawFourier: DrawFn = (ctx, p) => {
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, W, H);
  const scale = SAFE_R * 0.88;
  const pointAt = (t: number): [number, number] => {
    let x = 0, y = 0;
    for (const c of fourierCoeffs) {
      const ang = c.freq * t;
      x += c.re * Math.cos(ang) - c.im * Math.sin(ang);
      y += c.re * Math.sin(ang) + c.im * Math.cos(ang);
    }
    return [CX + x * scale, CY + y * scale];
  };
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  ctx.lineCap = "round";
  // glow underlay of the traced curve
  ctx.beginPath();
  for (let i = 0; i <= 360; i++) {
    const pt = pointAt((i / 360) * TAU);
    i ? ctx.lineTo(pt[0], pt[1]) : ctx.moveTo(pt[0], pt[1]);
  }
  ctx.closePath();
  ctx.strokeStyle = hsl(262, 97, 60, 0.22);
  ctx.lineWidth = 17;
  ctx.stroke();
  // full traced curve, hue around the loop
  const N = 720;
  let prev = pointAt(0);
  for (let i = 1; i <= N; i++) {
    const pt = pointAt((i / N) * TAU);
    ctx.beginPath();
    ctx.moveTo(prev[0], prev[1]); ctx.lineTo(pt[0], pt[1]);
    ctx.strokeStyle = hsl(186 + (i / N) * 180, 98, 64, 0.92);
    ctx.lineWidth = 5.2;
    ctx.stroke();
    prev = pt;
  }
  // bright recent arc behind the pen (one lap per loop, heartbeat speed)
  const head = hb(p);
  prev = pointAt((head - 0.16) * TAU);
  for (let i = 1; i <= 90; i++) {
    const pt = pointAt((head - 0.16 + (i / 90) * 0.16) * TAU);
    ctx.beginPath();
    ctx.moveTo(prev[0], prev[1]); ctx.lineTo(pt[0], pt[1]);
    ctx.strokeStyle = hsl(46, 100, 68, 0.25 + (i / 90) * 0.75);
    ctx.lineWidth = 4.2;
    ctx.stroke();
    prev = pt;
  }
  // epicycle chain at the pen
  let x = CX, y = CY;
  const t = head * TAU;
  fourierCoeffs.slice(0, 12).forEach((c, idx) => {
    const ang = c.freq * t;
    const dx = (c.re * Math.cos(ang) - c.im * Math.sin(ang)) * scale;
    const dy = (c.re * Math.sin(ang) + c.im * Math.cos(ang)) * scale;
    const r = Math.hypot(dx, dy);
    if (r > 3) {
      ctx.beginPath(); ctx.arc(x, y, r, 0, TAU);
      ctx.strokeStyle = hsl(196 + idx * 16, 96, 68, 0.42);
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + dx, y + dy);
    ctx.strokeStyle = hsl(196 + idx * 16, 98, 76, 0.85);
    ctx.lineWidth = 2;
    ctx.stroke();
    x += dx; y += dy;
  });
  const g = ctx.createRadialGradient(x, y, 0, x, y, 34);
  g.addColorStop(0, hsl(48, 100, 90));
  g.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(x, y, 34, 0, TAU); ctx.fill();
  ctx.restore();
};

/* -------- LSystem: recursive branching trees, swaying --------------- */
const drawLSystem: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(196, 92, 16)], [0.55, hsl(168, 90, 19)], [1, hsl(142, 88, 22)]]);
  glows(ctx, p, [hsl(46, 96, 54, 0.32), hsl(322, 94, 54, 0.24)]);
  const sway = Math.sin(TAU * hb(p));
  const branch = (
    x: number, y: number, ang: number, len: number, depth: number,
    hueBase: number, seed: number,
  ) => {
    const bend = sway * 0.055 * (10 - depth) * 0.32;
    const x2 = x + Math.cos(ang + bend) * len;
    const y2 = y + Math.sin(ang + bend) * len;
    const t = depth / 10;
    ctx.beginPath();
    ctx.moveTo(x, y); ctx.lineTo(x2, y2);
    ctx.strokeStyle = hsl(hueBase + (1 - t) * 70, 92, 30 + (1 - t) * 30);
    ctx.lineWidth = Math.max(1.1, depth * 1.55);
    ctx.lineCap = "round";
    ctx.stroke();
    if (depth <= 1) {
      const wave = pulse(p, seed);
      ctx.beginPath();
      ctx.arc(x2, y2, 4.6 + wave * 4.2, 0, TAU);
      ctx.fillStyle = hsl(hueBase + 120 + wave * 40, 98, 62 + wave * 14, 0.95);
      ctx.fill();
      return;
    }
    const spread = 0.35 + 0.06 * Math.sin(TAU * p + seed * TAU);
    branch(x2, y2, ang - spread, len * 0.76, depth - 1, hueBase, seed + 0.13);
    branch(x2, y2, ang + spread * 0.92, len * 0.74, depth - 1, hueBase, seed + 0.29);
    if (depth > 6) branch(x2, y2, ang + bend * 2, len * 0.68, depth - 2, hueBase, seed + 0.47);
  };
  // strict alignment grid: hero centre tree + symmetric side trees
  branch(CX, H - 26, -Math.PI / 2, 126, 10, 148, 0.1);
  branch(238, H - 26, -Math.PI / 2, 82, 9, 186, 0.45);
  branch(W - 238, H - 26, -Math.PI / 2, 82, 9, 286, 0.72);
  // ground line
  ctx.fillStyle = hsl(48, 96, 62, 0.8);
  ctx.fillRect(0, H - 28, W, 3);
};

export const CirclePacking = comp(drawCirclePacking);
export const Penrose = comp(drawPenrose);
export const Spirograph = comp(drawSpirograph);
export const Fourier = comp(drawFourier);
export const LSystem = comp(drawLSystem);

export const drawsC = { CirclePacking: drawCirclePacking, Penrose: drawPenrose, Spirograph: drawSpirograph, Fourier: drawFourier, LSystem: drawLSystem };
