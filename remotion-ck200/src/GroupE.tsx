import {
  TAU, W, H, CX, CY, SAFE_R, hb, pulse, fract, mulberry32, hsl, bgGrad, glows,
  DrawFn,
} from "./shared";

/* -------- AINetwork: rotating node sphere mesh with signal pulses --- */
const aiNodes = (() => {
  const rnd = mulberry32(5150);
  return Array.from({ length: 90 }, () => {
    const th = rnd() * TAU, ph = Math.acos(2 * rnd() - 1);
    return { th, ph, hue: rnd() };
  });
})();
const drawAINetwork: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(228, 92, 15)], [0.6, hsl(252, 90, 19)], [1, hsl(284, 88, 23)]]);
  glows(ctx, p, [hsl(188, 96, 54, 0.3), hsl(322, 94, 56, 0.26)]);
  const rot = TAU * hb(p);
  const R = SAFE_R * 1.12;
  const pts = aiNodes.map((n) => {
    const x3 = Math.sin(n.ph) * Math.cos(n.th + rot);
    const y3 = Math.cos(n.ph);
    const z3 = Math.sin(n.ph) * Math.sin(n.th + rot);
    const persp = 1 / (1.55 - z3 * 0.55);
    return { x: CX + x3 * R * 1.62 * persp, y: CY + y3 * R * persp, z: z3, hue: n.hue };
  });
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (let i = 0; i < pts.length; i++)
    for (let j = i + 1; j < pts.length; j++) {
      const a = pts[i], b = pts[j];
      const d = Math.hypot(a.x - b.x, a.y - b.y);
      if (d < 175) {
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
        ctx.strokeStyle = hsl(196 + a.hue * 120, 97, 66, (1 - d / 175) * 0.72);
        ctx.lineWidth = 2.3;
        ctx.stroke();
      }
    }
  // signal pulses travelling links
  for (let k = 0; k < 26; k++) {
    const a = pts[(k * 7) % pts.length], b = pts[(k * 7 + 13) % pts.length];
    const t = fract(hb(p) * 2 + k / 26);
    const x = a.x + (b.x - a.x) * t, y = a.y + (b.y - a.y) * t;
    ctx.beginPath(); ctx.arc(x, y, 4.2, 0, TAU);
    ctx.fillStyle = hsl(46, 100, 76, 0.95); ctx.fill();
  }
  for (const pt of pts) {
    const s = 4.2 + (pt.z + 1) * 4.4;
    ctx.beginPath(); ctx.arc(pt.x, pt.y, s, 0, TAU);
    ctx.fillStyle = hsl(188 + pt.hue * 140, 98, 62 + pt.z * 12, 0.95);
    ctx.fill();
  }
  ctx.restore();
};

/* -------- GlassGel: translucent depth-shaded gel blobs -------------- */
const gelBlobs = (() => {
  const rnd = mulberry32(2718);
  return Array.from({ length: 16 }, (_, i) => ({
    x: 120 + rnd() * (W - 240), y: 90 + rnd() * (H - 180),
    r: 70 + rnd() * 130, ph: rnd(), hue: 168 + (i / 16) * 190,
    amp: 24 + rnd() * 42,
  })).sort((a, b) => b.r - a.r);
})();
const drawGlassGel: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(196, 92, 17)], [0.55, hsl(232, 90, 20)], [1, hsl(272, 88, 24)]]);
  glows(ctx, p, [hsl(322, 94, 56, 0.3), hsl(46, 96, 54, 0.24)]);
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (const b of gelBlobs) {
    const x = b.x + Math.cos(TAU * (hb(p) + b.ph)) * b.amp;
    const y = b.y + Math.sin(TAU * (hb(p) + b.ph * 1.37)) * b.amp * 0.72;
    const wob = 1 + 0.09 * Math.sin(TAU * p * 2 + b.ph * TAU);
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(wob, 2 - wob > 0 ? 1 / wob : 1);
    const g = ctx.createRadialGradient(-b.r * 0.38, -b.r * 0.42, b.r * 0.06, 0, 0, b.r);
    g.addColorStop(0, hsl(b.hue, 100, 88, 0.92));
    g.addColorStop(0.32, hsl(b.hue, 96, 62, 0.55));
    g.addColorStop(0.78, hsl(b.hue + 60, 94, 44, 0.42));
    g.addColorStop(1, hsl(b.hue + 110, 96, 58, 0.66));
    ctx.beginPath(); ctx.arc(0, 0, b.r, 0, TAU);
    ctx.fillStyle = g; ctx.fill();
    ctx.strokeStyle = hsl(b.hue + 30, 98, 82, 0.75);
    ctx.lineWidth = 2.4; ctx.stroke();
    // inner caustic crescent + specular dot (depth shading)
    ctx.beginPath();
    ctx.arc(b.r * 0.18, b.r * 0.3, b.r * 0.58, Math.PI * 0.15, Math.PI * 0.85);
    ctx.strokeStyle = hsl(b.hue + 80, 100, 80, 0.55);
    ctx.lineWidth = b.r * 0.09;
    ctx.stroke();
    ctx.beginPath(); ctx.arc(-b.r * 0.42, -b.r * 0.48, b.r * 0.13, 0, TAU);
    ctx.fillStyle = "rgba(255,255,255,0.92)"; ctx.fill();
    ctx.restore();
  }
  ctx.restore();
};

