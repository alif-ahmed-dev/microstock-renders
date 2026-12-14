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
    def box(loc, scale, material, rot=(0,0,0), bev=0.0):
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
        o=bpy.context.object; o.dimensions=scale; bpy.ops.object.transform_apply(scale=True)
        if bev:
            m=o.modifiers.new('bev','BEVEL'); m.width=bev; m.segments=3
        o.data.materials.append(material); return o
    def cyl(loc, r, depth, material, rot=(0,0,0), verts=72):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts, location=loc, rotation=rot)
        o=bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(material); return o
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
    def brushed(m, scale=(2,60,2), strength=0.25, rmin=0.10, rmax=0.34):
        nt=m.node_tree; b=nt.nodes['Principled BSDF']
        tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value=scale
        nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=5; nz.inputs['Detail'].default_value=4
        bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=strength; bump.inputs['Distance'].default_value=0.02
        ramp=nt.nodes.new('ShaderNodeMapRange'); ramp.inputs[1].default_value=0; ramp.inputs[2].default_value=1
        ramp.inputs[3].default_value=rmin; ramp.inputs[4].default_value=rmax
        nt.links.new(tc.outputs['Object'],mp.inputs['Vector']); nt.links.new(mp.outputs[0],nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs[0],b.inputs['Normal'])
        nt.links.new(nz.outputs['Fac'],ramp.inputs[0]); nt.links.new(ramp.outputs[0],b.inputs['Roughness'])
        return m

    if scene_name == 'glass':
        # FINAL CHANCE: distinct silhouette — vertical glass helix ribbon, no ring/core.
        # Bright side light so internal refraction stays luminous, right-third hero.
        cyclorama((0.055,0.068,0.085), fz=-1.7)
        sc.cycles.transmission_bounces = 12
        gm = glass('glass', (0.90, 0.96, 0.95), rough=0.03, ior=1.50)
        cu=bpy.data.curves.new('helix','CURVE'); cu.dimensions='3D'
        cu.bevel_depth=0.20; cu.bevel_resolution=10; cu.use_fill_caps=True
        sp=cu.splines.new('POLY'); n=90; sp.points.add(n-1)
        for i in range(n):
            t=i/(n-1); ang=t*math.pi*3.4+0.6; rad=0.72-0.16*t
            x=1.95+rad*math.cos(ang); y=rad*math.sin(ang)*0.72; z=-1.12+2.35*t
            sp.points[i].co=(x,y,z,1)
            sp.points[i].radius=0.55+0.65*math.sin(math.pi*min(1,max(0,t)))**0.7
        ob=bpy.data.objects.new('helix',cu); sc.collection.objects.link(ob); ob.data.materials.append(gm)
        # slim dark plinth grounds the sculpture (intentional object, not floating blob)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.95, depth=0.14, vertices=64, location=(1.95,0,-1.40))
        ped=bpy.context.object; bev=ped.modifiers.new('bev','BEVEL'); bev.width=0.03; bev.segments=3
        ped.data.materials.append(mat('plinth',(0.018,0.020,0.026),rough=0.35,metal=0.4))
        area((-4, -4, 4.5), 3000, 6, (1, 0.94, 0.86), look=(2.05, 0, 0.1))
        area((6.5, -3, 3.0), 1500, 5, (0.88, 0.94, 1), look=(2.05, 0, 0.1))
        strip((-2.5,-3.5,2.2),(0.45,4.2,1),(1,0.95,0.88),9,rot=(0,math.radians(35),math.radians(8)))
        strip((6.2,-2.5,2.4),(0.4,4.0,1),(0.9,0.96,1),9,rot=(0,math.radians(-40),math.radians(-8)))
        strip((2.05,-4.0,5.6),(5.5,1.4,1),(1,0.97,0.92),7,rot=(math.radians(42),0,0))
        cam((0, -11.5, 1.1), (0.1, 0, 0.0), lens=56, fstop=5.6)
    elif scene_name == 'liquid':
        # FINAL CHANCE: two intertwining chrome streams, hard bright/dark reflection
        # contrast (softbox + black negative cards), no hairy bump, no cartoon blob.
        cyclorama((0.016,0.020,0.028), fz=-1.9)
        chrome = mat('chrome', (0.92, 0.94, 0.97), rough=0.055, metal=1.0)
        def stream(pts, radii, depth):
            cu=bpy.data.curves.new('stream','CURVE'); cu.dimensions='3D'
            cu.bevel_depth=depth; cu.bevel_resolution=12; cu.use_fill_caps=True
            sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
            for bp,co,r in zip(sp.bezier_points,pts,radii):
                bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'; bp.radius=r
            ob=bpy.data.objects.new('stream',cu); sc.collection.objects.link(ob)
            ob.data.materials.append(chrome); return ob
        stream([(-0.4,0.35,-1.0),(0.55,0.05,-0.05),(1.5,-0.15,0.72),(2.45,0.05,0.28),(3.15,0.3,-0.55)],
               [0.4,0.95,1.3,1.0,0.5], 0.34)
        sphere((3.22,0.3,-0.78),0.30,chrome,scale=(1,1,1.25))  # elongated merging droplet
        # reflection environment: one huge bright softbox overhead, black cards sides
        strip((1.6,-2.6,6.0),(7.5,1.7,1),(1,0.97,0.93),12,rot=(math.radians(38),0,math.radians(-10)))
        strip((-3.8,-3.0,2.6),(0.5,4.5,1),(1,0.94,0.86),8,rot=(0,math.radians(42),math.radians(14)))
        for loc,rot in [((7.2,-2.0,1.6),(0,math.radians(-55),0)),((1.6,-7.6,0.4),(math.radians(90),0,0))]:
            bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
            card=bpy.context.object; card.scale=(7,4,1)
            card.data.materials.append(mat('negcard',(0.004,0.004,0.005),rough=0.95))
            card.visible_camera=False
        area((-3, -4, 5), 1600, 5, (1, 0.94, 0.88), look=(2.0, 0, 0))
        cam((0, -11.5, 1.0), (0.2, 0, -0.15), lens=58, fstop=5.6)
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
        # FINAL CHANCE: classic soap-film shader — fresnel-driven transparent/glossy
        # mix, glossy tinted by facing-ratio rainbow ramp = visible iridescent rim.
        # No rectangular strip reflections (soft area lights only).
        cyclorama((0.008,0.013,0.023), fz=-2.6)
        sc.cycles.transmission_bounces = 12
        m=bpy.data.materials.new('film'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
        out=nt.nodes.new('ShaderNodeOutputMaterial')
        transp=nt.nodes.new('ShaderNodeBsdfTransparent'); transp.inputs['Color'].default_value=(0.96,0.98,1,1)
        glossy=nt.nodes.new('ShaderNodeBsdfGlossy'); glossy.inputs['Roughness'].default_value=0.09
        lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=0.42
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        stops=[(0.0,(0.55,0.85,1.0,1)),(0.30,(0.65,0.55,1.0,1)),(0.52,(1.0,0.55,0.85,1)),
               (0.74,(1.0,0.85,0.45,1)),(1.0,(0.45,1.0,0.80,1))]
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = stops[0]
        ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = stops[-1]
        for pos,col in stops[1:-1]:
            e=ramp.color_ramp.elements.new(pos); e.color=col
        fres=nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value=1.33
        mix=nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(lw.outputs['Facing'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], glossy.inputs['Color'])
        nt.links.new(fres.outputs['Fac'], mix.inputs['Fac'])
        nt.links.new(transp.outputs[0], mix.inputs[1]); nt.links.new(glossy.outputs[0], mix.inputs[2])
        emis=nt.nodes.new('ShaderNodeEmission'); emis.inputs['Strength'].default_value=0.55
        vmul=nt.nodes.new('ShaderNodeVectorMath'); vmul.operation='SCALE'
        nt.links.new(ramp.outputs['Color'], vmul.inputs[0])
        pw=nt.nodes.new('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=3.5
        nt.links.new(fres.outputs['Fac'], pw.inputs[0])
        nt.links.new(pw.outputs[0], vmul.inputs['Scale'])
        nt.links.new(vmul.outputs[0], emis.inputs['Color'])
        add=nt.nodes.new('ShaderNodeAddShader')
        nt.links.new(mix.outputs[0], add.inputs[0]); nt.links.new(emis.outputs[0], add.inputs[1])
        nt.links.new(add.outputs[0], out.inputs['Surface'])
        sphere((1.95, 0, 0.15), 1.08, m)
        sphere((3.30, 1.9, 1.02), 0.34, m)
        sphere((0.30, 2.3, -0.80), 0.28, m)
        for loc,r,col,st in [((-4.5,-4,4.5),1.6,(0.75,0.9,1.0),5),((6.5,-3.5,2.0),1.3,(1.0,0.8,0.95),4),
                             ((1.9,-3,7),1.8,(1.0,0.95,0.85),4)]:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=24)
            sb=bpy.context.object; sb.data.materials.append(emit('softbox',col,st)); sb.visible_camera=False

        cam((0, -11.5, 1.0), (0.2, 0, 0.0), lens=62, fstop=4.5)
    elif scene_name in ('metalwave', 'gold'):
        # FINAL CHANCE both: amplitude envelope = calm zone ~35% + one focal crest;
        # metalwave grain cut hard; gold dark warm studio + reflection contrast bands.
        if scene_name == 'metalwave':
            cyclorama((0.030,0.038,0.050), fz=-2.8)
        else:
            cyclorama((0.040,0.028,0.015), fz=-2.8)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=120, size=2, location=(0, 0, -0.55))
        wave = bpy.context.object; wave.scale = (7.5, 4.6, 1)
        bpy.ops.object.transform_apply(scale=True)
        for v in wave.data.vertices:
            x, y = v.co.x, v.co.y
            if scene_name == 'metalwave':
                env = 0.18 + 0.82/(1+math.exp(-(x-0.2)*0.55))       # calm left, crest right
                v.co.z += env*(0.50*math.sin(x*0.75 + y*0.30+0.8) + 0.16*math.sin(x*1.5 - y*0.55 + 1.4))
            else:
                d = x*0.72 + y*0.55                                   # diagonal crest
                env = 0.10 + 0.90/(1+math.exp(-(d-0.2)*0.8))         # calm upper-left
                v.co.z += env*(0.88*math.sin(d*0.95+0.6) + 0.30*math.sin(d*2.1 - y*0.5 + 1.2))
        bpy.ops.object.shade_smooth()
        if scene_name == 'metalwave':
            mm = brushed(mat('titanium', (0.50, 0.55, 0.62), rough=0.30, metal=1.0),
                         scale=(1.0,26,1.0), strength=0.07, rmin=0.24, rmax=0.40)
            if 'Anisotropic' in mm.node_tree.nodes['Principled BSDF'].inputs:
                mm.node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value = 0.6
            area((-7, -2.5, 2.2), 2600, 7, (1, 0.90, 0.76))   # raking key, softer
            area((6, -3, 5.0), 800, 6, (0.85, 0.92, 1))
            strip((2.5,-4.5,6.2),(7,1.2,1),(1,0.96,0.90),6,rot=(math.radians(40),0,0))
        else:
            mm = brushed(mat('gold', (0.92, 0.60, 0.15), rough=0.15, metal=1.0),
                         scale=(1.2,30,1.2), strength=0.05, rmin=0.13, rmax=0.24)
            wb=world.node_tree.nodes['Background']; wb.inputs[0].default_value=(0.30,0.20,0.09,1); wb.inputs[1].default_value=1.15
            area((-5, -4, 5), 3400, 7, (1, 0.88, 0.70))
            strip((1.5,-5.5,5.8),(8,1.1,1),(1,0.90,0.72),14,rot=(math.radians(48),0,math.radians(-8)))
            strip((0.5,-8.5,6.5),(10,1.6,1),(1,0.93,0.78),16,rot=(math.radians(52),0,math.radians(-6)))
            strip((-4.5,-8.0,3.2),(5,1.0,1),(1,0.85,0.60),10,rot=(math.radians(65),0,math.radians(18)))
            strip((-6.5,-3,2.8),(0.5,4.5,1),(1,0.86,0.62),7,rot=(0,math.radians(55),math.radians(10)))
            bpy.ops.mesh.primitive_plane_add(size=1, location=(7.4,-2.5,1.8), rotation=(0,math.radians(-55),0))
            card=bpy.context.object; card.scale=(7,4.5,1)
            card.data.materials.append(mat('negcard',(0.004,0.003,0.002),rough=0.95))
            card.visible_camera=False
        wave.data.materials.append(mm)
        if scene_name == 'gold':
            cam((0, -9.6, 1.35), (0.2, 0.8, -0.25), lens=62, fstop=5.6)
        else:
            cam((0, -10.4, 3.1), (0.2, 0.5, -0.45), lens=68, fstop=5.6)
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

    elif scene_name == 'aperture':
        # SPARE: macro lens aperture — buyer: photography/optics tech.
        # Intentional grounded product, right-third, left negative space, no blob.
        # FINAL FIX batch1f: no teal anywhere, bevelled neutral rings, full
        # lens inside frame with safe margins (was cropped top/right/bottom).
        cyclorama((0.030,0.038,0.050), fz=-1.92)
        cx, cz = 1.45, -0.05
        barrel = brushed(mat('barrel',(0.020,0.021,0.024),rough=0.42,metal=0.65),scale=(30,2,30),strength=0.10,rmin=0.34,rmax=0.50)
        darkm = mat('darkmetal',(0.012,0.013,0.016),rough=0.30,metal=0.8)
        brass = mat('brass',(0.55,0.38,0.16),rough=0.28,metal=1.0)
        cyl((cx,0.35,cz),1.55,1.7,barrel,rot=(math.radians(90),0,0))
        # open rings (torus), NOT solid capped cylinders — caps hid the iris
        for rr,mm,yy in [(1.48,0.17,-0.62),(1.30,0.09,-0.84)]:
            bpy.ops.mesh.primitive_torus_add(major_radius=rr,minor_radius=mm,major_segments=96,minor_segments=24,location=(cx,yy,cz),rotation=(math.radians(90),0,0))
            bpy.context.object.data.materials.append(darkm)
        # knurled focus ring (finer, sits flush — no tyre tread read)
        for i in range(96):
            a=i/96*math.tau
            box((cx+1.565*math.cos(a),-0.18,cz+1.565*math.sin(a)),(0.045,0.50,0.07),darkm,rot=(0,-a,0),bev=0.012)
        # brass accent ring
        bpy.ops.mesh.primitive_torus_add(major_radius=1.56,minor_radius=0.022,major_segments=96,minor_segments=12,location=(cx,-0.44,cz),rotation=(math.radians(90),0,0))
        bpy.context.object.data.materials.append(brass)
        # warm glow deep inside + aperture blades forming iris hole
        cyl((cx,-0.62,cz),0.55,0.04,emit('deepcentre',(0.16,0.09,0.04),0.35),rot=(math.radians(90),0,0))
        bladem = brushed(mat('blade',(0.045,0.047,0.052),rough=0.48,metal=0.25),scale=(24,2,24),strength=0.08,rmin=0.28,rmax=0.44)
        for i in range(9):
            a=i/9*math.tau
            box((cx+0.78*math.cos(a),-0.80,cz+0.78*math.sin(a)),(1.02,0.045,0.60),bladem,rot=(0,-a+0.62,0),bev=0.018)
        # NO solid front glass, NO teal coating ring. Bevelled neutral graphite
        # inner rings only — chamfer catches a clean warm rim highlight.
        graphite = mat('graphite',(0.055,0.056,0.060),rough=0.20,metal=0.95)
        for rr,yy,mm in [(1.24,-0.94,0.045),(1.08,-0.90,0.032)]:
            bpy.ops.mesh.primitive_torus_add(major_radius=rr,minor_radius=mm,major_segments=128,minor_segments=16,location=(cx,yy,cz),rotation=(math.radians(90),0,0))
            ring=bpy.context.object
            bpy.ops.object.shade_smooth(); ring.data.materials.append(graphite)
        area((-4,-4,4.5),2400,6,(1,0.94,0.86),look=(cx,0,cz))
        area((6.5,-3,3),900,5,(0.96,0.95,0.93),look=(cx,0,cz))
        strip((-3.6,-3.2,3.4),(0.4,4.6,1),(1,0.93,0.82),10,rot=(0,math.radians(38),math.radians(12)))
        # pulled back: whole barrel inside frame, ~10% top/bottom margin
        cam((-1.35,-13.2,1.55),(0.25,0,-0.05),lens=62,fstop=6.3)
    elif scene_name == 'cnc':
        # SPARE: CNC machined aluminium part — buyer: industrial/manufacturing.
        cyclorama((0.045,0.055,0.068), fz=-1.32)
        alu = brushed(mat('alu',(0.62,0.65,0.68),rough=0.30,metal=1.0),scale=(1.5,40,1.5),strength=0.06,rmin=0.22,rmax=0.38)
        alu_dark = mat('aludark',(0.30,0.32,0.35),rough=0.42,metal=1.0)
        holem = mat('hole',(0.010,0.011,0.013),rough=0.5,metal=0.6)
        box((1.75,0,-0.78),(3.5,2.25,1.08),alu,bev=0.05)
        # milled pocket (recessed floor + walls read via darker inset)
        box((1.75,0,-0.26),(2.55,1.45,0.10),alu_dark,bev=0.03)
        box((1.75,0,-0.20),(2.35,1.28,0.06),alu,bev=0.02)
        # central boss with bore
        cyl((1.75,0,-0.02),0.58,0.34,alu)
        cyl((1.75,0,0.10),0.30,0.14,holem)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.30,minor_radius=0.028,major_segments=64,minor_segments=10,location=(1.75,0,0.16))
        bpy.context.object.data.materials.append(alu_dark)
        # toolpath arcs on pocket floor
        for r in (0.72,0.86,1.00):
            bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=0.012,major_segments=96,minor_segments=8,location=(1.75,0,-0.165))
            t=bpy.context.object; t.scale=(1.25,0.72,0.5); t.data.materials.append(alu_dark)
        # corner bolt holes with chamfer rings
        for dx,dy in [(-1.42,-0.82),(1.42,-0.82),(-1.42,0.82),(1.42,0.82)]:
            cyl((1.75+dx,dy,-0.22),0.145,0.10,holem)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.16,minor_radius=0.022,major_segments=48,minor_segments=10,location=(1.75+dx,dy,-0.20))
            bpy.context.object.data.materials.append(alu_dark)
        # side machining grooves
        for i in range(4):
            box((1.75,-1.135,-1.05+i*0.22),(3.3,0.02,0.035),alu_dark)
        area((-5,-3,4.5),2600,7,(1,0.93,0.84),look=(1.75,0,-0.4))
        area((6,-2.5,3.5),1000,5,(0.88,0.94,1),look=(1.75,0,-0.4))
        strip((1.75,-4.5,5.8),(7,1.1,1),(1,0.96,0.90),7,rot=(math.radians(42),0,0))
        cam((-2.2,-10.5,3.4),(0.60,0,-0.55),lens=60,fstop=5.6)
    elif scene_name == 'ribbedglass':
        # FINAL FIX batch1f: dark charcoal backdrop (was washed beige), crisp
        # ribs — lower roughness, narrower flutes, dark gaps, raking side
        # light, no coloured diagonal smears behind the glass.
        cyclorama((0.016,0.018,0.022), fz=-1.92)
        sc.cycles.transmission_bounces=12
        frost = glass('frost',(0.90,0.86,0.78),rough=0.13,ior=1.5)
        bronze = mat('bronze',(0.20,0.14,0.09),rough=0.30,metal=1.0)
        # single warm glow behind panel — clean, no colour blobs
        box((2.19,0.95,0),(2.50,0.08,2.90),emit('backglow',(1.0,0.84,0.62),1.35))
        for i in range(13):
            cyl((0.94+i*0.208,0.18,0),0.108,2.98,frost,verts=64)
        box((2.19,0.18,1.57),(2.95,0.34,0.16),bronze,bev=0.02)
        box((2.19,0.18,-1.57),(2.95,0.34,0.16),bronze,bev=0.02)
        box((0.76,0.18,0),(0.14,0.34,3.28),bronze,bev=0.02)
        box((3.62,0.18,0),(0.14,0.34,3.28),bronze,bev=0.02)
        area((-5.5,-3.0,2.6),1800,5,(1,0.94,0.86),look=(2.2,0,0))  # raking key
        area((5,-3,3),500,5,(1,0.92,0.80),look=(2.2,0,0))
        strip((-2.8,-3.4,2.8),(0.35,4.4,1),(1,0.95,0.88),9,rot=(0,math.radians(42),math.radians(6)))
        cam((-3.2,-12.0,1.35),(0.55,0,-0.08),lens=62,fstop=8.0)
    elif scene_name == 'plinth':
        # SPARE: dark stone plinth — buyer: product display / luxury editorial.
        # Bright warm studio, stepped basalt, left negative space for product/text.
        cyclorama((0.30,0.27,0.23), fz=-1.72)
        stone = brushed(mat('basalt',(0.020,0.019,0.020),rough=0.66,metal=0.05),scale=(20,20,20),strength=0.65,rmin=0.50,rmax=0.78)
        stone2 = brushed(mat('basalt2',(0.028,0.027,0.026),rough=0.58,metal=0.05),scale=(26,26,26),strength=0.60,rmin=0.44,rmax=0.70)
        brass = mat('brass',(0.55,0.38,0.16),rough=0.30,metal=1.0)
        box((1.90,0,-1.54),(2.70,1.85,0.36),stone,bev=0.03)
        box((1.90,0,-0.82),(2.15,1.48,1.10),stone2,bev=0.03)
        box((1.90,0,-0.13),(2.42,1.66,0.30),stone,bev=0.025)
        box((1.90,-0.845,-0.13),(2.42,0.02,0.045),brass)  # brass inlay line, front
        area((-4.5,-4,5),2400,7,(1,0.94,0.86),look=(1.9,0,-0.6))
        area((6,-3,3),800,5,(0.92,0.95,1),look=(1.9,0,-0.6))
        area((5.8,3.2,4.2),5600,3.5,(1,0.68,0.38),look=(2.6,0,0.0))  # warm rim from behind-right
        strip((5.2,1.8,2.2),(0.35,3.6,1),(1,0.66,0.36),14,rot=(0,math.radians(-48),math.radians(-10)))
        cam((-1.2,-11.5,1.9),(0.30,0,-0.55),lens=60,fstop=5.6)
    elif scene_name == 'louvers':
        # NEW batch1f: architectural aluminium louver fin array — buyer:
        # architecture / facade / interior. Horizontal angled slats, warm
        # light through the gaps, dark charcoal studio, panel right-third,
        # clean negative space left. Distinct from ribbed glass (vertical).
        cyclorama((0.014,0.016,0.020), fz=-1.95)
        alu = brushed(mat('louveralu',(0.44,0.435,0.42),rough=0.34,metal=1.0),
                      scale=(40,1.5,1.5),strength=0.05,rmin=0.24,rmax=0.40)
        frame_m = mat('louverframe',(0.030,0.030,0.033),rough=0.38,metal=0.85)
        px = 2.05  # panel centre x
        # warm glow wall behind slats — light reads through every gap
        box((px,0.95,0),(2.52,0.08,2.95),emit('louverglow',(1.0,0.80,0.55),1.7))
        # angled slats: thin bevelled blades tilted like real louvers
        for i in range(12):
            z = 1.45 - i*0.264
            box((px,0.10,z),(2.78,0.44,0.045),alu,rot=(math.radians(-46),0,0),bev=0.012)
        # side channels + head/sill frame
        box((px-1.46,0.10,0),(0.13,0.42,3.30),frame_m,bev=0.02)
        box((px+1.46,0.10,0),(0.13,0.42,3.30),frame_m,bev=0.02)
        box((px,0.10,1.68),(3.05,0.42,0.15),frame_m,bev=0.02)
        box((px,0.10,-1.68),(3.05,0.42,0.15),frame_m,bev=0.02)
        area((-5,-3.5,4.2),2200,6,(1,0.94,0.86),look=(px,0,0))
        area((6,-3,2.2),650,5,(0.97,0.95,0.92),look=(px,0,0))
        strip((-2.6,-3.6,3.6),(0.4,4.6,1),(1,0.94,0.84),9,rot=(0,math.radians(40),math.radians(10)))
        cam((-2.9,-12.2,1.30),(0.45,0,-0.05),lens=62,fstop=7.1)

    elif scene_name == 'carbonseam':
        # BATCH1g LESSON: tight macro, surface fills frame edge-to-edge.
        # No floating panel/box, no empty studio backdrop. Carbon weave left,
        # overlapping titanium plate + seam screws right, diagonal seam.
        # --- carbon fibre twill shader (checker-masked crossed waves) ---
        cm = bpy.data.materials.new('carbon'); cm.use_nodes = True; nt = cm.node_tree
        b = nt.nodes['Principled BSDF']
        b.inputs['Metallic'].default_value = 0.25; b.inputs['Roughness'].default_value = 0.34
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.85
        if 'Coat Roughness' in b.inputs: b.inputs['Coat Roughness'].default_value = 0.12
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1, 1, 1)
        chk = nt.nodes.new('ShaderNodeTexChecker'); chk.inputs['Scale'].default_value = 17
        chk.inputs['Color1'].default_value = (0.020,0.022,0.026,1)
        chk.inputs['Color2'].default_value = (0.055,0.060,0.068,1)
        wv1 = nt.nodes.new('ShaderNodeTexWave'); wv1.wave_type='BANDS'; wv1.bands_direction='X'
        wv1.inputs['Scale'].default_value = 17; wv1.inputs['Distortion'].default_value = 0
        wv2 = nt.nodes.new('ShaderNodeTexWave'); wv2.wave_type='BANDS'; wv2.bands_direction='Y'
        wv2.inputs['Scale'].default_value = 17
        mixw = nt.nodes.new('ShaderNodeMix'); mixw.data_type='FLOAT'
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.55; bump.inputs['Distance'].default_value=0.015
        ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs[3].default_value=0.20; ramp.inputs[4].default_value=0.46
        for src in (chk, wv1, wv2): nt.links.new(tc.outputs['Object'], src.inputs['Vector'])
        nt.links.new(chk.outputs['Fac'], mixw.inputs[0])
        nt.links.new(wv1.outputs['Fac'], mixw.inputs[2]); nt.links.new(wv2.outputs['Fac'], mixw.inputs[3])
        nt.links.new(mixw.outputs[0], bump.inputs['Height']); nt.links.new(bump.outputs[0], b.inputs['Normal'])
        nt.links.new(mixw.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Roughness'])
        nt.links.new(chk.outputs['Color'], b.inputs['Base Color'])
        # carbon sheet: oversized, cropped by frame on every side
        box((0, 0.25, 0), (13, 0.5, 7.5), cm)
        # titanium plate overlapping from right, diagonal leading edge
        ti = brushed(mat('titanium2',(0.42,0.44,0.47),rough=0.30,metal=1.0),
                     scale=(1.2,34,1.2),strength=0.035,rmin=0.20,rmax=0.38)
        plate = box((3.55,-0.18,0),(6.4,0.36,8.2),ti,rot=(0,0,math.radians(-7)),bev=0.035)
        # dark seam shadow strip under plate edge
        box((0.62,-0.02,0),(0.10,0.06,8.2),mat('seamdark',(0.006,0.006,0.007),rough=0.8),rot=(0,0,math.radians(-7)))
        # countersunk torx screws along seam (dark socket + slot cross)
        screw = mat('screw',(0.16,0.17,0.19),rough=0.28,metal=1.0)
        socket = mat('socket',(0.008,0.008,0.009),rough=0.6,metal=0.4)
        for i,z in enumerate((-1.95,-0.65,0.65,1.95)):
            x = 1.18 - math.tan(math.radians(7))*z
            cyl((x,-0.40,z),0.21,0.10,screw,rot=(math.radians(90),0,0))
            cyl((x,-0.46,z),0.095,0.06,socket,rot=(math.radians(90),0,0),verts=6)
        area((-5,-4,3.2),2400,6,(1,0.93,0.84),look=(0.6,0,0))
        area((5,-3.5,-2.5),700,5,(0.90,0.94,1),look=(2.5,0,0))
        strip((-1.5,-4.2,3.4),(5.5,0.55,1),(1,0.95,0.88),8,rot=(math.radians(45),0,math.radians(-12)))
        cam((-0.9,-9.8,1.0),(0.30,0,-0.05),lens=66,fstop=6.3)
    elif scene_name == 'fiberport':
        # BATCH1g: faceplate fills whole frame; port macro right-of-centre,
        # cable exits frame bottom-right. No floating object, no backdrop.
        face = brushed(mat('faceplate',(0.030,0.032,0.037),rough=0.42,metal=0.85),
                       scale=(55,1.5,1.5),strength=0.05,rmin=0.32,rmax=0.50)
        box((0,0.30,0),(13,0.6,7.5),face)
        steel = mat('portsteel',(0.48,0.50,0.54),rough=0.24,metal=1.0)
        darkm = mat('portdark',(0.014,0.015,0.018),rough=0.34,metal=0.85)
        px, pz = 1.35, 0.30
        # recessed circular well + stepped rings (torus = open, no cap hiding centre)
        cyl((px,-0.02,pz),1.72,0.10,mat('well',(0.010,0.011,0.013),rough=0.55,metal=0.5),rot=(math.radians(90),0,0))
        for rr,mm,yy,m_ in [(1.62,0.14,-0.10,steel),(1.34,0.11,-0.20,darkm),(1.08,0.10,-0.30,steel)]:
            bpy.ops.mesh.primitive_torus_add(major_radius=rr,minor_radius=mm,major_segments=128,minor_segments=20,location=(px,yy,pz),rotation=(math.radians(90),0,0))
            bpy.context.object.data.materials.append(m_)
        # knurl ticks on outer ring
        for i in range(72):
            a=i/72*math.tau
            box((px+1.62*math.cos(a),-0.16,pz+1.62*math.sin(a)),(0.05,0.14,0.09),darkm,rot=(0,-a,0),bev=0.01)
        # ceramic ferrule + fibre core (warm amber point, restrained)
        cyl((px,-0.34,pz),0.46,0.22,mat('ceramic',(0.72,0.70,0.66),rough=0.32,metal=0.0),rot=(math.radians(90),0,0))
        cyl((px,-0.47,pz),0.22,0.08,darkm,rot=(math.radians(90),0,0))
        cyl((px,-0.52,pz),0.075,0.05,emit('fibre',(1.0,0.62,0.22),2.6),rot=(math.radians(90),0,0))
        # second smaller port cropped by left frame edge (depth, not floating)
        cyl((-3.55,-0.02,1.15),0.95,0.10,darkm,rot=(math.radians(90),0,0))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.88,minor_radius=0.09,major_segments=96,minor_segments=16,location=(-3.55,-0.14,1.15),rotation=(math.radians(90),0,0))
        bpy.context.object.data.materials.append(steel)
        cyl((-3.55,-0.20,1.15),0.34,0.14,mat('ceramic2',(0.66,0.64,0.60),rough=0.35),rot=(math.radians(90),0,0))
        # corner screws cropped by frame
        for sx,sz in [(-3.9,2.15),(4.15,2.15),(-3.9,-2.15)]:
            cyl((sx,-0.06,sz),0.17,0.10,steel,rot=(math.radians(90),0,0))
            box((sx,-0.12,sz),(0.22,0.05,0.045),darkm,rot=(0,math.radians(28),0))
        # thick cable from port sweeping out bottom-right, grounded on plate
        cu=bpy.data.curves.new('cable','CURVE'); cu.dimensions='3D'
        cu.bevel_depth=0.20; cu.bevel_resolution=10; cu.use_fill_caps=True
        sp=cu.splines.new('BEZIER'); pts=[(px+0.7,-0.75,pz-1.15),(3.1,-0.95,-1.15),(4.6,-1.0,-2.3),(6.2,-1.0,-3.4)]
        sp.bezier_points.add(len(pts)-1)
        for bp,co in zip(sp.bezier_points,pts):
            bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
        cob=bpy.data.objects.new('cable',cu); sc.collection.objects.link(cob)
        cob.data.materials.append(mat('cablem',(0.016,0.016,0.018),rough=0.52,metal=0.05))
        # connector boot where cable meets port
        cyl((px+0.72,-0.62,pz-1.18),0.27,0.85,darkm,rot=(math.radians(38),0,math.radians(-38)))
        area((-4.5,-4,3.6),2300,6,(1,0.94,0.86),look=(px,0,pz))
        area((5.5,-3,-2.0),650,5,(0.90,0.94,1),look=(px,0,pz))
        strip((-2.2,-4.0,3.2),(4.8,0.5,1),(1,0.95,0.88),8,rot=(math.radians(45),0,math.radians(-10)))
        cam((-1.0,-10.6,1.05),(0.35,0,0.05),lens=62,fstop=6.3)
    elif scene_name == 'concretecorner':
        # BATCH1g: architectural corner fills frame — concrete wall left,
        # steel flange right, bolted seam, raking light. Nothing floats.
        conc = brushed(mat('concrete',(0.20,0.195,0.185),rough=0.88,metal=0.0),
                       scale=(16,16,16),strength=0.85,rmin=0.72,rmax=0.95)
        # left wall plane oversized/cropped; slight angle = real corner
        box((-2.6,0.55,0),(8.6,0.7,7.6),conc,rot=(0,0,0))
        # formwork panel seams (thin recessed dark lines) + tie holes
        seam = mat('formseam',(0.10,0.098,0.092),rough=0.9)
        box((-2.2,0.17,0),(0.035,0.06,7.6),seam)
        box((-2.6,0.17,1.35),(8.6,0.06,0.035),seam)
        holem = mat('tiehole',(0.045,0.043,0.040),rough=0.95)
        for hx,hz in [(-3.6,2.25),(-0.8,2.25),(-3.6,-0.55),(-0.8,-0.55),(-3.6,-2.2)]:
            cyl((hx,0.16,hz),0.13,0.08,holem,rot=(math.radians(90),0,0))
            bpy.ops.mesh.primitive_torus_add(major_radius=0.13,minor_radius=0.018,major_segments=48,minor_segments=8,location=(hx,0.13,hz),rotation=(math.radians(90),0,0))
            bpy.context.object.data.materials.append(seam)
        # right steel flange plate, proud of wall, cropped right/top/bottom
        steel = brushed(mat('flange',(0.13,0.135,0.14),rough=0.46,metal=1.0),
                        scale=(1.4,42,1.4),strength=0.10,rmin=0.34,rmax=0.58)
        box((3.55,-0.05,0),(4.6,0.55,8.0),steel,bev=0.03)
        # shadow gap between concrete and steel
        box((1.22,0.10,0),(0.14,0.30,8.0),mat('gap',(0.008,0.008,0.008),rough=0.95))
        # hex bolts down the flange with washers
        bolt = mat('bolt',(0.34,0.35,0.37),rough=0.30,metal=1.0)
        for bz in (-1.95,-0.65,0.65,1.95):
            cyl((2.05,-0.38,bz),0.30,0.10,bolt,rot=(math.radians(90),0,0))
            cyl((2.05,-0.52,bz),0.21,0.20,bolt,rot=(math.radians(90),0,0),verts=6)
        # subtle rust weep under two bolts (thin warm-brown streak, muted)
        rust = mat('rust',(0.16,0.075,0.035),rough=0.92)
        for bz in (0.65,-0.65):
            box((2.05,-0.335,bz-0.48),(0.07,0.015,0.55),rust)
        area((-6,-3.2,3.4),3000,6,(1,0.90,0.78),look=(0.4,0,0))   # raking key
        area((5,-4,-2.6),600,5,(0.90,0.94,1),look=(3.2,0,0))
        strip((-3.4,-3.6,3.6),(4.6,0.5,1),(1,0.92,0.80),7,rot=(math.radians(48),0,math.radians(-14)))
        cam((-1.3,-10.2,1.05),(0.45,0,-0.05),lens=64,fstop=7.1)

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
