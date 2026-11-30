#!/usr/bin/env python3
"""
Shared render engine for code-batch3 — 100% code-rendered motion videos.

No AI model, no generator, no prompt-to-video service anywhere in this
file: every frame is drawn by PIL from math (sin/cos, seeded layouts).

Key loop-perfectness rules (learned from the demo):
- All motion is a function of phase in [0, 1) with INTEGER cycles per loop.
- phase is normalised with % 1.0, so draw(1.0) == draw(0.0) by construction.
- ALL coordinates are rounded to integers before drawing: PIL truncates
  floats, so 270.0 vs 269.9999999 would land on different pixels.
- Glow uses ImageChops.add (8-bit saturated add) instead of numpy uint16
  copies — same visual result, far less RAM (matters: only ~570 MB free).
"""
import argparse
import math
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

W_DEFAULT, H_DEFAULT, FPS_DEFAULT = 3840, 2160, 60


# ---------------------------------------------------------------- helpers
def P(x, y):
    """Round a coordinate pair to integers (loop-perfectness fix)."""
    return (round(x), round(y))


def B(x, y, r):
    """Rounded bounding box for a circle centred at (x, y)."""
    return [round(x - r), round(y - r), round(x + r), round(y + r)]


def canvases(w, h):
    """Black RGB base + black RGB glow layer."""
    return (Image.new("RGB", (w, h), (0, 0, 0)),
            Image.new("RGB", (w, h), (0, 0, 0)))


