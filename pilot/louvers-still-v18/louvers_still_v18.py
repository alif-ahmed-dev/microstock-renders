#!/usr/bin/env python3
"""Aluminium louvers motion-v6 PREVIEW only (no final/upload).
v5 Gemini 6.8: loop/timing/camera/light weak, not real enough.
Root fix v6 (v12 still scene/materials/composition locked):
10s, 24fps, frames 0-239, seamless symmetric phase closure
(frame 240 == frame 0 exactly, measured in QC).
Blade cycle EaseInOutCubic: 18deg->44deg f0-59, hold/dwell f60-119,
44deg->18deg f120-179, hold/settle f180-239 exact return.
Per-blade mechanical lag 0-1.4 frames (linkage play, holds stay exact),
tilt bar/link arms/pins + control lever travel with blade front edge.
Camera EaseInOutSine same phase envelope: 0.07m push-in + 3.0deg yaw
arc around target, re-aimed, focus distance tracks target (DOF pull).
Warm sun azimuth travel 5.0deg + slight energy breathe, warm bounce
fill swings 5deg; portal sky fill breathes with blade openness, so
floor/bench light bars visibly travel and widen/narrow.
Motion blur shutter 0.35, 48 samples, thresh 0.018 (less shimmer).
Env: RES_X RES_Y SAMPLES THRESH FRAME_START FRAME_END OUTDIR
Output: OUTDIR/f_%04d.png per frame.
"""
import bpy, os, math, random
from mathutils import Vector

random.seed(8)
RES_X = int(os.environ.get("RES_X", "1280"))
RES_Y = int(os.environ.get("RES_Y", "720"))
SAMPLES = int(os.environ.get("SAMPLES", "48"))
OUT = os.environ.get("OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "still_louvers_v12_preview.png"))
rng11 = random.Random(11011)  # v11-only variation; keeps v10 random sequence intact
BLADE_DEG = float(os.environ.get("BLADE_DEG", "45"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = float(os.environ.get("THRESH", "0.018"))
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 1
sc.cycles.transparent_max_bounces = 8
sc.cycles.sample_clamp_indirect = 5.0
sc.render.resolution_x = RES_X
sc.render.resolution_y = RES_Y
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.68
sc.render.dither_intensity = 1.0
sc.unit_settings.system = "METRIC"
world = bpy.data.worlds.new("W"); sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.55, 0.58, 0.62, 1)
bg.inputs[1].default_value = 0.25

# ---------------- material helpers ----------------
def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links

def bsdf(nd): return nd["Principled BSDF"]

def texcoord(nd, lk, scale=(1,1,1), loc=(0,0,0)):
    tc = nd.new("ShaderNodeTexCoord")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    mp.inputs["Location"].default_value = loc
    lk.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]

def noise(nd, lk, vec, scale, detail=4.0, rough=0.75):
    n = nd.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    lk.new(vec, n.inputs["Vector"])
    return n

def ramp2(nd, lk, fac, c1, c2, p1=0.3, p2=0.7):
    r = nd.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = p1
    r.color_ramp.elements[0].color = (*c1, 1)
    r.color_ramp.elements[1].position = p2
    r.color_ramp.elements[1].color = (*c2, 1)
    lk.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]

def maprange(nd, lk, val, fmin, fmax, tmin, tmax):
    mr = nd.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = fmin
    mr.inputs["From Max"].default_value = fmax
    mr.inputs["To Min"].default_value = tmin
    mr.inputs["To Max"].default_value = tmax
    lk.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]

def mathop(nd, lk, op, a, b=None):
    m = nd.new("ShaderNodeMath"); m.operation = op
    if hasattr(a, "name") or str(type(a)).endswith("NodeSocket'>"):
        lk.new(a, m.inputs[0])
    else:
        m.inputs[0].default_value = a
    if b is not None:
        if hasattr(b, "name") or "Socket" in str(type(b)):
            lk.new(b, m.inputs[1])
        else:
            m.inputs[1].default_value = b
    return m.outputs[0]

def bump(nd, lk, height, strength, dist, normal_in=None):
    b = nd.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = dist
    lk.new(height, b.inputs["Height"])
    if normal_in is not None:
        lk.new(normal_in, b.inputs["Normal"])
    return b.outputs["Normal"]

def mixrgb(nd, lk, fac, c1, c2, blend="MIX"):
    m = nd.new("ShaderNodeMixRGB"); m.blend_type = blend
    if "Socket" in str(type(fac)): lk.new(fac, m.inputs["Fac"])
    else: m.inputs["Fac"].default_value = fac
    if "Socket" in str(type(c1)): lk.new(c1, m.inputs["Color1"])
    else: m.inputs["Color1"].default_value = (*c1, 1)
    if "Socket" in str(type(c2)): lk.new(c2, m.inputs["Color2"])
    else: m.inputs["Color2"].default_value = (*c2, 1)
    return m.outputs["Color"]

def surface(name, c1, c2, rough_lo, rough_hi, big=1.6, mid=7.0, fine=650,
            bump_str=0.5, bump_dist=0.0004, metallic=0.0, ao=0.0,
            micro_rough=0.0, stretch=(1,1,1), spec=None):
    """Multi-scale procedural surface: big tonal + mid undulation + fine grain."""
    m, nd, lk = mat(name); b = bsdf(nd)
    vec = texcoord(nd, lk, stretch)
    n1 = noise(nd, lk, vec, big, 5.0, 0.75)
    col = ramp2(nd, lk, n1.outputs["Fac"], c1, c2)
    if ao > 0:
        a = nd.new("ShaderNodeAmbientOcclusion"); a.samples = 4
        a.inputs["Distance"].default_value = ao
        bc = nd.new("ShaderNodeBrightContrast")
        bc.inputs["Bright"].default_value = 0.58
        bc.inputs["Contrast"].default_value = -0.28
        lk.new(a.outputs["Color"], bc.inputs["Color"])
        col = mixrgb(nd, lk, 1.0, col, bc.outputs["Color"], "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    r = maprange(nd, lk, n1.outputs["Fac"], 0.25, 0.75, rough_lo, rough_hi)
    if micro_rough > 0:
        mn = noise(nd, lk, vec, 420, 3.0, 0.85)
        mr = maprange(nd, lk, mn.outputs["Fac"], 0.15, 0.85, -micro_rough, micro_rough)
        r = mathop(nd, lk, "ADD", r, mr)
    lk.new(r, b.inputs["Roughness"])
    nf = noise(nd, lk, vec, fine, 2.0, 0.8)
    nrm = bump(nd, lk, nf.outputs["Fac"], bump_str, bump_dist)
    nm = noise(nd, lk, vec, mid, 4.0, 0.7)
    nrm = bump(nd, lk, nm.outputs["Fac"], 0.45, 0.0035, nrm)
    lk.new(nrm, b.inputs["Normal"])
    b.inputs["Metallic"].default_value = metallic
    if spec is not None:
        b.inputs["Specular IOR Level"].default_value = spec
    return m

PLASTER = surface("Plaster", (0.45,0.42,0.37), (0.65,0.61,0.555), 0.84, 0.93,
                  big=0.9, mid=5.0, fine=520, bump_str=0.9, bump_dist=0.00028,
                  ao=0.15, micro_rough=0.025)
PLASTER2 = surface("PlasterSide", (0.41,0.38,0.335), (0.60,0.565,0.515), 0.84, 0.93,
                   big=1.1, mid=6.0, fine=520, bump_str=0.9, bump_dist=0.00028,
                   ao=0.15, micro_rough=0.025)
CEIL = surface("Ceiling", (0.68,0.67,0.64), (0.84,0.83,0.80), 0.86, 0.94,
               big=1.1, mid=4.0, fine=460, bump_str=0.45, bump_dist=0.0003,
               ao=0.18, micro_rough=0.02)
# honed limestone tiles, per-tile tone via Object Info
m, nd, lk = mat("StoneTile"); b = bsdf(nd)
vec = texcoord(nd, lk)
n1 = noise(nd, lk, vec, 2.6, 5.0, 0.8)
col = ramp2(nd, lk, n1.outputs["Fac"], (0.17,0.155,0.13), (0.40,0.37,0.33), 0.25, 0.75)
oi = nd.new("ShaderNodeObjectInfo")
tone = maprange(nd, lk, oi.outputs["Random"], 0.0, 1.0, 0.88, 1.10)
col = mixrgb(nd, lk, 1.0, col, tone, "MULTIPLY")
# faint mineral veining
vn = noise(nd, lk, texcoord(nd, lk, (0.7,2.2,1.0)), 3.2, 6.0, 0.9)
vein = maprange(nd, lk, vn.outputs["Fac"], 0.46, 0.54, 0.0, 1.0)
vein = mathop(nd, lk, "MULTIPLY", vein, 0.16)
col = mixrgb(nd, lk, vein, col, (0.30,0.28,0.25))
# v11: bevel arris reads per-tile - pointiness darkens worn/dirty tile edges
geo_t = nd.new("ShaderNodeNewGeometry")
edge_t = maprange(nd, lk, geo_t.outputs["Pointiness"], 0.52, 0.82, 0.0, 0.30)
col = mixrgb(nd, lk, edge_t, col, (0.20,0.185,0.16))
lk.new(col, b.inputs["Base Color"])
r = maprange(nd, lk, n1.outputs["Fac"], 0.25, 0.75, 0.34, 0.52)
mn = noise(nd, lk, vec, 380, 3.0, 0.85)
r = mathop(nd, lk, "ADD", r, maprange(nd, lk, mn.outputs["Fac"], 0.15, 0.85, -0.07, 0.07))
# v11: per-tile honing difference (some tiles catch sun bars glossier)
r = mathop(nd, lk, "MULTIPLY", r,
           maprange(nd, lk, oi.outputs["Random"], 0.0, 1.0, 0.88, 1.14))
lk.new(r, b.inputs["Roughness"])
nf = noise(nd, lk, vec, 600, 2.0, 0.8)
nrm = bump(nd, lk, nf.outputs["Fac"], 0.8, 0.00018)
nm = noise(nd, lk, vec, 8.0, 4.0, 0.7)
nrm = bump(nd, lk, nm.outputs["Fac"], 0.5, 0.0025, nrm)
lk.new(nrm, b.inputs["Normal"])
b.inputs["Specular IOR Level"].default_value = 0.6
TILE = m
GROUT = surface("Grout", (0.145,0.135,0.125), (0.275,0.26,0.24), 0.9, 0.98,
                big=1.7, mid=11.0, fine=950, bump_str=0.95, bump_dist=0.00045,
                micro_rough=0.03)
SILL = surface("SillStone", (0.20,0.185,0.16), (0.42,0.40,0.36), 0.42, 0.58,
               big=2.2, mid=7.0, fine=650, bump_str=0.7, bump_dist=0.0002, micro_rough=0.05)
DARKJOINT = surface("ShadowGap", (0.10,0.095,0.09), (0.17,0.16,0.15), 0.9, 0.96,
                    big=2.0, mid=6.0, fine=600, bump_str=0.4, bump_dist=0.0003)
RUBBER = surface("Rubber", (0.018,0.018,0.019), (0.045,0.045,0.047), 0.88, 0.96,
                 big=4.0, mid=10.0, fine=900, bump_str=0.7, bump_dist=0.0002)

def anodised(name, base_lo, base_hi, rough_lo, rough_hi, brush_scale=340.0,
             metallic=0.85, aniso=0.4, edge_wear=0.10, micro_grain=0.0,
             patina=0.0):
    """Brushed anodised aluminium: directional streaks along local X,
    tonal patchiness along length, per-object variation, edge wear."""
    m, nd, lk = mat(name); b = bsdf(nd)
    b.inputs["Metallic"].default_value = metallic
    try: b.inputs["Anisotropic"].default_value = aniso
    except KeyError: pass
    # brushed streaks: stretch noise hard across Y/Z
    vecb = texcoord(nd, lk, (0.5, brush_scale, brush_scale))
    bn = noise(nd, lk, vecb, 3.0, 3.0, 0.8)
    r = maprange(nd, lk, bn.outputs["Fac"], 0.2, 0.8, rough_lo, rough_hi)
    # patchiness along length (25cm + 11cm layers)
    vecp = texcoord(nd, lk, (2.2, 6.0, 6.0))
    pn = noise(nd, lk, vecp, 2.0, 4.0, 0.75)
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, pn.outputs["Fac"], 0.2, 0.8, 0.86, 1.22))
    vecp2 = texcoord(nd, lk, (5.0, 9.0, 9.0))
    pn2 = noise(nd, lk, vecp2, 2.0, 3.0, 0.75)
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, pn2.outputs["Fac"], 0.2, 0.8, 0.92, 1.12))
    # per-object variation
    oi = nd.new("ShaderNodeObjectInfo")
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, oi.outputs["Random"], 0.0, 1.0, 0.92, 1.20))
    pat_fac = None
    if patina > 0:
        # v11 patina/tonal drift in WORLD space: continuous across frame
        # members/joints, never repeats per object. Broad oxidised patches
        # (desaturated grey-bronze, rougher) + fine mottling + height drift
        # (lower frame a touch darker/dustier than the head).
        geo_w = nd.new("ShaderNodeNewGeometry")
        wp = geo_w.outputs["Position"]
        pat_n = noise(nd, lk, wp, 1.35, 4.0, 0.72)
        pat_fac = maprange(nd, lk, pat_n.outputs["Fac"], 0.44, 0.76,
                           0.0, 0.42*patina)
        mot_n = noise(nd, lk, wp, 6.5, 3.0, 0.8)
        mot = maprange(nd, lk, mot_n.outputs["Fac"], 0.3, 0.7,
                       -0.10*patina, 0.10*patina)
        pat_fac = mathop(nd, lk, "ADD", pat_fac, mot)
        r = mathop(nd, lk, "MULTIPLY", r,
                   mathop(nd, lk, "ADD", 1.0,
                          mathop(nd, lk, "MULTIPLY", pat_fac, 0.55)))
    lk.new(r, b.inputs["Roughness"])
    # base colour: tonal banding correlated with patches + per-object tint
    col = ramp2(nd, lk, pn.outputs["Fac"], base_lo, base_hi, 0.22, 0.78)
    tint = maprange(nd, lk, oi.outputs["Random"], 0.0, 1.0, 0.82, 1.16)
    col = mixrgb(nd, lk, 1.0, col, tint, "MULTIPLY")
    if patina > 0:
        pat_col = tuple(c*0.72 + 0.055 for c in base_hi)  # greyed bronze
        col = mixrgb(nd, lk, pat_fac, col, pat_col)
        sep_w = nd.new("ShaderNodeSeparateXYZ")
        lk.new(geo_w.outputs["Position"], sep_w.inputs["Vector"])
        drift = maprange(nd, lk, sep_w.outputs["Z"], 0.30, 2.72,
                         1.0-0.10*patina, 1.0+0.035*patina)
        col = mixrgb(nd, lk, 1.0, col, drift, "MULTIPLY")
    # edge wear: pointiness lightens handled edges
    if edge_wear > 0:
        geo = nd.new("ShaderNodeNewGeometry")
        ew = maprange(nd, lk, geo.outputs["Pointiness"], 0.55, 0.85, 0.0, edge_wear)
        wear_col = tuple(min(1.0, c * 1.55 + 0.06) for c in base_hi)
        col = mixrgb(nd, lk, ew, col, wear_col)
    lk.new(col, b.inputs["Base Color"])
    # brushed micro bump + grain
    nrm = bump(nd, lk, bn.outputs["Fac"], 0.65, 0.00008)
    if micro_grain > 0:
        # visible powder-coat micro-grain (~350/m): breaks washed blade faces,
        # modulates roughness so highlights speckle instead of flat white
        gn = noise(nd, lk, texcoord(nd, lk, (175,175,175)), 2.0, 3.0, 0.85)
        nrm = bump(nd, lk, gn.outputs["Fac"], 1.0, 0.00013, nrm)
        r2 = mathop(nd, lk, "MULTIPLY", r,
                    maprange(nd, lk, gn.outputs["Fac"], 0.15, 0.85,
                             1.0-micro_grain, 1.0+micro_grain))
        # rewire roughness through grain modulation
        for lnk in list(b.inputs["Roughness"].links):
            lk.remove(lnk)
        lk.new(r2, b.inputs["Roughness"])
    else:
        gn = noise(nd, lk, texcoord(nd, lk, (900,900,900)), 2.0, 2.0, 0.8)
        nrm = bump(nd, lk, gn.outputs["Fac"], 0.9, 0.00006, nrm)
    lk.new(nrm, b.inputs["Normal"])
    return m

# v12: albedo clamped deep warm bronze (v11 champagne washed pale);
# lower roughness + stronger anisotropy = directional streak highlight
# instead of flat diffuse wash. Underside gets its own darker bronze.
BLADE = anodised("AluBronzeBlade", (0.11,0.075,0.048), (0.32,0.23,0.15),
                 0.36, 0.52, brush_scale=300, metallic=0.74, aniso=0.65, edge_wear=0.10,
                 micro_grain=0.12)
BLADE_UNDER = anodised("AluBronzeUnder", (0.065,0.042,0.026), (0.19,0.125,0.075),
                       0.44, 0.60, brush_scale=300, metallic=0.70, aniso=0.55,
                       edge_wear=0.04, micro_grain=0.12)
FRAME = anodised("AluBronzeDark", (0.11,0.088,0.068), (0.26,0.215,0.175),
                 0.38, 0.55, brush_scale=420, metallic=0.85, aniso=0.35, edge_wear=0.16,
                 patina=1.0)
STEEL = anodised("Steel", (0.28,0.29,0.30), (0.52,0.53,0.54),
                 0.28, 0.42, brush_scale=500, metallic=0.95, aniso=0.3, edge_wear=0.05)
BLACKMETAL = anodised("BlackMetal", (0.02,0.02,0.021), (0.055,0.055,0.058),
                      0.45, 0.6, brush_scale=380, metallic=0.8, aniso=0.25, edge_wear=0.2)

# oak (bench top slats): grain along X
m, nd, lk = mat("Oak"); b = bsdf(nd)
vecg = texcoord(nd, lk, (0.35, 26.0, 26.0))
gn = noise(nd, lk, vecg, 2.4, 5.0, 0.85)
col = ramp2(nd, lk, gn.outputs["Fac"], (0.09,0.052,0.026), (0.26,0.165,0.09), 0.25, 0.75)
oi = nd.new("ShaderNodeObjectInfo")
col = mixrgb(nd, lk, 1.0, col,
             maprange(nd, lk, oi.outputs["Random"], 0, 1, 0.9, 1.1), "MULTIPLY")
lk.new(col, b.inputs["Base Color"])
lk.new(maprange(nd, lk, gn.outputs["Fac"], 0.25, 0.75, 0.42, 0.58), b.inputs["Roughness"])
nrm = bump(nd, lk, gn.outputs["Fac"], 0.55, 0.00025)
pn = noise(nd, lk, texcoord(nd, lk, (700,700,700)), 2.0, 2.0, 0.8)
nrm = bump(nd, lk, pn.outputs["Fac"], 0.6, 0.0001, nrm)
lk.new(nrm, b.inputs["Normal"])
OAK = m

# linen cushion: woven cross-hatch bump, sheen
m, nd, lk = mat("Linen"); b = bsdf(nd)
vec = texcoord(nd, lk)
n1 = noise(nd, lk, vec, 2.0, 4.0, 0.75)
linen_col = ramp2(nd, lk, n1.outputs["Fac"], (0.16,0.13,0.095), (0.33,0.28,0.215))
b.inputs["Roughness"].default_value = 0.92
try:
    b.inputs["Sheen Weight"].default_value = 0.25
    b.inputs["Sheen Roughness"].default_value = 0.6
    b.inputs["Sheen Color"].default_value = (0.75,0.71,0.64,1)
except KeyError: pass
wv = nd.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"
wv.inputs["Scale"].default_value = 95.0
wv.inputs["Distortion"].default_value = 2.0
wv.inputs["Detail"].default_value = 2.0
lk.new(vec, wv.inputs["Vector"])
wv2 = nd.new("ShaderNodeTexWave"); wv2.wave_type = "BANDS"; wv2.bands_direction = "Y"
wv2.inputs["Scale"].default_value = 95.0
wv2.inputs["Distortion"].default_value = 2.0
wv2.inputs["Detail"].default_value = 2.0
lk.new(vec, wv2.inputs["Vector"])
weave = mathop(nd, lk, "MULTIPLY", wv.outputs["Fac"], wv2.outputs["Fac"])
thread = noise(nd, lk, texcoord(nd, lk, (70,70,70)), 3.0, 3.0, 0.85)
linen_col = mixrgb(nd, lk, 1.0, linen_col,
                   maprange(nd, lk, weave, 0.0, 0.55, 0.78, 1.14), "MULTIPLY")
linen_col = mixrgb(nd, lk, 1.0, linen_col,
                   maprange(nd, lk, thread.outputs["Fac"], 0.2, 0.8, 0.88, 1.10), "MULTIPLY")
lk.new(linen_col, b.inputs["Base Color"])
lk.new(bump(nd, lk, weave, 1.0, 0.00045), b.inputs["Normal"])
LINEN = m

# rug: flat weave, warm greige with border handled by geometry strips
m, nd, lk = mat("Rug"); b = bsdf(nd)
vec = texcoord(nd, lk)
n1 = noise(nd, lk, vec, 3.0, 5.0, 0.8)
lk.new(ramp2(nd, lk, n1.outputs["Fac"], (0.14,0.115,0.09), (0.27,0.23,0.185)),
       b.inputs["Base Color"])
b.inputs["Roughness"].default_value = 0.96
try:
    b.inputs["Sheen Weight"].default_value = 0.4
    b.inputs["Sheen Roughness"].default_value = 0.7
except KeyError: pass
fn = noise(nd, lk, texcoord(nd, lk, (1400,1400,1400)), 2.0, 2.0, 0.85)
lk.new(bump(nd, lk, fn.outputs["Fac"], 0.9, 0.0002), b.inputs["Normal"])
RUG = m
THROW = surface("ThrowRust", (0.10,0.036,0.021), (0.23,0.082,0.048), 0.94, 0.98,
                big=3.0, mid=14.0, fine=240, bump_str=1.0, bump_dist=0.0005)
RUGBORDER = surface("RugBorder", (0.055,0.042,0.03), (0.11,0.088,0.064), 0.94, 0.98,
                    big=3.0, mid=8.0, fine=1200, bump_str=0.8, bump_dist=0.0002)

# daylight backdrop: blown-out sky gradient, soft luminance drift, no shapes
m, nd, lk = mat("DaylightGlow")
out = nd["Material Output"]
em = nd.new("ShaderNodeEmission")
tc = nd.new("ShaderNodeTexCoord")
sep = nd.new("ShaderNodeSeparateXYZ")
# v11: UV gradient (v10 Object-Z was constant on a flat plane = flat bands);
# warm horizon low, desaturated sky high, as a real blown-out exterior reads
lk.new(tc.outputs["UV"], sep.inputs["Vector"])
grad = sep.outputs["Y"]
col = ramp2(nd, lk, grad, (0.92,0.85,0.74), (0.71,0.79,0.92), 0.04, 0.96)
cn = noise(nd, lk, texcoord(nd, lk, (0.35,0.35,0.35)), 1.6, 3.0, 0.7)
drift = maprange(nd, lk, cn.outputs["Fac"], 0.2, 0.8, 0.86, 1.10)
col = mixrgb(nd, lk, 1.0, col, drift, "MULTIPLY")
lk.new(col, em.inputs["Color"])
em.inputs["Strength"].default_value = 0.60
lk.new(em.outputs["Emission"], out.inputs["Surface"])
GLOW = m

# glass: fresnel transparent/glossy, faint interior reflection
m, nd, lk = mat("Glass")
out = nd["Material Output"]
tr = nd.new("ShaderNodeBsdfTransparent")
tr.inputs["Color"].default_value = (0.96,0.98,1.0,1)
gl = nd.new("ShaderNodeBsdfGlossy")
gl.inputs["Color"].default_value = (0.9,0.93,0.96,1)
# v11: faint cleaning-smudge roughness variation so the interior
# reflection streaks unevenly instead of a perfect CG mirror sheet
sm_n = noise(nd, lk, texcoord(nd, lk, (1.6,1.6,1.6)), 2.4, 4.0, 0.75)
lk.new(maprange(nd, lk, sm_n.outputs["Fac"], 0.25, 0.75, 0.045, 0.14),
       gl.inputs["Roughness"])
fr = nd.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.52
fscale = mathop(nd, lk, "MULTIPLY", fr.outputs["Fac"], 0.95)
mixs = nd.new("ShaderNodeMixShader")
lk.new(fscale, mixs.inputs["Fac"])
lk.new(tr.outputs["BSDF"], mixs.inputs[1])
lk.new(gl.outputs["BSDF"], mixs.inputs[2])
lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
GLASS = m

def canopy_mat(name, col_rgb, strength, alpha_max, scale, seed_loc):
    """v11 exterior depth layer: soft fractal-alpha foliage mass, backlit,
    low contrast against sky - parallax behind blades/glass, no hard shapes."""
    m, nd, lk = mat(name)
    out = nd["Material Output"]
    tr = nd.new("ShaderNodeBsdfTransparent")
    em = nd.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*col_rgb, 1)
    em.inputs["Strength"].default_value = strength
    tc = nd.new("ShaderNodeTexCoord")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale*0.72, 1)
    mp.inputs["Location"].default_value = seed_loc
    lk.new(tc.outputs["UV"], mp.inputs["Vector"])
    cn = noise(nd, lk, mp.outputs["Vector"], 2.6, 5.0, 0.82)
    a = maprange(nd, lk, cn.outputs["Fac"], 0.40, 0.64, 0.0, alpha_max)
    # fade alpha at plane borders so no rectangle edge can ever read
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["UV"], sep.inputs["Vector"])
    ex = maprange(nd, lk, sep.outputs["X"], 0.0, 0.16, 0.0, 1.0)
    ex2 = maprange(nd, lk, sep.outputs["X"], 0.84, 1.0, 1.0, 0.0)
    ey = maprange(nd, lk, sep.outputs["Y"], 0.0, 0.20, 0.0, 1.0)
    ey2 = maprange(nd, lk, sep.outputs["Y"], 0.80, 1.0, 1.0, 0.0)
    for f in (ex, ex2, ey, ey2):
        a = mathop(nd, lk, "MULTIPLY", a, f)
    mixs = nd.new("ShaderNodeMixShader")
    lk.new(a, mixs.inputs["Fac"])
    lk.new(tr.outputs["BSDF"], mixs.inputs[1])
    lk.new(em.outputs["Emission"], mixs.inputs[2])
    lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return m

CANOPY_FAR = canopy_mat("CanopyFar", (0.42,0.48,0.38), 0.52, 0.42, 2.0, (3.7,1.2,0))
CANOPY_NEAR = canopy_mat("CanopyNear", (0.30,0.37,0.26), 0.50, 0.50, 2.8, (8.1,4.4,0))

# v11 interior reflector: glossy-rays only, behind camera - gives the glass
# a natural room reflection (soft bright window mass left, warm wall right)
m, nd, lk = mat("RoomReflector")
out = nd["Material Output"]
em = nd.new("ShaderNodeEmission")
tc = nd.new("ShaderNodeTexCoord")
sep = nd.new("ShaderNodeSeparateXYZ")
lk.new(tc.outputs["UV"], sep.inputs["Vector"])
col = ramp2(nd, lk, sep.outputs["X"], (1.15,1.08,0.96), (0.52,0.47,0.41), 0.08, 0.92)
vert = maprange(nd, lk, sep.outputs["Y"], 0.0, 1.0, 0.72, 1.12)
col = mixrgb(nd, lk, 1.0, col, vert, "MULTIPLY")
lk.new(col, em.inputs["Color"])
em.inputs["Strength"].default_value = 0.55
lk.new(em.outputs["Emission"], out.inputs["Surface"])
REFLECTOR = m

# v11 jamb dust film: UV-faded noise alpha, strongest at the corner (u=0),
# dying along the jamb and with height - accumulated, non-repeating
def dust_film_mat(name, seed_loc, strength, v_end=0.12):
    m, nd, lk = mat(name)
    out = nd["Material Output"]
    tr = nd.new("ShaderNodeBsdfTransparent")
    df = nd.new("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = (0.46,0.42,0.36,1)
    df.inputs["Roughness"].default_value = 1.0
    tc = nd.new("ShaderNodeTexCoord")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["UV"], sep.inputs["Vector"])
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (3.0, 9.0, 1)
    mp.inputs["Location"].default_value = seed_loc
    lk.new(tc.outputs["UV"], mp.inputs["Vector"])
    dn = noise(nd, lk, mp.outputs["Vector"], 3.2, 5.0, 0.85)
    a = maprange(nd, lk, dn.outputs["Fac"], 0.34, 0.78, 0.25, 1.0)
    u_fade = maprange(nd, lk, sep.outputs["X"], 0.0, 1.0, 1.0, 0.0)
    u_fade = mathop(nd, lk, "POWER", u_fade, 1.8)
    v_fade = maprange(nd, lk, sep.outputs["Y"], 0.0, 1.0, 1.0, v_end)
    a = mathop(nd, lk, "MULTIPLY", a, u_fade)
    a = mathop(nd, lk, "MULTIPLY", a, v_fade)
    a = mathop(nd, lk, "MULTIPLY", a, strength)
    mixs = nd.new("ShaderNodeMixShader")
    lk.new(a, mixs.inputs["Fac"])
    lk.new(tr.outputs["BSDF"], mixs.inputs[1])
    lk.new(df.outputs["BSDF"], mixs.inputs[2])
    lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return m

DUST_FILM_L = dust_film_mat("DustFilmL", (1.3,7.9,0), 0.34)
DUST_FILM_R = dust_film_mat("DustFilmR", (5.6,2.2,0), 0.30)
DUST_FILM_B = dust_film_mat("DustFilmB", (9.4,4.8,0), 0.26, v_end=0.85)
DUST_FILM_S = dust_film_mat("DustFilmS", (4.1,8.6,0), 0.22, v_end=0.85)
# settled dust specks/patches (merged mesh, three alpha tiers)
def dust_speck_mat(name, alpha):
    m, nd, lk = mat(name)
    b = bsdf(nd)
    b.inputs["Base Color"].default_value = (0.50,0.46,0.40,1)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Alpha"].default_value = alpha
    return m
DUST_TIERS = [dust_speck_mat("DustSpeckA", 0.20),
              dust_speck_mat("DustSpeckB", 0.34),
              dust_speck_mat("DustSpeckC", 0.48)]

# soft radial contact AO (normalized object coords, ellipse via plane scale)
def make_contact(name, strength):
    m, nd, lk = mat(name)
    out = nd["Material Output"]
    tr = nd.new("ShaderNodeBsdfTransparent")
    df = nd.new("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = (0.02,0.018,0.016,1)
    df.inputs["Roughness"].default_value = 1.0
    tc = nd.new("ShaderNodeTexCoord")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["Object"], sep.inputs["Vector"])
    r2 = mathop(nd, lk, "ADD",
                mathop(nd, lk, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]),
                mathop(nd, lk, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]))
    rad = mathop(nd, lk, "SQRT", r2)
    ao_fac = maprange(nd, lk, rad, 0.04, 0.50, strength, 0.0)
    ao_fac = mathop(nd, lk, "POWER", ao_fac, 1.35)  # tighter core, feathered rim
    mixs = nd.new("ShaderNodeMixShader")
    lk.new(ao_fac, mixs.inputs["Fac"])
    lk.new(tr.outputs["BSDF"], mixs.inputs[1])
    lk.new(df.outputs["BSDF"], mixs.inputs[2])
    lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return m

def make_grad_ao(name, strength):
    """Linear contact AO along UV v (0=strong), noise-broken so the
    falloff never reads as a painted band."""
    m, nd, lk = mat(name)
    out = nd["Material Output"]
    tr = nd.new("ShaderNodeBsdfTransparent")
    df = nd.new("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = (0.02,0.018,0.016,1)
    df.inputs["Roughness"].default_value = 1.0
    tc = nd.new("ShaderNodeTexCoord")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["UV"], sep.inputs["Vector"])
    a = maprange(nd, lk, sep.outputs["Y"], 0.0, 1.0, 1.0, 0.0)
    a = mathop(nd, lk, "POWER", a, 1.7)
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (14.0, 3.0, 1)
    mp.inputs["Location"].default_value = (3.7, 8.1, 0)
    lk.new(tc.outputs["UV"], mp.inputs["Vector"])
    gn = noise(nd, lk, mp.outputs["Vector"], 2.6, 3.0, 0.8)
    a = mathop(nd, lk, "MULTIPLY", a,
               maprange(nd, lk, gn.outputs["Fac"], 0.15, 0.85, 0.80, 1.12))
    a = mathop(nd, lk, "MULTIPLY", a, strength)
    mixs = nd.new("ShaderNodeMixShader")
    lk.new(a, mixs.inputs["Fac"])
    lk.new(tr.outputs["BSDF"], mixs.inputs[1])
    lk.new(df.outputs["BSDF"], mixs.inputs[2])
    lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return m

GRAD_AO_BASE = make_grad_ao("GradAOBase", 0.42)    # slat panel foot
GRAD_AO_FLOOR = make_grad_ao("GradAOFloor", 0.38)  # floor along panel
CONTACT = make_contact("ContactAO", 0.66)        # bench feet
CONTACT_SOFT = make_contact("ContactAOSoft", 0.46)  # cushions/throw on slats

# ---------------- geometry helpers ----------------
def finish(ob, material=None, bevel=0.0, smooth=False):
    if material: ob.data.materials.append(material)
    if bevel > 0:
        mod = ob.modifiers.new("bev", "BEVEL")
        mod.width = bevel; mod.segments = 3
        mod.limit_method = "ANGLE"
    if smooth:
        for p in ob.data.polygons: p.use_smooth = True
        try:
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.shade_auto_smooth(angle=math.radians(38))
        except Exception:
            pass
    return ob

