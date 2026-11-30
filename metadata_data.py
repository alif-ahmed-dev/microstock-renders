#!/usr/bin/env python3
"""
Per-video metadata for code-batch4 (20 NEW videos: 11 true-3D + 9 2D).

Final list after saturation research + on-site verification (niche_research.md,
verification.md, replacements.md). All counts verified on Adobe Stock video
search pages, 29 Nov 2026. All videos code-rendered — NO AI tick anywhere,
no AI terms in any metadata.

Rules enforced by build_csvs.py (validated there):
- title: <= 70 chars (satisfies Adobe CSV advice <70, Pond5 80, Dreamstime
  115, Alamy 150, 123RF/Shutterstock/iStock 200).
- description: 1-2 sentences, <= 150 chars (satisfies Shutterstock CSV 200,
  123RF 180, Alamy caption 150, Pond5 500, Dreamstime/iStock 1000).
- keywords: ordered most important first, <= 40 terms (satisfies 123RF 40,
  Adobe 49, Shutterstock 7-50, Pond5/Dreamstime/Alamy 5-50; iStock/Getty
  uses a controlled vocabulary — terms here are common controlled terms,
  verify in ESP at upload).
- No keyword stuffing, no misleading terms, no brand names.
- Categories are text labels; match the exact portal category at upload.

Tail keywords shared by every video cover: black background, seamless
loop, overlay / chroma-key / screen-blend use, use cases, 4K format.
"""
TAIL = ["black background", "seamless loop", "loop", "loopable", "overlay",
        "video overlay", "screen blend", "chroma key", "4k", "4k video",
        "motion background", "abstract background", "motion graphics",
        "animation", "presentation background", "youtube intro",
        "website background", "video background", "graphic resources"]

CATS = {"adobe": "8", "shutterstock": "Technology", "pond5": "Technology",
        "dreamstime": "Technology", "123rf": "Technology",
        "storyblocks": "Technology", "istock": "Technology",
        "alamy": "Technology"}

