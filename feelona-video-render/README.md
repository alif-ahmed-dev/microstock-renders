# Feelona — website showcase video: parallel frame render

Portfolio film of the Feelona e-commerce website (built by Alif Ahmed).
16:9, 1920×1080, 6 scenes, locked total 37.62 s (see `timing-v2.2.json`).

## What is in this folder

- `scene-01.html` … `scene-06.html` — the animated scenes. Each exposes
  `window.seek(t)` and renders deterministically from `t` alone.
- `render.mjs` — Playwright frame capture. Full render, test pass, or one
  shard: `node render.mjs --scene N --start F --end F --fps 30 --out dir`
  (frame F is time `t = F/fps`). Needs only `npm i playwright` +
  `npx playwright install chromium`.
- `timing-v2.2.json` — locked scene lengths / VO windows (single source of
  truth for shard ranges).
- `logo.svg`, `*.jpg.b64` — artwork. The `.b64` files are base64 of the
  binary images (the push route is text-only); decode before rendering:
  `for f in *.jpg.b64; do base64 -d "$f" > "${f%.b64}"; done`.
- `fonts/*.ttf.b64` — the exact Oswald + Montserrat files used for the
  approved frames (OFL). Install to `~/.fonts` + `fc-cache -f`.
- `voiceover-master-v2.mp3.b64` — the finished voiceover + SFX master
  (Melody voice, halal SFX only — no music). Used by the assemble job only;
  voiceover is recorded on the VM, never on Actions.

## How the workflow runs it

`.github/workflows/feelona-frames.yml` (push-triggered on this folder, or
manual dispatch): 12 shards (6 scenes × 2 halves) render PNGs in parallel,
then an assemble job stitches them with the master audio into
`feelona-showcase-final.mp4`, verifies the duration against the locked
37.618084 s, uploads it as an artifact, and publishes it as a GitHub
Release asset.

## Rules for this folder

- No call-to-action anywhere in the video (no "DM me", no "Message me").
  End card is credit only: "Designed & built by Alif Ahmed".
- No delivery-time claims (unconfirmed with the client).
- Trirex product photo is `hero-3.jpg` (clean brown trifold). Never use
  `trirex.jpg` — it shows Japanese yen banknotes.
- No secrets in this folder — no passwords, keys, or tokens. Ever.
