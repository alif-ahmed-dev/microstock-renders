import {
  TAU, W, H, CX, CY, SAFE_R, hb, pulse, fract, mulberry32, hsl, bgGrad, glows,
  DrawFn,
} from "./shared";

/* -------- DNA: rotating double helix with base-pair rungs ----------- */
const drawDNA: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(206, 92, 16)], [0.55, hsl(238, 90, 20)], [1, hsl(282, 88, 24)]]);
  glows(ctx, p, [hsl(168, 96, 54, 0.3), hsl(322, 94, 56, 0.26)]);
  const N = 64;
  const x0 = 110, x1 = W - 110;
  const amp = SAFE_R * 0.78;
  const ptAt = (t: number, strand: number): [number, number, number] => {
    const ang = t * TAU * 3 - TAU * hb(p) * 2 + strand * Math.PI;
    const x = x0 + t * (x1 - x0);
    const y = CY + Math.sin(ang) * amp * (0.82 + 0.18 * Math.sin(t * Math.PI));
    const z = Math.cos(ang);
    return [x, y, z];
  };
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  ctx.lineCap = "round";
  // rungs first (behind front strand)
  for (let i = 0; i <= N; i++) {
    const t = i / N;
    const [ax, ay] = ptAt(t, 0);
    const [bx, by] = ptAt(t, 1);
    ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by);
    ctx.strokeStyle = hsl(46 + (i % 4) * 62, 96, 64, 0.42);
    ctx.lineWidth = 3.4;
    ctx.stroke();
    const mx = (ax + bx) / 2, my = (ay + by) / 2;
    ctx.beginPath(); ctx.arc(mx, my, 3.2 + pulse(p, t) * 2.2, 0, TAU);
    ctx.fillStyle = hsl(46 + (i % 4) * 62, 100, 76, 0.95);
    ctx.fill();
  }
  for (const strand of [0, 1]) {
    let prev = ptAt(0, strand);
    for (let i = 1; i <= 220; i++) {
      const pt = ptAt(i / 220, strand);
      ctx.beginPath();
      ctx.moveTo(prev[0], prev[1]); ctx.lineTo(pt[0], pt[1]);
      ctx.strokeStyle = hsl(strand ? 322 : 186, 98, 52 + (pt[2] + 1) * 17, 0.96);
      ctx.lineWidth = 7 + (pt[2] + 1) * 3.4;
      ctx.stroke();
      prev = pt;
    }
    for (let i = 0; i <= N; i += 2) {
      const [x, y, z] = ptAt(i / N, strand);
      ctx.beginPath(); ctx.arc(x, y, 7 + (z + 1) * 3.6, 0, TAU);
      ctx.fillStyle = hsl(strand ? 322 : 186, 98, 64 + z * 10);
      ctx.fill();
      ctx.beginPath(); ctx.arc(x - 3, y - 3, 3, 0, TAU);
      ctx.fillStyle = "rgba(255,255,255,0.9)"; ctx.fill();
    }
  }
  ctx.restore();
};