def box(name, loc, dims, material, bevel=0.0015, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name
    ob.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(ob, material, bevel)

def cyl(name, loc, radius, depth, material, rot=(0,0,0), verts=28, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(location=loc, rotation=rot,
                                        radius=radius, depth=depth, vertices=verts)
    ob = bpy.context.object; ob.name = name
    return finish(ob, material, bevel, smooth=True)

def plane(name, loc, size, material, rot=(0,0,0)):
    bpy.ops.mesh.primitive_plane_add(location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name
    ob.dimensions = (size[0], size[1], 0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(ob, material)

def contact_plane(name, loc, size, material, rotz=0.0):
    """Unit plane scaled (not applied) so CONTACT radial coords stay normalized."""
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc)
    ob = bpy.context.object; ob.name = name
    ob.scale = (size[0], size[1], 1.0)
    ob.rotation_euler = (0, 0, rotz)
    ob.data.materials.append(material)
    ob.visible_shadow = False
    return ob

def screw(name, x, y, z, r=0.0042):
    """Countersunk Phillips screw facing -Y (into room)."""
    cyl(name, (x, y, z), r, 0.0016, STEEL, rot=(math.radians(90),0,0), verts=24)
    cyl(name+"seat", (x, y+0.0012, z), r*1.35, 0.0012, DARKJOINT,
        rot=(math.radians(90),0,0), verts=24)
    box(name+"slotA", (x, y-0.0007, z), (r*1.45, 0.0008, r*0.34), DARKJOINT, bevel=0)
    box(name+"slotB", (x, y-0.0007, z), (r*0.34, 0.0008, r*1.45), DARKJOINT, bevel=0)

# ---------------- room shell ----------------
# Wall face y=0, room y<0. Panel opening x 0.10..2.00, z 0.30..2.72
PX0, PX1, PZ0, PZ1 = 0.10, 2.00, 0.30, 2.72
CEIL_Z = 2.95
# copy wall left (panelled, shadow-gap joints)
box("WallLeftA", (-2.10, 0.06, CEIL_Z/2), (2.4, 0.12, CEIL_Z), PLASTER, bevel=0)
box("WallLeftB", (-0.42, 0.06, CEIL_Z/2), (0.94, 0.12, CEIL_Z), PLASTER, bevel=0)  # spans -0.89..0.05
box("JointV1", (-0.895, 0.012, CEIL_Z/2), (0.006, 0.02, CEIL_Z), DARKJOINT, bevel=0)
box("JointH", (-1.55, 0.012, 2.62), (3.5, 0.02, 0.006), DARKJOINT, bevel=0)
# wall right of panel + lintel + below-sill wall
box("WallRight", (2.28, 0.06, CEIL_Z/2), (0.56, 0.12, CEIL_Z), PLASTER, bevel=0)
box("WallLintel", ((PX0+PX1)/2, 0.06, (PZ1+CEIL_Z)/2), (PX1-PX0-0.02, 0.12, CEIL_Z-PZ1), PLASTER, bevel=0)
box("WallBelow", ((PX0+PX1)/2, 0.06, PZ0/2), (PX1-PX0-0.02, 0.12, PZ0), PLASTER, bevel=0)  # butts between reveals, no coplanar overlap
# right return wall (depth, corner)
box("WallSideR", (2.56, -1.9, CEIL_Z/2), (0.12, 3.9, CEIL_Z), PLASTER2, bevel=0)
box("JointSide", (2.495, -1.15, CEIL_Z/2), (0.02, 0.006, CEIL_Z), DARKJOINT, bevel=0)
# ceiling + perimeter shadow gap + downlights (off, trim only)
box("Ceiling", (-0.4, -2.0, CEIL_Z+0.05), (6.2, 4.2, 0.1), CEIL, bevel=0)
box("CeilGapB", (-0.4, -0.035, CEIL_Z-0.012), (6.2, 0.03, 0.024), DARKJOINT, bevel=0)
box("CeilGapR", (2.465, -2.0, CEIL_Z-0.012), (0.03, 4.2, 0.024), DARKJOINT, bevel=0)
for i, dx in enumerate((-1.7, 0.15, 1.7)):
    cyl(f"Downlight{i}", (dx, -1.05, CEIL_Z-0.004), 0.045, 0.012, BLACKMETAL, verts=32)
    cyl(f"DownlightLens{i}", (dx, -1.05, CEIL_Z-0.011), 0.036, 0.004, CEIL, verts=32)
# recessed skirting shadow gap
box("SkirtL", (-0.675, -0.006, 0.03), (5.35, 0.018, 0.06), DARKJOINT, bevel=0)
box("SkirtR", (2.28, -0.006, 0.03), (0.56, 0.018, 0.06), DARKJOINT, bevel=0)
box("SkirtSide", (2.494, -1.9, 0.03), (0.018, 3.9, 0.06), DARKJOINT, bevel=0)
# wall outlet on copy wall (scale cue, low + subtle)
box("OutletPlate", (-2.15, -0.008, 0.32), (0.086, 0.012, 0.086), CEIL, bevel=0.004)
for i, dz in enumerate((-0.02, 0.02)):
    box(f"OutletSock{i}", (-2.15, -0.015, 0.32+dz), (0.026, 0.004, 0.024), FRAME, bevel=0.002)

# floor: grout bed + individual honed tiles with bevel + slight height jitter
box("GroutBed", (-0.4, -2.0, -0.012), (6.4, 4.3, 0.02), GROUT, bevel=0)
TILE_S = 0.6
for ix in range(-5, 5):
    for iy in range(-7, 1):
        cx = ix * TILE_S + 0.31
        cy = iy * TILE_S + 0.31
        if cx > 2.62 or cy > 0.05: continue
        # v11: per-tile bevel width, mortar gap, lippage and micro-tilt -
        # no two joints catch the sun bars identically
        jitter = rng11.uniform(-0.0007, 0.0007)
        inset_x = rng11.uniform(0.0030, 0.0068)
        inset_y = rng11.uniform(0.0030, 0.0068)
        bev = rng11.uniform(0.0007, 0.0021)
        tilt = (math.radians(rng11.uniform(-0.045, 0.045)),
                math.radians(rng11.uniform(-0.045, 0.045)),
                math.radians(rng11.uniform(-0.06, 0.06)))
        box(f"Tile{ix}_{iy}", (cx + rng11.uniform(-0.0008, 0.0008),
                               cy + rng11.uniform(-0.0008, 0.0008),
                               0.002 + jitter),
            (TILE_S-inset_x, TILE_S-inset_y, 0.012), TILE, bevel=bev, rot=tilt)
# rug corner foreground-left

# ---------------- louver panel ----------------
# deep reveal
box("RevealL", (0.08, 0.10, CEIL_Z/2), (0.06, 0.20, CEIL_Z), PLASTER, bevel=0)  # x 0.05..0.11 flush filler
box("RevealR", (1.995, 0.10, CEIL_Z/2), (0.010, 0.20, CEIL_Z), PLASTER, bevel=0)  # x 1.99..2.00 butt filler, no coplanar overlap with lintel (v9 black tab)
box("RevealT", ((PX0+PX1)/2, 0.09, PZ1+0.01), (PX1-PX0+0.06, 0.20, 0.04), PLASTER2, bevel=0)
# opaque perimeter baffle behind frame: daylight can only enter through blades
box("SealL", (PX0+0.03, 0.13, (PZ0+PZ1)/2), (0.06, 0.18, PZ1-PZ0-0.04), FRAME, bevel=0)
box("SealR", (PX1-0.03, 0.13, (PZ0+PZ1)/2), (0.06, 0.18, PZ1-PZ0-0.04), FRAME, bevel=0)
box("SealT", ((PX0+PX1)/2, 0.13, PZ1-0.04), (PX1-PX0-0.04, 0.18, 0.04), FRAME, bevel=0)
box("SealB", ((PX0+PX1)/2, 0.13, PZ0+0.04), (PX1-PX0-0.04, 0.18, 0.04), FRAME, bevel=0)
# stone sill ledge with drip groove
box("Sill", ((PX0+PX1)/2, -0.02, PZ0-0.018), (PX1-PX0+0.05, 0.19, 0.036), SILL, bevel=0.004)
box("SillDrip", ((PX0+PX1)/2, -0.105, PZ0-0.040), (PX1-PX0+0.02, 0.012, 0.008), DARKJOINT, bevel=0)
# gasket shadow line around frame
box("GasketT", ((PX0+PX1)/2, -0.004, PZ1-0.006), (PX1-PX0+0.02, 0.02, 0.014), RUBBER, bevel=0)
box("GasketB", ((PX0+PX1)/2, -0.004, PZ0+0.006), (PX1-PX0+0.02, 0.02, 0.014), RUBBER, bevel=0)
box("GasketL", (PX0+0.006, -0.004, (PZ0+PZ1)/2), (0.014, 0.02, PZ1-PZ0), RUBBER, bevel=0)
box("GasketR", (PX1-0.006, -0.004, (PZ0+PZ1)/2), (0.014, 0.02, PZ1-PZ0), RUBBER, bevel=0)

FY = 0.045          # frame centre depth (front face y=0.0)
FD = 0.09           # frame depth
FW = 0.062          # frame member width
# outer frame: stiles, head, sill rail, centre mullion
box("FrameL", (PX0+FW/2+0.008, FY, (PZ0+PZ1)/2), (FW, FD, PZ1-PZ0-0.016), FRAME, bevel=0.003)
box("FrameR", (PX1-FW/2-0.008, FY, (PZ0+PZ1)/2), (FW, FD, PZ1-PZ0-0.016), FRAME, bevel=0.003)
box("FrameT", ((PX0+PX1)/2, FY, PZ1-FW/2-0.008), (PX1-PX0-0.016, FD, FW), FRAME, bevel=0.003)
box("FrameB", ((PX0+PX1)/2, FY, PZ0+FW/2+0.008), (PX1-PX0-0.016, FD, FW), FRAME, bevel=0.003)
MULL_X = (PX0+PX1)/2
box("Mullion", (MULL_X, FY, (PZ0+PZ1)/2), (0.052, FD-0.012, PZ1-PZ0-2*FW-0.02), FRAME, bevel=0.003)
# frame face step detail (extrusion lip)
for nm, loc, dims in [
    ("LipL", (PX0+FW+0.012, 0.012, (PZ0+PZ1)/2), (0.010, 0.026, PZ1-PZ0-2*FW)),
    ("LipR", (PX1-FW-0.012, 0.012, (PZ0+PZ1)/2), (0.010, 0.026, PZ1-PZ0-2*FW)),
    ("LipT", ((PX0+PX1)/2, 0.012, PZ1-FW-0.012), (PX1-PX0-2*FW, 0.026, 0.010)),
    ("LipB", ((PX0+PX1)/2, 0.012, PZ0+FW+0.012), (PX1-PX0-2*FW, 0.026, 0.010)),
]:
    box(nm, loc, dims, FRAME, bevel=0.0015)
# frame screws (seated, on face)
for sx in (PX0+FW/2+0.008, PX1-FW/2-0.008):
    for sz in (PZ0+0.28, (PZ0+PZ1)/2, PZ1-0.28):
        screw(f"Scr{sx:.2f}_{sz:.2f}", sx, -0.0012, sz)
for sx in (PX0+0.35, PX1-0.35):
    screw(f"ScrT{sx:.2f}", sx, -0.0012, PZ1-FW/2-0.008)
    screw(f"ScrB{sx:.2f}", sx, -0.0012, PZ0+FW/2+0.008)

# bays
BAYS = [(PX0+FW+0.018, MULL_X-0.028), (MULL_X+0.028, PX1-FW-0.018)]
BZ0, BZ1 = PZ0+FW+0.018, PZ1-FW-0.018
BLADE_Y = 0.055
CHORD = 0.172
PITCH = 0.138
ang = math.radians(BLADE_DEG)

def blade_mesh(name, width):
    """Aerofoil-ish lens profile extruded along X, slight camber."""
    seg = 14
    prof = []
    for i in range(seg+1):            # top surface, front(-y) to back(+y)
        t = i/seg
        y = -CHORD/2 + CHORD*t
        z = 0.0075*math.sin(math.pi*t**0.85) + 0.004*math.sin(math.pi*t)
        prof.append((y, z))
    for i in range(seg, -1, -1):      # bottom surface back to front
        t = i/seg
        y = -CHORD/2 + CHORD*t
        z = -0.0055*math.sin(math.pi*t**0.9) + 0.004*math.sin(math.pi*t)
        prof.append((y, z))
    n = len(prof)
    verts, faces = [], []
    for x in (-width/2, width/2):
        for (y, z) in prof:
            verts.append((x, y, z))
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    faces.append(tuple(range(n-1, -1, -1)))
    faces.append(tuple(range(n, 2*n)))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    finish(ob, BLADE, bevel=0.0012, smooth=True)
    ob.data.materials.append(BLADE_UNDER)
    for fi in range(seg, 2*seg):   # bottom profile faces
        ob.data.polygons[fi].material_index = 1
    return ob

z_start = BZ0 + 0.072
n_blades = int((BZ1-0.072-z_start)//PITCH)+1
for bi, (bx0, bx1) in enumerate(BAYS):
    bw = bx1-bx0
    cx = (bx0+bx1)/2
    # side channels: web + front/back lips (U profile read)
    for side, chx in (("L", bx0+0.011), ("R", bx1-0.011)):
        box(f"ChanWeb{bi}{side}", (chx, BLADE_Y, (BZ0+BZ1)/2),
            (0.008, 0.105, BZ1-BZ0), FRAME, bevel=0.0015)
        lipx = chx + (0.013 if side == "L" else -0.013)
        box(f"ChanLipF{bi}{side}", (lipx, BLADE_Y-0.048, (BZ0+BZ1)/2),
            (0.034, 0.007, BZ1-BZ0), FRAME, bevel=0.0015)
        box(f"ChanLipB{bi}{side}", (lipx, BLADE_Y+0.048, (BZ0+BZ1)/2),
            (0.034, 0.007, BZ1-BZ0), FRAME, bevel=0.0015)
        # channel fixing screws on front lip
        for sz in (BZ0+0.22, (BZ0+BZ1)/2, BZ1-0.22):
            screw(f"ChanScr{bi}{side}{sz:.2f}", lipx, BLADE_Y-0.0525, sz, r=0.0034)
    for i in range(n_blades):
        z = z_start + i*PITCH
        bl = blade_mesh(f"Blade{bi}_{i:02d}", bw-0.030)
        bl.location = (cx, BLADE_Y + random.uniform(-0.0012, 0.0012),
                       z + random.uniform(-0.0012, 0.0012))
        bl.rotation_euler = (ang + math.radians(random.uniform(-0.8, 0.8)), 0, 0)
        # pivot caps + pins into channels
        for side, px in (("L", bx0+0.020), ("R", bx1-0.020)):
            cyl(f"Pivot{bi}{side}{i:02d}", (px, BLADE_Y, z), 0.0135, 0.010,
                BLACKMETAL, rot=(0, math.radians(90), 0), verts=24)
            cyl(f"Pin{bi}{side}{i:02d}", (px + (0.008 if side=="L" else -0.008), BLADE_Y, z),
                0.0045, 0.018, STEEL, rot=(0, math.radians(90), 0), verts=16)
    box(f"Headrail{bi}", (cx, BLADE_Y-0.018, BZ1-0.032), (bw-0.01, 0.075, 0.064), FRAME, bevel=0.003)
    box(f"BotRail{bi}", (cx, BLADE_Y-0.018, BZ0+0.028), (bw-0.01, 0.075, 0.056), FRAME, bevel=0.003)
    # tilt linkage bar near mullion side, link arms to blade front edges
    link_x = bx1-0.055 if bi == 0 else bx0+0.055
    front_y = BLADE_Y - (CHORD/2)*math.cos(ang) - 0.016
    front_dz = -(CHORD/2)*math.sin(ang)
    box(f"TiltBar{bi}", (link_x, front_y, z_start+front_dz+(n_blades-1)*PITCH/2),
        (0.016, 0.005, (n_blades-1)*PITCH+0.05), FRAME, bevel=0.0015)
    for i in range(n_blades):
        z = z_start + i*PITCH + front_dz
        box(f"LinkArm{bi}_{i:02d}", (link_x, front_y+0.009, z+0.004),
            (0.010, 0.020, 0.004), STEEL, bevel=0.001,
            rot=(math.radians(-18), 0, 0))
        cyl(f"LinkPin{bi}_{i:02d}", (link_x, front_y-0.001, z+0.004), 0.0032, 0.008,
            STEEL, rot=(math.radians(90),0,0), verts=14)

# control lever on right stile: escutcheon, boss, lever arm, grip
LX, LZ = PX1-FW/2-0.008, 1.12
box("LeverPlate", (LX, -0.004, LZ), (0.034, 0.008, 0.11), FRAME, bevel=0.003)
screw("LeverScrT", LX, -0.0092, LZ+0.042, r=0.0032)
screw("LeverScrB", LX, -0.0092, LZ-0.042, r=0.0032)
cyl("LeverBoss", (LX, -0.016, LZ), 0.013, 0.018, BLACKMETAL,
    rot=(math.radians(90),0,0), verts=24)
box("LeverArm", (LX-0.008, -0.030, LZ-0.045), (0.013, 0.010, 0.105), BLACKMETAL,
    bevel=0.003, rot=(0, math.radians(9), 0))
cyl("LeverGrip", (LX-0.0165, -0.032, LZ-0.098), 0.0105, 0.052, OAK,
    rot=(math.radians(90),0,0), verts=24)

# ---------------- v11 jamb dust (film strips + settled specks) ----------------
def uv_quad(name, corners, material):
    """corners: 4 xyz with UV (0,0)(1,0)(1,1)(0,1); u=0 is the dusty corner."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(corners, [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for loop, co in zip(me.loops, [(0,0),(1,0),(1,1),(0,1)]):
        uv.data[loop.index].uv = co
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(material)
    ob.visible_shadow = False
    return ob

# right jamb inner face (camera-visible), dust at back corner, fading front/up
RX = PX1-0.008-FW-0.0006
uv_quad("DustFilmRjamb",
        [(RX, 0.090, 0.372), (RX, 0.004, 0.372),
         (RX, 0.004, 1.50), (RX, 0.090, 1.50)], DUST_FILM_R)
# mullion left face
MX = MULL_X-0.026-0.0006
uv_quad("DustFilmMull",
        [(MX, 0.086, 0.372), (MX, 0.006, 0.372),
         (MX, 0.006, 1.28), (MX, 0.086, 1.28)], DUST_FILM_L)
# left jamb inner face (grazing, completeness)
LX2 = PX0+0.008+FW+0.0006
uv_quad("DustFilmLjamb",
        [(LX2, 0.090, 0.372), (LX2, 0.004, 0.372),
         (LX2, 0.004, 1.42), (LX2, 0.090, 1.42)], DUST_FILM_L)
# bottom rail top, dust at back junction fading to front arris
BZ_TOP = PZ0+0.008+FW+0.0006
uv_quad("DustFilmBotRail",
        [(PX0+0.07, 0.090, BZ_TOP), (PX0+0.07, 0.002, BZ_TOP),
         (PX1-0.07, 0.002, BZ_TOP), (PX1-0.07, 0.090, BZ_TOP)], DUST_FILM_B)
# stone sill top, dust against frame fading to front edge
uv_quad("DustFilmSill",
        [(PX0+0.02, 0.000, PZ0+0.0006), (PX0+0.02, -0.112, PZ0+0.0006),
         (PX1-0.02, -0.112, PZ0+0.0006), (PX1-0.02, 0.000, PZ0+0.0006)],
        DUST_FILM_S)

# settled specks: one merged mesh per alpha tier, irregular pentagons,
# clustered in corners with density falling off - never a repeating tile
_speck_verts = [[], [], []]
_speck_faces = [[], [], []]
def speck(center, axis_u, axis_v, r_u, r_v):
    tier = rng11.choices((0, 1, 2), weights=(0.5, 0.35, 0.15))[0]
    base = len(_speck_verts[tier])
    n = 5
    rot0 = rng11.uniform(0, 6.283)
    for i in range(n):
        a = rot0 + i*6.283/n
        rr = rng11.uniform(0.55, 1.0)
        p = [center[k] + axis_u[k]*math.cos(a)*r_u*rr
             + axis_v[k]*math.sin(a)*r_v*rr for k in range(3)]
        _speck_verts[tier].append(tuple(p))
    _speck_faces[tier].append(tuple(base+i for i in range(n)))

for _ in range(150):  # sill top, denser at both ends + against frame
    end = rng11.random() < 0.62
    x = (rng11.choice((rng11.uniform(PX0+0.02, PX0+0.30),
                       rng11.uniform(PX1-0.30, PX1-0.02))) if end
         else rng11.uniform(PX0+0.05, PX1-0.05))
    y = -0.105 + 0.105*(rng11.random()**1.7)  # bias toward frame
    speck((x, y, PZ0+0.0009), (1,0,0), (0,1,0),
          rng11.uniform(0.0016, 0.006), rng11.uniform(0.0012, 0.004))
for _ in range(110):  # bottom rail top, clustered at stiles/mullion
    x = rng11.choice((rng11.uniform(PX0+0.08, PX0+0.34),
                      rng11.uniform(MULL_X-0.16, MULL_X+0.16),
                      rng11.uniform(PX1-0.34, PX1-0.08)))
    y = 0.088 - 0.082*(rng11.random()**1.6)
    speck((x, y, BZ_TOP+0.0003), (1,0,0), (0,1,0),
          rng11.uniform(0.0016, 0.0055), rng11.uniform(0.0012, 0.0036))
for _ in range(80):  # right jamb face, low + back-corner biased
    z = 0.38 + 0.85*(rng11.random()**1.8)
    y = 0.088 - 0.080*(rng11.random()**1.5)
    speck((RX-0.0003, y, z), (0,1,0), (0,0,1),
          rng11.uniform(0.0012, 0.0036), rng11.uniform(0.0018, 0.006))
for _ in range(60):  # mullion left face, low
    z = 0.38 + 0.70*(rng11.random()**1.8)
    y = 0.084 - 0.074*(rng11.random()**1.5)
    speck((MX-0.0003, y, z), (0,1,0), (0,0,1),
          rng11.uniform(0.0012, 0.0032), rng11.uniform(0.0018, 0.005))
for bi, (bx0, bx1) in enumerate(BAYS):  # channel front-lip bottom corners
    for _ in range(45):
        x = rng11.choice((rng11.uniform(bx0+0.004, bx0+0.075),
                          rng11.uniform(bx1-0.075, bx1-0.004)))
        z = BZ0+0.02 + 0.55*(rng11.random()**1.9)
        speck((x, BLADE_Y-0.0522, z), (1,0,0), (0,0,1),
              rng11.uniform(0.0014, 0.004), rng11.uniform(0.0018, 0.0055))
for tier in range(3):
    me = bpy.data.meshes.new(f"JambDust{tier}")
    me.from_pydata(_speck_verts[tier], [], _speck_faces[tier])
    me.update()
    ob = bpy.data.objects.new(f"JambDust{tier}", me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(DUST_TIERS[tier])
    ob.visible_shadow = False

# glass + layered exterior depth (v11): sky glow far, two soft canopy
# masses at different depths for parallax through blade gaps; all shadowless
glass = plane("Glass", ((PX0+PX1)/2, 0.165, (PZ0+PZ1)/2),
              (PX1-PX0-0.02, PZ1-PZ0-0.02), GLASS, rot=(math.radians(90),0,0))
glass.visible_shadow = False
canopy_far = plane("CanopyFar", (0.72, 1.55, 2.05), (3.4, 2.0), CANOPY_FAR,
                   rot=(math.radians(90),0,0))
canopy_near = plane("CanopyNear", (1.45, 0.95, 0.78), (3.0, 1.7), CANOPY_NEAR,
                    rot=(math.radians(90),0,0))
for ob in (canopy_far, canopy_near):
    ob.visible_shadow = False
    ob.visible_diffuse = False
glow = plane("DaylightGlow", ((PX0+PX1)/2, 2.05, (PZ0+PZ1)/2),
             (PX1-PX0+3.4, PZ1-PZ0+2.8), GLOW, rot=(math.radians(90),0,0))
glow.visible_shadow = False
glow.visible_diffuse = False
# glossy-only room reflector behind camera (glass reflection source)
refl = plane("RoomReflector", (-0.7, -4.85, 1.7), (6.5, 3.4), REFLECTOR,
             rot=(math.radians(90),0,math.radians(180)))
refl.visible_camera = False
refl.visible_diffuse = False
refl.visible_shadow = False
refl.visible_transmission = False

# ---------------- bench (scale + interior grounding) ----------------
BENCH_X0, BENCH_X1, BENCH_Y, BENCH_H = 0.28, 1.92, -0.42, 0.40
# oak slatted top
for i in range(5):
    sy = BENCH_Y - 0.17 + i*0.085
    box(f"BenchSlat{i}", ((BENCH_X0+BENCH_X1)/2, sy, BENCH_H),
        (BENCH_X1-BENCH_X0, 0.076, 0.028), OAK, bevel=0.003)
# steel frame legs + stretchers
for lx in (BENCH_X0+0.07, BENCH_X1-0.07):
    for ly in (BENCH_Y-0.16, BENCH_Y+0.16):
        box(f"BenchLeg{lx:.2f}_{ly:.2f}", (lx, ly, BENCH_H/2-0.01),
            (0.028, 0.028, BENCH_H-0.03), BLACKMETAL, bevel=0.002)
        cyl(f"BenchFoot{lx:.2f}_{ly:.2f}", (lx, ly, 0.012), 0.026, 0.010,
            RUBBER, verts=20)
        contact_plane(f"FootAO{lx:.2f}_{ly:.2f}", (lx, ly, 0.0095), (0.15, 0.15), CONTACT)
    box(f"BenchSide{lx:.2f}", (lx, BENCH_Y, 0.10), (0.024, 0.35, 0.024),
        BLACKMETAL, bevel=0.002)
box("BenchStretcher", ((BENCH_X0+BENCH_X1)/2, BENCH_Y+0.16, 0.10),
    (BENCH_X1-BENCH_X0-0.14, 0.024, 0.024), BLACKMETAL, bevel=0.002)
# linen cushion with piping
ca = box("CushionA", (0.60, BENCH_Y, BENCH_H+0.058), (0.50, 0.40, 0.092), LINEN, bevel=0.036)
ca.rotation_euler = (0, 0, math.radians(0.7))
cb = box("CushionB", (1.13, BENCH_Y+0.006, BENCH_H+0.058), (0.50, 0.40, 0.092), LINEN, bevel=0.036)
cb.rotation_euler = (0, 0, math.radians(-0.5))
for nm, loc, dims in [
    ("PipeF", (0.86, BENCH_Y-0.202, BENCH_H+0.052), (1.0, 0.009, 0.009)),
    ("PipeB", (0.86, BENCH_Y+0.196, BENCH_H+0.052), (1.0, 0.009, 0.009)),
    ("PipeL", (0.355, BENCH_Y, BENCH_H+0.028), (0.008, 0.39, 0.008)),
    ("PipeR", (1.365, BENCH_Y, BENCH_H+0.028), (0.008, 0.39, 0.008)),
]:
    box(nm, loc, dims, RUGBORDER, bevel=0.003)
# cushion contact AO on slats (grounds cushions, darkens slat gaps at edges)
contact_plane("CushionAOA", (0.60, BENCH_Y, BENCH_H+0.0155), (0.57, 0.47),
              CONTACT_SOFT, rotz=math.radians(0.7))
contact_plane("CushionAOB", (1.13, BENCH_Y+0.006, BENCH_H+0.0155), (0.57, 0.47),
              CONTACT_SOFT, rotz=math.radians(-0.5))
contact_plane("ThrowAO", (1.62, BENCH_Y+0.01, BENCH_H+0.0155), (0.49, 0.41),
              CONTACT_SOFT)
# folded throw on bench right end (soft block, woven stripes via border strips)
box("Throw", (1.62, BENCH_Y+0.01, BENCH_H+0.045), (0.42, 0.34, 0.062), THROW, bevel=0.026)
box("ThrowFlap", (1.60, BENCH_Y-0.185, BENCH_H-0.028), (0.36, 0.028, 0.135),
    THROW, bevel=0.012, rot=(math.radians(4), 0, 0))
# cushion top seams (inset stitch lines) + covered buttons
for ci, ccx in enumerate((0.60, 1.13)):
    for nm, loc, dims in [
        (f"SeamF{ci}", (ccx, BENCH_Y-0.165, BENCH_H+0.103), (0.42, 0.006, 0.004)),
        (f"SeamB{ci}", (ccx, BENCH_Y+0.165, BENCH_H+0.103), (0.42, 0.006, 0.004)),
        (f"SeamL{ci}", (ccx-0.21, BENCH_Y, BENCH_H+0.103), (0.006, 0.33, 0.004)),
        (f"SeamR{ci}", (ccx+0.21, BENCH_Y, BENCH_H+0.103), (0.006, 0.33, 0.004)),
    ]:
        box(nm, loc, dims, RUGBORDER, bevel=0.001)
    for bi2, bx in enumerate((ccx-0.12, ccx+0.12)):
        cyl(f"CushBtn{ci}_{bi2}", (bx, BENCH_Y, BENCH_H+0.101), 0.011, 0.006,
            RUGBORDER, verts=18)
# throw woven stripes across top + fringe on flap hem
for i in range(3):
    box(f"ThrowStripe{i}", (1.62, BENCH_Y-0.08+i*0.08, BENCH_H+0.077),
        (0.40, 0.010, 0.004), RUGBORDER, bevel=0.002)
for i in range(13):
    cyl(f"Fringe{i}", (1.435+i*0.0275, BENCH_Y-0.198, BENCH_H-0.105),
        0.0022, 0.035, THROW, rot=(math.radians(4),0,0), verts=8)

# oak slat cladding panel on right return wall (interior detail, echoes louvers)
SLATBACK = surface("SlatBackingMat", (0.030,0.027,0.024), (0.065,0.058,0.050),
                   0.92, 0.97, big=2.0, mid=6.0, fine=600, bump_str=0.4,
                   bump_dist=0.0003, ao=0.10)
box("SlatBacking", (2.492, -0.62, 1.47), (0.016, 1.06, 2.86), SLATBACK, bevel=0)
for i in range(22):
    sy = -1.125 + i*0.048
    box(f"OakSlat{i}", (2.472, sy, 1.47), (0.026, 0.034, 2.86), OAK, bevel=0.002)
# v12 perimeter shadow gap: recessed dark reveal where panel meets plaster
box("SlatGapEndA", (2.486, -1.158, 1.47), (0.020, 0.014, 2.86), DARKJOINT, bevel=0)
box("SlatGapEndB", (2.486, -0.082, 1.47), (0.020, 0.014, 2.86), DARKJOINT, bevel=0)
box("SlatGapTop", (2.486, -0.62, 2.908), (0.020, 1.09, 0.014), DARKJOINT, bevel=0)
box("SlatGapBase", (2.480, -0.62, 0.020), (0.032, 1.06, 0.040), DARKJOINT, bevel=0)
# base AO: gradient up the panel foot + contact strip on the floor
uv_quad("SlatBaseAO",
        [(2.4575, -1.15, 0.0), (2.4575, -0.09, 0.0),
         (2.4575, -0.09, 0.38), (2.4575, -1.15, 0.38)], GRAD_AO_BASE)
uv_quad("SlatFloorAO",
        [(2.46, -1.15, 0.0095), (2.46, -0.09, 0.0095),
         (2.14, -0.09, 0.0095), (2.14, -1.15, 0.0095)], GRAD_AO_FLOOR)


# ---------------- v6 REALISM REBUILD (Alif: model -> real footage) ----------------
# CC0 Poly Haven: suburban_garden HDRI, painted_plaster_wall, wood_floor_worn,
# rough_linen, oak_veneer_01 (assets/, 1k). Photo PBR in world-space axes,
# real exterior through blades, lived-in props, foreground DOF plant.
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
if not os.path.isdir(ASSETS):
    ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "louvers-motion-v6", "assets")
if not os.path.isdir(ASSETS):
    ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "motion-v6", "assets")
def _img(name, srgb=True):
    im = bpy.data.images.load(os.path.join(ASSETS, name))
    im.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    return im
def photo_mat(name, tex, axes="XZ", repeat=2.4, tint=(1,1,1), rough_mul=1.0,
              bump_str=0.35, rand_tint=0.0):
    m, nd, lk = mat(name); b = bsdf(nd)
    geo = nd.new("ShaderNodeNewGeometry")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(geo.outputs["Position"], sep.inputs["Vector"])
    comb = nd.new("ShaderNodeCombineXYZ")
    lk.new(sep.outputs[axes[0]], comb.inputs["X"])
    lk.new(sep.outputs[axes[1]], comb.inputs["Y"])
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0/repeat, 1.0/repeat, 1.0)
    lk.new(comb.outputs["Vector"], mp.inputs["Vector"])
    def texnode(suffix, srgb):
        t = nd.new("ShaderNodeTexImage")
        _f2 = "%s_%s_2k.jpg" % (tex, suffix)
        t.image = _img(_f2 if os.path.exists(os.path.join(ASSETS,_f2))
                       else "%s_%s_1k.jpg" % (tex, suffix), srgb)
        t.extension = "REPEAT"
        lk.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    diff = texnode("diff", True)
    col = mixrgb(nd, lk, 1.0, diff.outputs["Color"], tint, "MULTIPLY")
    if rand_tint > 0:
        oi = nd.new("ShaderNodeObjectInfo")
        col = mixrgb(nd, lk, 1.0, col,
                     maprange(nd, lk, oi.outputs["Random"], 0, 1,
                              1-rand_tint, 1+rand_tint), "MULTIPLY")
    # large-scale tonal drift so photo texture never reads tiled/flat
    dn = noise(nd, lk, geo.outputs["Position"], 0.55, 3.0, 0.8)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, dn.outputs["Fac"], 0.25, 0.75, 0.90, 1.06),
                 "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    rough = texnode("rough", False)
    lk.new(mathop(nd, lk, "MULTIPLY", rough.outputs["Color"], rough_mul)
           if False else maprange(nd, lk, rough.outputs["Color"],
                                  0.0, 1.0, 0.25*rough_mul, 1.0*rough_mul),
           b.inputs["Roughness"])
    nor = texnode("nor_gl", False)
    nm = nd.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump_str
    lk.new(nor.outputs["Color"], nm.inputs["Color"])
    lk.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m

PLASTER_PH  = photo_mat("PlasterPhoto", "painted_plaster_wall", "XZ", 0.95, (0.81,0.75,0.65), 1.0, 0.65)
PLASTER_PH_S= photo_mat("PlasterPhotoSide", "painted_plaster_wall", "YZ", 0.95, (0.75,0.69,0.59), 1.0, 0.65)
CEIL_PH     = photo_mat("CeilPhoto", "painted_plaster_wall", "XY", 3.0, (1.10,1.08,1.04), 1.0, 0.25)
FLOOR_PH    = photo_mat("FloorPhoto", "wood_floor_worn", "XY", 2.3, (0.70,0.54,0.38), 0.8, 0.55)
OAK_PH      = photo_mat("OakPhoto", "oak_veneer_01", "XY", 0.85, (0.40,0.29,0.19), 0.8, 0.4, rand_tint=0.12)
OAK_PH_S    = photo_mat("OakPhotoSide", "oak_veneer_01", "YZ", 0.85, (0.58,0.48,0.37), 0.8, 0.4, rand_tint=0.16)
LINEN_PH    = photo_mat("LinenPhoto", "rough_linen", "XY", 0.34, (0.19,0.27,0.13), 1.0, 0.85, rand_tint=0.05)
THROW_PH    = photo_mat("ThrowPhoto", "rough_linen", "XY", 0.4, (0.53,0.32,0.11), 1.0, 0.85)
RUG_PH      = photo_mat("RugPhoto", "rough_linen", "XY", 0.30, (0.36,0.19,0.12), 1.0, 0.9)

def _assign(objs, material):
    for ob in objs:
        if ob and ob.data and hasattr(ob.data, "materials"):
            if ob.data.materials: ob.data.materials[0] = material
            else: ob.data.materials.append(material)
O = bpy.data.objects
_assign([O.get(n) for n in ("WallLeftA","WallLeftB","WallRight","WallLintel",
        "WallBelow","RevealL","RevealR")], PLASTER_PH)
_assign([O.get("WallSideR"), O.get("RevealT")], PLASTER_PH_S)
_assign([O.get("Ceiling")], CEIL_PH)
_assign([o for o in O if o.name.startswith("BenchSlat")], OAK_PH)
_assign([o for o in O if o.name.startswith("OakSlat")], OAK_PH_S)
_assign([O.get("CushionA"), O.get("CushionB")], LINEN_PH)
_assign([O.get("Throw"), O.get("ThrowFlap")], THROW_PH)
# hide CG tile floor + fake exterior planes; real wood floor + HDRI garden
for o in O:
    if o.name.startswith("Tile") or o.name in ("GroutBed","DaylightGlow",
                                               "CanopyFar","CanopyNear"):
        o.hide_render = True
floor = plane("WoodFloor", (-0.4, -2.0, 0.001), (6.4, 4.3), FLOOR_PH)
# rug under bench front (lived-in, catches light bars)
rug = box("RugMain", (0.55, -1.25, 0.006), (2.9, 1.9, 0.012), RUG_PH, bevel=0.004)
rug.rotation_euler = (0, 0, math.radians(-2.3))
_assign([O.get("CushionB")], photo_mat("LinenRust", "rough_linen", "XY", 0.34, (0.40,0.17,0.08), 1.0, 0.85))
for _o in O:
    if _o.name.startswith("OakSlat"):
        _o.location.x += random.Random(hash(_o.name) & 999).uniform(-0.004, 0.004)
# world: real garden HDRI (exterior view + natural fill)
wnt = world.node_tree; wnd, wlk = wnt.nodes, wnt.links
for n in list(wnd): wnd.remove(n)
wout = wnd.new("ShaderNodeOutputWorld")
wbg = wnd.new("ShaderNodeBackground"); wbg.inputs[1].default_value = 0.42
wenv = wnd.new("ShaderNodeTexEnvironment")
wenv.image = _img("greenwich_park_02_1k.hdr")
wtc = wnd.new("ShaderNodeTexCoord")
wmp = wnd.new("ShaderNodeMapping")
wmp.inputs["Rotation"].default_value = (0, 0, math.radians(float(os.environ.get("HDRI_ROT", "85"))))
wlk.new(wtc.outputs["Generated"], wmp.inputs["Vector"])
wlk.new(wmp.outputs["Vector"], wenv.inputs["Vector"])
wlk.new(wenv.outputs["Color"], wbg.inputs["Color"])
wlk.new(wbg.outputs["Background"], wout.inputs["Surface"])

def simple_mat(name, col, rough=0.8):
    m, nd, lk = mat(name); b = bsdf(nd)
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    return m
PAGE = simple_mat("BookPages", (0.72,0.68,0.60), 0.92)
BOOK1 = simple_mat("BookSage", (0.16,0.22,0.15), 0.75)
BOOK2 = simple_mat("BookClay", (0.38,0.16,0.09), 0.75)
CERAMIC = simple_mat("Ceramic", (0.15,0.19,0.16), 0.32)
LEAF = surface("LeafGreen", (0.03,0.09,0.025), (0.10,0.24,0.07), 0.55, 0.8,
               big=3.0, mid=12.0, fine=500, bump_str=0.6, bump_dist=0.0003)
POT = simple_mat("Terracotta", (0.34,0.15,0.09), 0.9)
# open book on cushion A (two page slabs, slight angle, cover under)
bk = box("BookCover", (0.58, BENCH_Y-0.02, BENCH_H+0.108), (0.34,0.24,0.008), BOOK1, bevel=0.002)
bk.rotation_euler = (0,0,math.radians(-14))
for i, dx in enumerate((-0.082, 0.082)):
    pg = box(f"BookPage{i}", (0.58+dx*0.97, BENCH_Y-0.02-dx*0.24, BENCH_H+0.116),
             (0.16,0.23,0.006), PAGE, bevel=0.001)
    pg.rotation_euler = (0, math.radians(3 if i else -3), math.radians(-14))
# stacked books + mug on bench slats front-left of cushions
box("BookStack1", (0.40, BENCH_Y-0.13, BENCH_H+0.032), (0.24,0.17,0.032), BOOK2, bevel=0.003).rotation_euler=(0,0,math.radians(6))
box("BookStack2", (0.41, BENCH_Y-0.13, BENCH_H+0.062), (0.21,0.15,0.026), BOOK1, bevel=0.003).rotation_euler=(0,0,math.radians(-4))
cyl("Mug", (1.47, BENCH_Y-0.14, BENCH_H+0.055), 0.038, 0.085, CERAMIC, verts=28)
cyl("MugCoffee", (1.47, BENCH_Y-0.14, BENCH_H+0.096), 0.033, 0.004,
    simple_mat("Coffee", (0.05,0.028,0.015), 0.15), verts=28)
# ceramic vase on sill left end
cyl("Vase", (0.24, -0.03, PZ0+0.075), 0.045, 0.15, CERAMIC, verts=28, bevel=0.01)
cyl("VaseNeck", (0.24, -0.03, PZ0+0.165), 0.026, 0.05, CERAMIC, verts=24)
# foreground chair back bottom-left (out-of-focus depth, real camera feel)
CHAIR = photo_mat("ChairOak", "oak_veneer_01", "XZ", 0.9, (0.55,0.46,0.38), 0.75, 0.3)
box("ChairTopRail", (-1.38, -2.52, 1.16), (0.62, 0.035, 0.11), CHAIR, bevel=0.012).rotation_euler=(0,0,math.radians(-7))
box("ChairMidRail", (-1.38, -2.52, 0.96), (0.58, 0.03, 0.07), CHAIR, bevel=0.01).rotation_euler=(0,0,math.radians(-7))
for _cx in (-1.64, -1.12):
    box("ChairPost", (_cx, -2.52, 0.62), (0.045, 0.04, 1.24), CHAIR, bevel=0.008)


# ---------------- v7 LIVED-IN OVERRIDE ----------------
# v6 tells: pale flat interior, weak sun bars, uniform slats, bench slab,
# empty walls. Fix: contrast light (above), deep colours, thick soft
# cushions + leaning pillows, sheer curtain, art, plant, sofa FG blur,
# rug border, per-blade/per-slat variation, wear/dust.
_v7 = random.Random(707)
# hide CG tells: wall joint lines, cushion seam/button/piping strips,
# throw stripes, ghost chair-back
for _o in list(bpy.data.objects):
    if _o.name.startswith(("JointV","JointH","JointSide","Seam","CushBtn","Pipe","ThrowStripe","Chair","PlantPot","PlantSoil","ArtFrame","ArtCanvas","ArtArch","ArtDisc","ArtBar","ThrowFold","OakSlat","SlatBacking","SlatGap","SlatBaseAO","SlatFloorAO","SideTable","TableBook","TableMug")):
        _o.hide_render = True
# bench: thicken slats, vary, lower shelf + books + basket under
for _o in bpy.data.objects:
    if _o.name.startswith("BenchSlat"):
        _o.scale = (1.0, _v7.uniform(0.92,1.08), 1.75)
        _o.location.z += _v7.uniform(-0.002,0.002)
for _i in range(4):
    box(f"BenchShelf{_i}", ((BENCH_X0+BENCH_X1)/2, BENCH_Y-0.14+_i*0.095, 0.13),
        (BENCH_X1-BENCH_X0-0.18, 0.082, 0.022), OAK_PH, bevel=0.003)
box("ShelfBook1", (0.55, BENCH_Y, 0.165), (0.30,0.22,0.045), BOOK2, bevel=0.004).rotation_euler=(0,0,math.radians(4))
box("ShelfBook2", (0.56, BENCH_Y, 0.205), (0.26,0.19,0.035), BOOK1, bevel=0.004).rotation_euler=(0,0,math.radians(-3))
_basket = cyl("Basket", (1.55, BENCH_Y-0.02, 0.17), 0.19, 0.32,
              photo_mat("BasketWeave","rough_linen","XZ",0.22,(0.52,0.38,0.24),1.0,0.9), verts=24)
_basket.scale = (1.0, 0.82, 1.0)
cyl("BasketRoll", (1.50, BENCH_Y-0.04, 0.38), 0.075, 0.30, THROW_PH, rot=(math.radians(8),0,math.radians(6)), verts=20)
cyl("BasketRoll2", (1.63, BENCH_Y+0.03, 0.36), 0.065, 0.26, LINEN_PH, rot=(math.radians(-6),0,math.radians(-9)), verts=20)
# cushions: thick, soft, asymmetric (kill slab read)
for _nm, _rz, _dx in (("CushionA", 2.6, -0.015), ("CushionB", -1.9, 0.02)):
    _o = bpy.data.objects[_nm]
    _o.scale = (1.03, 1.06, 1.55); _o.location.x += _dx; _o.location.z += 0.022
    _o.rotation_euler = (math.radians(_v7.uniform(-1.2,1.2)), 0, math.radians(_rz))
# leaning throw pillows against wall on bench
def _pillow(name, loc, tint, rz):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=(0.46,0.17,0.44)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv=o.modifiers.new("bev","BEVEL"); bv.width=0.075; bv.segments=4
    sd=o.modifiers.new("sub","SUBSURF"); sd.levels=2; sd.render_levels=2
    o.rotation_euler=(math.radians(-13),0,math.radians(rz))
    o.data.materials.append(photo_mat(name+"M","rough_linen","XZ",0.32,tint,1.0,0.85))
    for _p in o.data.polygons: _p.use_smooth=True
    return o
_pillow("PillowMustard",(0.50,-0.24,0.70),(0.56,0.34,0.09),5)
_pillow("PillowCream",(1.00,-0.23,0.68),(0.60,0.50,0.36),-7)
_pillow("PillowTeal",(1.47,-0.24,0.67),(0.07,0.23,0.22),3)
# throw: thicker + drape folds over bench front edge
_th = bpy.data.objects["Throw"]; _th.scale=(1.0,1.0,1.5); _th.location.z+=0.018
_th.rotation_euler=(0,0,math.radians(-4))
for _i in range(3):
    _f = box(f"ThrowFold{_i}", (1.50+_i*0.13, BENCH_Y-0.235, BENCH_H-0.06),
             (0.11,0.035,0.24), THROW_PH, bevel=0.016)
    _f.rotation_euler = (math.radians(6+_i*3), 0, math.radians(-4+_i*2))
# book on cushion lifts with thicker cushion
for _nm in ("BookCover","BookPage0","BookPage1"):
    bpy.data.objects[_nm].location.z += 0.045
# rug border + inner line + fringe (pattern read, sun bars pop on deep rust)
_rug_c, _rug_a = (0.55,-1.25), math.radians(-2.3)
def _rug_pt(dx, dy):
    return (_rug_c[0]+dx*math.cos(_rug_a)-dy*math.sin(_rug_a),
            _rug_c[1]+dx*math.sin(_rug_a)+dy*math.cos(_rug_a))
_bord = photo_mat("RugBorderM","rough_linen","XY",0.26,(0.16,0.18,0.24),1.0,0.9)
_line = photo_mat("RugLineM","rough_linen","XY",0.26,(0.72,0.58,0.40),1.0,0.9)
for _nm,_dx,_dy,_sx,_sy,_m in [
    ("RugBordF",0,-0.86,2.78,0.13,_bord),("RugBordB",0,0.86,2.78,0.13,_bord),
    ("RugBordL",-1.36,0,0.13,1.60,_bord),("RugBordR",1.36,0,0.13,1.60,_bord),
    ("RugLineF",0,-0.74,2.60,0.035,_line),("RugLineB",0,0.74,2.60,0.035,_line)]:
    _x,_y = _rug_pt(_dx,_dy)
    _b = box(_nm, (_x,_y,0.0135), (_sx,_sy,0.006), _m, bevel=0.002)
    _b.rotation_euler = (0,0,_rug_a)
for _i in range(26):
    _x,_y = _rug_pt(-1.35+_i*0.108, -1.00)
    _fr = cyl(f"RugFringe{_i}", (_x,_y,0.008), 0.0035, 0.11, _line,
              rot=(math.radians(90),0,_rug_a+_v7.uniform(-0.08,0.08)), verts=6)
# sheer linen curtain, left of panel, real folds + rod
_curt = photo_mat("CurtainM","rough_linen","XZ",0.30,(0.80,0.74,0.62),1.0,0.7)
for _n in _curt.node_tree.nodes:
    if _n.type=='BSDF_PRINCIPLED':
        _n.inputs["Alpha"].default_value = 0.92
        try:
            _n.inputs["Sheen Weight"].default_value = 0.5
        except KeyError: pass
_verts=[]; _faces=[]; _nx,_nz=28,20
for _iz in range(_nz+1):
    for _ix in range(_nx+1):
        _u=_ix/_nx; _x=-0.38+0.50*_u; _z=0.22+2.62*(_iz/_nz)
        _y=-0.20+0.065*math.sin(_u*math.pi*7+0.6)*(0.55+0.45*(1-_iz/_nz)) \
           +0.012*math.sin(_u*math.pi*17)
        _verts.append((_x,_y,_z))
for _iz in range(_nz):
    for _ix in range(_nx):
        _a=_iz*(_nx+1)+_ix; _faces.append((_a,_a+1,_a+_nx+2,_a+_nx+1))
_me=bpy.data.meshes.new("Curtain"); _me.from_pydata(_verts,[],_faces); _me.update()
_co=bpy.data.objects.new("Curtain",_me); bpy.context.collection.objects.link(_co)
_co.data.materials.append(_curt)
for _p in _co.data.polygons: _p.use_smooth=True
_sol=_co.modifiers.new("sol","SOLIDIFY"); _sol.thickness=0.004
cyl("CurtainRod", (0.10,-0.20,2.90), 0.011, 0.85, BLACKMETAL, rot=(0,math.radians(90),0), verts=16)
for _rx in (-0.30,0.50):
    cyl("RodFinial", (_rx,-0.20,2.90), 0.02, 0.03, BLACKMETAL, rot=(0,math.radians(90),0), verts=16)
# framed abstract art on left wall (breaks empty plaster)
box("ArtFrame", (-0.78,-0.025,1.78), (0.78,0.045,1.02), OAK_PH, bevel=0.006)
box("ArtCanvas", (-0.78,-0.052,1.78), (0.70,0.012,0.94),
    photo_mat("ArtCanvasM","rough_linen","XZ",0.5,(0.80,0.74,0.62),1.0,0.5), bevel=0.002)
box("ArtArch", (-0.86,-0.062,1.86), (0.34,0.006,0.58),
    simple_mat("ArtRust",(0.42,0.20,0.12),0.9), bevel=0.15)
cyl("ArtDisc", (-0.60,-0.062,1.52), 0.13, 0.006,
    simple_mat("ArtOlive",(0.28,0.34,0.20),0.9), rot=(math.radians(90),0,0), verts=32)
box("ArtBar", (-0.78,-0.062,1.38), (0.52,0.006,0.05),
    simple_mat("ArtInk",(0.10,0.11,0.13),0.9), bevel=0.004)
# floor plant left of bench: pot, stems, varied leaves
_pp=cyl("PlantPot", (-0.38,-0.52,0.21), 0.20, 0.42, POT, verts=24, bevel=0.015)
cyl("PlantSoil", (-0.38,-0.52,0.425), 0.185, 0.02,
    simple_mat("Soil",(0.08,0.055,0.035),1.0), verts=24)
_leaf_mats=[surface(f"LeafV{i}",(0.02,0.07,0.02),(0.09,0.22,0.06),0.5,0.75,
            big=3.0,mid=12.0,fine=400,bump_str=0.5,bump_dist=0.0003) for i in range(3)]
for _i in range(0):
    _a=_v7.uniform(0,6.283); _r=_v7.uniform(0.03,0.30); _h=_v7.uniform(0.55,1.55)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6,
        location=(-0.38+_r*math.cos(_a), -0.52+_r*math.sin(_a)*0.8, 0.42+_h))
    _lf=bpy.context.object; _lf.name=f"Leaf{_i}"
    _lf.scale=(_v7.uniform(0.05,0.10), _v7.uniform(0.015,0.03), _v7.uniform(0.10,0.20))
    _lf.rotation_euler=(_v7.uniform(-0.9,0.9),_v7.uniform(-0.7,0.7),_a)
    _lf.data.materials.append(_leaf_mats[_i%3])
    for _p in _lf.data.polygons: _p.use_smooth=True
for _i in range(0):
    _a=_i*0.9
    cyl(f"Stem{_i}", (-0.38+0.07*math.cos(_a),-0.52+0.06*math.sin(_a),0.75),
        0.008, 0.75, _leaf_mats[0], rot=(math.radians(_v7.uniform(-14,14)),
        math.radians(_v7.uniform(-14,14)),0), verts=8)
# sofa arm foreground-left, close + blurred (real camera depth)
_sofa = photo_mat("SofaM","rough_linen","XZ",0.36,(0.15,0.27,0.26),1.0,0.85)
_sa = box("SofaArm", (-1.30,-2.50,0.42), (0.95,0.62,0.72), _sofa, bevel=0.11)
_sa.rotation_euler=(0,0,math.radians(9))
_sc2 = box("SofaCushionFG", (-1.20,-2.60,0.80), (0.80,0.55,0.22), _sofa, bevel=0.09)
_sc2.rotation_euler=(math.radians(-4),0,math.radians(9))
_sp = box("SofaPillowFG", (-1.12,-2.48,0.90), (0.42,0.16,0.42),
          photo_mat("SofaPillowM","rough_linen","XZ",0.32,(0.45,0.26,0.15),1.0,0.85), bevel=0.08)
_sp.rotation_euler=(math.radians(-12),0,math.radians(18))
# side table + book + mug between sofa and bench
cyl("SideTableTop", (-0.52,-1.62,0.56), 0.26, 0.028, OAK_PH, verts=28)
cyl("SideTableLeg", (-0.52,-1.62,0.28), 0.022, 0.54, BLACKMETAL, verts=14)
cyl("SideTableBase", (-0.52,-1.62,0.02), 0.17, 0.025, BLACKMETAL, verts=24)
box("TableBook", (-0.58,-1.66,0.595), (0.24,0.17,0.032), BOOK1, bevel=0.003).rotation_euler=(0,0,math.radians(-11))
cyl("TableMug", (-0.40,-1.52,0.62), 0.037, 0.085, CERAMIC, verts=24)

# floor lamp, right corner
cyl("LampBase",(2.22,-0.72,0.02),0.14,0.03,BLACKMETAL,verts=24)
cyl("LampPole",(2.22,-0.72,0.80),0.014,1.55,BLACKMETAL,verts=14)
_shade=cyl("LampShade",(2.22,-0.72,1.62),0.19,0.26,
    photo_mat("ShadeM","rough_linen","XZ",0.3,(0.88,0.80,0.66),1.0,0.6),verts=28)
_shade.scale=(1.0,1.0,1.0)
# oak slat wall: depth/width/tint variation, no uniform barcode
_slat_vars=[OAK_PH_S,
    photo_mat("OakSlatDark","oak_veneer_01","YZ",0.8,(0.48,0.38,0.28),0.8,0.4,rand_tint=0.1),
    photo_mat("OakSlatLight","oak_veneer_01","YZ",0.8,(0.68,0.57,0.44),0.8,0.4,rand_tint=0.1)]
for _o in bpy.data.objects:
    if _o.name.startswith("OakSlat"):
        _o.location.x += _v7.uniform(-0.010,0.006)
        _o.scale = (1.0, _v7.uniform(0.82,1.22), 1.0)
        if _o.data.materials: _o.data.materials[0]=_v7.choice(_slat_vars)
# blades: per-blade tone variants + extra mechanical scatter
_blade_vars=[BLADE,
    anodised("BladeV2",(0.09,0.06,0.04),(0.27,0.19,0.12),0.42,0.58,brush_scale=280,metallic=0.72,aniso=0.6,edge_wear=0.14,micro_grain=0.14),
    anodised("BladeV3",(0.13,0.09,0.055),(0.36,0.26,0.17),0.32,0.48,brush_scale=330,metallic=0.76,aniso=0.68,edge_wear=0.08,micro_grain=0.10),
    anodised("BladeV4",(0.10,0.075,0.05),(0.30,0.22,0.15),0.48,0.64,brush_scale=260,metallic=0.68,aniso=0.5,edge_wear=0.18,micro_grain=0.16)]
for _o in bpy.data.objects:
    if _o.name.startswith("Blade"):
        if _o.data.materials: _o.data.materials[0]=_v7.choice(_blade_vars)
        _o.rotation_euler.x += math.radians(_v7.uniform(-1.5,1.5))
        _o.location.y += _v7.uniform(-0.0018,0.0018)
        _o.location.z += _v7.uniform(-0.0018,0.0018)
# faint room haze for sun shaft (very low density)
_vol = box("RoomHaze", (0.6,-1.1,1.45), (4.6,2.6,2.9), None, bevel=0)
_vm, _vnd, _vlk = mat("HazeVol")
_vout=_vnd["Material Output"]
for _lk in list(_vout.inputs["Surface"].links): _vlk.remove(_lk)
_pv=_vnd.new("ShaderNodeVolumePrincipled")
_pv.inputs["Density"].default_value=0.0018
_pv.inputs["Anisotropy"].default_value=0.55
_pv.inputs["Color"].default_value=(1.0,0.94,0.86,1)
_vlk.new(_pv.outputs["Volume"], _vout.inputs["Volume"])
_vol.data.materials.append(_vm)
_vol.visible_shadow=False
for _o in list(bpy.data.objects):
    if _o.name.startswith(("ArtFrame","ArtCanvas","ArtArch","ArtDisc","ArtBar",
        "ThrowFold","OakSlat","SlatBacking","SlatGap","SlatBaseAO","SlatFloorAO",
        "SideTable","TableBook","TableMug","PlantPot","PlantSoil")):
        _o.hide_render = True
for _o in list(bpy.data.objects):
    if _o.name.startswith(("SofaArm","SofaCushionFG","SofaPillowFG")):
        _o.hide_render = True
box("WallSlitFill", (-0.895, 0.052, 1.47), (0.07, 0.13, 2.95), PLASTER_PH, bevel=0)
for _i,_dy in enumerate((-0.52,-0.26,0.0,0.26,0.52)):
    _x,_y=_rug_pt(0,_dy)
    _st=box(f"RugStripe{_i}",(_x,_y,0.013),(2.45,0.045,0.005),_line,bevel=0.002)
    _st.rotation_euler=(0,0,_rug_a)
print("V7 override done")


# ---------------- v8 STILL-ONLY REALISM ----------------
# Alif: still confirm first, no motion. Kill v7 tells: uniform back-cushion
# row, basket blob, lamp, rug stripes, smooth walls, stiff curtain.
_v8 = random.Random(808)
for _o in list(bpy.data.objects):
    if _o.name.startswith(("Pillow","Basket","RugStripe","RugBord","RugLine",
        "RugFringe","Throw","ShelfBook")):
        _o.hide_render = True
# 2K captured PBR reassign
_wall8 = photo_mat("Wall8","painted_plaster_wall","XZ",1.25,(0.94,0.86,0.74),1.0,0.65)
_wall8s = photo_mat("Wall8S","painted_plaster_wall","YZ",1.25,(0.88,0.80,0.68),1.0,0.65)
_assign([bpy.data.objects.get(n) for n in ("WallLeftA","WallLeftB","WallRight",
    "WallLintel","WallBelow","RevealL","RevealR","WallSlitFill")], _wall8)
_assign([bpy.data.objects.get("WallSideR")], _wall8s)
_assign([bpy.data.objects.get("WoodFloor")],
        photo_mat("Floor8","wood_floor","XY",2.6,(0.80,0.68,0.54),0.75,0.5))
_assign([bpy.data.objects.get("RugMain")],
        photo_mat("Rug8","dirty_carpet","XY",1.9,(1.25,1.02,0.82),1.0,0.9))
for _o in bpy.data.objects:
    if _o.name.startswith("BenchSlat"):
        _o.data.materials[0] = photo_mat("Oak8","oak_veneer_01","XY",0.8,(0.48,0.37,0.26),0.8,0.4,rand_tint=0.1)
# seat cushions: boucle + wrinkle displacement (no perfect slabs)
def _wrinkle(ob, strength=0.010, scale=0.55):
    sd = ob.modifiers.new("wr_sub","SUBSURF"); sd.levels=3; sd.render_levels=3
    tex = bpy.data.textures.new(ob.name+"_wr","CLOUDS")
    tex.noise_scale = scale; tex.noise_depth = 3
    dp = ob.modifiers.new("wr_disp","DISPLACE")
    dp.texture = tex; dp.strength = strength; dp.mid_level = 0.5
    dp.texture_coords = "GLOBAL"
_ca = bpy.data.objects["CushionA"]; _cb = bpy.data.objects["CushionB"]
_ca.data.materials[0] = photo_mat("SeatOlive","linen_beige","XY",0.38,(0.15,0.23,0.09),1.0,0.9)
_cb.data.materials[0] = photo_mat("SeatRust","linen_beige","XY",0.38,(0.36,0.15,0.06),1.0,0.9)
_wrinkle(_ca, 0.02, 0.5); _wrinkle(_cb, 0.02, 0.62)
_ca.rotation_euler = (math.radians(1.5),0,math.radians(3.5))
_cb.rotation_euler = (math.radians(-1.0),0,math.radians(-2.5))
# two casual pillows only, overlapping, wrinkled boucle
def _pillow8(name, loc, tint, rot):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=(0.48,0.17,0.46)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv=o.modifiers.new("bev","BEVEL"); bv.width=0.08; bv.segments=4
    o.rotation_euler=rot
    o.data.materials.append(photo_mat(name+"M","linen_beige","XZ",0.38,tint,1.0,0.9))
    for _p in o.data.polygons: _p.use_smooth=True
    _wrinkle(o, 0.03, 0.45)
    return o
_pillow8("Pillow8A",(0.55,-0.26,0.71),(0.48,0.29,0.07),
         (math.radians(-16),math.radians(4),math.radians(9)))
_pillow8("Pillow8B",(1.38,-0.27,0.69),(0.04,0.19,0.18),
         (math.radians(-12),math.radians(-5),math.radians(-11)))
# draped throw over bench front: folded grid, not a block
_verts=[]; _faces=[]; _nx,_nz=26,16
for _iz in range(_nz+1):
    for _ix in range(_nx+1):
        _u=_ix/_nx; _v=_iz/_nz
        _x=1.52+0.52*_u
        if _v<0.45:  # on bench top, rumpled
            _y=-0.58+0.42*(_v/0.45); _z=0.565+0.018*math.sin(_u*19+_v*7)
        else:        # hanging front with folds
            _t=(_v-0.45)/0.55
            _y=-0.16-0.05*_t+0.028*math.sin(_u*math.pi*6)*(0.4+0.6*_t)
            _z=0.565-0.34*_t+0.012*math.sin(_u*23)
        _verts.append((_x,_y,_z))
for _iz in range(_nz):
    for _ix in range(_nx):
        _a=_iz*(_nx+1)+_ix; _faces.append((_a,_a+1,_a+_nx+2,_a+_nx+1))
_me=bpy.data.meshes.new("ThrowDrape"); _me.from_pydata(_verts,[],_faces); _me.update()
_td=bpy.data.objects.new("ThrowDrape",_me); bpy.context.collection.objects.link(_td)
_td.data.materials.append(photo_mat("Throw8","linen_beige","XY",0.38,(0.70,0.50,0.24),1.0,0.9))
for _p in _td.data.polygons: _p.use_smooth=True
_sol=_td.modifiers.new("sol","SOLIDIFY"); _sol.thickness=0.012
# curtain: 2K linen, deeper folds, pulled to left edge
_co = bpy.data.objects.get("Curtain")
if _co:
    _co.data.materials[0] = photo_mat("Curtain8","linen_beige","XZ",0.45,(0.88,0.82,0.70),1.0,0.8)
    _co.location.x -= 0.10
# dust motes in sun shaft
_mote_m, _mnd, _mlk = mat("Motes")
_mout=_mnd["Material Output"]
for _lk in list(_mout.inputs["Surface"].links): _mlk.remove(_lk)
_em=_mnd.new("ShaderNodeEmission")
_em.inputs["Color"].default_value=(1.0,0.86,0.62,1)
_em.inputs["Strength"].default_value=1.4
_mlk.new(_em.outputs["Emission"],_mout.inputs["Surface"])
for _i in range(170):
    _t=_v8.random()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=6,ring_count=4,
        location=(_v8.uniform(0.25,1.85)-0.25*_t, -0.05-1.15*_t,
                  _v8.uniform(0.5,2.3)-1.15*_t))
    _mo=bpy.context.object; _mo.name=f"Mote{_i}"
    _r=_v8.uniform(0.0011,0.0028); _mo.scale=(_r,_r,_r)
    _mo.data.materials.append(_mote_m); _mo.visible_shadow=False
for _o in list(bpy.data.objects):
    if _o.name.startswith(("Vase","ThrowDrape","Fringe")):
        _o.hide_render = True
# real scanned CC0 props (Poly Haven)
def _import_model(name, loc, target_h, rotz=0.0):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "models", name, name + ".gltf")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes: return
    import mathutils
    mins = [1e9]*3; maxs = [-1e9]*3
    for o in meshes:
        for c in o.bound_box:
            w = o.matrix_world @ mathutils.Vector(c)
            for i in range(3):
                mins[i] = min(mins[i], w[i]); maxs[i] = max(maxs[i], w[i])
    h = maxs[2]-mins[2]; s = target_h/h if h > 0 else 1.0
    cx, cy = (mins[0]+maxs[0])/2, (mins[1]+maxs[1])/2
    for o in new:
        if o.parent is None:
            o.scale = (o.scale[0]*s, o.scale[1]*s, o.scale[2]*s)
            o.location = (loc[0] + (o.location[0]-cx)*s,
                          loc[1] + (o.location[1]-cy)*s,
                          loc[2] + (o.location[2]-mins[2])*s)
            o.rotation_euler.z += rotz
    print("MODEL", name, "h", round(h,3), "scale", round(s,3), "objs", len(new))
_import_model("potted_plant_01", (-0.42,-0.62,0.0), 1.15, 0.6)
_import_model("wicker_basket_02", (1.58,-0.48,0.0), 0.40, 0.4)
_import_model("ceramic_vase_01", (1.78,-0.34,0.42), 0.30, 0.0)
_import_model("side_table_01", (-0.52,-2.02,0.0), 0.56, 0.3)
_ls=bpy.data.objects.get("LampShade")
if _ls: _ls.data.materials[0]=photo_mat("Shade8","linen_beige","XZ",0.4,(0.92,0.84,0.70),1.0,0.7)
print("V8 still override done")

# ---------------- v9 STILL-ONLY: root fix of v8 self-reject ----------------
# v8 tells: cushion smooth pastel slab, wall flat/empty, bench too clean,
# floor lamp CG. Fix: sculpted irregular cushions (sag/pinch/wrinkle/piping,
# boucle+linen weave), picture ledges + leaning frames both walls, skirting,
# bench wear + lived objects, lamp REMOVED, softer sun, 35mm lens.
_v9 = random.Random(909)
for _o in list(bpy.data.objects):
    if _o.name.startswith(("Lamp", "CushionA", "CushionB", "Pillow8",
                           "BookCover", "BookPage", "Mug", "MugCoffee")):
        _o.hide_render = True

def _fabric(name, tex, axes, repeat, tint):
    m = photo_mat(name, tex, axes, repeat, tint, 1.0, 0.65)
    for _n in m.node_tree.nodes:
        if _n.type == 'BSDF_PRINCIPLED':
            try:
                _n.inputs["Sheen Weight"].default_value = 0.0
                _n.inputs["Sheen Roughness"].default_value = 0.55
                _n.inputs["Sheen Color"].default_value = (*tint, 1)
            except KeyError:
                pass
    return m

def _soft_box(name, loc, dims, material, rot, seed, sag=0.0, dent=0.0,
              flop=0.0):
    """Subdivided cube, vertices sculpted: bulge, centre sag/dent, corner
    pinch, asymmetric low-freq wrinkle. No perfect slab silhouette."""
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = name; o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv = o.modifiers.new("bev", "BEVEL")
    bv.width = min(dims)*0.34; bv.segments = 4
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="bev")
    sd = o.modifiers.new("sub", "SUBSURF"); sd.levels = 2; sd.render_levels = 2
    bpy.ops.object.modifier_apply(modifier="sub")
    dx, dy, dz = dims[0]/2, dims[1]/2, dims[2]/2
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    for v in o.data.vertices:
        x, y, z = v.co.x/dx, v.co.y/dy, v.co.z/dz  # -1..1
        # corner pinch: pull extreme corners inward (sewn cushion ears)
        pinch = max(0.0, (abs(x)+abs(z)-1.55)) * 0.10
        v.co.x *= (1-pinch*0.5); v.co.z *= (1-pinch*0.5)
        # low-frequency asymmetric wrinkle along each axis
        w = (0.009*math.sin(3.1*x+ph[0])*math.sin(2.3*z+ph[1])
             + 0.006*math.sin(5.3*z+ph[2]+1.7*x)
             + 0.004*math.sin(7.1*x+ph[3])*math.cos(4.2*y+ph[4]))
        edge = (1-x*x)*(1-z*z)
        v.co.y += w * (0.35+0.65*max(0.0, edge)) * (1 if y >= 0 else -1)
        v.co.x += 0.004*math.sin(4.0*z+ph[5]) * (1-abs(x))
        if abs(z) > 0.45:
            v.co.z += (0.006*math.sin(3.7*x+ph[1])*math.cos(2.9*y+ph[3])) * (1 if z>0 else -1)
        # seat sag: top centre sinks where someone sat
        if sag and z > 0.3:
            v.co.z -= sag * math.exp(-(x*x*1.4 + y*y*1.8)) * z
        # pillow centre dent (buttonless slump) on front face
        if dent and y < -0.3:
            v.co.y += dent * math.exp(-(x*x*2.2 + z*z*2.2))
        # one corner flops down/out
        if flop and x > 0.55 and z > 0.55:
            v.co.z -= flop*(x-0.55)*(z-0.55)*2.2
            v.co.y -= flop*0.35*(x-0.55)
        # bottom slump: base spreads slightly
        if z < -0.6:
            v.co.x *= 1.025; v.co.y *= 1.03
    o.rotation_euler = rot
    o.data.materials.append(material)
    for _p in o.data.polygons:
        _p.use_smooth = True
    return o

def _piping(name, loc, w, h, rot, material, plane="XZ", r=0.0075):
    """Welt cord around cushion perimeter: rounded-rect curve, slight wobble."""
    pts = []
    hw, hh, cr = w/2, h/2, min(w, h)*0.20
    for cx, cz, a0 in ((hw-cr, hh-cr, 0), (-hw+cr, hh-cr, 90),
                       (-hw+cr, -hh+cr, 180), (hw-cr, -hh+cr, 270)):
        for i in range(7):
            a = math.radians(a0 + i*15)
            pts.append((cx+cr*math.cos(a), cz+cr*math.sin(a)))
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY"); sp.points.add(len(pts)-1)
    for i, (px, pz) in enumerate(pts):
        wob = 0.004*math.sin(i*1.7)
        if plane == "XZ":
            sp.points[i].co = (px, wob, pz, 1)
        else:  # XY (seat, horizontal)
            sp.points[i].co = (px, pz, wob, 1)
    sp.use_cyclic_u = True
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    cu.materials.append(material)
    return o

# --- seat cushions: deep olive / rust linen, sagging, piped, askew ---
_seatA_m = _fabric("Seat9Olive", "linen_beige", "XY", 0.16, (0.028, 0.085, 0.014))
_seatB_m = _fabric("Seat9Rust", "linen_beige", "XY", 0.16, (0.150, 0.038, 0.010))
_pipeA_m = _fabric("Pipe9Olive", "linen_beige", "XY", 0.16, (0.012, 0.030, 0.007))
_pipeB_m = _fabric("Pipe9Rust", "linen_beige", "XY", 0.16, (0.050, 0.015, 0.005))
_soft_box("Seat9A", (0.60, BENCH_Y-0.005, BENCH_H+0.075), (0.52, 0.42, 0.15),
          _seatA_m, (math.radians(1.2), math.radians(-0.8), math.radians(3.2)),
          11, sag=0.042, flop=0.05)
_piping("Seat9APipe", (0.60, BENCH_Y-0.005, BENCH_H+0.072), 0.50, 0.40,
        (0, 0, math.radians(3.2)), _pipeA_m, plane="XY")
_soft_box("Seat9B", (1.14, BENCH_Y+0.008, BENCH_H+0.072), (0.51, 0.41, 0.145),
          _seatB_m, (math.radians(-0.9), math.radians(1.1), math.radians(-2.4)),
          23, sag=0.038, flop=0.04)
_piping("Seat9BPipe", (1.14, BENCH_Y+0.008, BENCH_H+0.070), 0.49, 0.39,
        (0, 0, math.radians(-2.4)), _pipeB_m, plane="XY")

# --- back pillows: boucle ochre + deep teal, dented, leaning unevenly ---
_pilA_m = _fabric("Pil9Ochre", "rough_linen", "XZ", 0.16, (0.270, 0.105, 0.010))
_pilB_m = _fabric("Pil9Teal", "rough_linen", "XZ", 0.16, (0.008, 0.095, 0.085))
_pilC_m = _fabric("Pil9Clay", "linen_beige", "XZ", 0.16, (0.190, 0.065, 0.022))
_soft_box("Pil9A", (0.54, -0.255, 0.72), (0.47, 0.17, 0.45), _pilA_m,
          (math.radians(-15), math.radians(5), math.radians(8)), 31,
          dent=0.045, flop=0.06)
_piping("Pil9APipe", (0.54, -0.262, 0.72), 0.45, 0.43,
        (math.radians(-15), math.radians(5), math.radians(8)),
        _fabric("Pil9OchreP", "rough_linen", "XZ", 0.16, (0.16, 0.06, 0.006)))
_soft_box("Pil9B", (1.36, -0.265, 0.70), (0.46, 0.16, 0.44), _pilB_m,
          (math.radians(-12), math.radians(-6), math.radians(-10)), 47,
          dent=0.040, flop=0.05)
_piping("Pil9BPipe", (1.36, -0.272, 0.70), 0.44, 0.42,
        (math.radians(-12), math.radians(-6), math.radians(-10)),
        _fabric("Pil9TealP", "rough_linen", "XZ", 0.16, (0.005, 0.06, 0.055)))
# small lumbar pillow slumped in front, overlapping seat B (casual, not row)
_soft_box("Pil9C", (1.02, -0.40, 0.60), (0.40, 0.13, 0.24), _pilC_m,
          (math.radians(-24), math.radians(-4), math.radians(-14)), 59,
          dent=0.022, flop=0.04)

# --- walls: stronger plaster grain + skirting boards with bead ---
_wall9 = photo_mat("Wall9", "painted_plaster_wall", "XZ", 1.65,
                   (0.92, 0.84, 0.72), 1.0, 0.95)
_wall9s = photo_mat("Wall9S", "painted_plaster_wall", "YZ", 1.65,
                    (0.86, 0.78, 0.66), 1.0, 0.95)
_assign([bpy.data.objects.get(n) for n in ("WallLeftA", "WallLeftB",
        "WallRight", "WallLintel", "WallBelow", "RevealL", "RevealR",
        "WallSlitFill")], _wall9)
_assign([bpy.data.objects.get("WallSideR")], _wall9s)
_skirt_m = photo_mat("Skirt9", "painted_plaster_wall", "XZ", 0.8,
                     (0.78, 0.72, 0.62), 0.7, 0.4)
box("SkirtBoardL", (-0.85, -0.012, 0.055), (3.3, 0.024, 0.11), _skirt_m,
    bevel=0.003)
box("SkirtBeadL", (-0.85, -0.020, 0.112), (3.3, 0.012, 0.012), _skirt_m,
    bevel=0.004)
box("SkirtBoardR", (2.28, -0.012, 0.055), (0.56, 0.024, 0.11), _skirt_m,
    bevel=0.003)
_skirt_ms = photo_mat("Skirt9S", "painted_plaster_wall", "YZ", 0.8,
                      (0.74, 0.68, 0.58), 0.7, 0.4)
box("SkirtBoardS", (2.488, -1.15, 0.055), (0.024, 2.3, 0.11), _skirt_ms,
    bevel=0.003)
box("SkirtBeadS", (2.480, -1.15, 0.112), (0.012, 2.3, 0.012), _skirt_ms,
    bevel=0.004)
# outlet on side wall (scale cue where lamp was)
box("Outlet9", (2.492, -0.55, 0.32), (0.014, 0.086, 0.086),
    simple_mat("Outlet9M", (0.72, 0.70, 0.66), 0.5), bevel=0.004)

# --- picture ledges with leaning frames (depth, shadows, not flat art) ---
_book9a = simple_mat("Book9Sage", (0.012, 0.028, 0.013), 0.8)
_book9b = simple_mat("Book9Clay", (0.055, 0.016, 0.007), 0.8)
_frame_oak = photo_mat("FrameOak9", "oak_veneer_01", "XZ", 0.7,
                       (0.30, 0.20, 0.12), 0.7, 0.35)
_frame_blk = simple_mat("FrameBlk9", (0.045, 0.04, 0.038), 0.45)
_mat_m = _fabric("MatBoard9", "linen_beige", "XZ", 0.5, (0.80, 0.75, 0.64))

def _lean_frame(name, loc, w, h, frame_m, art_tint, rot):
    g = []
    g.append(box(name+"Back", loc, (w, 0.018, h), frame_m, bevel=0.004))
    g.append(box(name+"Mat", (loc[0], loc[1]-0.012, loc[2]),
                 (w-0.05, 0.006, h-0.05), _mat_m, bevel=0.001))
    g.append(box(name+"Art", (loc[0], loc[1]-0.017, loc[2]),
                 (w-0.17, 0.004, h-0.17),
                 _fabric(name+"ArtM", "painted_plaster_wall", "XZ", 0.9, art_tint),
                 bevel=0.001))
    arch = box(name+"Arch", (loc[0]-w*0.10, loc[1]-0.020, loc[2]+h*0.04),
               (w*0.34, 0.003, h*0.52),
               _fabric(name+"ArchM", "linen_beige", "XZ", 0.3,
                       (art_tint[0]*0.45, art_tint[1]*0.45, art_tint[2]*0.45)),
               bevel=min(w, h)*0.16)
    disc = cyl(name+"Disc", (loc[0]+w*0.16, loc[1]-0.020, loc[2]-h*0.16),
               min(w, h)*0.16, 0.003,
               _fabric(name+"DiscM", "linen_beige", "XZ", 0.3,
                       (art_tint[2]*1.4, art_tint[0]*0.8, art_tint[1]*0.6)),
               rot=(math.radians(90), 0, 0), verts=28)
    g += [arch, disc]
    for o in g:
        o.rotation_euler = rot
    return g

# left wall ledge (fills flat empty wall left of curtain)
box("LedgeL", (-0.80, -0.075, 1.52), (1.05, 0.13, 0.028), _frame_oak,
    bevel=0.004)
box("LedgeLLip", (-0.80, -0.135, 1.545), (1.05, 0.014, 0.035), _frame_oak,
    bevel=0.003)
for _bx in (-1.20, -0.40):
    box("LedgeLBracket", (_bx, -0.045, 1.455), (0.025, 0.07, 0.10),
        BLACKMETAL, bevel=0.003)
_lean_frame("FrameL1", (-1.02, -0.055, 1.83), 0.46, 0.58, _frame_oak,
            (0.20, 0.26, 0.13), (math.radians(-7), 0, math.radians(1.5)))
_lean_frame("FrameL2", (-0.70, -0.075, 1.76), 0.36, 0.44, _frame_blk,
            (0.42, 0.20, 0.09), (math.radians(-8), 0, math.radians(-2)))
_lean_frame("FrameL3", (-0.58, -0.095, 1.68), 0.24, 0.30, _frame_oak,
            (0.10, 0.22, 0.24), (math.radians(-9), 0, math.radians(3)))
# small stack of books + tiny vase on ledge end
box("LedgeBook1", (-0.46, -0.07, 1.555), (0.20, 0.14, 0.032), _book9b,
    bevel=0.003).rotation_euler = (0, 0, math.radians(4))
box("LedgeBook2", (-0.46, -0.07, 1.585), (0.17, 0.12, 0.026), _book9a,
    bevel=0.003).rotation_euler = (0, 0, math.radians(-3))

# right side-wall ledge where CG lamp stood: frames face into room (-X)
box("LedgeR", (2.425, -0.85, 1.42), (0.13, 1.15, 0.028), _frame_oak,
    bevel=0.004)
box("LedgeRLip", (2.365, -0.85, 1.445), (0.014, 1.15, 0.035), _frame_oak,
    bevel=0.003)
for _by in (-1.28, -0.42):
    box("LedgeRBracket", (2.455, _by, 1.355), (0.07, 0.025, 0.10),
        BLACKMETAL, bevel=0.003)
def _lean_frame_side(name, loc, w, h, frame_m, art_tint, tilt):
    g = []
    g.append(box(name+"Back", loc, (0.018, w, h), frame_m, bevel=0.004))
    g.append(box(name+"Mat", (loc[0]-0.012, loc[1], loc[2]),
                 (0.006, w-0.05, h-0.05), _mat_m, bevel=0.001))
    g.append(box(name+"Art", (loc[0]-0.017, loc[1], loc[2]),
                 (0.004, w-0.17, h-0.17),
                 _fabric(name+"ArtM", "painted_plaster_wall", "YZ", 0.9, art_tint),
                 bevel=0.001))
    arch = box(name+"Arch", (loc[0]-0.020, loc[1]-w*0.10, loc[2]+h*0.04),
               (0.003, w*0.34, h*0.52),
               _fabric(name+"ArchM", "linen_beige", "YZ", 0.3,
                       (art_tint[0]*0.45, art_tint[1]*0.45, art_tint[2]*0.45)),
               bevel=min(w, h)*0.16)
    disc = cyl(name+"Disc", (loc[0]-0.020, loc[1]+w*0.16, loc[2]-h*0.16),
               min(w, h)*0.16, 0.003,
               _fabric(name+"DiscM", "linen_beige", "YZ", 0.3,
                       (art_tint[2]*1.4, art_tint[0]*0.8, art_tint[1]*0.6)),
               rot=(0, math.radians(90), 0), verts=28)
    g += [arch, disc]
    for o in g:
        o.rotation_euler = (0, math.radians(tilt), 0)
    return g
_lean_frame_side("FrameR1", (2.445, -1.02, 1.72), 0.48, 0.60, _frame_blk,
                 (0.34, 0.26, 0.14), 7)
_lean_frame_side("FrameR2", (2.425, -0.60, 1.64), 0.34, 0.42, _frame_oak,
                 (0.14, 0.26, 0.18), 8)
# leaning floor frame against side wall, low (replaces lamp footprint)
_lean_frame_side("FrameR3", (2.40, -0.38, 0.42), 0.44, 0.78, _frame_oak,
                 (0.40, 0.22, 0.10), 10)

# --- bench wear + lived objects ---
_slat_ms = [photo_mat("Oak9a", "oak_veneer_01", "XY", 0.8, (0.46, 0.35, 0.24),
                      0.85, 0.45, rand_tint=0.14),
            photo_mat("Oak9b", "oak_veneer_01", "XY", 0.75, (0.38, 0.28, 0.19),
                      0.95, 0.5, rand_tint=0.14),
            photo_mat("Oak9c", "oak_veneer_01", "XY", 0.85, (0.52, 0.41, 0.29),
                      0.75, 0.4, rand_tint=0.12)]
for _i, _o in enumerate([o for o in bpy.data.objects
                         if o.name.startswith("BenchSlat")]):
    _o.data.materials[0] = _slat_ms[_i % 3]
    _o.rotation_euler.z += math.radians(_v9.uniform(-0.25, 0.25))
    _o.location.z += _v9.uniform(-0.0015, 0.0015)
# open book back on seat A, sunk into sag
_bk = box("Book9Cover", (0.58, BENCH_Y-0.03, BENCH_H+0.148),
          (0.34, 0.24, 0.008), _book9a, bevel=0.002)
_bk.rotation_euler = (math.radians(2), 0, math.radians(-16))
for _i, _dx in enumerate((-0.082, 0.082)):
    _pg = box(f"Book9Page{_i}", (0.58+_dx*0.96, BENCH_Y-0.03-_dx*0.28,
              BENCH_H+0.156), (0.16, 0.23, 0.005), PAGE, bevel=0.001)
    _pg.rotation_euler = (math.radians(2), math.radians(4 if _i else -4),
                          math.radians(-16))
# mug with handle on bench right, beside vase; small bowl; magazine stack
_mug_m = simple_mat("Mug9M", (0.11, 0.045, 0.018), 0.28)
cyl("Mug9", (1.60, BENCH_Y-0.13, BENCH_H+0.058), 0.037, 0.088, _mug_m,
    verts=28)
cyl("Mug9Coffee", (1.60, BENCH_Y-0.13, BENCH_H+0.099), 0.032, 0.004,
    simple_mat("Coffee9", (0.045, 0.025, 0.013), 0.12), verts=28)
bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.006,
    major_segments=20, minor_segments=8,
    location=(1.645, BENCH_Y-0.13, BENCH_H+0.058),
    rotation=(0, math.radians(90), 0))
_hd = bpy.context.object; _hd.name = "Mug9Handle"
_hd.data.materials.append(_mug_m)
cyl("Bowl9", (1.74, BENCH_Y+0.06, BENCH_H+0.032), 0.055, 0.045, CERAMIC,
    verts=28, bevel=0.012)
for _i, (_w, _d, _t, _rz, _m) in enumerate([
        (0.30, 0.22, 0.012, 7, _book9b), (0.28, 0.21, 0.010, -5, PAGE),
        (0.29, 0.215, 0.011, 12, _book9a)]):
    _mg = box(f"Mag9_{_i}", (0.38, BENCH_Y+0.10, BENCH_H+0.022+_i*0.012),
              (_w, _d, _t), _m, bevel=0.002)
    _mg.rotation_euler = (0, 0, math.radians(_rz))
# worn slippers under bench front (lived-in, asymmetric)
_slip_m = _fabric("Slipper9", "linen_beige", "XY", 0.3, (0.030, 0.015, 0.007))
for _i, (_sx, _sy, _rz) in enumerate([(0.72, -0.78, 14), (0.90, -0.84, -9)]):
    _sole = box(f"SlipSole{_i}", (_sx, _sy, 0.018), (0.105, 0.28, 0.022),
                _slip_m, bevel=0.010)
    _sole.rotation_euler = (0, 0, math.radians(_rz))
    _strap = box(f"SlipStrap{_i}", (_sx-0.02*math.sin(math.radians(_rz)),
                 _sy-0.055, 0.045), (0.10, 0.09, 0.035), _slip_m, bevel=0.016)
    _strap.rotation_euler = (math.radians(-8), 0, math.radians(_rz))
# lower shelf: book stack + folded cloth (bench not empty-clean below)
box("Shelf9Book1", (0.62, BENCH_Y, 0.165), (0.32, 0.23, 0.05), _book9b,
    bevel=0.004).rotation_euler = (0, 0, math.radians(5))
box("Shelf9Book2", (0.63, BENCH_Y, 0.208), (0.27, 0.20, 0.038), _book9a,
    bevel=0.004).rotation_euler = (0, 0, math.radians(-4))
_soft_box("Shelf9Cloth", (1.08, BENCH_Y+0.01, 0.185), (0.34, 0.26, 0.09),
          _fabric("Cloth9", "rough_linen", "XY", 0.16, (0.20, 0.13, 0.06)),
          (0, 0, math.radians(-7)), 71, sag=0.012)
for _o in list(bpy.data.objects):
    if _o.type == "MESH" and _o.location.y < -1.7 and _o.location.z < 0.75 \
            and not _o.name.startswith(("WoodFloor", "Rug", "Tile", "Grout")):
        _o.hide_render = True
        print("V9 hide FG", _o.name)
print("V9 still override done")

# ---------------- v10 STILL-ONLY: root fix of v9d tells ----------------
# Root causes found in v9 code: (1) fabric roughness came from the photo
# rough-map (mid-grey -> ~0.6) = vinyl sheen, sheen weight forced 0;
# (2) _lean_frame overwrote the disc cylinder rotation -> disc stood
# edge-on and protruded as a horizontal bar; art was 3D slabs, not print;
# (3) wrinkle amplitude ~9mm + perfect bevel = slab silhouette.
# Fix: matte fabric (rough .98, spec .12, sheen, strong boucle/linen
# normal), dense sculpted cushions (deep sag/dent, crease ridges, corner
# flop, base spread), flat generated print texture with paper grain in
# real frame bars, rebuilt curtain (irregular folds, uneven hem), suede
# slippers with insole+strap, plaster wall large-scale tonal drift.
for _o in list(bpy.data.objects):
    if _o.name.startswith(("Seat9", "Pil9", "FrameL", "FrameR", "Slip",
                           "Curtain", "Shelf9Cloth", "Book9", "Mote")) and \
            not _o.name.startswith("CurtainRod"):
        _o.hide_render = True

def _matte(m, rough=0.98, sheen=0.08, tint=(0.5,0.45,0.4)):
    nd, lk = m.node_tree.nodes, m.node_tree.links
    b = bsdf(nd)
    for _lk in list(b.inputs["Roughness"].links):
        lk.remove(_lk)
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = 0.12
        b.inputs["Sheen Weight"].default_value = sheen
        b.inputs["Sheen Roughness"].default_value = 0.6
        b.inputs["Sheen Color"].default_value = (*tint, 1)
    except KeyError:
        pass
    return m

def _fab10(name, tex, axes, repeat, tint, bump_str=1.4):
    # linen_beige maps are near-flat (diff std ~10/255): weave must be
    # procedural. 3D checker in object space = woven thread blocks on
    # every face + fibre noise tonal break-up.
    m = _matte(photo_mat(name, tex, axes, repeat, tint, 1.0, bump_str),
               tint=tint)
    nd, lk = m.node_tree.nodes, m.node_tree.links
    b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (150.0, 150.0, 150.0)
    lk.new(tc.outputs["Object"], mp.inputs["Vector"])
    chk = nd.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 1.0
    lk.new(mp.outputs["Vector"], chk.inputs["Vector"])
    src = b.inputs["Base Color"].links[0].from_socket
    for _lk in list(b.inputs["Base Color"].links):
        lk.remove(_lk)
    col = mixrgb(nd, lk, 1.0, src,
                 maprange(nd, lk, chk.outputs["Fac"], 0.0, 1.0, 0.86, 1.07),
                 "MULTIPLY")
    fn = noise(nd, lk, tc.outputs["Object"], 26.0, 4.0, 0.85)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, fn.outputs["Fac"], 0.25, 0.75, 0.88, 1.06),
                 "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    nsrc = b.inputs["Normal"].links[0].from_socket
    for _lk in list(b.inputs["Normal"].links):
        lk.remove(_lk)
    lk.new(bump(nd, lk, chk.outputs["Fac"], 1.0, 0.0016, nsrc),
           b.inputs["Normal"])
    return m

def _soft10(name, loc, dims, material, rot, seed, sag=0.0, dent=0.0,
            flop=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = name; o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv = o.modifiers.new("bev", "BEVEL")
    bv.width = min(dims) * 0.36; bv.segments = 5
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="bev")
    sd = o.modifiers.new("sub", "SUBSURF"); sd.levels = 3; sd.render_levels = 3
    bpy.ops.object.modifier_apply(modifier="sub")
    dx, dy, dz = dims[0]/2, dims[1]/2, dims[2]/2
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(8)]
    for v in o.data.vertices:
        x, y, z = v.co.x/dx, v.co.y/dy, v.co.z/dz
        pinch = max(0.0, (abs(x) + abs(z) - 1.45)) * 0.16
        v.co.x *= (1 - pinch*0.55); v.co.z *= (1 - pinch*0.55)
        # strong asymmetric wrinkle (was 9mm, now ~28mm peak)
        w = (0.013*math.sin(2.6*x + ph[0])*math.sin(2.1*z + ph[1])
             + 0.009*math.sin(4.7*z + ph[2] + 1.9*x)
             + 0.008*math.sin(6.3*x + ph[3])*math.cos(3.6*y + ph[4]))
        edge = max(0.0, (1-x*x)*(1-z*z))
        v.co.y += w * (0.3 + 0.7*edge) * (1 if y >= 0 else -1)
        # diagonal crease ridges running in from two corners (front face)
        if y < -0.25:
            for (cx, cz, sgn) in ((-1, 1, 1), (1, -1, -1)):
                d = abs((x-cx)*0.72 - (z-cz)*sgn*0.72)
                v.co.y -= 0.016 * math.exp(-d*d*38.0) * (0.4 + 0.6*edge)
        v.co.x += 0.010*math.sin(3.4*z + ph[5]) * (1-abs(x))
        if abs(z) > 0.4:
            v.co.z += 0.014*math.sin(3.1*x + ph[1])*math.cos(2.4*y + ph[3]) \
                * (1 if z > 0 else -1)
        if sag and z > 0.25:   # deep seat hollow, off-centre
            v.co.z -= sag * math.exp(-((x-0.15)**2*1.5 + (y+0.1)**2*2.0)) * z
            v.co.z -= sag*0.35 * math.exp(-((x+0.55)**2*3.0 + y*y*2.5)) * z
        if dent and y < -0.25:  # slumped front, off-centre
            v.co.y += dent * math.exp(-((x-0.12)**2*2.0 + (z+0.1)**2*2.0))
        if flop and x > 0.5 and z > 0.5:  # corner ears droop
            v.co.z -= flop*(x-0.5)*(z-0.5)*2.6
            v.co.y -= flop*0.5*(x-0.5)
        if flop and x < -0.6 and z > 0.6:
            v.co.z -= flop*0.6*(-x-0.6)*(z-0.6)*2.6
        v.co.x *= 1 - 0.11*max(0.0, z)**2
        if z < -0.55:           # base spreads under weight
            v.co.x *= 1.045; v.co.y *= 1.05
        if z > 0.75:            # top edge dips unevenly
            v.co.z -= 0.012*(0.5 + 0.5*math.sin(2.2*x + ph[6]))*(z-0.75)*4
    o.rotation_euler = rot
    o.data.materials.append(material)
    for _p in o.data.polygons:
        _p.use_smooth = True
    return o

# seat cushions: rough linen, visible weave normal, deep sag
_seatA10 = _fab10("Seat10Olive", "linen_beige", "XY", 0.14, (0.035, 0.100, 0.020), 1.5)
_seatB10 = _fab10("Seat10Rust", "linen_beige", "XY", 0.14, (0.17, 0.045, 0.012), 1.5)
_soft10("Seat10A", (0.60, BENCH_Y-0.008, BENCH_H+0.072), (0.53, 0.43, 0.155),
        _seatA10, (math.radians(1.6), math.radians(-1.2), math.radians(3.6)),
        111, sag=0.062, flop=0.07)
_piping("Seat10APipe", (0.60, BENCH_Y-0.008, BENCH_H+0.066), 0.505, 0.405,
        (0, 0, math.radians(3.6)),
        _fab10("Pipe10Olive", "linen_beige", "XY", 0.14, (0.035, 0.07, 0.018)),
        plane="XY", r=0.009)
_soft10("Seat10B", (1.145, BENCH_Y+0.010, BENCH_H+0.070), (0.52, 0.42, 0.15),
        _seatB10, (math.radians(-1.2), math.radians(1.4), math.radians(-2.8)),
        123, sag=0.056, flop=0.06)
_piping("Seat10BPipe", (1.145, BENCH_Y+0.010, BENCH_H+0.064), 0.495, 0.395,
        (0, 0, math.radians(-2.8)),
        _fab10("Pipe10Rust", "linen_beige", "XY", 0.14, (0.14, 0.045, 0.015)),
        plane="XY", r=0.009)
# back pillows: wool boucle (visible loop grain), dented, uneven lean
_pilA10 = _fab10("Pil10Ochre", "linen_beige", "XZ", 0.14, (0.30, 0.115, 0.012), 1.7)
_pilB10 = _fab10("Pil10Teal", "linen_beige", "XZ", 0.14, (0.010, 0.105, 0.090), 1.7)
_pilC10 = _fab10("Pil10Clay", "linen_beige", "XZ", 0.14, (0.21, 0.070, 0.020), 1.5)
_soft10("Pil10A", (0.545, -0.275, 0.685), (0.53, 0.19, 0.41), _pilA10,
        (math.radians(-25), math.radians(7), math.radians(10)), 131,
        dent=0.048, flop=0.13)
_piping("Pil10APipe", (0.545, -0.283, 0.685), 0.50, 0.385,
        (math.radians(-25), math.radians(7), math.radians(10)),
        _fab10("Pil10OchreP", "linen_beige", "XZ", 0.14, (0.24, 0.11, 0.02)),
        r=0.009)
_soft10("Pil10B", (1.365, -0.285, 0.670), (0.52, 0.185, 0.40), _pilB10,
        (math.radians(-22), math.radians(-8), math.radians(-12)), 147,
        dent=0.044, flop=0.12)
_piping("Pil10BPipe", (1.365, -0.293, 0.670), 0.49, 0.375,
        (math.radians(-22), math.radians(-8), math.radians(-12)),
        _fab10("Pil10TealP", "linen_beige", "XZ", 0.14, (0.012, 0.10, 0.09)),
        r=0.009)
_soft10("Pil10C", (1.015, -0.415, 0.595), (0.41, 0.135, 0.245), _pilC10,
        (math.radians(-27), math.radians(-5), math.radians(-15)), 159,
        dent=0.034, flop=0.06)
# rumpled throw draped over seat A front edge (breaks slab edge, lived-in)
_verts = []; _faces = []; _nx, _nz = 34, 22
for _iz in range(_nz+1):
    for _ix in range(_nx+1):
        _u = _ix/_nx; _v = _iz/_nz
        _x = 0.34 + 0.38*_u + 0.02*math.sin(_v*5.0)
        if _v < 0.42:
            _y = -0.60 + 0.34*(_v/0.42)
            _z = 0.548 + 0.010*math.sin(_u*17+_v*9) + 0.005*math.sin(_u*31)
        else:
            _t = (_v-0.42)/0.58
            _y = -0.26 - 0.12*_t + 0.052*math.sin(_u*math.pi*5.3+0.8)*(0.3+0.7*_t)
            _z = 0.548 - 0.34*_t + 0.016*math.sin(_u*23+1.0)*(1-_t*0.5)
        _verts.append((_x, _y, _z))
for _iz in range(_nz):
    for _ix in range(_nx):
        _a = _iz*(_nx+1)+_ix; _faces.append((_a, _a+1, _a+_nx+2, _a+_nx+1))
_me = bpy.data.meshes.new("Throw10"); _me.from_pydata(_verts, [], _faces); _me.update()
_td = bpy.data.objects.new("Throw10", _me); bpy.context.collection.objects.link(_td)
_td.data.materials.append(_fab10("Throw10M", "linen_beige", "XY", 0.14,
                                 (0.42, 0.28, 0.12), 1.6))
for _p in _td.data.polygons:
    _p.use_smooth = True
_sol = _td.modifiers.new("sol", "SOLIDIFY"); _sol.thickness = 0.016

# --- flat print art: generated paper-grain print, real frame bars ---
import numpy as _np
def _print_image(name, seed, sky, hill1, hill2, sun_c):
    W, H = 448, 560
    rng = _np.random.default_rng(seed)
    yy, xx = _np.mgrid[0:H, 0:W].astype(_np.float32)
    u, v = xx/W, yy/H  # v=0 bottom in Blender image space
    img = _np.zeros((H, W, 3), _np.float32)
    for c in range(3):  # sky gradient
        img[:, :, c] = sky[0][c]*(1-v) + sky[1][c]*v
    sun = ((u-0.66)**2 + ((v-0.68)*1.25)**2) < 0.030
    for c in range(3):
        img[:, :, c] = _np.where(sun, sun_c[c], img[:, :, c])
    arch = ((u-0.34)**2 + ((v-0.52)*1.25)**2 < 0.045) & (v > 0.30)
    arch |= (abs(u-0.34) < 0.21) & (v >= 0.16) & (v <= 0.52)
    for c in range(3):
        img[:, :, c] = _np.where(arch, hill1[c], img[:, :, c])
    ridge = 0.30 + 0.10*_np.sin(u*5.1+seed) + 0.04*_np.sin(u*11.7)
    hill = v < ridge
    for c in range(3):
        img[:, :, c] = _np.where(hill, hill2[c], img[:, :, c])
    # brush streaks + paper grain + slight vignette
    streak = _np.convolve(rng.normal(0, 1, W*4), _np.ones(24)/24, "same")[:W]
    img *= (1 + 0.045*streak[None, :, None] + rng.normal(0, 0.028, (H, W, 1)))
    img *= (1 - 0.10*(((u-0.5)**2 + (v-0.5)**2)*2))[..., None]
    im = bpy.data.images.new(name, W, H, alpha=False)
    im.colorspace_settings.name = "sRGB"
    px = _np.ones((H, W, 4), _np.float32)
    px[:, :, :3] = _np.clip(img, 0, 1)
    im.pixels = px.ravel().tolist()
    im.update()
    return im

def _print_mat(name, seed, sky, h1, h2, sun_c):
    m, nd, lk = mat(name); b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    t = nd.new("ShaderNodeTexImage")
    t.image = _print_image(name+"Img", seed, sky, h1, h2, sun_c)
    lk.new(tc.outputs["UV"], t.inputs["Vector"])
    lk.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.92
    try:
        b.inputs["Specular IOR Level"].default_value = 0.18
    except KeyError:
        pass
    gn = noise(nd, lk, tc.outputs["UV"], 260, 2.0, 0.8)
    lk.new(bump(nd, lk, gn.outputs["Fac"], 0.7, 0.00012), b.inputs["Normal"])
    return m

_PRINTS = [
    _print_mat("Print10A", 3, ((0.82,0.74,0.58),(0.62,0.66,0.55)),
               (0.30,0.38,0.24), (0.16,0.22,0.13), (0.85,0.55,0.25)),
    _print_mat("Print10B", 7, ((0.85,0.76,0.62),(0.70,0.58,0.44)),
               (0.55,0.30,0.16), (0.34,0.19,0.11), (0.30,0.42,0.40)),
    _print_mat("Print10C", 11, ((0.78,0.78,0.70),(0.50,0.62,0.60)),
               (0.14,0.34,0.34), (0.09,0.22,0.22), (0.82,0.62,0.30)),
    _print_mat("Print10D", 17, ((0.86,0.78,0.64),(0.66,0.60,0.48)),
               (0.42,0.34,0.20), (0.24,0.20,0.12), (0.58,0.28,0.15)),
]
_mat10 = _fab10("MatBoard10", "linen_beige", "XZ", 0.5, (0.82, 0.77, 0.66), 0.8)

def _frame10(name, loc, w, h, frame_m, print_m, rot, side=False):
    """Frame bars + mat + FLAT print plane (correct UV facing)."""
    from mathutils import Euler as _Euler
    g = []; d = 0.030
    if not side:
        g.append(box(name+"Back", loc, (w, 0.012, h), frame_m, bevel=0.002))
        g.append(box(name+"Mat", (loc[0], loc[1]-0.009, loc[2]),
                     (w-0.045, 0.004, h-0.045), _mat10, bevel=0.001))
        _pr = plane(name+"Print", (loc[0], loc[1]-0.012, loc[2]),
                    (w-0.16, h-0.16), print_m)
        _base = Vector((0, -1, 0)).to_track_quat("Z", "Y")
        for nm, lx, lz, dw, dh in (("T", 0, h/2-0.020, w, 0.040),
                                   ("B", 0, -h/2+0.020, w, 0.040),
                                   ("L", -w/2+0.020, 0, 0.040, h-0.080),
                                   ("R", w/2-0.020, 0, 0.040, h-0.080)):
            g.append(box(name+"Bar"+nm, (loc[0]+lx, loc[1]-0.014, loc[2]+lz),
                         (dw, d, dh), frame_m, bevel=0.003))
    else:
        g.append(box(name+"Back", loc, (0.012, w, h), frame_m, bevel=0.002))
        g.append(box(name+"Mat", (loc[0]-0.009, loc[1], loc[2]),
                     (0.004, w-0.045, h-0.045), _mat10, bevel=0.001))
        _pr = plane(name+"Print", (loc[0]-0.012, loc[1], loc[2]),
                    (w-0.16, h-0.16), print_m)
        _base = Vector((-1, 0, 0)).to_track_quat("Z", "Y")
        for nm, ly, lz, dw, dh in (("T", 0, h/2-0.020, w, 0.040),
                                   ("B", 0, -h/2+0.020, w, 0.040),
                                   ("L", -w/2+0.020, 0, 0.040, h-0.080),
                                   ("R", w/2-0.020, 0, 0.040, h-0.080)):
            g.append(box(name+"Bar"+nm, (loc[0]-0.014, loc[1]+ly, loc[2]+lz),
                         (d, dw, dh), frame_m, bevel=0.003))
    for o in g:
        o.rotation_euler = rot
    _pr.rotation_mode = "QUATERNION"
    _pr.rotation_quaternion = _Euler(rot).to_quaternion() @ _base
    return g


_frame10("Frame10L1", (-1.02, -0.055, 1.83), 0.46, 0.58, _frame_oak,
         _PRINTS[0], (math.radians(-7), 0, math.radians(1.5)))
_frame10("Frame10L2", (-0.70, -0.078, 1.76), 0.36, 0.44, _frame_blk,
         _PRINTS[1], (math.radians(-8), 0, math.radians(-2)))
_frame10("Frame10L3", (-0.575, -0.098, 1.68), 0.24, 0.30, _frame_oak,
         _PRINTS[2], (math.radians(-9), 0, math.radians(3)))
_frame10("Frame10R1", (2.445, -1.02, 1.72), 0.48, 0.60, _frame_blk,
         _PRINTS[3], (0, math.radians(7), 0), side=True)
_frame10("Frame10R2", (2.425, -0.60, 1.64), 0.34, 0.42, _frame_oak,
         _PRINTS[2], (0, math.radians(8), 0), side=True)
_frame10("Frame10R3", (2.40, -0.38, 0.42), 0.44, 0.78, _frame_oak,
         _PRINTS[1], (0, math.radians(10), 0), side=True)

# --- walls: plaster grain + large tonal drift + faint vertical streaks ---
def _wall10(name, axes, tint):
    m = photo_mat(name, "painted_plaster_wall", axes, 0.85, tint, 1.0, 1.5)
    nd, lk = m.node_tree.nodes, m.node_tree.links
    b = bsdf(nd)
    src = b.inputs["Base Color"].links[0].from_socket
    for _lk in list(b.inputs["Base Color"].links):
        lk.remove(_lk)
    geo = nd.new("ShaderNodeNewGeometry")
    dn = noise(nd, lk, geo.outputs["Position"], 0.75, 4.0, 0.85)
    col = mixrgb(nd, lk, 1.0, src,
                 maprange(nd, lk, dn.outputs["Fac"], 0.22, 0.78, 0.80, 1.09),
                 "MULTIPLY")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (7.0, 7.0, 0.35)
    lk.new(geo.outputs["Position"], mp.inputs["Vector"])
    sn = noise(nd, lk, mp.outputs["Vector"], 1.6, 3.0, 0.8)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, sn.outputs["Fac"], 0.3, 0.7, 0.93, 1.03),
                 "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    for _lk in list(b.inputs["Roughness"].links):
        lk.remove(_lk)
    b.inputs["Roughness"].default_value = 0.96
    return m

_assign([bpy.data.objects.get(n) for n in ("WallLeftA", "WallLeftB",
        "WallRight", "WallLintel", "WallBelow", "RevealL", "RevealR",
        "WallSlitFill")], _wall10("Wall10", "XZ", (0.94, 0.86, 0.74)))
_assign([bpy.data.objects.get("WallSideR")],
        _wall10("Wall10S", "YZ", (0.88, 0.80, 0.68)))

# --- curtain rebuilt: irregular folds, drift, uneven hem, slight pool ---
_verts = []; _faces = []; _nx, _nz = 72, 44
_cr = random.Random(1010)
_fph = [_cr.uniform(0, 6.28) for _ in range(5)]
for _iz in range(_nz+1):
    for _ix in range(_nx+1):
        _u = _ix/_nx; _v = _iz/_nz  # v=0 hem, 1 top
        _gather = 0.82 + 0.18*(1-_v)          # narrower at rod
        _x = -0.14 + ( _u-0.5)*0.52*_gather + 0.035*math.sin(_v*2.6+0.4)*(1-_v)
        _hem = 0.10 + 0.055*math.sin(_u*9.0+1.3) + 0.03*math.sin(_u*23.0)
        _z = _hem + (2.86-_hem)*_v
        _amp = 0.045 + 0.055*(1-_v)**1.4       # folds open toward hem
        _y = -0.205 + _amp*math.sin(_u*math.pi*6.4 + _fph[0]
                                     + 0.9*math.sin(_v*3.1+_u*4.0))
        _y += 0.020*math.sin(_u*math.pi*13.7 + _fph[1] + _v*2.0)
        _y += 0.008*math.sin(_u*math.pi*29.0 + _fph[2])
        if _v < 0.06:                          # hem kicks out, slight pool
            _y -= 0.05*(0.06-_v)/0.06*(0.6+0.4*math.sin(_u*12.0))
        _verts.append((_x, _y, _z))
for _iz in range(_nz):
    for _ix in range(_nx):
        _a = _iz*(_nx+1)+_ix; _faces.append((_a, _a+1, _a+_nx+2, _a+_nx+1))
_me = bpy.data.meshes.new("Curtain10"); _me.from_pydata(_verts, [], _faces); _me.update()
_co = bpy.data.objects.new("Curtain10", _me); bpy.context.collection.objects.link(_co)
_co.data.materials.append(_fab10("Curtain10M", "linen_beige", "XZ", 0.14,
                                 (0.80, 0.72, 0.58), 1.3))
for _p in _co.data.polygons:
    _p.use_smooth = True
_sol = _co.modifiers.new("sol", "SOLIDIFY"); _sol.thickness = 0.0035

# --- slippers: tan suede, insole, strap arc, toe upturn, worn asymmetry ---
_suede = _fab10("Slipper10M", "linen_beige", "XY", 0.14, (0.20, 0.09, 0.035), 1.4)
_insole = _fab10("Insole10M", "linen_beige", "XY", 0.25, (0.38, 0.26, 0.15), 1.0)
for _i, (_sx, _sy, _rz, _lift) in enumerate([(0.70, -0.80, 16, 0.0),
                                             (0.92, -0.86, -11, 0.012)]):
    _sole = _soft10(f"Slip10Sole{_i}", (_sx, _sy, 0.020+_lift),
                    (0.105, 0.285, 0.030), _suede,
                    (math.radians(-3), 0, math.radians(_rz)), 201+_i,
                    sag=0.008, flop=0.02)
    _in = box(f"Slip10In{_i}", (_sx, _sy+0.012, 0.037+_lift),
              (0.082, 0.24, 0.006), _insole, bevel=0.003)
    _in.rotation_euler = (math.radians(-3), 0, math.radians(_rz))
    _st = box(f"Slip10Strap{_i}", (_sx-0.045*math.sin(math.radians(_rz)),
              _sy-0.058, 0.052+_lift), (0.096, 0.068, 0.020), _suede,
              bevel=0.008)
    _st.rotation_euler = (math.radians(-16), 0, math.radians(_rz))
# folded cloth on lower shelf, soft not slab
_soft10("Shelf10Cloth", (1.08, BENCH_Y+0.01, 0.185), (0.34, 0.26, 0.095),
        _fab10("Cloth10", "linen_beige", "XY", 0.14, (0.24, 0.14, 0.06), 1.5),
        (0, 0, math.radians(-7)), 211, sag=0.03, flop=0.04)
print("V10 still override done")


_rod = bpy.data.objects.get("CurtainRod")
if _rod: _rod.location.x = -0.14


# ---------------- v11 ROOT SIMPLIFY (real-life gate) ----------------
# v10e tells were mostly fake props. Remove them; product = louvers.
# No frames/ledges/plant/slippers/throw/piping/lumbar/basket/books/vase.
_HIDE11=("Pil10","Seat10","Frame10","Ledge","Slip10","Throw10","Pil10C","Shelf10","Shelf9",
 "Book","Mug","Bowl","Vase","Basket","Plant","potted","ceramic","wicker",
 "side_table","Outlet","RugBord","RugLine","RugFringe","Sofa","Chair","Lamp","Art")
for _o in list(bpy.data.objects):
    if _o.name.startswith(_HIDE11) or _o.name.endswith("Pipe"):
        _o.hide_render=True
# pillows/seats: sink + rotate more casually, no piping loops to read fake
for _n,_dz,_rz in (("Pil10A",-0.035,4),("Pil10B",-0.045,-5),("Seat10A",-0.012,0),("Seat10B",-0.014,0)):
    _o=bpy.data.objects.get(_n)
    if _o:
        _o.location.z+=_dz; _o.rotation_euler.z+=math.radians(_rz)
# curtain: pull further left, mostly out of tighter frame (soft FG edge)
_c=bpy.data.objects.get("Curtain10")
if _c: _c.location.x-=0.16
# stronger captured-texture feel: walls/floor less flat via exposure in post
sc.view_settings.exposure=-0.62
for _o in list(bpy.data.objects):
    if any(k in _o.name for k in ("Mag","Cover","Page")): _o.hide_render=True
_assign([o for o in bpy.data.objects if o.name.startswith("BenchSlat")],
        photo_mat("Oak11","oak_veneer_01","XY",0.32,(0.30,0.20,0.12),0.85,0.5,rand_tint=0.10))
print("V11 simplify done")


# ---------------- v12 ROOT FIX (still only) ----------------
# v11c tells: HDRI leaf blobs, blades too perfect/uniform, curtain flat
# bright edge, walls smooth, bench slats too regular, no lived-in ground.
# Fix: (1) real blurred garden photo plate (CC0 Poly Haven
# greenwich_park_02 4k, perspective-extracted, pre-blurred) replaces the
# visible HDRI; HDRI kept for light only, camera rays see pale sky.
# (2) blade micro-scratches + top-face dust film + 6 tone variants +
# per-blade angle/position scatter. (3) curtain vertex irregularity +
# darker uneven tone, wall base scuff/drift, bench per-slat jitter +
# grain offset per slat, floor/bench dust + scuff grounding.
# No procedural soft props return.
_r12 = random.Random(12012)

def _rewire(m, scratch=0.0, dust=0.0, drift=0.0, base_scuff=0.0):
    """Insert scratch/dust/drift layers into an existing Principled mat."""
    nd, lk = m.node_tree.nodes, m.node_tree.links
    b = bsdf(nd)
    geo = nd.new("ShaderNodeNewGeometry")
    wp = geo.outputs["Position"]
    col_src = b.inputs["Base Color"].links[0].from_socket \
        if b.inputs["Base Color"].links else None
    rough_src = b.inputs["Roughness"].links[0].from_socket \
        if b.inputs["Roughness"].links else None
    col = col_src
    rough = rough_src
    if drift > 0:
        dn = noise(nd, lk, wp, 0.85, 4.0, 0.85)
        col = mixrgb(nd, lk, 1.0, col,
                     maprange(nd, lk, dn.outputs["Fac"], 0.22, 0.78,
                              1.0-drift, 1.0+drift*0.55), "MULTIPLY")
        # faint vertical streaks (rain/cleaning runs on plaster)
        mp = nd.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (9.0, 9.0, 0.30)
        lk.new(wp, mp.inputs["Vector"])
        sn = noise(nd, lk, mp.outputs["Vector"], 1.7, 3.0, 0.8)
        col = mixrgb(nd, lk, 1.0, col,
                     maprange(nd, lk, sn.outputs["Fac"], 0.3, 0.7,
                              1.0-drift*0.45, 1.0+drift*0.18), "MULTIPLY")
    if base_scuff > 0:
        sep = nd.new("ShaderNodeSeparateXYZ")
        lk.new(wp, sep.inputs["Vector"])
        low = maprange(nd, lk, sep.outputs["Z"], 0.0, 0.34, 1.0, 0.0)
        low = mathop(nd, lk, "POWER", low, 1.6)
        scn = noise(nd, lk, wp, 6.5, 4.0, 0.85)
        sf = mathop(nd, lk, "MULTIPLY", low,
                    maprange(nd, lk, scn.outputs["Fac"], 0.38, 0.72,
                             0.0, base_scuff))
        col = mixrgb(nd, lk, sf, col, (0.30, 0.27, 0.23))
    if scratch > 0:
        # micro-scratches along local X: stretched noise, thresholded
        vecs = texcoord(nd, lk, (1.2, 260.0, 260.0))
        scn = noise(nd, lk, vecs, 2.2, 2.0, 0.9)
        sf = maprange(nd, lk, scn.outputs["Fac"], 0.60, 0.80, 0.0, scratch)
        # sparse longer scuffs, coarser stretch
        vecs2 = texcoord(nd, lk, (0.6, 60.0, 60.0))
        scn2 = noise(nd, lk, vecs2, 2.0, 3.0, 0.85)
        sf2 = maprange(nd, lk, scn2.outputs["Fac"], 0.66, 0.84, 0.0, scratch*0.8)
        sf = mathop(nd, lk, "ADD", sf, sf2)
        col = mixrgb(nd, lk, sf, col, (0.52, 0.47, 0.40))
        if rough is not None:
            rough = mathop(nd, lk, "ADD", rough,
                           mathop(nd, lk, "MULTIPLY", sf, 0.35))
    if dust > 0:
        # settled dust on upward faces only, patchy in world space
        sepn = nd.new("ShaderNodeSeparateXYZ")
        lk.new(geo.outputs["Normal"], sepn.inputs["Vector"])
        up = maprange(nd, lk, sepn.outputs["Z"], 0.15, 0.85, 0.0, 1.0)
        dn = noise(nd, lk, wp, 13.0, 4.0, 0.85)
        dn2 = noise(nd, lk, wp, 55.0, 3.0, 0.85)
        df = mathop(nd, lk, "MULTIPLY", up,
                    maprange(nd, lk, dn.outputs["Fac"], 0.30, 0.75, 0.25, 1.0))
        df = mathop(nd, lk, "MULTIPLY", df,
                    maprange(nd, lk, dn2.outputs["Fac"], 0.25, 0.75, 0.55, 1.05))
        df = mathop(nd, lk, "MULTIPLY", df, dust)
        col = mixrgb(nd, lk, df, col, (0.37, 0.34, 0.29))
        if rough is not None:
            rough = mathop(nd, lk, "ADD", rough,
                           mathop(nd, lk, "MULTIPLY", df, 0.45))
    if col is not None and col is not col_src:
        for _lk in list(b.inputs["Base Color"].links):
            lk.remove(_lk)
        lk.new(col, b.inputs["Base Color"])
    if rough is not None and rough is not rough_src:
        for _lk in list(b.inputs["Roughness"].links):
            lk.remove(_lk)
        lk.new(rough, b.inputs["Roughness"])
    return m

# --- (2) blades: 6 tone/roughness variants, scratch+dust, scatter ---
_blade_tops, _blade_unders = [], []
for _i in range(6):
    _t = _r12.uniform(0.76, 1.24)
    _warm = _r12.uniform(0.94, 1.06)
    _top = anodised("Blade12Top%d" % _i,
                    (0.11*_t*_warm, 0.075*_t, 0.048*_t/_warm),
                    (0.235*_t*_warm, 0.165*_t, 0.105*_t/_warm),
                    _r12.uniform(0.44, 0.54), _r12.uniform(0.60, 0.72),
                    brush_scale=_r12.uniform(260, 360), metallic=0.52,
                    aniso=0.65, edge_wear=0.12, micro_grain=0.24)
    _rewire(_top, scratch=0.55, dust=0.90)
    _und = anodised("Blade12Under%d" % _i,
                    (0.065*_t, 0.042*_t, 0.026*_t),
                    (0.19*_t, 0.125*_t, 0.075*_t),
                    _r12.uniform(0.42, 0.50), _r12.uniform(0.58, 0.68),
                    brush_scale=300, metallic=0.70, aniso=0.55,
                    edge_wear=0.05, micro_grain=0.14)
    _rewire(_und, scratch=0.22, dust=0.10)
    _blade_tops.append(_top); _blade_unders.append(_und)
_blades12 = [o for o in bpy.data.objects if o.name.startswith("Blade")]
for _o in _blades12:
    _v = _r12.randrange(6)
    _o.data.materials[0] = _blade_tops[_v]
    if len(_o.data.materials) > 1:
        _o.data.materials[1] = _blade_unders[_v]
    # per-blade mechanical scatter: angle, seating, lateral play
    _o.rotation_euler.x += math.radians(
        max(-2.1, min(2.1, _r12.gauss(0, 0.85))))
    _o.rotation_euler.z += math.radians(_r12.gauss(0, 0.10))
    _o.location.y += _r12.uniform(-0.0036, 0.0036)
    _o.location.z += _r12.uniform(-0.0018, 0.0018)
    _o.location.x += _r12.uniform(-0.0015, 0.0015)
# two blades visibly a touch out of line (linkage play, lived-in)
for _nm, _d in (("Blade0_04", 1.9), ("Blade1_09", -1.7)):
    _o = bpy.data.objects.get(_nm)
    if _o: _o.rotation_euler.x += math.radians(_d)
# frame/channels: lighter scratch + dust so they share the same age
_rewire(FRAME, scratch=0.20, dust=0.38)

# --- (1) real garden plate + camera-ray sky (HDRI = light only) ---
_plate_img = bpy.data.images.load(os.path.join(ASSETS, "garden_plate.jpg"))
_plate_img.colorspace_settings.name = "sRGB"
_pm, _pnd, _plk = mat("GardenPlate")
_pout = _pnd["Material Output"]
_pem = _pnd.new("ShaderNodeEmission")
_pem.inputs["Strength"].default_value = 1.12
_ptc = _pnd.new("ShaderNodeTexCoord")
_ptex = _pnd.new("ShaderNodeTexImage"); _ptex.image = _plate_img
_plk.new(_ptc.outputs["UV"], _ptex.inputs["Vector"])
# gentle top-bright falloff so plate reads as daylight depth, not a poster
_psep = _pnd.new("ShaderNodeSeparateXYZ")
_plk.new(_ptc.outputs["UV"], _psep.inputs["Vector"])
_pcol = mixrgb(_pnd, _plk, 1.0, _ptex.outputs["Color"],
               maprange(_pnd, _plk, _psep.outputs["Y"], 0.0, 1.0, 0.82, 1.10),
               "MULTIPLY")
_plk.new(_pcol, _pem.inputs["Color"])
_plk.new(_pem.outputs["Emission"], _pout.inputs["Surface"])
_plate = plane("GardenPlate", (1.02, 2.15, 1.62), (5.4, 5.4), _pm,
               rot=(math.radians(90), 0, 0))
_plate.visible_shadow = False
_plate.visible_diffuse = False
_plate.visible_glossy = False
# world: HDRI lights the room, camera rays past the plate see pale sky
_wnt = world.node_tree; _wnd, _wlk = _wnt.nodes, _wnt.links
for _n in list(_wnd): _wnd.remove(_n)
_wout = _wnd.new("ShaderNodeOutputWorld")
_wenv = _wnd.new("ShaderNodeTexEnvironment")
_wenv.image = _img("greenwich_park_02_1k.hdr")
_wtc = _wnd.new("ShaderNodeTexCoord")
_wmp = _wnd.new("ShaderNodeMapping")
_wmp.inputs["Rotation"].default_value = (0, 0, math.radians(85))
_wlk.new(_wtc.outputs["Generated"], _wmp.inputs["Vector"])
_wlk.new(_wmp.outputs["Vector"], _wenv.inputs["Vector"])
_wbg1 = _wnd.new("ShaderNodeBackground"); _wbg1.inputs[1].default_value = 0.42
_wlk.new(_wenv.outputs["Color"], _wbg1.inputs["Color"])
_wbg2 = _wnd.new("ShaderNodeBackground")
_wbg2.inputs[0].default_value = (0.72, 0.80, 0.86, 1)
_wbg2.inputs[1].default_value = 0.85
_wlp = _wnd.new("ShaderNodeLightPath")
_wmix = _wnd.new("ShaderNodeMixShader")
_wlk.new(_wlp.outputs["Is Camera Ray"], _wmix.inputs["Fac"])
_wlk.new(_wbg1.outputs["Background"], _wmix.inputs[1])
_wlk.new(_wbg2.outputs["Background"], _wmix.inputs[2])
_wlk.new(_wmix.outputs["Shader"], _wout.inputs["Surface"])

# --- (3a) curtain: vertex irregularity + uneven darker tone ---
_curt = bpy.data.objects.get("Curtain10")
if _curt:
    for _vtx in _curt.data.vertices:
        _x, _y, _z = _vtx.co
        _hang = max(0.0, 1.0 - _z / 2.86)
        _vtx.co.y += (0.013*math.sin(_z*3.1 + _x*22.0)
                      + 0.008*math.sin(_z*7.3 - _x*35.0 + 1.9)) * (0.35+_hang)
        _vtx.co.x += 0.007*math.sin(_z*2.2 + 1.7) * _hang \
                     + 0.004*math.sin(_z*5.9 - _x*18.0)
        if _z < 0.30:  # hem unevenness, one corner drags lower
            _vtx.co.z += 0.020*math.sin(_x*14.0 + 0.6) * (0.30-_z)/0.30
    _curt.data.update()
    _curt.rotation_euler.z += math.radians(0.35)
    if _curt.data.materials:
        _cm = _curt.data.materials[0]
        _rewire(_cm, drift=0.24)
        _cb = bsdf(_cm.node_tree.nodes)
        _src = _cb.inputs["Base Color"].links[0].from_socket
        _nd2, _lk2 = _cm.node_tree.nodes, _cm.node_tree.links
        _dim = mixrgb(_nd2, _lk2, 1.0, _src, (0.70, 0.68, 0.66), "MULTIPLY")
        for _lk in list(_cb.inputs["Base Color"].links):
            _lk2.remove(_lk)
        _lk2.new(_dim, _cb.inputs["Base Color"])
        _cb.inputs["Roughness"].default_value = 0.97

# --- (3b) walls/floor: drift, streaks, base scuff, wear ---
for _nm in ("Wall10", "Wall10S"):
    _m = bpy.data.materials.get(_nm)
    if _m: _rewire(_m, drift=0.19, base_scuff=0.58)
_floor = bpy.data.objects.get("WoodFloor")
if _floor and _floor.data.materials:
    _rewire(_floor.data.materials[0], drift=0.10, scratch=0.10, dust=0.18)

# --- (3c) bench: per-slat jitter + grain offset + dust/scuff ---
_slats = sorted([o for o in bpy.data.objects if o.name.startswith("BenchSlat")],
                key=lambda o: o.name)
for _i, _o in enumerate(_slats):
    _o.location.z += _r12.uniform(-0.0026, 0.0026)
    _o.location.y += _r12.uniform(-0.0036, 0.0036)
    _o.location.x += _r12.uniform(-0.004, 0.004)
    _o.rotation_euler.z += math.radians(_r12.gauss(0, 0.13))
    _o.rotation_euler.x += math.radians(_r12.gauss(0, 0.16))
    _t = _r12.uniform(0.88, 1.10)
    _om = photo_mat("Oak12_%d" % _i, "oak_veneer_01", "XY", 0.32,
                    (0.215*_t, 0.14*_t, 0.082*_t), 1.0, 0.55, rand_tint=0.06)
    for _n in _om.node_tree.nodes:  # grain offset: no continuous veneer
        if _n.type == "MAPPING":
            _n.inputs["Location"].default_value = (
                _r12.uniform(0, 3), _r12.uniform(0, 3), 0)
    _rewire(_om, scratch=0.28, dust=0.48)
    _o.data.materials[0] = _om
# bench sits a hair askew, legs not in a perfect grid
for _o in bpy.data.objects:
    if _o.name.startswith(("BenchLeg", "BenchFoot", "BenchSide",
                           "BenchStretcher", "BenchGapShadow")):
        _o.location.x += _r12.uniform(-0.0015, 0.0015)
        _o.location.y += _r12.uniform(-0.0015, 0.0015)

# --- (3d) grounding: scuff/dust decals, no soft props ---
# floor scuff sheen patches in front of bench + under curtain hem
for _i, (_cx, _cy, _sx, _sy, _rz) in enumerate((
        (0.85, -0.85, 1.15, 0.34, 4), (1.55, -0.72, 0.80, 0.28, -6),
        (0.10, -0.55, 0.55, 0.30, 11), (2.05, -0.95, 0.62, 0.30, -3))):
    contact_plane("FloorScuff12_%d" % _i, (_cx, _cy, 0.0092),
                  (_sx, _sy), CONTACT_SOFT, rotz=math.radians(_rz))
# dust specks on bench slat tops + sill ends (merged, 3 alpha tiers)
_sv = [[], [], []]; _sf = [[], [], []]
def _speck12(center, r_u, r_v):
    _tier = _r12.choices((0, 1, 2), weights=(0.5, 0.35, 0.15))[0]
    _base = len(_sv[_tier]); _rot0 = _r12.uniform(0, 6.283)
    for _i in range(5):
        _a = _rot0 + _i*6.283/5; _rr = _r12.uniform(0.55, 1.0)
        _sv[_tier].append((center[0] + math.cos(_a)*r_u*_rr,
                           center[1] + math.sin(_a)*r_v*_rr, center[2]))
    _sf[_tier].append(tuple(_base+_i for _i in range(5)))
for _ in range(130):  # bench top, biased to back slats + ends
    _x = _r12.choice((_r12.uniform(0.30, 0.62), _r12.uniform(1.58, 1.90),
                      _r12.uniform(0.35, 1.85)))
    _y = BENCH_Y - 0.17 + 0.34*(_r12.random()**0.65)
    _speck12((_x, _y, BENCH_H + 0.026), _r12.uniform(0.0016, 0.0055),
             _r12.uniform(0.0012, 0.0036))
for _ in range(70):  # floor dust drift along wall base / bench feet
    _x = _r12.uniform(0.15, 2.45)
    _y = _r12.choice((_r12.uniform(-0.16, -0.02), _r12.uniform(-0.72, -0.52)))
    _speck12((_x, _y, 0.0096), _r12.uniform(0.002, 0.007),
             _r12.uniform(0.0014, 0.0045))
for _tier in range(3):
    _me = bpy.data.meshes.new("Dust12_%d" % _tier)
    _me.from_pydata(_sv[_tier], [], _sf[_tier]); _me.update()
    _ob = bpy.data.objects.new("Dust12_%d" % _tier, _me)
    bpy.context.collection.objects.link(_ob)
    _ob.data.materials.append(DUST_TIERS[_tier])
    _ob.visible_shadow = False
print("V12 override done: blades=%d slats=%d" % (len(_blades12), len(_slats)))


# ---------------- lights ----------------
def add_light(name, typ, loc, energy, color, rot=(0,0,0), **kw):
    ld = bpy.data.lights.new(name, typ)
    ld.energy = energy; ld.color = color
    for k, v in kw.items(): setattr(ld, k, v)
    ob = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot
    return ob

# sun: outside, high right, shining through blade gaps into room
sun = add_light("Sun", "SUN", (3.2, 4.5, 4.6), 9.5, (1.0, 0.85, 0.66),
                angle=math.radians(0.95))
sun.rotation_euler = Vector((-0.55, -1.0, -0.72)).normalized().to_track_quat("-Z", "Y").to_euler()
# daylight portal: soft sky fill through panel
portal = add_light("Portal", "AREA", ((PX0+PX1)/2, 0.45, 1.65), 0.0, (0.88, 0.93, 1.0),
          rot=(math.radians(90), 0, math.radians(180)),
          shape="RECTANGLE", size=1.8, size_y=2.3)
# warm interior bounce from camera-left, very soft
bounce = add_light("Bounce", "AREA", (-2.6, -3.4, 2.5), 0.62, (1.0, 0.90, 0.78),
          rot=(math.radians(68), 0, math.radians(-38)),
          shape="RECTANGLE", size=3.0, size_y=2.0)
# gentle ceiling wash so copy wall is not dead
add_light("CeilWash", "AREA", (-1.2, -1.6, 2.88), 0.12, (1.0, 0.96, 0.90),
          rot=(0, 0, 0), shape="RECTANGLE", size=2.6, size_y=1.4)

# ---------------- camera ----------------
cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
cam.location = (-0.35, -3.05, 1.30)
target = Vector((1.00, 0.0, 1.05))
direction = target - Vector(cam.location)
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 38
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = 3.25
cam_data.dof.aperture_fstop = 2.2
sc.camera = cam
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.35


# ---------------- v13 ROOT FIX (still only, from v12b self-reject) ----------------
# v12b tells: blade top smooth cream gradient, underside uniform mauve,
# bench top pale wash + regular stripes + fake end grain, curtain regular
# vertical folds + checker weave, walls smooth pinkish plaster.
# Root: (1) blades = captured CC0 painted-metal PBR (Poly Haven
# painted_metal_shutter diff/rough/nor, contrast-stretched) tinted bronze,
# metallic 0.88 so sun reads as tinted streaky specular not cream diffuse;
# strong roughness breakup 0.30-0.80. (2) bench deeper oak, matte rough,
# real end-grain material on end faces, uneven slat ends, dark gap shadow.
# (3) curtain = real cloth sim (gathered pin row) + checker weave removed,
# slub linen. (4) wall neutral tint, big tile, trowel+fine bump relief.
_r13 = random.Random(13013)

def _cap_tex(nd, lk, vec, suffix, srgb):
    t = nd.new("ShaderNodeTexImage")
    t.image = _img("painted_metal_shutter_%s_1k.jpg" % suffix, srgb)
    t.extension = "REPEAT"
    lk.new(vec, t.inputs["Vector"])
    return t

def _blade13(name, tint, rough_lo, rough_hi, off, metallic=0.88):
    m, nd, lk = mat(name); b = bsdf(nd)
    b.inputs["Metallic"].default_value = metallic
    try: b.inputs["Anisotropic"].default_value = 0.6
    except KeyError: pass
    # object coords: x=length, y=chord -> streaks run along length
    tc = nd.new("ShaderNodeTexCoord")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.55, 3.1, 1.0)
    mp.inputs["Location"].default_value = off
    lk.new(tc.outputs["Object"], mp.inputs["Vector"])
    vec = mp.outputs["Vector"]
    diff = _cap_tex(nd, lk, vec, "diff", True)
    bw = nd.new("ShaderNodeRGBToBW")
    lk.new(diff.outputs["Color"], bw.inputs["Color"])
    # contrast-stretch captured diffuse (std only ~10/255 raw)
    col = ramp2(nd, lk, bw.outputs["Val"],
                tuple(c*0.42 for c in tint), tuple(min(1.0, c*1.55) for c in tint),
                0.34, 0.66)
    geo = nd.new("ShaderNodeNewGeometry")
    wp = geo.outputs["Position"]
    pn = noise(nd, lk, wp, 3.4, 4.0, 0.8)          # oxidation/handling patches
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, pn.outputs["Fac"], 0.22, 0.78, 0.70, 1.13),
                 "MULTIPLY")
    bn = noise(nd, lk, texcoord(nd, lk, (0.8, 26.0, 26.0)), 2.0, 3.0, 0.85)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, bn.outputs["Fac"], 0.2, 0.8, 0.86, 1.10),
                 "MULTIPLY")                        # lengthwise banding
    lk.new(col, b.inputs["Base Color"])
    rough = _cap_tex(nd, lk, vec, "rough", False)
    rbw = nd.new("ShaderNodeRGBToBW")
    lk.new(rough.outputs["Color"], rbw.inputs["Color"])
    r = maprange(nd, lk, rbw.outputs["Val"], 0.44, 0.76, rough_lo, rough_hi)
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, pn.outputs["Fac"], 0.22, 0.78, 0.82, 1.28))
    gn = noise(nd, lk, texcoord(nd, lk, (240, 240, 240)), 2.0, 3.0, 0.85)
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, gn.outputs["Fac"], 0.15, 0.85, 0.88, 1.14))
    lk.new(r, b.inputs["Roughness"])
    nor = _cap_tex(nd, lk, vec, "nor_gl", False)
    nm = nd.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.85
    lk.new(nor.outputs["Color"], nm.inputs["Color"])
    nrm = bump(nd, lk, gn.outputs["Fac"], 0.8, 0.00010, nm.outputs["Normal"])
    lk.new(nrm, b.inputs["Normal"])
    return m

_tops13, _unders13 = [], []
for _i in range(6):
    _t = _r13.uniform(0.82, 1.18); _w = _r13.uniform(0.95, 1.05)
    _off = (_r13.uniform(0, 4), _r13.uniform(0, 4), 0)
    _top = _blade13("Blade13Top%d" % _i,
                    (0.30*_t*_w, 0.21*_t, 0.125*_t/_w), 0.42, 0.85, _off)
    _rewire(_top, dust=0.42)
    _und = _blade13("Blade13Under%d" % _i,
                    (0.20*_t*_w, 0.135*_t, 0.080*_t/_w), 0.50, 0.88, _off, metallic=0.72)
    _tops13.append(_top); _unders13.append(_und)
for _o in [o for o in bpy.data.objects if o.name.startswith("Blade")]:
    _v = _r13.randrange(6)
    _o.data.materials[0] = _tops13[_v]
    if len(_o.data.materials) > 1:
        _o.data.materials[1] = _unders13[_v]
# frame/channels share captured breakup (kills uniform mauve-grey)
_fnd, _flk = FRAME.node_tree.nodes, FRAME.node_tree.links
_fb = bsdf(_fnd)
_ftc = _fnd.new("ShaderNodeTexCoord")
_fmp = _fnd.new("ShaderNodeMapping")
_fmp.inputs["Scale"].default_value = (0.8, 0.8, 0.8)
_flk.new(_ftc.outputs["Object"], _fmp.inputs["Vector"])
_frough = _cap_tex(_fnd, _flk, _fmp.outputs["Vector"], "rough", False)
for _lk in list(_fb.inputs["Roughness"].links):
    _flk.remove(_lk)
_fbw = _fnd.new("ShaderNodeRGBToBW")
_flk.new(_frough.outputs["Color"], _fbw.inputs["Color"])
_flk.new(maprange(_fnd, _flk, _fbw.outputs["Val"], 0.44, 0.76, 0.34, 0.72),
         _fb.inputs["Roughness"])
_fb.inputs["Metallic"].default_value = 0.86

# --- bench: deep matte oak + real end grain + uneven ends + gap shadow ---
def _endgrain(name, oy, oz):
    m, nd, lk = mat(name); b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["Object"], sep.inputs["Vector"])
    dy = mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], oy)
    dz = mathop(nd, lk, "SUBTRACT", sep.outputs["Z"], oz)
    r = mathop(nd, lk, "SQRT",
               mathop(nd, lk, "ADD", mathop(nd, lk, "MULTIPLY", dy, dy),
                      mathop(nd, lk, "MULTIPLY", dz, dz)))
    wn = noise(nd, lk, tc.outputs["Object"], 60.0, 3.0, 0.8)
    ring = mathop(nd, lk, "SINE",
                  mathop(nd, lk, "ADD", mathop(nd, lk, "MULTIPLY", r, 1050.0),
                         mathop(nd, lk, "MULTIPLY", wn.outputs["Fac"], 9.0)))
    col = ramp2(nd, lk, maprange(nd, lk, ring, -1.0, 1.0, 0.0, 1.0),
                (0.16, 0.095, 0.05), (0.34, 0.225, 0.13), 0.30, 0.72)
    pore = noise(nd, lk, texcoord(nd, lk, (900, 900, 900)), 2.0, 2.0, 0.85)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, pore.outputs["Fac"], 0.2, 0.8, 0.78, 1.08),
                 "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.82
    lk.new(bump(nd, lk, ring, 0.7, 0.00012), b.inputs["Normal"])
    return m

_ends13 = [_endgrain("OakEnd13_%d" % i, _r13.uniform(-0.02, 0.02),
                     _r13.uniform(-0.012, 0.012)) for i in range(3)]
_slats13 = sorted([o for o in bpy.data.objects
                   if o.name.startswith("BenchSlat")], key=lambda o: o.name)
for _i, _o in enumerate(_slats13):
    _t = _r13.uniform(0.86, 1.08)
    _om = photo_mat("Oak13_%d" % _i, "oak_veneer_01", "XY", 0.55,
                    (0.20*_t, 0.125*_t, 0.070*_t), 1.0, 0.9, rand_tint=0.05)
    for _n in _om.node_tree.nodes:
        if _n.type == "MAPPING":
            _n.inputs["Location"].default_value = (
                _r13.uniform(0, 3), _r13.uniform(0, 3), 0)
    _nd, _lk = _om.node_tree.nodes, _om.node_tree.links
    _b = bsdf(_nd)   # matte: kill glossy pale wash
    _src = _b.inputs["Roughness"].links[0].from_socket
    for _l in list(_b.inputs["Roughness"].links):
        _lk.remove(_l)
    _bw = _nd.new("ShaderNodeRGBToBW")
    _lk.new(_src, _bw.inputs["Color"])
    _lk.new(maprange(_nd, _lk, _bw.outputs["Val"], 0.0, 1.0, 0.66, 0.90),
            _b.inputs["Roughness"])
    _rewire(_om, scratch=0.18, dust=0.30)
    _o.data.materials[0] = _om
    if len(_o.data.materials) < 2:
        _o.data.materials.append(_ends13[_i % 3])
    else:
        _o.data.materials[1] = _ends13[_i % 3]
    _sm = photo_mat("Oak13Side_%d" % _i, "oak_veneer_01", "XZ", 0.55,
                    (0.17*_t, 0.105*_t, 0.058*_t), 1.0, 0.9)
    if len(_o.data.materials) < 3:
        _o.data.materials.append(_sm)
    else:
        _o.data.materials[2] = _sm
    for _p in _o.data.polygons:      # end faces end grain, long sides XZ
        _p.material_index = (1 if abs(_p.normal.x) > 0.7 else
                             2 if abs(_p.normal.y) > 0.7 else 0)
    _o.scale.x *= _r13.uniform(0.982, 0.999)   # ends not ruler-flush
    _o.location.x += _r13.uniform(-0.006, 0.006)
# dark shadow bed under slats so gaps read as real separation
box("BenchGapShadow", ((BENCH_X0+BENCH_X1)/2, BENCH_Y, BENCH_H-0.030),
    (BENCH_X1-BENCH_X0-0.02, 0.40, 0.012), DARKJOINT, bevel=0)

# --- walls: neutral, big tile, trowel + fine relief, patch drift ---
def _wall13(name, axes, tint):
    m = photo_mat(name, "painted_plaster_wall", axes, 2.1, tint, 1.0, 2.1)
    nd, lk = m.node_tree.nodes, m.node_tree.links
    b = bsdf(nd)
    geo = nd.new("ShaderNodeNewGeometry")
    wp = geo.outputs["Position"]
    src = b.inputs["Base Color"].links[0].from_socket
    for _l in list(b.inputs["Base Color"].links):
        lk.remove(_l)
    dn = noise(nd, lk, wp, 0.62, 4.0, 0.85)
    col = mixrgb(nd, lk, 1.0, src,
                 maprange(nd, lk, dn.outputs["Fac"], 0.20, 0.80, 0.82, 1.08),
                 "MULTIPLY")
    pn = noise(nd, lk, wp, 1.9, 3.0, 0.8)      # repaired-plaster patches
    pf = maprange(nd, lk, pn.outputs["Fac"], 0.58, 0.72, 0.0, 0.20)
    col = mixrgb(nd, lk, pf, col, (0.62, 0.60, 0.56))
    lk.new(col, b.inputs["Base Color"])
    for _l in list(b.inputs["Roughness"].links):
        lk.remove(_l)
    rn = noise(nd, lk, wp, 2.6, 3.0, 0.8)
    lk.new(maprange(nd, lk, rn.outputs["Fac"], 0.25, 0.75, 0.88, 0.98),
           b.inputs["Roughness"])
    nsrc = b.inputs["Normal"].links[0].from_socket
    for _l in list(b.inputs["Normal"].links):
        lk.remove(_l)
    tr = noise(nd, lk, wp, 5.5, 4.0, 0.75)     # trowel undulation
    nrm = bump(nd, lk, tr.outputs["Fac"], 0.85, 0.0028, nsrc)
    fg = noise(nd, lk, wp, 260.0, 2.0, 0.85)   # fine sand grain
    nrm = bump(nd, lk, fg.outputs["Fac"], 0.9, 0.00022, nrm)
    lk.new(nrm, b.inputs["Normal"])
    _rewire(m, drift=0.10, base_scuff=0.55)
    return m

_assign([bpy.data.objects.get(n) for n in ("WallLeftA", "WallLeftB",
        "WallRight", "WallLintel", "WallBelow", "RevealL", "RevealR",
        "WallSlitFill")], _wall13("Wall13", "XZ", (0.88, 0.86, 0.80)))
_assign([bpy.data.objects.get("WallSideR")],
        _wall13("Wall13S", "YZ", (0.84, 0.82, 0.76)))

# --- curtain: real cloth sim, gathered top, slub linen (no checker) ---
def _curtain13_mat():
    m = photo_mat("Curtain13M", "linen_beige", "XZ", 0.55,
                  (0.56, 0.50, 0.42), 1.0, 0.9)
    nd, lk = m.node_tree.nodes, m.node_tree.links
    b = bsdf(nd)
    for _l in list(b.inputs["Roughness"].links):
        lk.remove(_l)
    b.inputs["Roughness"].default_value = 0.97
    try:
        b.inputs["Specular IOR Level"].default_value = 0.15
        b.inputs["Sheen Weight"].default_value = 0.18
        b.inputs["Sheen Roughness"].default_value = 0.55
        b.inputs["Sheen Color"].default_value = (0.80, 0.75, 0.66, 1)
    except KeyError:
        pass
    geo = nd.new("ShaderNodeNewGeometry")
    wp = geo.outputs["Position"]
    src = b.inputs["Base Color"].links[0].from_socket
    for _l in list(b.inputs["Base Color"].links):
        lk.remove(_l)
    slub = noise(nd, lk, texcoord(nd, lk, (46.0, 46.0, 1.1)), 2.0, 3.0, 0.85)
    col = mixrgb(nd, lk, 1.0, src,
                 maprange(nd, lk, slub.outputs["Fac"], 0.2, 0.8, 0.88, 1.07),
                 "MULTIPLY")
    dn = noise(nd, lk, wp, 1.4, 3.0, 0.8)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, dn.outputs["Fac"], 0.25, 0.75, 0.86, 1.05),
                 "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    nsrc = b.inputs["Normal"].links[0].from_socket
    for _l in list(b.inputs["Normal"].links):
        lk.remove(_l)
    fib = noise(nd, lk, wp, 700.0, 2.0, 0.85)
    lk.new(bump(nd, lk, fib.outputs["Fac"], 0.65, 0.00012, nsrc),
           b.inputs["Normal"])
    return m

_curt_old = bpy.data.objects.get("Curtain10")
_cloth_ok = False
try:
    _nx, _nz = 64, 72
    _cx, _cy, _zt, _zh = -0.30, -0.205, 2.875, 0.045
    _verts, _faces = [], []
    for _iz in range(_nz+1):
        _v = _iz/_nz                      # 0 hem, 1 top
        for _ix in range(_nx+1):
            _u = _ix/_nx
            _x = _cx + (_u-0.5)*1.16      # cloth wider than span: gathers
            _y = _cy + 0.020*math.sin(_u*math.pi*11.0 + _v*3.0) + 0.008*math.sin(_u*math.pi*23.0 - _v*5.0)
            _z = _zh + (_zt-_zh)*_v
            _verts.append((_x, _y, _z))
    for _iz in range(_nz):
        for _ix in range(_nx):
            _a = _iz*(_nx+1)+_ix
            _faces.append((_a, _a+1, _a+_nx+2, _a+_nx+1))
    _me = bpy.data.meshes.new("Curtain13")
    _me.from_pydata(_verts, [], _faces); _me.update()
    _co13 = bpy.data.objects.new("Curtain13", _me)
    bpy.context.collection.objects.link(_co13)
    _pin = _co13.vertex_groups.new(name="pin")
    _pin.add([_nz*(_nx+1)+i for i in range(_nx+1)], 1.0, "REPLACE")
    _co13.shape_key_add(name="Basis")
    _gk = _co13.shape_key_add(name="gather")
    for _i, _kv in enumerate(_gk.data):
        _iz = _i // (_nx+1); _v = _iz/_nz
        _f = 1.0 - 0.63*(_v**2.2)         # top compresses to rod span
        _kv.co.x = _cx + (_verts[_i][0]-_cx)*_f
        _kv.co.y = _verts[_i][1] + 0.030*math.sin(_i % (_nx+1)*0.85)*(_v**2)
    _gk.value = 0.0
    _gk.keyframe_insert("value", frame=1)
    _gk.value = 1.0
    _gk.keyframe_insert("value", frame=38)
    _gk.keyframe_insert("value", frame=110)
    _cl = _co13.modifiers.new("cloth", "CLOTH")
    _cl.settings.quality = 7
    _cl.settings.mass = 0.5
    _cl.settings.tension_stiffness = 10.0
    _cl.settings.compression_stiffness = 10.0
    _cl.settings.shear_stiffness = 8.0
    _cl.settings.bending_stiffness = 0.22
    _cl.settings.vertex_group_mass = "pin"
    _cl.settings.pin_stiffness = 1.0
    _cl.collision_settings.use_collision = False
    sc.frame_set(1)
    for _f in range(2, 111):
        sc.frame_set(_f)
    _dg = bpy.context.evaluated_depsgraph_get()
    _ev = _co13.evaluated_get(_dg)
    _sim = bpy.data.meshes.new_from_object(_ev)
    _xs = [v.co.x for v in _sim.vertices]
    _zs = [v.co.z for v in _sim.vertices]
    print("V13 cloth verts=%d x %.2f..%.2f z %.2f..%.2f" %
          (len(_sim.vertices), min(_xs), max(_xs), min(_zs), max(_zs)))
    if len(_sim.vertices) > 1000 and max(_zs) > 2.7 and min(_zs) < 0.50:
        _co13.modifiers.clear()
        _co13.data = _sim
        _sol = _co13.modifiers.new("sol", "SOLIDIFY"); _sol.thickness = 0.0032
        for _p in _co13.data.polygons:
            _p.use_smooth = True
        _co13.data.materials.append(_curtain13_mat())
        _cloth_ok = True
    sc.frame_set(35)
except Exception as _e:
    print("V13 cloth failed", _e)
if _cloth_ok and _curt_old:
    _curt_old.hide_render = True
elif _curt_old:   # fallback: keep v12 curtain, only kill checker weave
    _curt_old.data.materials[0] = _curtain13_mat()
print("V13 override done cloth=%s" % _cloth_ok)
sc.view_settings.exposure = -0.60



# ---------------- v14 ROOT FIX (still only, from v13b self-reject) ----------------
# v13b tells: uniform cream specular core along every blade, flat mauve
# underside, curtain smooth tubes/no microtexture, bench top smooth
# laminate + end grain invisible.
# Root: (1) blade GEOMETRY rebuilt: faceted extruded profile (rolled front
# lip, stiffening groove+rib, rear taper) + per-blade lengthwise twist/bow
# so no single normal runs the length; lateral sun (see _sun_dir_base)
# + painted-metal metallic 0.38 (not 0.88 mirror) + chordwise gradient/
# groove AO + wider per-blade variant spread. Underside: chord gradient,
# worn front lip, strong length streaks/scratches, per-object tone.
# (2) curtain: cloth sim WITH self-collision + wall/floor collision,
# irregular gather clusters, UV-mapped captured linen weave microtexture
# (diff/rough/nor at weave scale) + slub + sheen + slight translucency.
# (3) bench: captured worn wood (wood_floor_worn, one plank row per slat,
# per-slat row/offset, knots/scratches/stains) + end grain sampled in
# polar coords from the same captured wood (rings, not sine), staggered
# slat ends, wider dark gaps.
_r14 = random.Random(14014)

def _ramp3(nd, lk, fac, stops):
    r = nd.new("ShaderNodeValToRGB")
    els = r.color_ramp.elements
    els[0].position, els[0].color = stops[0][0], (*stops[0][1], 1)
    els[1].position, els[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        e = els.new(pos); e.color = (*col, 1)
    lk.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]

def _blade14(name, tint, rough_lo, rough_hi, off, metallic, under=False):
    m, nd, lk = mat(name); b = bsdf(nd)
    b.inputs["Metallic"].default_value = metallic
    try: b.inputs["Anisotropic"].default_value = 0.55
    except KeyError: pass
    tc = nd.new("ShaderNodeTexCoord")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.45, 1.4, 1.0)
    mp.inputs["Location"].default_value = off
    lk.new(tc.outputs["Object"], mp.inputs["Vector"])
    vec = mp.outputs["Vector"]
    diff = _cap_tex(nd, lk, vec, "diff", True)
    bw = nd.new("ShaderNodeRGBToBW")
    lk.new(diff.outputs["Color"], bw.inputs["Color"])
    col = ramp2(nd, lk, bw.outputs["Val"],
                tuple(c*0.55 for c in tint),
                tuple(min(1.0, c*1.22) for c in tint), 0.30, 0.70)
    geo = nd.new("ShaderNodeNewGeometry")
    wp = geo.outputs["Position"]
    pn = noise(nd, lk, wp, 2.6, 4.0, 0.82)       # oxidation/handling patches
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, pn.outputs["Fac"], 0.20, 0.80, 0.58, 1.17),
                 "MULTIPLY")
    bn = noise(nd, lk, texcoord(nd, lk, (0.7, 34.0, 34.0)), 2.0, 3.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, bn.outputs["Fac"], 0.18, 0.82, 0.88, 1.06),
                 "MULTIPLY")                      # lengthwise streak banding
    oi = nd.new("ShaderNodeObjectInfo")           # per-blade tone
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, oi.outputs["Random"], 0.0, 1.0, 0.84, 1.16),
                 "MULTIPLY")
    # chordwise gradient (object Y: -0.086 front lip .. +0.086 rear)
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["Object"], sep.inputs["Vector"])
    cf = maprange(nd, lk, sep.outputs["Y"], -0.086, 0.086, 0.0, 1.0)
    if under:  # worn pale front lip -> dark rear shadow
        grad = _ramp3(nd, lk, cf, [(0.0, (1.30, 1.22, 1.10)),
                                   (0.22, (1.02, 0.98, 0.94)),
                                   (0.65, (0.80, 0.78, 0.78)),
                                   (1.0, (0.58, 0.58, 0.60))])
    else:      # darker rolled lip, lit mid, dusty rear
        grad = _ramp3(nd, lk, cf, [(0.0, (0.72, 0.70, 0.70)),
                                   (0.30, (1.06, 1.03, 1.0)),
                                   (0.72, (0.96, 0.94, 0.92)),
                                   (1.0, (0.82, 0.82, 0.84))])
    col = mixrgb(nd, lk, 1.0, col, grad, "MULTIPLY")
    groove = None
    if not under:  # stiffening-groove AO band at y=-0.012
        dy = mathop(nd, lk, "DIVIDE",
                    mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], -0.012), 0.011)
        groove = mathop(nd, lk, "EXPONENT",
                        mathop(nd, lk, "MULTIPLY",
                               mathop(nd, lk, "MULTIPLY", dy, dy), -1.0))
        col = mixrgb(nd, lk, 1.0, col,
                     mathop(nd, lk, "SUBTRACT", 1.0,
                            mathop(nd, lk, "MULTIPLY", groove, 0.30)),
                     "MULTIPLY")
    else:          # pale lengthwise scratches on underside
        sn = noise(nd, lk, texcoord(nd, lk, (0.9, 150.0, 150.0)), 2.2, 2.0, 0.9)
        sf = maprange(nd, lk, sn.outputs["Fac"], 0.58, 0.82, 0.0, 0.34)
        col = mixrgb(nd, lk, sf, col, (0.46, 0.39, 0.30))
    ao = nd.new("ShaderNodeAmbientOcclusion")
    ao.samples = 6; ao.inputs["Distance"].default_value = 0.025
    ao_f = maprange(nd, lk, ao.outputs["Color"], 0.0, 1.0,
                    0.62 if under else 0.78, 1.0)
    col = mixrgb(nd, lk, 1.0, col, ao_f, "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    rough = _cap_tex(nd, lk, vec, "rough", False)
    rbw = nd.new("ShaderNodeRGBToBW")
    lk.new(rough.outputs["Color"], rbw.inputs["Color"])
    r = maprange(nd, lk, rbw.outputs["Val"], 0.40, 0.78, rough_lo, rough_hi)
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, pn.outputs["Fac"], 0.20, 0.80, 0.76, 1.32))
    gn = noise(nd, lk, texcoord(nd, lk, (260, 260, 260)), 2.0, 3.0, 0.87)
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, gn.outputs["Fac"], 0.15, 0.85, 0.82, 1.20))
    if groove is not None:
        r = mathop(nd, lk, "ADD", r,
                   mathop(nd, lk, "MULTIPLY", groove, 0.20))
    lk.new(r, b.inputs["Roughness"])
    nor = _cap_tex(nd, lk, vec, "nor_gl", False)
    nm = nd.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.95
    lk.new(nor.outputs["Color"], nm.inputs["Color"])
    nrm = bump(nd, lk, gn.outputs["Fac"], 0.9, 0.00012, nm.outputs["Normal"])
    lk.new(nrm, b.inputs["Normal"])
    return m

_tops14, _unders14, _lips14 = [], [], []
for _i in range(8):
    _t = _r14.uniform(0.70, 1.24); _w = _r14.uniform(0.90, 1.10)
    _grey = _r14.uniform(0.0, 0.12)   # some blades greyer, some browner
    _off = (_r14.uniform(0, 4), _r14.uniform(0, 4), 0)
    _tint = tuple((1-_grey)*c + _grey*0.17 for c in
                  (0.345*_t*_w, 0.205*_t, 0.096*_t/_w))
    _top = _blade14("Blade14Top%d" % _i, _tint,
                    _r14.uniform(0.20, 0.30), _r14.uniform(0.38, 0.52),
                    _off, metallic=0.70)
    _rewire(_top, dust=0.30)
    _utint = tuple((1-_grey)*c + _grey*0.115 for c in
                   (0.215*_t*_w, 0.128*_t, 0.064*_t/_w))
    _und = _blade14("Blade14Under%d" % _i, _utint,
                    _r14.uniform(0.38, 0.48), _r14.uniform(0.64, 0.80),
                    _off, metallic=0.48, under=True)
    _lip = _blade14("Blade14Lip%d" % _i,
                    tuple(c*0.82 for c in _utint), 0.46, 0.74,
                    _off, metallic=0.45, under=True)
    _tops14.append(_top); _unders14.append(_und); _lips14.append(_lip)

# faceted extruded profile: rolled lip / groove / rib / rear taper (y,z)
_PROF14 = [(-0.086, -0.0040), (-0.083, 0.0025), (-0.074, 0.0068),
           (-0.055, 0.0086), (-0.032, 0.0092), (-0.014, 0.0042),
           (0.002, 0.0098), (0.026, 0.0100), (0.052, 0.0082),
           (0.076, 0.0042), (0.086, 0.0008),          # top, front->rear
           (0.086, -0.0032), (0.068, -0.0060), (0.038, -0.0076),
           (0.008, -0.0082), (-0.022, -0.0074), (-0.052, -0.0064),
           (-0.076, -0.0078)]                          # underside, rear->front
_SEG14 = [2, 2, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 2, 2]  # 0 top 1 under 2 lip
_blades14 = [o for o in bpy.data.objects if o.name.startswith("Blade")]
for _o in _blades14:
    _xs = [c[0] for c in _o.bound_box]
    _width = max(_xs) - min(_xs)
    _twist = math.radians(_r14.uniform(-1.15, 1.15))   # lengthwise twist
    _bow = _r14.uniform(-0.0018, 0.0018)
    _thick = _r14.uniform(0.92, 1.08)
    _nx = 12; _np = len(_PROF14)
    _verts, _faces, _mats = [], [], []
    for _ix in range(_nx+1):
        _u = _ix/_nx
        _th = _twist * math.sin(math.pi*_u)
        _ct, _st = math.cos(_th), math.sin(_th)
        for (_py, _pz) in _PROF14:
            _pz *= _thick
            _verts.append((-_width/2 + _width*_u,
                           _py*_ct - _pz*_st,
                           _py*_st + _pz*_ct + _bow*math.sin(math.pi*_u)))
    for _ix in range(_nx):
        for _i in range(_np):
            _j = (_i+1) % _np
            _a = _ix*_np + _i; _b = _ix*_np + _j
            _faces.append((_a, _b, _b+_np, _a+_np))
            _mats.append(_SEG14[_i])
    _faces.append(tuple(range(_np-1, -1, -1))); _mats.append(2)
    _faces.append(tuple(range(_nx*_np, (_nx+1)*_np))); _mats.append(2)
    _me = bpy.data.meshes.new(_o.name + "14")
    _me.from_pydata(_verts, [], _faces); _me.update()
    _v = _r14.randrange(8)
    _me.materials.append(_tops14[_v])
    _me.materials.append(_unders14[_v])
    _me.materials.append(_lips14[_v])
    for _p, _mi in zip(_me.polygons, _mats):
        _p.material_index = _mi
        _p.use_smooth = True
    for _mod in list(_o.modifiers):
        _o.modifiers.remove(_mod)
    _o.data = _me
    _bv = _o.modifiers.new("bev14", "BEVEL")
    _bv.width = 0.0005; _bv.segments = 2; _bv.limit_method = "ANGLE"
    try:
        bpy.context.view_layer.objects.active = _o
        _o.select_set(True)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(24))
        _o.select_set(False)
    except Exception:
        pass
    # extra linkage-play scatter so specular position varies blade to blade
    _o.rotation_euler.x += math.radians(
        max(-1.6, min(1.6, _r14.gauss(0, 0.65))))
print("V14 blades rebuilt=%d" % len(_blades14))

# lateral sun: softer edge, less cream; bounce up for underside variation
sun.data.angle = math.radians(1.35)
sun.data.color = (1.0, 0.88, 0.74)
bounce.data.energy = 1.05
bounce.data.color = (1.0, 0.92, 0.82)

# --- bench: captured worn wood top/side + polar captured end grain ---
def _worn_end14(name, oy, oz, tint):
    m, nd, lk = mat(name); b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["Object"], sep.inputs["Vector"])
    dy = mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], oy)
    dz = mathop(nd, lk, "MULTIPLY",
                mathop(nd, lk, "SUBTRACT", sep.outputs["Z"], oz), 2.7)
    r = mathop(nd, lk, "SQRT",
               mathop(nd, lk, "ADD", mathop(nd, lk, "MULTIPLY", dy, dy),
                      mathop(nd, lk, "MULTIPLY", dz, dz)))
    wn = noise(nd, lk, tc.outputs["Object"], 55.0, 3.0, 0.82)
    # polar sample of captured worn wood: rings follow captured grain
    comb = nd.new("ShaderNodeCombineXYZ")
    lk.new(mathop(nd, lk, "ADD",
                  mathop(nd, lk, "MULTIPLY", r, 22.0),
                  mathop(nd, lk, "MULTIPLY", wn.outputs["Fac"], 0.55)),
           comb.inputs["X"])
    angn = nd.new("ShaderNodeMath"); angn.operation = "ARCTAN2"
    lk.new(dz, angn.inputs[0]); lk.new(dy, angn.inputs[1])
    lk.new(mathop(nd, lk, "MULTIPLY", angn.outputs[0], 0.18), comb.inputs["Y"])
    def _wtex(suffix, srgb):
        t = nd.new("ShaderNodeTexImage")
        t.image = _img("wood_floor_worn_%s_1k.jpg" % suffix, srgb)
        t.extension = "REPEAT"
        lk.new(comb.outputs["Vector"], t.inputs["Vector"])
        return t
    col = mixrgb(nd, lk, 1.0, _wtex("diff", True).outputs["Color"], tint,
                 "MULTIPLY")
    pore = noise(nd, lk, texcoord(nd, lk, (850, 850, 850)), 2.0, 2.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, pore.outputs["Fac"], 0.18, 0.82, 0.72, 1.10),
                 "MULTIPLY")
    # radial drying checks: angular noise, thresholded, near rim
    chk = noise(nd, lk, texcoord(nd, lk, (6.0, 60.0, 60.0)), 2.4, 2.0, 0.9)
    cf2 = maprange(nd, lk, chk.outputs["Fac"], 0.66, 0.84, 0.0, 0.55)
    cf2 = mathop(nd, lk, "MULTIPLY", cf2,
                 maprange(nd, lk, r, 0.012, 0.040, 0.25, 1.0))
    col = mixrgb(nd, lk, cf2, col, (0.10, 0.065, 0.04))
    lk.new(col, b.inputs["Base Color"])
    rbw = nd.new("ShaderNodeRGBToBW")
    lk.new(_wtex("rough", False).outputs["Color"], rbw.inputs["Color"])
    lk.new(maprange(nd, lk, rbw.outputs["Val"], 0.0, 1.0, 0.62, 0.92),
           b.inputs["Roughness"])
    lk.new(bump(nd, lk, pore.outputs["Fac"], 0.85, 0.00014), b.inputs["Normal"])
    return m

_slats14 = sorted([o for o in bpy.data.objects
                   if o.name.startswith("BenchSlat")], key=lambda o: o.name)
for _i, _o in enumerate(_slats14):
    _t = _r14.uniform(0.86, 1.10)
    _om = photo_mat("Worn14_%d" % _i, "wood_floor_worn", "XY", 0.95,
                    (0.36*_t, 0.28*_t, 0.20*_t), 1.0, 1.5, rand_tint=0.04)
    for _n in _om.node_tree.nodes:
        if _n.type == "MAPPING":   # one plank row per slat, own row+offset
            _n.inputs["Location"].default_value = (
                _r14.uniform(0, 2), _i/12.0 + _r14.uniform(-0.012, 0.012), 0)
    _nd, _lk = _om.node_tree.nodes, _om.node_tree.links
    _b = bsdf(_nd)
    _src = _b.inputs["Roughness"].links[0].from_socket
    for _l in list(_b.inputs["Roughness"].links):
        _lk.remove(_l)
    _bw = _nd.new("ShaderNodeRGBToBW")
    _lk.new(_src, _bw.inputs["Color"])
    _lk.new(maprange(_nd, _lk, _bw.outputs["Val"], 0.0, 1.0, 0.60, 0.92),
            _b.inputs["Roughness"])
    _rewire(_om, scratch=0.34, dust=0.36, drift=0.16)   # scratches + settled dust
    _sm = photo_mat("Worn14Side_%d" % _i, "wood_floor_worn", "XZ", 0.95,
                    (0.38*_t, 0.30*_t, 0.22*_t), 1.0, 1.1)
    for _n in _sm.node_tree.nodes:
        if _n.type == "MAPPING":
            _n.inputs["Location"].default_value = (
                _r14.uniform(0, 2), _i/12.0, 0)
    _em = _worn_end14("WornEnd14_%d" % _i, _r14.uniform(-0.018, 0.018),
                      _r14.uniform(-0.008, 0.008),
                      (0.40*_t, 0.32*_t, 0.23*_t))
    _o.data.materials.clear()
    _o.data.materials.append(_om)
    _o.data.materials.append(_em)
    _o.data.materials.append(_sm)
    for _p in _o.data.polygons:
        _p.material_index = (1 if abs(_p.normal.x) > 0.55 else
                             2 if abs(_p.normal.y) > 0.55 else 0)
    _o.scale.x *= _r14.uniform(0.972, 0.998)   # staggered ends, end grain reads
    _o.location.x += _r14.uniform(-0.010, 0.010)
    _o.scale.y *= 0.94                          # wider dark gaps between slats
print("V14 bench slats=%d" % len(_slats14))

# --- curtain: self-collision cloth + UV weave microtexture ---
def _curtain14_mat():
    m, nd, lk = mat("Curtain14M"); b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (5.0, 11.0, 1.0)  # weave-scale tile
    lk.new(tc.outputs["UV"], mp.inputs["Vector"])
    vec = mp.outputs["Vector"]
    def _ltex(suffix, srgb):
        t = nd.new("ShaderNodeTexImage")
        _f = "linen_beige_%s_2k.jpg" % suffix
        t.image = _img(_f if os.path.exists(os.path.join(ASSETS, _f))
                       else "linen_beige_%s_1k.jpg" % suffix, srgb)
        t.extension = "REPEAT"
        lk.new(vec, t.inputs["Vector"])
        return t
    col = mixrgb(nd, lk, 1.0, _ltex("diff", True).outputs["Color"],
                 (0.50, 0.45, 0.38), "MULTIPLY")
    # slub threads: stretched UV noise (thick/thin yarn runs)
    mp2 = nd.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (3.0, 85.0, 1.0)
    lk.new(tc.outputs["UV"], mp2.inputs["Vector"])
    slub = noise(nd, lk, mp2.outputs["Vector"], 2.0, 3.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, slub.outputs["Fac"], 0.18, 0.82, 0.76, 1.14),
                 "MULTIPLY")
    geo = nd.new("ShaderNodeNewGeometry")
    dn = noise(nd, lk, geo.outputs["Position"], 1.35, 3.0, 0.8)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, dn.outputs["Fac"], 0.25, 0.75, 0.84, 1.06),
                 "MULTIPLY")
    sep = nd.new("ShaderNodeSeparateXYZ")   # hem soiling / top shadow
    lk.new(tc.outputs["UV"], sep.inputs["Vector"])
    col = mixrgb(nd, lk, 1.0, col,
                 _ramp3(nd, lk, sep.outputs["Y"],
                        [(0.0, (0.80, 0.79, 0.78)), (0.10, (1.0, 1.0, 1.0)),
                         (0.90, (1.0, 1.0, 1.0)), (1.0, (0.90, 0.90, 0.90))]),
                 "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    rbw = nd.new("ShaderNodeRGBToBW")
    lk.new(_ltex("rough", False).outputs["Color"], rbw.inputs["Color"])
    lk.new(maprange(nd, lk, rbw.outputs["Val"], 0.0, 1.0, 0.80, 0.98),
           b.inputs["Roughness"])
    try:
        b.inputs["Specular IOR Level"].default_value = 0.12
        b.inputs["Sheen Weight"].default_value = 0.25
        b.inputs["Sheen Roughness"].default_value = 0.5
        b.inputs["Sheen Color"].default_value = (0.82, 0.77, 0.68, 1)
    except KeyError:
        pass
    nm = nd.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 2.0
    lk.new(_ltex("nor_gl", False).outputs["Color"], nm.inputs["Color"])
    mp3 = nd.new("ShaderNodeMapping")
    mp3.inputs["Scale"].default_value = (240.0, 240.0, 1.0)
    lk.new(tc.outputs["UV"], mp3.inputs["Vector"])
    fib = noise(nd, lk, mp3.outputs["Vector"], 2.0, 2.0, 0.87)
    lk.new(bump(nd, lk, fib.outputs["Fac"], 1.0, 0.00014,
                nm.outputs["Normal"]), b.inputs["Normal"])
    # slight translucency so sun-side folds glow like real linen
    out = nd["Material Output"]
    for _l in list(out.inputs["Surface"].links):
        lk.remove(_l)
    tr = nd.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (0.72, 0.65, 0.53, 1)
    mixs = nd.new("ShaderNodeMixShader")
    mixs.inputs["Fac"].default_value = 0.07
    lk.new(b.outputs["BSDF"], mixs.inputs[1])
    lk.new(tr.outputs["BSDF"], mixs.inputs[2])
    lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return m

_curt13 = bpy.data.objects.get("Curtain13")
_cloth14_ok = False
try:
    _nx, _nz = 88, 72
    _cx, _cy, _zt = -0.31, -0.205, 2.875
    _col_ph = []
    _ph = 0.0
    for _ix in range(_nx+1):       # random-walk fold phase: no periodicity
        _ph += _r14.uniform(0.55, 1.05)
        _col_ph.append(_ph)
    _verts, _faces = [], []
    for _iz in range(_nz+1):
        _v = _iz/_nz
        for _ix in range(_nx+1):
            _u = _ix/_nx
            _x = _cx + (_u-0.5)*1.02
            _y = _cy + 0.014*math.sin(_col_ph[_ix] + _v*2.2) \
                 + 0.007*math.sin(_u*math.pi*23.0 - _v*4.0)
            _z = 0.045 + (_zt-0.045)*_v + (0.014*math.sin(_u*19.0+1.3)
                                           if _iz == 0 else 0.0)
            _verts.append((_x, _y, _z))
    for _iz in range(_nz):
        for _ix in range(_nx):
            _a = _iz*(_nx+1)+_ix
            _faces.append((_a, _a+1, _a+_nx+2, _a+_nx+1))
    _me = bpy.data.meshes.new("Curtain14")
    _me.from_pydata(_verts, [], _faces); _me.update()
    _uv = _me.uv_layers.new(name="UVMap")
    for _iz in range(_nz):
        for _ix in range(_nx):
            _poly = _me.polygons[_iz*_nx+_ix]
            _uvs = [(_ix/_nx, _iz/_nz), ((_ix+1)/_nx, _iz/_nz),
                    ((_ix+1)/_nx, (_iz+1)/_nz), (_ix/_nx, (_iz+1)/_nz)]
            for _loop, _co in zip(_poly.loop_indices, _uvs):
                _uv.data[_loop].uv = _co
    _co14 = bpy.data.objects.new("Curtain14", _me)
    bpy.context.collection.objects.link(_co14)
    _pin = _co14.vertex_groups.new(name="pin")
    _pin.add([_nz*(_nx+1)+i for i in range(_nx+1)], 1.0, "REPLACE")
    _co14.shape_key_add(name="Basis")
    _gk = _co14.shape_key_add(name="gather")
    for _i, _kv in enumerate(_gk.data):
        _iz = _i // (_nx+1); _ix = _i % (_nx+1)
        _v = _iz/_nz; _u = _ix/_nx
        # irregular gather clusters at rod, releasing down the drop
        _bunch = 0.030*math.sin(_u*math.pi*5.0 + 0.8) \
                 + 0.016*math.sin(_u*math.pi*11.0 - 1.7)
        _gx = _cx + (_u-0.5)*0.50 + _bunch
        _f = _v**2.1
        _kv.co.x = _verts[_i][0]*(1-_f) + _gx*_f
        _kv.co.y = _verts[_i][1] + 0.030*math.sin(_col_ph[_ix]*1.7)*(_v**2)
    _gk.value = 0.0
    _gk.keyframe_insert("value", frame=1)
    _gk.value = 1.0
    _gk.keyframe_insert("value", frame=60)
    _gk.keyframe_insert("value", frame=150)
    _cl = _co14.modifiers.new("cloth", "CLOTH")
    _cl.settings.quality = 9
    _cl.settings.mass = 0.45
    _cl.settings.tension_stiffness = 15.0
    _cl.settings.compression_stiffness = 15.0
    _cl.settings.shear_stiffness = 10.0
    _cl.settings.bending_stiffness = 0.35
    _cl.settings.vertex_group_mass = "pin"
    _cl.settings.pin_stiffness = 1.0
    _cs = _cl.collision_settings
    _cs.use_collision = True
    _cs.collision_quality = 4
    _cs.distance_min = 0.003
    _cs.use_self_collision = True          # folds keep air, no interpenetration
    _cs.self_collision_quality = 4
    try:
        _cs.self_collision_distance_min = 0.0012
    except Exception:
        pass
    try:
        _cs.self_friction = 6.0
    except Exception:
        pass
    # wall + floor collision so hem/folds rest against real surfaces
    for _nm, _loc, _size, _rot in (
            ("CurtainWallColl", (-0.31, -0.012, 1.45), (1.4, 2.95),
             (math.radians(90), 0, 0)),
            ("CurtainFloorColl", (-0.31, -0.30, 0.002), (1.4, 0.9), (0, 0, 0))):
        _cp = plane(_nm, _loc, _size, None, rot=_rot)
        _cp.modifiers.new("coll", "COLLISION")
        try:
            _cp.collision.thickness_outer = 0.008
            _cp.collision.damping = 0.5
        except Exception:
            pass
        _cp.hide_render = True
    sc.frame_set(1)
    for _f in range(2, 151):
        sc.frame_set(_f)
    _dg = bpy.context.evaluated_depsgraph_get()
    _ev = _co14.evaluated_get(_dg)
    _sim = bpy.data.meshes.new_from_object(_ev)
    _xs = [v.co.x for v in _sim.vertices]
    _ys = [v.co.y for v in _sim.vertices]
    _zs = [v.co.z for v in _sim.vertices]
    print("V14 cloth verts=%d x %.2f..%.2f y %.3f..%.3f z %.2f..%.2f" %
          (len(_sim.vertices), min(_xs), max(_xs), min(_ys), max(_ys),
           min(_zs), max(_zs)))
    if len(_sim.vertices) > 1000 and max(_zs) > 2.7 and min(_zs) < 0.50:
        _co14.modifiers.clear()
        _co14.data = _sim
        _sol = _co14.modifiers.new("sol", "SOLIDIFY"); _sol.thickness = 0.0032
        for _p in _co14.data.polygons:
            _p.use_smooth = True
        _co14.data.materials.append(_curtain14_mat())
        _cloth14_ok = True
    sc.frame_set(35)
except Exception as _e:
    print("V14 cloth failed", _e)
if not _cloth14_ok:
    _bad = bpy.data.objects.get("Curtain14")
    if _bad:
        _bad.hide_render = True
if _cloth14_ok:
    if _curt13:
        _curt13.hide_render = True
    _c10 = bpy.data.objects.get("Curtain10")
    if _c10:
        _c10.hide_render = True
print("V14 override done cloth=%s" % _cloth14_ok)
sc.view_settings.exposure = -0.62


# ---------------- v15 ROOT FIX (still only, from v14c self-reject) ----------------
# v14c tells: blade streak texture reads brushed wood/laminate (captured
# shutter diff+normal stretched along length + metallic 0.70 = wood grain
# specular), curtain smooth tubes (weave tile too fine to read, slub streak
# smear), bench end grain striped not ringed + top smooth orange laminate,
# overall archviz.
# Root: (1) blades = POWDER-COAT aluminium: dielectric paint (metallic 0),
# near-uniform colour (only +-6% large patches), orange-peel isotropic
# micro-bump, soft coat sheen, roughness 0.40-0.58 patchy. No lengthwise
# streak anywhere. Frame darker powder-coat for contrast.
# (2) curtain: coarser weave tile + stronger normal + warp/weft checker
# bump at thread scale + fold-valley AO; cloth re-sim softer bending,
# fold amplitude/phase varying along the drop, hem flare.
# (3) bench: oak veneer 2k finer repeat, greyer/darker, strong bump,
# scratch+dust; end grain = true concentric rings (noise-warped radial
# sine, early/latewood ramp, pores, drying checks).
# (4) crisper sun (0.9deg) for real shadow edges.
_r15 = random.Random(15015)

def _powder15(name, tint, rough_lo, rough_hi, under=False):
    m, nd, lk = mat(name); b = bsdf(nd)
    b.inputs["Metallic"].default_value = 0.0      # paint, not bare metal
    try:
        b.inputs["Specular IOR Level"].default_value = 0.55
        b.inputs["Coat Weight"].default_value = 0.35
        b.inputs["Coat Roughness"].default_value = 0.38
    except KeyError:
        pass
    geo = nd.new("ShaderNodeNewGeometry")
    wp = geo.outputs["Position"]
    pn = noise(nd, lk, wp, 1.9, 4.0, 0.82)        # faint handling patches
    col = mixrgb(nd, lk, 1.0, tint,
                 maprange(nd, lk, pn.outputs["Fac"], 0.20, 0.80, 0.93, 1.07),
                 "MULTIPLY")
    oi = nd.new("ShaderNodeObjectInfo")           # per-blade tone
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, oi.outputs["Random"], 0.0, 1.0, 0.90, 1.10),
                 "MULTIPLY")
    tc = nd.new("ShaderNodeTexCoord")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["Object"], sep.inputs["Vector"])
    cf = maprange(nd, lk, sep.outputs["Y"], -0.086, 0.086, 0.0, 1.0)
    if under:
        grad = _ramp3(nd, lk, cf, [(0.0, (1.16, 1.12, 1.06)),
                                   (0.25, (1.0, 1.0, 1.0)),
                                   (0.70, (0.86, 0.86, 0.87)),
                                   (1.0, (0.68, 0.68, 0.70))])
    else:
        grad = _ramp3(nd, lk, cf, [(0.0, (0.82, 0.82, 0.83)),
                                   (0.30, (1.04, 1.03, 1.02)),
                                   (0.72, (0.98, 0.98, 0.98)),
                                   (1.0, (0.88, 0.88, 0.89))])
    col = mixrgb(nd, lk, 1.0, col, grad, "MULTIPLY")
    if not under:  # stiffening-groove AO band
        dy = mathop(nd, lk, "DIVIDE",
                    mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], -0.012), 0.011)
        groove = mathop(nd, lk, "EXPONENT",
                        mathop(nd, lk, "MULTIPLY",
                               mathop(nd, lk, "MULTIPLY", dy, dy), -1.0))
        col = mixrgb(nd, lk, 1.0, col,
                     mathop(nd, lk, "SUBTRACT", 1.0,
                            mathop(nd, lk, "MULTIPLY", groove, 0.34)),
                     "MULTIPLY")
    ao = nd.new("ShaderNodeAmbientOcclusion")
    ao.samples = 6; ao.inputs["Distance"].default_value = 0.025
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, ao.outputs["Color"], 0.0, 1.0,
                          0.70 if under else 0.82, 1.0), "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    r = maprange(nd, lk, pn.outputs["Fac"], 0.20, 0.80, rough_lo, rough_hi)
    gn = noise(nd, lk, texcoord(nd, lk, (420, 420, 420)), 2.0, 3.0, 0.87)
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, gn.outputs["Fac"], 0.15, 0.85, 0.90, 1.12))
    lk.new(r, b.inputs["Roughness"])
    # orange-peel: fine ISOTROPIC bump, no direction = no wood grain
    peel = noise(nd, lk, texcoord(nd, lk, (1500, 1500, 1500)), 2.0, 2.0, 0.85)
    lk.new(bump(nd, lk, peel.outputs["Fac"], 0.85, 0.000035),
           b.inputs["Normal"])
    return m

_tops15, _unders15, _lips15 = [], [], []
for _i in range(8):
    _t = _r15.uniform(0.82, 1.16); _w = _r15.uniform(0.92, 1.08)
    _grey = _r15.uniform(0.0, 0.30)
    _tint = tuple((1-_grey)*c + _grey*0.035 for c in
                  (0.056*_t*_w, 0.034*_t, 0.019*_t/_w))
    _top = _powder15("Blade15Top%d" % _i, _tint,
                     _r15.uniform(0.30, 0.38), _r15.uniform(0.44, 0.54))
    _rewire(_top, dust=0.22)
    _utint = tuple(c*0.78 for c in _tint)
    _und = _powder15("Blade15Under%d" % _i, _utint,
                     _r15.uniform(0.50, 0.58), _r15.uniform(0.66, 0.76),
                     under=True)
    _lip = _powder15("Blade15Lip%d" % _i, tuple(c*0.88 for c in _utint),
                     0.48, 0.68, under=True)
    _tops15.append(_top); _unders15.append(_und); _lips15.append(_lip)

_blades15 = [o for o in bpy.data.objects if o.name.startswith("Blade")]
for _o in _blades15:
    _v = _r15.randrange(8)
    if len(_o.data.materials) >= 3:
        _o.data.materials[0] = _tops15[_v]
        _o.data.materials[1] = _unders15[_v]
        _o.data.materials[2] = _lips15[_v]
print("V15 blades powder-coat=%d" % len(_blades15))

# darker powder-coat frame for contrast against blades/wall
_frame15 = _powder15("Frame15", (0.030, 0.028, 0.026), 0.42, 0.58)
for _o in bpy.data.objects:
    if _o.name.startswith(("FrameL", "FrameR", "FrameT", "FrameB",
                           "BotRail", "Stile", "Mullion", "TiltBar")) \
            and hasattr(_o.data, "materials") and len(_o.data.materials):
        for _si in range(len(_o.data.materials)):
            _o.data.materials[_si] = _frame15

sun.data.angle = math.radians(0.9)
bounce.data.energy = 0.92

# --- bench: finer oak top + true ringed end grain ---
def _endgrain15(name, oy, oz, tint):
    m, nd, lk = mat(name); b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["Object"], sep.inputs["Vector"])
    dy = mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], oy)
    dz = mathop(nd, lk, "MULTIPLY",
                mathop(nd, lk, "SUBTRACT", sep.outputs["Z"], oz), 1.9)
    r = mathop(nd, lk, "SQRT",
               mathop(nd, lk, "ADD", mathop(nd, lk, "MULTIPLY", dy, dy),
                      mathop(nd, lk, "MULTIPLY", dz, dz)))
    wn = noise(nd, lk, tc.outputs["Object"], 38.0, 3.0, 0.82)
    # concentric rings, spacing warped by noise (not perfect circles)
    ph = mathop(nd, lk, "ADD",
                mathop(nd, lk, "MULTIPLY", r, 1450.0),
                mathop(nd, lk, "MULTIPLY", wn.outputs["Fac"], 9.0))
    ring = mathop(nd, lk, "MULTIPLY",
                  mathop(nd, lk, "ADD",
                         mathop(nd, lk, "SINE", ph), 1.0), 0.5)
    ring = mathop(nd, lk, "POWER", ring, 1.7)   # thin dark latewood lines
    col = ramp2(nd, lk, ring,
                tuple(c*0.52 for c in tint), tuple(c*1.18 for c in tint),
                0.25, 0.80)
    pore = noise(nd, lk, texcoord(nd, lk, (950, 950, 950)), 2.0, 2.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, pore.outputs["Fac"], 0.18, 0.82, 0.70, 1.12),
                 "MULTIPLY")
    chk = noise(nd, lk, texcoord(nd, lk, (6.0, 70.0, 70.0)), 2.4, 2.0, 0.9)
    cf2 = maprange(nd, lk, chk.outputs["Fac"], 0.66, 0.84, 0.0, 0.55)
    cf2 = mathop(nd, lk, "MULTIPLY", cf2,
                 maprange(nd, lk, r, 0.010, 0.038, 0.25, 1.0))
    col = mixrgb(nd, lk, cf2, col, (0.10, 0.065, 0.04))
    lk.new(col, b.inputs["Base Color"])
    lk.new(maprange(nd, lk, pore.outputs["Fac"], 0.0, 1.0, 0.66, 0.92),
           b.inputs["Roughness"])
    lk.new(bump(nd, lk, ring, 0.8, 0.00012), b.inputs["Normal"])
    return m

_slats15 = sorted([o for o in bpy.data.objects
                   if o.name.startswith("BenchSlat")], key=lambda o: o.name)
for _i, _o in enumerate(_slats15):
    _t = _r15.uniform(0.86, 1.10)
    _om = photo_mat("Oak15_%d" % _i, "oak_veneer_01", "XY", 0.85,
                    (0.135*_t, 0.104*_t, 0.077*_t), 1.0, 1.15, rand_tint=0.04)
    for _n in _om.node_tree.nodes:
        if _n.type == "MAPPING":
            _n.inputs["Location"].default_value = (
                _r15.uniform(0, 2), _i*0.37 + _r15.uniform(-0.05, 0.05), 0)
    _nd, _lk = _om.node_tree.nodes, _om.node_tree.links
    _b = bsdf(_nd)
    _src = _b.inputs["Roughness"].links[0].from_socket
    for _l in list(_b.inputs["Roughness"].links):
        _lk.remove(_l)
    _bw = _nd.new("ShaderNodeRGBToBW")
    _lk.new(_src, _bw.inputs["Color"])
    _lk.new(maprange(_nd, _lk, _bw.outputs["Val"], 0.0, 1.0, 0.55, 0.88),
            _b.inputs["Roughness"])
    _rewire(_om, scratch=0.34, dust=0.30)
    _sm = photo_mat("Oak15Side_%d" % _i, "oak_veneer_01", "XZ", 0.85,
                    (0.118*_t, 0.091*_t, 0.067*_t), 1.0, 1.1)
    _em = _endgrain15("End15_%d" % _i, _r15.uniform(-0.020, 0.020),
                      _r15.uniform(-0.008, 0.008),
                      (0.175*_t, 0.134*_t, 0.096*_t))
    if len(_o.data.materials) >= 3:
        _o.data.materials[0] = _om
        _o.data.materials[1] = _em
        _o.data.materials[2] = _sm
print("V15 bench slats=%d" % len(_slats15))

# --- curtain: coarser weave + thread bump + softer varied cloth ---
def _curtain15_mat():
    m, nd, lk = mat("Curtain15M"); b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (3.4, 7.5, 1.0)   # coarser weave
    lk.new(tc.outputs["UV"], mp.inputs["Vector"])
    vec = mp.outputs["Vector"]
    def _ltex(suffix, srgb):
        t = nd.new("ShaderNodeTexImage")
        _f = "linen_beige_%s_2k.jpg" % suffix
        t.image = _img(_f if os.path.exists(os.path.join(ASSETS, _f))
                       else "linen_beige_%s_1k.jpg" % suffix, srgb)
        t.extension = "REPEAT"
        lk.new(vec, t.inputs["Vector"])
        return t
    col = mixrgb(nd, lk, 1.0, _ltex("diff", True).outputs["Color"],
                 (0.52, 0.47, 0.39), "MULTIPLY")
    mp2 = nd.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (7.0, 38.0, 1.0)
    lk.new(tc.outputs["UV"], mp2.inputs["Vector"])
    slub = noise(nd, lk, mp2.outputs["Vector"], 2.0, 3.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, slub.outputs["Fac"], 0.18, 0.82, 0.88, 1.08),
                 "MULTIPLY")
    geo = nd.new("ShaderNodeNewGeometry")
    dn = noise(nd, lk, geo.outputs["Position"], 1.35, 3.0, 0.8)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, dn.outputs["Fac"], 0.25, 0.75, 0.85, 1.06),
                 "MULTIPLY")
    ao = nd.new("ShaderNodeAmbientOcclusion")   # fold-valley shading
    ao.samples = 8; ao.inputs["Distance"].default_value = 0.055
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, ao.outputs["Color"], 0.0, 1.0, 0.72, 1.0),
                 "MULTIPLY")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["UV"], sep.inputs["Vector"])
    col = mixrgb(nd, lk, 1.0, col,
                 _ramp3(nd, lk, sep.outputs["Y"],
                        [(0.0, (0.78, 0.77, 0.76)), (0.10, (1.0, 1.0, 1.0)),
                         (0.90, (1.0, 1.0, 1.0)), (1.0, (0.90, 0.90, 0.90))]),
                 "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    rbw = nd.new("ShaderNodeRGBToBW")
    lk.new(_ltex("rough", False).outputs["Color"], rbw.inputs["Color"])
    lk.new(maprange(nd, lk, rbw.outputs["Val"], 0.0, 1.0, 0.80, 0.98),
           b.inputs["Roughness"])
    try:
        b.inputs["Specular IOR Level"].default_value = 0.12
        b.inputs["Sheen Weight"].default_value = 0.42
        b.inputs["Sheen Roughness"].default_value = 0.5
        b.inputs["Sheen Color"].default_value = (0.82, 0.77, 0.68, 1)
    except KeyError:
        pass
    nm = nd.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 2.3
    lk.new(_ltex("nor_gl", False).outputs["Color"], nm.inputs["Color"])
    # warp/weft thread bump at readable scale
    mp3 = nd.new("ShaderNodeMapping")
    mp3.inputs["Scale"].default_value = (260.0, 260.0, 1.0)
    lk.new(tc.outputs["UV"], mp3.inputs["Vector"])
    chk = nd.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 1.0
    lk.new(mp3.outputs["Vector"], chk.inputs["Vector"])
    fib = noise(nd, lk, mp3.outputs["Vector"], 2.0, 2.0, 0.87)
    hgt = fib.outputs["Fac"]
    lk.new(bump(nd, lk, hgt, 0.9, 0.00006, nm.outputs["Normal"]),
           b.inputs["Normal"])
    out = nd["Material Output"]
    for _l in list(out.inputs["Surface"].links):
        lk.remove(_l)
    tr = nd.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (0.72, 0.65, 0.53, 1)
    mixs = nd.new("ShaderNodeMixShader")
    mixs.inputs["Fac"].default_value = 0.13
    lk.new(b.outputs["BSDF"], mixs.inputs[1])
    lk.new(tr.outputs["BSDF"], mixs.inputs[2])
    lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return m

_cloth15_ok = False
# v15 cloth re-sim crumples (a-d); keep v14 baked folds, new material only
_c14 = bpy.data.objects.get("Curtain14")
if _c14 and len(_c14.data.materials):
    _c14.data.materials[0] = _curtain15_mat()
    _cloth15_ok = True
try:
    raise RuntimeError('skip v15 cloth re-sim')
    _nx, _nz = 72, 80
    _cx, _cy, _zt = -0.31, -0.205, 2.875
    _col_ph = []
    _ph = 0.0
    for _ix in range(_nx+1):
        _ph += _r15.uniform(0.55, 1.05)
        _col_ph.append(_ph)
    _verts, _faces = [], []
    for _iz in range(_nz+1):
        _v = _iz/_nz
        _amp = 1.0
        for _ix in range(_nx+1):
            _u = _ix/_nx
            _x = _cx + (_u-0.5)*1.30
            _y = _cy + 0.016*math.sin(_col_ph[_ix] + _v*2.2) \
                 + 0.007*math.sin(_u*math.pi*23.0 - _v*4.0)
            _z = 0.045 + (_zt-0.045)*_v + (0.014*math.sin(_u*19.0+1.3)
                                           if _iz == 0 else 0.0)
            _verts.append((_x, _y, _z))
    for _iz in range(_nz):
        for _ix in range(_nx):
            _a = _iz*(_nx+1)+_ix
            _faces.append((_a, _a+1, _a+_nx+2, _a+_nx+1))
    _me = bpy.data.meshes.new("Curtain15")
    _me.from_pydata(_verts, [], _faces); _me.update()
    _uv = _me.uv_layers.new(name="UVMap")
    for _iz in range(_nz):
        for _ix in range(_nx):
            _poly = _me.polygons[_iz*_nx+_ix]
            _uvs = [(_ix/_nx, _iz/_nz), ((_ix+1)/_nx, _iz/_nz),
                    ((_ix+1)/_nx, (_iz+1)/_nz), (_ix/_nx, (_iz+1)/_nz)]
            for _loop, _co in zip(_poly.loop_indices, _uvs):
                _uv.data[_loop].uv = _co
    _co15 = bpy.data.objects.new("Curtain15", _me)
    bpy.context.collection.objects.link(_co15)
    _pin = _co15.vertex_groups.new(name="pin")
    _pin.add([_nz*(_nx+1)+i for i in range(_nx+1)], 1.0, "REPLACE")
    _co15.shape_key_add(name="Basis")
    _gk = _co15.shape_key_add(name="gather")
    for _i, _kv in enumerate(_gk.data):
        _iz = _i // (_nx+1); _ix = _i % (_nx+1)
        _v = _iz/_nz; _u = _ix/_nx
        _bunch = 0.030*math.sin(_u*math.pi*5.0 + 0.8) \
                 + 0.016*math.sin(_u*math.pi*11.0 - 1.7)
        _gx = _cx + (_u-0.5)*0.46 + _bunch
        _f = _v**2.1
        _kv.co.x = _verts[_i][0]*(1-_f) + _gx*_f
        _kv.co.y = _verts[_i][1] + 0.042*math.sin(_col_ph[_ix]*1.7)*(_v**2)
    _gk.value = 0.0
    _gk.keyframe_insert("value", frame=1)
    _gk.value = 1.0
    _gk.keyframe_insert("value", frame=46)
    _gk.keyframe_insert("value", frame=140)
    _cl = _co15.modifiers.new("cloth", "CLOTH")
    _cl.settings.quality = 8
    _cl.settings.mass = 0.45
    _cl.settings.tension_stiffness = 12.0
    _cl.settings.compression_stiffness = 12.0
    _cl.settings.shear_stiffness = 8.0
    _cl.settings.bending_stiffness = 0.28
    _cl.settings.vertex_group_mass = "pin"
    _cl.settings.pin_stiffness = 1.0
    _cs = _cl.collision_settings
    _cs.use_collision = True
    _cs.collision_quality = 4
    _cs.distance_min = 0.003
    _cs.use_self_collision = True
    _cs.self_collision_quality = 4
    try:
        _cs.self_collision_distance_min = 0.0012
    except Exception:
        pass
    try:
        _cs.self_friction = 6.0
    except Exception:
        pass
    for _nm, _loc, _size, _rot in (
            ("CurtainWallColl15", (-0.31, -0.012, 1.45), (1.4, 2.95),
             (math.radians(90), 0, 0)),
            ("CurtainFloorColl15", (-0.31, -0.30, 0.002), (1.4, 0.9),
             (0, 0, 0))):
        _cp = plane(_nm, _loc, _size, None, rot=_rot)
        _cp.modifiers.new("coll", "COLLISION")
        try:
            _cp.collision.thickness_outer = 0.008
            _cp.collision.damping = 0.5
        except Exception:
            pass
        _cp.hide_render = True
    sc.frame_set(1)
    for _f in range(2, 141):
        sc.frame_set(_f)
    _dg = bpy.context.evaluated_depsgraph_get()
    _ev = _co15.evaluated_get(_dg)
    _sim = bpy.data.meshes.new_from_object(_ev)
    _xs = [v.co.x for v in _sim.vertices]
    _ys = [v.co.y for v in _sim.vertices]
    _zs = [v.co.z for v in _sim.vertices]
    print("V15 cloth verts=%d x %.2f..%.2f y %.3f..%.3f z %.2f..%.2f" %
          (len(_sim.vertices), min(_xs), max(_xs), min(_ys), max(_ys),
           min(_zs), max(_zs)))
    if len(_sim.vertices) > 1000 and max(_zs) > 2.7 and min(_zs) < 0.35:
        _co15.modifiers.clear()
        _co15.data = _sim
        _sol = _co15.modifiers.new("sol", "SOLIDIFY"); _sol.thickness = 0.0032
        for _p in _co15.data.polygons:
            _p.use_smooth = True
        _co15.data.materials.append(_curtain15_mat())
        _cloth15_ok = True
    sc.frame_set(35)
except Exception as _e:
    print("V15 cloth failed", _e)
if _cloth15_ok:
    for _nm in ("Curtain13", "Curtain10"):
        _co_old = bpy.data.objects.get(_nm)
        if _co_old:
            _co_old.hide_render = True
print("V15 override done cloth=%s" % _cloth15_ok)
sc.view_settings.exposure = -0.58



# ---------------- v16 ROOT FIX (still only, from v15e self-reject) ----------------
# v15e tells: blades pale grey-mauve + tube-like (curved profile, specular
# band runs full length), curtain smooth tubes (weave unreadable), bench
# end-grain rings barely visible, bench top fairly smooth.
# Root: (1) blade GEOMETRY rebuilt with long FLAT top facet, narrow deep
# stiffening groove + rib, flat underside, small twist; material warmer/
# darker bronze, slight metallic, roughness patch contrast up + lengthwise
# patch noise so the specular band BREAKS along the blade; sharper groove
# shadow band + rib highlight. (2) curtain: low-frequency irregular fold
# displacement on the v14 baked cloth (wavelengths >=0.45m, zero at rod,
# stronger at hem -- irregularity without crumple) + coarser weave,
# checker warp/weft bump actually wired at readable scale, slub bands.
# (3) bench: slats thicker/wider with stepped ends = larger visible end
# face, end-grain rings wider + much stronger contrast, top larger grain
# scale + stronger bump/scratch/dust wear.
_r16 = random.Random(16016)

def _bronze16(name, tint, rough_lo, rough_hi, under=False, flat=False):
    m, nd, lk = mat(name); b = bsdf(nd)
    b.inputs["Metallic"].default_value = 0.0
    try:
        b.inputs["Specular IOR Level"].default_value = 0.30
        b.inputs["Coat Weight"].default_value = 0.08
        b.inputs["Coat Roughness"].default_value = 0.50
    except KeyError:
        pass
    geo = nd.new("ShaderNodeNewGeometry")
    wp = geo.outputs["Position"]
    pn = noise(nd, lk, wp, 2.2, 4.0, 0.82)        # handling/oxidation patches
    col = mixrgb(nd, lk, 1.0, tint,
                 maprange(nd, lk, pn.outputs["Fac"], 0.18, 0.82, 0.88, 1.12),
                 "MULTIPLY")
    oi = nd.new("ShaderNodeObjectInfo")            # per-blade tone
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, oi.outputs["Random"], 0.0, 1.0, 0.88, 1.12),
                 "MULTIPLY")
    if not flat:
        tc = nd.new("ShaderNodeTexCoord")
        sep = nd.new("ShaderNodeSeparateXYZ")
        lk.new(tc.outputs["Object"], sep.inputs["Vector"])
        cf = maprange(nd, lk, sep.outputs["Y"], -0.086, 0.086, 0.0, 1.0)
        if under:
            grad = _ramp3(nd, lk, cf, [(0.0, (1.05, 1.02, 0.98)),
                                       (0.25, (1.0, 1.0, 1.0)),
                                       (0.70, (0.84, 0.84, 0.85)),
                                       (1.0, (0.64, 0.64, 0.66))])
        else:   # flat facet stays even; lip + rear fall off
            grad = _ramp3(nd, lk, cf, [(0.0, (0.74, 0.73, 0.73)),
                                       (0.16, (1.0, 1.0, 1.0)),
                                       (0.62, (1.0, 0.99, 0.98)),
                                       (1.0, (0.80, 0.80, 0.81))])
        col = mixrgb(nd, lk, 1.0, col, grad, "MULTIPLY")
        if not under:
            # sharp groove shadow (narrow, deep) at y=-0.011
            dy = mathop(nd, lk, "DIVIDE",
                        mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], -0.011),
                        0.0045)
            groove = mathop(nd, lk, "EXPONENT",
                            mathop(nd, lk, "MULTIPLY",
                                   mathop(nd, lk, "MULTIPLY", dy, dy), -1.0))
            col = mixrgb(nd, lk, 1.0, col,
                         mathop(nd, lk, "SUBTRACT", 1.0,
                                mathop(nd, lk, "MULTIPLY", groove, 0.58)),
                         "MULTIPLY")
            # rib highlight just rear of groove
            dy2 = mathop(nd, lk, "DIVIDE",
                         mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], 0.004),
                         0.006)
            rib = mathop(nd, lk, "EXPONENT",
                         mathop(nd, lk, "MULTIPLY",
                                mathop(nd, lk, "MULTIPLY", dy2, dy2), -1.0))
            col = mixrgb(nd, lk, 1.0, col,
                         mathop(nd, lk, "ADD", 1.0,
                                mathop(nd, lk, "MULTIPLY", rib, 0.13)),
                         "MULTIPLY")
    ao = nd.new("ShaderNodeAmbientOcclusion")
    ao.samples = 6; ao.inputs["Distance"].default_value = 0.020
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, ao.outputs["Color"], 0.0, 1.0,
                          0.68 if under else 0.80, 1.0), "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    # roughness: wide patch contrast + lengthwise patches break the band
    r = maprange(nd, lk, pn.outputs["Fac"], 0.18, 0.82, rough_lo, rough_hi)
    ln = noise(nd, lk, texcoord(nd, lk, (4.5, 26.0, 26.0)), 2.0, 3.0, 0.85)
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, ln.outputs["Fac"], 0.15, 0.85, 0.76, 1.32))
    gn = noise(nd, lk, texcoord(nd, lk, (420, 420, 420)), 2.0, 3.0, 0.87)
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, gn.outputs["Fac"], 0.15, 0.85, 0.86, 1.16))
    lk.new(r, b.inputs["Roughness"])
    peel = noise(nd, lk, texcoord(nd, lk, (1500, 1500, 1500)), 2.0, 2.0, 0.85)
    lk.new(bump(nd, lk, peel.outputs["Fac"], 0.85, 0.000035),
           b.inputs["Normal"])
    return m

_tops16, _unders16, _lips16 = [], [], []
for _i in range(8):
    _t = _r16.uniform(0.84, 1.14); _w = _r16.uniform(0.93, 1.07)
    _tint = (0.033*_t*_w, 0.0160*_t, 0.0058*_t/_w)   # warmer, darker bronze
    _top = _bronze16("Blade16Top%d" % _i, _tint,
                     _r16.uniform(0.36, 0.44), _r16.uniform(0.60, 0.72))
    pass  # no dust wash on bronze (mauve root)
    _utint = tuple(c*0.82 for c in _tint)
    _und = _bronze16("Blade16Under%d" % _i, _utint,
                     _r16.uniform(0.48, 0.56), _r16.uniform(0.68, 0.80),
                     under=True)
    _lip = _bronze16("Blade16Lip%d" % _i, tuple(c*0.82 for c in _utint),
                     0.46, 0.70, under=True)
    _tops16.append(_top); _unders16.append(_und); _lips16.append(_lip)

# flatter-facet profile: rolled lip, LONG FLAT top, narrow deep groove,
# rib, second flat, rear taper, flat underside (y,z)
_PROF16 = [(-0.086, -0.0035), (-0.084, 0.0018), (-0.078, 0.0052),
           (-0.068, 0.0072), (-0.040, 0.0078), (-0.020, 0.0078),
           (-0.014, 0.0032), (-0.008, 0.0030), (-0.002, 0.0086),
           (0.030, 0.0088), (0.058, 0.0068), (0.080, 0.0032),
           (0.086, 0.0006),                              # top, front->rear
           (0.086, -0.0042), (0.050, -0.0068), (0.000, -0.0068),
           (-0.050, -0.0068), (-0.078, -0.0076)]         # underside
_SEG16 = [2, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2]
_blades16 = [o for o in bpy.data.objects if o.name.startswith("Blade")]
for _o in _blades16:
    _xs = [c[0] for c in _o.bound_box]
    _width = max(_xs) - min(_xs)
    _twist = math.radians(_r16.uniform(-0.55, 0.55))
    _bow = _r16.uniform(-0.0010, 0.0010)
    _thick = _r16.uniform(0.94, 1.06)
    _nx = 16; _np = len(_PROF16)
    _verts, _faces, _mats = [], [], []
    for _ix in range(_nx+1):
        _u = _ix/_nx
        _th = _twist * math.sin(math.pi*_u)
        _ct, _st = math.cos(_th), math.sin(_th)
        for (_py, _pz) in _PROF16:
            _pz *= _thick
            _verts.append((-_width/2 + _width*_u,
                           _py*_ct - _pz*_st,
                           _py*_st + _pz*_ct + _bow*math.sin(math.pi*_u)))
    for _ix in range(_nx):
        for _i in range(_np):
            _j = (_i+1) % _np
            _a = _ix*_np + _i; _b = _ix*_np + _j
            _faces.append((_a, _b, _b+_np, _a+_np))
            _mats.append(_SEG16[_i])
    _faces.append(tuple(range(_np-1, -1, -1))); _mats.append(2)
    _faces.append(tuple(range(_nx*_np, (_nx+1)*_np))); _mats.append(2)
    _me = bpy.data.meshes.new(_o.name + "16")
    _me.from_pydata(_verts, [], _faces); _me.update()
    _v = _r16.randrange(8)
    _me.materials.append(_tops16[_v])
    _me.materials.append(_unders16[_v])
    _me.materials.append(_lips16[_v])
    for _p, _mi in zip(_me.polygons, _mats):
        _p.material_index = _mi
        _p.use_smooth = True
    for _mod in list(_o.modifiers):
        _o.modifiers.remove(_mod)
    _o.data = _me
    _bv = _o.modifiers.new("bev16", "BEVEL")
    _bv.width = 0.0004; _bv.segments = 2; _bv.limit_method = "ANGLE"
    try:
        bpy.context.view_layer.objects.active = _o
        _o.select_set(True)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(8))
        _o.select_set(False)
    except Exception:
        pass
print("V16 blades flat-facet bronze=%d" % len(_blades16))

# warm dark frame, darker than blades
_frame16 = _bronze16("Frame16", (0.021, 0.016, 0.012), 0.44, 0.62, flat=True)
for _o in bpy.data.objects:
    if _o.name.startswith(("FrameL", "FrameR", "FrameT", "FrameB",
                           "BotRail", "Stile", "Mullion", "TiltBar")) \
            and hasattr(_o.data, "materials") and len(_o.data.materials):
        for _si in range(len(_o.data.materials)):
            _o.data.materials[_si] = _frame16

# --- bench: bigger end face, strong rings, worn top ---
def _endgrain16(name, oy, oz, tint):
    m, nd, lk = mat(name); b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["Object"], sep.inputs["Vector"])
    dy = mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], oy)
    dz = mathop(nd, lk, "MULTIPLY",
                mathop(nd, lk, "SUBTRACT", sep.outputs["Z"], oz), 1.55)
    r = mathop(nd, lk, "SQRT",
               mathop(nd, lk, "ADD", mathop(nd, lk, "MULTIPLY", dy, dy),
                      mathop(nd, lk, "MULTIPLY", dz, dz)))
    wn = noise(nd, lk, tc.outputs["Object"], 34.0, 3.0, 0.82)
    ph = mathop(nd, lk, "ADD",
                mathop(nd, lk, "MULTIPLY", r, 700.0),     # wider rings
                mathop(nd, lk, "MULTIPLY", wn.outputs["Fac"], 4.6))
    ring = mathop(nd, lk, "MULTIPLY",
                  mathop(nd, lk, "ADD",
                         mathop(nd, lk, "SINE", ph), 1.0), 0.5)
    ring = mathop(nd, lk, "POWER", ring, 2.2)   # thin dark latewood lines
    col = ramp2(nd, lk, ring,
                tuple(c*0.16 for c in tint), tuple(c*1.45 for c in tint),
                0.22, 0.78)                     # strong ring contrast
    pore = noise(nd, lk, texcoord(nd, lk, (950, 950, 950)), 2.0, 2.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, pore.outputs["Fac"], 0.18, 0.82, 0.66, 1.14),
                 "MULTIPLY")
    chk = noise(nd, lk, texcoord(nd, lk, (6.0, 70.0, 70.0)), 2.4, 2.0, 0.9)
    cf2 = maprange(nd, lk, chk.outputs["Fac"], 0.64, 0.82, 0.0, 0.62)
    cf2 = mathop(nd, lk, "MULTIPLY", cf2,
                 maprange(nd, lk, r, 0.010, 0.040, 0.25, 1.0))
    col = mixrgb(nd, lk, cf2, col, (0.085, 0.055, 0.034))
    lk.new(col, b.inputs["Base Color"])
    lk.new(maprange(nd, lk, pore.outputs["Fac"], 0.0, 1.0, 0.64, 0.92),
           b.inputs["Roughness"])
    lk.new(bump(nd, lk, ring, 0.9, 0.00018), b.inputs["Normal"])
    return m

_slats16 = sorted([o for o in bpy.data.objects
                   if o.name.startswith("BenchSlat")], key=lambda o: o.name)
for _i, _o in enumerate(_slats16):
    _t = _r16.uniform(0.86, 1.10)
    _om = photo_mat("Oak16_%d" % _i, "oak_veneer_01", "XY", 0.68,
                    (0.104*_t, 0.072*_t, 0.046*_t), 1.0, 1.6, rand_tint=0.04)
    for _n in _om.node_tree.nodes:
        if _n.type == "MAPPING":
            _n.inputs["Location"].default_value = (
                _r16.uniform(0, 2), _i*0.41 + _r16.uniform(-0.05, 0.05), 0)
    _nd, _lk = _om.node_tree.nodes, _om.node_tree.links
    _b = bsdf(_nd)
    _src = _b.inputs["Roughness"].links[0].from_socket
    for _l in list(_b.inputs["Roughness"].links):
        _lk.remove(_l)
    _bw = _nd.new("ShaderNodeRGBToBW")
    _lk.new(_src, _bw.inputs["Color"])
    _lk.new(maprange(_nd, _lk, _bw.outputs["Val"], 0.0, 1.0, 0.50, 0.90),
            _b.inputs["Roughness"])
    _rewire(_om, scratch=0.42, dust=0.07, drift=0.08)   # top wear
    _sm = photo_mat("Oak16Side_%d" % _i, "oak_veneer_01", "XZ", 0.68,
                    (0.110*_t, 0.083*_t, 0.060*_t), 1.0, 1.3)
    _em = _endgrain16("End16_%d" % _i, _r16.uniform(-0.022, 0.022),
                      _r16.uniform(-0.009, 0.009),
                      (0.185*_t, 0.140*_t, 0.099*_t))
    if len(_o.data.materials) >= 3:
        _o.data.materials[0] = _om
        _o.data.materials[1] = _em
        _o.data.materials[2] = _sm
    # larger visible end face: thicker + wider slats, stepped left ends
    _o.scale.z *= 1.55
    _o.scale.y *= 1.13
    _o.location.x += (-0.026, -0.010, 0.006, -0.018, 0.012)[_i % 5]
    _o.location.z += 0.004
print("V16 bench slats=%d" % len(_slats16))

# --- curtain: irregular folds without crumple + readable weave ---
def _curtain16_mat():
    m, nd, lk = mat("Curtain16M"); b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.3, 2.8, 1.0)   # coarser weave
    lk.new(tc.outputs["UV"], mp.inputs["Vector"])
    vec = mp.outputs["Vector"]
    def _ltex(suffix, srgb):
        t = nd.new("ShaderNodeTexImage")
        _f = "linen_beige_%s_2k.jpg" % suffix
        t.image = _img(_f if os.path.exists(os.path.join(ASSETS, _f))
                       else "linen_beige_%s_1k.jpg" % suffix, srgb)
        t.extension = "REPEAT"
        lk.new(vec, t.inputs["Vector"])
        return t
    col = mixrgb(nd, lk, 1.0, _ltex("diff", True).outputs["Color"],
                 (0.48, 0.43, 0.35), "MULTIPLY")
    mp2 = nd.new("ShaderNodeMapping")          # horizontal slub bands
    mp2.inputs["Scale"].default_value = (2.0, 64.0, 1.0)
    lk.new(tc.outputs["UV"], mp2.inputs["Vector"])
    slub = noise(nd, lk, mp2.outputs["Vector"], 2.0, 3.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, slub.outputs["Fac"], 0.18, 0.82, 0.82, 1.10),
                 "MULTIPLY")
    geo = nd.new("ShaderNodeNewGeometry")
    dn = noise(nd, lk, geo.outputs["Position"], 1.35, 3.0, 0.8)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, dn.outputs["Fac"], 0.25, 0.75, 0.84, 1.06),
                 "MULTIPLY")
    ao = nd.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8; ao.inputs["Distance"].default_value = 0.055
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, ao.outputs["Color"], 0.0, 1.0, 0.70, 1.0),
                 "MULTIPLY")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["UV"], sep.inputs["Vector"])
    col = mixrgb(nd, lk, 1.0, col,
                 _ramp3(nd, lk, sep.outputs["Y"],
                        [(0.0, (0.76, 0.75, 0.74)), (0.10, (1.0, 1.0, 1.0)),
                         (0.90, (1.0, 1.0, 1.0)), (1.0, (0.89, 0.89, 0.89))]),
                 "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    rbw = nd.new("ShaderNodeRGBToBW")
    lk.new(_ltex("rough", False).outputs["Color"], rbw.inputs["Color"])
    lk.new(maprange(nd, lk, rbw.outputs["Val"], 0.0, 1.0, 0.80, 0.98),
           b.inputs["Roughness"])
    try:
        b.inputs["Specular IOR Level"].default_value = 0.12
        b.inputs["Sheen Weight"].default_value = 0.36
        b.inputs["Sheen Roughness"].default_value = 0.5
        b.inputs["Sheen Color"].default_value = (0.82, 0.77, 0.68, 1)
    except KeyError:
        pass
    nm = nd.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 3.0
    lk.new(_ltex("nor_gl", False).outputs["Color"], nm.inputs["Color"])
    # warp/weft checker at readable scale, wired into bump (v15 left it out)
    mp3 = nd.new("ShaderNodeMapping")
    mp3.inputs["Scale"].default_value = (34.0, 98.0, 1.0)
    lk.new(tc.outputs["UV"], mp3.inputs["Vector"])
    chk = nd.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 1.0
    lk.new(mp3.outputs["Vector"], chk.inputs["Vector"])
    fib = noise(nd, lk, mp3.outputs["Vector"], 2.0, 2.0, 0.87)
    hgt = mathop(nd, lk, "ADD",
                 mathop(nd, lk, "MULTIPLY", chk.outputs["Fac"], 0.65),
                 mathop(nd, lk, "MULTIPLY", fib.outputs["Fac"], 0.35))
    lk.new(bump(nd, lk, hgt, 1.0, 0.00030, nm.outputs["Normal"]),
           b.inputs["Normal"])
    out = nd["Material Output"]
    for _l in list(out.inputs["Surface"].links):
        lk.remove(_l)
    tr = nd.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (0.72, 0.65, 0.53, 1)
    mixs = nd.new("ShaderNodeMixShader")
    mixs.inputs["Fac"].default_value = 0.13
    lk.new(b.outputs["BSDF"], mixs.inputs[1])
    lk.new(tr.outputs["BSDF"], mixs.inputs[2])
    lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return m

_c16 = bpy.data.objects.get("Curtain14")
if _c16 and len(_c16.data.materials):
    _c16.data.materials[0] = _curtain16_mat()
    # low-frequency fold irregularity on baked cloth: wavelengths >=0.45m,
    # zero at the rod, growing toward the hem -- no crumple frequencies
    _me16 = _c16.data
    for _vtx in _me16.vertices:
        _x, _y, _z = _vtx.co.x, _vtx.co.y, _vtx.co.z
        _env = max(0.0, min(1.0, (2.80 - _z) / 2.2)) ** 0.7
        _s = math.sin(_x*9.0 + _z*1.2 + 0.8*math.sin(_z*2.0))
        _sharp = math.copysign(abs(_s)**0.55, _s)   # flat faces, sharp valleys
        _vtx.co.x = _x + _env * (0.016 * math.sin(_z*2.3 + 1.7)
                                 + 0.009 * math.sin(_z*4.1 + _x*5.0))
        _vtx.co.y = _y + _env * (0.013 * _sharp
                                 + 0.016 * math.sin(_x*7.0 + _z*1.9)
                                 + 0.010 * math.sin(_x*13.0 - _z*3.1 + 2.0)
                                 + 0.012 * math.sin(_x*3.1 + 0.6)
                                   * math.sin(_z*1.4)
                                 + 0.006 * math.sin(_z*6.3 + _x*3.0))
    _me16.update()
    print("V16 curtain irregular folds verts=%d" % len(_me16.vertices))
print("V16 override done")
cam_data.dof.aperture_fstop = 4.0
sc.view_settings.exposure = -0.58



# ---------------- v17 ROOT FIX (still only, from v16c self-reject) ----------------
# v16c tells: upper/shadow blades mauve-grey (B>R measured), blade face
# smooth CG at crop, curtain weave unreadable + smooth tubes, bench end
# rings faint at grazing angle, top smooth, overall archviz read.
# Root diagnosis: mauve = blue-sky HDRI specular (default Specular 0.5 /
# blade coat) + cool HDRI fill dominating shadow faces; diffuse tint has
# almost no blue, so B>R can only come from specular/fill. Fix: specular
# near-off everywhere it was default, coat removed, roughness floor up,
# tint saturation up so warm diffuse dominates; world HDRI warm-filtered
# and weakened, warm interior bounce made real (was 0.62W = nothing),
# sun up for modelling contrast. Blade face: meso-scale colour variation
# (patches/streaks/smudges/scratches/speckle at 4mm-6cm, i.e. 2-20px at
# frame distance) in BASE COLOUR, not sub-pixel bump. Curtain: large
# fabric variation in colour (coarse slub, vertical yarn bands, blotches,
# seam, weave checker in colour), pulled left, f/5.6 + focus pull.
# Bench: yaw 12deg so end face turns to camera (was 76deg grazing),
# warm low fill on the end, wider/stronger rings, larger top grain.
_r17 = random.Random(17017)

# --- light/colour root: warm the fill, kill cool specular wash ---
for _n in list(world.node_tree.nodes):
    if _n.type == "BACKGROUND":
        _lk = world.node_tree.links
        if _n.inputs["Color"].links:
            _src = _n.inputs["Color"].links[0].from_socket
            for _l in list(_n.inputs["Color"].links):
                _lk.remove(_l)
            _warm = mixrgb(world.node_tree.nodes, _lk, 1.0, _src,
                           (1.04, 0.93, 0.78), "MULTIPLY")
            _lk.new(_warm, _n.inputs["Color"])
            _n.inputs["Strength"].default_value = 0.30   # HDRI light
        else:
            _n.inputs["Color"].default_value = (0.78, 0.74, 0.66, 1)
            _n.inputs["Strength"].default_value = 0.72   # camera sky
bounce.data.energy = 13.0
bounce.data.color = (1.0, 0.84, 0.66)
sun.data.color = (1.0, 0.84, 0.64)
# warm low bounce onto bench end / lower blades (floor bounce, camera-left)
_endfill = add_light("EndFill17", "AREA", (-1.75, -2.45, 0.80), 11.0,
                     (1.0, 0.82, 0.62), shape="RECTANGLE",
                     size=1.7, size_y=1.05)
_endfill.rotation_euler = (Vector((0.35, -0.45, 0.42))
                           - Vector(_endfill.location)
                           ).to_track_quat("-Z", "Y").to_euler()
sc.view_settings.look = "AgX - Base Contrast"
sc.view_settings.exposure = -0.56
# composition: slightly lower/left, tighter lens (less empty wall/curtain),
# deeper focus so curtain fabric + bench end survive
cam.location = (-0.44, -3.24, 1.31)
target = Vector((1.02, 0.0, 1.02))
cam.rotation_euler = (target - Vector(cam.location)
                      ).to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 40
cam_data.dof.aperture_fstop = 5.6
print("V17 light/camera root done")

def _bronze17(name, tint, rough_lo, rough_hi, under=False, flat=False):
    m, nd, lk = mat(name); b = bsdf(nd)
    b.inputs["Metallic"].default_value = 0.0
    try:
        b.inputs["Specular IOR Level"].default_value = 0.10
        b.inputs["Coat Weight"].default_value = 0.0
    except KeyError:
        pass
    geo = nd.new("ShaderNodeNewGeometry")
    wp = geo.outputs["Position"]
    pn = noise(nd, lk, wp, 2.3, 4.0, 0.82)        # oxidation/handling patches
    col = mixrgb(nd, lk, 1.0, tint,
                 maprange(nd, lk, pn.outputs["Fac"], 0.14, 0.86, 0.66, 1.34),
                 "MULTIPLY")
    oi = nd.new("ShaderNodeObjectInfo")            # per-blade tone
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, oi.outputs["Random"], 0.0, 1.0, 0.84, 1.16),
                 "MULTIPLY")
    if not flat:
        # lengthwise streaks in colour (bands ~2cm across the chord)
        st = noise(nd, lk, texcoord(nd, lk, (2.5, 55.0, 55.0)), 2.0, 3.0, 0.85)
        col = mixrgb(nd, lk, 1.0, col,
                     maprange(nd, lk, st.outputs["Fac"], 0.15, 0.85,
                              0.80, 1.20), "MULTIPLY")
        st2 = noise(nd, lk, texcoord(nd, lk, (6.0, 180.0, 180.0)),
                    2.0, 2.0, 0.87)
        col = mixrgb(nd, lk, 1.0, col,
                     maprange(nd, lk, st2.outputs["Fac"], 0.18, 0.82,
                              0.91, 1.09), "MULTIPLY")
        # warm handling smudges (never pale grey dust)
        sm = noise(nd, lk, texcoord(nd, lk, (1.4, 5.0, 5.0)), 2.0, 3.0, 0.85)
        col = mixrgb(nd, lk,
                     maprange(nd, lk, sm.outputs["Fac"], 0.55, 0.85,
                              0.0, 0.42),
                     col, (0.085, 0.052, 0.028))
        # sparse lengthwise scratches, warm bright metal showing through
        scn = noise(nd, lk, texcoord(nd, lk, (0.7, 240.0, 240.0)),
                    2.0, 2.0, 0.9)
        col = mixrgb(nd, lk,
                     maprange(nd, lk, scn.outputs["Fac"], 0.78, 0.92,
                              0.0, 0.35),
                     col, (0.12, 0.075, 0.040))
        # dark speckle / pitting at readable scale
        sp = noise(nd, lk, texcoord(nd, lk, (260, 260, 260)), 2.0, 2.0, 0.87)
        col = mixrgb(nd, lk, 1.0, col,
                     maprange(nd, lk, sp.outputs["Fac"], 0.20, 0.80,
                              0.85, 1.06), "MULTIPLY")
        tc = nd.new("ShaderNodeTexCoord")
        sep = nd.new("ShaderNodeSeparateXYZ")
        lk.new(tc.outputs["Object"], sep.inputs["Vector"])
        cf = maprange(nd, lk, sep.outputs["Y"], -0.086, 0.086, 0.0, 1.0)
        if under:
            grad = _ramp3(nd, lk, cf, [(0.0, (1.06, 1.03, 0.99)),
                                       (0.25, (1.0, 1.0, 1.0)),
                                       (0.70, (0.82, 0.81, 0.81)),
                                       (1.0, (0.60, 0.59, 0.60))])
        else:
            grad = _ramp3(nd, lk, cf, [(0.0, (0.72, 0.71, 0.70)),
                                       (0.16, (1.0, 1.0, 1.0)),
                                       (0.62, (1.0, 0.99, 0.97)),
                                       (1.0, (0.78, 0.77, 0.77))])
        col = mixrgb(nd, lk, 1.0, col, grad, "MULTIPLY")
        if not under:
            dy = mathop(nd, lk, "DIVIDE",
                        mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], -0.011),
                        0.0045)
            groove = mathop(nd, lk, "EXPONENT",
                            mathop(nd, lk, "MULTIPLY",
                                   mathop(nd, lk, "MULTIPLY", dy, dy), -1.0))
            col = mixrgb(nd, lk, 1.0, col,
                         mathop(nd, lk, "SUBTRACT", 1.0,
                                mathop(nd, lk, "MULTIPLY", groove, 0.58)),
                         "MULTIPLY")
            dy2 = mathop(nd, lk, "DIVIDE",
                         mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], 0.004),
                         0.006)
            rib = mathop(nd, lk, "EXPONENT",
                         mathop(nd, lk, "MULTIPLY",
                                mathop(nd, lk, "MULTIPLY", dy2, dy2), -1.0))
            col = mixrgb(nd, lk, 1.0, col,
                         mathop(nd, lk, "ADD", 1.0,
                                mathop(nd, lk, "MULTIPLY", rib, 0.13)),
                         "MULTIPLY")
    ao = nd.new("ShaderNodeAmbientOcclusion")
    ao.samples = 6; ao.inputs["Distance"].default_value = 0.020
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, ao.outputs["Color"], 0.0, 1.0,
                          0.66 if under else 0.78, 1.0), "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    r = maprange(nd, lk, pn.outputs["Fac"], 0.16, 0.84, rough_lo, rough_hi)
    ln = noise(nd, lk, texcoord(nd, lk, (4.5, 26.0, 26.0)), 2.0, 3.0, 0.85)
    r = mathop(nd, lk, "MULTIPLY", r,
               maprange(nd, lk, ln.outputs["Fac"], 0.15, 0.85, 0.80, 1.25))
    lk.new(r, b.inputs["Roughness"])
    # orange-peel at a scale that survives the frame + streak relief
    peel = noise(nd, lk, texcoord(nd, lk, (650, 650, 650)), 2.0, 2.0, 0.85)
    lk.new(bump(nd, lk, peel.outputs["Fac"], 0.9, 0.00012),
           b.inputs["Normal"])
    return m

_tops17, _unders17, _lips17 = [], [], []
for _i in range(8):
    _t = _r17.uniform(0.82, 1.18); _w = _r17.uniform(0.92, 1.08)
    # saturated warm bronze: diffuse must dominate the sky specular
    _tint = (0.045*_t*_w, 0.0235*_t, 0.0082*_t/_w)
    _tops17.append(_bronze17("Blade17Top%d" % _i, _tint,
                             _r17.uniform(0.50, 0.58),
                             _r17.uniform(0.70, 0.80)))
    _utint = tuple(c*0.78 for c in _tint)
    _unders17.append(_bronze17("Blade17Under%d" % _i, _utint,
                               _r17.uniform(0.58, 0.66),
                               _r17.uniform(0.76, 0.86), under=True))
    _lips17.append(_bronze17("Blade17Lip%d" % _i,
                             tuple(c*0.80 for c in _utint),
                             0.56, 0.80, under=True))

# same flat-facet profile as v16, more twist/bow/edge life
_PROF17 = [(-0.086, -0.0035), (-0.084, 0.0018), (-0.078, 0.0052),
           (-0.068, 0.0072), (-0.040, 0.0078), (-0.020, 0.0078),
           (-0.014, 0.0032), (-0.008, 0.0030), (-0.002, 0.0086),
           (0.030, 0.0088), (0.058, 0.0068), (0.080, 0.0032),
           (0.086, 0.0006),
           (0.086, -0.0042), (0.050, -0.0068), (0.000, -0.0068),
           (-0.050, -0.0068), (-0.078, -0.0076)]
_SEG17 = [2, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2]
_blades17 = [o for o in bpy.data.objects if o.name.startswith("Blade")]
for _o in _blades17:
    _xs = [c[0] for c in _o.bound_box]
    _width = max(_xs) - min(_xs)
    _twist = math.radians(_r17.uniform(-1.0, 1.0))
    _bow = _r17.uniform(-0.0020, 0.0020)
    _thick = _r17.uniform(0.93, 1.07)
    _ph17 = _r17.uniform(0, 6.28)
    _nx = 28; _np = len(_PROF17)
    _verts, _faces, _mats = [], [], []
    for _ix in range(_nx+1):
        _u = _ix/_nx
        _th = _twist * math.sin(math.pi*_u)
        _ct, _st = math.cos(_th), math.sin(_th)
        _wave = 0.00045 * math.sin(_u*34.0 + _ph17) * math.sin(math.pi*_u)
        for (_py, _pz) in _PROF17:
            _pz *= _thick
            _verts.append((-_width/2 + _width*_u,
                           _py*_ct - _pz*_st,
                           _py*_st + _pz*_ct
                           + _bow*math.sin(math.pi*_u) + _wave))
    for _ix in range(_nx):
        for _i in range(_np):
            _j = (_i+1) % _np
            _a = _ix*_np + _i; _b = _ix*_np + _j
            _faces.append((_a, _b, _b+_np, _a+_np))
            _mats.append(_SEG17[_i])
    _faces.append(tuple(range(_np-1, -1, -1))); _mats.append(2)
    _faces.append(tuple(range(_nx*_np, (_nx+1)*_np))); _mats.append(2)
    _me = bpy.data.meshes.new(_o.name + "17")
    _me.from_pydata(_verts, [], _faces); _me.update()
    _v = _r17.randrange(8)
    _me.materials.append(_tops17[_v])
    _me.materials.append(_unders17[_v])
    _me.materials.append(_lips17[_v])
    for _p, _mi in zip(_me.polygons, _mats):
        _p.material_index = _mi
        _p.use_smooth = True
    for _mod in list(_o.modifiers):
        _o.modifiers.remove(_mod)
    _o.data = _me
    _bv = _o.modifiers.new("bev17", "BEVEL")
    _bv.width = 0.0004; _bv.segments = 2; _bv.limit_method = "ANGLE"
    try:
        bpy.context.view_layer.objects.active = _o
        _o.select_set(True)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(8))
        _o.select_set(False)
    except Exception:
        pass
    _o.rotation_euler.x += math.radians(_r17.gauss(0, 0.45))
    _o.location.z += _r17.uniform(-0.0012, 0.0012)
print("V17 blades saturated bronze=%d" % len(_blades17))

_frame17 = _bronze17("Frame17", (0.027, 0.0175, 0.010), 0.52, 0.72, flat=True)
for _o in bpy.data.objects:
    if _o.name.startswith(("FrameL", "FrameR", "FrameT", "FrameB",
                           "BotRail", "Stile", "Mullion", "TiltBar")) \
            and hasattr(_o.data, "materials") and len(_o.data.materials):
        for _si in range(len(_o.data.materials)):
            _o.data.materials[_si] = _frame17

# --- bench: yaw to camera, wider/stronger rings, larger worn top grain ---
def _endgrain17(name, oy, oz, tint):
    m, nd, lk = mat(name); b = bsdf(nd)
    try:
        b.inputs["Specular IOR Level"].default_value = 0.08
    except KeyError:
        pass
    tc = nd.new("ShaderNodeTexCoord")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["Object"], sep.inputs["Vector"])
    dy = mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], oy)
    dz = mathop(nd, lk, "MULTIPLY",
                mathop(nd, lk, "SUBTRACT", sep.outputs["Z"], oz), 1.35)
    r = mathop(nd, lk, "SQRT",
               mathop(nd, lk, "ADD", mathop(nd, lk, "MULTIPLY", dy, dy),
                      mathop(nd, lk, "MULTIPLY", dz, dz)))
    wn = noise(nd, lk, tc.outputs["Object"], 17.0, 3.0, 0.82)
    ph = mathop(nd, lk, "ADD",
                mathop(nd, lk, "MULTIPLY", r, 520.0),     # ~15mm rings
                mathop(nd, lk, "MULTIPLY", wn.outputs["Fac"], 9.0))
    ring = mathop(nd, lk, "MULTIPLY",
                  mathop(nd, lk, "ADD",
                         mathop(nd, lk, "SINE", ph), 1.0), 0.5)
    ring = mathop(nd, lk, "POWER", ring, 2.6)
    col = ramp2(nd, lk, ring,
                tuple(c*0.22 for c in tint), tuple(c*1.35 for c in tint),
                0.18, 0.82)
    pore = noise(nd, lk, texcoord(nd, lk, (700, 700, 700)), 2.0, 2.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, pore.outputs["Fac"], 0.16, 0.84, 0.58, 1.20),
                 "MULTIPLY")
    chk = noise(nd, lk, texcoord(nd, lk, (6.0, 60.0, 60.0)), 2.4, 2.0, 0.9)
    cf2 = maprange(nd, lk, chk.outputs["Fac"], 0.62, 0.82, 0.0, 0.70)
    cf2 = mathop(nd, lk, "MULTIPLY", cf2,
                 maprange(nd, lk, r, 0.008, 0.038, 0.25, 1.0))
    col = mixrgb(nd, lk, cf2, col, (0.070, 0.044, 0.026))
    lk.new(col, b.inputs["Base Color"])
    lk.new(maprange(nd, lk, pore.outputs["Fac"], 0.0, 1.0, 0.56, 0.86),
           b.inputs["Roughness"])
    lk.new(bump(nd, lk, ring, 0.95, 0.00030), b.inputs["Normal"])
    return m

_slats17 = sorted([o for o in bpy.data.objects
                   if o.name.startswith("BenchSlat")], key=lambda o: o.name)
for _i, _o in enumerate(_slats17):
    _t = _r17.uniform(0.82, 1.14)
    _om = photo_mat("Oak17_%d" % _i, "oak_veneer_01", "XY", 0.50,
                    (0.118*_t, 0.079*_t, 0.047*_t), 1.0, 1.9, rand_tint=0.05)
    for _n in _om.node_tree.nodes:
        if _n.type == "MAPPING":
            _n.inputs["Location"].default_value = (
                _r17.uniform(0, 2), _i*0.47 + _r17.uniform(-0.06, 0.06), 0)
    _nd, _lk = _om.node_tree.nodes, _om.node_tree.links
    _b = bsdf(_nd)
    try:
        _b.inputs["Specular IOR Level"].default_value = 0.10
    except KeyError:
        pass
    _src = _b.inputs["Roughness"].links[0].from_socket
    for _l in list(_b.inputs["Roughness"].links):
        _lk.remove(_l)
    _bw = _nd.new("ShaderNodeRGBToBW")
    _lk.new(_src, _bw.inputs["Color"])
    _lk.new(maprange(_nd, _lk, _bw.outputs["Val"], 0.0, 1.0, 0.54, 0.92),
            _b.inputs["Roughness"])
    _rewire(_om, scratch=0.55, dust=0.05, drift=0.15)
    _sm = photo_mat("Oak17Side_%d" % _i, "oak_veneer_01", "XZ", 0.50,
                    (0.120*_t, 0.089*_t, 0.062*_t), 1.0, 1.5)
    try:
        bsdf(_sm.node_tree.nodes).inputs["Specular IOR Level"].default_value = 0.10
    except KeyError:
        pass
    _em = _endgrain17("End17_%d" % _i, _r17.uniform(-0.020, 0.020),
                      _r17.uniform(-0.008, 0.008),
                      (0.235*_t, 0.172*_t, 0.113*_t))
    if len(_o.data.materials) >= 3:
        _o.data.materials[0] = _om
        _o.data.materials[1] = _em
        _o.data.materials[2] = _sm
    _o.location.y += _r17.uniform(-0.004, 0.004)
    _o.location.z += _r17.uniform(-0.0025, 0.0025)
# yaw whole bench 12deg: left end toward camera, end face turns to lens
_bc = Vector((1.10, -0.42))
_th = math.radians(10.0); _ct, _st = math.cos(_th), math.sin(_th)
for _o in bpy.data.objects:
    if _o.name.startswith(("BenchSlat", "BenchLeg", "BenchSide",
                           "BenchStretcher", "BenchGapShadow")):
        _rel = Vector((_o.location.x, _o.location.y)) - _bc
        _o.location.x = _bc.x + _rel.x*_ct - _rel.y*_st + 0.10
        _o.location.y = _bc.y + _rel.x*_st + _rel.y*_ct + 0.10
        _o.rotation_euler.z += _th
print("V17 bench yawed slats=%d" % len(_slats17))

# --- curtain: large-scale fabric variation in COLOUR + composition ---
def _curtain17_mat():
    m, nd, lk = mat("Curtain17M"); b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.1, 2.4, 1.0)
    lk.new(tc.outputs["UV"], mp.inputs["Vector"])
    vec = mp.outputs["Vector"]
    def _ltex(suffix, srgb):
        t = nd.new("ShaderNodeTexImage")
        _f = "linen_beige_%s_2k.jpg" % suffix
        t.image = _img(_f if os.path.exists(os.path.join(ASSETS, _f))
                       else "linen_beige_%s_1k.jpg" % suffix, srgb)
        t.extension = "REPEAT"
        lk.new(vec, t.inputs["Vector"])
        return t
    col = mixrgb(nd, lk, 1.0, _ltex("diff", True).outputs["Color"],
                 (0.46, 0.40, 0.32), "MULTIPLY")
    geo = nd.new("ShaderNodeNewGeometry")
    # large warm blotches / uneven dye + handling darkening
    bl = noise(nd, lk, geo.outputs["Position"], 0.85, 3.0, 0.8)
    col = mixrgb(nd, lk,
                 maprange(nd, lk, bl.outputs["Fac"], 0.32, 0.78, 0.0, 0.55),
                 col, (0.34, 0.28, 0.21))
    col = mixrgb(nd, lk,
                 maprange(nd, lk, bl.outputs["Fac"], 0.55, 0.20, 0.0, 0.26),
                 col, (0.64, 0.58, 0.47))
    # coarse horizontal slub bands (colour, ~9cm)
    mp2 = nd.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (1.5, 16.0, 1.0)
    lk.new(tc.outputs["UV"], mp2.inputs["Vector"])
    slub = noise(nd, lk, mp2.outputs["Vector"], 2.0, 3.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, slub.outputs["Fac"], 0.14, 0.86,
                          0.58, 1.16), "MULTIPLY")
    # vertical yarn bands (~4cm streaks down the drop)
    mpv = nd.new("ShaderNodeMapping")
    mpv.inputs["Scale"].default_value = (26.0, 1.2, 1.0)
    lk.new(tc.outputs["UV"], mpv.inputs["Vector"])
    yarn = noise(nd, lk, mpv.outputs["Vector"], 2.0, 3.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, yarn.outputs["Fac"], 0.15, 0.85,
                          0.76, 1.13), "MULTIPLY")
    # weave checker in COLOUR at readable scale
    mp3 = nd.new("ShaderNodeMapping")
    mp3.inputs["Scale"].default_value = (20.0, 58.0, 1.0)
    lk.new(tc.outputs["UV"], mp3.inputs["Vector"])
    chk = nd.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 1.0
    lk.new(mp3.outputs["Vector"], chk.inputs["Vector"])
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, chk.outputs["Fac"], 0.0, 1.0, 0.80, 1.10),
                 "MULTIPLY")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["UV"], sep.inputs["Vector"])
    # panel seams: dark stitched joins at u=0.34 / 0.67
    for _su in (0.16, 0.48):
        _du = mathop(nd, lk, "DIVIDE",
                     mathop(nd, lk, "SUBTRACT", sep.outputs["X"], _su),
                     0.006)
        _seam = mathop(nd, lk, "EXPONENT",
                       mathop(nd, lk, "MULTIPLY",
                              mathop(nd, lk, "MULTIPLY", _du, _du), -1.0))
        col = mixrgb(nd, lk, 1.0, col,
                     mathop(nd, lk, "SUBTRACT", 1.0,
                            mathop(nd, lk, "MULTIPLY", _seam, 0.30)),
                     "MULTIPLY")
    ao = nd.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8; ao.inputs["Distance"].default_value = 0.070
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, ao.outputs["Color"], 0.0, 1.0, 0.50, 1.0),
                 "MULTIPLY")
    col = mixrgb(nd, lk, 1.0, col,
                 _ramp3(nd, lk, sep.outputs["Y"],
                        [(0.0, (0.68, 0.66, 0.63)), (0.10, (1.0, 1.0, 1.0)),
                         (0.90, (1.0, 1.0, 1.0)), (1.0, (0.86, 0.85, 0.84))]),
                 "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    rbw = nd.new("ShaderNodeRGBToBW")
    lk.new(_ltex("rough", False).outputs["Color"], rbw.inputs["Color"])
    lk.new(maprange(nd, lk, rbw.outputs["Val"], 0.0, 1.0, 0.82, 0.98),
           b.inputs["Roughness"])
    try:
        b.inputs["Specular IOR Level"].default_value = 0.08
        b.inputs["Sheen Weight"].default_value = 0.25
        b.inputs["Sheen Roughness"].default_value = 0.55
        b.inputs["Sheen Color"].default_value = (0.80, 0.74, 0.63, 1)
    except KeyError:
        pass
    nm = nd.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 2.4
    lk.new(_ltex("nor_gl", False).outputs["Color"], nm.inputs["Color"])
    mp4 = nd.new("ShaderNodeMapping")
    mp4.inputs["Scale"].default_value = (34.0, 98.0, 1.0)
    lk.new(tc.outputs["UV"], mp4.inputs["Vector"])
    chk2 = nd.new("ShaderNodeTexChecker")
    chk2.inputs["Scale"].default_value = 1.0
    lk.new(mp4.outputs["Vector"], chk2.inputs["Vector"])
    fib = noise(nd, lk, mp4.outputs["Vector"], 2.0, 2.0, 0.87)
    hgt = mathop(nd, lk, "ADD",
                 mathop(nd, lk, "MULTIPLY", chk2.outputs["Fac"], 0.65),
                 mathop(nd, lk, "MULTIPLY", fib.outputs["Fac"], 0.35))
    lk.new(bump(nd, lk, hgt, 1.0, 0.00034, nm.outputs["Normal"]),
           b.inputs["Normal"])
    out = nd["Material Output"]
    for _l in list(out.inputs["Surface"].links):
        lk.remove(_l)
    tr = nd.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (0.70, 0.62, 0.49, 1)
    mixs = nd.new("ShaderNodeMixShader")
    mixs.inputs["Fac"].default_value = 0.10
    lk.new(b.outputs["BSDF"], mixs.inputs[1])
    lk.new(tr.outputs["BSDF"], mixs.inputs[2])
    lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return m

_c17 = bpy.data.objects.get("Curtain14")
if _c17 and len(_c17.data.materials):
    _c17.data.materials[0] = _curtain17_mat()
    _c17.location.x -= 0.13
    _c17.location.y -= 0.04
    _me17 = _c17.data
    for _vtx in _me17.vertices:
        _x, _y, _z = _vtx.co.x, _vtx.co.y, _vtx.co.z
        _env = max(0.0, min(1.0, (2.80 - _z) / 2.2)) ** 0.7
        _vtx.co.y = _y + _env * (0.011 * math.sin(_x*5.3 + _z*0.9 + 2.1)
                                 + 0.007 * math.sin(_x*11.0 - _z*2.2))
        _vtx.co.x = _x + _env * 0.008 * math.sin(_z*1.8 + _x*4.0)
    _me17.update()
    print("V17 curtain large-variation verts=%d" % len(_me17.vertices))
print("V17 override done")
# v17b: garden plate desaturate (saturated green blobs = archviz tell)
_gp = bpy.data.materials.get("GardenPlate")
if _gp and _gp.use_nodes:
    _nd, _lk = _gp.node_tree.nodes, _gp.node_tree.links
    for _n in _nd:
        if _n.type == "EMISSION" and _n.inputs["Color"].links:
            _src = _n.inputs["Color"].links[0].from_socket
            for _l in list(_n.inputs["Color"].links):
                _lk.remove(_l)
            _hs = _nd.new("ShaderNodeHueSaturation")
            _hs.inputs["Saturation"].default_value = 0.68
            _hs.inputs["Value"].default_value = 0.94
            _lk.new(_src, _hs.inputs["Color"])
            _lk.new(_hs.outputs["Color"], _n.inputs["Color"])
            _n.inputs["Strength"].default_value = 1.02
print("V17b garden desat done")




# v17c: curtain fold modelling from normal (tube-breaker), sill stone
# darkened (read as grey metal shelf), wall specular off + drift up
_c17m = bpy.data.materials.get("Curtain17M")
if _c17m:
    _nd, _lk = _c17m.node_tree.nodes, _c17m.node_tree.links
    _b = bsdf(_nd)
    _src = _b.inputs["Base Color"].links[0].from_socket
    for _l in list(_b.inputs["Base Color"].links):
        _lk.remove(_l)
    _geo = _nd.new("ShaderNodeNewGeometry")
    _sep = _nd.new("ShaderNodeSeparateXYZ")
    _lk.new(_geo.outputs["Normal"], _sep.inputs["Vector"])
    _ax = mathop(_nd, _lk, "ABSOLUTE", _sep.outputs["X"])
    _fold = maprange(_nd, _lk, _ax, 0.0, 0.75, 1.04, 0.66)
    _col = mixrgb(_nd, _lk, 1.0, _src, _fold, "MULTIPLY")
    _lk.new(_col, _b.inputs["Base Color"])
_sill17 = _bronze17("Sill17", (0.085, 0.070, 0.055), 0.60, 0.82, flat=True)
for _nm in ("Sill", "SillDrip"):
    _o = bpy.data.objects.get(_nm)
    if _o and hasattr(_o.data, "materials") and len(_o.data.materials):
        _o.data.materials[0] = _sill17
for _m in bpy.data.materials:
    if _m.name.startswith(("Plaster", "Wall")) and _m.use_nodes:
        try:
            bsdf(_m.node_tree.nodes).inputs["Specular IOR Level"].default_value = 0.08
        except Exception:
            pass
print("V17c fold/sill/wall done")

# ---------------- motion-v6 per-frame loop ----------------

# ---------------- v18 ROOT FIX (still only, from v17d self-reject) ----------------
# v17d tells: blade face meso variation eaten by denoiser (smooth/uniform
# at crop), curtain smooth tubes (captured linen_beige at repeat 1.1x2.4 =
# source weave sub-pixel, averaged flat; fold valleys soft), bench end
# rings printed/target-like (perfect sine, 0.22-1.35 contrast, centred
# bullseye, pale), walls clean pink-cream, overall archviz/CG-clean.
# Root fixes: (1) blade variation moved to true meso scale (1.3-6cm =
# 4-20px) at 2-3x contrast in BASE COLOUR + roughness + meso bump, and
# render fed cleaner (288 samples, thresh 0.0022 in workflow) so OIDN
# has less to smooth away. (2) curtain: coarser captured rough_linen
# albedo, gamma-stretched so captured yarn/slub contrast survives,
# stronger slub/yarn/weave colour bands, triangle-wave crease geometry
# (straight faces, sharp valley lines) + auto-smooth 40deg + deeper
# fold-normal/AO darkening. (3) bench end: irregular warped rings,
# centre pushed off-face (arcs, no bullseye), contrast 0.55-1.12,
# darker tint near top colour, weak bump. (4) walls: neutralised
# (pink-cream -> grey-beige) + meso blotch/streak/scuff variation.
# (5) archviz: Medium High Contrast, softer sun edge, garden calmer,
# floor/bench-top meso wear, blade scatter up; camera roll/grain/
# vignette/colour-balance in compositor tail.
_r18 = random.Random(18018)

# --- render feed: cleaner input = denoiser preserves meso albedo ---
try:
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.denoising_prefilter = "ACCURATE"
except Exception as _e:
    print("V18 denoise settings skip", _e)
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.52
try:
    sun.data.angle = math.radians(2.2)   # softer real shadow edge
except Exception:
    pass
bounce.data.energy = 11.0                # less flat wash than v17 13W
print("V18 render/light root done")

def _meso18(m, blotch=(0.62, 1.38), bands=(0.78, 1.22),
            segs=(0.85, 1.15), speck=(0.80, 1.12), rough_var=True,
            bump_dist=0.00035):
    """Meso-scale albedo breakup on an existing Principled material.
    Object-space scales sized for a blade (x~0.9m long, y~0.17 chord):
    blotch ~5cm, chord bands ~1.3cm, length segments ~7cm, speckle
    ~4mm. All in base colour so OIDN albedo guide keeps it."""
    nd, lk = m.node_tree.nodes, m.node_tree.links
    b = bsdf(nd)
    if not b.inputs["Base Color"].links:
        return m
    col = b.inputs["Base Color"].links[0].from_socket
    for _l in list(b.inputs["Base Color"].links):
        lk.remove(_l)
    off = (_r18.uniform(0, 9), _r18.uniform(0, 9), _r18.uniform(0, 9))
    bl = noise(nd, lk, texcoord(nd, lk, (2.2, 9.0, 9.0), off), 2.0, 3.0, 0.85)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, bl.outputs["Fac"], 0.14, 0.86,
                          blotch[0], blotch[1]), "MULTIPLY")
    bd = noise(nd, lk, texcoord(nd, lk, (1.2, 38.0, 38.0), off), 2.0, 3.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, bd.outputs["Fac"], 0.15, 0.85,
                          bands[0], bands[1]), "MULTIPLY")
    sg = noise(nd, lk, texcoord(nd, lk, (14.0, 3.0, 3.0), off), 2.0, 3.0, 0.85)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, sg.outputs["Fac"], 0.16, 0.84,
                          segs[0], segs[1]), "MULTIPLY")
    sp = noise(nd, lk, texcoord(nd, lk, (90.0, 90.0, 90.0), off), 2.0, 2.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, sp.outputs["Fac"], 0.18, 0.82,
                          speck[0], speck[1]), "MULTIPLY")
    # warm handling smudge zones (darker, redder) at meso scale
    sm = noise(nd, lk, texcoord(nd, lk, (3.0, 7.0, 7.0), off), 2.0, 3.0, 0.85)
    col = mixrgb(nd, lk,
                 maprange(nd, lk, sm.outputs["Fac"], 0.58, 0.88, 0.0, 0.38),
                 col, (0.055, 0.032, 0.016))
    lk.new(col, b.inputs["Base Color"])
    if rough_var and b.inputs["Roughness"].links:
        rsrc = b.inputs["Roughness"].links[0].from_socket
        for _l in list(b.inputs["Roughness"].links):
            lk.remove(_l)
        r = mathop(nd, lk, "MULTIPLY", rsrc,
                   maprange(nd, lk, bl.outputs["Fac"], 0.15, 0.85, 0.72, 1.32))
        r = mathop(nd, lk, "MINIMUM", r, 0.95)
        lk.new(r, b.inputs["Roughness"])
    if bump_dist > 0:
        nsrc = b.inputs["Normal"].links[0].from_socket \
            if b.inputs["Normal"].links else None
        for _l in list(b.inputs["Normal"].links):
            lk.remove(_l)
        mb = noise(nd, lk, texcoord(nd, lk, (55.0, 55.0, 55.0), off),
                   2.0, 3.0, 0.85)
        lk.new(bump(nd, lk, mb.outputs["Fac"], 0.85, bump_dist, nsrc),
               b.inputs["Normal"])
    return m

_n18 = 0
for _m in bpy.data.materials:
    if _m.name.startswith("Blade17") and _m.use_nodes:
        _meso18(_m); _n18 += 1
    elif _m.name == "Frame17" and _m.use_nodes:
        _meso18(_m, blotch=(0.74, 1.26), bands=(0.86, 1.14),
                segs=(0.90, 1.10), speck=(0.86, 1.08), bump_dist=0.00025)
        _n18 += 1
    elif _m.name.startswith("Oak17") and _m.use_nodes:
        # bench top/side wear at meso scale (object x = slat length)
        _meso18(_m, blotch=(0.80, 1.14), bands=(0.88, 1.10),
                segs=(0.90, 1.08), speck=(0.88, 1.06), bump_dist=0.00020)
        _n18 += 1
print("V18 meso rewired mats=%d" % _n18)
# blade scatter up a touch (lived-in, not showroom-aligned)
for _o in bpy.data.objects:
    if _o.name.startswith("Blade"):
        _o.rotation_euler.x += math.radians(_r18.gauss(0, 0.35))
        _o.location.z += _r18.uniform(-0.0008, 0.0008)

# --- bench end: irregular arcs, low contrast, no printed target ---
def _endgrain18(name, oy, oz, tint):
    m, nd, lk = mat(name); b = bsdf(nd)
    try:
        b.inputs["Specular IOR Level"].default_value = 0.08
    except KeyError:
        pass
    tc = nd.new("ShaderNodeTexCoord")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["Object"], sep.inputs["Vector"])
    dy = mathop(nd, lk, "SUBTRACT", sep.outputs["Y"], oy)
    dz = mathop(nd, lk, "MULTIPLY",
                mathop(nd, lk, "SUBTRACT", sep.outputs["Z"], oz), 1.5)
    r = mathop(nd, lk, "SQRT",
               mathop(nd, lk, "ADD", mathop(nd, lk, "MULTIPLY", dy, dy),
                      mathop(nd, lk, "MULTIPLY", dz, dz)))
    # heavy phase warp + ring-width drift: no two rings alike
    wn = noise(nd, lk, tc.outputs["Object"], 9.0, 4.0, 0.85)
    wn2 = noise(nd, lk, tc.outputs["Object"], 26.0, 3.0, 0.85)
    wdrift = maprange(nd, lk, wn2.outputs["Fac"], 0.15, 0.85, 0.72, 1.38)
    ph = mathop(nd, lk, "ADD",
                mathop(nd, lk, "MULTIPLY",
                       mathop(nd, lk, "MULTIPLY", r, 400.0), wdrift),
                mathop(nd, lk, "MULTIPLY", wn.outputs["Fac"], 26.0))
    ring = mathop(nd, lk, "MULTIPLY",
                  mathop(nd, lk, "ADD", mathop(nd, lk, "SINE", ph), 1.0), 0.5)
    ring = mathop(nd, lk, "POWER", ring, 1.7)
    col = ramp2(nd, lk, ring,
                tuple(c*0.55 for c in tint), tuple(c*1.12 for c in tint),
                0.15, 0.85)
    # long-grain streaks crossing the rings (sawn, not printed)
    st = noise(nd, lk, texcoord(nd, lk, (4.0, 90.0, 90.0)), 2.0, 3.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, st.outputs["Fac"], 0.15, 0.85, 0.78, 1.14),
                 "MULTIPLY")
    pore = noise(nd, lk, texcoord(nd, lk, (420, 420, 420)), 2.0, 2.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, pore.outputs["Fac"], 0.16, 0.84, 0.72, 1.12),
                 "MULTIPLY")
    chk = noise(nd, lk, texcoord(nd, lk, (6.0, 60.0, 60.0)), 2.4, 2.0, 0.9)
    cf2 = maprange(nd, lk, chk.outputs["Fac"], 0.68, 0.88, 0.0, 0.45)
    col = mixrgb(nd, lk, cf2, col, (0.050, 0.034, 0.021))
    lk.new(col, b.inputs["Base Color"])
    lk.new(maprange(nd, lk, pore.outputs["Fac"], 0.0, 1.0, 0.62, 0.90),
           b.inputs["Roughness"])
    lk.new(bump(nd, lk, ring, 0.7, 0.00012), b.inputs["Normal"])
    return m

_slats18 = sorted([o for o in bpy.data.objects
                   if o.name.startswith("BenchSlat")], key=lambda o: o.name)
for _i, _o in enumerate(_slats18):
    _t = _r18.uniform(0.85, 1.10)
    # centre pushed toward/outside a corner: arcs across the face
    _em = _endgrain18("End18_%d" % _i,
                      _r18.choice([-1, 1]) * _r18.uniform(0.030, 0.055),
                      _r18.choice([-1, 1]) * _r18.uniform(0.012, 0.026),
                      (0.165*_t, 0.118*_t, 0.078*_t))
    if len(_o.data.materials) >= 2:
        _o.data.materials[1] = _em
print("V18 bench end arcs slats=%d" % len(_slats18))

# --- walls: neutralise pink-cream + meso lived-in variation ---
def _wall18(m):
    nd, lk = m.node_tree.nodes, m.node_tree.links
    b = bsdf(nd)
    if not b.inputs["Base Color"].links:
        return
    col = b.inputs["Base Color"].links[0].from_socket
    for _l in list(b.inputs["Base Color"].links):
        lk.remove(_l)
    col = mixrgb(nd, lk, 1.0, col, (0.88, 0.92, 0.98), "MULTIPLY")
    geo = nd.new("ShaderNodeNewGeometry")
    wp = geo.outputs["Position"]
    bl = noise(nd, lk, wp, 1.6, 4.0, 0.85)          # meso blotch ~30cm
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, bl.outputs["Fac"], 0.16, 0.84, 0.80, 1.09),
                 "MULTIPLY")
    mp = nd.new("ShaderNodeMapping")                # vertical streaks
    mp.inputs["Scale"].default_value = (16.0, 16.0, 1.1)
    lk.new(wp, mp.inputs["Vector"])
    st = noise(nd, lk, mp.outputs["Vector"], 1.7, 3.0, 0.85)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, st.outputs["Fac"], 0.18, 0.82, 0.90, 1.05),
                 "MULTIPLY")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(wp, sep.inputs["Vector"])
    low = maprange(nd, lk, sep.outputs["Z"], 0.0, 0.55, 1.0, 0.0)
    low = mathop(nd, lk, "POWER", low, 1.5)
    scn = noise(nd, lk, wp, 7.0, 4.0, 0.85)         # scuffs near floor
    sf = mathop(nd, lk, "MULTIPLY", low,
                maprange(nd, lk, scn.outputs["Fac"], 0.40, 0.75, 0.0, 0.42))
    col = mixrgb(nd, lk, sf, col, (0.30, 0.29, 0.27))
    lk.new(col, b.inputs["Base Color"])
    if b.inputs["Normal"].links:
        nsrc = b.inputs["Normal"].links[0].from_socket
        for _l in list(b.inputs["Normal"].links):
            lk.remove(_l)
        tr = noise(nd, lk, wp, 3.4, 4.0, 0.82)      # trowel undulation
        lk.new(bump(nd, lk, tr.outputs["Fac"], 0.9, 0.0035, nsrc),
               b.inputs["Normal"])

_nw18 = 0
for _m in bpy.data.materials:
    if _m.use_nodes and _m.name.startswith(("Wall13", "Skirt", "Plaster")):
        _wall18(_m); _nw18 += 1
print("V18 walls neutralised=%d" % _nw18)
# floor meso wear (archviz floor was too even)
_f18 = bpy.data.materials.get("FloorPhoto")
if _f18 and _f18.use_nodes:
    _nd, _lk = _f18.node_tree.nodes, _f18.node_tree.links
    _b = bsdf(_nd)
    if _b.inputs["Base Color"].links:
        _col = _b.inputs["Base Color"].links[0].from_socket
        for _l in list(_b.inputs["Base Color"].links):
            _lk.remove(_l)
        _geo = _nd.new("ShaderNodeNewGeometry")
        _bl = noise(_nd, _lk, _geo.outputs["Position"], 1.3, 4.0, 0.85)
        _col = mixrgb(_nd, _lk, 1.0, _col,
                      maprange(_nd, _lk, _bl.outputs["Fac"], 0.16, 0.84,
                               0.78, 1.10), "MULTIPLY")
        _lk.new(_col, _b.inputs["Base Color"])
# garden plate calmer still
_gp18 = bpy.data.materials.get("GardenPlate")
if _gp18 and _gp18.use_nodes:
    for _n in _gp18.node_tree.nodes:
        if _n.type == "HUE_SAT":
            _n.inputs["Saturation"].default_value = 0.55
            _n.inputs["Value"].default_value = 0.90

# --- curtain: captured rough_linen albedo, gamma-stretched, sharp folds ---
def _curtain18_mat():
    m, nd, lk = mat("Curtain18M"); b = bsdf(nd)
    tc = nd.new("ShaderNodeTexCoord")
    mp = nd.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.85, 2.3, 1.0)
    lk.new(tc.outputs["UV"], mp.inputs["Vector"])
    vec = mp.outputs["Vector"]
    def _ltex(suffix, srgb):
        t = nd.new("ShaderNodeTexImage")
        _f = "rough_linen_%s_2k.jpg" % suffix
        t.image = _img(_f if os.path.exists(os.path.join(ASSETS, _f))
                       else "rough_linen_%s_1k.jpg" % suffix, srgb)
        t.extension = "REPEAT"
        lk.new(vec, t.inputs["Vector"])
        return t
    # gamma-stretch captured albedo: yarn shadows in the photo survive
    gam = nd.new("ShaderNodeGamma")
    gam.inputs["Gamma"].default_value = 1.65
    lk.new(_ltex("diff", True).outputs["Color"], gam.inputs["Color"])
    col = mixrgb(nd, lk, 1.0, gam.outputs["Color"],
                 (0.62, 0.55, 0.44), "MULTIPLY")
    geo = nd.new("ShaderNodeNewGeometry")
    bl = noise(nd, lk, geo.outputs["Position"], 0.85, 3.0, 0.8)
    col = mixrgb(nd, lk,
                 maprange(nd, lk, bl.outputs["Fac"], 0.32, 0.78, 0.0, 0.55),
                 col, (0.30, 0.25, 0.19))
    col = mixrgb(nd, lk,
                 maprange(nd, lk, bl.outputs["Fac"], 0.55, 0.20, 0.0, 0.26),
                 col, (0.60, 0.54, 0.44))
    mp2 = nd.new("ShaderNodeMapping")               # coarse slub bands
    mp2.inputs["Scale"].default_value = (2.0, 26.0, 1.0)
    lk.new(tc.outputs["UV"], mp2.inputs["Vector"])
    slub = noise(nd, lk, mp2.outputs["Vector"], 2.0, 3.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, slub.outputs["Fac"], 0.14, 0.86,
                          0.62, 1.18), "MULTIPLY")
    mpv = nd.new("ShaderNodeMapping")               # vertical yarn bands
    mpv.inputs["Scale"].default_value = (34.0, 1.4, 1.0)
    lk.new(tc.outputs["UV"], mpv.inputs["Vector"])
    yarn = noise(nd, lk, mpv.outputs["Vector"], 2.0, 3.0, 0.87)
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, yarn.outputs["Fac"], 0.15, 0.85,
                          0.72, 1.14), "MULTIPLY")
    mp3 = nd.new("ShaderNodeMapping")               # weave checker colour
    mp3.inputs["Scale"].default_value = (26.0, 72.0, 1.0)
    lk.new(tc.outputs["UV"], mp3.inputs["Vector"])
    chk = nd.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 1.0
    lk.new(mp3.outputs["Vector"], chk.inputs["Vector"])
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, chk.outputs["Fac"], 0.0, 1.0, 0.78, 1.10),
                 "MULTIPLY")
    sep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(tc.outputs["UV"], sep.inputs["Vector"])
    for _su in (0.16, 0.48):                        # panel seams
        _du = mathop(nd, lk, "DIVIDE",
                     mathop(nd, lk, "SUBTRACT", sep.outputs["X"], _su),
                     0.006)
        _seam = mathop(nd, lk, "EXPONENT",
                       mathop(nd, lk, "MULTIPLY",
                              mathop(nd, lk, "MULTIPLY", _du, _du), -1.0))
        col = mixrgb(nd, lk, 1.0, col,
                     mathop(nd, lk, "SUBTRACT", 1.0,
                            mathop(nd, lk, "MULTIPLY", _seam, 0.38)),
                     "MULTIPLY")
    ao = nd.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8; ao.inputs["Distance"].default_value = 0.090
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, ao.outputs["Color"], 0.0, 1.0, 0.42, 1.0),
                 "MULTIPLY")
    # fold modelling from normal: deep valleys, lit ridges
    nsep = nd.new("ShaderNodeSeparateXYZ")
    lk.new(geo.outputs["Normal"], nsep.inputs["Vector"])
    ax = mathop(nd, lk, "ABSOLUTE", nsep.outputs["X"])
    col = mixrgb(nd, lk, 1.0, col,
                 maprange(nd, lk, ax, 0.0, 0.75, 1.07, 0.50), "MULTIPLY")
    col = mixrgb(nd, lk, 1.0, col,
                 _ramp3(nd, lk, sep.outputs["Y"],
                        [(0.0, (0.62, 0.60, 0.57)), (0.10, (1.0, 1.0, 1.0)),
                         (0.90, (1.0, 1.0, 1.0)), (1.0, (0.84, 0.83, 0.82))]),
                 "MULTIPLY")
    lk.new(col, b.inputs["Base Color"])
    rbw = nd.new("ShaderNodeRGBToBW")
    lk.new(_ltex("rough", False).outputs["Color"], rbw.inputs["Color"])
    lk.new(maprange(nd, lk, rbw.outputs["Val"], 0.0, 1.0, 0.82, 0.98),
           b.inputs["Roughness"])
    try:
        b.inputs["Specular IOR Level"].default_value = 0.08
        b.inputs["Sheen Weight"].default_value = 0.35
        b.inputs["Sheen Roughness"].default_value = 0.50
        b.inputs["Sheen Color"].default_value = (0.80, 0.74, 0.63, 1)
    except KeyError:
        pass
    nm = nd.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 3.2
    lk.new(_ltex("nor_gl", False).outputs["Color"], nm.inputs["Color"])
    mp4 = nd.new("ShaderNodeMapping")
    mp4.inputs["Scale"].default_value = (40.0, 110.0, 1.0)
    lk.new(tc.outputs["UV"], mp4.inputs["Vector"])
    chk2 = nd.new("ShaderNodeTexChecker")
    chk2.inputs["Scale"].default_value = 1.0
    lk.new(mp4.outputs["Vector"], chk2.inputs["Vector"])
    fib = noise(nd, lk, mp4.outputs["Vector"], 2.0, 2.0, 0.87)
    hgt = mathop(nd, lk, "ADD",
                 mathop(nd, lk, "MULTIPLY", chk2.outputs["Fac"], 0.65),
                 mathop(nd, lk, "MULTIPLY", fib.outputs["Fac"], 0.35))
    lk.new(bump(nd, lk, hgt, 1.0, 0.00045, nm.outputs["Normal"]),
           b.inputs["Normal"])
    out = nd["Material Output"]
    for _l in list(out.inputs["Surface"].links):
        lk.remove(_l)
    tr = nd.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (0.68, 0.60, 0.47, 1)
    mixs = nd.new("ShaderNodeMixShader")
    mixs.inputs["Fac"].default_value = 0.08
    lk.new(b.outputs["BSDF"], mixs.inputs[1])
    lk.new(tr.outputs["BSDF"], mixs.inputs[2])
    lk.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return m

_c18 = bpy.data.objects.get("Curtain14")
if _c18 and len(_c18.data.materials):
    _c18.data.materials[0] = _curtain18_mat()
    _me18 = _c18.data
    for _vtx in _me18.vertices:
        _x, _y, _z = _vtx.co.x, _vtx.co.y, _vtx.co.z
        _env = max(0.0, min(1.0, (2.80 - _z) / 2.2)) ** 0.7
        # triangle-wave creases: straight fold faces, sharp valley lines,
        # phase warped so creases wander instead of running ruler-straight
        _ph = _x*95.0 + 3.0*math.sin(_z*1.7 + _x*5.0) + 1.5*_z
        _tri = math.asin(max(-1.0, min(1.0, math.sin(_ph)))) / (math.pi/2)
        _ph2 = _x*47.0 + 2.0*math.sin(_z*2.3 - _x*4.0) - 1.0*_z
        _tri2 = math.asin(max(-1.0, min(1.0, math.sin(_ph2)))) / (math.pi/2)
        _vtx.co.y = _y + _env * (0.0085*_tri + 0.0060*_tri2)
        _vtx.co.x = _x + _env * 0.004 * math.sin(_z*2.1 + _x*6.0)
    _me18.update()
    try:
        bpy.context.view_layer.objects.active = _c18
        _c18.select_set(True)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
        _c18.select_set(False)
        print("V18 curtain crease+autosmooth verts=%d" % len(_me18.vertices))
    except Exception as _e:
        print("V18 curtain autosmooth skip", _e)
print("V18 override done")

_blades = []   # (obj, base_rot_x, lag_frames)
_blade_rng = random.Random(6006)
for ob in bpy.data.objects:
    if ob.name.startswith("Blade"):
        _blades.append((ob, ob.rotation_euler.x, _blade_rng.uniform(0.0, 1.4)))
_linkage = []
for ob in bpy.data.objects:
    if ob.name.startswith(("TiltBar", "LinkArm", "LinkPin")):
        _linkage.append((ob, tuple(ob.location)))
_lever = []
for ob in bpy.data.objects:
    if ob.name in ("LeverArm", "LeverGrip"):
        _lever.append((ob, tuple(ob.location), tuple(ob.rotation_euler)))
assert len(_blades) > 0 and len(_linkage) > 0 and len(_lever) == 2
_cam_base = Vector(cam.location)
_sun_dir_base = Vector((-0.98, -0.72, -0.66)).normalized()  # v14 lateral sun
_bounce_base_loc = Vector(bounce.location)
_bounce_base_rot = tuple(bounce.rotation_euler)
_lever_pivot = Vector((LX, -0.016, LZ))
print("MOTION v7 objects: blades=%d linkage=%d lever=%d" % (len(_blades), len(_linkage), len(_lever)))

def _ease_cubic(t):
    return 4*t*t*t if t < 0.5 else 1 - ((-2*t + 2) ** 3) / 2

def _ease_sine(t):
    return -(math.cos(math.pi * t) - 1) / 2

def phase(f, ease):
    """Symmetric envelope: 0 at f<=0, 1 on f60..119, 0 on f>=180.
    phase(240) == phase(0) == 0 exactly (seamless closure)."""
    if f <= 0:
        return 0.0
    if f < 60:
        return ease(f / 60.0)
    if f <= 119:
        return 1.0
    if f < 180:
        return 1.0 - ease((f - 120) / 60.0)
    return 0.0

def apply_frame(f):
    p = phase(f, _ease_cubic)          # blade/light envelope
    pc = phase(f, _ease_sine)          # camera envelope
    # blades 18deg -> 44deg (base still angle 45deg, random tilt kept)
    for ob, base_rx, lag in _blades:
        a_deg = 14.0 + 30.0 * phase(f - lag, _ease_cubic)
        ob.rotation_euler.x = base_rx + math.radians(a_deg - BLADE_DEG)
    a = math.radians(14.0 + 30.0 * p)
    dy = -(CHORD / 2.0) * (math.cos(a) - math.cos(ang))
    dz = -(CHORD / 2.0) * (math.sin(a) - math.sin(ang))
    for ob, base_loc in _linkage:
        ob.location = (base_loc[0], base_loc[1] + dy, base_loc[2] + dz)
    # control lever swings with the linkage about its boss (X axis)
    lev = math.radians((14.0 + 30.0 * p - BLADE_DEG) * 0.35)
    cl, sl = math.cos(lev), math.sin(lev)
    for ob, base_loc, base_rot in _lever:
        rel = Vector(base_loc) - _lever_pivot
        ob.location = _lever_pivot + Vector((rel.x, rel.y * cl - rel.z * sl,
                                             rel.y * sl + rel.z * cl))
        ob.rotation_euler = (base_rot[0] + lev, base_rot[1], base_rot[2])
    # camera: 3.0deg yaw arc around target + 0.07m push-in, EaseInOutSine
    yaw = math.radians(3.0) * pc
    off = _cam_base - target
    cy, sy = math.cos(yaw), math.sin(yaw)
    off = Vector((off.x * cy - off.y * sy, off.x * sy + off.y * cy, off.z))
    pos = target + off
    view = (target - pos).normalized()
    pos = pos + view * (0.07 * pc)
    cam.location = pos
    cam.rotation_euler = (target - pos).normalized().to_track_quat("-Z", "Y").to_euler()
    from mathutils import Quaternion as _Q18
    cam.rotation_euler = (cam.rotation_euler.to_quaternion()
                          @ _Q18((0, 0, 1), math.radians(0.4))).to_euler()  # v18 hand-held roll
    cam_data.dof.focus_distance = (target - pos).length * 0.93  # v17 focus pull
    # warm sun azimuth travel 5.0deg about Z + energy breathe
    az = math.radians(5.0) * p
    ca, sa = math.cos(az), math.sin(az)
    d = _sun_dir_base
    sun_dir = Vector((d.x * ca - d.y * sa, d.x * sa + d.y * ca, d.z)).normalized()
    sun.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 7.2 * (1.0 + 0.05 * p)
    # warm bounce fill swings 5deg and drifts, portal breathes with openness
    bounce.location = _bounce_base_loc + Vector((0.22 * p, 0.0, -0.08 * p))
    bounce.rotation_euler = (_bounce_base_rot[0], _bounce_base_rot[1],
                             _bounce_base_rot[2] + math.radians(5.0) * p)
    portal.data.energy = 0.0 * (1.08 - 0.16 * p)
    return p

# v7: portal plane outside window + glass + haze occluded sun; remove all
portal.hide_render = True
for _nm in ("Glass","RoomHaze"):
    if _nm in bpy.data.objects: bpy.data.objects[_nm].hide_render = True

# v11 photo finish: subtle grain + vignette + CA
try:
    sc.use_nodes=True
    _nt=sc.node_tree; _nt.nodes.clear()
    _rl=_nt.nodes.new("CompositorNodeRLayers")
    _ld=_nt.nodes.new("CompositorNodeLensdist")
    _ld.inputs["Distortion"].default_value=-0.014
    _ld.inputs["Dispersion"].default_value=0.025
    _nt.links.new(_rl.outputs["Image"],_ld.inputs["Image"])
    _mix=_nt.nodes.new("CompositorNodeMixRGB"); _mix.blend_type="OVERLAY"
    _mix.inputs["Fac"].default_value=0.22
    _noise=_nt.nodes.new("CompositorNodeTexNoise")
    _noise.noise_depth=1
    _nt.links.new(_ld.outputs["Image"],_mix.inputs[1])
    _nt.links.new(_noise.outputs["Value"],_mix.inputs[2])
    # v18: vignette + split-tone colour balance (cool shadows, warm highs)
    _em=_nt.nodes.new("CompositorNodeEllipseMask")
    _em.width=0.98; _em.height=0.82
    _bl=_nt.nodes.new("CompositorNodeBlur"); _bl.size_x=180; _bl.size_y=180
    _nt.links.new(_em.outputs["Mask"],_bl.inputs["Image"])
    _vr=_nt.nodes.new("CompositorNodeValToRGB")
    _vr.color_ramp.elements[0].position=0.0
    _vr.color_ramp.elements[0].color=(0.70,0.70,0.70,1)
    _vr.color_ramp.elements[1].position=1.0
    _vr.color_ramp.elements[1].color=(1.0,1.0,1.0,1)
    _nt.links.new(_bl.outputs["Image"],_vr.inputs["Fac"])
    _vm=_nt.nodes.new("CompositorNodeMixRGB"); _vm.blend_type="MULTIPLY"
    _vm.inputs["Fac"].default_value=1.0
    _nt.links.new(_mix.outputs["Image"],_vm.inputs[1])
    _nt.links.new(_vr.outputs["Image"],_vm.inputs[2])
    _cb=_nt.nodes.new("CompositorNodeColorBalance")
    _cb.correction_method="LIFT_GAMMA_GAIN"
    _cb.lift=(0.99,1.0,1.03); _cb.gamma=(1.0,1.0,0.99); _cb.gain=(1.02,1.0,0.97)
    _nt.links.new(_vm.outputs["Image"],_cb.inputs["Image"])
    _out=_nt.nodes.new("CompositorNodeComposite")
    _nt.links.new(_cb.outputs["Image"],_out.inputs["Image"])
    print("V18 compositor ok")
except Exception as _e:
    print("V11 compositor skip",_e)

FRAME_START = int(os.environ.get("FRAME_START", "0"))
FRAME_END = int(os.environ.get("FRAME_END", "239"))
OUTDIR = os.environ.get("OUTDIR", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "out"))
os.makedirs(OUTDIR, exist_ok=True)
sc.render.fps = 24
sc.render.use_persistent_data = True
for f in range(FRAME_START, FRAME_END + 1):
    s = apply_frame(f)
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUTDIR, "f_%04d.png" % f)
    bpy.ops.render.render(write_still=True)
    print("DONE frame %d p=%.5f -> %s" % (f, s, sc.render.filepath), flush=True)
print("RENDERED frames %d..%d -> %s" % (FRAME_START, FRAME_END, OUTDIR))
