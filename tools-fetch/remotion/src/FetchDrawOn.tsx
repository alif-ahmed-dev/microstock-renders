/**
 * FetchDrawOn — Vivus (MIT, v0.4.6) draw-on test.
 *
 * Question: can Vivus drive an SVG stroke draw-on frame-by-frame inside
 * Remotion? Vivus exposes setFrameProgress(0..1) (used for scroll-driven
 * animation). This test drives it with progress = draw in the first half,
 * erase in the second half (progress 0 at both loop ends — loop-safe).
 * Subject: an 8-point star outline, gold stroke, no fill. No text.
 * If setFrameProgress does not exist at runtime, the star stays invisible
 * in every still — that is the failure signal.
 */
import React, { useEffect, useRef } from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import Vivus from "vivus";

const FRAMES = 900;

// 8-point star outline: 16 vertices, outer R=200, inner R=90.
const starPath = (() => {
  const pts: string[] = [];
  for (let i = 0; i < 16; i++) {
    const r = i % 2 === 0 ? 200 : 90;
    const a = (i / 16) * Math.PI * 2 - Math.PI / 2;
    pts.push(`${(Math.cos(a) * r).toFixed(1)},${(Math.sin(a) * r).toFixed(1)}`);
  }
  return `M ${pts.join(" L ")} Z`;
})();

export const FetchDrawOn: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / FRAMES;
  const progress = 1 - Math.abs(2 * p - 1); // 0 -> 1 -> 0 over the loop
  const vivusRef = useRef<Vivus | null>(null);

  useEffect(() => {
    if (vivusRef.current) {
      return;
    }
    try {
      // Vivus takes an element id string (or HTMLElement, not SVGSVGElement).
      vivusRef.current = new Vivus("fetch-drawon-svg", {
        type: "sync",
        duration: 200,
        start: "manual",
      });
    } catch {
      vivusRef.current = null;
    }
  }, []);

  // Drive every render (idempotent — safe if React renders twice).
  const vivus = vivusRef.current as unknown as {
    setFrameProgress?: (progress: number) => void;
  } | null;
  if (vivus && typeof vivus.setFrameProgress === "function") {
    try {
      vivus.setFrameProgress(progress);
    } catch {
      /* ignore — stills will show it */
    }
  }

  return (
    <AbsoluteFill style={{ background: "#000000" }}>
      <div
        style={{
          position: "absolute",
          left: "50%",
          top: "50%",
          transform: "translate(-50%, -50%)",
        }}
      >
        <svg
          id="fetch-drawon-svg"
          width="600"
          height="600"
          viewBox="-300 -300 600 600"
          style={{ overflow: "visible" }}
          aria-hidden="true"
        >
          <path
            d={starPath}
            fill="none"
            stroke="#fbbf24"
            strokeWidth={6}
            strokeLinejoin="round"
          />
        </svg>
      </div>
    </AbsoluteFill>
  );
};
