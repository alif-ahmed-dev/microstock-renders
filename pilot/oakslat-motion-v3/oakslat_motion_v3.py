import bpy, math, os, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
mode = argv[0] if argv else 'anim'
out = argv[1] if len(argv) > 1 else 'out'
start = int(argv[2]) if len(argv) > 2 else 0
samples = int(argv[3]) if len(argv) > 3 else 48
res = int(argv[4]) if len(argv) > 4 else 1920
end = int(argv[5]) if len(argv) > 5 else start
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
                 tint_stops, rough_lo, rough_hi, coat=0.0, grain_mix=0.34, bump_dist=0.0009,
                 rough_spread=0.16, off_a=3.1, off_b=1.9, wave_dist=4.5):
    d, b = principled(name, (0.4, 0.28, 0.16), 0.45)
    b.inputs['Specular IOR Level'].default_value = 0.38  # v10: tame pale pore sheen streaks (specular alignment) without dulling diffuse
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.28
    nt = d.node_tree
    oi = node(nt, 'ShaderNodeObjectInfo')
    tc = node(nt, 'ShaderNodeTexCoord')
    # v10: decorrelated per-piece randoms. v9 drove Z offset, X offset, tint
    # and roughness all from the one ObjectInfo Random, so pieces with a
    # similar tint also shared grain position -> repetition at 100% zoom.
    # fract(r*k+c) hashes give each channel its own independent value.
    def hash01(k, c):
        m = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
        m.inputs[1].default_value = k; m.inputs[2].default_value = c
        link(nt, oi, 'Random', m, 0)
        f = node(nt, 'ShaderNodeMath', operation='FRACT')
        link(nt, m, 0, f, 0)
        return f
    hz = hash01(7.13, 0.37)   # along-grain (Z) offset
    hx = hash01(3.71, 0.11)   # across-grain (X) offset
    hw = hash01(5.97, 0.53)   # wave scale
    hb = hash01(9.31, 0.71)   # pore bump depth
    # random -> grain offset (x and along-grain), bands never repeat per piece
    mul_a = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
    mul_a.inputs[1].default_value = off_a; mul_a.inputs[2].default_value = -off_a/2
    mul_b = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
    mul_b.inputs[1].default_value = off_b; mul_b.inputs[2].default_value = -off_b/2
    comb = node(nt, 'ShaderNodeCombineXYZ')
    link(nt, hz, 0, mul_a, 0); link(nt, mul_a, 0, comb, 'Z')
    link(nt, hx, 0, mul_b, 0); link(nt, mul_b, 0, comb, 'X')
    comb.inputs['Y'].default_value = 0.0
    # cathedral bands across the piece, distorted by noise detail
    mp = node(nt, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = map_scale
    link(nt, tc, 'Object', mp, 'Vector'); link(nt, comb, 'Vector', mp, 'Location')
    wv = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X')
    # v10: per-piece wave scale +-15% so cathedral band spacing differs per slat
    wsc = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
    wsc.inputs[1].default_value = wave_scale * 0.30
    wsc.inputs[2].default_value = wave_scale * 0.85
    link(nt, hw, 0, wsc, 0); link(nt, wsc, 0, wv, 'Scale')
    wv.inputs['Distortion'].default_value = wave_dist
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
    mixf.inputs[0].default_value = grain_mix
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
    rsh.inputs[1].default_value = rough_spread; rsh.inputs[2].default_value = -rough_spread/2
    link(nt, oi, 'Random', rsh, 0)
    radd = node(nt, 'ShaderNodeMath', operation='ADD')
    link(nt, mr, 'Result', radd, 0); link(nt, rsh, 0, radd, 1)
    link(nt, radd, 0, b, 'Roughness')
    bp = node(nt, 'ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.85
    # v10: pore depth varies per piece (0.65x..1.35x of bump_dist, mean =
    # bump_dist) instead of uniform depth on every slat
    bdist = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
    bdist.inputs[1].default_value = bump_dist * 0.70
    bdist.inputs[2].default_value = bump_dist * 0.65
    link(nt, hb, 0, bdist, 0); link(nt, bdist, 0, bp, 'Distance')
    link(nt, mixf, 0, bp, 'Height'); link(nt, bp, 'Normal', b, 'Normal')
    return d

# natural oak, desaturated vs v5 orange; deep cathedral contrast
oak = oak_material(
    'oak', (40, 40, 0.75), 2.9, (300, 300, 1.5),
    [(0.03, (0.010, 0.005, 0.002)), (0.34, (0.070, 0.041, 0.020)),
     (0.60, (0.21, 0.135, 0.077)), (0.94, (0.46, 0.33, 0.21))],
    [(0.0, (0.34, 0.28, 0.22)), (0.30, (0.76, 0.68, 0.60)),
     (0.68, (1.16, 1.09, 0.98)), (1.0, (1.50, 1.35, 1.14))],  # v2 wider per-slat value spread
    0.32, 0.62, grain_mix=0.34, bump_dist=0.0030, rough_spread=0.30,  # v2 pore bump up
    off_a=11.0, off_b=7.0, wave_dist=6.0)  # v10: stronger Z/X offsets; mean bump down + rough floor up so pore sheen streaks do not worsen

# end-trim oak: narrow mid tint so the left seam transition is controlled,
# never a random dark slat against plaster
trim = oak_material(
    'oakTrim', (40, 40, 0.75), 2.9, (300, 300, 1.5),
    [(0.03, (0.010, 0.005, 0.002)), (0.34, (0.070, 0.041, 0.020)),
     (0.60, (0.21, 0.135, 0.077)), (0.94, (0.46, 0.33, 0.21))],
    [(0.0, (0.84, 0.79, 0.72)), (1.0, (1.04, 0.99, 0.92))],
    0.38, 0.50, grain_mix=0.24, bump_dist=0.0020, rough_spread=0.10,
    off_a=9.0, off_b=6.0)

# floor oak: grain along plank length (local y), satin coat
floor_m = oak_material(
    'floorOak', (16, 0.55, 1), 2.4, (200, 2.0, 1),
    [(0.05, (0.022, 0.013, 0.006)), (0.34, (0.12, 0.075, 0.040)),
     (0.64, (0.28, 0.185, 0.11)), (0.95, (0.48, 0.355, 0.23))],
    [(0.0, (0.55, 0.48, 0.41)), (0.35, (0.90, 0.83, 0.75)),
     (0.7, (1.08, 1.01, 0.93)), (1.0, (1.24, 1.13, 0.98))],
    0.30, 0.50, coat=0.30, rough_spread=0.28, off_a=4.4, off_b=2.8)  # v10: wider floor roughness variation

# ---------------------------------------------------------------- plaster
plaster, pb = principled('plaster', (0.55, 0.49, 0.41), 0.9)
nt = plaster.node_tree
tc = node(nt, 'ShaderNodeTexCoord')
broad = node(nt, 'ShaderNodeTexNoise')
broad.inputs['Scale'].default_value = 2.6; broad.inputs['Detail'].default_value = 6
link(nt, tc, 'Object', broad, 'Vector')
pr = node(nt, 'ShaderNodeValToRGB')
pr.color_ramp.elements[0].color = (0.205, 0.168, 0.126, 1)
pr.color_ramp.elements[1].color = (0.485, 0.435, 0.355, 1)
link(nt, broad, 'Fac', pr, 'Fac'); link(nt, pr, 'Color', pb, 'Base Color')
fine_bump(plaster, 320, 0.75, 0.00035)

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
fine_bump(field, 320, 0.75, 0.00035)

# painted wood (moulding/skirting/cornice): satin, slightly lighter than plaster
paint, _ = principled('paintedWood', (0.385, 0.352, 0.305), 0.58)
fine_bump(paint, 520, 0.10, 0.00035)

felt, _ = principled('felt', (0.078, 0.066, 0.054), 0.98)
fine_bump(felt, 900, 0.5, 0.0004)
shadowgap, _ = principled('shadowGap', (0.23, 0.21, 0.185), 0.95)
fine_bump(shadowgap, 700, 0.3, 0.0003)
brass, _ = principled('brass', (0.56, 0.39, 0.17), 0.42, 1.0)
fine_bump(brass, 600, 0.03, 0.0002)
ceil_m, _ = principled('ceiling', (0.66, 0.63, 0.58), 0.95)
fine_bump(ceil_m, 650, 0.2, 0.00025)
subfloor, _ = principled('subfloor', (0.030, 0.024, 0.018), 0.95)
floorcontact, _ = principled('floorContact', (0.004, 0.003, 0.0025), 1.0)  # v10 darker for crisp contact line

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
        o.modifiers.new('wn', 'WEIGHTED_NORMAL')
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
box('feltBacking', (1.38, 0.0, 1.35), (3.74, 0.024, 2.9), felt)

# slats: 38mm wide, 16mm groove, 22mm deep, bevelled; z 0.130..2.520 (v7 flush)
SLAT_X0, SLAT_X1 = -0.42, 3.25
x, i = SLAT_X0, 0
while x + 0.038 <= SLAT_X1:
    box(f'slat{i}', (x + 0.019, -0.026, 1.325), (0.038, 0.022, 2.390), oak, bevel=0.0018)
    x += 0.054; i += 1
print('slats', i)
# oak end jamb + brass inlay at the plaster/panel junction
box('panelJamb', (-0.455, -0.025, 1.3125), (0.030, 0.024, 2.415), trim, bevel=0.0030)  # v10: z 0.105..2.520, top flush with topRail BOTTOM (0.000 gap). v9 jamb ran to 2.555 overlapping topRail z2.520..2.555 with front faces 0.5mm apart at the left corner = faint notch step
box('brassInlay', (-0.478, -0.030, 1.325), (0.006, 0.028, 2.390), brass, bevel=0.0012)  # between rails; full-height brass end read as black square in cornice shadow (test QC)
# top + bottom oak rails, proud like slats; shadow gap above top rail
box('topRail', (1.4095, -0.0265, 2.5375), (3.781, 0.022, 0.035), oak, bevel=0.0015)  # x from -0.481 flush brass outer edge, covers jamb top
box('bottomRail', (1.405, -0.0265, 0.1175), (3.79, 0.022, 0.025), oak, bevel=0.0015)  # z 0.105..0.130, sits on skirting top lip
box('topShadowGap', (1.4095, -0.020, 2.560), (3.781, 0.018, 0.010), shadowgap)  # v10 flush shadow-gap rail: z 2.555..2.565 (0.000 gap to topRail top and cornice underside), x from -0.481 flush brass outer edge, front y=-0.029 only 8.5mm recessed behind rail front -0.0375 (v9 front -0.013, 24.5mm deep = dark notch band ending abruptly at plaster), back y=-0.011 overlaps felt front -0.012, 0 gap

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
box('floorShadowGap', (0.0, -0.032, 0.004), (7.4, 0.010, 0.008), floorcontact)  # v10 tightened contact AO
# v2: soft gradient contact-shadow strip on floor along skirting (grounds
# baseboard; alpha 0.42 at skirting face fading to 0 at 85mm out, no hard edge)
_ao, _aob = principled('floorAO', (0.012, 0.009, 0.007), 1.0)
_nt = _ao.node_tree
_tc = node(_nt, 'ShaderNodeTexCoord'); _sep = node(_nt, 'ShaderNodeSeparateXYZ')
link(_nt, _tc, 'Object', _sep, 'Vector')
_mr = node(_nt, 'ShaderNodeMapRange')
_mr.inputs['From Min'].default_value = -0.035; _mr.inputs['From Max'].default_value = 0.035
_mr.inputs['To Min'].default_value = 0.0; _mr.inputs['To Max'].default_value = 0.58
link(_nt, _sep, 'Y', _mr, 'Value'); link(_nt, _mr, 'Result', _aob, 'Alpha')
_ao_strip = box('floorAOStrip', (0.0, -0.069, 0.0007), (7.4, 0.070, 0.0014), _ao)
_ao_strip.visible_shadow = False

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
                (0.186, y1 - y - 0.003, 0.018), floor_m, bevel=0.0018)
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
win = light('window', 'AREA', (-2.85, -2.90, 2.35), 225, (1.0, 0.93, 0.83), size=(1.0, 1.7))
point_at(win, (0.35, 0, 1.05))  # ~43deg from wall normal
# sun bite from same side: groove + moulding contact shadows
sun = light('sun', 'SUN', (-4.2, -1.9, 3.5), 6.0, (1.0, 0.87, 0.70))
sun.data.angle = math.radians(0.6)
point_at(sun, (0.6, 0, 0.7))
# cool soft fill from front-right, low — lifts groove blacks, no flattening
fil = light('fill', 'AREA', (2.6, -3.0, 1.7), 20, (0.92, 0.95, 1.0), size=(2.2, 2.0))
point_at(fil, (0.1, 0, 1.25))
# gentle ceiling bounce so top shadow gap reads warm grey, not black line
bnc = light('bounce', 'AREA', (0.4, -1.7, 2.55), 16, (1.0, 0.94, 0.86), size=(3.2, 1.2))
point_at(bnc, (0.4, 0, 2.45))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.70, 0.67, 0.61, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.02

# ---------------------------------------------------------------- camera
cam = bpy.data.cameras.new('cam'); cam.lens = 32
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0.125, -4.75, 1.40)
co.rotation_euler = (math.radians(90), 0, 0)  # straight elevation, roll/pitch/yaw = 0
cam.shift_y = -0.022  # frame centre z~1.22 at wall, as v6, lines stay level


