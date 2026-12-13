import {
  TAU, W, H, CX, CY, SAFE_R, hb, pulse, fract, mulberry32, hsl, bgGrad, glows,
  DrawFn,
} from "./shared";

/* -------- Quantum: atom orbits + superposition wave ----------------- */
const drawQuantum: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(232, 92, 15)], [0.6, hsl(258, 90, 19)], [1, hsl(292, 88, 23)]]);
  glows(ctx, p, [hsl(188, 96, 54, 0.28), hsl(322, 94, 56, 0.24)]);
  // probability wave along bottom
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  ctx.beginPath();
  for (let i = 0; i <= 160; i++) {
    const t = i / 160;
    const x = t * W;
    const env = Math.exp(-Math.pow((t - 0.5) * 2.6, 2));
    const y = H - 96 - Math.sin(t * TAU * 9 - TAU * hb(p) * 3) * 44 * env - env * 30;
    i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
  }
  ctx.strokeStyle = hsl(168, 97, 66, 0.85);
  ctx.lineWidth = 4;
  ctx.stroke();
  ctx.restore();
  const R = SAFE_R * 1.04;
  const orbits = [
    { tilt: 0.32, hue: 188, laps: 3 },
    { tilt: -0.32, hue: 322, laps: 2 },
    { tilt: 1.25, hue: 46, laps: 4 },
  ];
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (const o of orbits) {
    ctx.save();
    ctx.translate(CX, CY - 26);
    ctx.rotate(o.tilt + Math.sin(TAU * hb(p)) * 0.14);
    ctx.beginPath();
    ctx.ellipse(0, 0, R * 1.5, R * 0.52, 0, 0, TAU);
    ctx.strokeStyle = hsl(o.hue, 97, 66, 0.75);
    ctx.lineWidth = 3.4;
    ctx.stroke();
    for (let e = 0; e < 3; e++) {
      const t = TAU * fract(hb(p) * o.laps + e / 3);
      const x = Math.cos(t) * R * 1.5, y = Math.sin(t) * R * 0.52;
      const g = ctx.createRadialGradient(x, y, 0, x, y, 30);
      g.addColorStop(0, hsl(o.hue, 100, 88));
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(x, y, 30, 0, TAU); ctx.fill();
      ctx.beginPath(); ctx.arc(x, y, 8.4, 0, TAU);
      ctx.fillStyle = hsl(o.hue, 100, 76); ctx.fill();
    }
    ctx.restore();
  }
  ctx.restore();
  // nucleus cluster
  const rnd = mulberry32(777);
  for (let i = 0; i < 14; i++) {
    const a = rnd() * TAU, r = rnd() * 56;
    const x = CX + Math.cos(a) * r + Math.sin(TAU * p * 2 + i) * 4;
    const y = CY - 26 + Math.sin(a) * r * 0.8 + Math.cos(TAU * p * 2 + i * 1.7) * 4;
    const g = ctx.createRadialGradient(x - 6, y - 6, 2, x, y, 24);
    const hue = i % 2 ? 322 : 196;
    g.addColorStop(0, hsl(hue, 100, 86));
    g.addColorStop(1, hsl(hue, 94, 46));
    ctx.beginPath(); ctx.arc(x, y, 27, 0, TAU);
    ctx.fillStyle = g; ctx.fill();
  }
};

