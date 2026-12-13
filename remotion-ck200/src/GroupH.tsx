import {
  TAU, W, H, CX, CY, SAFE_R, hb, pulse, fract, mulberry32, hsl, bgGrad, glows,
  DrawFn,
} from "./shared";

/* -------- Neural: layered feed-forward network, signals ------------- */
const drawNeural: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(228, 92, 15)], [0.6, hsl(254, 90, 19)], [1, hsl(288, 88, 23)]]);
  glows(ctx, p, [hsl(168, 96, 54, 0.26), hsl(322, 94, 56, 0.24)]);
  const layers = [5, 8, 8, 6, 3];
  const nodes: Array<Array<{ x: number; y: number }>> = layers.map((n, li) => {
    const x = 170 + (li / (layers.length - 1)) * (W - 340);
    return Array.from({ length: n }, (_, i) => ({
      x,
      y: CY + (i - (n - 1) / 2) * 82 + Math.sin(TAU * hb(p) + li + i) * 7,
    }));
  });
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (let li = 0; li < layers.length - 1; li++)
    for (const a of nodes[li])
      for (const b of nodes[li + 1]) {
        const wave = pulse(p, fract((a.y + b.y) / 900 + li / 5));
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
        ctx.strokeStyle = hsl(188 + li * 34, 94, 58, 0.13 + wave * 0.3);
        ctx.lineWidth = 1.8;
        ctx.stroke();
      }
  // signal packets layer to layer
  for (let k = 0; k < 30; k++) {
    const li = k % (layers.length - 1);
    const a = nodes[li][k % nodes[li].length];
    const b = nodes[li + 1][(k * 3) % nodes[li + 1].length];
    const t = fract(hb(p) * 2 + k / 30);
    const x = a.x + (b.x - a.x) * t, y = a.y + (b.y - a.y) * t;
    ctx.beginPath(); ctx.arc(x, y, 5, 0, TAU);
    ctx.fillStyle = hsl(48, 100, 80, 0.98);
    ctx.fill();
  }
  nodes.forEach((layer, li) =>
    layer.forEach((n, i) => {
      const wave = pulse(p, fract(li / 5 + i / 9));
      const r = 19 + wave * 9;
      const g = ctx.createRadialGradient(n.x - 6, n.y - 6, 2, n.x, n.y, r * 1.7);
      g.addColorStop(0, hsl(188 + li * 34, 100, 88));
      g.addColorStop(0.55, hsl(188 + li * 34, 96, 58));
      g.addColorStop(1, hsl(188 + li * 34, 94, 40, 0.25));
      ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, TAU);
      ctx.fillStyle = g; ctx.fill();
      ctx.strokeStyle = hsl(188 + li * 34, 98, 82, 0.9);
      ctx.lineWidth = 2.4; ctx.stroke();
    }),
  );
  ctx.restore();
};

