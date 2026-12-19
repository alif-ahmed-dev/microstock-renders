#!/usr/bin/env python3
"""Fetch Poly Haven CC0 assets for spring v8 via public API.
metal_plate_02 (bench steel), metal_plate (diamond plate), plastered_wall_05,
denim_fabric (rag), workshop HDRI (same room as captured plate). All CC0.
plate.jpg + can_label.jpg ship in repo assets-src/ (copied by workflow)."""
import json, os, sys, urllib.request
OUT = os.environ.get("ASSET_DIR", "assets"); os.makedirs(OUT, exist_ok=True)
HDR = {"User-Agent": "microstock-renders/1.0 (personal render pipeline)"}
def get_json(url):
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read().decode())
def walk(node, path=()):
    if isinstance(node, dict):
        if "url" in node and isinstance(node["url"], str): yield path, node["url"]
        for k, v in node.items(): yield from walk(v, path + (str(k).lower(),))
def pick(files, want_keys, want_ext, prefer_res=("2k", "1k", "4k")):
    cands = [(p, u) for p, u in walk(files) if any(k in p for k in want_keys) and want_ext in p]
    for res in prefer_res:
        for p, u in cands:
            if res in p: return u
    return cands[0][1] if cands else None
def download(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 10000:
        print("cached", dst); return
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=300) as r, open(dst + ".part", "wb") as fh:
        while True:
            chunk = r.read(1 << 20)
            if not chunk: break
            fh.write(chunk)
    os.replace(dst + ".part", dst); print("got", dst, os.path.getsize(dst))
JOBS = [("metal_plate_02","benchsteel"), ("metal_plate","plate"),
        ("plastered_wall_05","wall"), ("denim_fabric","denim")]
for asset_id, prefix in JOBS:
    files = get_json(f"https://api.polyhaven.com/files/{asset_id}")
    for keys, suffix in ((("diffuse",),"diff"), (("rough",),"rough"), (("nor_gl","normal"),"nor")):
        url = pick(files, keys, "jpg")
        if not url:
            print("NO URL", asset_id, suffix, list(files.keys())); sys.exit(1)
        download(url, os.path.join(OUT, f"{prefix}_{suffix}.jpg"))
files = get_json("https://api.polyhaven.com/files/workshop")
url = pick(files, ("hdri",), "hdr", prefer_res=("4k", "2k", "8k"))
if not url: print("NO HDRI URL", list(files.keys())); sys.exit(1)
download(url, os.path.join(OUT, "hdri.hdr"))
print("ASSETS DONE", sorted(os.listdir(OUT)))