/* -------- Renewable: wind turbines + solar field + sun -------------- */
const drawRenewable: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(196, 94, 34)], [0.55, hsl(178, 92, 36)], [1, hsl(142, 90, 30)]]);
  // sun with rotating rays
  const sunX = W - 210, sunY = 138;
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * TAU + TAU * hb(p) * 0.5;
    ctx.beginPath();
    ctx.moveTo(sunX + Math.cos(a) * 62, sunY + Math.sin(a) * 62);
    ctx.lineTo(sunX + Math.cos(a) * (92 + pulse(p, i / 12) * 26), sunY + Math.sin(a) * (92 + pulse(p, i / 12) * 26));
    ctx.strokeStyle = hsl(46, 100, 68, 0.85);
    ctx.lineWidth = 7;
    ctx.lineCap = "round";
    ctx.stroke();
  }
  ctx.restore();
  const sg = ctx.createRadialGradient(sunX - 16, sunY - 16, 4, sunX, sunY, 58);
  sg.addColorStop(0, hsl(52, 100, 88));
  sg.addColorStop(1, hsl(36, 100, 58));
  ctx.beginPath(); ctx.arc(sunX, sunY, 54, 0, TAU);
  ctx.fillStyle = sg; ctx.fill();
  // rolling hills
  for (const [base, hue, amp, ph] of [[560, 146, 44, 0], [624, 132, 36, 0.4]] as const) {
    ctx.beginPath();
    ctx.moveTo(0, H);
    for (let x = 0; x <= W; x += 32) {
      const y = base + Math.sin((x / W) * TAU * 1.5 + ph * TAU + Math.sin(TAU * p) * 0.24) * amp;
      ctx.lineTo(x, y);
    }
    ctx.lineTo(W, H);
    ctx.closePath();
    ctx.fillStyle = hsl(hue, 88, 30);
    ctx.fill();
  }
  // solar panels row (perspective parallelograms, glint sweep)
  for (let i = 0; i < 5; i++) {
    const x = 90 + i * 232, y = 612;
    ctx.beginPath();
    ctx.moveTo(x, y + 58); ctx.lineTo(x + 42, y); ctx.lineTo(x + 196, y); ctx.lineTo(x + 154, y + 58);
    ctx.closePath();
    const glint = pulse(p, i / 5);
    ctx.fillStyle = hsl(222, 92, 34 + glint * 22);
    ctx.fill();
    ctx.strokeStyle = hsl(188, 96, 72, 0.9);
    ctx.lineWidth = 2.6; ctx.stroke();
    ctx.strokeStyle = hsl(188, 90, 66, 0.55);
    ctx.lineWidth = 1.6;
    for (let k = 1; k < 4; k++) {
      ctx.beginPath();
      ctx.moveTo(x + k * 38.5, y + 58); ctx.lineTo(x + 42 + k * 38.5, y);
      ctx.stroke();
    }
    ctx.beginPath(); ctx.moveTo(x + 21, y + 29); ctx.lineTo(x + 175, y + 29); ctx.stroke();
  }
  // turbines
  const turbine = (x: number, groundY: number, hgt: number, laps: number, ph: number) => {
    ctx.beginPath();
    ctx.moveTo(x - 9, groundY); ctx.lineTo(x, groundY - hgt); ctx.lineTo(x + 9, groundY);
    ctx.closePath();
    ctx.fillStyle = hsl(196, 60, 88);
    ctx.fill();
    const hubY = groundY - hgt;
    for (let b = 0; b < 3; b++) {
      const a = (b / 3) * TAU + TAU * fract(hb(p) * laps + ph);
      const tipX = x + Math.cos(a) * hgt * 0.52;
      const tipY = hubY + Math.sin(a) * hgt * 0.52;
      const px = Math.cos(a + Math.PI / 2) * 13, py = Math.sin(a + Math.PI / 2) * 13;
      ctx.beginPath();
      ctx.moveTo(x + px, hubY + py);
      ctx.lineTo(tipX, tipY);
      ctx.lineTo(x - px * 0.4, hubY - py * 0.4);
      ctx.closePath();
      ctx.fillStyle = hsl(196, 70, 94, 0.96);
      ctx.fill();
      ctx.strokeStyle = hsl(206, 80, 62, 0.7);
      ctx.lineWidth = 1.6; ctx.stroke();
    }
    ctx.beginPath(); ctx.arc(x, hubY, 11, 0, TAU);
    ctx.fillStyle = hsl(46, 100, 66); ctx.fill();
  };
  turbine(250, 592, 300, 3, 0);
  turbine(640, 612, 356, 2, 0.33);
  turbine(1010, 588, 272, 4, 0.66);
  // drifting energy leaves / particles
  const rnd = mulberry32(4242);
  for (let i = 0; i < 42; i++) {
    const bx = rnd() * W, by = rnd() * 420, ph = rnd();
    const x = fract(bx / W + hb(p) * 0.5) * W;
    const y = by + Math.sin(TAU * (p + ph)) * 22;
    ctx.beginPath(); ctx.arc(x, y, 3 + ph * 3.4, 0, TAU);
    ctx.fillStyle = hsl(96 + ph * 70, 96, 70, 0.85);
    ctx.fill();
  }
};

