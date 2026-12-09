import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * RamadanFlat v2 — REBUILT Dec 9, 2026 after the user rejected v1
 * ("flat art very bad", "nobody would buy these").
 *
 * REFERENCE STUDY (Adobe Stock top result #1913050095 — "Ramadan Mubarak
 * Motion Background with Hanging Lanterns and Stars", gold + teal, dark
 * elegant night): what makes it work —
 *  - HERO is one large pointed (ogee) ARCH frame in gold, centre, with
 *    EMPTY dark interior = copy space. One hero + lots of breathing room.
 *  - Lanterns are SMALL, slender classic fanoos (domed cap, narrow body,
 *    arched glass panels, pointed bottom finial), hanging from thin chains
 *    at varied heights on the LEFT — never giant.
 *  - Crescent is SMALL and SLIM, gold, hanging at left — never a giant
 *    hero crescent.
 *  - Stars are small 8-point outline stars, sparse, upper right.
 *  - Palette: deep dark TEAL wall + rich GOLD only (2 hues). Thin gold
 *    floor line. Double-line arch (outer frame + inner recessed arch).
 * v1 failed on all of this: giant crescent + 3 big blocky lanterns +
 * flat skyline = no hierarchy, no breathing space; lanterns were rounded
 * rectangles with a diamond finial; crescent had a muddy olive disc
 * (glow blob behind the mask cut — REMOVED in v2, glow is now a tight
 * drop-shadow on the crescent itself only).
 *
 * Loop rules: every value is a pure function of p = frame / 600.
 * 10 s, 1280x720, 60 fps, 600 frames.
 */

