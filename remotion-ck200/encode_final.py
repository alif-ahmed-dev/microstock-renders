#!/usr/bin/env python3
"""Encode one 4K final: concat the 10s 4K Remotion render with itself
(exactly 2 cycles = 20.000s) and encode true CBR 25 Mbps with embedded
metadata. Run on the GitHub runner inside the finals-4k workflow.

Usage:
  python3 encode_final.py --meta remotion-proof/finals-metadata.json \
      --input out/<base>-10s-4k.mp4 --output out/<base>-4k-20s.mp4
"""
import argparse
import json
import subprocess
import sys


def run(cmd):
    print("+", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        raise SystemExit(f"command failed ({r.returncode}): {cmd[0]}")
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", required=True)
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    a = ap.parse_args()

    meta = json.load(open(a.meta))
    key = a.output.split("/")[-1]
    m = meta[key]
    title = m["title"]
    desc = m["description"]
    keywords = ", ".join(m["keywords"])

    # Concat list: the same 10s file twice.
    with open("concat.txt", "w") as f:
        f.write(f"file '{a.input}'\nfile '{a.input}'\n")

    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt",
        "-c:v", "libx264", "-preset", "veryfast",
        "-b:v", "25M", "-minrate", "25M", "-maxrate", "25M", "-bufsize", "25M",
        "-x264-params", "nal-hrd=cbr",
        # Keyframe every 5s incl. frame 600 (concat loop point) so the
        # loop frame is not a starved mid-GOP P-frame (Moire seam QC).
        "-g", "300", "-keyint_min", "300", "-sc_threshold", "0",
        "-pix_fmt", "yuv420p", "-r", "60", "-an",
        "-metadata", f"title={title}",
        "-metadata", f"description={desc}",
        "-metadata", f"keywords={keywords}",
        a.output,
    ])

    probe = run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size,bit_rate",
        "-show_entries", "stream=width,height,r_frame_rate,codec_name",
        "-show_entries", "format_tags=title,description,keywords",
        "-of", "default=nw=1", a.output,
    ])
    print(probe)


if __name__ == "__main__":
    main()