/* -------- Cyber: shield over hex grid with scan rings --------------- */
const drawCyber: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(222, 94, 13)], [0.6, hsl(244, 92, 17)], [1, hsl(276, 90, 21)]]);
  // hex grid
  const hexR = 46;
  ctx.strokeStyle = hsl(188, 94, 60, 0.28);
  ctx.lineWidth = 1.8;
  for (let row = -1; row < 10; row++)
    for (let col = -1; col < 18; col++) {
      const x = col * hexR * 1.5;
      const y = row * hexR * 1.74 + (col % 2 ? hexR * 0.87 : 0);
      const wave = pulse(p, fract(Math.hypot(x - CX, y - CY) / 900));
      ctx.beginPath();
      for (let s = 0; s <= 6; s++) {
        const a = (s / 6) * TAU + Math.PI / 6;
        const hx = x + Math.cos(a) * hexR * 0.92, hy = y + Math.sin(a) * hexR * 0.92;
        s ? ctx.lineTo(hx, hy) : ctx.moveTo(hx, hy);
      }
      ctx.closePath();
      ctx.fillStyle = hsl(196 + wave * 90, 92, 26 + wave * 22, 0.5);
      ctx.fill();
      ctx.stroke();
    }
  // scan rings expanding from shield
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (let k = 0; k < 3; k++) {
    const t = fract(hb(p) + k / 3);
    ctx.beginPath();
    ctx.arc(CX, CY, 90 + t * 520, 0, TAU);
    ctx.strokeStyle = hsl(168, 97, 66, (1 - t) * 0.65);
    ctx.lineWidth = 4;
    ctx.stroke();
  }
  ctx.restore();
  // shield
  const sw = 190 + pulse(p) * 10, sh = 240 + pulse(p) * 12;
  const shieldPath = (scale: number) => {
    ctx.beginPath();
    ctx.moveTo(CX, CY - sh * scale);
    ctx.bezierCurveTo(CX + sw * scale * 0.72, CY - sh * scale * 0.82, CX + sw * scale, CY - sh * scale * 0.6, CX + sw * scale, CY - sh * scale * 0.1);
    ctx.bezierCurveTo(CX + sw * scale, CY + sh * scale * 0.55, CX + sw * scale * 0.5, CY + sh * scale * 0.92, CX, CY + sh * scale * 1.08);
    ctx.bezierCurveTo(CX - sw * scale * 0.5, CY + sh * scale * 0.92, CX - sw * scale, CY + sh * scale * 0.55, CX - sw * scale, CY - sh * scale * 0.1);
    ctx.bezierCurveTo(CX - sw * scale, CY - sh * scale * 0.6, CX - sw * scale * 0.72, CY - sh * scale * 0.82, CX, CY - sh * scale);
    ctx.closePath();
  };
  const g = ctx.createLinearGradient(CX - sw, CY - sh, CX + sw, CY + sh);
  g.addColorStop(0, hsl(188, 96, 58));
  g.addColorStop(0.55, hsl(232, 94, 48));
  g.addColorStop(1, hsl(292, 92, 52));
  shieldPath(1);
  ctx.fillStyle = g;
  ctx.fill();
  ctx.strokeStyle = hsl(168, 98, 78);
  ctx.lineWidth = 5;
  ctx.stroke();
  shieldPath(0.8);
  ctx.strokeStyle = hsl(48, 100, 74, 0.85);
  ctx.lineWidth = 3.4;
  ctx.stroke();
  // check mark drawing itself (dash offset cycles)
  ctx.beginPath();
  ctx.moveTo(CX - 74, CY + 6);
  ctx.lineTo(CX - 22, CY + 62);
  ctx.lineTo(CX + 82, CY - 72);
  ctx.strokeStyle = "#fff";
  ctx.lineWidth = 21;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.setLineDash([280]);
  ctx.lineDashOffset = 280 * (1 - Math.min(1, fract(hb(p)) * 3));
  ctx.stroke();
  ctx.setLineDash([]);
  void SAFE_R;
};