const mulberry32 = (seed: number) => {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

type Star = { x: number; y: number; r: number; k: number; phase: number };
type Lantern = { x: number; w: number; h: number; chain: number; k: number; phase: number };

const buildStars = (): Star[] => {
  const rand = mulberry32(31337);
  const stars: Star[] = [];
  // Sparse, mostly upper right (like the reference) + a few on the left.
  const spots: Array<[number, number]> = [
    [980, 90], [1090, 130], [1180, 80], [1030, 210], [1150, 250],
    [960, 320], [1220, 170], [1080, 330], [340, 420], [140, 330],
    [520, 90], [700, 70], [1240, 420], [60, 480], [900, 60],
  ];
  spots.forEach(([x, y], i) => {
    stars.push({
      x,
      y,
      r: 5 + rand() * 8,
      k: 1 + Math.floor(rand() * 3),
      phase: rand() * Math.PI * 2,
    });
  });
  for (let i = 0; i < 25; i++) {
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

// Small, slender fanoos on the LEFT, varied heights (reference layout).
const LANTERNS: Lantern[] = [
  { x: 150, w: 52, h: 100, chain: 56, k: 1, phase: 0 },
  { x: 255, w: 42, h: 82, chain: 140, k: 1, phase: 2.1 },
  { x: 72, w: 38, h: 74, chain: 110, k: 2, phase: 4.2 },
];

const STARS = buildStars();

/** Proper small fanoos lantern as SVG: ring, domed cap, arched windows, finial. */
const Fanoos = ({ w, h, glow }: { w: number; h: number; glow: number }) => (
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
    {/* Hanging ring */}
    <circle cx="30" cy="5" r="3.5" fill="none" stroke="#FFD21A" strokeWidth="2" />
    {/* Domed cap */}
    <path d="M16,26 Q30,6 44,26 Z" fill="url(#fanoosGold)" />
    {/* Cap band */}
    <rect x="14" y="26" width="32" height="6" rx="2" fill="#C88A00" />
    {/* Body */}
    <path
      d="M14,32 L46,32 L46,80 Q46,90 36,90 L24,90 Q14,90 14,80 Z"
      fill="url(#fanoosGold)"
    />
    {/* Pointed-arch windows — bright warm core */}
    <path d="M18,68 L18,46 Q18,40 21,36 Q24,40 24,46 L24,68 Z" fill="#FFF6C8" />
    <path d="M27,68 L27,46 Q27,40 30,36 Q33,40 33,46 L33,68 Z" fill="#FFF6C8" />
    <path d="M36,68 L36,46 Q36,40 39,36 Q42,40 42,46 L42,68 Z" fill="#FFF6C8" />
    {/* Ribs between windows */}
    <line x1="25.5" y1="34" x2="25.5" y2="88" stroke="rgba(140,80,0,0.5)" strokeWidth="1.2" />
    <line x1="34.5" y1="34" x2="34.5" y2="88" stroke="rgba(140,80,0,0.5)" strokeWidth="1.2" />
    {/* Bottom finial */}
    <polygon points="30,90 34,97 30,104 26,97" fill="#F5A300" />
    <circle cx="30" cy="109" r="2.5" fill="#FFD21A" />
  </svg>
);

/** Slim crescent — tight drop-shadow glow ONLY, no background blob (v1 defect). */
const Crescent = ({ size, glow }: { size: number; glow: number }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 120 120"
    style={{ filter: `drop-shadow(0 0 ${12 * glow}px rgba(255,194,26,0.85))` }}
  >
    <defs>
      <mask id="crescentCut2">
        <rect width="120" height="120" fill="white" />
        <circle cx="78" cy="46" r="37" fill="black" />
      </mask>
      <radialGradient id="goldGrad2" cx="38%" cy="38%" r="75%">
        <stop offset="0%" stopColor="#FFE066" />
        <stop offset="55%" stopColor="#FFC21A" />
        <stop offset="100%" stopColor="#F5A300" />
      </radialGradient>
    </defs>
    <circle cx="60" cy="60" r="40" fill="url(#goldGrad2)" mask="url(#crescentCut2)" />
  </svg>
);

/** Eight-pointed star (two rotated squares). */
const EightStar = ({ size, glow }: { size: number; glow: number }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 100 100"
    style={{ filter: `drop-shadow(0 0 ${8 * glow}px rgba(255,210,26,0.9))` }}
  >
    <polygon points="50,2 60,40 98,50 60,60 50,98 40,60 2,50 40,40" fill="#FFD21A" />
    <polygon
      points="50,14 57,43 86,50 57,57 50,86 43,57 14,50 43,43"
      fill="#FFF6C8"
    />
  </svg>
);

/** Four-point sparkle star. */
const Sparkle = ({ size, glow }: { size: number; glow: number }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 100 100"
    style={{ filter: `drop-shadow(0 0 ${8 * glow}px rgba(255,233,168,0.9))` }}
  >
    <polygon points="50,0 62,38 100,50 62,62 50,100 38,62 0,50 38,38" fill="#FFE9A8" />
  </svg>
);

export const RamadanFlat: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / durationInFrames;

  const crescentGlow = 0.92 + 0.08 * Math.cos(2 * Math.PI * 2 * p);
  const lanternGlow = 0.85 + 0.15 * Math.sin(2 * Math.PI * p + 1.2);
  // Arch inner glow breathes very gently (whole cycles).
  const archGlow = 0.9 + 0.1 * Math.sin(2 * Math.PI * p);
  // Faint glow behind the arch drifts slowly (whole-cycle circle) — keeps
  // the background alive without any haze band.
  const haloX = Math.cos(2 * Math.PI * p) * 40;
  const haloY = Math.sin(2 * Math.PI * p) * 24;

  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(180deg, #0D3636 0%, #082830 55%, #06222C 100%)",
        overflow: "hidden",
      }}
    >
      {/* LAYER 0 — faint drifting halo behind the arch (moving background) */}
      <div
        style={{
          position: "absolute",
          left: 340 + haloX,
          top: 60 + haloY,
          width: 640,
          height: 560,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(0,181,140,0.10) 0%, rgba(0,181,140,0.04) 50%, rgba(0,0,0,0) 70%)",
          filter: "blur(50px)",
        }}
      />

      {/* LAYER 1 — HERO: large pointed arch, double line, empty dark interior */}
      <svg
        width={1280}
        height={720}
        viewBox="0 0 1280 720"
        style={{ position: "absolute", left: 0, top: 0 }}
      >
        <path
          d="M380,652 L380,330 C380,190 490,110 640,64 C790,110 900,190 900,330 L900,652"
          fill="rgba(4,26,30,0.45)"
          stroke="#FFD21A"
          strokeWidth="7"
          strokeLinejoin="round"
        />
        <path
          d="M406,652 L406,336 C406,206 505,132 640,90 C775,132 874,206 874,336 L874,652"
          fill="none"
          stroke={`rgba(255,210,26,${0.75 * archGlow + 0.1})`}
          strokeWidth="3"
        />
        {/* Thin gold floor line */}
        <rect x="0" y="650" width="1280" height="3" fill="#FFD21A" opacity="0.9" />
        <rect x="0" y="653" width="1280" height="14" fill="rgba(255,210,26,0.08)" />
      </svg>

      {/* LAYER 2 — twinkling stars (sparse, mostly upper right) */}
      {STARS.map((s, i) => {
        const tw = 0.25 + 0.75 * Math.abs(Math.sin(2 * Math.PI * s.k * p + s.phase));
        return (
          <div
            key={`st-${i}`}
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

      {/* LAYER 3 — small slim crescent (left, hanging) + 8-point stars */}
      <div style={{ position: "absolute", left: 270, top: 150, opacity: crescentGlow }}>
        <Crescent size={110} glow={crescentGlow} />
      </div>
      <div style={{ position: "absolute", left: 1050, top: 300, opacity: crescentGlow }}>
        <EightStar size={40} glow={crescentGlow} />
      </div>
      <div style={{ position: "absolute", left: 990, top: 180 }}>
        <Sparkle size={26} glow={0.9} />
      </div>
      <div style={{ position: "absolute", left: 1160, top: 330 }}>
        <Sparkle size={20} glow={0.8} />
      </div>

      {/* LAYER 4 — small swinging fanoos lanterns (left side) */}
      {LANTERNS.map((L, i) => {
        const swing = Math.sin(2 * Math.PI * L.k * p + L.phase) * 3;
        return (
          <div
            key={`ln-${i}`}
            style={{
              position: "absolute",
              left: L.x - L.w / 2,
              top: 0,
              width: L.w,
              transformOrigin: "50% 0",
              transform: `rotate(${swing}deg)`,
            }}
          >
            {/* Thin chain */}
            <div
              style={{
                width: 2,
                height: L.chain,
                margin: "0 auto",
                backgroundColor: "rgba(255,210,26,0.9)",
              }}
            />
            <Fanoos w={L.w} h={L.h} glow={lanternGlow} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