/* -------- Finance: candlesticks + rising glow line + bars ----------- */
const drawFinance: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(222, 92, 15)], [0.6, hsl(248, 90, 19)], [1, hsl(282, 88, 23)]]);
  // grid
  ctx.strokeStyle = hsl(196, 90, 66, 0.16);
  ctx.lineWidth = 1.4;
  for (let x = 80; x < W; x += 80) { ctx.beginPath(); ctx.moveTo(x, 60); ctx.lineTo(x, H - 90); ctx.stroke(); }
  for (let y = 60; y < H - 60; y += 72) { ctx.beginPath(); ctx.moveTo(60, y); ctx.lineTo(W - 60, y); ctx.stroke(); }
  const N = 26;
  const rnd = mulberry32(1357);
  const vals = Array.from({ length: N }, (_, i) => {
    const trend = i / (N - 1);
    return 0.16 + trend * 0.62 + Math.sin(i * 1.7) * 0.07 + (rnd() - 0.5) * 0.08;
  });
  const xAt = (i: number) => 110 + (i / (N - 1)) * (W - 220);
  const yAt = (v: number) => H - 110 - v * (H - 240);
  // volume bars
  for (let i = 0; i < N; i++) {
    const hgt = 34 + vals[i] * 120 * (0.8 + pulse(p, i / N) * 0.4);
    ctx.fillStyle = hsl(196 + (i / N) * 130, 92, 48, 0.5);
    ctx.fillRect(xAt(i) - 13, H - 92 - hgt, 26, hgt);
  }
  // candlesticks, breathing with heartbeat wave
  for (let i = 0; i < N; i++) {
    const wave = pulse(p, i / N * 0.8);
    const open = vals[i] - 0.035 - wave * 0.02;
    const close = vals[i] + 0.04 + wave * 0.025;
    const up = i % 5 !== 3;
    const hue = up ? 152 : 348;
    const x = xAt(i);
    ctx.beginPath();
    ctx.moveTo(x, yAt(close + 0.07)); ctx.lineTo(x, yAt(open - 0.06));
    ctx.strokeStyle = hsl(hue, 96, 68, 0.9);
    ctx.lineWidth = 3.4; ctx.stroke();
    ctx.fillStyle = hsl(hue, 94, 52);
    const top = yAt(Math.max(open, close)), bot = yAt(Math.min(open, close));
    ctx.fillRect(x - 14, top, 28, Math.max(10, bot - top));
    ctx.strokeStyle = hsl(hue, 98, 76, 0.9);
    ctx.lineWidth = 2;
    ctx.strokeRect(x - 14, top, 28, Math.max(10, bot - top));
  }
  // rising line with travelling head
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  ctx.beginPath();
  vals.forEach((v, i) => (i ? ctx.lineTo(xAt(i), yAt(v + 0.1)) : ctx.moveTo(xAt(i), yAt(v + 0.1))));
  ctx.strokeStyle = hsl(46, 100, 66, 0.95);
  ctx.lineWidth = 6;
  ctx.stroke();
  const head = fract(hb(p)) * (N - 1);
  const hi = Math.floor(head), hf = head - hi;
  const hx = xAt(hi) + (xAt(Math.min(N - 1, hi + 1)) - xAt(hi)) * hf;
  const hy = yAt(vals[hi] + 0.1) + (yAt(vals[Math.min(N - 1, hi + 1)] + 0.1) - yAt(vals[hi] + 0.1)) * hf;
  const g = ctx.createRadialGradient(hx, hy, 0, hx, hy, 44);
  g.addColorStop(0, hsl(48, 100, 88));
  g.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(hx, hy, 44, 0, TAU); ctx.fill();
  // arrow head at line end, pulsing
  const ex = xAt(N - 1), ey = yAt(vals[N - 1] + 0.1);
  const s = 20 + pulse(p) * 8;
  ctx.beginPath();
  ctx.moveTo(ex + s, ey - s * 0.7);
  ctx.lineTo(ex - s * 0.4, ey - s * 0.55);
  ctx.lineTo(ex + s * 0.35, ey + s * 0.5);
  ctx.closePath();
  ctx.fillStyle = hsl(152, 96, 62);
  ctx.fill();
  ctx.restore();
};