/* -------- Blockchain: linked isometric blocks chain ------------------ */
const drawBlockchain: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(226, 92, 15)], [0.6, hsl(252, 90, 19)], [1, hsl(286, 88, 23)]]);
  glows(ctx, p, [hsl(46, 96, 54, 0.26), hsl(188, 94, 54, 0.28)]);
  const cube = (cx: number, cy: number, s: number, hue: number, rot: number) => {
    const w = s, h = s * 0.58;
    const top: Array<[number, number]> = [[cx, cy - h], [cx + w, cy - h / 2], [cx, cy], [cx - w, cy - h / 2]];
    const left: Array<[number, number]> = [[cx - w, cy - h / 2], [cx, cy], [cx, cy + h], [cx - w, cy + h / 2]];
    const right: Array<[number, number]> = [[cx, cy], [cx + w, cy - h / 2], [cx + w, cy + h / 2], [cx, cy + h]];
    const face = (pts: Array<[number, number]>, lit: number) => {
      ctx.beginPath();
      pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      ctx.closePath();
      ctx.fillStyle = hsl(hue, 92, lit, 0.94);
      ctx.fill();
      ctx.strokeStyle = hsl(hue + 50, 97, 78, 0.9);
      ctx.lineWidth = 2.4;
      ctx.stroke();
    };
    face(left, 34);
    face(right, 46);
    face(top, 62);
    // hash dots on top face, rotating pattern
    for (let i = 0; i < 6; i++) {
      const a = rot + (i / 6) * TAU;
      const x = cx + Math.cos(a) * w * 0.42;
      const y = cy - h / 2 + Math.sin(a) * h * 0.42;
      ctx.beginPath(); ctx.arc(x, y, 4.6, 0, TAU);
      ctx.fillStyle = hsl(48, 100, 80, 0.95);
      ctx.fill();
    }
  };
  const N = 6;
  const centres: Array<[number, number]> = [];
  for (let i = 0; i < N; i++) {
    const t = i / (N - 1);
    const x = 150 + t * (W - 300);
    const y = CY + Math.sin(t * Math.PI * 1.6 + Math.sin(TAU * hb(p)) * 0.5) * 150 - 30;
    centres.push([x, y]);
  }
  // chain links
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (let i = 0; i < N - 1; i++) {
    const [ax, ay] = centres[i], [bx, by] = centres[i + 1];
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.quadraticCurveTo((ax + bx) / 2, (ay + by) / 2 - 66, bx, by);
    ctx.strokeStyle = hsl(188 + i * 26, 96, 66, 0.8);
    ctx.lineWidth = 5;
    ctx.setLineDash([16, 12]);
    ctx.lineDashOffset = -hb(p) * 280;
    ctx.stroke();
    ctx.setLineDash([]);
    const t = fract(hb(p) * 2 + i / N);
    const mx = (ax + bx) / 2, my = (ay + by) / 2 - 66;
    const qx = (1 - t) * (1 - t) * ax + 2 * (1 - t) * t * mx + t * t * bx;
    const qy = (1 - t) * (1 - t) * ay + 2 * (1 - t) * t * my + t * t * by;
    ctx.beginPath(); ctx.arc(qx, qy, 7, 0, TAU);
    ctx.fillStyle = hsl(48, 100, 78);
    ctx.fill();
  }
  ctx.restore();
  centres.forEach(([x, y], i) => {
    const bob = Math.sin(TAU * (hb(p) + i / N)) * 14;
    cube(x, y + bob, 94 + pulse(p, i / N) * 12, 188 + i * 27, TAU * hb(p) + i);
  });
};

