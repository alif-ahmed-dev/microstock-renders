// PIXI MINIMAL — isolation probe (video self-upgrade, Dec 1 2026).
//
// The full MarblePixi probe HUNG at frame 0 (see MarbleOnly.tsx header).
// This composition is the smallest possible PixiJS scene in Remotion:
// one Application (1280x720, no antialias), one Sprite, no filters,
// no GlowFilter, no DisplacementFilter, no BlurFilter. If it renders,
// PixiJS WebGL itself works in Remotion on GitHub and the hang is in the
// full scene (filters / 1760x1080 antialiased context / per-frame app
// creation). If it hangs too, PixiJS WebGL in Remotion on GitHub is broken
// and the PixiJS layer stack must be replaced (e.g. pre-rendered PNG
// layers animated with CSS transforms).
import React, { useEffect, useRef } from 'react';
import { AbsoluteFill, continueRender, delayRender, useCurrentFrame } from 'remotion';
import * as PIXI from 'pixi.js';

function softDisc(size: number): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d')!;
  const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grad.addColorStop(0, 'rgba(255,220,130,1)');
  grad.addColorStop(1, 'rgba(212,160,23,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, size, size);
  return c;
}

export const PixiMinimal: React.FC = () => {
  const frame = useCurrentFrame();
  const host = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = host.current;
    if (!el) return;
    const handle = delayRender();
    const app = new PIXI.Application({
      width: 1280,
      height: 720,
      backgroundAlpha: 0,
      antialias: false,
    });
    el.appendChild(app.view as unknown as Node);
    const sp = new PIXI.Sprite(PIXI.Texture.from(softDisc(220)));
    sp.anchor.set(0.5);
    sp.x = 640 + 200 * Math.sin((2 * Math.PI * frame) / 900);
    sp.y = 360 + 120 * Math.cos((2 * Math.PI * frame) / 900);
    app.stage.addChild(sp);
    app.renderer.render(app.stage);
    continueRender(handle);
    return () => app.destroy(true, { children: true, texture: true });
  }, [frame]);

  return (
    <AbsoluteFill style={{ background: '#000000', overflow: 'hidden' }}>
      <div
        ref={host}
        style={{ position: 'absolute', left: 0, top: 0, width: 1280, height: 720 }}
      />
    </AbsoluteFill>
  );
};
