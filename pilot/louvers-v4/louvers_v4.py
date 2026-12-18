#!/usr/bin/env python3
"""Architectural aluminium louvers v4 - photoreal still preview only.
Interior hero: floor-to-ceiling glazing, external anodised-bronze aerofoil
louver blades in side channels with pivot caps, real sun through blade gaps
striping polished-concrete floor. Copy space = plaster wall left.
Env: RES_X, RES_Y, SAMPLES, OUT, BLADE_DEG
"""
import bpy, os, math
from mathutils import Vector

RES_X = int(os.environ.get("RES_X", "1280"))
RES_Y = int(os.environ.get("RES_Y", "720"))
SAMPLES = int(os.environ.get("SAMPLES", "96"))
OUT = os.environ.get("OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "still_louvers_v4_preview.png"))
BLADE_DEG = float(os.environ.get("BLADE_DEG", "18"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.01
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 7
sc.cycles.diffuse_bounces = 3
sc.cycles.sample_clamp_indirect = 4.0
sc.cycles.glossy_bounces = 3
sc.cycles.transmission_bounces = 2
sc.cycles.transparent_max_bounces = 8
sc.render.resolution_x = RES_X
sc.render.resolution_y = RES_Y
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.18
sc.render.dither_intensity = 1.0
sc.unit_settings.system = "METRIC"

# ---------- material helpers ----------
def mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links

def principled(nodes):
    return nodes["Principled BSDF"]

def noise_mix(m, nodes, links, bsdf, c1, c2, scale_big, scale_fine,
              rough_lo, rough_hi, bump_scale=450, bump_str=0.25, bump_dist=0.0012,
              metallic=0.0, stretch=None, ao_dist=0.0, mid_scale=7.0,
              mid_str=0.35, mid_dist=0.004):
    tc = nodes.new("ShaderNodeTexCoord")
    mp = nodes.new("ShaderNodeMapping")
    if stretch:
        mp.inputs["Scale"].default_value = stretch
    links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n1 = nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = scale_big
    n1.inputs["Detail"].default_value = 5.0
    n1.inputs["Roughness"].default_value = 0.75
    links.new(mp.outputs["Vector"], n1.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (*c2, 1)
    links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    if ao_dist > 0:
        ao = nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = ao_dist
        bc = nodes.new("ShaderNodeBrightContrast")
        bc.inputs["Bright"].default_value = 0.38
        bc.inputs["Contrast"].default_value = -0.25
        links.new(ao.outputs["Color"], bc.inputs["Color"])
        mul = nodes.new("ShaderNodeMixRGB")
        mul.blend_type = "MULTIPLY"; mul.inputs["Fac"].default_value = 1.0
        links.new(ramp.outputs["Color"], mul.inputs["Color1"])
        links.new(bc.outputs["Color"], mul.inputs["Color2"])
        links.new(mul.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    # roughness variation from same noise
    rr = nodes.new("ShaderNodeMapRange")
    rr.inputs["From Min"].default_value = 0.25
    rr.inputs["From Max"].default_value = 0.75
    rr.inputs["To Min"].default_value = rough_lo
    rr.inputs["To Max"].default_value = rough_hi
    links.new(n1.outputs["Fac"], rr.inputs["Value"])
    links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
    # fine grain bump
    n2 = nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = bump_scale
    n2.inputs["Detail"].default_value = 2.0
    links.new(mp.outputs["Vector"], n2.inputs["Vector"])
    bmp = nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump_str
    bmp.inputs["Distance"].default_value = bump_dist
    links.new(n2.outputs["Fac"], bmp.inputs["Height"])
    # mid-scale undulation (trowel / cast variation) chained over fine grain
    n3 = nodes.new("ShaderNodeTexNoise")
    n3.inputs["Scale"].default_value = mid_scale
    n3.inputs["Detail"].default_value = 4.0
    n3.inputs["Roughness"].default_value = 0.7
    links.new(mp.outputs["Vector"], n3.inputs["Vector"])
    bmp2 = nodes.new("ShaderNodeBump")
    bmp2.inputs["Strength"].default_value = mid_str
    bmp2.inputs["Distance"].default_value = mid_dist
    links.new(n3.outputs["Fac"], bmp2.inputs["Height"])
    links.new(bmp.outputs["Normal"], bmp2.inputs["Normal"])
    links.new(bmp2.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = metallic
    return bsdf

# plaster warm white
m, nd, lk = mat("Plaster")
noise_mix(m, nd, lk, principled(nd), (0.54, 0.49, 0.43), (0.82, 0.78, 0.72),
          1.6, 450, 0.84, 0.90, bump_scale=1100, bump_str=0.70, bump_dist=0.0002,  # v3 micro bump/rough +-0.03
          ao_dist=0.35, mid_scale=6.0, mid_str=0.5, mid_dist=0.005)
PLASTER = m

# ceiling slightly brighter
m, nd, lk = mat("Ceiling")
noise_mix(m, nd, lk, principled(nd), (0.72, 0.71, 0.68), (0.85, 0.84, 0.81),
          1.2, 450, 0.85, 0.94, bump_scale=480, bump_str=0.25, bump_dist=0.0007)
CEIL = m

# polished concrete floor
m, nd, lk = mat("ConcreteFloor")
b = noise_mix(m, nd, lk, principled(nd), (0.24, 0.215, 0.19), (0.58, 0.54, 0.48),
              2.2, 300, 0.30, 0.50, bump_scale=1200, bump_str=0.70, bump_dist=0.0002,  # v4 multi-scale floor
              ao_dist=0.30, mid_scale=14.0, mid_str=0.55, mid_dist=0.003)
b.inputs["Specular IOR Level"].default_value = 0.55  # v4 less uniform sun-patch sheen
FLOOR = m

# exterior paving pale stone
m, nd, lk = mat("Paving")
noise_mix(m, nd, lk, principled(nd), (0.28, 0.265, 0.24), (0.52, 0.495, 0.45),
          3.0, 350, 0.68, 0.90, bump_scale=420, bump_str=0.7, bump_dist=0.0018,
          mid_scale=8.0, mid_str=0.5, mid_dist=0.004)
PAVING = m

# anodised bronze aluminium (blades): matte, brushed along X (length),
# roughness 0.38-0.52 from directional streaks + per-blade offset, anisotropic
m, nd, lk = mat("AluBronze")
b = principled(nd)
b.inputs["Metallic"].default_value = 1.0
try:
    b.inputs["Anisotropic"].default_value = 0.65  # v4 brushed anisotropy
except KeyError:
    pass
tc = nd.new("ShaderNodeTexCoord")
mp = nd.new("ShaderNodeMapping")
mp.inputs["Scale"].default_value = (0.6, 380.0, 380.0)  # v4 finer brushed streaks along X
lk.new(tc.outputs["Object"], mp.inputs["Vector"])
bn = nd.new("ShaderNodeTexNoise")
bn.inputs["Scale"].default_value = 3.0
bn.inputs["Detail"].default_value = 3.0
bn.inputs["Roughness"].default_value = 0.8
lk.new(mp.outputs["Vector"], bn.inputs["Vector"])
rr = nd.new("ShaderNodeMapRange")
rr.inputs["From Min"].default_value = 0.22
rr.inputs["From Max"].default_value = 0.78
rr.inputs["To Min"].default_value = 0.38  # v4 wider brushed roughness 0.38-0.58
rr.inputs["To Max"].default_value = 0.58
lk.new(bn.outputs["Fac"], rr.inputs["Value"])
oi = nd.new("ShaderNodeObjectInfo")
om = nd.new("ShaderNodeMapRange")
om.inputs["To Min"].default_value = 0.88  # v4 stronger per-blade variation
om.inputs["To Max"].default_value = 1.14
lk.new(oi.outputs["Random"], om.inputs["Value"])
rmul = nd.new("ShaderNodeMath"); rmul.operation = "MULTIPLY"
lk.new(rr.outputs["Result"], rmul.inputs[0])
lk.new(om.outputs["Result"], rmul.inputs[1])
# v4: length-wise roughness modulation from cn (defined below via forward ref fix:
# cn node is created after this block in v3 order, so create its noise here instead)
mp3 = nd.new("ShaderNodeMapping"); mp3.inputs["Scale"].default_value = (1.4, 3.0, 3.0)
lk.new(tc.outputs["Object"], mp3.inputs["Vector"])
ln = nd.new("ShaderNodeTexNoise"); ln.inputs["Scale"].default_value = 2.0
ln.inputs["Detail"].default_value = 4.0; ln.inputs["Roughness"].default_value = 0.75
lk.new(mp3.outputs["Vector"], ln.inputs["Vector"])
lmod = nd.new("ShaderNodeMath"); lmod.operation = "MULTIPLY_ADD"
lmod.inputs[1].default_value = 0.50; lmod.inputs[2].default_value = 0.75  # test1 band still uniform
lk.new(ln.outputs["Fac"], lmod.inputs[0])
rmul2 = nd.new("ShaderNodeMath"); rmul2.operation = "MULTIPLY"
lk.new(rmul.outputs[0], rmul2.inputs[0]); lk.new(lmod.outputs[0], rmul2.inputs[1])
lk.new(rmul2.outputs[0], b.inputs["Roughness"])
# subtle bronze tone variation (large scale, along length)
mp2 = nd.new("ShaderNodeMapping")
mp2.inputs["Scale"].default_value = (0.8, 6.0, 6.0)
lk.new(tc.outputs["Object"], mp2.inputs["Vector"])
cn = nd.new("ShaderNodeTexNoise")
cn.inputs["Scale"].default_value = 2.5
cn.inputs["Detail"].default_value = 3.0
lk.new(mp2.outputs["Vector"], cn.inputs["Vector"])
cramp = nd.new("ShaderNodeValToRGB")
cramp.color_ramp.elements[0].position = 0.3
cramp.color_ramp.elements[0].color = (0.100, 0.060, 0.032, 1)  # v4 less orange, deeper
cramp.color_ramp.elements[1].position = 0.7
cramp.color_ramp.elements[1].color = (0.210, 0.130, 0.072, 1)
lk.new(cn.outputs["Fac"], cramp.inputs["Fac"])
# v4 per-blade tint variation (breaks uniform warm band blade-to-blade)
tramp = nd.new("ShaderNodeValToRGB")
tramp.color_ramp.elements[0].color = (0.78, 0.76, 0.74, 1)
tramp.color_ramp.elements[1].color = (1.14, 1.10, 1.04, 1)
lk.new(oi.outputs["Random"], tramp.inputs["Fac"])
tmul = nd.new("ShaderNodeMixRGB"); tmul.blend_type = "MULTIPLY"
tmul.inputs["Fac"].default_value = 1.0
lk.new(cramp.outputs["Color"], tmul.inputs["Color1"])
lk.new(tramp.outputs["Color"], tmul.inputs["Color2"])
lk.new(tmul.outputs["Color"], b.inputs["Base Color"])
bbmp = nd.new("ShaderNodeBump")
bbmp.inputs["Strength"].default_value = 0.42  # v4 brushed breakup
bbmp.inputs["Distance"].default_value = 0.00035
lk.new(bn.outputs["Fac"], bbmp.inputs["Height"])
lk.new(bbmp.outputs["Normal"], b.inputs["Normal"])
ALU = m

# dark bronze frame / channels
m, nd, lk = mat("BronzeDark")
noise_mix(m, nd, lk, principled(nd), (0.058, 0.047, 0.040), (0.115, 0.095, 0.080),  # v4 recess lift
          5.0, 500, 0.38, 0.52, bump_scale=550, bump_str=0.2, bump_dist=0.0004,
          metallic=0.9, stretch=(1.5, 90.0, 90.0), mid_str=0.15, mid_dist=0.001)
DARK = m

# pivot cap / hardware steel-dark
m, nd, lk = mat("Hardware")
b = principled(nd)
b.inputs["Base Color"].default_value = (0.10, 0.10, 0.105, 1)
b.inputs["Metallic"].default_value = 1.0
b.inputs["Roughness"].default_value = 0.32
HARD = m

# dark reveal / joint
m, nd, lk = mat("Reveal")
b = principled(nd)
b.inputs["Base Color"].default_value = (0.135, 0.128, 0.118, 1)  # v4 seam softer
b.inputs["Roughness"].default_value = 0.85
REVEAL = m

# skirting painted timber, warm off-white satin
m, nd, lk = mat("Skirting")
noise_mix(m, nd, lk, principled(nd), (0.46, 0.42, 0.38), (0.62, 0.58, 0.53),
          2.0, 450, 0.42, 0.56, bump_scale=520, bump_str=0.25, bump_dist=0.0006,
          ao_dist=0.22, mid_str=0.2, mid_dist=0.0015)
SKIRT = m

# glass: fresnel mix transparent/glossy (cheap, sun passes; shadow disabled on object)
m, nd, lk = mat("Glass")
out = nd["Material Output"]
nd.remove(principled(nd))
fr = nd.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.5
tr = nd.new("ShaderNodeBsdfTransparent")
tr.inputs["Color"].default_value = (0.96, 0.98, 0.99, 1)
gl = nd.new("ShaderNodeBsdfGlossy")
gl.inputs["Color"].default_value = (0.85, 0.90, 0.92, 1)
gl.inputs["Roughness"].default_value = 0.06
mix = nd.new("ShaderNodeMixShader")
mul = nd.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
mul.inputs[1].default_value = 0.10
lk.new(fr.outputs["Fac"], mul.inputs[0])
lk.new(mul.outputs[0], mix.inputs["Fac"])
lk.new(tr.outputs[0], mix.inputs[1])
lk.new(gl.outputs[0], mix.inputs[2])
lk.new(mix.outputs[0], out.inputs["Surface"])
GLASS = m

# sky backdrop emissive gradient
m, nd, lk = mat("Sky")
out = nd["Material Output"]
nd.remove(principled(nd))
tc = nd.new("ShaderNodeTexCoord")
sep = nd.new("ShaderNodeSeparateXYZ")
lk.new(tc.outputs["Object"], sep.inputs["Vector"])
ramp = nd.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.92, 0.82, 0.68, 1)   # v4 horizon haze
ramp.color_ramp.elements[1].position = 0.38
ramp.color_ramp.elements[1].color = (0.60, 0.74, 0.90, 1)
e = ramp.color_ramp.elements.new(0.72)
e.color = (0.38, 0.58, 0.86, 1)
e2 = ramp.color_ramp.elements.new(1.0)
e2.color = (0.24, 0.44, 0.78, 1)                            # v4 deeper zenith
mr = nd.new("ShaderNodeMapRange")
# backdrop plane size 90 centred z=10: object z -45..45; visible band z_world -2..16
mr.inputs["From Min"].default_value = -6.0  # v4 gradient spread over visible band
mr.inputs["From Max"].default_value = 10.0
lk.new(sep.outputs["Z"], mr.inputs["Value"])
lk.new(mr.outputs["Result"], ramp.inputs["Fac"])
# very soft large-scale cloud mottling, stretched horizontally
cmp_ = nd.new("ShaderNodeMapping")
cmp_.inputs["Scale"].default_value = (0.012, 0.05, 0.05)
lk.new(tc.outputs["Object"], cmp_.inputs["Vector"])
cnoise = nd.new("ShaderNodeTexNoise")
cnoise.inputs["Scale"].default_value = 2.2
cnoise.inputs["Detail"].default_value = 3.0
lk.new(cmp_.outputs["Vector"], cnoise.inputs["Vector"])
cmix = nd.new("ShaderNodeMixRGB")
cmix.blend_type = "MIX"
cfac = nd.new("ShaderNodeMapRange")
cfac.inputs["From Min"].default_value = 0.45
cfac.inputs["From Max"].default_value = 0.85
cfac.inputs["To Min"].default_value = 0.0
cfac.inputs["To Max"].default_value = 0.30  # v4 cloud depth
lk.new(cnoise.outputs["Fac"], cfac.inputs["Value"])
lk.new(cfac.outputs["Result"], cmix.inputs["Fac"])
lk.new(ramp.outputs["Color"], cmix.inputs["Color1"])
cmix.inputs["Color2"].default_value = (0.97, 0.98, 1.0, 1)
em = nd.new("ShaderNodeEmission")
em.inputs["Strength"].default_value = 1.12
lk.new(cmix.outputs["Color"], em.inputs["Color"])
lk.new(em.outputs[0], out.inputs["Surface"])
SKY = m

# hazy distant buildings
m, nd, lk = mat("Distant")
noise_mix(m, nd, lk, principled(nd), (0.70, 0.75, 0.81), (0.81, 0.85, 0.88),  # v4 hazier
          0.35, 60, 0.92, 1.0, bump_scale=60, bump_str=0.3, bump_dist=0.01,
          mid_scale=0.5, mid_str=0.3, mid_dist=0.02)
DIST = m
m, nd, lk = mat("DistantWarm")
noise_mix(m, nd, lk, principled(nd), (0.73, 0.70, 0.65), (0.84, 0.81, 0.76),
          0.35, 60, 0.92, 1.0, bump_scale=60, bump_str=0.3, bump_dist=0.01,
          mid_scale=0.5, mid_str=0.3, mid_dist=0.02)
DISTW = m
# v3 facade mullion tone (darker than slab, hazy blue-grey)
m, nd, lk = mat("DistantMullion")
noise_mix(m, nd, lk, principled(nd), (0.54, 0.60, 0.67), (0.63, 0.68, 0.74),  # v4 mullion contrast down (dots/sharpness)
          0.35, 60, 0.9, 1.0, bump_scale=60, bump_str=0.3, bump_dist=0.01,
          mid_scale=0.5, mid_str=0.3, mid_dist=0.02)
DISTM = m
# sill stone (own mat so AO crisp at frame/sill junction)
m, nd, lk = mat("SillStone")
noise_mix(m, nd, lk, principled(nd), (0.40, 0.37, 0.33), (0.60, 0.56, 0.50),
          2.5, 400, 0.35, 0.52, bump_scale=450, bump_str=0.4, bump_dist=0.0008,
          ao_dist=0.18, mid_scale=8.0, mid_str=0.35, mid_dist=0.002)
SILL = m
# parapet render, warm exterior plaster
m, nd, lk = mat("Parapet")
noise_mix(m, nd, lk, principled(nd), (0.27, 0.24, 0.205), (0.44, 0.40, 0.345),
          1.8, 400, 0.8, 0.94, bump_scale=460, bump_str=0.6, bump_dist=0.0014,
          mid_scale=6.0, mid_str=0.5, mid_dist=0.005)
PARA = m
m, nd, lk = mat("Hedge")
noise_mix(m, nd, lk, principled(nd), (0.028, 0.065, 0.028), (0.26, 0.40, 0.19),
          26.0, 300, 0.9, 1.0, bump_scale=340, bump_str=1.0, bump_dist=0.045,  # v4 foliage breakup
          mid_scale=3.0, mid_str=0.8, mid_dist=0.05)
HEDGE = m

# ---------- geometry helpers ----------
def box(name, loc, dims, material, bevel=0.004, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = o.modifiers.new("bev", "BEVEL")
        mod.width = min(bevel, min(dims) * 0.45)
        mod.segments = 3
        mod.limit_method = "ANGLE"
        wn = o.modifiers.new("wn", "WEIGHTED_NORMAL")
    if material:
        o.data.materials.append(material)
    return o

def cyl_x(name, loc, radius, depth, material):
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=radius, depth=depth,
                                        location=loc, rotation=(0, math.radians(90), 0))
    o = bpy.context.object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    mod = o.modifiers.new("bev", "BEVEL"); mod.width = 0.0015; mod.segments = 2
    mod.limit_method = "ANGLE"
    o.modifiers.new("wn", "WEIGHTED_NORMAL")
    o.data.materials.append(material)
    return o

# ---------- room shell ----------
# Back wall y=0 (thickness 0.18, front face y=-0.09.. use boxes centred y=0)
# Window opening: x 0.10..2.55, z 0.12..2.68. Room x -2.9..3.05, ceil 2.92
WALL_Y = 0.0
box("WallLeft",  (-1.40, WALL_Y, 1.46), (3.00, 0.18, 2.92), PLASTER, 0.002)   # x -2.9..0.10
box("WallRight", (2.80, WALL_Y, 1.46), (0.50, 0.18, 2.92), PLASTER, 0.002)    # x 2.55..3.05
box("WallLintel", (1.325, WALL_Y, 2.80), (2.45, 0.18, 0.24), PLASTER, 0.002)  # z 2.68..2.92
box("WallSill",  (1.325, WALL_Y, 0.06), (2.45, 0.18, 0.12), PLASTER, 0.002)   # z 0..0.12
# side wall right, returning toward camera
box("WallSideR", (3.14, -2.0, 1.46), (0.18, 4.2, 2.92), PLASTER, 0.002)
# ceiling
box("Ceiling", (0.05, -2.0, 2.98), (6.2, 4.3, 0.12), CEIL, 0.001)
# ceiling shadow-gap slot near window (dark groove, flush)
# floor polished concrete
box("Floor", (0.05, -2.05, -0.05), (6.2, 4.3, 0.10), FLOOR, 0.001)
# floor expansion joints (flush dark strips, 6mm)
for jx in (-1.45, 0.10, 1.65):
    box(f"JointX{jx}", (jx, -2.05, 0.0006), (0.009, 4.3, 0.0012), REVEAL, 0)
box("JointY", (0.05, -1.55, 0.0006), (6.2, 0.009, 0.0012), REVEAL, 0)
box("JointY2", (0.05, -3.35, 0.0006), (6.2, 0.009, 0.0012), REVEAL, 0)
# ceiling shadow gaps (crisp wall/ceiling junction, back + right walls)
box("CeilGapB", (0.05, -0.092, 2.905), (6.0, 0.004, 0.014), REVEAL, 0)
box("CeilGapR", (3.048, -2.0, 2.905), (0.004, 4.2, 0.014), REVEAL, 0)
# perimeter shadow gap where frame meets plaster (interior face)
box("GapL", (0.088, -0.092, 1.40), (0.009, 0.004, 2.56), REVEAL, 0)  # v4
box("GapR", (2.562, -0.092, 1.40), (0.009, 0.004, 2.56), REVEAL, 0)
box("GapT", (1.325, -0.092, 2.687), (2.49, 0.004, 0.009), REVEAL, 0)
# skirting on back wall left+right of window (100mm, proud 15mm) + side wall
box("SkirtL", (-1.40, -0.0975, 0.05), (3.00, 0.015, 0.10), SKIRT, 0.003)
box("SkirtR", (2.80, -0.0975, 0.05), (0.50, 0.015, 0.10), SKIRT, 0.003)
box("SkirtSide", (3.0425, -2.0, 0.05), (0.015, 4.2, 0.10), SKIRT, 0.003)
# vertical reveal grooves on copy wall (panel joints, flush dark 8mm)
for rx in (-0.85,):
    box(f"Reveal{rx}", (rx, -0.0915, 1.51), (0.005, 0.003, 2.82), REVEAL, 0)  # v4 softer seam
# horizontal reveal at lintel height across copy wall
box("RevealH", (-1.40, -0.0915, 2.68), (3.00, 0.003, 0.005), REVEAL, 0)

# ---------- window frame + glass (in opening, frame depth y -0.02..0.10) ----------
FX0, FX1, FZ0, FZ1 = 0.10, 2.55, 0.12, 2.68
FW = 0.055  # frame face width
box("FrameL", (FX0 + FW/2, 0.04, (FZ0+FZ1)/2), (FW, 0.12, FZ1-FZ0), DARK, 0.007)
box("FrameR", (FX1 - FW/2, 0.04, (FZ0+FZ1)/2), (FW, 0.12, FZ1-FZ0), DARK, 0.007)
box("FrameT", ((FX0+FX1)/2, 0.04, FZ1 - FW/2), (FX1-FX0, 0.12, FW), DARK, 0.007)
box("FrameB", ((FX0+FX1)/2, 0.04, FZ0 + FW/2), (FX1-FX0, 0.12, FW), DARK, 0.007)
# centre mullion slim (glazing bar) behind blades
box("Mullion", (1.325, 0.045, (FZ0+FZ1)/2), (0.045, 0.11, FZ1-FZ0-2*FW), DARK, 0.006)
# interior sill ledge stone, slight overhang, under frame
box("SillLedge", (1.325, -0.045, 0.115), (2.55, 0.21, 0.025), SILL, 0.006)
box("SillDrip", (1.325, -0.138, 0.098), (2.50, 0.006, 0.008), REVEAL, 0)
# glass panes (two, either side of mullion), y=0.055
for i, (gx0, gx1) in enumerate([(FX0+FW, 1.325-0.0225), (1.325+0.0225, FX1-FW)]):
    g = box(f"Glass{i}", ((gx0+gx1)/2, 0.055, (FZ0+FZ1)/2),
            (gx1-gx0, 0.008, FZ1-FZ0-2*FW), GLASS, 0)
    g.visible_shadow = False

# ---------- louver assembly (outside, blade pivot plane y=0.24) ----------
PY = 0.24
CH_X0, CH_X1 = 0.16, 2.49          # channel inner faces approx
# side channels: vertical box channels housing blade ends + pivots
for nm, cx in [("ChanL", 0.20), ("ChanR", 2.45)]:
    box(nm, (cx, PY, 1.40), (0.11, 0.20, 2.62), DARK, 0.008)  # z 0.09..2.71
box("FlashL", (0.15, 0.12, 1.40), (0.02, 0.30, 2.62), DARK, 0.003)
box("FlashR", (2.50, 0.12, 1.40), (0.02, 0.30, 2.62), DARK, 0.003)
# headrail housing (motor box) across top, ends into channels
box("Headrail", (1.325, PY, 2.665), (2.47, 0.21, 0.11), DARK, 0.009)
# bottom rail / sill channel
box("BotRail", (1.325, PY, 0.135), (2.47, 0.21, 0.09), DARK, 0.009)
# mounting brackets: channel to wall (top/mid/bottom, both sides) - measured contact
for bx in (0.20, 2.45):
    for bz in (0.45, 1.40, 2.35):
        # arm from wall face y=0.09 to channel back y=PY-0.10=0.14 -> spans 0.09..0.16 overlap
        box(f"Bracket{bx}_{bz}", (bx, 0.12, bz), (0.035, 0.07, 0.06), DARK, 0.004)

# aerofoil blade profile (y,z), chord 176mm, downturned outer lip
PROFILE = [(-0.088, 0.001), (-0.068, 0.009), (-0.035, 0.014), (0.005, 0.0155),
           (0.045, 0.013), (0.075, 0.008), (0.089, 0.002), (0.091, -0.011),
           (0.083, -0.012), (0.080, -0.003), (0.045, 0.004), (0.0, 0.006),
           (-0.045, 0.004), (-0.075, 0.000), (-0.086, -0.005)]
BLADE_LEN = 2.30   # ends enter channels (channel inner faces x 0.16 / 2.49; blade 0.115..2.535)
PITCH = 0.145
Z_TOP, Z_BOT = 2.545, 0.22
zs = []
z = Z_TOP
while z >= Z_BOT - 1e-6:
    zs.append(round(z, 4)); z -= PITCH
print(f"BLADES n={len(zs)} z {zs[0]}..{zs[-1]} pitch={PITCH}")

def blade_mesh():
    n = len(PROFILE)
    verts = []
    for x in (-BLADE_LEN/2, BLADE_LEN/2):
        for (y, zz) in PROFILE:
            verts.append((x, y, zz))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range(n, 2*n)))
    me = bpy.data.meshes.new("BladeMesh")
    me.from_pydata(verts, [], faces)
    me.update()
    return me

bmesh_data = blade_mesh()
for i, bz in enumerate(zs):
    o = bpy.data.objects.new(f"Blade{i:02d}", bmesh_data)
    sc.collection.objects.link(o)
    o.location = (1.325, PY, bz)
    o.rotation_euler = (math.radians(BLADE_DEG), 0, 0)
    for p in o.data.polygons:
        p.use_smooth = True
    bv = o.modifiers.new("bev", "BEVEL")
    bv.width = 0.0008; bv.segments = 4  # v4 leading-edge chamfer 0.8mm; bv.limit_method = "ANGLE"
    o.modifiers.new("wn", "WEIGHTED_NORMAL")
    if i == 0:
        o.data.materials.append(ALU)
    # pivot caps on channel inner faces, axis X, centred on blade pivot axis
    cyl_x(f"PivotL{i:02d}", (0.258, PY, bz), 0.013, 0.008, HARD)
    cyl_x(f"PivotR{i:02d}", (2.392, PY, bz), 0.013, 0.008, HARD)
    # pivot pin stub from cap into blade end (visible in channel mouth gap)
    cyl_x(f"PinL{i:02d}", (0.272, PY, bz), 0.006, 0.03, HARD)
    cyl_x(f"PinR{i:02d}", (2.378, PY, bz), 0.006, 0.03, HARD)

# ---------- exterior: terrace, parapet, hedge, skyline, sky ----------
box("Terrace", (1.325, 4.6, -0.065), (14.0, 9.0, 0.12), PAVING, 0.001)
# stone slab grout grid receding (perspective depth through blade gaps)
for jx in (-3.55, -2.25, -0.95, 0.35, 1.65, 2.95, 4.25, 5.55):
    box(f"TJointX{jx}", (jx, 4.6, -0.0044), (0.012, 9.0, 0.0012), REVEAL, 0)
for jy in (1.1, 2.4, 3.7, 5.0):
    box(f"TJointY{jy}", (1.325, jy, -0.0044), (14.0, 0.012, 0.0012), REVEAL, 0)
# parapet with stone cap = horizon line; camera face in shade, cap sunlit
box("Parapet", (1.325, 4.20, 0.325), (14.0, 0.26, 0.75), PARA, 0.01)
box("ParapetCap", (1.325, 4.20, 0.725), (14.0, 0.38, 0.05), SILL, 0.008)
# hedge shrubs behind parapet: displaced squashed spheres, varied
import random
random.seed(7)
def shrub(name, loc, r, squash=0.72):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=24, radius=r, location=loc)  # v4
    o = bpy.context.object; o.name = name
    o.scale = (1.15, 0.9, squash)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for v in o.data.vertices:
        n = v.co.normalized()
        d = 1.0 + 0.17 * math.sin(v.co.x * 9.1 + loc[0] * 3.7) * math.sin(v.co.y * 11.3 + v.co.z * 7.9) + 0.10 * math.sin(v.co.x * 31.0 + v.co.z * 27.0) * math.sin(v.co.y * 37.0) \
            + 0.05 * math.sin(v.co.x * 57.0 + loc[1] * 5.1) * math.sin(v.co.z * 49.0) + random.uniform(-0.07, 0.07)  # v4 irregular
        v.co = n * r * d
        v.co.x *= 1.15; v.co.y *= 0.9; v.co.z *= squash
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(HEDGE)
    return o
for i, sx in enumerate([-3.6, -2.6, -1.6, -0.6, 0.4, 1.4, 2.4, 3.4, 4.4, 5.4, 6.4]):
    shrub(f"Hedge{i}", (sx + random.uniform(-0.20, 0.20), 5.05 + random.uniform(-0.22, 0.28),
                        random.uniform(0.54, 0.70)), random.uniform(0.45, 0.72),
          squash=random.uniform(0.44, 0.66))  # v4 varied hedge silhouette
# terrace planters: dark bronze boxes + clipped green tops (near depth cue)
for i, px in enumerate([0.15, 2.45]):
    box(f"Planter{i}", (px, 2.65, 0.21), (1.45, 0.46, 0.42), DARK, 0.012)
    for _k, _dx in enumerate([-0.45, 0.0, 0.45]):  # v4 irregular planter shrubs, no blocky slab
        shrub(f"PlanterTop{i}_{_k}", (px + _dx + random.uniform(-0.05, 0.05),
              2.65 + random.uniform(-0.04, 0.04), 0.50), random.uniform(0.24, 0.30),
              squash=random.uniform(0.42, 0.55))
# distant hazy skyline, far + low contrast (DOF softens; bases hidden by hedge)
for i, (bx, by, bw, bh, warm) in enumerate([
        (-8.5, 24.0, 6.5, 4.8, 0), (-2.5, 26.0, 5.0, 6.2, 1), (2.0, 23.0, 4.0, 3.8, 0),
        (6.0, 25.5, 5.6, 5.6, 0), (11.0, 24.0, 6.0, 4.4, 1), (15.5, 26.0, 5.0, 5.8, 0)]):
    box(f"Skyline{i}", (bx, by, bh / 2 - 0.1), (bw, 3.0, bh), DISTW if warm else DIST, 0.03)
    # v3 facade mullion grid (real geometry, catches sun/shade through blade gaps)
    _fy = by - 1.512  # v4 shallow mullions
    _nx = max(2, int(bw / 1.15))
    for _k in range(_nx + 1):
        box(f"SkyMullV{i}_{_k}", (bx - bw/2 + _k * bw / _nx, _fy, bh/2 - 0.1),
            (0.06, 0.03, bh - 0.15), DISTM, 0.004)
    _nz = max(2, int(bh / 1.45))
    for _k in range(_nz + 1):
        box(f"SkyMullH{i}_{_k}", (bx, _fy, 0.15 + _k * (bh - 0.3) / _nz),
            (bw - 0.1, 0.03, 0.06), DISTM, 0.004)
# sky backdrop far behind skyline; glossy-visible so blades reflect gradient
bpy.ops.mesh.primitive_plane_add(size=90, location=(1.0, 36.0, 10.0),
                                 rotation=(math.radians(90), 0, 0))
sky = bpy.context.object; sky.name = "SkyBackdrop"
sky.data.materials.append(SKY)
sky.visible_shadow = False
sky.visible_diffuse = False
sky.visible_transmission = False
sky.visible_volume_scatter = False

# ---------- world + lights ----------
world = bpy.data.worlds.new("World"); sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.55, 0.68, 0.85, 1)
bg.inputs["Strength"].default_value = 0.42

# sun: from outside upper-right, through blades onto floor toward camera-left
sun_data = bpy.data.lights.new("Sun", "SUN")
sun_data.energy = 6.6
sun_data.angle = math.radians(3.6)  # v4 feathered shadow bars
sun_data.color = (1.0, 0.88, 0.72)
sun = bpy.data.objects.new("Sun", sun_data)
sc.collection.objects.link(sun)
direction = Vector((-0.45, -1.0, -0.72)).normalized()  # travel direction of light
sun.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

# soft interior bounce (camera-left, low, no harsh shadow)
area_data = bpy.data.lights.new("Bounce", "AREA")
area_data.energy = 55
area_data.shape = "RECTANGLE"; area_data.size = 3.0; area_data.size_y = 2.2
area_data.color = (1.0, 0.94, 0.86)
area = bpy.data.objects.new("Bounce", area_data)
sc.collection.objects.link(area)
area.location = (-2.3, -2.6, 2.3)
area.rotation_euler = (Vector((1.2, 0.2, 1.1)) - area.location).to_track_quat("-Z", "Y").to_euler()

# gentle ceiling fill so copy wall not dead
pt_data = bpy.data.lights.new("Fill", "POINT")
pt_data.energy = 14; pt_data.shadow_soft_size = 0.6
pt_data.color = (1.0, 0.95, 0.88)
pt = bpy.data.objects.new("Fill", pt_data)
sc.collection.objects.link(pt)
pt.location = (-0.8, -2.2, 2.55)

# ---------- camera ----------
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 32
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = 5.55  # v3 focus on blade plane
cam_data.dof.aperture_fstop = 4.0  # v4 exterior/hedge softer, blades in focus band (f/5.6-8 at 32mm cannot soften 28m facade)
cam = bpy.data.objects.new("Cam", cam_data)
sc.collection.objects.link(cam)
cam.location = (-1.90, -4.30, 1.62)
target = Vector((0.85, 0.1, 1.30))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT, RES_X, RES_Y, SAMPLES)
