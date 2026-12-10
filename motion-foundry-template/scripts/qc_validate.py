#!/usr/bin/env python3
"""QC gates for generated-composition validation frames (Slice 14).

Port of the Dec 9 qc_frames.py gates, plus a loop-seam check between the
first and last frames. Run by render.yml target 'validate' on the 3
still frames of the Generated composition (frames 0, 300, 599).

Gates (from the skill + Dec 9 QC):
  per frame: mean luminance >= 15, lit% (>=5% grey) >= 15%, mean
    saturation of lit pixels >= 130
  seam: mean absolute difference frame0 vs frame599 <= 3.0
    (seamcheck2 scale: >3.0 flags a broken loop, <1.5 passes)

Writes validation.json next to the frames and exits 0 only when every
gate passes. A failed validation fails the GitHub run, so the SaaS
never shows a broken generated preview.

Usage: python3 scripts/qc_validate.py frame-0.png frame-300.png frame-599.png
"""
import json
import sys

import numpy as np
from PIL import Image

LUM_MIN = 15.0
LIT_MIN_PCT = 15.0
SAT_MIN = 130.0
SEAM_MAX = 3.0


def measure(path):
    img = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    lit = lum > 13
    lit_pct = 100.0 * lit.mean()
    mean_lum = float(lum.mean())
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6) * 255.0, 0.0)
    sat_lit = float(sat[lit].mean()) if lit.any() else 0.0
    ok = mean_lum >= LUM_MIN and lit_pct >= LIT_MIN_PCT and sat_lit >= SAT_MIN
    return {
        "file": path,
        "lum": round(mean_lum, 1),
        "lit_pct": round(float(lit_pct), 1),
        "sat_lit": round(sat_lit, 0),
        "pass": bool(ok),
    }


def seam(first_path, last_path):
    a = np.asarray(Image.open(first_path).convert("RGB")).astype(np.float32)
    b = np.asarray(Image.open(last_path).convert("RGB")).astype(np.float32)
    return float(np.abs(a - b).mean())


def main(argv):
    if len(argv) != 4:
        print("usage: qc_validate.py frame-0.png frame-300.png frame-599.png",
              file=sys.stderr)
        return 2
    frames = [measure(p) for p in argv[1:4]]
    seam_value = seam(argv[1], argv[3])
    seam_ok = seam_value <= SEAM_MAX
    result = {
        "frames": frames,
        "seam": round(seam_value, 2),
        "seam_max": SEAM_MAX,
        "seam_pass": bool(seam_ok),
        "pass": bool(all(f["pass"] for f in frames) and seam_ok),
    }
    import os

    out_path = os.path.join(os.path.dirname(argv[1]) or ".", "validation.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    for f in frames:
        print(f"{f['file']}: lum={f['lum']} lit={f['lit_pct']}% "
              f"sat(lit)={f['sat_lit']} -> {'PASS' if f['pass'] else 'FAIL'}")
    print(f"seam frame0 vs frame599: {result['seam']} "
          f"(max {SEAM_MAX}) -> {'PASS' if seam_ok else 'FAIL'}")
    print("OVERALL:", "PASS" if result["pass"] else "FAIL")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
