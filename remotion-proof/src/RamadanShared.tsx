/**
 * Shared Ramadan art helpers for P17–P21 (builder B, Dec 9, 2026).
 * Proper fanoos lantern (panels, cap, base, finial), clean slim crescent
 * (mask cut, NO muddy inner disc), 8-point stars, mosque silhouettes.
 * Palette: rich GOLD (#FFD21A/#FFC21A/#FFE066) + deep TEAL on dark blue.
 * Reference: Adobe Stock #1913050095 (gold + teal, dark elegant night,
 * small slim lanterns, small 8-point stars, 2 hues only).
 */

export const mulberry32 = (seed: number) => {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

export const GOLD = "#FFD21A";
export const GOLD_DEEP = "#F5A300";
export const GOLD_PALE = "#FFE9A8";

/** Proper small fanoos lantern as SVG: ring, domed cap, arched windows, finial. */
export const Fanoos = ({ w, h, glow }: { w: number; h: number; glow: number }) => (
  <svg
    width={w}
    height={h}
    viewBox="0 0 60 116"
    style={{ filter: `drop-shadow(0 0 ${10 * glow}px rgba(255,210,26,0.75))` }}
  >
    <defs>
      <linearGradient id="fanoosGold" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#FFE066" />
        <stop offset="55%" stopColor="#FFC21A" />
        <stop offset="100%" stopColor="#E08E00" />
      </linearGradient>
    </defs>
    <circle cx="30" cy="5" r="3.5" fill="none" stroke="#FFD21A" strokeWidth="2" />
    <path d="M16,26 Q30,6 44,26 Z" fill="url(#fanoosGold)" />
    <rect x="14" y="26" width="32" height="6" rx="2" fill="#C88A00" />
    <path
      d="M14,32 L46,32 L46,80 Q46,90 36,90 L24,90 Q14,90 14,80 Z"
      fill="url(#fanoosGold)"
    />
    <path d="M18,68 L18,46 Q18,40 21,36 Q24,40 24,46 L24,68 Z" fill="#FFF6C8" />
    <path d="M27,68 L27,46 Q27,40 30,36 Q33,40 33,46 L33,68 Z" fill="#FFF6C8" />
    <path d="M36,68 L36,46 Q36,40 39,36 Q42,40 42,46 L42,68 Z" fill="#FFF6C8" />
    <line x1="25.5" y1="34" x2="25.5" y2="88" stroke="rgba(140,80,0,0.5)" strokeWidth="1.2" />
    <line x1="34.5" y1="34" x2="34.5" y2="88" stroke="rgba(140,80,0,0.5)" strokeWidth="1.2" />
    <polygon points="30,90 34,97 30,104 26,97" fill="#F5A300" />
    <circle cx="30" cy="109" r="2.5" fill="#FFD21A" />
  </svg>
);

/** Slim crescent — tight drop-shadow glow ONLY, no background blob. */
export const Crescent = ({ size, glow }: { size: number; glow: number }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 120 120"
    style={{ filter: `drop-shadow(0 0 ${12 * glow}px rgba(255,194,26,0.85))` }}
  >
    <defs>
      <mask id="crescentCutB">
        <rect width="120" height="120" fill="white" />
        <circle cx="78" cy="46" r="37" fill="black" />
      </mask>
      <radialGradient id="goldGradB" cx="38%" cy="38%" r="75%">
        <stop offset="0%" stopColor="#FFE066" />
        <stop offset="55%" stopColor="#FFC21A" />
        <stop offset="100%" stopColor="#F5A300" />
      </radialGradient>
    </defs>
    <circle cx="60" cy="60" r="40" fill="url(#goldGradB)" mask="url(#crescentCutB)" />
  </svg>
);

/** Eight-pointed star (two rotated squares). */
export const EightStar = ({ size, glow }: { size: number; glow: number }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 100 100"
    style={{ filter: `drop-shadow(0 0 ${8 * glow}px rgba(255,210,26,0.9))` }}
  >
    <polygon points="50,2 60,40 98,50 60,60 50,98 40,60 2,50 40,40" fill="#FFD21A" />
    <polygon points="50,14 57,43 86,50 57,57 50,86 43,57 14,50 43,43" fill="#FFF6C8" />
  </svg>
);

/** Four-point sparkle star. */
export const Sparkle = ({ size, glow }: { size: number; glow: number }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 100 100"
    style={{ filter: `drop-shadow(0 0 ${8 * glow}px rgba(255,233,168,0.9))` }}
  >
    <polygon points="50,0 62,38 100,50 62,62 50,100 38,62 0,50 38,38" fill="#FFE9A8" />
  </svg>
);

export type TwStar = { x: number; y: number; r: number; k: number; phase: number };

export const buildTwStars = (seed: number, spots: Array<[number, number]>, dots: number): TwStar[] => {
  const rand = mulberry32(seed);
  const stars: TwStar[] = [];
  spots.forEach(([x, y]) => {
    stars.push({ x, y, r: 5 + rand() * 8, k: 1 + Math.floor(rand() * 3), phase: rand() * Math.PI * 2 });
  });
  for (let i = 0; i < dots; i++) {
    stars.push({
      x: 40 + rand() * 1200,
      y: 30 + rand() * 420,
      r: 1.2 + rand() * 2.2,
      k: 1 + Math.floor(rand() * 3),
      phase: rand() * Math.PI * 2,
    });
  }
  return stars;
};

/** Render twinkling dot stars (whole-cycle twinkle, never pops). */
export const TwinkleDots = ({ stars, p }: { stars: TwStar[]; p: number }) => (
  <>
    {stars.map((s, i) => {
      const tw = 0.25 + 0.75 * Math.abs(Math.sin(2 * Math.PI * s.k * p + s.phase));
      return (
        <div
          key={`tw-${i}`}
          style={{
            position: "absolute",
            left: s.x - s.r,
            top: s.y - s.r,
            width: s.r * 2,
            height: s.r * 2,
            borderRadius: "50%",
            backgroundColor: "#FFE9A8",
            opacity: tw,
            boxShadow: "0 0 8px 2px rgba(255,233,168,0.7)",
          }}
        />
      );
    })}
  </>
);

/** Hanging chain that fades in from the top edge (no hard clip). */
export const Chain = ({ h }: { h: number }) => (
  <div
    style={{
      width: 2,
      height: h,
      margin: "0 auto",
      background:
        "linear-gradient(180deg, rgba(255,210,26,0) 0%, rgba(255,210,26,0.9) 22px, rgba(255,210,26,0.9) 100%)",
    }}
  />
);

/** Onion dome path: cx, base y, width, height. */
const domePath = (cx: number, base: number, w: number, h: number): string =>
  `M ${cx - w / 2} ${base} ` +
  `C ${cx - w / 2} ${base - h * 0.5}, ${cx - w * 0.3} ${base - h * 0.82}, ${cx} ${base - h} ` +
  `C ${cx + w * 0.3} ${base - h * 0.82}, ${cx + w / 2} ${base - h * 0.5}, ${cx + w / 2} ${base} Z`;

/** Pointed-arch window path (x = left, y = bottom). */
const archWin = (x: number, y: number, w: number, h: number): string =>
  `M ${x} ${y} L ${x} ${y - h * 0.7} Q ${x + w / 2} ${y - h}, ${x + w} ${y - h * 0.7} L ${x + w} ${y} Z`;

const SIL = "#04242A"; // silhouette fill — darker than the teal wall
const RIM = "#FFD21A";

/**
 * Mosque silhouette, 1280x720 SVG.
 * variant "wide": low full-width skyline (P17). variant "cluster": big
 * centred dome group rising from the bottom edge (P21).
 * winOp: glowing-window opacity (flickers gently with the loop).
 */
export const MosqueSilhouette = ({
  variant,
  winOp,
}: {
  variant: "wide" | "cluster";
  winOp: number;
}) => {
  const wide = variant === "wide";
  const groundTop = wide ? 640 : 660;
  const domes = wide
    ? [
        { cx: 640, w: 260, h: 150 },
        { cx: 400, w: 150, h: 95 },
        { cx: 880, w: 150, h: 95 },
        { cx: 240, w: 100, h: 62 },
        { cx: 1040, w: 100, h: 62 },
      ]
    : [
        { cx: 640, w: 340, h: 210 },
        { cx: 400, w: 190, h: 120 },
        { cx: 880, w: 190, h: 120 },
      ];
  const minarets = wide
    ? [
        { x: 308, top: 430 },
        { x: 956, top: 430 },
      ]
    : [
        { x: 246, top: 380 },
        { x: 1018, top: 380 },
      ];
  const wins = wide
    ? [300, 360, 470, 560, 720, 810, 920, 1010, 1120]
    : [470, 540, 610, 680, 750, 820, 900];
  return (
    <svg width={1280} height={720} viewBox="0 0 1280 720" style={{ position: "absolute", left: 0, top: 0 }}>
      {/* Ground block */}
      <rect x="0" y={groundTop} width="1280" height={720 - groundTop} fill={SIL} />
      {/* Gold horizon line on the ground top edge */}
      <rect x="0" y={groundTop} width="1280" height="2.5" fill={RIM} opacity="0.85" />
      {/* Minarets (behind domes) */}
      {minarets.map((m, i) => (
        <g key={`mn-${i}`}>
          <rect x={m.x} y={m.top} width="16" height={groundTop - m.top} fill={SIL} stroke={RIM} strokeWidth="1.5" />
          <rect x={m.x - 6} y={m.top + 62} width="28" height="9" fill={SIL} stroke={RIM} strokeWidth="1.5" />
          <path
            d={domePath(m.x + 8, m.top, 22, 26)}
            fill={SIL}
            stroke={RIM}
            strokeWidth="1.5"
          />
          <line x1={m.x + 8} y1={m.top - 26} x2={m.x + 8} y2={m.top - 44} stroke={RIM} strokeWidth="2" />
          <circle cx={m.x + 8} cy={m.top - 48} r="3.5" fill={RIM} />
        </g>
      ))}
      {/* Domes + drums + finials */}
      {domes.map((d, i) => {
        const drumTop = groundTop - 34;
        const domeBase = drumTop;
        return (
          <g key={`dm-${i}`}>
            <rect x={d.cx - d.w * 0.32} y={drumTop} width={d.w * 0.64} height={groundTop - drumTop} fill={SIL} />
            <path d={domePath(d.cx, domeBase, d.w, d.h)} fill={SIL} stroke={RIM} strokeWidth="2.5" />
            <line
              x1={d.cx}
              y1={domeBase - d.h}
              x2={d.cx}
              y2={domeBase - d.h - 26}
              stroke={RIM}
              strokeWidth="2.5"
            />
            <circle cx={d.cx} cy={domeBase - d.h - 30} r="4" fill={RIM} />
            <path
              d={archWin(d.cx - 6, groundTop - 2, 12, 26)}
              fill="#FFE9A8"
              opacity={winOp}
            />
          </g>
        );
      })}
      {/* Glowing arched windows along the ground block */}
      {wins.map((x, i) => (
        <path key={`wn-${i}`} d={archWin(x, 718, 14, 34)} fill="#FFE9A8" opacity={winOp * 0.9} />
      ))}
    </svg>
  );
};
