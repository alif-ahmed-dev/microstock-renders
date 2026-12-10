// Shared props contract for every Motion Foundry template.
// The dispatch contract (functions/api/jobs/dispatch.ts) sends:
//   template (id), prompt (record only), props (JSON string), seed (string), target.
// The workflow merges seed into props, so every template receives `seed`
// plus any of these optional overrides. The AI brain (lib/ai/dispatcher.ts)
// returns exactly these keys — never executable code.
// Remotion 4 requires a Zod schema for typed composition props, so the
// contract lives as a schema and TemplateProps is inferred from it.

import { z } from "zod";

export type TemplateId =
  | "data-rain"
  | "aurora-curtains"
  | "ramadan-flat"
  | "hud-radar"
  | "honeycomb"
  | "bokeh-field"
  | "ripple-rings"
  | "starfield"
  | "kaleido-mandala"
  | "neon-lines";

export const TemplatePropsSchema = z.object({
  /** Integer seed — drives ALL seeded randomness + geometry. Required. */
  seed: z.number().int(),
  /**
   * Playback speed multiplier (0.5–2, default 1). Applied only where it
   * maps to whole cycle counts, so the loop stays seamless.
   */
  speed: z.number().min(0.5).max(2).optional(),
  /**
   * Density multiplier for element counts (0.5–1.5, default 1).
   * Counts are rounded; geometry still derives from the seed.
   */
  density: z.number().min(0.5).max(1.5).optional(),
  /**
   * Accent hue (0–360, Slice 22). Where a template has a palette set,
   * it picks the palette whose dominant hue is nearest; fixed-hue
   * templates shift their tones to it. Absent → the seed picks.
   */
  accentHue: z.number().int().min(0).max(360).optional(),
  /**
   * Secondary hue (0–360, Slice 22). Used where a template has a
   * second hue slot; otherwise ignored. Absent → the seed picks.
   */
  secondaryHue: z.number().int().min(0).max(360).optional(),
  /**
   * Background override (Slice 22, #rrggbb). The prompt's background
   * wins over the template's own background. Absent → template default.
   */
  background: z.string().regex(/^#[0-9a-fA-F]{6}$/).optional(),
  /**
   * Glow strength (0–1, Slice 22, studio default 0.45). Glow-layer
   * alphas scale by glow / 0.45 (capped at 2×), so the default render
   * is exactly as designed.
   */
  glow: z.number().min(0).max(1).optional(),
});

export type TemplateProps = z.infer<typeof TemplatePropsSchema>;

/** Composition ids in Root.tsx — one per template. */
export const TEMPLATE_COMPOSITIONS: Record<TemplateId, string> = {
  "data-rain": "DataRain",
  "aurora-curtains": "AuroraCurtains",
  "ramadan-flat": "RamadanFlat",
  "hud-radar": "HudRadar",
  honeycomb: "Honeycomb",
  "bokeh-field": "BokehField",
  "ripple-rings": "RippleRings",
  starfield: "Starfield",
  "kaleido-mandala": "KaleidoMandala",
  "neon-lines": "NeonLines",
};

/** Default seed per template (used when rendering without props). */
export const TEMPLATE_DEFAULT_SEEDS: Record<TemplateId, number> = {
  "data-rain": 101,
  "aurora-curtains": 202,
  "ramadan-flat": 303,
  "hud-radar": 404,
  honeycomb: 505,
  "bokeh-field": 606,
  "ripple-rings": 707,
  starfield: 808,
  "kaleido-mandala": 909,
  "neon-lines": 1010,
};
