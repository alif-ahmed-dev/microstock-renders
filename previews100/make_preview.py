import bpy, math, random, sys, os, time
from mathutils import Vector
# Batch1 hero stills. Approved scenes exec'd; new scenes Gemini-fix style:
# dark slate/neutral studio, one focal right-third, negative space, low saturation.
argv = sys.argv[sys.argv.index('--')+1:]
scene_name, outprefix, basedir = argv[0], argv[1], argv[2]
SAMPLES = int(argv[3]) if len(argv) > 3 else 48
RESX = int(argv[4]) if len(argv) > 4 else 1920

APPROVED = {'chip': ('make_gate3.py', ['chip', '/tmp/p', '16', '1280']),
            'chrome': ('make_gate3b.py', ['chrome', '/tmp/p', '16', '1280']),
            'silk': ('make_silk_gate3c.py', ['/tmp/p', '16', '1280'])}
if scene_name in APPROVED:
    src, fake = APPROVED[scene_name]
    code = open(os.path.join(basedir, src)).read()
    for marker in ('\nt0=time.time()', '\nt0=time.time();'):
        if marker in code: code = code.split(marker)[0]; break
    old = sys.argv; sys.argv = ['blender', '--'] + fake
    exec(compile(code, src, 'exec'), {'__name__': '__main__'})
    sys.argv = old
    sc = bpy.context.scene
