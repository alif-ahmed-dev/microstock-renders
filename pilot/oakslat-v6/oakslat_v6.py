import bpy, math, os, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
out = argv[0] if argv else 'out'
samples = int(argv[1]) if len(argv) > 1 else 192
res_pct = int(argv[2]) if len(argv) > 2 else 100
os.makedirs(out, exist_ok=True)
random.seed(23)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# Wall front plane y=-0.01, camera at -y. Plaster copy left, oak slat hero right.

def principled(name, color, rough=0.6, metallic=0.0):
    d = bpy.data.materials.new(name); d.use_nodes = True
    b = d.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    return d, b

def node(nt, typ, **kw):
    n = nt.nodes.new(typ)
    for k, v in kw.items():
        setattr(n, k, v)
    return n

def link(nt, a, ao, b, bi):
    nt.links.new(a.outputs[ao], b.inputs[bi])

def fine_bump(d, scale, strength, dist):
    nt = d.node_tree; b = nt.nodes['Principled BSDF']
    tc = node(nt, 'ShaderNodeTexCoord')
    nz = node(nt, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 5
    nz.inputs['Roughness'].default_value = 0.8
    link(nt, tc, 'Object', nz, 'Vector')
    bp = node(nt, 'ShaderNodeBump')
    bp.inputs['Strength'].default_value = strength
    bp.inputs['Distance'].default_value = dist
    link(nt, nz, 'Fac', bp, 'Height')
    link(nt, bp, 'Normal', b, 'Normal')
    return nz

# ---------------------------------------------------------------- oak (slats)
# Cathedral wave + long pore streaks; per-object random grain offset, tint
# (with dark/light extremes so neighbours visibly differ) and roughness.
def oak_material(name, map_scale, wave_scale, pore_scale, ramp_cols,
                 tint_stops, rough_lo, rough_hi, coat=0.0):
    d, b = principled(name, (0.4, 0.28, 0.16), 0.45)
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.28
    nt = d.node_tree
    oi = node(nt, 'ShaderNodeObjectInfo')
    tc = node(nt, 'ShaderNodeTexCoord')
    # random -> grain offset (x and along-grain), bands never repeat per piece
    mul_a = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
    mul_a.inputs[1].default_value = 3.1; mul_a.inputs[2].default_value = -1.55
    mul_b = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
    mul_b.inputs[1].default_value = 1.9; mul_b.inputs[2].default_value = -0.95
    comb = node(nt, 'ShaderNodeCombineXYZ')
    link(nt, oi, 'Random', mul_a, 0); link(nt, mul_a, 0, comb, 'Z')
    link(nt, oi, 'Random', mul_b, 0); link(nt, mul_b, 0, comb, 'X')
    comb.inputs['Y'].default_value = 0.0
    # cathedral bands across the piece, distorted by noise detail
    mp = node(nt, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = map_scale
    link(nt, tc, 'Object', mp, 'Vector'); link(nt, comb, 'Vector', mp, 'Location')
    wv = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X')
    wv.inputs['Scale'].default_value = wave_scale
    wv.inputs['Distortion'].default_value = 4.5
    wv.inputs['Detail'].default_value = 5.0
    wv.inputs['Detail Scale'].default_value = 1.6
    link(nt, mp, 'Vector', wv, 'Vector')
    # fine pore streaks running along grain
    mp2 = node(nt, 'ShaderNodeMapping')
    mp2.inputs['Scale'].default_value = pore_scale
    link(nt, tc, 'Object', mp2, 'Vector'); link(nt, comb, 'Vector', mp2, 'Location')
    nz = node(nt, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 3.0
    nz.inputs['Detail'].default_value = 7
    nz.inputs['Roughness'].default_value = 0.85
    link(nt, mp2, 'Vector', nz, 'Vector')
    mixf = node(nt, 'ShaderNodeMix', data_type='FLOAT')
    mixf.inputs[0].default_value = 0.34
    link(nt, wv, 'Fac', mixf, 2); link(nt, nz, 'Fac', mixf, 3)
    ramp = node(nt, 'ShaderNodeValToRGB')
    els = ramp.color_ramp.elements
    els[0].position = ramp_cols[0][0]; els[0].color = (*ramp_cols[0][1], 1)
    els[1].position = ramp_cols[-1][0]; els[1].color = (*ramp_cols[-1][1], 1)
    for pos, col in ramp_cols[1:-1]:
        e = els.new(pos); e.color = (*col, 1)
    link(nt, mixf, 0, ramp, 'Fac')
    # per-piece tint with extremes
    gr = node(nt, 'ShaderNodeValToRGB')
    gels = gr.color_ramp.elements
    gels[0].position = tint_stops[0][0]; gels[0].color = (*tint_stops[0][1], 1)
    gels[1].position = tint_stops[-1][0]; gels[1].color = (*tint_stops[-1][1], 1)
    for pos, col in tint_stops[1:-1]:
        e = gels.new(pos); e.color = (*col, 1)
    link(nt, oi, 'Random', gr, 'Fac')
    mix = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
    mix.inputs[0].default_value = 1
    link(nt, ramp, 'Color', mix, 6); link(nt, gr, 'Color', mix, 7)
    link(nt, mix, 2, b, 'Base Color')
    # roughness from grain + per-piece shift
    mr = node(nt, 'ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.12; mr.inputs['From Max'].default_value = 0.88
    mr.inputs['To Min'].default_value = rough_lo; mr.inputs['To Max'].default_value = rough_hi
    link(nt, mixf, 0, mr, 'Value')
    rsh = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
    rsh.inputs[1].default_value = 0.16; rsh.inputs[2].default_value = -0.08
    link(nt, oi, 'Random', rsh, 0)
    radd = node(nt, 'ShaderNodeMath', operation='ADD')
    link(nt, mr, 'Result', radd, 0); link(nt, rsh, 0, radd, 1)
    link(nt, radd, 0, b, 'Roughness')
    bp = node(nt, 'ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.85
    bp.inputs['Distance'].default_value = 0.0006
    link(nt, mixf, 0, bp, 'Height'); link(nt, bp, 'Normal', b, 'Normal')
    return d

# natural oak, desaturated vs v5 orange; deep cathedral contrast
oak = oak_material(
    'oak', (40, 40, 0.75), 2.9, (300, 300, 1.5),
    [(0.03, (0.010, 0.005, 0.002)), (0.34, (0.070, 0.041, 0.020)),
     (0.60, (0.21, 0.135, 0.077)), (0.94, (0.46, 0.33, 0.21))],
    [(0.0, (0.50, 0.43, 0.36)), (0.30, (0.86, 0.80, 0.72)),
     (0.68, (1.08, 1.01, 0.92)), (1.0, (1.32, 1.19, 1.02))],
    0.32, 0.56)

# floor oak: grain along plank length (local y), satin coat
floor_m = oak_material(
    'floorOak', (16, 0.55, 1), 2.4, (200, 2.0, 1),
    [(0.05, (0.022, 0.013, 0.006)), (0.34, (0.12, 0.075, 0.040)),
     (0.64, (0.28, 0.185, 0.11)), (0.95, (0.48, 0.355, 0.23))],
    [(0.0, (0.62, 0.55, 0.47)), (0.35, (0.92, 0.86, 0.78)),
     (0.7, (1.06, 0.99, 0.92)), (1.0, (1.18, 1.08, 0.94))],
    0.30, 0.46, coat=0.30)

# ---------------------------------------------------------------- plaster
plaster, pb = principled('plaster', (0.55, 0.49, 0.41), 0.9)
nt = plaster.node_tree
tc = node(nt, 'ShaderNodeTexCoord')
broad = node(nt, 'ShaderNodeTexNoise')
broad.inputs['Scale'].default_value = 2.6; broad.inputs['Detail'].default_value = 6
link(nt, tc, 'Object', broad, 'Vector')
pr = node(nt, 'ShaderNodeValToRGB')
pr.color_ramp.elements[0].color = (0.23, 0.19, 0.145, 1)
pr.color_ramp.elements[1].color = (0.47, 0.42, 0.34, 1)
link(nt, broad, 'Fac', pr, 'Fac'); link(nt, pr, 'Color', pb, 'Base Color')
fine_bump(plaster, 420, 0.55, 0.00035)

# panel field: same plaster family, a touch warmer/deeper so copy side has depth
field, fb = principled('panelField', (0.52, 0.45, 0.37), 0.9)
nt = field.node_tree
tc = node(nt, 'ShaderNodeTexCoord')
broad = node(nt, 'ShaderNodeTexNoise')
broad.inputs['Scale'].default_value = 1.3; broad.inputs['Detail'].default_value = 4
link(nt, tc, 'Object', broad, 'Vector')
pr = node(nt, 'ShaderNodeValToRGB')
pr.color_ramp.elements[0].color = (0.215, 0.18, 0.135, 1)
pr.color_ramp.elements[1].color = (0.37, 0.32, 0.255, 1)
link(nt, broad, 'Fac', pr, 'Fac'); link(nt, pr, 'Color', fb, 'Base Color')
fine_bump(field, 420, 0.55, 0.00035)

# painted wood (moulding/skirting/cornice): satin, slightly lighter than plaster
paint, _ = principled('paintedWood', (0.425, 0.39, 0.34), 0.50)
fine_bump(paint, 520, 0.10, 0.00035)

felt, _ = principled('felt', (0.040, 0.038, 0.036), 0.98)
fine_bump(felt, 900, 0.5, 0.0004)
shadowgap, _ = principled('shadowGap', (0.15, 0.135, 0.12), 0.95)
fine_bump(shadowgap, 700, 0.3, 0.0003)
brass, _ = principled('brass', (0.42, 0.28, 0.10), 0.32, 1.0)
fine_bump(brass, 600, 0.03, 0.0002)
ceil_m, _ = principled('ceiling', (0.78, 0.75, 0.70), 0.95)
fine_bump(ceil_m, 650, 0.2, 0.00025)
subfloor, _ = principled('subfloor', (0.030, 0.024, 0.018), 0.95)

# ---------------------------------------------------------------- geometry
def box(name, loc, dim, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))
    o = bpy.context.object; o.name = name
    o.dimensions = dim
    bpy.ops.object.transform_apply(scale=True)
    o.location = loc
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 3
        o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    o.data.materials.append(material)
    return o

def mesh_obj(name, verts, faces, material, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    me.materials.append(material)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return o

# Panel moulding: ONE stepped profile, mitered corners (each side its own
# strip, corner vertices duplicated -> sharp mitre line, smooth profile).
# profile: (inset from outer edge, proud of wall front) in metres
PROFILE = [(0.000, 0.001), (0.004, 0.008), (0.009, 0.014), (0.015, 0.017),
           (0.021, 0.013), (0.027, 0.009), (0.034, 0.008), (0.041, 0.011),
           (0.047, 0.016), (0.053, 0.018), (0.060, 0.012), (0.068, 0.004),
           (0.072, 0.001)]
WALL_Y = -0.01

def panel_moulding(name, cx, z_bot, z_top, half_w):
    x0, x1 = cx - half_w, cx + half_w
    # sides: (start corner, end corner, inward normal) in XZ
    sides = [((x0, z_top), (x1, z_top), (0, -1)),    # top
             ((x1, z_top), (x1, z_bot), (-1, 0)),    # right
             ((x1, z_bot), (x0, z_bot), (0, 1)),     # bottom
             ((x0, z_bot), (x0, z_top), (1, 0))]     # left
    verts, faces = [], []
    for (ax, az), (bx, bz), (nx, nz) in sides:
        tx, tz = bx - ax, bz - az
        L = math.hypot(tx, tz); tx, tz = tx / L, tz / L
        base = len(verts)
        for inset, proud in PROFILE:
            y = WALL_Y - proud
            verts.append((ax + nx * inset + tx * inset, y, az + nz * inset + tz * inset))
            verts.append((bx + nx * inset - tx * inset, y, bz + nz * inset - tz * inset))
        for i in range(len(PROFILE) - 1):
            a = base + 2 * i
            faces.append((a, a + 1, a + 3, a + 2))
    return mesh_obj(name, verts, faces, paint)

def extrude_x(name, profile_zy, x0, x1, material):
    """Profile (z, y) extruded along x — skirting / cornice."""
    verts, faces = [], []
    for z, y in profile_zy:
        verts.append((x0, y, z)); verts.append((x1, y, z))
    for i in range(len(profile_zy) - 1):
        a = 2 * i
        faces.append((a, a + 2, a + 3, a + 1))
    return mesh_obj(name, verts, faces, material)

# walls: plaster left, felt backing right — both run past frame edges
box('plasterWall', (-1.95, 0.01, 1.35), (3.3, 0.04, 2.9), plaster)
box('feltBacking', (1.45, 0.0, 1.35), (3.6, 0.024, 2.9), felt)

# slats: 38mm wide, 16mm groove, 22mm deep, bevelled; z 0.145..2.50
SLAT_X0, SLAT_X1 = -0.42, 3.25
x, i = SLAT_X0, 0
while x + 0.038 <= SLAT_X1:
    box(f'slat{i}', (x + 0.019, -0.026, 1.3225), (0.038, 0.022, 2.355), oak, bevel=0.0018)
    x += 0.054; i += 1
print('slats', i)
# oak end jamb + brass inlay at the plaster/panel junction
box('panelJamb', (-0.455, -0.025, 1.3225), (0.030, 0.024, 2.355), oak, bevel=0.0015)
box('brassInlay', (-0.478, -0.030, 1.3225), (0.009, 0.028, 2.355), brass, bevel=0.0008)
# top + bottom oak rails, proud like slats; shadow gap above top rail
box('topRail', (1.45, -0.026, 2.5175), (3.7, 0.022, 0.035), oak, bevel=0.0015)
box('bottomRail', (1.45, -0.026, 0.1325), (3.7, 0.022, 0.025), oak, bevel=0.0015)
box('topShadowGap', (1.45, -0.011, 2.55), (3.7, 0.004, 0.030), shadowgap)

# cornice across full width + ceiling soffit (thin strip in frame)
extrude_x('cornice', [(2.565, -0.010), (2.565, -0.030), (2.580, -0.038),
                      (2.595, -0.040), (2.610, -0.034), (2.625, -0.028),
                      (2.640, -0.010)], -3.6, 3.6, paint)
_c = box('ceiling', (0.0, -1.6, 2.665), (7.4, 3.4, 0.05), ceil_m)
_c.visible_shadow = False

# two stacked panel mouldings on copy side, fielded panel inside each
for nm, zb, zt in [('upper', 1.02, 2.24), ('lower', 0.30, 0.86)]:
    panel_moulding(f'mould_{nm}', -1.42, zb, zt, 0.60)
    fh = (zt - zb) - 0.13
    box(f'field_{nm}', (-1.42, -0.013, (zb + zt) / 2), (1.07, 0.014, fh), field, bevel=0.006)

# profiled skirting full width, contact shadow at floor line
extrude_x('skirting', [(0.0, -0.034), (0.070, -0.034), (0.082, -0.030),
                       (0.094, -0.032), (0.106, -0.024), (0.116, -0.015),
                       (0.122, -0.010)],
          -3.6, 3.6, paint)
box('floorShadowGap', (0.0, -0.033, 0.003), (7.4, 0.004, 0.006), felt)

# floor: individual planks, staggered joints, 2mm gaps over dark subfloor
box('subfloor', (0.0, -1.7, -0.008), (7.4, 3.6, 0.008), subfloor)
px, pi = -3.3, 0
while px < 3.3:
    y = -3.3 + (pi % 3) * 0.55
    while y < 0.0:
        ln = random.uniform(1.15, 1.9)
        y1 = y + ln
        if y1 > -0.55:
            y1 = 0.0
        if y1 - y > 0.25:
            box(f'plank{pi}_{int(-y*10)}', (px + 0.094, (y + y1) / 2, -0.009),
                (0.186, y1 - y - 0.003, 0.018), floor_m, bevel=0.0012)
        y = y1
    px += 0.19; pi += 1
print('plank columns', pi)

# ---------------------------------------------------------------- light
def light(name, typ, loc, energy, color, size=None):
    d = bpy.data.lights.new(name, typ); d.energy = energy; d.color = color
    if size:
        d.shape = 'RECTANGLE'; d.size = size[0]; d.size_y = size[1]
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    return o

def point_at(o, t):
    o.rotation_euler = (Vector(t) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()

# raking window daylight from front-left, aimed across slat hero
win = light('window', 'AREA', (-2.90, -2.05, 2.50), 235, (1.0, 0.93, 0.83), size=(1.9, 2.6))
point_at(win, (0.95, 0, 0.95))
# sun bite from same side: groove + moulding contact shadows
sun = light('sun', 'SUN', (-4.2, -1.9, 3.5), 4.4, (1.0, 0.87, 0.70))
sun.data.angle = math.radians(2.6)
point_at(sun, (0.6, 0, 0.7))
# cool soft fill from front-right, low — lifts groove blacks, no flattening
fil = light('fill', 'AREA', (2.6, -3.0, 1.7), 25, (0.92, 0.95, 1.0), size=(2.2, 2.0))
point_at(fil, (0.1, 0, 1.25))
# gentle ceiling bounce so top shadow gap reads warm grey, not black line
bnc = light('bounce', 'AREA', (0.4, -1.7, 2.55), 40, (1.0, 0.94, 0.86), size=(3.2, 1.2))
point_at(bnc, (0.4, 0, 2.45))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.70, 0.67, 0.61, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.02

# ---------------------------------------------------------------- camera
cam = bpy.data.cameras.new('cam'); cam.lens = 32
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
co.location = (-0.72, -4.75, 1.40)
point_at(co, (0.18, 0, 1.22))

sc.render.engine = 'CYCLES'
sc.cycles.samples = samples
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.01
sc.cycles.adaptive_min_samples = 24
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 4
sc.cycles.glossy_bounces = 4
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.render.resolution_percentage = res_pct
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = -0.22
sc.render.filepath = os.path.join(out, 'still_oakslat_v6_preview.png')
bpy.ops.render.render(write_still=True)
print('DONE')