/* -------- FiberOptic: glowing strands with travelling light --------- */
const fibers = (() => {
  const rnd = mulberry32(8080);
  return Array.from({ length: 46 }, (_, i) => ({
    y0: (i / 45) * H, amp: 40 + rnd() * 130, ph: rnd(),
    hue: 176 + rnd() * 170, lw: 1.6 + rnd() * 2.6,
  }));
})();
const drawFiber: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(222, 94, 13)], [0.6, hsl(248, 92, 17)], [1, hsl(282, 90, 21)]]);
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  ctx.lineCap = "round";
  for (const f of fibers) {
    const ptAt = (t: number): [number, number] => {
      const x = -60 + t * (W + 120);
      const y = f.y0 + Math.sin(t * TAU * 1.5 + f.ph * TAU + TAU * hb(p)) * f.amp * Math.sin(t * Math.PI);
      return [x, y];
    };
    ctx.beginPath();
    for (let i = 0; i <= 90; i++) {
      const [x, y] = ptAt(i / 90);
      i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    }
    ctx.strokeStyle = hsl(f.hue, 96, 56, 0.5);
    ctx.lineWidth = f.lw;
    ctx.stroke();
    for (let k = 0; k < 2; k++) {
      const t = fract(hb(p) * 2 + f.ph + k * 0.5);
      const [x, y] = ptAt(t);
      const g = ctx.createRadialGradient(x, y, 0, x, y, 22);
      g.addColorStop(0, hsl(f.hue, 100, 90));
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(x, y, 22, 0, TAU); ctx.fill();
      ctx.beginPath(); ctx.arc(x, y, 3.6, 0, TAU);
      ctx.fillStyle = "#fff"; ctx.fill();
    }
  }
  ctx.restore();
};

/* -------- Orb: depth-shaded glass sphere with orbiting rings -------- */
const drawOrb: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(238, 92, 16)], [0.6, hsl(268, 90, 20)], [1, hsl(308, 88, 24)]]);
  glows(ctx, p, [hsl(188, 96, 54, 0.3), hsl(46, 96, 54, 0.26)]);
  const bob = Math.sin(TAU * hb(p)) * 22;
  const cy = CY + bob;
  const R = SAFE_R * 0.82;
  // floor caustic glow
  const fg = ctx.createRadialGradient(CX, CY + R + 64, 0, CX, CY + R + 64, 380);
  fg.addColorStop(0, hsl(188, 96, 60, 0.55));
  fg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = fg;
  ctx.save();
  ctx.translate(CX, CY + R + 64); ctx.scale(1, 0.24); ctx.translate(-CX, -(CY + R + 64));
  ctx.beginPath(); ctx.arc(CX, CY + R + 64, 380, 0, TAU); ctx.fill();
  ctx.restore();
  // back half of orbit rings
  const ring = (tilt: number, hue: number, front: boolean) => {
    ctx.beginPath();
    const N = 140;
    for (let i = 0; i <= N; i++) {
      const t = (i / N) * TAU;
      const x = CX + Math.cos(t) * R * 1.72;
      const y = cy + Math.sin(t) * R * 0.42 + Math.cos(t) * tilt;
      const isFront = Math.sin(t) > 0;
      if (isFront !== front) { ctx.moveTo(x, y); continue; }
      ctx.lineTo(x, y);
    }
    ctx.strokeStyle = hsl(hue, 97, 68, front ? 0.95 : 0.45);
    ctx.lineWidth = front ? 5 : 3.4;
    ctx.stroke();
  };
  ring(46, 188, false);
  ring(-58, 322, false);
  // sphere body: layered radial depth shading
  const g = ctx.createRadialGradient(CX - R * 0.42, cy - R * 0.46, R * 0.08, CX, cy, R * 1.12);
  g.addColorStop(0, hsl(186, 100, 92));
  g.addColorStop(0.3, hsl(198, 96, 64));
  g.addColorStop(0.68, hsl(252, 92, 44));
  g.addColorStop(0.92, hsl(312, 92, 40));
  g.addColorStop(1, hsl(322, 96, 62, 0.9));
  ctx.beginPath(); ctx.arc(CX, cy, R, 0, TAU);
  ctx.fillStyle = g; ctx.fill();
  // swirling inner currents clipped to sphere
  ctx.save();
  ctx.beginPath(); ctx.arc(CX, cy, R, 0, TAU); ctx.clip();
  ctx.globalCompositeOperation = "screen";
  for (let k = 0; k < 7; k++) {
    ctx.beginPath();
    for (let i = 0; i <= 90; i++) {
      const t = i / 90;
      const x = CX - R + t * R * 2;
      const y = cy + (k - 3) * R * 0.24 +
        Math.sin(t * TAU * 2 + TAU * hb(p) * (k % 2 ? -1 : 1) + k) * R * 0.13;
      i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    }
    ctx.strokeStyle = hsl(176 + k * 26, 98, 70, 0.5);
    ctx.lineWidth = 7;
    ctx.stroke();
  }
  ctx.restore();
  // specular highlight + rim
  const sg = ctx.createRadialGradient(CX - R * 0.44, cy - R * 0.5, 0, CX - R * 0.44, cy - R * 0.5, R * 0.42);
  sg.addColorStop(0, "rgba(255,255,255,0.95)");
  sg.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = sg;
  ctx.beginPath(); ctx.arc(CX - R * 0.44, cy - R * 0.5, R * 0.42, 0, TAU); ctx.fill();
  ctx.beginPath(); ctx.arc(CX, cy, R, 0, TAU);
  ctx.strokeStyle = hsl(188, 98, 82, 0.85); ctx.lineWidth = 3; ctx.stroke();
  ring(46, 188, true);
  ring(-58, 322, true);
  // orbiting moons on rings
  for (const [tilt, hue, laps, ph] of [[46, 188, 2, 0], [-58, 322, 3, 0.4]] as const) {
    const t = TAU * fract(hb(p) * laps + ph);
    const x = CX + Math.cos(t) * R * 1.72;
    const y = cy + Math.sin(t) * R * 0.42 + Math.cos(t) * tilt;
    ctx.beginPath(); ctx.arc(x, y, 11, 0, TAU);
    ctx.fillStyle = hsl(hue, 100, 78); ctx.fill();
    ctx.beginPath(); ctx.arc(x - 3.4, y - 3.4, 3.6, 0, TAU);
    ctx.fillStyle = "#fff"; ctx.fill();
  }
};

