import {
  TAU, W, H, CX, CY, SAFE_R, hb, pulse, fract, mulberry32, hsl, bgGrad, glows,
  pixelField, hslRgb, comp, DrawFn,
} from "./shared";

/* -------- Caustics: iterative-warp light web on deep saturated teal -- */
const drawCaustics: DrawFn = (ctx, p) => {
  const t = TAU * hb(p);
  pixelField(ctx, 480, 270, (u, v) => {
    const x = u * 9.5, y = v * 5.35;
    // domain-warped interference ridges = caustic web
    const wx = x + 0.85 * Math.sin(y * 1.9 + t) + 0.5 * Math.sin(y * 4.1 - t);
    const wy = y + 0.85 * Math.cos(x * 1.7 - t) + 0.5 * Math.cos(x * 3.7 + t);
    const f1 = Math.sin(wx * 3.1 + t) + Math.sin(wy * 3.4 - t) + Math.sin((wx + wy) * 2.2 + t * 0.5);
    const f2 = Math.sin(wx * 6.3 - t * 2) + Math.sin(wy * 5.7 + t * 2);
    const web = Math.exp(-Math.abs(f1) * 1.55) + 0.55 * Math.exp(-Math.abs(f2) * 2.4);
    const w01 = Math.min(1, web);
    const hue = 202 - w01 * 34 + Math.sin(u * 7 + t) * 12; // deep teal -> cyan/white web
    const lit = 13 + Math.pow(w01, 1.6) * 64;
    return hslRgb(hue, 97, Math.min(80, lit));
  });
  glows(ctx, p, [hsl(174, 96, 52, 0.2), hsl(222, 94, 54, 0.22)]);
};

/* -------- Harmonograph (black, overlay-ready) ----------------------- */
const drawHarmonograph: DrawFn = (ctx, p) => {
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, W, H);
  const phi = TAU * hb(p);
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  ctx.lineCap = "round";
  const layers = [
    { a: 3, b: 2, c: 2, d: 3, hue: 188, amp: 0.98, lw: 4.4 },
    { a: 2, b: 3, c: 3, d: 2, hue: 318, amp: 0.84, lw: 3.8 },
    { a: 5, b: 4, c: 4, d: 5, hue: 46, amp: 0.66, lw: 3.2 },
  ];
  for (const L of layers) {
   for (const pass of [0, 1]) {
    const N = 900;
    let prev: [number, number] | null = null;
    for (let i = 0; i <= N; i++) {
      const t = (i / N) * TAU * 2;
      const env = 0.72 + 0.28 * Math.cos(t / 2 + phi); // breathing envelope, loops
      const x = CX + SAFE_R * L.amp * env *
        (Math.sin(L.a * t + phi) * 0.62 + Math.sin(L.b * t - phi * 0.5) * 0.38) * 1.55;
      const y = CY + SAFE_R * L.amp * env *
        (Math.sin(L.c * t + phi * 0.75) * 0.62 + Math.cos(L.d * t + phi * 0.5) * 0.38);
      if (prev) {
        ctx.beginPath();
        ctx.moveTo(prev[0], prev[1]);
        ctx.lineTo(x, y);
        ctx.strokeStyle = hsl(L.hue + (i / N) * 70, 98, 64, pass ? 0.95 : 0.16);
        ctx.lineWidth = pass ? L.lw : L.lw * 3.2;
        ctx.stroke();
      }
      prev = [x, y];
    }
    // pen head travelling the curve (2 whole laps per loop)
    const t = fract(hb(p) * 2) * TAU * 2;
    const env = 0.72 + 0.28 * Math.cos(t / 2 + phi);
    const x = CX + SAFE_R * L.amp * env *
      (Math.sin(L.a * t + phi) * 0.62 + Math.sin(L.b * t - phi * 0.5) * 0.38) * 1.55;
    const y = CY + SAFE_R * L.amp * env *
      (Math.sin(L.c * t + phi * 0.75) * 0.62 + Math.cos(L.d * t + phi * 0.5) * 0.38);
    const g = ctx.createRadialGradient(x, y, 0, x, y, 30);
    g.addColorStop(0, hsl(L.hue, 100, 88));
    g.addColorStop(1, "rgba(0,0,0,0)");
    if (pass) {
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(x, y, 30, 0, TAU); ctx.fill();
    }
   }
  }
  ctx.restore();
};

