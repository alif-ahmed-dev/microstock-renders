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


    def cyclorama(color=(0.030,0.038,0.050), fz=-1.7):
        # seamless curved sweep: floor curves into wall, no horizon line
        import bmesh
        prof=[(-7,fz),(1.5,fz),(2.8,fz+0.25),(3.8,fz+0.95),(4.4,fz+2.0),(4.6,fz+3.6),(4.6,fz+7)]
        verts=[]; faces=[]
        for y,z in prof: verts += [(-14,y,z),(14,y,z)]
        for i in range(len(prof)-1): faces.append((2*i,2*i+1,2*i+3,2*i+2))
        me=bpy.data.meshes.new('cyc'); me.from_pydata(verts,[],faces); me.update()
        o=bpy.data.objects.new('cyc',me); sc.collection.objects.link(o)
        m=mat('cyc',color,rough=0.85)
        bb=m.node_tree.nodes['Principled BSDF']
        if 'Emission Color' in bb.inputs:
            bb.inputs['Emission Color'].default_value=(*color,1); bb.inputs['Emission Strength'].default_value=0.38
        o.data.materials.append(m)
        for poly in me.polygons: poly.use_smooth=True
        return o
    def brushed(m, scale=(2,60,2), strength=0.25):
        nt=m.node_tree; b=nt.nodes['Principled BSDF']
        tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value=scale
        nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=5; nz.inputs['Detail'].default_value=4
        bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=strength; bump.inputs['Distance'].default_value=0.02
        ramp=nt.nodes.new('ShaderNodeMapRange'); ramp.inputs[1].default_value=0; ramp.inputs[2].default_value=1
        ramp.inputs[3].default_value=0.10; ramp.inputs[4].default_value=0.34
        nt.links.new(tc.outputs['Object'],mp.inputs['Vector']); nt.links.new(mp.outputs[0],nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs[0],b.inputs['Normal'])
        nt.links.new(nz.outputs['Fac'],ramp.inputs[0]); nt.links.new(ramp.outputs[0],b.inputs['Roughness'])
        return m

    if scene_name == 'glass':
        # right-third hero, ~55% clean negative space left, safe margins, no horizon
        cyclorama((0.045,0.058,0.075), fz=-1.55); studio_strips(2.0)
        gm = glass('glass', (0.86, 0.94, 0.93), rough=0.025)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.82, minor_radius=0.26, major_segments=96, minor_segments=48,
                                         location=(2.05, 0, 0.15), rotation=(math.radians(64), math.radians(16), math.radians(22)))
        o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(gm)
        sphere((2.05, 0, 0.15), 0.47, glass('glass2', (0.94, 0.90, 0.80), rough=0.02))
        area((-3, -4, 5), 2600, 6, (1, 0.93, 0.85), look=(2.05, 0, 0.15))
        strip((2.05,-4.5,4.8),(5,1.6,1),(1,0.95,0.88),6,rot=(math.radians(45),0,0))
        strip((5.2,-2,3.4),(2.6,0.35,1),(0.9,0.96,1),8,rot=(0,math.radians(-55),math.radians(-20)))
        cam((0, -11.5, 1.1), (0.1, 0, 0.0), lens=58)
    elif scene_name == 'liquid':
        # flowing chrome ribbon, no cartoon blob / no eye-like droplets
        cyclorama((0.020,0.024,0.032), fz=-1.8); studio_strips(1.6)
        chrome = brushed(mat('chrome', (0.88, 0.90, 0.93), rough=0.06, metal=1.0), scale=(3,40,3), strength=0.12)
        cu=bpy.data.curves.new('ribbon','CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.34; cu.bevel_resolution=12
        cu.taper_object=None; cu.use_fill_caps=True
        sp=cu.splines.new('BEZIER'); pts=[(-0.5,0.3,-0.85),(0.45,0.1,-0.1),(1.35,-0.1,0.55),(2.25,0.1,0.15),(2.95,0.3,-0.5)]
        sp.bezier_points.add(len(pts)-1)
        for bp,co in zip(sp.bezier_points,pts):
            bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'; bp.radius=1.0
        sp.bezier_points[0].radius=0.45; sp.bezier_points[-1].radius=0.55; sp.bezier_points[2].radius=1.25
        ob=bpy.data.objects.new('ribbon',cu); sc.collection.objects.link(ob); ob.data.materials.append(chrome)
        sphere((3.0,0.3,-0.68),0.28,chrome,scale=(1,1,0.9))  # single merging droplet at ribbon end
        area((-3, -4, 5), 1400, 5, (1, 0.94, 0.88), look=(2.0, 0, 0))
        strip((2.0,-3.2,5.8),(6,0.5,1),(1,0.96,0.9),9,rot=(math.radians(35),0,0))
        cam((0, -11.5, 1.0), (0.2, 0, -0.15), lens=58)
    elif scene_name == 'crystal':
        # dark basalt pedestal (not light disc), backlit quartz, right third
        cyclorama((0.012,0.016,0.024), fz=-1.75); studio_strips(1.9)
        qm = glass('quartz', (0.78, 0.94, 0.88), rough=0.045, ior=1.544)
        bpy.ops.mesh.primitive_cylinder_add(radius=1.35, depth=0.55, vertices=64, location=(1.95, 0, -1.48))
        ped=bpy.context.object; bev=ped.modifiers.new('bev','BEVEL'); bev.width=0.04; bev.segments=3
        ped.data.materials.append(brushed(mat('basalt', (0.016, 0.018, 0.022), rough=0.5, metal=0.15), scale=(8,8,8), strength=0.3))
        for i, (dx, dy, h, r, tilt) in enumerate([(0, 0, 2.5, 0.40, 4), (-0.52, 0.18, 1.75, 0.30, -13),
                                                  (0.52, 0.12, 1.95, 0.32, 12), (-0.28, -0.32, 1.2, 0.24, -20),
                                                  (0.36, -0.35, 1.4, 0.26, 18), (0.05, 0.42, 1.05, 0.20, -6)]):
            bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=r*0.16, depth=h,
                                            location=(1.95+dx, dy, -1.22+h/2),
                                            rotation=(math.radians(tilt*0.4), math.radians(tilt), math.radians(i*27)))
            o = bpy.context.object
            bev = o.modifiers.new('bev', 'BEVEL'); bev.width = 0.012; bev.segments = 2
            o.data.materials.append(qm)
        area((1.95, 3.2, 3.2), 1600, 4, (0.85, 0.96, 1), look=(1.95, 0, 0))
        area((-3, -4, 4), 420, 5, (1, 0.9, 0.78), look=(1.95, 0, 0))
        cam((0, -11.5, 1.2), (0.2, 0, -0.15), lens=58)
    elif scene_name == 'soap':
        # true thin-film: fresnel transparent mix, iridescent rim, dark bg
        cyclorama((0.016,0.024,0.040), fz=-2.4); studio_strips(1.8)
        m=bpy.data.materials.new('film'); m.use_nodes=True; nt=m.node_tree
        b=nt.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value=(0.92,0.96,1.0,1)
        b.inputs['Transmission Weight'].default_value=1.0; b.inputs['Roughness'].default_value=0.01
        b.inputs['IOR'].default_value=1.333
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value=1.0
        if 'Thin Film Thickness' in b.inputs:
            b.inputs['Thin Film Thickness'].default_value=420.0
            b.inputs['Thin Film IOR'].default_value=1.33
        # subtle iridescent sheen tint
        if 'Sheen Weight' in b.inputs:
            b.inputs['Sheen Weight'].default_value=0.6; b.inputs['Sheen Roughness'].default_value=0.25
            
            if 'Sheen Color' in b.inputs: b.inputs['Sheen Color'].default_value=(0.65,0.8,1.0,1)
        sphere((1.95, 0, 0.15), 1.08, m)
        sphere((3.35, 1.8, 1.05), 0.36, m)
        sphere((0.35, 2.2, -0.85), 0.30, m)
        area((-3, -4, 5), 1400, 5, (1, 0.95, 0.9), look=(1.95, 0, 0.15))
        cam((0, -11.5, 1.0), (0.2, 0, 0.0), lens=62, fstop=2.8)
    elif scene_name in ('metalwave', 'gold'):
        cyclorama((0.035,0.042,0.055), fz=-2.6); studio_strips(0)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=120, size=2, location=(0, 0, -0.45))
        wave = bpy.context.object; wave.scale = (7.5, 4.6, 1)
        bpy.ops.object.transform_apply(scale=True)
        for v in wave.data.vertices:
            x, y = v.co.x, v.co.y
            v.co.z += 0.52*math.sin(x*0.85 + y*0.4) + 0.24*math.sin(x*1.7 - y*0.7 + 1.4) + 0.06*math.sin(x*4.2+y*2.0)
        bpy.ops.object.shade_smooth()
        if scene_name == 'metalwave':
            # brushed titanium texture + low raking light
            mm = brushed(mat('titanium', (0.42, 0.47, 0.54), rough=0.22, metal=1.0), scale=(1.5,90,1.5), strength=0.45)
            if 'Anisotropic' in mm.node_tree.nodes['Principled BSDF'].inputs:
                mm.node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value = 0.7
            area((-7, -2.5, 1.6), 3200, 6, (1, 0.88, 0.72))   # raking key from left, low
            area((6, -3, 4.5), 700, 5, (0.85, 0.92, 1))
        else:
            # molten gold: NO spheres, low roughness true metallic
            mm = mat('gold', (0.98, 0.60, 0.15), rough=0.20, metal=1.0)
            wb=world.node_tree.nodes['Background']; wb.inputs[0].default_value=(0.38,0.27,0.14,1); wb.inputs[1].default_value=1.3
            area((-5, -4, 5), 2400, 7, (1, 0.88, 0.70))
            strip((0, -6.5, 4.5), (9, 2.2, 1), (1, 0.88, 0.68), 6, rot=(math.radians(55), 0, 0))
            area((5.5, -3, 3.5), 900, 5, (1, 0.92, 0.80))
            strip((0,-7.5,2.5),(12,4,1),(1,0.82,0.55),5,rot=(math.radians(90),0,0))
            strip((-7,-3,3),(6,2.5,1),(1,0.85,0.6),5,rot=(0,math.radians(60),0))
            strip((7,-3,3),(6,2.5,1),(1,0.88,0.65),5,rot=(0,math.radians(-60),0))
        wave.data.materials.append(mm)
        cam((0, -9.2, 2.7), (0, 0.5, -0.4), lens=56, fstop=5.6)
    elif scene_name == 'droplet':
        # smooth ripple displacement on water surface, no wire torus rings
        cyclorama((0.030,0.052,0.075), fz=-2.2); studio_strips(1.8)
        wm = glass('water', (0.88, 0.95, 0.98), rough=0.04, ior=1.333)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=240, y_subdivisions=140, size=2, location=(0,0,-1.02))
        surf=bpy.context.object; surf.scale=(8,4.8,1); bpy.ops.object.transform_apply(scale=True)
        for v in surf.data.vertices:
            d=math.hypot(v.co.x-1.85, v.co.y*1.35)
            v.co.z += 0.075*math.sin(d*7.5)*math.exp(-d*0.85) + 0.02*math.sin(v.co.x*1.3+v.co.y*0.8)
        bpy.ops.object.shade_smooth(); surf.data.materials.append(wm)
        sphere((1.85, 0, -0.30), 0.70, wm, scale=(1, 1, 0.94))
        area((-3, -4, 5), 1600, 5, (1, 0.94, 0.88), look=(1.85, 0, -0.2))
        strip((4.8,-2.5,3.6),(3,0.4,1),(0.9,0.96,1),7,rot=(0,math.radians(-55),math.radians(-18)))
        strip((0.5,-5.5,5.2),(10,3,1),(0.85,0.92,1),5,rot=(math.radians(50),0,0))
        cam((0, -10.8, 1.8), (0.2, 0, -0.4), lens=62, fstop=3.5)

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