/* -------- SmartCity: skyline, lit windows, drones, data arcs -------- */
const cityBuildings = (() => {
  const rnd = mulberry32(20240);
  const out = [];
  let x = -30;
  while (x < W + 30) {
    const w = 74 + rnd() * 96;
    out.push({ x, w, h: 190 + rnd() * 330, hue: 222 + rnd() * 70, seed: rnd() });
    x += w + 14;
  }
  return out;
})();
const drawSmartCity: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(232, 92, 17)], [0.55, hsl(262, 90, 22)], [1, hsl(312, 88, 26)]]);
  // moon + stars
  const rnd = mulberry32(31415);
  for (let i = 0; i < 110; i++) {
    const x = rnd() * W, y = rnd() * 330, ph = rnd();
    ctx.beginPath(); ctx.arc(x, y, 1 + pulse(p, ph) * 1.8, 0, TAU);
    ctx.fillStyle = hsl(196 + ph * 130, 96, 80, 0.4 + pulse(p, ph) * 0.6);
    ctx.fill();
  }
  const moonX = 180 + Math.cos(TAU * hb(p)) * 40, moonY = 116 + Math.sin(TAU * hb(p)) * 18;
  const mg = ctx.createRadialGradient(moonX - 14, moonY - 14, 6, moonX, moonY, 52);
  mg.addColorStop(0, hsl(52, 100, 92));
  mg.addColorStop(1, hsl(42, 96, 66));
  ctx.beginPath(); ctx.arc(moonX, moonY, 46, 0, TAU);
  ctx.fillStyle = mg; ctx.fill();
  // data arcs between rooftops
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (let i = 0; i < cityBuildings.length - 2; i += 2) {
    const a = cityBuildings[i], b = cityBuildings[i + 2];
    const ax = a.x + a.w / 2, ay = H - 70 - a.h;
    const bx = b.x + b.w / 2, by = H - 70 - b.h;
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.quadraticCurveTo((ax + bx) / 2, Math.min(ay, by) - 130, bx, by);
    ctx.strokeStyle = hsl(188 + i * 14, 96, 68, 0.55);
    ctx.lineWidth = 3;
    ctx.setLineDash([12, 10]);
    ctx.lineDashOffset = -hb(p) * 220;
    ctx.stroke();
    ctx.setLineDash([]);
  }
  ctx.restore();
  // buildings with lit window grid
  for (const b of cityBuildings) {
    const top = H - 70 - b.h;
    const g = ctx.createLinearGradient(b.x, top, b.x + b.w, top);
    g.addColorStop(0, hsl(b.hue, 88, 30));
    g.addColorStop(1, hsl(b.hue + 34, 86, 20));
    ctx.fillStyle = g;
    ctx.fillRect(b.x, top, b.w, b.h);
    ctx.strokeStyle = hsl(b.hue + 60, 94, 68, 0.8);
    ctx.lineWidth = 2.2;
    ctx.strokeRect(b.x, top, b.w, b.h);
    const cols = Math.floor(b.w / 24), rows = Math.floor(b.h / 34);
    for (let r = 0; r < rows; r++)
      for (let c = 0; c < cols; c++) {
        const lit = pulse(p, fract(b.seed + r * 0.37 + c * 0.61)) > 0.42;
        ctx.fillStyle = lit ? hsl(46, 100, 70, 0.95) : hsl(206, 80, 40, 0.5);
        ctx.fillRect(b.x + 9 + c * 24, top + 12 + r * 34, 13, 18);
      }
    // rooftop beacon
    ctx.beginPath(); ctx.arc(b.x + b.w / 2, top - 8, 4 + pulse(p, b.seed) * 3.4, 0, TAU);
    ctx.fillStyle = hsl(348, 98, 68);
    ctx.fill();
  }
  // street light trails
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (let lane = 0; lane < 3; lane++) {
    const y = H - 48 + lane * 17;
    for (let k = 0; k < 7; k++) {
      const t = fract(hb(p) * (lane % 2 ? -1 : 1) + k / 7 + lane * 0.21);
      const x = t * (W + 240) - 120;
      const grad = ctx.createLinearGradient(x - 110, y, x, y);
      const hue = lane === 1 ? 348 : 46;
      grad.addColorStop(0, hsl(hue, 98, 66, 0));
      grad.addColorStop(1, hsl(hue, 98, 72, 0.95));
      ctx.fillStyle = grad;
      ctx.fillRect(x - 110, y - 3.4, 110, 6.8);
    }
  }
  ctx.restore();
  ctx.fillStyle = hsl(238, 88, 16);
  ctx.fillRect(0, H - 70, W, 4);
};

