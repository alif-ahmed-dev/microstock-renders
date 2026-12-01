#!/usr/bin/env python3
"""Generate the HyperFrames test composition (deterministic, no random at render time).

Scene: golden mandala pulse on pure black, 15s, 1280x720, 60fps, seamless loop.
Layers:
  1. back  — 36 gold dust dots, twinkling (3 cycles per loop, fixed phases)
  2. hero  — SVG 12-point star mandala + orbit ring, rotating 360 deg/loop,
             scale pulse x3 per loop, glowing core, drop-shadow glow pulse
  3. front — 7 soft bokeh discs drifting on sine paths (whole cycles), opacity pulse
All animation is a pure function of timeline time: whole cycles only, ends == starts.
"""
import math, random

W, H, DUR = 1280, 720, 15
rng = random.Random(20261201)  # fixed seed -> identical HTML every run

# ---- dust dots (back layer) ----
dust = []
for i in range(36):
    x = rng.uniform(20, W - 20)
    y = rng.uniform(20, H - 20)
    r = rng.uniform(1.5, 4.5)
    hue = rng.choice(["#ffd76a", "#f5c542", "#fff2b0", "#e8a93c"])
    base = round(rng.uniform(0.25, 0.6), 2)
    peak = round(rng.uniform(0.85, 1.0), 2)
    cycles = rng.choice([3, 5])
    dust.append((i, x, y, r, hue, base, peak, cycles))

# ---- bokeh discs (front layer) ----
bokeh = []
for i in range(7):
    x = rng.uniform(80, W - 80)
    y = rng.uniform(60, H - 60)
    d = rng.uniform(60, 170)
    amp = rng.uniform(25, 70) * rng.choice([-1, 1])
    dur = DUR / rng.choice([1, 2])  # whole cycles: 1 or 2 round trips per loop
    peak = round(rng.uniform(0.35, 0.6), 2)
    bokeh.append((i, x, y, d, amp, dur, peak))

def dust_div(d):
    i, x, y, r, hue, base, peak, cycles = d
    return (f'<div id="dust{i}" class="clip dust" data-start="0" data-duration="{DUR}" '
            f'style="left:{x:.0f}px;top:{y:.0f}px;width:{r*2:.1f}px;height:{r*2:.1f}px;'
            f'background:{hue};opacity:{base}"></div>')

def bokeh_div(b):
    i, x, y, d, amp, dur, peak = b
    return (f'<div id="bok{i}" class="clip bokeh" data-start="0" data-duration="{DUR}" '
            f'style="left:{x:.0f}px;top:{y:.0f}px;width:{d:.0f}px;height:{d:.0f}px;'
            f'opacity:{peak}"></div>')

# ---- mandala SVG (12-point star + rings) ----
def star_points(cx, cy, r_out, r_in, n=12):
    pts = []
    for k in range(2 * n):
        r = r_out if k % 2 == 0 else r_in
        a = math.pi * k / n - math.pi / 2
        pts.append(f"{cx + r*math.cos(a):.1f},{cy + r*math.sin(a):.1f}")
    return " ".join(pts)

SVG_SIZE = 640
C = SVG_SIZE / 2
star_outer = star_points(C, C, 300, 235)
star_inner = star_points(C, C, 205, 150)