# ---------------------------------------------------------------- motion v3
# Frame 0 == v10 composition (s=0). s=(1-cos phi)/2, phi=2pi f/240:
# s 0->1 (f120) ->0 (f240), ds/df=0 at loop boundary, f240==f0 trimmed.
# v3 vs v2 (Gemini 8.0: minimal perceived motion): every amplitude roughly
# doubled so the sweep reads at contact-sheet size, while mean exposure is
# held (warm key rises, cool fill falls further) so it reads as travelling
# sunlight, not an exposure ramp.
#  sun aim sweep ~6.7deg -> ~11deg (target +3.6m x, -0.95m z), energy
#  6.0->6.7, colour warms more; groove shadows visibly travel/deepen.
#  (first v3 test lift was +17.3 R = exposure-ramp risk, tempered;
#   direction/camera amplitudes kept, energies pulled back.)
#  window area light travels 0.95->1.90m right / 0.38->0.62m down, aim pool
#  follows +1.25m x / -0.34m z, energy 225->249, warms.
#  fill 20->12 (contrast), bounce 16->20.
#  camera push 12->30cm (6.5% scale), drift 7->17cm, straight elevation.
from bpy.app.handlers import persistent
@persistent
def oak_motion(scene):
    f = scene.frame_current
    s = (1.0 - math.cos(2.0 * math.pi * f / 240.0)) / 2.0
    sun.location = (-4.2, -1.9, 3.5)
    point_at(sun, (0.6 + 3.6 * s, 0, 0.7 - 0.95 * s))
    sun.data.energy = 6.0 - 0.9 * s  # direction goes more frontal = brighter; energy falls to hold exposure
    sun.data.color = (1.0, 0.87 - 0.10 * s, 0.70 - 0.17 * s)
    win.location = (-2.85 + 1.90 * s, -2.90, 2.35 - 0.62 * s)
    point_at(win, (0.35 + 1.25 * s, 0, 1.05 - 0.34 * s))
    win.data.energy = 225 - 45 * s  # pool travels frontal; energy falls to hold exposure
    win.data.color = (1.0, 0.93 - 0.07 * s, 0.83 - 0.13 * s)
    fil.data.energy = 20 - 6 * s
    bnc.data.energy = 16 + 2 * s
    co.location = (0.125 + 0.170 * s, -4.75 + 0.300 * s, 1.40)
    co.rotation_euler = (math.radians(90), 0, 0)
bpy.app.handlers.frame_change_pre.append(oak_motion)

sc.render.engine = 'CYCLES'
sc.cycles.samples = samples
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.adaptive_min_samples = 16
sc.render.use_persistent_data = True
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 4
sc.cycles.glossy_bounces = 4
sc.render.resolution_x = res; sc.render.resolution_y = int(res * 9 / 16)
sc.render.resolution_percentage = 100
sc.render.fps = 24
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = -0.22
sc.render.dither_intensity = 1.0  # v2 anti-banding (plus 0.006 grain in assemble)
sc.render.image_settings.file_format = 'PNG'
if mode == 'still':
    sc.frame_set(start)
    sc.render.filepath = os.path.join(out, 'still_%04d.png' % start)
    bpy.ops.render.render(write_still=True)
else:
    sc.frame_start = start; sc.frame_end = end
    sc.render.filepath = os.path.join(out, 'f_')
    bpy.ops.render.render(animation=True)
print('DONE', mode, start, end)