/* -------- WorldMap: dotted continents with connection arcs ---------- */
// Rough continent polygons in normalized map coords (x 0..1, y 0..1).
const continents: Array<Array<[number, number]>> = [
  // North America
  [[0.03,0.30],[0.10,0.16],[0.20,0.10],[0.28,0.14],[0.30,0.24],[0.26,0.34],[0.22,0.40],[0.18,0.46],[0.13,0.44],[0.10,0.38],[0.05,0.36]],
  // South America
  [[0.20,0.52],[0.27,0.50],[0.31,0.58],[0.29,0.72],[0.25,0.86],[0.22,0.88],[0.20,0.72],[0.18,0.60]],
  // Europe
  [[0.44,0.30],[0.47,0.18],[0.53,0.14],[0.56,0.22],[0.53,0.30],[0.49,0.34],[0.45,0.34]],
  // Africa
  [[0.45,0.40],[0.53,0.38],[0.58,0.46],[0.57,0.62],[0.52,0.78],[0.49,0.78],[0.45,0.62],[0.43,0.48]],
  // Asia
  [[0.56,0.20],[0.66,0.12],[0.80,0.12],[0.88,0.20],[0.86,0.32],[0.78,0.36],[0.74,0.48],[0.69,0.54],[0.66,0.44],[0.60,0.38],[0.56,0.30]],
  // SE Asia / Indonesia
  [[0.72,0.58],[0.80,0.56],[0.86,0.62],[0.82,0.68],[0.74,0.66]],
  // Australia
  [[0.80,0.72],[0.88,0.70],[0.91,0.78],[0.86,0.86],[0.80,0.84],[0.78,0.78]],
];
const inPoly = (x: number, y: number, poly: Array<[number, number]>) => {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};
const mapDots = (() => {
  const dots: Array<{ x: number; y: number; c: number }> = [];
  const cols = 96, rows = 48;
  for (let r = 0; r < rows; r++)
    for (let c = 0; c < cols; c++) {
      const u = (c + 0.5) / cols, v = (r + 0.5) / rows;
      const ci = continents.findIndex((poly) => inPoly(u, v, poly));
      if (ci >= 0) dots.push({ x: 60 + u * (W - 120), y: 56 + v * (H - 112), c: ci });
    }
  return dots;
})();
const drawWorldMap: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(222, 92, 15)], [0.6, hsl(248, 90, 19)], [1, hsl(284, 88, 23)]]);
  // graticule
  ctx.strokeStyle = hsl(196, 90, 64, 0.15);
  ctx.lineWidth = 1.3;
  for (let i = 1; i < 12; i++) {
    ctx.beginPath(); ctx.moveTo((i / 12) * W, 40); ctx.lineTo((i / 12) * W, H - 40); ctx.stroke();
  }
  for (let i = 1; i < 6; i++) {
    ctx.beginPath(); ctx.moveTo(40, (i / 6) * H); ctx.lineTo(W - 40, (i / 6) * H); ctx.stroke();
  }
  for (const d of mapDots) {
    const wave = pulse(p, fract(Math.hypot(d.x - CX, d.y - CY) / 1000));
    ctx.beginPath();
    ctx.arc(d.x, d.y, 3.1 + wave * 2.2, 0, TAU);
    ctx.fillStyle = hsl(168 + d.c * 26 + wave * 30, 95, 50 + wave * 24, 0.95);
    ctx.fill();
  }
  // hub cities + arcs
  const hubs: Array<[number, number]> = [
    [0.17, 0.30], [0.25, 0.68], [0.50, 0.26], [0.52, 0.56],
    [0.68, 0.38], [0.80, 0.30], [0.86, 0.78], [0.60, 0.30],
  ].map(([u, v]) => [60 + u * (W - 120), 56 + v * (H - 112)]);
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  const routes: Array<[number, number]> = [[0,2],[0,5],[2,4],[2,3],[4,5],[5,6],[1,3],[7,4],[0,1],[3,6]];
  routes.forEach(([ai, bi], k) => {
    const [ax, ay] = hubs[ai], [bx, by] = hubs[bi];
    const mx = (ax + bx) / 2, my = Math.min(ay, by) - 120 - Math.abs(bx - ax) * 0.14;
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.quadraticCurveTo(mx, my, bx, by);
    ctx.strokeStyle = hsl(46 + k * 26, 97, 68, 0.75);
    ctx.lineWidth = 3;
    ctx.setLineDash([14, 11]);
    ctx.lineDashOffset = -hb(p) * 250;
    ctx.stroke();
    ctx.setLineDash([]);
    const t = fract(hb(p) * 2 + k / routes.length);
    const qx = (1 - t) * (1 - t) * ax + 2 * (1 - t) * t * mx + t * t * bx;
    const qy = (1 - t) * (1 - t) * ay + 2 * (1 - t) * t * my + t * t * by;
    ctx.beginPath(); ctx.arc(qx, qy, 6, 0, TAU);
    ctx.fillStyle = hsl(48, 100, 82);
    ctx.fill();
  });
  hubs.forEach(([x, y], i) => {
    const t = fract(hb(p) + i / hubs.length);
    ctx.beginPath(); ctx.arc(x, y, 8 + t * 34, 0, TAU);
    ctx.strokeStyle = hsl(168, 97, 70, (1 - t) * 0.8);
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.beginPath(); ctx.arc(x, y, 7.5, 0, TAU);
    ctx.fillStyle = hsl(48, 100, 76);
    ctx.fill();
  });
  ctx.restore();
};