html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1280, height=720" />
    <script src="assets/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1280px; height: 720px; overflow: hidden; background: #000; }}
      #root {{ width: 100%; height: 100%; position: relative; background: #000; overflow: hidden; }}
      .dust {{ position: absolute; border-radius: 50%; z-index: 1; }}
      #heroWrap {{ position: absolute; left: 320px; top: 40px; width: 640px; height: 640px; z-index: 2; }}
      #heroSpin, #heroPulse {{ width: 100%; height: 100%; }}
      #core {{ position: absolute; left: 50%; top: 50%; width: 120px; height: 120px;
               margin-left: -60px; margin-top: -60px; border-radius: 50%;
               background: radial-gradient(circle, #fff6c8 0%, #ffd76a 45%, rgba(245,197,66,0.25) 70%, rgba(245,197,66,0) 100%);
               z-index: 3; }}
      .bokeh {{ position: absolute; border-radius: 50%; z-index: 4;
               background: radial-gradient(circle, rgba(255,205,90,0.55) 0%, rgba(255,180,40,0.14) 55%, rgba(255,180,40,0) 72%); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="15"
         data-width="1280" data-height="720" data-fps="60">
      {''.join(dust_div(d) for d in dust)}
      <div id="heroWrap" class="clip" data-start="0" data-duration="15">
        <div id="heroSpin">
          <div id="heroPulse">
            <svg width="640" height="640" viewBox="0 0 640 640">
              <circle cx="{C}" cy="{C}" r="312" fill="none" stroke="#f5c542" stroke-width="3" opacity="0.9"/>
              <circle cx="{C}" cy="{C}" r="262" fill="none" stroke="#ffd76a" stroke-width="2" opacity="0.7"/>
              <polygon points="{star_outer}" fill="none" stroke="#ffd76a" stroke-width="4" stroke-linejoin="round"/>
              <polygon points="{star_inner}" fill="rgba(245,197,66,0.10)" stroke="#f5c542" stroke-width="3" stroke-linejoin="round"/>
              <circle cx="{C}" cy="{C}" r="118" fill="none" stroke="#fff2b0" stroke-width="2.5" opacity="0.85"/>
            </svg>
          </div>
        </div>
        <div id="core"></div>
      </div>
      {''.join(bokeh_div(b) for b in bokeh)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      // HERO: one full rotation per loop (linear), 3 scale pulses per loop (yoyo, ends at 1.0)
      tl.fromTo("#heroSpin", {{ rotation: 0 }}, {{ rotation: 360, duration: 15, ease: "none" }}, 0);
      tl.fromTo("#heroPulse", {{ scale: 1 }}, {{ scale: 1.08, duration: 2.5, ease: "sine.inOut", repeat: 5, yoyo: true }}, 0);
      // CORE: brightness pulse, 3 cycles, ends at start
      tl.fromTo("#core", {{ opacity: 0.75, scale: 0.94 }}, {{ opacity: 1, scale: 1.06, duration: 2.5, ease: "sine.inOut", repeat: 5, yoyo: true }}, 0);
      // HERO GLOW: drop-shadow pulse, 3 cycles
      tl.fromTo("#heroWrap", {{ filter: "drop-shadow(0 0 10px rgba(255,190,60,0.45))" }},
                {{ filter: "drop-shadow(0 0 26px rgba(255,205,95,0.85))", duration: 2.5, ease: "sine.inOut", repeat: 5, yoyo: true }}, 0);
      // DUST: twinkle, whole cycles per loop (3 or 5), fixed per-dot phase via delay
"""
for (i, x, y, r, hue, base, peak, cycles) in dust:
    dur = DUR / (cycles * 2)  # one up-down pair per half-cycle; repeat makes whole cycles
    reps = cycles * 2 - 1
    html += (f'      tl.fromTo("#dust{i}", {{ opacity: {base} }}, {{ opacity: {peak}, duration: {dur}, '
             f'ease: "sine.inOut", repeat: {reps}, yoyo: true }}, 0);\n')

html += """      // BOKEH: slow sine drift (returns to start) + opacity pulse, whole cycles
"""
for (i, x, y, d, amp, dur, peak) in bokeh:
    # drift: x 0 -> amp -> 0 over `dur` seconds, repeated to fill 15s (dur divides 15)
    reps = int(round(DUR / dur)) - 1
    html += (f'      tl.fromTo("#bok{i}", {{ x: 0, opacity: {peak} }}, '
             f'{{ x: {amp:.0f}, duration: {dur / 2}, ease: "sine.inOut", repeat: {reps * 2 + 1}, yoyo: true }}, 0);\n')

html += """      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""

out = "/home/hatch/workspace/your_files/code-batch4/hf-test/index.html"
with open(out, "w") as f:
    f.write(html)
print(f"wrote {out} ({len(html)} bytes)")