/* -------- Attractor (black): Clifford strange attractor ------------- */
const drawAttractor: DrawFn = (ctx, p) => {
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, W, H);
  const s = Math.sin(TAU * hb(p)), c = Math.cos(TAU * hb(p));
  const a = -1.4 + 0.16 * s, b = 1.6 + 0.14 * c, cc = 1.0 + 0.14 * c, d = 0.7 + 0.16 * s;
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  let x = 0.1, y = 0.1;
  const N = 48000;
  const buckets: Array<Array<[number, number]>> = Array.from({ length: 24 }, () => []);
  for (let i = 0; i < N; i++) {
    const nx = Math.sin(a * y) + cc * Math.cos(a * x);
    const ny = Math.sin(b * x) + d * Math.cos(b * y);
    x = nx; y = ny;
    if (i < 60) continue;
    const sx = CX + x * (SAFE_R / 2.15) * 1.32;
    const sy = CY + y * (SAFE_R / 2.15);
    const hue = 262 + ((x + y) / 4) * 130;
    const bi = Math.min(23, Math.max(0, Math.floor(((hue % 360) + 360) % 360 / 15)));
    buckets[bi].push([sx, sy]);
  }
  buckets.forEach((pts, bi) => {
    if (!pts.length) return;
    ctx.fillStyle = hsl(bi * 15 + 7, 98, 64, 0.5);
    for (const [sx, sy] of pts) ctx.fillRect(sx, sy, 3.1, 3.1);
  });
  ctx.restore();
};

/* -------- Phyllotaxis: golden-angle seed head ----------------------- */
const drawPhyllotaxis: DrawFn = (ctx, p) => {
  bgGrad(ctx, [[0, hsl(318, 86, 19)], [0.55, hsl(282, 88, 22)], [1, hsl(238, 90, 24)]]);
  glows(ctx, p, [hsl(24, 96, 54, 0.3), hsl(196, 94, 52, 0.26)]);
  const rot = TAU * hb(p); // one whole turn per loop
  const N = 1100;
  const golden = Math.PI * (3 - Math.sqrt(5));
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (let i = N - 1; i >= 0; i--) {
    const r = SAFE_R * Math.sqrt(i / N) * 1.28; // wide ellipse head, centre safe in Y
    const th = i * golden + rot;
    const x = CX + Math.cos(th) * r;
    const y = CY + Math.sin(th) * r * 0.78;
    const wave = pulse(p, (i / N) * 0.9); // radial heartbeat wave
    const size = 2.2 + (i / N) * 6.4 * (0.72 + wave * 0.55);
    const hue = 46 + (i / N) * 205 + wave * 24; // gold heart -> teal/violet rim
    ctx.beginPath();
    ctx.arc(x, y, size, 0, TAU);
    ctx.fillStyle = hsl(hue, 96, 42 + wave * 26, 0.92);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(x - size * 0.3, y - size * 0.3, size * 0.34, 0, TAU);
    ctx.fillStyle = hsl(hue, 100, 80, 0.8);
    ctx.fill();
  }
  ctx.restore();
};