/* -------- DataCenter: perspective server aisle, blinking LEDs ------- */
const drawDataCenter: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(228, 92, 14)], [0.6, hsl(252, 90, 18)], [1, hsl(286, 88, 22)]]);
  const vx = CX, vy = CY - 30;
  // floor perspective lines
  ctx.strokeStyle = hsl(188, 94, 62, 0.4);
  ctx.lineWidth = 2.2;
  for (let i = -6; i <= 6; i++) {
    ctx.beginPath();
    ctx.moveTo(vx + i * 26, vy + 120);
    ctx.lineTo(vx + i * 190, H + 20);
    ctx.stroke();
  }
  for (let k = 0; k < 7; k++) {
    const t = fract(k / 7 + hb(p));
    const y = vy + 120 + Math.pow(t, 2.2) * (H - vy);
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y);
    ctx.strokeStyle = hsl(196, 94, 64, t * 0.5);
    ctx.stroke();
  }
  // rack rows left/right receding to vanishing point
  const rack = (side: number, depth: number) => {
    const t = depth; // 0 near, 1 far
    const scale = 1 - t * 0.78;
    const w = 300 * scale, h = 540 * scale;
    const xEdge = side < 0 ? vx - 96 - (1 - t) * 400 : vx + 96 + (1 - t) * 400;
    const x = side < 0 ? xEdge - w : xEdge;
    const y = vy + 150 * scale - h / 2 + (1 - scale) * 60;
    const hue = 222 + depth * 70;
    const g = ctx.createLinearGradient(x, y, x + w, y);
    g.addColorStop(0, hsl(hue, 88, side < 0 ? 34 : 24));
    g.addColorStop(1, hsl(hue + 30, 86, side < 0 ? 22 : 36));
    ctx.fillStyle = g;
    ctx.fillRect(x, y, w, h);
    ctx.strokeStyle = hsl(hue + 70, 95, 70, 0.9);
    ctx.lineWidth = 2.4;
    ctx.strokeRect(x, y, w, h);
    const rows = 9;
    for (let r = 0; r < rows; r++) {
      const ry = y + 14 * scale + r * (h - 28 * scale) / rows;
      ctx.fillStyle = hsl(hue + 20, 84, 18, 0.85);
      ctx.fillRect(x + 10 * scale, ry, w - 20 * scale, (h / rows) * 0.62);
      const leds = 6;
      for (let l = 0; l < leds; l++) {
        const on = pulse(p, fract(depth + r * 0.31 + l * 0.47)) > 0.36;
        ctx.beginPath();
        ctx.arc(x + (22 + l * 30) * scale, ry + (h / rows) * 0.31, Math.max(1.8, 4.6 * scale), 0, TAU);
        ctx.fillStyle = on ? hsl(96 + l * 36, 98, 68) : hsl(206, 70, 36, 0.7);
        ctx.fill();
      }
      // data bar
      const bw = (w - 40 * scale) * (0.3 + pulse(p, fract(r * 0.53 + depth)) * 0.65);
      ctx.fillStyle = hsl(188 + r * 16, 95, 60, 0.8);
      ctx.fillRect(x + 16 * scale, ry + (h / rows) * 0.44, bw, Math.max(2, 5 * scale));
    }
  };
  for (let d = 4; d >= 0; d--) {
    rack(-1, d / 5);
    rack(1, d / 5);
  }
  // ceiling light strips to vanishing point
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (const off of [-330, -150, 150, 330]) {
    ctx.beginPath();
    ctx.moveTo(vx + off * 0.16, vy - 150);
    ctx.lineTo(vx + off * 1.7, -30);
    ctx.strokeStyle = hsl(188, 97, 72, 0.75);
    ctx.lineWidth = 6;
    ctx.stroke();
  }
  const cg = ctx.createRadialGradient(vx, vy, 0, vx, vy, 240);
  cg.addColorStop(0, hsl(196, 100, 84, 0.75));
  cg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = cg;
  ctx.beginPath(); ctx.arc(vx, vy, 240, 0, TAU); ctx.fill();
  ctx.restore();
};

