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
        # REDO (no-drop rule): chrome streams edge-to-edge, bright studio,
        # reflection bands — no floating black boomerang.
        cyclorama((0.028,0.034,0.044), fz=-2.6)  # dark studio: chrome bands contrast, no white rope
        chrome = mat('chrome', (0.55, 0.59, 0.64), rough=0.17, metal=1.0)  # satin, no clipped bands  # satin chrome, highlights not clipped  # grey chrome, highlights stay below clip
        def stream(pts, radii, depth):
            cu=bpy.data.curves.new('stream','CURVE'); cu.dimensions='3D'
            cu.bevel_depth=depth; cu.bevel_resolution=12; cu.use_fill_caps=True; cu.taper_object=None
            sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
            for bp,co,r in zip(sp.bezier_points,pts,radii):
                bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'; bp.radius=r
            ob=bpy.data.objects.new('stream',cu); sc.collection.objects.link(ob)
            ob.data.materials.append(chrome); return ob  # flattened ribbon, not round pipe/hose
        stream([(-6.5,0.5,-1.7),(-3.2,0.1,-0.5),(-0.4,-0.15,0.35),(2.6,0.05,0.15),(6.5,0.5,1.5)],
               [0.75,1.05,1.25,1.0,0.7], 0.42)
        stream([(-6.5,-0.7,1.15),(-2.8,-0.45,0.55),(0.6,-0.55,-0.35),(3.6,-0.35,-0.75),(6.5,-0.6,-1.9)],
               [0.55,0.8,0.95,0.75,0.5], 0.30)
        # NO droplet bumps (read as eyeballs/bumps) — pure flowing ribbons
        strip((0.4,-3.2,5.6),(9,1.5,1),(1,0.97,0.93),4.5)  # softer top band
        strip((0.2,-6.2,0.4),(8.5,1.9,1),(0.92,0.94,0.97),3.2,rot=(math.radians(90),0,0))
        strip((-4.6,-3.4,1.8),(0.55,5,1),(1,0.93,0.84),9,rot=(0,math.radians(45),math.radians(12)))
        strip((5.4,-3.0,0.6),(0.5,4.6,1),(0.88,0.94,1),7,rot=(0,math.radians(-48),math.radians(-10)))
        for loc,rot in [((0.4,-7.8,-0.6),(math.radians(90),0,0)),((7.6,-1.6,1.2),(0,math.radians(-58),0))]:
            bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
            card=bpy.context.object; card.scale=(8,4.5,1)
            card.data.materials.append(mat('negcard',(0.005,0.005,0.006),rough=0.95))
            card.visible_camera=False
        area((-3.5,-4.5,4.6),2200,6,(1,0.94,0.88),look=(0.6,0,0))
        cam((-0.6,-11.8,1.15),(0.35,0,-0.1),lens=60,fstop=6.3)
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
        # REDO: bubble cluster, subtle thin-film, no neon donut ring.
        cyclorama((0.17,0.34,0.38), fz=-3.0)  # bright teal shows through film  # luminous teal: transparent film centres show light, not black balls
        sc.cycles.transmission_bounces = 12
        m=bpy.data.materials.new('film'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
        out=nt.nodes.new('ShaderNodeOutputMaterial')
        transp=nt.nodes.new('ShaderNodeBsdfTransparent'); transp.inputs['Color'].default_value=(0.97,0.98,1,1)
        glossy=nt.nodes.new('ShaderNodeBsdfGlossy'); glossy.inputs['Roughness'].default_value=0.24  # soft arc highlights, not hard spots
        lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=0.35
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        stops=[(0.0,(0.92,0.96,1.0,1)),(0.35,(0.94,0.90,1.0,1)),(0.58,(1.0,0.92,0.94,1)),
               (0.80,(1.0,0.96,0.86,1)),(1.0,(0.90,1.0,0.94,1))]  # near-white pastel rim
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = stops[0]
        ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = stops[-1]
        for pos,col in stops[1:-1]:
            e=ramp.color_ramp.elements.new(pos); e.color=col
        fres=nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value=1.33
        mix=nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(lw.outputs['Facing'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], glossy.inputs['Color'])
        boost=nt.nodes.new('ShaderNodeMath'); boost.operation='MULTIPLY_ADD'
        boost.inputs[1].default_value=0.20  # very thin film  # THIN rim only, centre clear  # luminous rim (softbox arcs), centre stays clear  # thinner film rim, no dark glass-ball edge; boost.inputs[2].default_value=0.0  # thin rim only
        clamp=nt.nodes.new('ShaderNodeClamp')
        nt.links.new(fres.outputs['Fac'], boost.inputs[0])
        nt.links.new(boost.outputs[0], clamp.inputs['Value'])
        nt.links.new(clamp.outputs['Result'], mix.inputs['Fac'])
        nt.links.new(transp.outputs[0], mix.inputs[1]); nt.links.new(glossy.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
        bubbles=[(1.95,0.1,0.20,0.92),(3.35,1.0,1.15,0.46),(0.55,0.8,1.25,0.40),
                 (3.25,0.5,-0.95,0.55),(0.35,0.3,-0.85,0.33),(1.25,1.6,1.85,0.27),
                 (4.05,1.4,0.10,0.30),(-0.55,1.2,0.30,0.24),(2.35,2.0,-1.65,0.26)]
        for x,y,z,r in bubbles: sphere((x,y,z),r,m)
        # long soft strips -> thin arc highlights, no square softbox spots in bubbles
        strip((-5.5,-4.5,4.2),(0.55,5.5,1),(0.82,0.90,1.0),9,rot=(0,math.radians(42),math.radians(18)))  # long softbox
        strip((7.5,-4.2,2.4),(0.5,4.6,1),(1.0,0.88,0.94),9,rot=(0,math.radians(-46),math.radians(-14)))
        strip((1.9,-4.6,6.4),(6.5,0.7,1),(1.0,0.96,0.88),10,rot=(math.radians(48),0,math.radians(-8)))
        strip((1.9,5.5,2.6),(7.0,3.2,1),(0.55,0.75,0.85),5.0,rot=(math.radians(90),0,0))  # back glow through film
        # NO front card: rectangle reflected in bubble centres
        # NO area light: its rectangle reflected as square spots in every bubble
        cam((-0.7,-11.6,1.05),(0.45,0,0.05),lens=62,fstop=4.5)
    elif scene_name in ('metalwave', 'gold'):
        # REDO both: metalwave = raking-light titanium crest, dark troughs;
        # gold = molten pour into ingot mould (grounded event, not orange dune).
        if scene_name == 'metalwave':
            cyclorama((0.018,0.024,0.034), fz=-3.0)  # dark studio, crest sheen contrasts
            bpy.ops.mesh.primitive_grid_add(x_subdivisions=420, y_subdivisions=240, size=2, location=(0,0,-0.7))  # fine mesh: no low-poly facets
            wave=bpy.context.object; wave.scale=(7.5,4.8,1); bpy.ops.object.transform_apply(scale=True)
            for v in wave.data.vertices:
                x,y=v.co.x,v.co.y
                env=0.15+0.85/(1+math.exp(-(x-0.1)*0.55))
                v.co.z += env*(0.48*math.sin(x*0.72+y*0.34+0.8)+0.13*math.sin(x*1.6-y*0.6+1.4))  # gentler, no foreground black trough
            bpy.ops.object.shade_smooth()
            mm=brushed(mat('titanium',(0.34,0.38,0.44),rough=0.34,metal=1.0),  # satin, trough lifts
                       scale=(1.0,30,1.0),strength=0.02,rmin=0.13,rmax=0.26)  # bright crest sheen
            # NO voronoi dimple bump: it faceted into hammered foil / low-poly triangles
            if 'Anisotropic' in mm.node_tree.nodes['Principled BSDF'].inputs:
                mm.node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value=0.7
            wave.data.materials.append(mm)
            area((-7.5,-2.2,2.0),3400,6,(1,0.90,0.76),look=(1.2,0.3,-0.4))
            area((6,-3,4.6),1600,6,(0.85,0.92,1),look=(1.5,0,-0.4))  # fill trough, no black blob
            strip((2.2,-4.6,5.4),(7.5,0.8,1),(1,0.96,0.90),8,rot=(math.radians(44),0,math.radians(-6)))
            area((0.5,-6.5,0.8),3800,7,(0.88,0.93,1),look=(1.2,0.5,-0.7))  # strong front fill: trough never black
            cam((-1.6,-10.2,2.35),(0.45,0.6,-0.55),lens=66,fstop=6.3)
        else:
            cyclorama((0.010,0.008,0.006), fz=-1.85)  # near-black warm, gold is the light
            stone=brushed(mat('darkstone',(0.030,0.028,0.026),rough=0.7,metal=0.05),
                          scale=(18,18,18),strength=0.5,rmin=0.55,rmax=0.82)
            box((1.85,0.25,-1.72),(5.6,3.4,0.28),stone,bev=0.03)
            # ingot mould: trapezoid block with glowing pool on top
            mould=mat('mould',(0.05,0.045,0.042),rough=0.5,metal=0.85)
            box((1.85,0.15,-1.28),(2.5,1.55,0.62),mould,bev=0.05)
            box((1.85,0.15,-0.99),(1.80,0.96,0.07),mat('pool',(0.62,0.36,0.055),rough=0.16,metal=1.0,**{'Emission Color':(1.0,0.30,0.02,1),'Emission Strength':0.10}),bev=0.03)  # recessed, darker metallic pool
            goldm=mat('molten',(0.66,0.39,0.06),rough=0.15,metal=1.0,
                      **{'Emission Color':(1.0,0.30,0.02,1),'Emission Strength':0.09})  # metallic contrast, not flat orange
            cu=bpy.data.curves.new('pour','CURVE'); cu.dimensions='3D'
            cu.bevel_depth=0.115; cu.bevel_resolution=10; cu.use_fill_caps=True
            sp=cu.splines.new('BEZIER')
            pts=[(1.05,-0.15,3.1),(1.30,-0.10,1.15),(1.62,-0.02,-0.05),(1.82,0.08,-0.88)]  # from beyond top edge
            sp.bezier_points.add(len(pts)-1)
            for bp,co,r in zip(sp.bezier_points,pts,[1.25,0.95,0.72,0.55]):
                bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'; bp.radius=r
            pob=bpy.data.objects.new('pour',cu); sc.collection.objects.link(pob)
            pob.data.materials.append(goldm)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.34,minor_radius=0.055,major_segments=64,minor_segments=16,location=(1.82,0.08,-0.93))
            bpy.context.object.data.materials.append(goldm)  # meniscus ring where stream lands
            # NO crucible blob at top (read as black lamp); stream enters from frame top
            # reflection cards: bright/dark bands give molten gold its metallic read
            strip((-3.6,-3.6,2.6),(0.5,5.0,1),(1,0.90,0.70),10,rot=(0,math.radians(42),math.radians(8)))
            strip((6.4,-3.2,1.8),(0.45,4.2,1),(0.95,0.90,0.82),7,rot=(0,math.radians(-46),math.radians(-8)))
            # NO splash droplets (eyeball read)
            area((-4.5,-4,4.2),1500,6,(1,0.90,0.78),look=(1.85,0,-0.7))
            area((1.85,-1.6,-0.2),260,2.2,(1,0.55,0.16),look=(1.85,0.3,-1.4))
            area((6,-3,2.6),500,5,(0.92,0.94,1),look=(1.85,0,-0.7))
            strip((1.85,-4.4,4.8),(6,0.7,1),(1,0.90,0.72),9,rot=(math.radians(46),0,0))
            strip((-2.8,-3.8,2.2),(0.4,4.4,1),(1,0.88,0.66),8,rot=(0,math.radians(44),math.radians(10)))
            cam((-1.5,-11.2,1.35),(0.55,0,-0.35),lens=60,fstop=5.6)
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
        # REDO: lens barrel 3/4 resting on surface, glass front element with
        # coating reflection, iris hole behind glass — no pinwheel star.
        cyclorama((0.028,0.036,0.048), fz=-1.78)
        cx, cz = 1.55, -0.18
        barrel=brushed(mat('barrel',(0.022,0.023,0.026),rough=0.40,metal=0.65),
                       scale=(30,2,30),strength=0.08,rmin=0.32,rmax=0.48)
        darkm=mat('darkmetal',(0.014,0.015,0.018),rough=0.30,metal=0.8)
        brass=mat('brass',(0.52,0.36,0.15),rough=0.28,metal=1.0)
        cyl((cx,0.55,cz),1.52,2.1,barrel,rot=(math.radians(90),0,0))
        for i in range(96):
            a=i/96*math.tau
            box((cx+1.535*math.cos(a),0.05,cz+1.535*math.sin(a)),(0.045,0.85,0.07),darkm,rot=(0,-a,0),bev=0.012)
        bpy.ops.mesh.primitive_torus_add(major_radius=1.53,minor_radius=0.024,major_segments=128,minor_segments=12,location=(cx,-0.42,cz),rotation=(math.radians(90),0,0))
        bpy.context.object.data.materials.append(brass)
        for rr,mm,yy in [(1.44,0.15,-0.52),(1.26,0.09,-0.68)]:
            bpy.ops.mesh.primitive_torus_add(major_radius=rr,minor_radius=mm,major_segments=128,minor_segments=20,location=(cx,yy,cz),rotation=(math.radians(90),0,0))
            bpy.context.object.data.materials.append(darkm)
        # interior: dark chamber + iris blades forming round-ish hole
        cyl((cx,-0.30,cz),1.22,0.06,mat('chamber',(0.006,0.006,0.008),rough=0.7,metal=0.3),rot=(math.radians(90),0,0))
        cyl((cx,-0.34,cz),0.42,0.05,emit('deepglow',(0.20,0.11,0.05),0.5),rot=(math.radians(90),0,0))
        bladem=mat('blade',(0.030,0.031,0.035),rough=0.46,metal=0.55)
        for i in range(8):
            a=i/8*math.tau
            box((cx+0.72*math.cos(a),-0.46,cz+0.72*math.sin(a)),(0.95,0.035,0.62),bladem,
                rot=(0,-a+math.radians(52),0),bev=0.015)
        # front glass element (convex disc) with subtle coating sheen
        sc.cycles.transmission_bounces=12
        gm=glass('frontglass',(0.86,0.92,0.94),rough=0.025,ior=1.52)
        cyl((cx,-0.72,cz),1.18,0.07,gm,rot=(math.radians(90),0,0))
        area((-4.5,-4.5,4.2),2600,6,(1,0.94,0.86),look=(cx,0,cz))
        area((6.5,-3,2.6),800,5,(0.94,0.95,0.96),look=(cx,0,cz))
        strip((-3.4,-3.6,3.6),(0.42,4.8,1),(1,0.93,0.82),11,rot=(0,math.radians(40),math.radians(14)))
        strip((4.9,-3.8,2.2),(0.36,3.8,1),(0.72,0.88,0.92),6,rot=(0,math.radians(-44),math.radians(-12)))
        cam((-2.6,-12.4,1.7),(0.35,0,-0.15),lens=62,fstop=6.3)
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
        # REDO: fluted glass wall edge-to-edge, warm diffused light behind,
        # diagonal falloff — no floating blown panel.
        cyclorama((0.012,0.013,0.016), fz=-2.6)
        sc.cycles.transmission_bounces=12
        frost=glass('frost',(0.36,0.34,0.30),rough=0.18,ior=1.51)  # smoked amber glass  # grey-amber glass, NOT cream opaque
        bronze=mat('bronze',(0.16,0.11,0.07),rough=0.32,metal=1.0)
        box((2.9,1.15,0),(7.0,0.10,6.4),emit('backglow',(0.95,0.78,0.56),0.07))  # dim warm, no cream wash
        box((-3.35,1.15,0),(4.6,0.10,6.4),emit('calmglow',(0.16,0.20,0.26),0.06))  # dark backing behind calm zone
        for i in range(27):  # ribs across frame; left ribs over dark backing = calm zone, no hard split
            cyl((-1.55+i*0.315,0.35,0),0.155,6.2,frost,verts=48)
        box((-2.55,2.30,0),(6.2,0.08,6.2),mat('calmglass',(0.018,0.022,0.028),rough=0.22,metal=0.1))  # smooth dark panel, no grainy glass, no beige gap
        box((0.6,0.30,2.02),(11.5,0.42,0.17),bronze,bev=0.02)
        box((0.6,0.30,-2.02),(11.5,0.42,0.17),bronze,bev=0.02)
        area((-6,-3.2,2.8),2000,6,(1,0.94,0.86),look=(1.2,0,0))
        area((6.5,-3,1.6),420,5,(1,0.92,0.80),look=(1.2,0,0))
        strip((-3.2,-3.8,3.2),(0.38,5.0,1),(1,0.95,0.88),9,rot=(0,math.radians(44),math.radians(6)))
        cam((-1.2,-12.6,0.55),(0.55,0,-0.05),lens=62,fstop=8.0)  # level rails, no diagonal crop
    elif scene_name == 'plinth':
        # REDO: moody studio, tall basalt plinth, light pool on top,
        # dramatic rim — no shoebox on beige.
        cyclorama((0.006,0.006,0.007), fz=-1.95)
        stone=brushed(mat('basalt',(0.115,0.110,0.102),rough=0.82,metal=0.0),  # visible grey stone
                      scale=(22,22,22),strength=0.85,rmin=0.62,rmax=0.90)  # stone grain visible, not black box
        stone2=brushed(mat('basalt2',(0.082,0.079,0.074),rough=0.85,metal=0.0),
                       scale=(28,28,28),strength=0.8,rmin=0.66,rmax=0.92)
        brass=mat('brass',(0.52,0.36,0.15),rough=0.30,metal=1.0)
        box((1.95,0,-1.78),(2.85,2.0,0.34),stone,bev=0.03)
        box((1.95,0,-0.72),(2.05,1.5,1.85),stone2,bev=0.03)
        box((1.95,0,0.36),(2.45,1.78,0.32),stone,bev=0.025)
        # NO brass trim line (decorative strip read)
        area((-4.8,-4,5.2),750,3,(1,0.93,0.84),look=(1.95,0,-0.5))  # faces modelled, grain reads  # model faces, minimal backdrop spill
        area((1.95,-0.6,6.5),650,1.6,(1,0.95,0.88),look=(1.95,0,0.45))  # tight pool, less beige spill on backdrop
        area((5.2,-0.5,3.6),1500,1.8,(1,0.70,0.42),look=(2.5,0,0.2))  # rim from front-side, no backdrop wash
        strip((5.4,-2.8,2.4),(0.34,3.8,1),(1,0.68,0.38),6,rot=(0,math.radians(-50),math.radians(-10)))  # rim strip in front, backdrop stays dark
        strip((-3.8,-4.2,4.6),(4.2,0.5,1),(1,0.94,0.86),3,rot=(math.radians(48),0,math.radians(-10)))
        cam((-1.7,-11.8,1.85),(0.35,0,-0.55),lens=60,fstop=5.6)
    elif scene_name == 'louvers':
        # REDO: facade louvers edge-to-edge, sun stripes + shadow gaps,
        # angled camera — no floating vent box.
        cyclorama((0.016,0.018,0.022), fz=-2.8)
        alu=brushed(mat('louveralu',(0.40,0.40,0.395),rough=0.34,metal=1.0),
                    scale=(40,1.5,1.5),strength=0.05,rmin=0.24,rmax=0.40)
        wall=brushed(mat('backwall',(0.10,0.095,0.088),rough=0.85,metal=0.0),
                     scale=(12,12,12),strength=0.4,rmin=0.7,rmax=0.92)
        box((0.7,1.05,0),(12.5,0.5,7.0),wall)
        for i in range(15):
            z=2.35-i*0.335
            box((0.7,0.15,z),(11.5,0.62,0.05),alu,rot=(math.radians(-48),0,0),bev=0.012)
        frame_m=mat('louverframe',(0.028,0.028,0.031),rough=0.38,metal=0.85)
        for fx in (-2.1,0.7,3.5):
            box((fx,-0.05,0),(0.14,0.5,5.6),frame_m,bev=0.02)
        area((-6.5,-3.5,5.0),4200,5,(1,0.90,0.76),look=(0.9,0.4,-0.2))
        area((6,-3.5,1.8),600,5,(0.92,0.95,1),look=(0.9,0,0))
        strip((-3.4,-4.0,4.2),(4.6,0.5,1),(1,0.93,0.82),7,rot=(math.radians(50),0,math.radians(-12)))
        cam((-3.6,-11.4,1.5),(0.65,0.2,-0.15),lens=62,fstop=7.1)
    elif scene_name == 'carbonseam':
        # BATCH1h (Gemini: no kitbash): PURE carbon panel, true 2x2 twill.
        # Titanium plate + screws deleted. Procedural twill texture: warp tow
        # floats over 2 weft, under 2, shifted 1 per row = diagonal rib.
        # Filaments run along each tow; over-tow has no end gap (continuous).
        S, N = 768, 8
        cimg = bpy.data.images.new('twill_col', S, S, alpha=False)
        bimg = bpy.data.images.new('twill_bump', S, S, alpha=False)
        cpix = [0.0]*(S*S*4); bpix = [0.0]*(S*S*4)
        for py in range(S):
            v = py/S; j = int(v*N); fv = v*N-j
            for pxx in range(S):
                u = pxx/S; i = int(u*N); fu = u*N-i
                warp = ((i-j) % 4) < 2
                if warp:
                    prof = math.sin(math.pi*fu)**0.75
                    stripes = 0.88+0.12*math.sin(fu*9*2*math.pi)
                    edge = min(fu, 1-fu); sheen = 0.80+0.35*fu
                else:
                    prof = math.sin(math.pi*fv)**0.75
                    stripes = 0.88+0.12*math.sin(fv*9*2*math.pi)
                    edge = min(fv, 1-fv); sheen = 1.12-0.35*fv
                gap = min(1, edge/0.06)**0.6
                val = (0.040+0.21*prof)*stripes*sheen*(0.45+0.55*gap)
                idx = (py*S+pxx)*4
                cpix[idx:idx+4] = [val*0.92, val*0.97, val*1.08, 1.0]
                h = prof*gap
                bpix[idx:idx+4] = [h, h, h, 1.0]
        cimg.pixels.foreach_set(cpix); bimg.pixels.foreach_set(bpix)
        bimg.colorspace_settings.name = 'Non-Color'
        cm = bpy.data.materials.new('carbon'); cm.use_nodes = True; nt = cm.node_tree
        b = nt.nodes['Principled BSDF']
        b.inputs['Metallic'].default_value = 0.15; b.inputs['Roughness'].default_value = 0.38
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.9
        if 'Coat Roughness' in b.inputs: b.inputs['Coat Roughness'].default_value = 0.18
        if 'Anisotropic' in b.inputs: b.inputs['Anisotropic'].default_value = 0.65
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (13.0, 7.3, 1)
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = cimg; tex.extension = 'REPEAT'
        btex = nt.nodes.new('ShaderNodeTexImage'); btex.image = bimg; btex.extension = 'REPEAT'
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.5; bump.inputs['Distance'].default_value = 0.008
        ramp = nt.nodes.new('ShaderNodeMapRange')
        ramp.inputs[1].default_value = 0; ramp.inputs[2].default_value = 1
        ramp.inputs[3].default_value = 0.46; ramp.inputs[4].default_value = 0.24
        nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
        nt.links.new(mp.outputs[0], tex.inputs['Vector'])
        nt.links.new(mp.outputs[0], btex.inputs['Vector'])
        nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
        nt.links.new(btex.outputs['Color'], bump.inputs['Height'])
        nt.links.new(bump.outputs[0], b.inputs['Normal'])
        nt.links.new(btex.outputs['Color'], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], b.inputs['Roughness'])
        # gently curved automotive-style panel, cropped by frame on all sides
        NX, NZ = 96, 54; verts = []; faces = []; uvs = []
        for iz in range(NZ+1):
            z = -4.2 + 8.4*iz/NZ
            for ix in range(NX+1):
                x = -7.5 + 15.0*ix/NX
                y = 0.85*(x/7.5)**2 + 0.22*math.sin(x*0.32+z*0.18) - 0.35
                verts.append((x, y, z)); uvs.append((ix/NX, iz/NZ))
        for iz in range(NZ):
            for ix in range(NX):
                a = iz*(NX+1)+ix
                faces.append((a, a+1, a+NX+2, a+NX+1))
        me = bpy.data.meshes.new('panel'); me.from_pydata(verts, [], faces); me.update()
        uv = me.uv_layers.new(name='UV')
        for loop in me.loops: uv.data[loop.index].uv = uvs[loop.vertex_index]
        for poly in me.polygons: poly.use_smooth = True
        panel = bpy.data.objects.new('panel', me); sc.collection.objects.link(panel)
        panel.data.materials.append(cm)
        # diagonal softbox sweep = clearcoat highlight travelling across weave
        strip((-2.6,-4.8,3.8),(5.0,0.45,1),(1,0.95,0.88),3.6,rot=(math.radians(46),0,math.radians(-16)))
        strip((5.2,-4.6,2.8),(3.6,0.4,1),(0.88,0.93,1),2.2,rot=(math.radians(46),0,math.radians(-16)))
        area((-5,-4.5,3.4),1300,6,(1,0.93,0.84),look=(0.4,0,0))
        area((5.5,-4.5,2.6),260,5,(0.90,0.94,1),look=(1.5,0,0.4))
        cam((-1.1,-10.4,1.15),(0.35,0,-0.05),lens=64,fstop=7.1)
    elif scene_name == 'fiberport':
        # BATCH1h (Gemini: no kitbash): angled multiport patch panel, slim
        # strands. Giant speaker-port + thick cable + corner screws deleted.
        cyclorama((0.014,0.017,0.023), fz=-2.4)
        face = brushed(mat('faceplate',(0.013,0.014,0.017),rough=0.48,metal=0.85),
                       scale=(55,1.5,1.5),strength=0.05,rmin=0.32,rmax=0.50)
        box((0.9,0.42,0),(7.8,0.55,3.7),face,bev=0.03)
        box((0.9,0.16,1.72),(7.8,0.10,0.16),mat('rail',(0.10,0.105,0.11),rough=0.35,metal=0.9),bev=0.02)
        graphite = mat('socket',(0.016,0.017,0.020),rough=0.45,metal=0.4)
        holem = mat('hole',(0.004,0.004,0.005),rough=0.7,metal=0.1)
        plugm = mat('plug',(0.007,0.008,0.010),rough=0.36,metal=0.60)  # charcoal anodised, NO blue
        labelm = mat('label',(0.045,0.046,0.048),rough=0.6,metal=0.2)  # engraved dark, no white fake-text bars
        strand_mats = [mat('strand_y',(0.014,0.013,0.012),rough=0.5,metal=0.1),
                       mat('strand_a',(0.010,0.017,0.019),rough=0.5,metal=0.1)]  # charcoal jackets, NO yellow/teal
        for row, pz in enumerate((0.88, -0.58)):
            for col in range(6):
                px = -2.05 + col*1.18
                box((px,0.12,pz),(0.94,0.10,0.82),graphite,bev=0.02)
                box((px,0.06,pz+0.52),(0.52,0.04,0.075),labelm)
                plugged = not (row == 1 and col >= 4)
                for dx in (-0.22, 0.22):
                    box((px+dx,0.05,pz),(0.34,0.14,0.48),graphite,bev=0.015)
                    box((px+dx,-0.03,pz),(0.20,0.06,0.30),holem)
                    if not plugged:
                        cyl((px+dx,-0.08,pz),0.045,0.04,mat('dustcap',(0.05,0.05,0.052),rough=0.6),rot=(math.radians(90),0,0))  # dust cap, no glowing eyes
                        continue
                    box((px+dx,-0.26,pz),(0.26,0.42,0.34),plugm,bev=0.02)
                    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.105, radius2=0.052,
                        depth=0.40, location=(px+dx,-0.66,pz), rotation=(math.radians(90),0,0))
                    boot = bpy.context.object; bpy.ops.object.shade_smooth()
                    boot.data.materials.append(strand_mats[row])
                    # slim strand: organised parallel sweep down out of frame
                    sway = 0.10*math.sin(col*1.7+dx*4)
                    cu = bpy.data.curves.new('strand','CURVE'); cu.dimensions = '3D'
                    cu.bevel_depth = 0.024  # slimmer strands; cu.bevel_resolution = 6; cu.use_fill_caps = True
                    sp = cu.splines.new('BEZIER')
                    pts = [(px+dx,-0.86,pz),(px+dx+0.06,-1.25,pz-0.38),
                           (px+dx+0.30+sway,-1.45,pz-1.25),(px+dx+0.72+sway,-1.55,pz-2.55)]
                    sp.bezier_points.add(len(pts)-1)
                    for bp,co in zip(sp.bezier_points,pts):
                        bp.co = co; bp.handle_left_type = 'AUTO'; bp.handle_right_type = 'AUTO'
                    sob = bpy.data.objects.new('strand',cu); sc.collection.objects.link(sob)
                    sob.data.materials.append(strand_mats[row])
        area((-4.5,-4.5,3.8),1500,6,(1,0.94,0.86),look=(0.9,0,0.1))
        area((6,-3.5,-1.8),650,5,(0.90,0.94,1),look=(1.4,0,0))
        strip((-2.4,-4.2,3.4),(5.0,0.5,1),(1,0.95,0.88),8,rot=(math.radians(45),0,math.radians(-10)))
        cam((-6.4,-11.2,2.7),(0.70,0,-0.35),lens=58,fstop=5.6)  # full panel + margin, cables exit bottom grouped
    elif scene_name == 'concretecorner':
        # BATCH1h (Gemini: no kitbash): TRUE architectural corner — two
        # concrete walls meeting, floor, diagonal shadow play. Steel flange
        # + hex bolts deleted entirely.
        # board-formed concrete texture (noise + plank lines + grain)
        S = 512
        rng = random.Random(11)
        grids = {}
        for oct_ in (4, 8, 16, 32, 64):
            grids[oct_] = [[rng.random() for _ in range(oct_+1)] for _ in range(oct_+1)]
        def vnoise(u, v, oct_):
            g = grids[oct_]; x, y = u*oct_, v*oct_
            ix, iy = int(x) % oct_, int(y) % oct_; fx, fy = x-int(x), y-int(y)
            sx, sy = fx*fx*(3-2*fx), fy*fy*(3-2*fy)
            a = g[iy][ix]*(1-sx)+g[iy][ix+1]*sx
            bb = g[iy+1][ix]*(1-sx)+g[iy+1][ix+1]*sx
            return a*(1-sy)+bb*sy
        cimg = bpy.data.images.new('concrete_col', S, S, alpha=False)
        cpix = [0.0]*(S*S*4)
        for py in range(S):
            v = py/S
            plank = int(v*6); pv = v*6-plank
            line = min(1, min(pv, 1-pv)/0.035)**0.5
            for pxx in range(S):
                u = pxx/S
                n = (0.42*vnoise(u,v,4)+0.26*vnoise(u,v,8)+0.18*vnoise(u,v,16)
                     +0.09*vnoise(u,v,32)+0.05*vnoise(u,v,64))
                grain = 0.99+0.02*(vnoise(u,v,64)-0.5)  # no sine lines: they read as brushed metal
                val = (0.145+0.095*n)*grain*(0.93+0.07*line)  # cool grey mineral, NOT beige
                idx = (py*S+pxx)*4
                cpix[idx:idx+4] = [val*0.93, val*0.98, val*1.06, 1.0]  # cool cast
        cimg.pixels.foreach_set(cpix)
        conc = bpy.data.materials.new('concrete'); conc.use_nodes = True; nt = conc.node_tree
        b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 1.0  # fully matte
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.6, 1.1, 1)
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = cimg; tex.extension = 'REPEAT'
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.30; bump.inputs['Distance'].default_value = 0.02
        nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
        nt.links.new(mp.outputs[0], tex.inputs['Vector'])
        nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
        nt.links.new(tex.outputs['Color'], bump.inputs['Height'])
        nt.links.new(bump.outputs[0], b.inputs['Normal'])
        floor_m = brushed(mat('floorconc',(0.055,0.053,0.050),rough=0.90,metal=0.0),
                          scale=(14,14,14),strength=0.4,rmin=0.40,rmax=0.68)
        # front wall (left, warm) + side wall (right, receding) = real corner
        box((-4.2,0.9,0.4),(8.4,0.8,6.0),conc)          # front face y=0.5, edge x=0.0
        box((-0.4,4.6,0.4),(0.8,8.2,6.0),conc)          # CONVEX corner: outer face x=0.0
        box((-1.0,2.2,-2.62),(16,14,0.15),floor_m)      # floor meets both walls
        seam = mat('formseam',(0.075,0.073,0.068),rough=0.92)
        holem = mat('tiehole',(0.11,0.105,0.10),rough=0.98)  # subtle, not black dots/eyes
        for hz in (1.05, -0.75):                        # formwork seams, front
            box((-4.2,0.485,hz),(8.4,0.04,0.001),seam)
            box((0.015,4.6,hz),(0.04,8.2,0.001),seam)   # ...and side, aligned
        box((-3.9,0.485,0.4),(0.001,0.04,6.0),seam)
        for hx in (-6.4,-4.4,-2.4,-0.7):                 # tie holes, front grid
            for hz in (1.95,0.15,-1.65):
                cyl((hx,0.499,hz),0.001,0.004,holem,rot=(math.radians(90),0,0))  # flush recess, not raised dot
        for hy in (2.0,4.0,6.0):                        # tie holes, side grid
            for hz in (1.95,0.15,-1.65):
                cyl((0.001,hy,hz),0.001,0.004,holem,rot=(0,math.radians(90),0))
        # diagonal shadow: off-camera blocker between key light and front wall
        # NO big blocker (left grainy vertical band); mullion gobos only
        for gx in (-5.2,-3.7,-2.2):  # window mullion gobos -> shadow stripes
            bpy.ops.mesh.primitive_plane_add(size=1, location=(gx,-3.0,2.6),
                                             rotation=(math.radians(10),math.radians(18),math.radians(-24)))
            mull=bpy.context.object; mull.scale=(0.22,3.4,1)
            mull.data.materials.append(mat('mullion',(0.01,0.01,0.01),rough=1.0))
            mull.visible_camera=False
        # slim dark steel shadow-gap rail along side wall (Gemini rail) + its shadow
        box((0.10,3.6,0.62),(0.11,6.6,0.15),mat('steelrail',(0.035,0.04,0.045),rough=0.30,metal=1.0),rot=(math.radians(-6),0,0),bev=0.02)  # DIAGONAL stair rail
        area((-6.5,-4.5,5.2),3000,5,(1,0.89,0.76),look=(-0.6,0.4,0.2))  # warm key
        area((6.2,-4.2,3.0),3600,6,(0.90,0.94,1),look=(0.0,3.9,0.0))     # side wall lit, no black void
        # NO strip: it reflected as a metallic streak down the concrete
        cam((4.7,-10.0,1.45),(-0.45,1.1,-0.20),lens=60,fstop=7.1)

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
