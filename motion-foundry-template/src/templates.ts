// Template library manifest — the single source of truth inside the
// Remotion template repo. The app keeps its own copy in
// lib/templates/template-catalog.ts and functions/_lib/render-templates.ts;
// the three lists MUST stay in sync (tests enforce it:
// tests/functions-jobs.test.ts + tests/template-catalog.test.ts).
// Every template: 1280x720, 600 frames (10 s), 60 fps. All motion is a
// pure function of p = frame / 600 with whole cycle counts; every render
// is seeded (seed drives geometry/motion, never palette only).

import type { TemplateId } from "./types";

export interface TemplateMeta {
  id: TemplateId;
  /** Remotion composition id in Root.tsx. */
  compositionId: string;
  name: string;
  blurb: string;
  /** Proven Dec 9 comp(s) this template ports. */
  source: string;
}

export const TEMPLATES: TemplateMeta[] = [
  {
    id: "data-rain",
    compositionId: "DataRain",
    name: "Data Rain",
    blurb: "Falling code streams with HUD scanline and corner brackets.",
    source: "DataRain.tsx + DataRainVariants.tsx (Dec 9, test preview 1 v2)",
  },
  {
    id: "aurora-curtains",
    compositionId: "AuroraCurtains",
    name: "Aurora Curtains",
    blurb: "Luminous aurora ribbons sweeping a dark night sky.",
    source: "P34–P38 aurora v3 (Dec 9)",
  },
  {
    id: "ramadan-flat",
    compositionId: "RamadanFlat",
    name: "Ramadan Flat",
    blurb: "Flat 2D Ramadan scene: pointed arch, fanoos lanterns, slim crescent.",
    source: "RamadanFlat.tsx v2 (Dec 9, rebuilt from Adobe ref #1913050095)",
  },
  {
    id: "hud-radar",
    compositionId: "HudRadar",
    name: "HUD / Radar",
    blurb: "Radar sweep, circular gauges, or targeting reticle — seeded layout.",
    source: "P44RadarSweep + P45CircularGauges + P48HudTarget (Dec 9)",
  },
  {
    id: "honeycomb",
    compositionId: "Honeycomb",
    name: "Honeycomb",
    blurb: "Hex grid with a radiating pulse wave; centre hex stays lit.",
    source: "P51Honeycomb (Dec 9)",
  },
  {
    id: "bokeh-field",
    compositionId: "BokehField",
    name: "Bokeh Field",
    blurb: "Blurred glowing dots in flowing wave rows.",
    source: "P39–P43 bokeh family (Dec 9)",
  },
  {
    id: "ripple-rings",
    compositionId: "RippleRings",
    name: "Ripple Rings",
    blurb: "Expanding concentric rings from 1–3 seeded sources.",
    source: "RippleRings.tsx + P22–P25 (Dec 9, test preview 4)",
  },
  {
    id: "starfield",
    compositionId: "Starfield",
    name: "Starfield",
    blurb: "Parallax twinkling stars, hero sparkles, velocity-ruled meteors.",
    source: "Starfield.tsx + P26–P29 (Dec 9, test preview 5 v2)",
  },
  {
    id: "kaleido-mandala",
    compositionId: "KaleidoMandala",
    name: "Kaleido Mandala",
    blurb: "Gold kaleidoscope mandala, 6/8/10/12-fold Islamic geometry.",
    source: "KaleidoMandala.tsx + P31–P33 girih folds (Dec 9, test preview 6)",
  },
  {
    id: "neon-lines",
    compositionId: "NeonLines",
    name: "Neon Lines",
    blurb: "Flowing neon lines, gold spiral trails, pulse grid, or neon waves.",
    source: "P49NeonLines + P50LightTrails + P52NeonGrid + P53NeonWave (Dec 9)",
  },
];

export const TEMPLATE_IDS: TemplateId[] = TEMPLATES.map((t) => t.id);

export function compositionIdFor(templateId: string): string | undefined {
  return TEMPLATES.find((t) => t.id === templateId)?.compositionId;
}