else:
    random.seed(7)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 6; sc.cycles.transmission_bounces = 8
    sc.cycles.sample_clamp_indirect = 5.0; sc.cycles.use_light_tree = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.008, 0.009, 0.011, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 0.9

    def mat(name, color, rough=0.4, metal=0.0, **kw):
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*color, 1)
        b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        for k, v in kw.items():
            if k in b.inputs: b.inputs[k].default_value = v
        return m
    def glass(name, color, rough=0.04, ior=1.5):
        return mat(name, color, rough=rough, metal=0.0, **{'Transmission Weight': 1.0, 'IOR': ior})
    def emit(name, color, s=5.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
        e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = s
        nt.links.new(e.outputs[0], o.inputs[0]); return m
    def strip(loc, scale, color, s=6.0, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
        o = bpy.context.object; o.scale = scale
        o.data.materials.append(emit('strip', color, s)); o.visible_camera = False; return o
    def backdrop(color=(0.055, 0.065, 0.080), floor=(0.040, 0.047, 0.058), fz=-1.6):
        bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 4.5, 3), rotation=(math.radians(90), 0, 0))
        bgm = mat('bg', color, rough=0.92)
        bb = bgm.node_tree.nodes['Principled BSDF']
        if 'Emission Color' in bb.inputs:
            bb.inputs['Emission Color'].default_value = (*color, 1); bb.inputs['Emission Strength'].default_value = 0.55
        bpy.context.object.data.materials.append(bgm)
        bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, fz))
        bpy.context.object.data.materials.append(mat('floor', floor, rough=0.28, metal=0.1))
    def cam(loc, look=(0, 0, 0), lens=60, fstop=4.0):
        cd = bpy.data.cameras.new('Cam'); cd.lens = lens
        c = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(c); c.location = loc
        d = Vector(look) - Vector(loc); c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        if fstop:
            cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = d.length
        sc.camera = c; return c
    def area(loc, energy, size, color=(1, 1, 1), look=(0, 0, 0)):
        ld = bpy.data.lights.new('A', 'AREA'); ld.energy = energy; ld.shape = 'RECTANGLE'
        ld.size = size; ld.size_y = size*0.6; ld.color = color
        o = bpy.data.objects.new('A', ld); sc.collection.objects.link(o); o.location = loc
        d = Vector(look) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o
    def sphere(loc, r, material, scale=(1, 1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=64, ring_count=48)
        o = bpy.context.object; o.scale = scale; bpy.ops.object.shade_smooth()
        o.data.materials.append(material); return o
    def studio_strips(cx=1.6):
        strip((-4.5, -2.5, 3.2), (3.2, 0.5, 1), (1, 0.9, 0.78), 6, rot=(0, math.radians(58), math.radians(25)))
        strip((6.5, -2.5, 2.6), (3.2, 0.5, 1), (0.9, 0.94, 1), 5, rot=(0, math.radians(-58), math.radians(-25)))
        strip((cx, -3.5, 6.2), (4.6, 0.5, 1), (1, 0.97, 0.92), 7, rot=(math.radians(38), 0, 0))
        strip((0, -6.8, 1.2), (8, 2.6, 1), (0.82, 0.8, 0.76), 2.2, rot=(math.radians(90), 0, 0))

    if scene_name == 'glass':
        backdrop(); studio_strips(1.8)
        gm = glass('glass', (0.75, 0.88, 0.86), rough=0.035)
        bpy.ops.mesh.primitive_torus_add(major_radius=1.05, minor_radius=0.34, major_segments=96, minor_segments=48,
                                         location=(1.85, 0, 0.25), rotation=(math.radians(68), math.radians(18), math.radians(24)))
        o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(gm)
        sphere((1.85, 0, 0.25), 0.62, glass('glass2', (0.88, 0.84, 0.72), rough=0.03))
        area((-3, -4, 5), 1400, 5, (1, 0.93, 0.85), look=(1.85, 0, 0.25))
        cam((0, -10.2, 1.2), (0.2, 0, 0.1), lens=58)
    elif scene_name == 'liquid':
        backdrop(color=(0.045, 0.050, 0.062), floor=(0.032, 0.036, 0.045)); studio_strips(1.7)
        chrome = mat('chrome', (0.86, 0.88, 0.91), rough=0.05, metal=1.0)
        sphere((1.7, 0, -0.15), 1.05, chrome, scale=(1.25, 1, 0.82))
        sphere((2.75, 0.15, 0.45), 0.55, chrome)
        sphere((0.95, -0.1, 0.55), 0.42, chrome)
        sphere((3.35, -0.2, -0.75), 0.30, chrome)
        area((-3, -4, 5), 1200, 5, (1, 0.94, 0.88), look=(1.7, 0, 0))
        cam((0, -10.2, 1.1), (0.2, 0, -0.05), lens=58)
    elif scene_name == 'crystal':
        backdrop(color=(0.012, 0.016, 0.022), floor=(0.010, 0.012, 0.016)); studio_strips(1.8)
        qm = glass('quartz', (0.72, 0.90, 0.84), rough=0.06, ior=1.544)
        bpy.ops.mesh.primitive_cylinder_add(radius=1.7, depth=0.35, vertices=48, location=(1.8, 0, -1.42))
        bpy.context.object.data.materials.append(mat('basalt', (0.018, 0.020, 0.024), rough=0.55, metal=0.1))
        for i, (dx, dy, h, r, tilt) in enumerate([(0, 0, 2.6, 0.42, 4), (-0.55, 0.2, 1.8, 0.32, -14),
                                                  (0.55, 0.15, 2.0, 0.34, 13), (-0.3, -0.35, 1.25, 0.26, -22),
                                                  (0.38, -0.38, 1.45, 0.28, 20), (0.05, 0.45, 1.1, 0.22, -6)]):
            bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=r*0.18, depth=h,
                                            location=(1.8+dx, dy, -1.25+h/2),
                                            rotation=(math.radians(tilt*0.4), math.radians(tilt), math.radians(i*27)))
            o = bpy.context.object
            bev = o.modifiers.new('bev', 'BEVEL'); bev.width = 0.012; bev.segments = 2
            o.data.materials.append(qm)
        area((1.8, 3.5, 3.5), 900, 4, (0.88, 0.96, 1), look=(1.8, 0, 0))
        area((-3, -4, 4), 380, 5, (1, 0.9, 0.78), look=(1.8, 0, 0))
        cam((0, -10.4, 1.3), (0.25, 0, -0.1), lens=58)
    elif scene_name == 'soap':
        backdrop(color=(0.040, 0.052, 0.075), floor=(0.028, 0.038, 0.055), fz=-2.2); studio_strips(1.7)
        m = bpy.data.materials.new('film'); m.use_nodes = True; nt = m.node_tree
        b = nt.nodes['Principled BSDF']
        b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.01
        b.inputs['IOR'].default_value = 1.333
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 1.0
        lw = nt.nodes.new('ShaderNodeLayerWeight')
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = (0.55, 0.75, 0.85, 1)
        ramp.color_ramp.elements[1].color = (0.85, 0.65, 0.80, 1)
        el = ramp.color_ramp.elements.new(0.5); el.color = (0.65, 0.85, 0.70, 1)
        nt.links.new(lw.outputs['Fresnel'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
        sphere((1.75, 0, 0.2), 1.25, m)
        sphere((3.6, 1.6, 1.15), 0.55, m)
        sphere((0.1, 2.0, -0.9), 0.42, m)
        area((-3, -4, 5), 1300, 5, (1, 0.95, 0.9), look=(1.75, 0, 0.2))
        cam((0, -10.2, 1.1), (0.2, 0, 0.05), lens=62, fstop=2.8)
    elif scene_name in ('metalwave', 'gold'):
        backdrop(color=(0.060, 0.066, 0.080), floor=(0.045, 0.050, 0.062), fz=-2.4); studio_strips(0)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=180, y_subdivisions=100, size=2, location=(0, 0, -0.4))
        wave = bpy.context.object; wave.scale = (7.5, 4.6, 1)
        bpy.ops.object.transform_apply(scale=True)
        for v in wave.data.vertices:
            x, y = v.co.x, v.co.y
            v.co.z += 0.55*math.sin(x*0.85 + y*0.4) + 0.28*math.sin(x*1.7 - y*0.7 + 1.4)
        bpy.ops.object.shade_smooth()
        if scene_name == 'metalwave':
            mm = mat('titanium', (0.38, 0.43, 0.50), rough=0.24, metal=1.0)
            if 'Anisotropic' in mm.node_tree.nodes['Principled BSDF'].inputs:
                mm.node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value = 0.6
        else:
            mm = mat('gold', (0.83, 0.53, 0.13), rough=0.14, metal=1.0)
            for loc, r in [((2.6, -0.6, 0.75), 0.34), ((3.5, 0.4, 0.35), 0.22), ((-2.9, 0.2, 0.55), 0.26)]:
                sphere(loc, r, mm)
        wave.data.materials.append(mm)
        area((-5, -4, 5), 2200, 7, (1, 0.9, 0.78))
        strip((0, -6.5, 4.5), (9, 2.2, 1), (1, 0.9, 0.74), 4.5, rot=(math.radians(55), 0, 0))
        area((5.5, -3, 3.5), 1000, 5, (0.88, 0.93, 1))
        cam((0, -9.0, 2.9), (0, 0.5, -0.35), lens=56, fstop=5.6)
    elif scene_name == 'droplet':
        backdrop(color=(0.045, 0.068, 0.090), floor=(0.034, 0.054, 0.074), fz=-1.05); studio_strips(1.7)
        wm = glass('water', (0.82, 0.92, 0.96), rough=0.02, ior=1.333)
        sphere((1.75, 0, -0.28), 0.78, wm, scale=(1, 1, 0.92))
        for i, r in enumerate((1.15, 1.55, 2.0)):
            bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.035-0.007*i,
                                             major_segments=96, minor_segments=16, location=(1.75, 0, -1.0))
            o = bpy.context.object; o.scale = (1, 1, 0.35); bpy.ops.object.shade_smooth()
            o.data.materials.append(wm)
        area((-3, -4, 5), 1500, 5, (1, 0.94, 0.88), look=(1.75, 0, -0.2))
        cam((0, -9.6, 1.9), (0.25, 0, -0.35), lens=62, fstop=3.5)
    else:
        print('UNKNOWN', scene_name); sys.exit(1)

sc.render.resolution_x = RESX; sc.render.resolution_y = int(RESX*9/16); sc.render.resolution_percentage = 100
sc.cycles.samples = SAMPLES; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
if os.environ.get('G4_DENOISE', '1') == '1':
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.use_denoising = True
    except Exception as e:
        print('denoise unavailable', e); sc.cycles.use_denoising = False
else:
    sc.cycles.use_denoising = False
sc.render.image_settings.file_format = 'PNG'
t0 = time.time(); os.makedirs(os.path.dirname(outprefix) or '.', exist_ok=True)
sc.render.filepath = outprefix + '.png'
bpy.ops.render.render(write_still=True)
print(f'DONE {scene_name} {time.time()-t0:.1f}s -> {outprefix}.png')
