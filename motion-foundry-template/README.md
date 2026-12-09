# Motion Foundry — Remotion Template Library

The render side of the Motion Foundry SaaS (Slice 5). Ten niche motion
templates ported from our proven Dec 9 Remotion pipeline (the 47 finals
that rendered on GitHub Actions, run 48351655570, 47/47 jobs). A customer
pushes this folder's contents to the root of their own GitHub repo; the
SaaS dispatches renders to it via `workflow_dispatch`.

## Templates

| id | Composition | Source (proven Dec 9 comp) |
|---|---|---|
| `data-rain` | DataRain | DataRain + DataRainVariants |
| `aurora-curtains` | AuroraCurtains | P34–P38 aurora v3 |
| `ramadan-flat` | RamadanFlat | RamadanFlat v2 |
| `hud-radar` | HudRadar | P44 + P45 + P48 |
| `honeycomb` | Honeycomb | P51 |
| `bokeh-field` | BokehField | P39–P43 |
| `ripple-rings` | RippleRings | RippleRings + P22–P25 |
| `starfield` | Starfield | Starfield + P26–P29 |
| `kaleido-mandala` | KaleidoMandala | KaleidoMandala + P31–P33 |
| `neon-lines` | NeonLines | P49 + P50 + P52 + P53 |

Every composition: 1280×720, 600 frames (10 s), 60 fps. All motion is a
pure function of `p = frame / 600` with whole cycle counts — frame 600
== frame 0 (seamless loop).

## Props contract

Every template takes `TemplateProps`:

```json
{ "seed": 123, "speed": 1, "density": 1 }
```

- `seed` (required, integer) drives ALL seeded randomness and geometry.
  Same seed + same props = byte-identical frames.
- `speed` (optional, 0.5–2, default 1) — applied only where it maps to
  whole cycle counts, so the loop stays seamless.
- `density` (optional, 0.5–1.5, default 1) — scales element counts.

**Uniqueness rule:** two renders of one template with different seeds
differ in GEOMETRY and MOTION (counts, positions, sizes, speeds,
layout mode) — never palette only. Palettes are drawn from the proven
sets for that family.

**Text rule:** no scene-naming captions on any template. Instrument
readouts that ARE the design (HUD numbers, gauge labels) are kept.

**Streak rule:** any travelling streak's rotation derives from its
velocity (`atan2`), never hand-set.

## Rendering

Dispatched by the SaaS backend (`functions/api/jobs/dispatch.ts`) with
`workflow_dispatch` inputs `template`, `prompt`, `props`, `seed`,
`target`. See `.github/workflows/render.yml`.

- `target: preview` → 720p 10 s MP4.
- `target: final` → 4K 10 s render (`--scale=3`), concatenated ×2 to
  exactly 20.000 s, true CBR 25 Mbps (`-b:v 25M -minrate 25M -maxrate
  25M -bufsize 25M -x264-params nal-hrd=cbr`).

Artifact name: `render-<template>-<seed>`. The SaaS artifact endpoint
prefers `render-<jobId>` and falls back to the first `render-*`
artifact of the run.

All renders run on GitHub Actions only — never local, never in-browser.

## Licence note (Remotion)

Remotion's Free License covers individuals, organisations of up to 3
people, and non-profits, commercial use included. A customer who
owns/operates this Remotion project counts toward the 4-person
threshold — a company of 4+ people needs its own Company License
(handover note, not our cost). Telemetry is mandatory only for
Remotion for Automators from 5.0. Verified Dec 10, 2026.