/* -------- Silk: flowing fabric ribbons with sheen ------------------- */
const drawSilk: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(318, 86, 19)], [0.55, hsl(282, 88, 22)], [1, hsl(238, 90, 25)]]);
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  const ribbons = 9;
  for (let r = 0; r < ribbons; r++) {
    const baseY = 70 + (r / (ribbons - 1)) * (H - 140);
    const hue = 322 - r * 17;
    const thick = 34 + (r % 3) * 16;
    const path = (dy: number) => {
      ctx.beginPath();
      for (let i = 0; i <= 110; i++) {
        const t = i / 110;
        const x = -40 + t * (W + 80);
        const y = baseY + dy +
          Math.sin(t * TAU * 2 + TAU * hb(p) * (r % 2 ? -1 : 1) + r * 0.9) * 54 +
          Math.sin(t * TAU * 5 - TAU * hb(p) * 2 + r) * 13;
        i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      }
    };
    // ribbon body: filled band between two offset curves
    ctx.beginPath();
    for (let i = 0; i <= 110; i++) {
      const t = i / 110;
      const x = -40 + t * (W + 80);
      const y = baseY - thick / 2 +
        Math.sin(t * TAU * 2 + TAU * hb(p) * (r % 2 ? -1 : 1) + r * 0.9) * 54 +
        Math.sin(t * TAU * 5 - TAU * hb(p) * 2 + r) * 13;
      i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    }
    for (let i = 110; i >= 0; i--) {
      const t = i / 110;
      const x = -40 + t * (W + 80);
      const y = baseY + thick / 2 +
        Math.sin(t * TAU * 2 + TAU * hb(p) * (r % 2 ? -1 : 1) + r * 0.9) * 54 +
        Math.sin(t * TAU * 5 - TAU * hb(p) * 2 + r) * 13;
      ctx.lineTo(x, y);
    }
    ctx.closePath();
    const g = ctx.createLinearGradient(0, baseY - 90, 0, baseY + 90);
    g.addColorStop(0, hsl(hue, 94, 66, 0.5));
    g.addColorStop(0.5, hsl(hue + 34, 92, 44, 0.42));
    g.addColorStop(1, hsl(hue + 70, 94, 60, 0.5));
    ctx.fillStyle = g;
    ctx.fill();
    // sheen line travelling along ribbon
    path(0);
    ctx.strokeStyle = hsl(hue + 20, 98, 78, 0.65);
    ctx.lineWidth = 3.2;
    ctx.stroke();
  }
  ctx.restore();
  glows(ctx, p, [hsl(46, 96, 56, 0.24), hsl(188, 94, 54, 0.22)]);
};

/* -------- Galaxy: spiral arms of stars, rotating -------------------- */
const galaxyStars = (() => {
  const rnd = mulberry32(60606);
  return Array.from({ length: 2300 }, () => {
    const arm = Math.floor(rnd() * 3);
    const t = Math.pow(rnd(), 0.72);
    const ang = arm * (TAU / 3) + t * 4.4 + (rnd() - 0.5) * (0.85 - t * 0.42);
    return { t, ang, size: 1.1 + rnd() * 3.4, hue: rnd(), ph: rnd() };
  });
})();
const drawGalaxy: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(248, 90, 12)], [0.6, hsl(268, 88, 16)], [1, hsl(222, 92, 18)]]);
  const rot = TAU * hb(p); // whole turn, exact loop
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  // nebula clouds
  for (let k = 0; k < 6; k++) {
    const a = (k / 6) * TAU + rot;
    const x = CX + Math.cos(a) * 330, y = CY + Math.sin(a) * 180;
    const g = ctx.createRadialGradient(x, y, 0, x, y, 300);
    g.addColorStop(0, hsl(262 + k * 22, 92, 52, 0.34));
    g.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);
  }
  for (const s of galaxyStars) {
    const r = 24 + s.t * 560;
    const a = s.ang + TAU * hb(p); // whole turn: exact loop
    const x = CX + Math.cos(a) * r * 1.32;
    const y = CY + Math.sin(a) * r * 0.72;
    if (x < -10 || x > W + 10 || y < -10 || y > H + 10) continue;
    const tw = pulse(p, s.ph);
    ctx.beginPath();
    ctx.arc(x, y, s.size * (0.7 + tw * 0.7), 0, TAU);
    ctx.fillStyle = hsl(196 + s.hue * 160, 97, 58 + tw * 30, 0.5 + tw * 0.5);
    ctx.fill();
  }
  ctx.restore();
  // core
  const cg = ctx.createRadialGradient(CX, CY, 0, CX, CY, 190);
  cg.addColorStop(0, hsl(48, 100, 92));
  cg.addColorStop(0.25, hsl(36, 100, 68, 0.9));
  cg.addColorStop(0.6, hsl(322, 94, 56, 0.4));
  cg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = cg;
  ctx.beginPath(); ctx.arc(CX, CY, 190, 0, TAU); ctx.fill();
  void SAFE_R;
};

export const drawsF = { DNA: drawDNA, Renewable: drawRenewable, Finance: drawFinance, Silk: drawSilk, Galaxy: drawGalaxy };
