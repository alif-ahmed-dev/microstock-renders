import bpy, math, random, sys, os
from mathutils import Vector

# Proof pilot: copper pipe + brass gate valve maintenance, real utility-room
# environment. Wheel turns -> downstream flow thins/stops -> drip -> wheel
# reverses -> flow resumes. Gauge needle follows downstream pressure.
argv = sys.argv[sys.argv.index('--')+1:]
MODE = argv[0] if argv else 'still'          # still | anim
OUT = argv[1] if len(argv) > 1 else '/tmp/pilot'
FRAME = int(argv[2]) if len(argv) > 2 else 15
SAMPLES = int(argv[3]) if len(argv) > 3 else 20
RESX = int(argv[4]) if len(argv) > 4 else 768
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 4; sc.cycles.transmission_bounces = 6
sc.cycles.transparent_max_bounces = 6
sc.cycles.sample_clamp_indirect = 5.0; sc.cycles.use_light_tree = True
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_x = RESX; sc.render.resolution_y = int(RESX*9/16)
sc.render.resolution_percentage = 100
sc.render.fps = 30; sc.frame_start = 1; sc.frame_end = 180
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.render.image_settings.file_format = 'PNG'
world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.014, 0.017, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.30
sc.view_settings.exposure = -0.25

# ---------- materials (procedural PBR) ----------
def pbr(name, c1, c2=None, rough=0.45, metal=0.0, nscale=6.0, bump=0.12,
        rmin=None, rmax=None, mscale=(1,1,1), **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    for k, v in kw.items():
        if k in b.inputs: b.inputs[k].default_value = v
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = mscale
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = nscale; nz.inputs['Detail'].default_value = 5
    nz.inputs['Roughness'].default_value = 0.75
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    lin = lambda c: tuple(v**2.2 for v in c)
    if c2:
        mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MIX'
        mix.inputs[1].default_value = (*lin(c1), 1); mix.inputs[2].default_value = (*lin(c2), 1)
        nt.links.new(nz.outputs['Fac'], mix.inputs[0])
        nt.links.new(mix.outputs[0], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*lin(c1), 1)
    if rmin is not None:
        ramp = nt.nodes.new('ShaderNodeMapRange')
        ramp.inputs[3].default_value = rmin; ramp.inputs[4].default_value = rmax
        nt.links.new(nz.outputs['Fac'], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], b.inputs['Roughness'])
    if bump:
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.015
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

copper  = pbr('copper', (0.72,0.41,0.27), (0.80,0.50,0.33), rough=0.44, metal=1.0,
              nscale=3.0, bump=0.10, rmin=0.34, rmax=0.58, mscale=(7,7,0.8))
copper_old = pbr('copper_old', (0.62,0.34,0.20), (0.32,0.52,0.42), rough=0.5, metal=1.0,
              nscale=2.2, bump=0.10, rmin=0.36, rmax=0.62)   # faint verdigris patches
brass   = pbr('brass', (0.72,0.54,0.28), (0.80,0.62,0.34), rough=0.40, metal=1.0,
              nscale=5.0, bump=0.09, rmin=0.30, rmax=0.52, mscale=(6,6,1.2))
solder  = pbr('solder', (0.55,0.57,0.60), (0.42,0.44,0.47), rough=0.42, metal=1.0, nscale=9, bump=0.08)
steel   = pbr('galv_steel', (0.62,0.65,0.68), (0.47,0.50,0.53), rough=0.48, metal=1.0,
              nscale=7, bump=0.10, rmin=0.34, rmax=0.62)
darksteel = pbr('dark_steel', (0.30,0.31,0.32), (0.40,0.40,0.41), rough=0.55, metal=0.9, nscale=8, bump=0.1)
redpaint = pbr('red_paint', (0.54,0.065,0.045), (0.28,0.24,0.22), rough=0.62, metal=0.35,
              nscale=14, bump=0.16, rmin=0.38, rmax=0.68)    # chipped cast-iron wheel