/* -------- Tunnel: perspective rings rushing toward viewer ----------- */
const drawTunnel: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(252, 92, 12)], [1, hsl(222, 94, 18)]]);
  const cx = CX + Math.cos(TAU * hb(p)) * 60;
  const cy = CY + Math.sin(TAU * hb(p)) * 34;
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  const N = 26;
  for (let i = N - 1; i >= 0; i--) {
    const t = fract(i / N + hb(p) * 2); // rings flow outward, 2 cycles/loop
    const r = Math.pow(t, 2.1) * 880 + 6;
    const hue = 186 + t * 170 + i * 4;
    ctx.beginPath();
    const sides = 8;
    const rot = TAU * hb(p) * 0.5 + t * 0.6;
    for (let s = 0; s <= sides; s++) {
      const a = (s / sides) * TAU + rot;
      const x = cx + Math.cos(a) * r * 1.45;
      const y = cy + Math.sin(a) * r * 0.82;
      s ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    }
    ctx.closePath();
    ctx.strokeStyle = hsl(hue, 97, 42 + t * 34, 0.24 + t * 0.76);
    ctx.lineWidth = 2 + t * 9;
    ctx.stroke();
  }
  // radial speed streaks
  const rnd = mulberry32(999);
  for (let i = 0; i < 70; i++) {
    const a = rnd() * TAU;
    const t = fract(rnd() + hb(p) * 2);
    const r0 = Math.pow(t, 2) * 760 + 30;
    const r1 = r0 + 26 + t * 130;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * r0 * 1.45, cy + Math.sin(a) * r0 * 0.82);
    ctx.lineTo(cx + Math.cos(a) * r1 * 1.45, cy + Math.sin(a) * r1 * 0.82);
    ctx.strokeStyle = hsl(196 + rnd() * 150, 97, 70, t * 0.8);
    ctx.lineWidth = 2.6;
    ctx.stroke();
  }
  ctx.restore();
  const cg = ctx.createRadialGradient(cx, cy, 0, cx, cy, 190);
  cg.addColorStop(0, hsl(188, 100, 84, 0.9));
  cg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = cg;
  ctx.beginPath(); ctx.arc(cx, cy, 190, 0, TAU); ctx.fill();
  void pulse;
};

export const drawsE = { AINetwork: drawAINetwork, GlassGel: drawGlassGel, FiberOptic: drawFiber, Orb: drawOrb, Tunnel: drawTunnel };
