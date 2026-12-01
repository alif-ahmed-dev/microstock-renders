// MARBLE ONLY — isolation probe (video self-upgrade, Dec 1 2026).
//
// The full MarblePixi probe HUNG: "Rendered 0/3", PixiJS GlowFilter
// deprecation warning from createPixiScene, then silence for 7.5 min
// (run 46690284091, cancelled) — and the orphan run 46685056040 hung the
// same way for 36 min. No frame ever completed, no error, no timeout.
// This composition removes PixiJS ENTIRELY: if it renders, the marble +
// Remotion path is proven and PixiJS is the hang. If it hangs too, the
// problem is in the marble canvas / Remotion path itself.
import React, { useEffect, useRef } from 'react';
import { AbsoluteFill, continueRender, delayRender, useCurrentFrame } from 'remotion';
import { MARBLE_H, MARBLE_W, drawMarbleFrame } from './lib/marbleCanvas';

export const MarbleOnly: React.FC = () => {
  const frame = useCurrentFrame();
  const marbleRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const marbleCanvas = marbleRef.current;
    if (!marbleCanvas) return;
    const handle = delayRender();
    drawMarbleFrame(marbleCanvas, frame);
    continueRender(handle);
  }, [frame]);

  return (
    <AbsoluteFill style={{ background: '#000000', overflow: 'hidden' }}>
      <canvas
        ref={marbleRef}
        width={MARBLE_W}
        height={MARBLE_H}
        style={{
          position: 'absolute',
          left: 0,
          top: 0,
          width: 1280,
          height: 720,
        }}
      />
    </AbsoluteFill>
  );
};