/* -------- Boids (black): true flock sim, loop-corrected ------------- */
const BOID_N = 195, BOID_STEPS = 600;
const makeBoidTrack = () => {
  const rnd = mulberry32(7703);
  const pos = Array.from({ length: BOID_N }, () => ({
    x: rnd() * W, y: rnd() * H,
    vx: (rnd() - 0.5) * 4, vy: (rnd() - 0.5) * 4,
  }));
  const frames: Float32Array[] = [];
  const wrapD = (d: number, m: number) => ((d + m / 2) % m + m) % m - m / 2;
  for (let step = 0; step <= BOID_STEPS; step++) {
    const snap = new Float32Array(BOID_N * 2);
    pos.forEach((b, i) => { snap[i * 2] = b.x; snap[i * 2 + 1] = b.y; });
    frames.push(snap);
    // attractor point circling the centre keeps the flock composed
    const ax = CX + Math.cos((step / BOID_STEPS) * TAU) * 215;
    const ay = CY + Math.sin((step / BOID_STEPS) * TAU) * 108;
    for (let i = 0; i < BOID_N; i++) {
      const b = pos[i];
      let cx = 0, cy = 0, sx = 0, sy = 0, vx = 0, vy = 0, cnt = 0;
      for (let j = 0; j < BOID_N; j++) {
        if (j === i) continue;
        const o = pos[j];
        const dx = wrapD(o.x - b.x, W), dy = wrapD(o.y - b.y, H);
        const d2 = dx * dx + dy * dy;
        if (d2 < 110 * 110) {
          cx += dx; cy += dy; vx += o.vx; vy += o.vy; cnt++;
          if (d2 < 34 * 34 && d2 > 0.01) { sx -= dx / d2; sy -= dy / d2; }
        }
      }
      if (cnt) {
        b.vx += (cx / cnt) * 0.0016 + (vx / cnt - b.vx) * 0.045 + sx * 26;
        b.vy += (cy / cnt) * 0.0016 + (vy / cnt - b.vy) * 0.045 + sy * 26;
      }
      b.vx += wrapD(ax - b.x, W) * 0.00125;
      b.vy += wrapD(ay - b.y, H) * 0.00125;
      const sp = Math.hypot(b.vx, b.vy) || 1;
      const target = 3.4;
      b.vx = (b.vx / sp) * (sp + (target - sp) * 0.08);
      b.vy = (b.vy / sp) * (sp + (target - sp) * 0.08);
      b.x = ((b.x + b.vx) % W + W) % W;
      b.y = ((b.y + b.vy) % H + H) % H;
    }
  }
  // loop correction: drift each boid back to its start over the loop
  const first = frames[0], last = frames[BOID_STEPS];
  const corr = new Float32Array(BOID_N * 2);
  for (let i = 0; i < BOID_N; i++) {
    corr[i * 2] = wrapD(first[i * 2] - last[i * 2], W);
    corr[i * 2 + 1] = wrapD(first[i * 2 + 1] - last[i * 2 + 1], H);
  }
  return { frames, corr };
};
let boidTrackCache: ReturnType<typeof makeBoidTrack> | null = null;
const getBoidTrack = () => (boidTrackCache ??= makeBoidTrack());

const drawBoids: DrawFn = (ctx, p) => {
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, W, H);
  const f = Math.min(BOID_STEPS - 1, Math.floor(p * BOID_STEPS));
  const boidTrack = getBoidTrack();
  const cur = boidTrack.frames[f], nxt = boidTrack.frames[f + 1];
  const wrapD = (d: number, m: number) => ((d + m / 2) % m + m) % m - m / 2;
  ctx.save();
  ctx.globalCompositeOperation = "screen";
  for (let i = 0; i < BOID_N; i++) {
    const x = cur[i * 2] + boidTrack.corr[i * 2] * p;
    const y = cur[i * 2 + 1] + boidTrack.corr[i * 2 + 1] * p;
    const vx = wrapD(nxt[i * 2] - cur[i * 2], W) + boidTrack.corr[i * 2] / BOID_STEPS;
    const vy = wrapD(nxt[i * 2 + 1] - cur[i * 2 + 1], H) + boidTrack.corr[i * 2 + 1] / BOID_STEPS;
    const ang = Math.atan2(vy, vx);
    const hue = 186 + (i / BOID_N) * 150 + pulse(p, i / BOID_N) * 26;
    // trail
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x - Math.cos(ang) * 44, y - Math.sin(ang) * 44);
    ctx.strokeStyle = hsl(hue, 98, 62, 0.55);
    ctx.lineWidth = 3.2;
    ctx.stroke();
    // dart body, heading from velocity
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(ang);
    ctx.beginPath();
    ctx.moveTo(15, 0); ctx.lineTo(-11, 7.4); ctx.lineTo(-6, 0); ctx.lineTo(-11, -7.4);
    ctx.closePath();
    ctx.fillStyle = hsl(hue, 98, 66, 0.96);
    ctx.fill();
    ctx.restore();
  }
  ctx.restore();
};

export const Caustics = comp(drawCaustics);
export const Harmonograph = comp(drawHarmonograph);
export const Attractor = comp(drawAttractor);
export const Phyllotaxis = comp(drawPhyllotaxis);
export const Boids = comp(drawBoids);

export const drawsB = { Caustics: drawCaustics, Harmonograph: drawHarmonograph, Attractor: drawAttractor, Phyllotaxis: drawPhyllotaxis, Boids: drawBoids };