META = {
"01": {
  "filename": "01-chrome-trefoil-knot-15s.mp4",
  "duration": 15,
  "frames": 900,
  "title": "Chrome Trefoil Knot Rotating with Cyan Glow on Black Background 4K",
  "description": "Faceted chrome trefoil knot spinning with a cyan glow on pure black, a seamless 4K loop for tech intros and futuristic backgrounds.",
  "keywords": ["trefoil knot", "chrome trefoil", "torus knot", "chrome knot", "chrome", "metallic", "3d shape", "rotating knot", "abstract 3d", "geometric shape", "cyan glow", "futuristic", "technology", "luxury", "y2k"] + TAIL,
  "categories": CATS,
},
"02": {
  "filename": "02-glass-torus-rings-20s.mp4",
  "duration": 20,
  "frames": 1200,
  "title": "Glass Torus Rings Interlocking with Gold Rims on Black Background 4K",
  "description": "Interlocking glass torus rings with gold rims rotating in 3D on pure black, a seamless 4K loop for luxury and tech intros.",
  "keywords": ["glass torus", "torus rings", "glass rings", "interlocking rings", "glass", "chrome", "gold rim", "3d rings", "abstract 3d", "geometric shape", "transparent", "luxury", "futuristic", "technology", "reflective"] + TAIL,
  "categories": CATS,
},
"03": {
  "filename": "03-molten-chrome-drip-15s.mp4",
  "duration": 15,
  "frames": 900,
  "title": "Molten Chrome Drips Falling on Pure Black Background 4K Loop",
  "description": "Molten chrome droplets dripping and falling on pure black, a seamless 4K loop for Y2K metal and futuristic backgrounds.",
  "keywords": ["molten chrome", "chrome drip", "liquid metal", "chrome droplets", "liquid chrome", "metallic", "dripping", "abstract 3d", "futuristic", "luxury", "y2k", "chrome", "molten metal", "dark background"] + TAIL,
  "categories": CATS,
},
"04": {
  "filename": "04-truchet-tiles-maze-20s.mp4",
  "duration": 20,
  "frames": 1200,
  "title": "Truchet Tiles Maze Gold Arcs Flipping on Black Background 4K",
  "description": "Gold and ivory Truchet tiles flipping in a wave into maze paths on black, a seamless 4K loop for design and presentation backgrounds.",
  "keywords": ["truchet tiles", "truchet", "tile pattern", "geometric tiles", "maze pattern", "gold tiles", "geometric pattern", "abstract pattern", "seamless pattern", "ivory", "gold", "minimal", "design", "background pattern"] + TAIL,
  "categories": CATS,
},
"05": {
  "filename": "05-pentagon-grid-pulse-15s.mp4",
  "duration": 15,
  "frames": 900,
  "title": "Pentagon Grid Pulse Wave Amber on Black Background 4K Loop",
  "description": "Amber pentagon grid pulsing in a travelling wave on pure black, a seamless 4K loop for tech and geometric backgrounds.",
  "keywords": ["pentagon grid", "pentagon", "geometric grid", "pentagon pattern", "grid pulse", "geometric shape", "abstract pattern", "amber", "gold", "minimal", "technology", "futuristic", "background pattern", "seamless pattern"] + TAIL,
  "categories": CATS,
},
"06": {
  "filename": "06-chrome-mobius-strip-20s.mp4",
  "duration": 20,
  "frames": 1200,
  "title": "Chrome Mobius Strip Rotating on Black Background 4K Loop",
  "description": "Polished chrome Mobius strip twisting and rotating on pure black, a seamless 4K loop for futuristic and maths-inspired backgrounds.",
  "keywords": ["mobius strip", "moebius", "chrome mobius", "twisted band", "chrome", "metallic", "3d shape", "abstract 3d", "geometric shape", "cyan glow", "futuristic", "mathematics", "topology", "luxury", "technology"] + TAIL,
  "categories": CATS,
},
"07": {
  "filename": "07-golden-fibonacci-spiral-15s.mp4",
  "duration": 15,
  "frames": 900,
  "title": "Golden Fibonacci Spiral Glowing on Black Background 4K Loop",
  "description": "Golden Fibonacci spiral glowing and turning on pure black, a seamless 4K loop for elegant titles and luxury backgrounds.",
  "keywords": ["fibonacci spiral", "golden spiral", "fibonacci", "golden ratio", "spiral", "gold spiral", "mathematics", "sacred geometry", "gold", "glowing spiral", "abstract", "elegant", "luxury", "design"] + TAIL,
  "categories": CATS,
},
"08": {
  "filename": "08-chrome-wireframe-pyramid-20s.mp4",
  "duration": 20,
  "frames": 1200,
  "title": "Chrome Wireframe Pyramid Rotating on Black Background 4K",
  "description": "Chrome wireframe pyramid rotating in 3D on pure black, a seamless 4K loop for tech intros and geometric backgrounds.",
  "keywords": ["wireframe pyramid", "pyramid", "chrome pyramid", "wireframe", "geometric shape", "3d shape", "pyramid wireframe", "abstract 3d", "chrome", "futuristic", "technology", "minimal", "geometric", "polyhedron", "lines"] + TAIL,
  "categories": CATS,
},
"09": {
  "filename": "09-chrome-teardrop-15s.mp4",
  "duration": 15,
  "frames": 900,
  "title": "Chrome Teardrop Rotating Gold Rim on Black Background 4K",
  "description": "Polished chrome teardrop with a gold rim and satellite droplet on black, a seamless 4K loop for luxury and premium intros.",
  "keywords": ["chrome teardrop", "teardrop", "chrome drop", "water drop", "droplet", "chrome", "metallic", "gold rim", "3d shape", "abstract 3d", "luxury", "futuristic", "elegant", "minimal", "reflective"] + TAIL,
  "categories": CATS,
},
"10": {
  "filename": "10-penrose-tiling-20s.mp4",
  "duration": 20,
  "frames": 1200,
  "title": "Penrose Tiling Copper Rhombi Wave on Black Background 4K",
  "description": "Copper and ivory Penrose tiling rippling in a radial wave on black, a seamless 4K loop for design and elegant backgrounds.",
  "keywords": ["penrose tiling", "penrose", "kite and dart", "rhombus", "aperiodic tiling", "geometric pattern", "copper", "ivory", "tiling pattern", "mathematics", "abstract pattern", "design", "elegant", "minimal"] + TAIL,
  "categories": CATS,
},
"11": {
  "filename": "11-hud-circular-gauges-15s.mp4",
  "duration": 15,
  "frames": 900,
  "title": "HUD Circular Gauges Cluster Gold on Black Background 4K",
  "description": "Cluster of gold circular HUD gauges animating on pure black, a seamless 4K loop for business dashboards and tech presentations.",
  "keywords": ["hud gauge", "circular gauge", "gauges", "dashboard", "hud", "instrument panel", "speedometer", "dial", "meter", "gold", "amber", "technology", "data visualization", "business technology", "infographic"] + TAIL,
  "categories": CATS,
},
"12": {
  "filename": "12-planet-rings-20s.mp4",
  "duration": 20,
  "frames": 1200,
  "title": "Planet Rings Chrome Sphere Orbiting on Black Background 4K",
  "description": "Chrome sphere with stylised glass rings and orbiting moons on black, a seamless 4K loop for space and premium tech intros.",
  "keywords": ["planet rings", "ringed planet", "chrome planet", "orbiting moons", "chrome sphere", "planet", "rings", "space", "3d planet", "abstract 3d", "chrome", "futuristic", "science", "astronomy", "luxury"] + TAIL,
  "categories": CATS,
},
"13": {
  "filename": "13-chrome-nautilus-seashell-15s.mp4",
  "duration": 15,
  "frames": 900,
  "title": "Chrome Nautilus Seashell Spiral on Black Background 4K",
  "description": "Chrome nautilus seashell with a teal-gold iridescent rim on black, a seamless 4K loop for luxury and ocean-inspired backgrounds.",
  "keywords": ["chrome seashell", "nautilus", "seashell", "spiral shell", "chrome shell", "spiral", "iridescent", "teal", "gold", "ocean", "nature", "luxury", "elegant", "3d shell", "abstract 3d"] + TAIL,
  "categories": CATS,
},
"14": {
  "filename": "14-boids-flocking-swarm-20s.mp4",
  "duration": 20,
  "frames": 1200,
  "title": "Boids Flocking Swarm Murmuration on Black Background 4K",
  "description": "Glowing white-gold boids flocking as a murmuration on pure black, a seamless 4K loop for organic and nature-inspired backgrounds.",
  "keywords": ["boids", "flocking", "murmuration", "bird flock", "swarm", "particles", "flock", "flocking birds", "abstract", "white gold", "nature", "elegant", "flow", "organic"] + TAIL,
  "categories": CATS,
},
"15": {
  "filename": "15-triangle-tessellation-morph-15s.mp4",
  "duration": 15,
  "frames": 900,
  "title": "Triangle Tessellation Morph Gold on Black Background 4K",
  "description": "Gold triangle tessellation morphing and pulsing on pure black, a seamless 4K loop for geometric and design backgrounds.",
  "keywords": ["triangle tessellation", "triangle grid", "triangles", "tessellation", "geometric pattern", "triangle pattern", "morphing triangles", "gold", "abstract pattern", "design", "minimal", "geometric", "background pattern", "seamless pattern"] + TAIL,
  "categories": CATS,
},
"16": {
  "filename": "16-lissajous-curve-20s.mp4",
  "duration": 20,
  "frames": 1200,
  "title": "Lissajous Curve Gold Chrome Knot on Black Background 4K",
  "description": "Gold and chrome Lissajous knot drawing itself with a glowing tracer on black, a seamless 4K loop for maths and tech backgrounds.",
  "keywords": ["lissajous", "lissajous curve", "harmonic curve", "lissajous figure", "gold", "chrome", "mathematics", "wave", "abstract 3d", "geometric", "elegant", "futuristic", "glowing curve", "physics"] + TAIL,
  "categories": CATS,
},
"17": {
  "filename": "17-chrome-royal-crown-15s.mp4",
  "duration": 15,
  "frames": 900,
  "title": "Chrome Royal Crown with Ruby Gem on Black Background 4K",
  "description": "Chrome royal crown with a deep-ruby gem rotating on pure black, a seamless 4K loop for luxury and premium branding.",
  "keywords": ["chrome crown", "crown", "royal crown", "chrome", "ruby", "gem", "gold rim", "royal", "luxury", "king", "queen", "elegant", "metallic", "3d crown", "premium"] + TAIL,
  "categories": CATS,
},
"18": {
  "filename": "18-sand-mandala-20s.mp4",
  "duration": 20,
  "frames": 1200,
  "title": "Sand Mandala Gold Grains Assembling on Black Background 4K",
  "description": "Gold sand grains assembling ring by ring into a mandala on black, a seamless 4K loop for meditation and zen backgrounds.",
  "keywords": ["sand mandala", "mandala", "sand art", "gold sand", "mandala pattern", "symmetric pattern", "sacred geometry", "zen", "meditation", "gold", "spiritual", "design", "elegant", "minimal"] + TAIL,
  "categories": CATS,
},
"19": {
  "filename": "19-chrome-die-15s.mp4",
  "duration": 15,
  "frames": 900,
  "title": "Chrome Die Tumbling Cyan Pips on Black Background 4K Loop",
  "description": "Chrome die tumbling with glowing cyan pips on pure black, a seamless 4K loop for casino, gaming and luck-themed intros.",
  "keywords": ["chrome dice", "die", "dice", "chrome die", "casino", "gaming", "luck", "chrome", "cyan pips", "gold rim", "metallic", "3d dice", "gambling", "game", "luxury"] + TAIL,
  "categories": CATS,
},
"20": {
  "filename": "20-copper-vortex-rings-20s.mp4",
  "duration": 20,
  "frames": 1200,
  "title": "Copper Vortex Rings Swirling on Black Background 4K Loop",
  "description": "Concentric copper rings swirling into a vortex on pure black, a seamless 4K loop for hypnotic and premium backgrounds.",
  "keywords": ["copper vortex", "vortex rings", "copper rings", "vortex", "copper", "swirl", "rings", "metallic", "abstract 3d", "hypnotic", "spiral", "futuristic", "luxury", "3d rings"] + TAIL,
  "categories": CATS,
},
}