def apply_glow(img, glow, blur=5):
    """Eighth-res blur of the glow layer, screen-blended (additive) back.
    Eighth-res keeps the resize cost low at 4K; blur 5 at that scale is
    equivalent to a ~40px soft glow at full res."""
    small = glow.resize((img.width // 8, img.height // 8), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(blur))
    blurred = small.resize(img.size, Image.BILINEAR)
    return ImageChops.add(img, blurred)


def composite_overlay(img, overlay):
    """Alpha-composite an RGBA overlay (soft beams/ribbons) onto RGB img."""
    base = img.convert("RGBA")
    return Image.alpha_composite(base, overlay).convert("RGB")


def hex_poly(cx, cy, r, rot=0.0, n=6, squash=1.0):
    """Rounded vertex list of a regular n-gon centred at (cx, cy)."""
    pts = []
    for j in range(n):
        a = rot + j * 2 * math.pi / n
        pts.append(P(cx + r * math.cos(a), cy + r * math.sin(a) * squash))
    return pts


def norm_phase(phase):
    """phase in [0, 1). draw(1.0) must equal draw(0.0)."""
    return phase % 1.0


# ---------------------------------------------------------------- beauty: fixed dither
def fixed_dither(w, h, seed=1234):
    """One precomputed dither array, identical for every frame (seeded
    once). Values -2..+2 LSB. FIXED, never per-frame random grain —
    per-frame grain flickers. Build once in build_layout()."""
    rng = np.random.default_rng(seed)
    return rng.integers(-2, 3, size=(h, w, 3), dtype=np.int8)


def apply_fixed_dither(img, dither):
    """Add the fixed dither before uint8 output (kills banding on
    black). Masked to pixels that are already non-zero, so pure-black
    background stays exactly 0. Deterministic: phase 0 and phase 1.0
    get the identical result, so the loop stays pixel-perfect."""
    arr = np.asarray(img).astype(np.int16)
    mask = arr > 0
    arr[mask] += dither[mask]
    np.clip(arr, 0, 255, out=arr)
    return Image.fromarray(arr.astype(np.uint8))


# ---------------------------------------------------------------- fast dither (numba, speed-tests-2 2026-11-29)
try:
    from numba import njit as _njit

    @_njit
    def _nb_dither_kernel(arr, dither, d3):
        h, w, c = arr.shape
        for y in range(h):
            for x in range(w):
                for k in range(c):
                    v = arr[y, x, k]
                    if v > 0:
                        dv = dither[y, x, k] if d3 else dither[y, x, 0]
                        v += dv
                        if v < 0:
                            v = 0
                        elif v > 255:
                            v = 255
                        arr[y, x, k] = v
        return arr

    def apply_dither_fast(arr, dither):
        """Bit-identical replacement for the two numpy dither idioms used
        by the 2D scripts (`arr += dither * (arr > 0)` and
        `arr[mask] += dither[mask]`, both clipped to 0..255).
        arr: int16 (h, w, 3) array (modified in place, also returned).
        dither: int8/int16 array of shape (h, w, 1) or (h, w, 3).
        Measured 2026-11-29: 0.055s vs 0.235s numpy on a 4K frame
        (~4.3x), bit-identical. Falls back to numpy if numba is absent."""
        return _nb_dither_kernel(arr, dither, dither.shape[2] == 3)

except Exception:  # numba missing: numpy fallback, same result
    def apply_dither_fast(arr, dither):
        if dither.shape[2] == 1:
            arr += dither * (arr > 0)
        else:
            mask = arr > 0
            arr[mask] += dither[mask]
        np.clip(arr, 0, 255, out=arr)
        return arr


# ---------------------------------------------------------------- loop check
def loopcheck(draw_fn, layout, w, h):
    """phase 0 vs phase 1.0 at full res. Must be max diff 0."""
    f0 = draw_fn(w, h, layout, 0.0)
    f1 = draw_fn(w, h, layout, 1.0)
    a = np.asarray(f0).astype(int)
    b = np.asarray(f1).astype(int)
    diff = np.abs(a - b)
    return int(diff.max()), float(diff.mean())


# ---------------------------------------------------------------- rendering
_CTX = {}


def _init_worker(draw_fn, layout, w, h):
    _CTX["draw"] = draw_fn
    _CTX["layout"] = layout
    _CTX["w"] = w
    _CTX["h"] = h


def _render_one(arg):
    i, total = arg
    return _CTX["draw"](_CTX["w"], _CTX["h"], _CTX["layout"],
                        i / total).tobytes()


def ffmpeg_cmd(out, w, h, fps, crf, metadata):
    """Master encode: 25 Mbps TRUE CBR MP4 (Adobe rejects .mov as an
    invalid file type, and flags low bitrate). libx264 ignores -minrate
    for ABR and undershoots badly on near-black content, so
    nal-hrd=cbr + -b:v/-minrate/-maxrate/-bufsize 25M forces a true
    CBR. The `crf` argument is kept for CLI compatibility but is NOT
    used for the master. Output must be .mp4 (see metadata_data.py)."""
    cmd = ["ffmpeg", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
           "-an", "-c:v", "libx264", "-threads", "2",
           "-pix_fmt", "yuv420p",
           "-b:v", "25M", "-minrate", "25M", "-maxrate", "25M",
           "-bufsize", "25M", "-x264-params", "nal-hrd=cbr",
           "-preset", "medium",
           "-movflags", "+faststart+use_metadata_tags"]
    for k, v in (metadata or {}).items():
        cmd += ["-metadata", f"{k}={v}"]
    cmd.append(out)
    return cmd


def render(draw_fn, layout, out, w=W_DEFAULT, h=H_DEFAULT, fps=FPS_DEFAULT,
           dur=15, crf=23, workers=3, frames=0, metadata=None):
    """Render frames with a process pool, pipe raw RGB into ffmpeg."""
    from multiprocessing import Pool
    total = frames or int(fps * dur)
    proc = subprocess.Popen(ffmpeg_cmd(out, w, h, fps, crf, metadata),
                            stdin=subprocess.PIPE)
    with Pool(workers, initializer=_init_worker,
              initargs=(draw_fn, layout, w, h)) as pool:
        for n, raw in enumerate(pool.imap(
                _render_one, [(i, total) for i in range(total)],
                chunksize=8)):
            proc.stdin.write(raw)
            if (n + 1) % 120 == 0:
                print(f"  rendered {n + 1}/{total} frames", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with code {rc}")
    print(f"done: {out} ({total} frames, {w}x{h} @ {fps}fps, 25 Mbps CBR)")
    return total


def make_preview(src, dst):
    """1080p preview MP4 (CRF 23) from the 4K master — no re-render."""
    cmd = ["ffmpeg", "-y", "-i", src,
           "-vf", "scale=1920:1080",
           "-c:v", "libx264", "-crf", "23", "-preset", "veryfast",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", dst]
    rc = subprocess.run(cmd, capture_output=True, text=True).returncode
    if rc != 0:
        raise RuntimeError(f"preview encode failed for {src}")
    print(f"preview: {dst}")
    return dst


# ---------------------------------------------------------------- CLI driver
def run(draw_fn, build_layout, meta_key):
    """Standard CLI for every video script in this batch."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--w", type=int, default=W_DEFAULT)
    ap.add_argument("--h", type=int, default=H_DEFAULT)
    ap.add_argument("--fps", type=int, default=FPS_DEFAULT)
    ap.add_argument("--dur", type=float, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--crf", type=int, default=23)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--loopcheck", action="store_true")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--no-metadata", action="store_true")
    args = ap.parse_args()

    import metadata_data
    meta = metadata_data.META[meta_key]
    out = args.out or meta["filename"]
    # Duration comes from metadata (15s or 20s per video); --dur overrides.
    dur = args.dur if args.dur is not None else meta["duration"]
    layout = build_layout(args.w, args.h)

    if args.loopcheck:
        mx, mean = loopcheck(draw_fn, layout, args.w, args.h)
        print(f"loopcheck {meta_key}: max pixel diff = {mx}, mean = {mean:.6f}")
        return 0 if mx == 0 else 1

    if args.preview:
        src = meta["filename"]
        dst = src.rsplit(".", 1)[0] + "-preview.mp4"
        make_preview(src, dst)
        return 0

    md = None
    if not args.no_metadata:
        kws = ", ".join(meta["keywords"])
        md = {"title": meta["title"],
              "description": meta["description"],
              "comment": kws,
              "keywords": kws}
    render(draw_fn, layout, out, args.w, args.h, args.fps, dur,
           args.crf, args.workers, args.frames, md)
    return 0


if __name__ == "__main__":
    print("engine.py is a library — run one of the video scripts instead.")