/* -------- Chip: CPU die with circuit traces and pulses -------------- */
const drawChip: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(222, 92, 15)], [0.6, hsl(248, 90, 19)], [1, hsl(284, 88, 23)]]);
  const S = 300;
  const x0 = CX - S / 2, y0 = CY - S / 2;
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  ctx.lineCap = "round";
  // circuit traces radiating to edges, right-angle bends
  const rnd = mulberry32(11223);
  for (let i = 0; i < 44; i++) {
    const side = i % 4;
    const t = fract(i / 44 * 4 + rnd() * 0.2);
    let sx = 0, sy = 0, ex = 0, ey = 0;
    if (side === 0) { sx = x0 + t * S; sy = y0; ex = sx + (rnd() - 0.5) * 260; ey = -30; }
    if (side === 1) { sx = x0 + S; sy = y0 + t * S; ex = W + 30; ey = sy + (rnd() - 0.5) * 260; }
    if (side === 2) { sx = x0 + t * S; sy = y0 + S; ex = sx + (rnd() - 0.5) * 260; ey = H + 30; }
    if (side === 3) { sx = x0; sy = y0 + t * S; ex = -30; ey = sy + (rnd() - 0.5) * 260; }
    const mx = side % 2 ? (sx + ex) / 2 : sx;
    const my = side % 2 ? sy : (sy + ey) / 2;
    const hue = 176 + rnd() * 170;
    ctx.beginPath();
    ctx.moveTo(sx, sy); ctx.lineTo(mx, my); ctx.lineTo(ex, ey);
    ctx.strokeStyle = hsl(hue, 94, 58, 0.62);
    ctx.lineWidth = 3.2;
    ctx.stroke();
    ctx.beginPath(); ctx.arc(ex, ey, 6, 0, TAU);
    ctx.fillStyle = hsl(hue, 97, 72, 0.9);
    ctx.fill();
    // pulse along trace
    const pt = fract(hb(p) * 2 + rnd());
    const seg = pt < 0.5 ? pt * 2 : (pt - 0.5) * 2;
    const px = pt < 0.5 ? sx + (mx - sx) * seg : mx + (ex - mx) * seg;
    const py = pt < 0.5 ? sy + (my - sy) * seg : my + (ey - my) * seg;
    ctx.beginPath(); ctx.arc(px, py, 5.2, 0, TAU);
    ctx.fillStyle = hsl(48, 100, 80, 0.98);
    ctx.fill();
  }
  ctx.restore();
  // pins
  ctx.fillStyle = hsl(46, 96, 64);
  const pins = 12;
  for (let i = 0; i < pins; i++) {
    const t = (i + 0.5) / pins;
    ctx.fillRect(x0 + t * S - 7, y0 - 34, 14, 34);
    ctx.fillRect(x0 + t * S - 7, y0 + S, 14, 34);
    ctx.fillRect(x0 - 34, y0 + t * S - 7, 34, 14);
    ctx.fillRect(x0 + S, y0 + t * S - 7, 34, 14);
  }
  // die body depth shading
  const g = ctx.createLinearGradient(x0, y0, x0 + S, y0 + S);
  g.addColorStop(0, hsl(196, 94, 52));
  g.addColorStop(0.5, hsl(248, 92, 42));
  g.addColorStop(1, hsl(312, 90, 46));
  ctx.beginPath();
  ctx.roundRect(x0, y0, S, S, 26);
  ctx.fillStyle = g;
  ctx.fill();
  ctx.strokeStyle = hsl(188, 98, 80);
  ctx.lineWidth = 4;
  ctx.stroke();
  ctx.beginPath();
  ctx.roundRect(x0 + 34, y0 + 34, S - 68, S - 68, 18);
  ctx.strokeStyle = hsl(48, 100, 76, 0.85);
  ctx.lineWidth = 3;
  ctx.stroke();
  // inner core grid pulsing
  for (let r = 0; r < 4; r++)
    for (let c = 0; c < 4; c++) {
      const wave = pulse(p, (r * 4 + c) / 16);
      ctx.fillStyle = hsl(168 + wave * 120, 96, 44 + wave * 28, 0.92);
      ctx.beginPath();
      ctx.roundRect(x0 + 56 + c * 50, y0 + 56 + r * 50, 40, 40, 8);
      ctx.fill();
    }
  const cg = ctx.createRadialGradient(CX, CY, 0, CX, CY, 150);
  cg.addColorStop(0, hsl(48, 100, 84, 0.5 + pulse(p) * 0.3));
  cg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = cg;
  ctx.beginPath(); ctx.arc(CX, CY, 150, 0, TAU); ctx.fill();
};

export const drawsG = { Quantum: drawQuantum, Cyber: drawCyber, Blockchain: drawBlockchain, SmartCity: drawSmartCity, Chip: drawChip };