/* -------- Hologram: wireframe globe over projection cone ------------ */
const drawHologram: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(224, 92, 14)], [0.6, hsl(250, 90, 18)], [1, hsl(284, 88, 22)]]);
  const baseY = H - 92;
  const cy = CY - 66;
  const R = SAFE_R * 0.94;
  // projection cone
  const cone = ctx.createLinearGradient(0, cy, 0, baseY);
  cone.addColorStop(0, hsl(188, 97, 66, 0.34));
  cone.addColorStop(1, hsl(188, 97, 66, 0.05));
  ctx.beginPath();
  ctx.moveTo(CX - R * 1.24, cy + R * 0.5);
  ctx.lineTo(CX + R * 1.24, cy + R * 0.5);
  ctx.lineTo(CX + 120, baseY);
  ctx.lineTo(CX - 120, baseY);
  ctx.closePath();
  ctx.fillStyle = cone;
  ctx.fill();
  // emitter base rings
  for (let k = 0; k < 3; k++) {
    ctx.beginPath();
    ctx.ellipse(CX, baseY + k * 13, 190 - k * 42, 30 - k * 6, 0, 0, TAU);
    ctx.strokeStyle = hsl(188 + k * 40, 97, 70, 0.9 - k * 0.2);
    ctx.lineWidth = 4.4;
    ctx.stroke();
  }
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  const rot = TAU * hb(p);
  // latitude rings
  for (let i = -4; i <= 4; i++) {
    const lat = (i / 5) * (Math.PI / 2);
    const rr = Math.cos(lat) * R;
    const y = cy + Math.sin(lat) * R;
    ctx.beginPath();
    ctx.ellipse(CX, y, rr * 1.28, rr * 0.3, 0, 0, TAU);
    ctx.strokeStyle = hsl(188 + (i + 4) * 15, 97, 70, 0.9);
    ctx.lineWidth = 3.6;
    ctx.stroke();
  }
  // longitude rings rotating
  for (let i = 0; i < 8; i++) {
    const a = rot + (i / 8) * Math.PI;
    ctx.beginPath();
    ctx.ellipse(CX, cy, Math.abs(Math.cos(a)) * R * 1.28, R, 0, 0, TAU);
    ctx.strokeStyle = hsl(196 + i * 17, 97, 72, 0.85);
    ctx.lineWidth = 3.4;
    ctx.stroke();
  }
  // dotted surface points rotating
  const rnd = mulberry32(24680);
  for (let i = 0; i < 260; i++) {
    const th = rnd() * TAU, ph = Math.acos(2 * rnd() - 1);
    const x3 = Math.sin(ph) * Math.cos(th + rot);
    const z3 = Math.sin(ph) * Math.sin(th + rot);
    if (z3 < -0.25) continue;
    const x = CX + x3 * R * 1.28;
    const y = cy + Math.cos(ph) * R;
    ctx.beginPath(); ctx.arc(x, y, 2.6 + (z3 + 1) * 1.6, 0, TAU);
    ctx.fillStyle = hsl(182 + rnd() * 130, 98, 72, 0.5 + (z3 + 1) * 0.28);
    ctx.fill();
  }
  // scan plane sweeping vertically (whole cycles)
  const scanY = cy - R + fract(hb(p) * 2) * R * 2;
  const scanHalf = Math.sqrt(Math.max(0, R * R - (scanY - cy) ** 2)) * 1.28;
  ctx.beginPath();
  ctx.moveTo(CX - scanHalf, scanY);
  ctx.lineTo(CX + scanHalf, scanY);
  ctx.strokeStyle = hsl(48, 100, 76, 0.9);
  ctx.lineWidth = 4;
  ctx.stroke();
  // orbiting data chips
  for (let k = 0; k < 5; k++) {
    const a = TAU * fract(hb(p) + k / 5);
    const x = CX + Math.cos(a) * R * 1.62;
    const y = cy + Math.sin(a) * R * 0.52;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(Math.sin(a) * 0.5);
    ctx.strokeStyle = hsl(46 + k * 52, 97, 72, 0.95);
    ctx.lineWidth = 3;
    ctx.strokeRect(-26, -17, 52, 34);
    ctx.fillStyle = hsl(46 + k * 52, 95, 58, 0.4);
    ctx.fillRect(-26, -17, 52, 34);
    ctx.restore();
  }
  ctx.restore();
};

