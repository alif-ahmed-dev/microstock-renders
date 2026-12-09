/**
 * Feelona showcase video — frame-capture renderer (self-contained).
 *
 * Runs in a fresh checkout with only this folder's files + `npm i playwright`
 * (plus `npx playwright install chromium` on a fresh machine). No absolute
 * paths, no VM-only dependencies: assets are referenced relatively from this
 * folder and durations come from timing-v2.2.json next to this script, with
 * the v2.1 fallback lengths when that file is absent.
 *
 * Usage:
 *   node render.mjs
 *       Full render: every scene, 30 fps, into ./frames/scene-0N/f-####.png
 *   node render.mjs --test
 *       Test pass: 3 frames per scene (start / mid / end) into ./frames-test/
 *       plus a determinism check (seek(mid) twice must give identical bytes).
 *   node render.mjs --scene N --start F --end F [--fps 30] [--out dir]
 *       Sharded capture: ONLY frames F..F (inclusive) of scene N, at the
 *       given fps, into `dir` as f-####.png. Frame F is time t = F/fps
 *       seconds, rendered via window.seek(t) alone — no wall-clock
 *       dependence, so shards are fully independent and reproducible.
 *
 * Every frame is deterministic from its frame number alone: seek(t) pins
 * all CSS animations via the Web Animations API and computes every JS-driven
 * value (typing, counters) directly from t.
 */
import { chromium } from 'playwright';
import path from 'path';
import fs from 'fs';
import { fileURLToPath } from 'url';

const dir = path.dirname(fileURLToPath(import.meta.url));

/* v2.1 fallback scene lengths (seconds), used when timing-v2.2.json is absent. */
const FALLBACK = { 1: 4.99, 2: 6.81, 3: 5.68, 4: 6.86, 5: 8.27, 6: 5.71 };

function loadDurations() {
  const p = path.join(dir, 'timing-v2.2.json');
  if (!fs.existsSync(p)) {
    console.log('timing-v2.2.json not found — using v2.1 fallback durations:', JSON.stringify(FALLBACK));
    return { ...FALLBACK };
  }
  try {
    const j = JSON.parse(fs.readFileSync(p, 'utf8'));
    const out = { ...FALLBACK };
    const apply = (k, v) => {
      /* Scene entries may be objects ({n, len, ...}) — take the number and length from them. */
      if (v && typeof v === 'object') { k = v.n ?? k; v = v.len ?? v.duration ?? v.dur; }
      const n = parseInt(String(k).replace(/[^0-9]/g, ''), 10);
      const d = parseFloat(v);
      if (n >= 1 && n <= 6 && d > 0) out[n] = d;
    };
    if (Array.isArray(j)) j.forEach((v, i) => apply(i + 1, v));
    else if (Array.isArray(j.scenes)) j.scenes.forEach((v, i) => apply(i + 1, v));
    else if (j.durations && typeof j.durations === 'object') Object.entries(j.durations).forEach(([k, v]) => apply(k, v));
    else if (j.scenes && typeof j.scenes === 'object') Object.entries(j.scenes).forEach(([k, v]) => apply(k, v));
    else Object.entries(j).forEach(([k, v]) => apply(k, v));
    console.log('timing-v2.2.json loaded — durations:', JSON.stringify(out));
    return out;
  } catch (e) {
    console.warn('timing-v2.2.json unreadable, using v2.1 fallback:', e.message);
    return { ...FALLBACK };
  }
}

function parseArgs(argv) {
  const o = { scene: null, start: null, end: null, fps: 30, out: null, test: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--scene') o.scene = parseInt(argv[++i], 10);
    else if (a === '--start') o.start = parseInt(argv[++i], 10);
    else if (a === '--end') o.end = parseInt(argv[++i], 10);
    else if (a === '--fps') o.fps = parseFloat(argv[++i]);
    else if (a === '--out') o.out = argv[++i];
    else if (a === '--test') o.test = true;
    else if (a.startsWith('--scene=')) o.scene = parseInt(a.slice(8), 10);
    else if (a.startsWith('--start=')) o.start = parseInt(a.slice(8), 10);
    else if (a.startsWith('--end=')) o.end = parseInt(a.slice(6), 10);
    else if (a.startsWith('--fps=')) o.fps = parseFloat(a.slice(6), 10);
    else if (a.startsWith('--out=')) o.out = a.slice(6);
    else throw new Error('unknown argument: ' + a);
  }
  return o;
}

const pad4 = (n) => String(n).padStart(4, '0');

async function shootFrame(page, t, file) {
  await page.evaluate((tt) => window.seek(tt), t);
  /* Let the browser present the new animation state before capturing:
     seek() pins WAAPI currentTimes on the main thread, but the compositor
     needs a frame to apply them. Without this wait, a screenshot can
     occasionally catch an element one frame stale (seen as a few-pixel
     text-raster difference on scene 5's DELIVERED pill). Two rAFs flush it. */
  await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
  await page.screenshot({ path: file });
}

/* Pixel-compare two PNG buffers in the page (canvas decode). Returns the
   worst per-channel delta and how many channel samples exceed 2 levels.
   Byte-equality is too strict a bar: headless Chromium's compositor can
   rasterise a 1px anti-aliased edge ±1 level on a handful of pixels
   (verified: ≤22 of 2,073,600 px, invisible in video) even when every
   computed value seek() produces is bit-identical. A frame counts as
   deterministic when maxDelta <= 2 and nothing exceeds it. */
