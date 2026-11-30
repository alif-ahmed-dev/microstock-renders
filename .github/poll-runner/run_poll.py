#!/usr/bin/env python3
"""Poll-runner driver for the microstock render automation.

Called by .github/workflows/poll-render.yml after the workflow has
downloaded manifest.json from Drive (gdown) and exchanged the refresh
token for an access token (curl). This driver does the rest:

  1. Read the manifest; if state is PREVIEW_GO or APPROVED_4K, claim
     it (PREVIEW_RUNNING / RENDERING_4K) and write the claim back to
     Drive immediately, so a second poll cannot double-claim.
  2. Download bundle.zip from Drive (gdown) and unzip it.
  3. Render each video whose status matches the phase
     (preview: "pending"; 4K: "approved") — 2D scripts only; kind=3d
     is marked failed with a TODO note (3D capture on the runner is
     NOT yet verified — AUTOMATION_DESIGN.md §7 step 4).
  4. After EACH video: ffprobe-verify the mp4, upload it to the
     previews/finals folder from the manifest, update the manifest
     on Drive (per-video status + Drive file ID). A crash therefore
     resumes instead of restarting the batch.
  5. When every video is done or failed, set PREVIEW_DONE / DONE.

Render invocation matches the verified test render exactly:
  python3 <script> --w <W> --h <H> --fps 60 --dur <dur> \
      --out <out.mp4> --workers <N>
The engine (engine.py) always encodes the master as 25 Mbps TRUE CBR
(-b:v/-minrate/-maxrate/-bufsize 25M, -x264-params nal-hrd=cbr,
preset medium); its --crf argument is accepted but IGNORED for the
master — so previews are 25 Mbps too (~47 MB for 15 s, ~62 MB for
20 s). The chat-size re-encode (<25 MB) is Muse's job, not the
runner's (AUTOMATION_DESIGN.md §2.5).

Exit codes: 0 = run completed (even if individual videos failed —
their status in the manifest says so); 1 = infrastructure failure
(bundle/manifest/token problem) — the state stays RUNNING and Muse's
watcher resets it to the GO state after 3 h (design §2.4).

Usage:
  python3 run_poll.py --manifest manifest.json --manifest-id <id> \
      --workdir $GITHUB_WORKSPACE --out-dir out
  python3 run_poll.py --manifest manifest.json --dry-run   # plan only
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upload_to_drive import DriveClient, log  # noqa: E402

# Asia/Dhaka — matches the manifest example's timestamps.
DH = timezone(timedelta(hours=6))

# Phase configuration. Workers: 4 at 720p matches the verified test
# render (29 s for video 15); 3 at 4K is the engine default and keeps
# peak RAM down (a 4K raw frame is ~25 MB).
PREVIEW = {
    "w": 1280, "h": 720, "workers": 4, "subdir": "previews",
    "target_status": "pending", "done_status": "preview_done",
    "folder_key": "previews_folder_id", "id_key": "preview_drive_id",
    "claim_state": "PREVIEW_RUNNING", "final_state": "PREVIEW_DONE",
    "out_suffix": "preview_720p",
}
FINAL = {
    "w": 3840, "h": 2160, "workers": 3, "subdir": "finals",
    "target_status": "approved", "done_status": "final_done",
    "folder_key": "finals_folder_id", "id_key": "final_drive_id",
    "claim_state": "RENDERING_4K", "final_state": "DONE",
    "out_suffix": "final_4k",
}

NOT_3D_NOTE = ("kind=3d not supported on the GitHub runner yet "
               "(TODO: 3D capture — AUTOMATION_DESIGN.md §7 step 4)")


def now_iso():
    return datetime.now(DH).isoformat(timespec="seconds")


def ffprobe_check(path, w, h, fps, dur):
    """Verify an mp4's specs. Returns None if OK, else an error string."""
    r = subprocess.run(
        ["ffprobe", "-v", "error",
         "-show_entries", "stream=width,height,codec_name,codec_type,r_frame_rate",
         "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True, text=True)
    if r.returncode != 0:
        return f"ffprobe failed: {r.stderr.strip()[-300:]}"
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        return "ffprobe output was not JSON"
    streams = [s for s in d.get("streams", []) if s.get("codec_type") == "video"]
    if not streams:
        return "no video stream"
    s = streams[0]
    if s.get("width") != w or s.get("height") != h:
        return f"size {s.get('width')}x{s.get('height')} != {w}x{h}"
    if s.get("codec_name") != "h264":
        return f"codec {s.get('codec_name')} != h264"
    if s.get("r_frame_rate") != f"{fps}/1":
        return f"fps {s.get('r_frame_rate')} != {fps}/1"
    got = float(d.get("format", {}).get("duration", 0))
    if abs(got - dur) > 0.15:
        return f"duration {got:.3f}s != {dur}s"
    return None


def save_manifest(drive, manifest_id, manifest, local_path):
    """Write the manifest locally and push the new version to Drive.

    The Drive file ID never changes (files().update in place) — the
    repo variable DRIVE_MANIFEST_FILE_ID keeps pointing at it.
    """
    local_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    drive.update_file(manifest_id, str(local_path), mime="application/json")


def run_cmd(cmd, cwd=None):
    """Run a command streaming its output to the Actions log."""
    log(f"$ {' '.join(str(c) for c in cmd)}")
    return subprocess.run(cmd, cwd=cwd, check=False)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Poll-runner driver (see module docstring)")
    ap.add_argument("--manifest", required=True, help="local manifest.json path")
    ap.add_argument("--manifest-id", default="", help="Drive file ID of manifest.json")
    ap.add_argument("--workdir", default=".", help="working directory")
    ap.add_argument("--out-dir", default="out", help="render output directory")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the plan and exit; touch nothing")
    args = ap.parse_args(argv)

    workdir = Path(args.workdir)
    manifest_path = Path(args.manifest)
    out_root = workdir / args.out_dir

    try:
        manifest = json.loads(manifest_path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read manifest {manifest_path}: {exc}", file=sys.stderr)
        return 1

    batch = manifest.get("batch", "batch")
    state = manifest.get("state", "")
    if state == "PREVIEW_GO":
        cfg = PREVIEW
    elif state == "APPROVED_4K":
        cfg = FINAL
    else:
        print(f"state is '{state}' — not a GO state, nothing to do")
        return 0

    videos = manifest.get("videos", [])
    targets = [v for v in videos if v.get("status") == cfg["target_status"]]
    print(f"batch={batch} state={state} -> {cfg['claim_state']}; "
          f"{len(targets)} video(s) to render, {len(videos)} total")

    if args.dry_run:
        for v in targets:
            if v.get("kind", "2d") != "2d":
                print(f"  would mark {v.get('n')} failed ({NOT_3D_NOTE})")
            else:
                print(f"  would render {v.get('n')} {v.get('script')} "
                      f"kind={v.get('kind', '2d')} dur={v.get('dur')} "
                      f"-> {cfg['w']}x{cfg['h']} {cfg['out_suffix']}")
        for v in videos:
            if v.get("status") != cfg["target_status"]:
                print(f"  skip {v.get('n')} (status {v.get('status')})")
        return 0

    if not args.manifest_id:
        print("error: --manifest-id is required (repo variable "
              "DRIVE_MANIFEST_FILE_ID)", file=sys.stderr)
        return 1
    folder_id = manifest.get(cfg["folder_key"])
    if not folder_id:
        print(f"error: manifest is missing top-level "
              f"'{cfg['folder_key']}'", file=sys.stderr)
        return 1
    bundle_id = manifest.get("bundle_file_id")
    if not bundle_id:
        print("error: manifest is missing 'bundle_file_id'", file=sys.stderr)
        return 1

    try:
        drive = DriveClient(os.environ.get("DRIVE_ACCESS_TOKEN", ""))
    except ImportError as exc:
        print(f"error: Google client library missing ({exc}); "
              "the workflow must pip install google-api-python-client "
              "google-auth", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    # 1. Claim the job so a later poll cannot double-claim it.
    manifest["state"] = cfg["claim_state"]
    manifest["run_id"] = os.environ.get("GITHUB_RUN_ID")
    manifest["updated_at"] = now_iso()
    try:
        save_manifest(drive, args.manifest_id, manifest, manifest_path)
    except Exception as exc:  # noqa: BLE001 - claim failure must stop the run
        print(f"error: could not claim the manifest on Drive: {exc}",
              file=sys.stderr)
        return 1
    log(f"claimed: state={cfg['claim_state']}")

    # 2. Download + unzip the bundle.
    bundle_zip = workdir / "bundle.zip"
    bundle_dir = workdir / "bundle"
    rc = run_cmd(["gdown", f"https://drive.google.com/uc?id={bundle_id}",
                  "-O", str(bundle_zip)], cwd=workdir)
    if rc.returncode != 0:
        print("error: gdown failed to download bundle.zip", file=sys.stderr)
        return 1
    rc = run_cmd(["unzip", "-o", str(bundle_zip), "-d", str(bundle_dir)],
                 cwd=workdir)
    if rc.returncode != 0:
        print("error: unzip of bundle.zip failed", file=sys.stderr)
        return 1

    # 3. Render, verify, upload, and update the manifest — one video
    #    at a time, manifest updated after EACH video.
    out_dir = out_root / cfg["subdir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for v in targets:
        n = v.get("n", "?")
        script = v.get("script", "")
        kind = v.get("kind", "2d")
        dur = v.get("dur")
        t0 = time.time()
        note = ""
        if kind != "2d":
            # TODO: 3D capture on the runner (headless Chrome +
            # puppeteer + frame banks) is NOT yet verified.
            v["status"] = "failed"
            v["note"] = NOT_3D_NOTE
            results.append((n, "failed (3d not supported)"))
            log(f"[{n}] {NOT_3D_NOTE}")
        elif not script or not (bundle_dir / script).exists():
            v["status"] = "failed"
            v["note"] = f"script '{script}' not found in bundle"
            results.append((n, "failed (script missing)"))
            log(f"[{n}] script '{script}' not found in bundle")
        elif dur is None:
            v["status"] = "failed"
            v["note"] = "manifest video entry is missing 'dur'"
            results.append((n, "failed (no dur)"))
            log(f"[{n}] manifest entry is missing 'dur'")
        else:
            out_path = out_dir / f"{n}_{cfg['out_suffix']}.mp4"
            cmd = [sys.executable, script,
                   "--w", str(cfg["w"]), "--h", str(cfg["h"]),
                   "--fps", "60", "--dur", str(dur),
                   "--out", str(out_path), "--workers", str(cfg["workers"])]
            rc = run_cmd(cmd, cwd=bundle_dir)
            if rc.returncode != 0:
                v["status"] = "failed"
                v["note"] = f"render exited {rc.returncode}"
                results.append((n, f"failed (render exit {rc.returncode})"))
            else:
                err = ffprobe_check(out_path, cfg["w"], cfg["h"], 60, float(dur))
                if err:
                    v["status"] = "failed"
                    v["note"] = f"verify failed: {err}"
                    results.append((n, f"failed (verify: {err})"))
                else:
                    # Drive file name: the stock filename from the
                    # manifest when given, else the working name.
                    drive_name = v.get("filename") or out_path.name
                    try:
                        fid = drive.upload(str(out_path), folder_id,
                                           name=drive_name, mime="video/mp4")
                    except Exception as exc:  # noqa: BLE001 - report, don't crash
                        v["status"] = "failed"
                        v["note"] = f"Drive upload failed: {exc}"
                        results.append((n, f"failed (upload: {exc})"))
                    else:
                        v["status"] = cfg["done_status"]
                        v[cfg["id_key"]] = fid
                        v.pop("note", None)
                        results.append((n, f"{cfg['done_status']} -> {fid}"))
                        # Previews are only needed on Drive; drop the
                        # local copy to keep runner disk use low.
                        # Finals stay for the per-video artifact steps.
                        if cfg is PREVIEW:
                            out_path.unlink(missing_ok=True)
        manifest["updated_at"] = now_iso()
        try:
            save_manifest(drive, args.manifest_id, manifest, manifest_path)
        except Exception as exc:  # noqa: BLE001 - progress is recorded nowhere
            print(f"error: manifest update failed after video {n}: {exc}",
                  file=sys.stderr)
            print("The video's Drive upload (if any) succeeded, but its "
                  "status was NOT recorded — the next poll will re-render "
                  "it. Stopping the run.", file=sys.stderr)
            return 1
        log(f"[{n}] {results[-1][1]} ({time.time() - t0:.0f}s)")

    # 4. Final state: DONE/PREVIEW_DONE only when nothing is left
    #    in a runnable status; otherwise leave the RUNNING state so
    #    Muse's watcher can reset it after 3 h (design §2.4).
    remaining = [v for v in videos
                 if v.get("status") in (cfg["target_status"],)]
    if not remaining:
        manifest["state"] = cfg["final_state"]
    manifest["updated_at"] = now_iso()
    try:
        save_manifest(drive, args.manifest_id, manifest, manifest_path)
    except Exception as exc:  # noqa: BLE001 - final save must not hide results
        print(f"error: final manifest save failed: {exc}", file=sys.stderr)
        return 1

    summary_lines = [f"batch {batch} ({cfg['final_state'] if not remaining else cfg['claim_state']})"]
    for n, res in results:
        summary_lines.append(f"- {n}: {res}")
    print("\n".join(summary_lines))
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a") as fh:
            fh.write(f"## poll-render: {batch}\n")
            fh.write("\n".join(f"- {n}: {res}" for n, res in results) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
