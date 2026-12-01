"use client";

import {
  ShaderWarp,
  type ShaderWarpProps,
} from "./shader-warp";

// Rose Gold, gold-retuned Dec 1, 2026: the shipped preset
// (["#2a1515", "#b76e79", "#f6d1c1"]) read pink/magenta on the runner.
// Retune keeps the same warp motion, only the palette changes to warm
// golds: near-black warm brown base, classic gold mid, pale champagne
// gold highlight. No pink/magenta left in the array.
export const shaderWarpRoseGoldPreset = {
  speed: 3,
  shape: "checks",
  colors: ["#1a1206", "#d4a017", "#ffe9a8"],
  proportion: 0.5,
  softness: 1,
  distortion: 0.1,
  swirl: 0.9,
  swirlIterations: 6,
  shapeScale: 0.25,
  scale: 2,
} satisfies ShaderWarpProps;

export function ShaderWarpRoseGold({ speed = 1, ...props }: ShaderWarpProps) {
  return (
    <ShaderWarp
      {...shaderWarpRoseGoldPreset}
      {...props}
      speed={shaderWarpRoseGoldPreset.speed * speed}
    />
  );
}