foam    = pbr('foam_insul', (0.20,0.21,0.22), (0.30,0.31,0.32), rough=0.92, nscale=18, bump=0.25)
rubber  = pbr('rubber', (0.02,0.02,0.022), (0.045,0.045,0.05), rough=0.9, nscale=12, bump=0.15)
face_m  = pbr('gauge_face', (0.94,0.92,0.86), (0.85,0.83,0.77), rough=0.6, nscale=4, bump=0.02,
              **{'Emission Color': (0.55,0.53,0.47,1), 'Emission Strength': 0.35})
black_m = pbr('black', (0.015,0.015,0.017), rough=0.6, bump=0)
bucket_m = pbr('bucket', (0.56,0.59,0.62), (0.40,0.43,0.46), rough=0.5, metal=1.0,
              nscale=6, bump=0.14, rmin=0.36, rmax=0.66)

def block_wall():
    m = bpy.data.materials.new('blockwall'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.88
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.34, 0.34, 0.34)
    mp.inputs['Rotation'].default_value = (math.radians(90), 0, 0)
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.inputs['Color1'].default_value = (0.20, 0.22, 0.205, 1)
    brick.inputs['Color2'].default_value = (0.16, 0.18, 0.165, 1)
    brick.inputs['Mortar'].default_value = (0.055, 0.058, 0.055, 1)
    brick.inputs['Scale'].default_value = 2.6
    brick.inputs['Mortar Size'].default_value = 0.012
    brick.inputs['Brick Width'].default_value = 0.62
    brick.inputs['Row Height'].default_value = 0.30
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.5
    nz.inputs['Detail'].default_value = 6
    mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.78
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs[0], brick.inputs['Vector'])
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    nt.links.new(brick.outputs['Color'], mix.inputs[1])
    gramp = nt.nodes.new('ShaderNodeValToRGB')
    gramp.color_ramp.elements[0].color = (0.32, 0.33, 0.32, 1)
    gramp.color_ramp.elements[1].color = (0.92, 0.92, 0.90, 1)
    nt.links.new(nz.outputs['Fac'], gramp.inputs[0])
    nt.links.new(gramp.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5
    bp.inputs['Distance'].default_value = 0.03
    nt.links.new(brick.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

concrete = pbr('concrete', (0.36,0.37,0.35), (0.25,0.26,0.24), rough=0.82, nscale=2.4,
               bump=0.35, rmin=0.62, rmax=0.92)
wet = pbr('wet_patch', (0.20,0.22,0.23), (0.28,0.30,0.31), rough=0.16, nscale=3,
          bump=0.05, rmin=0.08, rmax=0.28)

def water_mat(name='water'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.72, 0.86, 0.92, 1)
    b.inputs['Roughness'].default_value = 0.05
    b.inputs['Transmission Weight'].default_value = 0.92
    b.inputs['IOR'].default_value = 1.33
    if 'Alpha' in b.inputs: b.inputs['Alpha'].default_value = 0.9
    b.inputs['Emission Color'].default_value = (0.35,0.5,0.6,1)
    b.inputs['Emission Strength'].default_value = 0.18
    return m
water = water_mat()

# ---------- geometry helpers ----------
def link(o, material=None, parent=None):
    if material: o.data.materials.append(material)
    if parent: o.parent = parent
    return o
def cyl(loc, r, depth, material, rot=(0,0,0), verts=48, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts,
                                        location=loc, rotation=rot)
    o = bpy.context.object; bpy.ops.object.shade_smooth()
    return link(o, material, parent)
def tube_between(p1, p2, r, material, verts=40):
    p1, p2 = Vector(p1), Vector(p2); d = p2-p1
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, vertices=verts,
                                        location=(p1+p2)/2)
    o = bpy.context.object
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    bpy.ops.object.shade_smooth(); return link(o, material)
def torus(loc, R, r, material, rot=(0,0,0), parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=64,
                                     minor_segments=16, location=loc, rotation=rot)
    o = bpy.context.object; bpy.ops.object.shade_smooth()
    return link(o, material, parent)
def box(loc, dims, material, rot=(0,0,0), bev=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.dimensions = dims
    bpy.ops.object.transform_apply(scale=True)
    if bev:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bev; md.segments = 3
    return link(o, material, parent)
def sphere(loc, r, material, scale=(1,1,1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=40, ring_count=28)
    o = bpy.context.object; o.scale = scale; bpy.ops.object.shade_smooth()
    return link(o, material, parent)
def curve_tube(pts, r, material, parent=None):
    cu = bpy.data.curves.new('tube', 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = 6; cu.use_fill_caps = True
    cu.resolution_u = 24
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for bp, co in zip(sp.bezier_points, pts):
        bp.co = co; bp.handle_left_type = 'AUTO'; bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('tube', cu); sc.collection.objects.link(o)
    return link(o, material, parent)
def lathe(cx, cy, prof, material, seg=56, parent=None):
    verts, faces = [], []
    for rr, zz in prof:
        for i in range(seg):
            a = i/seg*math.tau
            verts.append((cx+rr*math.cos(a), cy+rr*math.sin(a), zz))
    for j in range(len(prof)-1):
        for i in range(seg):
            k = (i+1) % seg
            faces.append((j*seg+i, j*seg+k, (j+1)*seg+k, (j+1)*seg+i))
    me = bpy.data.meshes.new('lathe'); me.from_pydata(verts, [], faces); me.update()
    for pp in me.polygons: pp.use_smooth = True
    o = bpy.data.objects.new('lathe', me); sc.collection.objects.link(o)
    return link(o, material, parent)
def empty(loc, name='E'):
    o = bpy.data.objects.new(name, None); sc.collection.objects.link(o)
    o.location = loc; return o

# ---------- environment: utility room ----------
WALL_Y = 0.62; FLOOR_Z = -1.45
box((0, WALL_Y+0.15, 0.6), (13, 0.3, 5.6), block_wall())                 # block wall
box((0, -2.2, FLOOR_Z-0.1), (13, 6.2, 0.2), concrete)                    # floor
box((-4.6, -1.2, 0.6), (0.3, 4.4, 5.6), concrete)                        # left side wall hint
# wet patch + floor drain
bpy.ops.mesh.primitive_circle_add(radius=1.15, vertices=48, fill_type='NGON',
                                  location=(1.95, -0.85, FLOOR_Z+0.006))
wp = bpy.context.object; wp.scale = (1.25, 0.8, 1); link(wp, wet)
cyl((-1.9, -1.55, FLOOR_Z+0.012), 0.34, 0.025, darksteel, verts=40)
for i in range(7):
    box((-1.9, -1.55-0.24+i*0.08, FLOOR_Z+0.028), (0.56, 0.035, 0.012), steel)
# skirting shadow line / wall stains: dark thin boxes low on wall

# ---------- pipe run ----------
PIPE_Y, PIPE_Z, PR = 0.05, 0.42, 0.155
# main horizontal copper line (two tones: older upstream, cleaner downstream)
tube_between((-3.6, PIPE_Y, PIPE_Z), (-0.78, PIPE_Y, PIPE_Z), PR, copper_old)
tube_between((0.08, PIPE_Y, PIPE_Z), (2.05, PIPE_Y, PIPE_Z), PR, copper)
# vertical riser far left + elbow
tube_between((-3.6, PIPE_Y, PIPE_Z), (-3.6, PIPE_Y, 2.6), PR, copper_old)
sphere((-3.6, PIPE_Y, PIPE_Z), PR*1.12, copper_old)
# insulated parallel line above + tape bands + riser
tube_between((-3.6, 0.24, 1.34), (3.1, 0.24, 1.34), 0.175, foam)
for x in (-2.9, -1.7, -0.5, 0.7, 1.9, 2.9):
    torus((x, 0.24, 1.34), 0.178, 0.020, rubber, rot=(0, math.radians(90), 0))
tube_between((3.1, 0.24, 1.34), (3.1, 0.24, 2.6), 0.175, foam)
sphere((3.1, 0.24, 1.34), 0.19, foam)
# solder rings at joints
for x in (-3.05, -1.85, 0.55, 1.45):
    torus((x, PIPE_Y, PIPE_Z), PR+0.008, 0.028, solder, rot=(0, math.radians(90), 0))
# union nuts (hex) either side of valve
for x in (-0.72, 0.02):
    cyl((x, PIPE_Y, PIPE_Z), 0.235, 0.20, brass, rot=(0, math.radians(90), 0), verts=6)
    torus((x-0.13 if x < 0 else x+0.13, PIPE_Y, PIPE_Z), PR+0.01, 0.03, solder,
          rot=(0, math.radians(90), 0))
# pipe straps to wall + screws
for x in (-2.45, 1.05, 2.85):
    torus((x, PIPE_Y, PIPE_Z), PR+0.015, 0.028, steel, rot=(0, math.radians(90), 0))
    box((x, (PIPE_Y+WALL_Y)/2, PIPE_Z), (0.09, WALL_Y-PIPE_Y, 0.05), steel)
    box((x, WALL_Y-0.03, PIPE_Z), (0.20, 0.05, 0.30), steel, bev=0.015)
    for dz in (-0.09, 0.09):
        cyl((x, WALL_Y-0.065, PIPE_Z+dz), 0.032, 0.03, darksteel,
            rot=(math.radians(90), 0, 0), verts=20)
for x in (-2.3, 0.1, 2.4):   # straps for insulated line
    torus((x, 0.24, 1.34), 0.19, 0.024, steel, rot=(0, math.radians(90), 0))
    box((x, (0.24+WALL_Y)/2, 1.34), (0.09, WALL_Y-0.24, 0.05), steel)

# ---------- gate valve (hero) ----------
VX = -0.35
sphere((VX, PIPE_Y, PIPE_Z), 0.30, brass, scale=(1.25, 1.0, 1.05))       # valve body
cyl((VX, PIPE_Y, PIPE_Z), 0.24, 0.72, brass, rot=(0, math.radians(90), 0))  # body barrel
# bonnet toward camera: flange, hex, packing nut, stem
cyl((VX, PIPE_Y-0.24, PIPE_Z), 0.26, 0.10, brass, rot=(math.radians(90), 0, 0))
for a in (45, 135, 225, 315):
    cyl((VX+0.19*math.cos(math.radians(a)), PIPE_Y-0.30, PIPE_Z+0.19*math.sin(math.radians(a))),
        0.035, 0.05, steel, rot=(math.radians(90), 0, 0), verts=6)
cyl((VX, PIPE_Y-0.38, PIPE_Z), 0.185, 0.20, brass, rot=(math.radians(90), 0, 0), verts=6)
cyl((VX, PIPE_Y-0.54, PIPE_Z), 0.13, 0.14, brass, rot=(math.radians(90), 0, 0), verts=6)
cyl((VX, PIPE_Y-0.72, PIPE_Z), 0.055, 0.30, steel, rot=(math.radians(90), 0, 0), verts=24)
# handwheel group (rotates about Y)
wheel = empty((VX, PIPE_Y-0.92, PIPE_Z), 'wheel')
torus((0, 0, 0), 0.52, 0.047, redpaint, rot=(math.radians(90), 0, 0), parent=wheel)
for i in range(6):
    a = i/6*math.tau
    tube = tube_between((0, 0, 0), (0.50*math.cos(a), 0, 0.50*math.sin(a)), 0.033, redpaint)
    tube.parent = wheel
cyl((0, 0, 0), 0.13, 0.16, redpaint, rot=(math.radians(90), 0, 0), parent=wheel)
cyl((0, -0.10, 0), 0.07, 0.06, steel, rot=(math.radians(90), 0, 0), verts=6, parent=wheel)

# ---------- pressure gauge (downstream) ----------
GX, GZ = 0.78, PIPE_Z+0.52
tube_between((GX, PIPE_Y, PIPE_Z+0.10), (GX, PIPE_Y, GZ-0.22), 0.045, brass)
cyl((GX, PIPE_Y, PIPE_Z+0.16), 0.085, 0.10, brass, verts=6)
cyl((GX, PIPE_Y-0.06, GZ), 0.30, 0.13, darksteel, rot=(math.radians(90), 0, 0))
torus((GX, PIPE_Y-0.17, GZ), 0.285, 0.035, steel, rot=(math.radians(90), 0, 0))
cyl((GX, PIPE_Y-0.145, GZ), 0.27, 0.015, face_m, rot=(math.radians(90), 0, 0))
for i in range(13):   # tick marks
    a = math.radians(225 - i*22.5)
    L = 0.055 if i % 3 == 0 else 0.032
    box((GX+0.215*math.cos(a), PIPE_Y-0.16, GZ+0.215*math.sin(a)),
        (0.016, 0.008, L), black_m, rot=(0, -a+math.pi/2, 0))
needle = empty((GX, PIPE_Y-0.17, GZ), 'needle')
box((0, 0, 0.105), (0.022, 0.010, 0.25), pbr('needle_red', (0.5,0.05,0.03), rough=0.5, bump=0),
    parent=needle)
cyl((0, 0, 0), 0.035, 0.03, black_m, rot=(math.radians(90), 0, 0), parent=needle)
glass_m = pbr('gauge_glass', (0.9,0.95,0.96), rough=0.04, bump=0,
              **{'Transmission Weight': 1.0, 'IOR': 1.5})
# gauge glass omitted: transmission disc read as black mirror at preview samples

# ---------- downstream: elbow down + hose-bib spout + bucket ----------
sphere((2.05, PIPE_Y, PIPE_Z), PR*1.14, copper)
tube_between((2.05, PIPE_Y, PIPE_Z), (2.05, PIPE_Y, -0.28), PR, copper)
torus((2.05, PIPE_Y, 0.02), PR+0.008, 0.028, solder)
cyl((2.05, PIPE_Y, -0.36), 0.21, 0.18, brass, verts=6)                  # spout hex
curve_tube([(2.05, PIPE_Y, -0.34), (2.05, PIPE_Y-0.28, -0.40),
            (2.05, PIPE_Y-0.42, -0.52)], 0.115, brass)                   # hose-bib spout
MOUTH = (2.05, PIPE_Y-0.42, -0.54)
torus(MOUTH, 0.115, 0.028, brass)
for i in range(3):   # thread ridges near mouth
    torus((2.05, PIPE_Y-0.42, -0.455-i*0.035), 0.118, 0.016, brass)
# galvanized bucket (lathe with rim + handle)
BX, BY = 2.05, -0.62
lathe(BX, BY, [(0.02, FLOOR_Z+0.02), (0.42, FLOOR_Z+0.02), (0.47, FLOOR_Z+0.10),
               (0.56, FLOOR_Z+0.78), (0.585, FLOOR_Z+0.84), (0.56, FLOOR_Z+0.86),
               (0.53, FLOOR_Z+0.78)], bucket_m)
torus((BX, BY, FLOOR_Z+0.845), 0.575, 0.028, steel)
curve_tube([(BX-0.57, BY, FLOOR_Z+0.80), (BX-0.72, BY, FLOOR_Z+0.42),
            (BX-0.60, BY, FLOOR_Z+0.10)], 0.022, steel)                  # handle down side
WATER_Z = FLOOR_Z+0.68
bpy.ops.mesh.primitive_circle_add(radius=0.525, vertices=56, fill_type='NGON',
                                  location=(BX, BY, WATER_Z))
bwater = bpy.context.object; link(bwater, water)
# second smaller pipe + conduit + junction box (environment depth)
tube_between((-3.6, 0.30, -0.55), (3.1, 0.30, -0.55), 0.085, steel)
for x in (-2.6, -0.4, 1.8):
    torus((x, 0.30, -0.55), 0.095, 0.02, darksteel, rot=(0, math.radians(90), 0))
tube_between((2.95, 0.42, 2.6), (2.95, 0.42, 0.9), 0.05, darksteel)
box((2.95, 0.40, 0.72), (0.42, 0.18, 0.55), darksteel, bev=0.03)
for dz in (-0.18, 0.18):
    cyl((2.95, 0.30, 0.72+dz), 0.03, 0.03, steel, rot=(math.radians(90), 0, 0), verts=16)
# wrench resting on floor (maintenance story, simple but shaped)
wr = empty((-0.95, -1.35, FLOOR_Z+0.045), 'wrench'); wr.rotation_euler = (0, 0, math.radians(24))
box((0, 0, 0), (0.95, 0.13, 0.045), steel, bev=0.03, parent=wr)
torus((0.55, 0, 0), 0.14, 0.045, steel, parent=wr)
box((-0.55, 0, 0), (0.22, 0.20, 0.05), steel, bev=0.03, parent=wr)

# ---------- water stream, droplets, ripples ----------
# tapered stream: lathe from mouth down to bucket water; origin at mouth so
# scale.z shortens it when flow dies, scale.x/y thins it.
stream_prof = [(0.105, 0.0), (0.096, -0.10), (0.080, -0.22), (0.066, -0.34),
               (0.070, -0.44), (0.095, -0.52), (0.13, -0.56)]
stream = lathe(0, 0, stream_prof, water, seg=36)
stream.location = (MOUTH[0], MOUTH[1]+0.06, MOUTH[2]-0.02)
stream.rotation_euler = (math.radians(6), 0, 0)
# splash crown: small flattened noisy sphere at impact, scale follows flow
splash = sphere((BX, BY+0.10, WATER_Z+0.015), 0.16, water, scale=(1.3, 1.1, 0.35))
# droplets: keyframed ballistic loops, visible only while flow is on
droplets = []
for i in range(64):
    d = sphere((BX, BY, WATER_Z), random.uniform(0.012, 0.030), water)
    droplets.append(d)
ripples = []
for i in range(3):
    r = torus((BX, BY+0.08, WATER_Z+0.008), 0.20, 0.010, water)
    r.scale = (1, 1, 0.4); ripples.append(r)
# single drip that forms/falls while valve is closed
drip = sphere((MOUTH[0], MOUTH[1]+0.02, MOUTH[2]-0.06), 0.045, water, scale=(0.8, 0.8, 1.15))

# ---------- extra realism detail ----------
ptfe = pbr('ptfe', (0.94,0.94,0.92), (0.82,0.82,0.80), rough=0.75, nscale=20, bump=0.2)
mineral = pbr('mineral_crust', (0.78,0.80,0.72), (0.45,0.62,0.52), rough=0.95, nscale=16, bump=0.4)
for x in (-0.88, 0.18):   # PTFE tape wraps at valve threads
    torus((x, PIPE_Y, PIPE_Z), PR+0.012, 0.030, ptfe, rot=(0, math.radians(90), 0))
torus((VX, PIPE_Y-0.60, PIPE_Z), 0.085, 0.030, mineral, rot=(math.radians(90), 0, 0))
torus((2.05, PIPE_Y, -0.20), PR+0.010, 0.032, mineral)
for zz, rr in [(FLOOR_Z+0.30, 0.505), (FLOOR_Z+0.58, 0.545)]:   # bucket ribs
    torus((BX, BY, zz), rr, 0.018, bucket_m)
for x in (-2.2, 0.4, 3.0):   # floor expansion joints
    box((x, -1.6, FLOOR_Z+0.004), (0.025, 4.6, 0.008), darksteel)
# water-heater tank hinted far left background (blurred depth)
cyl((-3.55, 0.05, 0.35), 0.78, 3.4, pbr('heater', (0.52,0.54,0.55), (0.40,0.42,0.43),
    rough=0.55, metal=0.6, nscale=4, bump=0.08), verts=48)
torus((-3.55, 0.05, 1.55), 0.79, 0.03, darksteel)
tube_between((-3.55, 0.05, 2.05), (-3.55, 0.05, 2.9), 0.16, steel)
# scattered grit / small stones on floor
for i in range(46):
    gx, gy = random.uniform(-3.4, 3.4), random.uniform(-2.6, 0.2)
    sphere((gx, gy, FLOOR_Z+0.012), random.uniform(0.012, 0.035), concrete,
           scale=(1, 1, 0.55))

# ---------- lights ----------
def area(loc, energy, size, color, look):
    ld = bpy.data.lights.new('A', 'AREA'); ld.energy = energy
    ld.shape = 'RECTANGLE'; ld.size = size; ld.size_y = size*0.62; ld.color = color
    o = bpy.data.objects.new('A', ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
def point(loc, energy, color, radius=0.12):
    ld = bpy.data.lights.new('P', 'POINT'); ld.energy = energy; ld.color = color
    ld.shadow_soft_size = radius
    o = bpy.data.objects.new('P', ld); sc.collection.objects.link(o); o.location = loc
    return o
area((-4.2, -3.6, 3.4), 850, 5.5, (0.82, 0.90, 1.0), (-0.2, 0, 0.2))   # cool window key
area((4.6, -3.2, 2.2), 280, 4.5, (1.0, 0.93, 0.84), (0.6, 0, 0))        # warm fill
area((0.2, -4.5, 4.6), 420, 6.0, (1, 0.97, 0.92), (0, 0.2, -0.2))      # top softbox
point((-2.7, -1.5, 1.9), 26, (1.0, 0.78, 0.52), 0.18)                   # caged work lamp
# visible caged lamp
curve_tube([(-2.7, -1.5, 3.1), (-2.7, -1.5, 2.12)], 0.018, rubber)
cyl((-2.7, -1.5, 2.05), 0.09, 0.14, darksteel)
bulb_m = bpy.data.materials.new('bulb'); bulb_m.use_nodes = True
bnt = bulb_m.node_tree; bnt.nodes.clear()
bo = bnt.nodes.new('ShaderNodeOutputMaterial'); be = bnt.nodes.new('ShaderNodeEmission')
be.inputs['Color'].default_value = (1, 0.76, 0.48, 1); be.inputs['Strength'].default_value = 14
bnt.links.new(be.outputs[0], bo.inputs[0])
sphere((-2.7, -1.5, 1.88), 0.105, bulb_m)
for i in range(4):
    a = i/4*math.tau
    curve_tube([(-2.7+0.10*math.cos(a), -1.5+0.10*math.sin(a), 2.02),
                (-2.7+0.17*math.cos(a), -1.5+0.17*math.sin(a), 1.86),
                (-2.7+0.08*math.cos(a), -1.5+0.08*math.sin(a), 1.72)], 0.010, darksteel)
torus((-2.7, -1.5, 1.86), 0.175, 0.011, darksteel)

# ---------- camera ----------
cam_data = bpy.data.cameras.new('Cam'); cam_data.lens = 50
cam_data.dof.use_dof = True; cam_data.dof.aperture_fstop = 4.0
cam = bpy.data.objects.new('Cam', cam_data); sc.collection.objects.link(cam)
sc.camera = cam
target = empty((0.30, -0.1, -0.02), 'target')
con = cam.constraints.new('TRACK_TO'); con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
cam_data.dof.focus_object = wheel

# ---------- animation ----------
def smooth(a, b, f):
    t = min(1, max(0, (f-a)/(b-a))); return t*t*(3-2*t)
def flow_at(f):
    if f <= 30: return 1.0
    if f <= 75: return 1.0 - smooth(30, 75, f)
    if f <= 105: return 0.0
    if f <= 150: return smooth(105, 150, f)
    return 1.0
def wheel_at(f):   # radians about Y: close 1.5 turns, reopen
    if f <= 30: return 0.0
    if f <= 75: return -math.tau*1.5*smooth(30, 75, f)
    if f <= 105: return -math.tau*1.5
    if f <= 150: return -math.tau*1.5*(1-smooth(105, 150, f))
    return 0.0

for f in range(1, 181):
    fl = flow_at(f)
    wheel.rotation_euler = (0, wheel_at(f), 0)
    wheel.keyframe_insert('rotation_euler', frame=f)
    # downstream pressure: needle swings down as flow dies
    needle.rotation_euler = (0, math.radians(-38 + 88*(1-fl) - 88), 0)
    needle.rotation_euler = (0, math.radians(50 - 95*fl), 0)
    needle.keyframe_insert('rotation_euler', frame=f)
    # stream thickness/length + slight wobble
    r = math.sqrt(fl) if fl > 0.004 else 0.001
    stream.scale = (r, r, 0.25 + 0.75*min(1, fl*2.2))
    stream.location = (MOUTH[0] + 0.006*math.sin(f*0.9)*fl,
                       MOUTH[1]+0.06, MOUTH[2]-0.02)
    stream.keyframe_insert('scale', frame=f)
    stream.keyframe_insert('location', frame=f)
    s = max(fl, 0.001)
    splash.scale = (1.3*s, 1.1*s, 0.35*s)
    splash.keyframe_insert('scale', frame=f)
    # bucket water micro-rise while flowing
    bwater.location.z = WATER_Z + 0.012*smooth(1, 180, f)
    bwater.keyframe_insert('location', frame=f)
    # drip cycle while closed (frames 78..104): grow, fall, splash-less
    if 76 <= f <= 106:
        t = (f-76)/30.0
        if t < 0.55:
            g = t/0.55
            drip.scale = (0.3+0.5*g, 0.3+0.5*g, 0.4+0.85*g)
            drip.location = (MOUTH[0], MOUTH[1]+0.02, MOUTH[2]-0.05-0.05*g)
        else:
            u = (t-0.55)/0.45
            drip.scale = (0.8, 0.8, 1.25)
            drip.location = (MOUTH[0], MOUTH[1]+0.05,
                             MOUTH[2]-0.10 - (MOUTH[2]-0.10-WATER_Z)*u*u)
    else:
        drip.scale = (0.001, 0.001, 0.001)
    drip.keyframe_insert('scale', frame=f)
    drip.keyframe_insert('location', frame=f)

# droplets ballistic loops (period 22f), scaled by flow at that frame
for i, d in enumerate(droplets):
    rng = random.Random(100+i)
    ang = rng.uniform(0, math.tau); rad = rng.uniform(0.10, 0.42)
    hgt = rng.uniform(0.10, 0.34); phase = rng.uniform(0, 22)
    base = d.scale.x
    for f in range(1, 181, 2):
        t = ((f+phase) % 22)/22.0
        fl = flow_at(f)
        d.location = (BX+0.02+rad*t*math.cos(ang), BY+0.10+rad*t*math.sin(ang)*0.8,
                      WATER_Z + hgt*4*t*(1-t))
        s = max(fl, 0.001)*(1-t*0.4)
        d.scale = (s, s, s*1.25)
        d.keyframe_insert('location', frame=f)
        d.keyframe_insert('scale', frame=f)
# ripples expand/fade by scale, only while flowing
for i, r in enumerate(ripples):
    for f in range(1, 181, 3):
        t = ((f + i*16) % 48)/48.0
        fl = flow_at(f)
        s = (0.35 + 2.1*t) * max(fl, 0.001)
        r.scale = (s, s, 0.4)
        r.keyframe_insert('scale', frame=f)
# camera slow dolly-in + slight arc
for f, loc in [(1, (-1.05, -6.6, 1.02)), (90, (-0.45, -6.05, 0.72)),
               (180, (0.0, -6.05, 0.60))]:
    cam.location = loc; cam.keyframe_insert('location', frame=f)

if MODE == 'still':
    sc.frame_set(FRAME)
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print('STILL_DONE', OUT, FRAME)
else:
    sc.frame_start = FRAME
    sc.frame_end = int(argv[5]) if len(argv) > 5 else 180
    os.makedirs(OUT, exist_ok=True)
    sc.render.filepath = os.path.join(OUT, 'f_')
    bpy.ops.render.render(animation=True)
    print('ANIM_DONE', OUT)
