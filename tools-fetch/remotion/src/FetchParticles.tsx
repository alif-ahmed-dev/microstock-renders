/**
 * FetchParticles — tsParticles (MIT, v4.6.0) determinism test.
 *
 * Question: can tsParticles drive a particle scene frame-by-frame inside
 * Remotion? The library is real-time (requestAnimationFrame) by design:
 * Container.play()/pause() exist and Container.draw() renders one frame,
 * but the simulation advances on wall-clock delta. This test drives it the
 * only way the API allows — autoPlay:false, one draw() per Remotion frame —
 * and then MEASURES determinism: the workflow renders the f450 still twice
 * and compares md5. If the two stills differ, tsParticles is NOT
 * frame-deterministic in Remotion and the verdict is DROP for rendering
 * (keep as a preset/design reference only).
 */
import React, { useEffect, useRef } from "react";
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  useCurrentFrame,
} from "remotion";
import { tsParticles } from "@tsparticles/engine";
import { loadFull } from "tsparticles";
import type { Container } from "@tsparticles/engine";

const OPTIONS = {
  autoPlay: false,
  fpsLimit: 60,
  detectRetina: false,
  pauseOnBlur: false,
  pauseOnOutsideViewport: false,
  background: { color: { value: "transparent" } },
  particles: {
    number: { value: 120 },
    color: { value: ["#fbbf24", "#f59e0b", "#fef3c7"] },
    shape: { type: "circle" },
    opacity: { value: 0.9 },
    size: { value: { min: 2, max: 5 } },
    move: {
      enable: true,
      speed: 1.5,
      direction: "none" as const,
      random: true,
      straight: false,
      outModes: { default: "bounce" as const },
    },
    links: { enable: false },
  },
};

export const FetchParticles: React.FC = () => {
  const frame = useCurrentFrame();
  const containerRef = useRef<Container | null>(null);

  useEffect(() => {
    const handle = delayRender("tsparticles-load");
    (async () => {
      try {
        await loadFull(tsParticles);
        const container = await tsParticles.load({
          id: "fetch-tsparticles",
          options: OPTIONS,
        });
        if (container) {
          containerRef.current = container;
          container.pause();
        }
      } catch {
        /* load failed — stills will show it */
      }
      continueRender(handle);
    })();
    return () => {
      containerRef.current?.destroy();
      containerRef.current = null;
    };
  }, []);

  // Best-effort frame drive: one draw() per Remotion frame.
  if (containerRef.current) {
    try {
      (containerRef.current as unknown as { draw: () => void }).draw();
    } catch {
      /* draw() unavailable — stills will show it */
    }
  }

  return (
    <AbsoluteFill style={{ background: "#000000" }}>
      <div
        id="fetch-tsparticles"
        style={{ position: "absolute", inset: 0 }}
        data-frame={frame}
      />
    </AbsoluteFill>
  );
};
