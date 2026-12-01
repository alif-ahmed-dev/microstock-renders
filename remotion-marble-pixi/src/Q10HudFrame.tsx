import { AbsoluteFill, useCurrentFrame } from "remotion";

/**
 * Q10HudFrame — HUD frame perimeter (Remotion, 2D only).
 *
 * Buyer: tech / gaming YouTubers. Job: futuristic frame overlay for
 * intros & presentations — a YouTuber lays this over their intro
 * footage so the picture sits inside a glowing tech frame while the
 * centre stays empty for their title.
 *
 * CYCLE loop. PULSE: one full perimeter lap per loop — 4 bright
 * segments travel the whole frame outline and return to their start
 * points (symmetric return) — + the hero panel breathing with
 * 2 cycles per loop (full glow at frame 0 = loop peak). ROUND 3 —
 * warped loop phase u = p + 0.06*sin(4*pi*p): the lap, the panel
 * breath and the tick twinkles all run on u, so the motion speeds up
 * and slows down twice per loop. N4: brightness gate EXEMPT (dim HUD
 * texture — do not brighten); focal gate NOT APPLICABLE (centre is
 * empty copy space by design — do not fill it). If breathe still
 * fails, report honestly — do not force it. Every motion completes
 * a whole number of cycles per loop, so frame 900 = frame 0.
 *
 * One hero panel (top centre, double outline) + double frame outline
 * + 4 travelling segments + accent ticks (3 in the panel, 2 on the
 * side edges). Centre is EMPTY copy space. NOT gauges (batch-4 #11);
 * the travelling segments are plain light bars on the perimeter, not
 * tracer-light copies.
 *
 * Gold only (hue 27-60). 15 s, 1280x720, 60 fps, 900 frames. Pure
 * black ground; the frame sits at x 90..1190, y 70..650, so every lit
 * element is >= 80 px from the corners.
 */

const N = 900; // frames per loop
const W = 1280;
const H = 720;
const X0 = 90;
const Y0 = 70;
const FW = 1100; // frame width  (90..1190)
const FH = 580; // frame height (70..650)
const PERIM = 2 * (FW + FH); // 3360 px
const SEG_LEN = 200; // travelling segment length (px)
const SEG_GAP = PERIM / 4; // 840 px between segments
const PANEL_CX = 640;
const PANEL_Y = 92;
const PANEL_W = 460;
const PANEL_H = 58;

// Point on the frame perimeter at distance d (clockwise from top-left).
const pointAt = (d: number): [number, number] => {
  const dd = (((d % PERIM) + PERIM) % PERIM);
  if (dd < FW) {
    return [X0 + dd, Y0];
  }
  if (dd < FW + FH) {
    return [X0 + FW, Y0 + (dd - FW)];
  }
  if (dd < 2 * FW + FH) {
    return [X0 + FW - (dd - FW - FH), Y0 + FH];
  }
  return [X0, Y0 + FH - (dd - 2 * FW - FH)];
};

// Polyline points along the perimeter from distance d0, length len.
const segmentPoints = (d0: number, len: number): string => {
  const pts: string[] = [];
  const steps = 10;
  for (let s = 0; s <= steps; s++) {
    const [x, y] = pointAt(d0 + (len * s) / steps);
    pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
  }
  return pts.join(" ");
};