async function pixelDiff(page, bufA, bufB) {
  return await page.evaluate(async ({ a64, b64 }) => {
    const load = (s) => new Promise((res, rej) => {
      const im = new Image();
      im.onload = () => res(im);
      im.onerror = rej;
      im.src = 'data:image/png;base64,' + s;
    });
    const [ia, ib] = await Promise.all([load(a64), load(b64)]);
    const c = document.createElement('canvas');
    c.width = ia.width; c.height = ia.height;
    const ctx = c.getContext('2d');
    ctx.drawImage(ia, 0, 0);
    const da = ctx.getImageData(0, 0, c.width, c.height).data;
    ctx.clearRect(0, 0, c.width, c.height);
    ctx.drawImage(ib, 0, 0);
    const db = ctx.getImageData(0, 0, c.width, c.height).data;
    let maxDelta = 0, over = 0;
    for (let i = 0; i < da.length; i += 4) {
      for (let k = 0; k < 3; k++) {
        const d = Math.abs(da[i + k] - db[i + k]);
        if (d > maxDelta) maxDelta = d;
        if (d > 2) over++;
      }
    }
    return { maxDelta, over, pixels: da.length / 4 };
  }, { a64: bufA.toString('base64'), b64: bufB.toString('base64') });
}

async function openScene(page, n, dur) {
  const url = 'file://' + path.join(dir, `scene-0${n}.html`) + '?dur=' + dur;
  await page.goto(url, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(400);
}

const args = parseArgs(process.argv.slice(2));
const durations = loadDurations();

if (args.test && args.scene !== null) throw new Error('--test cannot be combined with --scene');
if (args.scene !== null && (args.start === null || args.end === null)) {
  throw new Error('--scene requires --start and --end');
}
if (args.scene !== null && (args.scene < 1 || args.scene > 6)) throw new Error('--scene must be 1..6');
if (args.fps <= 0) throw new Error('--fps must be > 0');

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });

try {
  if (args.test) {
    /* ---- Test pass: 3 frames per scene + determinism check ---- */
    const outDir = args.out ? path.resolve(args.out) : path.join(dir, 'frames-test');
    fs.mkdirSync(outDir, { recursive: true });
    let deterministic = true;
    for (let n = 1; n <= 6; n++) {
      const dur = durations[n];
      await openScene(page, n, dur);
      const shots = [
        ['start', 0],
        ['mid', dur / 2],
        ['end', dur],
      ];
      for (const [name, t] of shots) {
        await shootFrame(page, t, path.join(outDir, `scene-0${n}-${name}.png`));
        console.log('test scene', n, name, 't=' + t.toFixed(3) + 's');
      }
      /* Determinism: seek(mid) -> seek(0) -> seek(mid) must reproduce the
         same frame (pixel tolerance: max channel delta <= 2). */
      const mid = dur / 2;
      const a = path.join(outDir, `scene-0${n}-mid.png`);
      const b = path.join(outDir, `scene-0${n}-mid-repeat.png`);
      await page.evaluate((tt) => window.seek(tt), 0);
      await shootFrame(page, mid, b);
      const d = await pixelDiff(page, fs.readFileSync(a), fs.readFileSync(b));
      const same = d.maxDelta <= 2 && d.over === 0;
      console.log(`determinism scene ${n} ${same ? 'OK' : 'MISMATCH'} (max channel delta ${d.maxDelta}, ${d.over} samples over 2 levels, ${d.pixels} px)`);
      if (!same) deterministic = false;
      fs.unlinkSync(b);
    }
    console.log(deterministic ? 'TEST PASS DONE — all 6 scenes deterministic' : 'TEST PASS DONE — DETERMINISM FAILURE (see above)');
  } else if (args.scene !== null) {
    /* ---- Sharded capture: frames F..F of one scene ---- */
    const n = args.scene;
    const dur = durations[n];
    const outDir = args.out ? path.resolve(args.out) : path.join(dir, 'frames', `scene-0${n}`);
    fs.mkdirSync(outDir, { recursive: true });
    const maxFrame = Math.round(dur * args.fps);
    const start = Math.max(0, args.start);
    const end = Math.min(args.end, maxFrame);
    if (start > end) throw new Error(`empty range: --start ${start} > --end ${end} (scene ${n} has ${maxFrame} frames at ${args.fps} fps)`);
    await openScene(page, n, dur);
    for (let f = start; f <= end; f++) {
      const t = Math.min(f / args.fps, dur);
      await shootFrame(page, t, path.join(outDir, `f-${pad4(f)}.png`));
      console.log(`scene ${n} frame ${f} (t=${t.toFixed(4)}s)`);
    }
    console.log(`SHARD DONE — scene ${n} frames ${start}..${end} -> ${outDir}`);
  } else {
    /* ---- Full render: every scene at 30 fps ---- */
    const fps = 30;
    for (let n = 1; n <= 6; n++) {
      const dur = durations[n];
      const outDir = path.join(dir, 'frames', `scene-0${n}`);
      fs.mkdirSync(outDir, { recursive: true });
      await openScene(page, n, dur);
      const count = Math.round(dur * fps);
      for (let f = 0; f <= count; f++) {
        const t = Math.min(f / fps, dur);
        await shootFrame(page, t, path.join(outDir, `f-${pad4(f)}.png`));
      }
      console.log(`scene ${n} done — ${count + 1} frames (0..${count}), dur ${dur}s`);
    }
    console.log('FULL RENDER DONE');
  }
} finally {
  await browser.close();
}