/* -------- EV: electric car silhouette, charging bolt, road ---------- */
const drawEV: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(198, 92, 26)], [0.55, hsl(222, 90, 24)], [1, hsl(262, 88, 26)]]);
  // sun / energy orb
  const sg = ctx.createRadialGradient(1050, 130, 6, 1050, 130, 120);
  sg.addColorStop(0, hsl(52, 100, 90));
  sg.addColorStop(0.4, hsl(42, 100, 64, 0.85));
  sg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = sg;
  ctx.beginPath(); ctx.arc(1050, 130, 120, 0, TAU); ctx.fill();
  // distant skyline + hills
  const rnd = mulberry32(13579);
  ctx.fillStyle = hsl(238, 86, 30, 0.85);
  let bx = -20;
  while (bx < W + 20) {
    const bw = 60 + rnd() * 90, bh = 90 + rnd() * 190;
    ctx.fillRect(bx, 512 - bh, bw, bh);
    bx += bw + 18;
  }
  ctx.beginPath();
  ctx.moveTo(0, 560);
  for (let x = 0; x <= W; x += 40)
    ctx.lineTo(x, 528 + Math.sin((x / W) * TAU * 2 + Math.sin(TAU * p) * 0.3) * 22);
  ctx.lineTo(W, H); ctx.lineTo(0, H);
  ctx.closePath();
  ctx.fillStyle = hsl(152, 86, 28);
  ctx.fill();
  // road
  ctx.fillStyle = hsl(232, 84, 18);
  ctx.fillRect(0, 586, W, H - 586);
  ctx.fillStyle = hsl(188, 96, 66, 0.9);
  ctx.fillRect(0, 586, W, 5);
  for (let k = 0; k < 9; k++) {
    const t = fract(k / 9 - hb(p) * 2);
    const x = t * (W + 260) - 130;
    ctx.fillStyle = hsl(48, 100, 72, 0.95);
    ctx.fillRect(x, 648, 118, 11);
  }
  // speed streaks
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (let k = 0; k < 16; k++) {
    const y = 250 + rnd() * 300;
    const t = fract(rnd() - hb(p) * 2);
    const x = t * (W + 420) - 210;
    const grad = ctx.createLinearGradient(x, y, x + 190, y);
    grad.addColorStop(0, hsl(188, 97, 72, 0));
    grad.addColorStop(1, hsl(188, 97, 76, 0.8));
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, 190, 5);
  }
  ctx.restore();
  // car body (sleek EV silhouette), gentle bob
  const bob = Math.sin(TAU * p * 2) * 5;
  const cy = 520 + bob;
  const body = ctx.createLinearGradient(240, cy - 190, 1040, cy + 60);
  body.addColorStop(0, hsl(188, 96, 62));
  body.addColorStop(0.5, hsl(222, 94, 52));
  body.addColorStop(1, hsl(292, 92, 54));
  ctx.beginPath();
  ctx.moveTo(238, cy + 34);
  ctx.bezierCurveTo(250, cy - 34, 330, cy - 58, 452, cy - 72);
  ctx.bezierCurveTo(520, cy - 156, 620, cy - 196, 742, cy - 192);
  ctx.bezierCurveTo(872, cy - 188, 952, cy - 120, 1012, cy - 64);
  ctx.bezierCurveTo(1064, cy - 40, 1078, cy + 6, 1062, cy + 40);
  ctx.lineTo(982, cy + 52);
  ctx.arc(892, cy + 52, 90, 0, Math.PI, true);
  ctx.lineTo(500, cy + 52);
  ctx.arc(410, cy + 52, 90, 0, Math.PI, true);
  ctx.lineTo(262, cy + 48);
  ctx.closePath();
  ctx.fillStyle = body;
  ctx.fill();
  ctx.strokeStyle = hsl(188, 98, 84, 0.9);
  ctx.lineWidth = 4;
  ctx.stroke();
  // glass canopy
  const glass = ctx.createLinearGradient(500, cy - 190, 900, cy - 70);
  glass.addColorStop(0, hsl(196, 98, 84, 0.95));
  glass.addColorStop(1, hsl(252, 94, 58, 0.9));
  ctx.beginPath();
  ctx.moveTo(512, cy - 78);
  ctx.bezierCurveTo(566, cy - 148, 644, cy - 178, 736, cy - 174);
  ctx.bezierCurveTo(832, cy - 170, 902, cy - 124, 946, cy - 78);
  ctx.closePath();
  ctx.fillStyle = glass;
  ctx.fill();
  ctx.beginPath();
  ctx.moveTo(728, cy - 176);
  ctx.lineTo(720, cy - 78);
  ctx.strokeStyle = hsl(232, 90, 34, 0.8);
  ctx.lineWidth = 9;
  ctx.stroke();
  // light strip + door line
  ctx.beginPath();
  ctx.moveTo(268, cy + 2);
  ctx.bezierCurveTo(560, cy - 34, 880, cy - 30, 1046, cy + 8);
  ctx.strokeStyle = hsl(48, 100, 78, 0.95);
  ctx.lineWidth = 7;
  ctx.lineCap = "round";
  ctx.stroke();
  // wheels rotating
  const wheel = (x: number) => {
    const y = cy + 58;
    ctx.beginPath(); ctx.arc(x, y, 72, 0, TAU);
    ctx.fillStyle = hsl(232, 84, 14); ctx.fill();
    ctx.strokeStyle = hsl(188, 96, 72);
    ctx.lineWidth = 6; ctx.stroke();
    ctx.beginPath(); ctx.arc(x, y, 46, 0, TAU);
    ctx.fillStyle = hsl(222, 88, 34); ctx.fill();
    for (let s = 0; s < 5; s++) {
      const a = (s / 5) * TAU - TAU * hb(p) * 3;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + Math.cos(a) * 44, y + Math.sin(a) * 44);
      ctx.strokeStyle = hsl(48, 100, 74);
      ctx.lineWidth = 11;
      ctx.lineCap = "round";
      ctx.stroke();
    }
    ctx.beginPath(); ctx.arc(x, y, 13, 0, TAU);
    ctx.fillStyle = hsl(188, 98, 80); ctx.fill();
  };
  wheel(410);
  wheel(892);
  // charging bolt badge + battery arc
  const boltX = 648, boltY = cy - 34;
  const pulseS = 1 + pulse(p) * 0.16;
  ctx.save();
  ctx.translate(boltX, boltY);
  ctx.scale(pulseS, pulseS);
  ctx.beginPath();
  ctx.moveTo(14, -52); ctx.lineTo(-30, 14); ctx.lineTo(-4, 14);
  ctx.lineTo(-16, 54); ctx.lineTo(34, -16); ctx.lineTo(6, -16);
  ctx.closePath();
  ctx.fillStyle = hsl(48, 100, 68);
  ctx.fill();
  ctx.strokeStyle = "#fff";
  ctx.lineWidth = 3.4;
  ctx.stroke();
  ctx.restore();
  ctx.beginPath();
  ctx.arc(boltX, boltY, 84, -Math.PI / 2, -Math.PI / 2 + TAU * fract(hb(p)));
  ctx.strokeStyle = hsl(152, 97, 64, 0.95);
  ctx.lineWidth = 9;
  ctx.lineCap = "round";
  ctx.stroke();
  void SAFE_R;
};

export const drawsH = { Neural: drawNeural, WorldMap: drawWorldMap, DataCenter: drawDataCenter, Hologram: drawHologram, EV: drawEV };
