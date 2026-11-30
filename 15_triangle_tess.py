#!/usr/bin/env python3
"""15 — Gold triangle tessellation morph (15s). 2.0x speed.
REDESIGNED 2026-11-29 for the beauty rules (SKILL.md "What makes a
video beautiful"): the first version filled 84% of the frame with
1px outlines and whites up to 255, no dither, flat fills. This
version keeps the travelling-wave morph but: the grid is a central
panel (64% x 64%, ~59% black negative space around it); outlines are
a true 3px stroke; all colours capped at 230; lit triangles get a
brighter inset core (layered depth, no flat fills); a radial falloff
keeps the centre the bright focal area; fixed ±1-2 LSB dither
(identical every frame) kills banding. Triangles morph and pulse in
a travelling DIAGONAL wave: pulse = 0.5+0.5*sin(8*pi*phase - u/lambda),
FOUR full waves over the loop (2x the batch-2 pace), so phase 1.0 ==
phase 0.0. Up-pointing and down-pointing triangles pulse in
counter-phase, each triangle scales about its centroid and rotates
slightly (integer cycles only, sinusoidal = eased). Glow only on the
brightest wave-crest triangles. Margins stay empty (pure black)."""
import math
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import engine

WHITE_CAP = 230


def build_layout(w, h):
    rng = np.random.default_rng(15015)
    s = w / 3840.0
    s0 = 170 * s            # triangle side
    hh = s0 * math.sqrt(3) / 2  # row height
    # central panel only: 64% x 64% of the frame
    x0, x1 = w * 0.18, w * 0.82
    y0, y1 = h * 0.18, h * 0.82
    cx, cy = w / 2.0, h / 2.0
    tris = []
    j = 0
    y = y0
    while y + hh <= y1 + 1:
        # lattice rows alternate by a half-step (triangular lattice)
        x = x0 + (s0 / 2 if j % 2 else 0)
        while x + s0 <= x1 + 1:
            # down-pointing triangle: base on row j, apex on row j+1
            a = (x, y)
            b = (x + s0, y)
            c = (x + s0 / 2, y + hh)
            tris.append((a, b, c, 0))
            # up-pointing triangle: apex on row j, base on row j+1
            a2 = (x + s0, y)
            b2 = (x + s0 / 2, y + hh)
            c2 = (x + 3 * s0 / 2, y + hh)
            tris.append((a2, b2, c2, 1))
            x += s0
        y += hh
        j += 1
    cents = []
    for (a, b, c, up) in tris:
        mx = (a[0] + b[0] + c[0]) / 3.0
        my = (a[1] + b[1] + c[1]) / 3.0
        cents.append((mx, my, up))
    dither = rng.integers(-2, 3, size=(h, w, 1)).astype(np.int16)
    return {"tris": tris, "cents": cents, "s": s, "cx": cx, "cy": cy,
            "lam": 520 * s, "Rmax": 1150 * s, "dither": dither}


def draw_frame(w, h, L, phase):
    phase = engine.norm_phase(phase)
    th = 2 * math.pi * phase
    s = L["s"]
    img, glow = engine.canvases(w, h)
    d = ImageDraw.Draw(img)
    g = ImageDraw.Draw(glow)
    cx, cy, lam = L["cx"], L["cy"], L["lam"]
    # soft central glow breathing (2 cycles) — the focal source
    gb = 0.8 + 0.2 * math.sin(2 * th + 1.0)
    g.ellipse(engine.B(cx, cy, 620 * s),
              fill=(int(46 * gb), int(30 * gb), int(8 * gb)))
    for (a, b, c, up), (mx, my, _) in zip(L["tris"], L["cents"]):
        u = (mx - cx) * 0.7071 + (my - cy) * 0.7071
        # counter-phase: up triangles offset by pi
        off = math.pi if up else 0.0
        pulse = 0.5 + 0.5 * math.sin(4 * th - u / lam + off)
        # radial focal falloff: centre brighter (stronger than before)
        r = math.hypot(mx - cx, my - cy)
        foc = 1.0 - 0.5 * min(1.0, r / L["Rmax"])
        p = pulse * (0.5 + 0.5 * foc)
        # morph: scale about centroid + slight rotation (2 cycles)
        sc = 0.60 + 0.40 * p
        rot = 0.10 * math.sin(2 * th + u / (lam * 1.7) + off)
        co, si = math.cos(rot), math.sin(rot)
        pts = []
        for (vx, vy) in (a, b, c):
            dx, dy = (vx - mx) * sc, (vy - my) * sc
            rx = mx + dx * co - dy * si
            ry = my + dx * si + dy * co
            pts.append(engine.P(rx, ry))
        # gold gradient, capped at 230: dim (90,55,12) -> bright
        # (230,176,82)
        col = (int(90 + 140 * p), int(55 + 121 * p), int(12 + 70 * p))
        if p > 0.45:
            fill = (int(28 + 72 * p), int(16 + 44 * p), int(4 + 12 * p))
            d.polygon(pts, fill=fill)
        if p > 0.6:
            # brighter inset core: layered depth, no flat fill
            core_pts = [engine.P(mx + (px - mx) * 0.55,
                                 my + (py - my) * 0.55)
                        for (px, py) in pts]
            core = (min(WHITE_CAP, int(140 + 90 * p)),
                    int(90 + 60 * p), 30)
            d.polygon(core_pts, fill=core)
        if p > 0.72:
            g.polygon(pts, fill=(int(150 * p), int(95 * p), int(18 * p)))
        # true 3px outline (width=3, single pass)
        d.line(pts + [pts[0]], fill=col, width=max(3, int(round(3 * s))))
    out = engine.apply_glow(img, glow)
    arr = np.asarray(out).astype(np.int16)
    arr += L["dither"]
    np.clip(arr, 0, 255, out=arr)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


if __name__ == "__main__":
    sys.exit(engine.run(draw_frame, build_layout, "15"))