export const Q10HudFrame: React.FC = () => {
  const frame = useCurrentFrame();
  const p = frame / N; // loop phase 0..1
  // ROUND 3 — warped loop phase (see Q1 v3): the perimeter lap, the
  // panel breath and the tick twinkles all run on u. N4: brightness
  // gate EXEMPT (dim HUD texture — do not brighten); focal gate NOT
  // APPLICABLE (centre is empty copy space by design — do not fill
  // it). If breathe still fails, report honestly — do not force it.
  const u = p + 0.06 * Math.sin(4 * Math.PI * p);
  // One full perimeter lap per loop: segments advance PERIM px.
  const lap = u * PERIM;
  // Hero panel breath: 2 cycles per loop, full glow at frame 0.
  const breath = 0.55 + 0.45 * Math.cos(4 * Math.PI * u);
  const panelScale = 1 + 0.02 * Math.cos(4 * Math.PI * u);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <svg width={W} height={H} viewBox="0 0 1280 720" style={{ display: "block" }}>
        <defs>
          <linearGradient id="q10PanelGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#FFC832" stopOpacity="0.25" />
            <stop offset="50%" stopColor="#FFE9A8" stopOpacity="0.45" />
            <stop offset="100%" stopColor="#FFC832" stopOpacity="0.25" />
          </linearGradient>
          <radialGradient id="q10PanelGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#FFC832" stopOpacity="0.6" />
            <stop offset="100%" stopColor="#FFC832" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* LAYER 0 — double frame outline (outer bright, inner fine) */}
        <rect x={X0} y={Y0} width={FW} height={FH} fill="none" stroke="#FFD700" strokeWidth={6} opacity={0.95} />
        <rect x={X0 + 16} y={Y0 + 16} width={FW - 32} height={FH - 32} fill="none" stroke="#C89000" strokeWidth={3} opacity={0.85} />
        {/* Faint dashed echo outline — second static layer for depth */}
        <rect
          x={X0 + 32}
          y={Y0 + 32}
          width={FW - 64}
          height={FH - 64}
          fill="none"
          stroke="#FFC832"
          strokeWidth={2}
          strokeDasharray="3 12"
          opacity={0.5}
        />

        {/* Corner brackets: thick gold L's straddling each corner */}
        {[
          `M ${X0 + 52} ${Y0} H ${X0} V ${Y0 + 52}`,
          `M ${X0 + FW - 52} ${Y0} H ${X0 + FW} V ${Y0 + 52}`,
          `M ${X0 + 52} ${Y0 + FH} H ${X0} V ${Y0 + FH - 52}`,
          `M ${X0 + FW - 52} ${Y0 + FH} H ${X0 + FW} V ${Y0 + FH - 52}`,
        ].map((d, i) => (
          <path key={`cb-${i}`} d={d} fill="none" stroke="#FFE9A8" strokeWidth={8} strokeLinecap="round" />
        ))}

        {/* LAYER 1 — hero panel, top centre: double outline + breathing glow */}
        <g transform={`translate(${PANEL_CX} ${PANEL_Y + PANEL_H / 2}) scale(${panelScale.toFixed(4)}) translate(${-PANEL_CX} ${-(PANEL_Y + PANEL_H / 2)})`}>
          <rect
            x={PANEL_CX - PANEL_W / 2 - 22}
            y={PANEL_Y - 18}
            width={PANEL_W + 44}
            height={PANEL_H + 36}
            fill="url(#q10PanelGlow)"
            opacity={breath}
          />
          <rect
            x={PANEL_CX - PANEL_W / 2}
            y={PANEL_Y}
            width={PANEL_W}
            height={PANEL_H}
            fill="url(#q10PanelGrad)"
            stroke="#FFD700"
            strokeWidth={3.5}
          />
          <rect
            x={PANEL_CX - PANEL_W / 2 + 7}
            y={PANEL_Y + 7}
            width={PANEL_W - 14}
            height={PANEL_H - 14}
            fill="none"
            stroke="#FFE9A8"
            strokeWidth={1.5}
            opacity={0.9}
          />
          {/* 3 accent ticks inside the panel: small diamonds, pulsing
              in turn with whole cycles per loop */}
          {[PANEL_CX - 120, PANEL_CX, PANEL_CX + 120].map((x, i) => {
            const tw = 0.55 + 0.45 * Math.sin(4 * Math.PI * u + (i * 2 * Math.PI) / 3);
            return (
              <polygon
                key={`pt-${i}`}
                points={`0,-12 12,0 0,12 -12,0`}
                fill="#FFF3C4"
                opacity={tw}
                transform={`translate(${x} ${PANEL_Y + PANEL_H / 2})`}
              />
            );
          })}
        </g>

        {/* 2 accent ticks on the side edges (mid-height diamonds) */}
        {[0, 1].map((i) => {
          const x = i === 0 ? X0 : X0 + FW;
          const tw = 0.5 + 0.5 * Math.sin(4 * Math.PI * u + i * Math.PI);
          return (
            <polygon
              key={`st-${i}`}
              points={`0,-14 14,0 0,14 -14,0`}
              fill="#FFE9A8"
              opacity={tw}
              transform={`translate(${x} ${Y0 + FH / 2})`}
            />
          );
        })}

        {/* LAYER 2 — dim echo segments trailing the bright ones (second
            moving layer) */}
        {[0, 1, 2, 3].map((k) => {
          const d0 = lap + k * SEG_GAP - 220;
          return (
            <polyline
              key={`ec-${k}`}
              points={segmentPoints(d0, 140)}
              fill="none"
              stroke="#FFC832"
              strokeWidth={6}
              strokeLinecap="round"
              opacity={0.35}
            />
          );
        })}

        {/* LAYER 3 — 4 bright segments travelling the perimeter, one
            full lap per loop (white-hot core + tight gold halo) */}
        {[0, 1, 2, 3].map((k) => {
          const d0 = lap + k * SEG_GAP;
          const pts = segmentPoints(d0, SEG_LEN);
          return (
            <g key={`sg-${k}`}>
              <polyline points={pts} fill="none" stroke="#FFC832" strokeWidth={16} strokeLinecap="round" opacity={0.35} />
              <polyline points={pts} fill="none" stroke="#FFF3C4" strokeWidth={8} strokeLinecap="round" />
            </g>
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};
