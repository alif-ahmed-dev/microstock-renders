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
        # BATCH1q BIG CHANGE: mercury puddle + rising teardrop on dark slate.
        # Old crossing chrome hoses deleted entirely.
        cyclorama((0.010,0.014,0.022), fz=-1.55)
        chrome = mat('mercury',(0.72,0.76,0.82),rough=0.34,metal=1.0)  # 1t: smoother highlight rolloff, no blown white blob
        sc.view_settings.look = 'AgX - Base Contrast'  # 1t gentler rolloff
        # ONE wavy-edged puddle disc (overlapping discs read as flower petals)
        SEG=128; verts=[(1.15,0,-1.28)]; faces=[]
        rings=[(0.52,-1.22),(0.92,-1.29),(1.15,-1.35),(0.98,-1.41)]  # 1t puddle shrunk so edge stays inside tighter frame
        for rr,zz in rings:
            for i in range(SEG):
                a=i/SEG*math.tau; w=1+0.07*math.sin(a*3+0.7)+0.04*math.sin(a*5+2.0)
                verts.append((1.15+rr*w*math.cos(a),rr*w*0.76*math.sin(a),zz))
        for i in range(SEG): faces.append((0,1+(i+1)%SEG,1+i))
        for k in range(len(rings)-1):
            base=1+k*SEG
            for i in range(SEG):
                a=base+i; b=base+(i+1)%SEG; faces.append((a,b,b+SEG,a+SEG))
        me=bpy.data.meshes.new('puddle'); me.from_pydata(verts,[],faces); me.update()
        for poly in me.polygons: poly.use_smooth=True
        pud=bpy.data.objects.new('puddle',me); sc.collection.objects.link(pud)
        pud.data.materials.append(chrome)
        sol=pud.modifiers.new('sol','SOLIDIFY'); sol.thickness=0.07; sol.offset=-1
        # ripple rings
        for r in (0.84,1.04):
            bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=0.018,
                major_segments=96,minor_segments=12,location=(1.15,0,-1.27))
            t=bpy.context.object; t.scale=(1,0.76,0.5); t.data.materials.append(chrome)
        # LOW rebound dome + detached droplet (no tall column)
        sphere((1.15,0,-0.98),0.84,chrome,scale=(1,1,0.78))  # 1t larger hero dome
        # natural falling teardrop: round belly, tapered top (lathe profile)
        prof=[(0.001,-0.37),(0.10,-0.35),(0.19,-0.29),(0.25,-0.18),(0.275,-0.04),(0.265,0.09),(0.225,0.21),(0.165,0.31),(0.095,0.40),(0.035,0.46),(0.001,0.48)]  # 1t bigger smoother drop, blunt tip
        SEG2=128; verts2=[]; faces2=[]
        for rr,zz in prof:
            for i in range(SEG2):
                a=i/SEG2*math.tau; verts2.append((1.15+rr*math.cos(a),rr*math.sin(a),0.10+zz))  # 1t droplet over dome, clear air gap, inside tighter frame
        for k in range(len(prof)-1):
            for i in range(SEG2):
                a=k*SEG2+i; b=k*SEG2+(i+1)%SEG2; faces2.append((a,b,b+SEG2,a+SEG2))
        me2=bpy.data.meshes.new('drop'); me2.from_pydata(verts2,[],faces2); me2.update()
        for poly in me2.polygons: poly.use_smooth=True
        drop=bpy.data.objects.new('drop',me2); sc.collection.objects.link(drop)
        drop.data.materials.append(chrome)
        _ss=drop.modifiers.new('ss','SUBSURF'); _ss.levels=2; _ss.render_levels=2  # 1t no faceted droplet base
        strip((0.2,-3.4,5.8),(10,2.4,1),(1,0.97,0.93),1.9,rot=(math.radians(40),0,0))  # 1t wider softer top card
        strip((-4.8,-3.4,2.0),(0.8,5,1),(1,0.92,0.82),3.0,rot=(0,math.radians(45),math.radians(12)))
        strip((6.2,-3.0,1.2),(0.75,4.6,1),(0.85,0.93,1),2.6,rot=(0,math.radians(-48),math.radians(-10)))
        strip((0.4,-6.4,0.6),(9.5,4.2,1),(0.90,0.93,0.97),0.95,rot=(math.radians(90),0,0))  # 1t big dim front card = smooth rolloff
        strip((-2.2,-4.2,3.4),(0.5,4.2,1),(1.0,0.72,0.42),3.0,rot=(0,math.radians(38),math.radians(20)))
        strip((5.6,-4.0,3.0),(0.5,4.0,1),(0.45,0.75,1.0),3.0,rot=(0,math.radians(-42),math.radians(-18)))
        strip((1.15,4.6,1.8),(6.5,2.6,1),(0.55,0.65,0.85),2.0,rot=(math.radians(90),0,0))  # back rim glow
        area((-3.5,-4.5,4.6),1050,7,(1,0.94,0.88),look=(1.15,0,-0.4))  # 1t softer key, no blown blob
        cam((-0.30,-6.20,1.42),(0.70,0,-0.52),lens=58,fstop=7.1)  # 1t tighter/closer, larger subject, puddle inside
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
        # BATCH1q BIG CHANGE: near-black navy bg, rainbow thin-film rims,
        # centres fully transparent. Old teal bg + solid glass marbles deleted.
        cyclorama((0.016,0.038,0.066), fz=-3.2)
        sc.cycles.transmission_bounces = 12
        m=bpy.data.materials.new('film'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
        out=nt.nodes.new('ShaderNodeOutputMaterial')
        transp=nt.nodes.new('ShaderNodeBsdfTransparent'); transp.inputs['Color'].default_value=(1,1,1,1)
        glossy=nt.nodes.new('ShaderNodeBsdfGlossy'); glossy.inputs['Roughness'].default_value=0.20  # 1t CRISP rim highlight (0.34 = blur)
        lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=0.30
        ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation='B_SPLINE'  # 1t smooth ramp, no band steps
        stops=[(0.0,(0.25,0.85,1.0,1)),(0.28,(0.62,0.42,1.0,1)),(0.50,(1.0,0.42,0.82,1)),
               (0.72,(1.0,0.82,0.30,1)),(1.0,(0.35,1.0,0.72,1))]  # 1s saturated iridescence  # bright pastel iridescence
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = stops[0]
        ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = stops[-1]
        for pos,col in stops[1:-1]:
            e=ramp.color_ramp.elements.new(pos); e.color=col
        fres=nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value=1.33
        mix=nt.nodes.new('ShaderNodeMixShader')
        geo=nt.nodes.new('ShaderNodeNewGeometry')
        tc2=nt.nodes.new('ShaderNodeTexCoord')
        nz2=nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value=0.55; nz2.inputs['Detail'].default_value=1.6; nz2.inputs['Roughness'].default_value=0.55  # 1t smooth patches
        nt.links.new(geo.outputs['Position'], nz2.inputs['Vector'])  # 1t world pos: pattern differs per bubble (Object = identical rings)
        nt.links.new(nz2.outputs['Fac'], ramp.inputs['Fac'])  # rainbow patches, not uniform white rim
        nt.links.new(ramp.outputs['Color'], glossy.inputs['Color'])
        boost=nt.nodes.new('ShaderNodeMath'); boost.operation='POWER'
        boost.inputs[1].default_value=1.65  # 1t narrower brighter rim
        clamp=nt.nodes.new('ShaderNodeClamp')
        inv=nt.nodes.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1.0
        nt.links.new(geo.outputs['Backfacing'], inv.inputs[1])
        gate=nt.nodes.new('ShaderNodeMath'); gate.operation='MULTIPLY'
        nt.links.new(fres.outputs['Fac'], boost.inputs[0])
        scale=nt.nodes.new('ShaderNodeMath'); scale.operation='MULTIPLY'; scale.inputs[1].default_value=1.95
        nt.links.new(boost.outputs[0], scale.inputs[0])
        nt.links.new(scale.outputs[0], gate.inputs[0]); nt.links.new(inv.outputs[0], gate.inputs[1])
        floor=nt.nodes.new('ShaderNodeMath'); floor.operation='MAXIMUM'; floor.inputs[1].default_value=0.020  # 1t transparent centre, no solid disc
        nt.links.new(gate.outputs[0], floor.inputs[0])
        nt.links.new(floor.outputs[0], clamp.inputs['Value'])  # centre never fully empty = volume
        nt.links.new(clamp.outputs['Result'], mix.inputs['Fac'])
        emis=nt.nodes.new('ShaderNodeEmission'); emis.inputs['Strength'].default_value=0.85  # 1t rim colour only, centres clear
        nt.links.new(ramp.outputs['Color'], emis.inputs['Color'])
        add=nt.nodes.new('ShaderNodeAddShader')
        nt.links.new(glossy.outputs[0], add.inputs[0]); nt.links.new(emis.outputs[0], add.inputs[1])
        nt.links.new(transp.outputs[0], mix.inputs[1]); nt.links.new(add.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
        bubbles=[(1.95,0.1,0.02,1.05),(3.45,0.9,1.18,0.46),(0.55,0.7,1.22,0.40),
                 (3.35,0.4,-1.05,0.54),(0.35,0.2,-0.95,0.32),(1.15,1.5,1.78,0.25),
                 (4.05,1.3,-0.02,0.28),(-0.55,1.1,0.32,0.22),(2.45,1.9,-1.68,0.24),
                 (-1.25,0.6,-0.70,0.16),(4.15,0.8,1.72,0.18)]  # all inside frame, no edge clip
        for x,y,z,r in bubbles: sphere((x,y,z),r,m)
        # 1s ONE cohesive lighting story: big softbox upper-left + soft rim right.
        # Thin strips made identical scratch-dashes on every bubble.
        strip((-4.6,-5.0,4.6),(4.6,3.4,1),(0.75,0.90,1.0),4.4,rot=(math.radians(38),math.radians(28),math.radians(10)))
        strip((-5.2,-4.2,5.2),(0.32,3.6,1),(1,1,1),24,rot=(math.radians(35),math.radians(32),math.radians(18)))  # 1t narrow crisp rim arc
        strip((7.8,-4.0,3.4),(0.30,3.4,1),(1.0,0.75,0.92),17,rot=(0,math.radians(-52),math.radians(-14)))  # 1t crisp right rim
        strip((7.6,-4.4,1.6),(3.4,4.4,1),(1.0,0.62,0.85),2.2,rot=(0,math.radians(-50),math.radians(-10)))
        strip((1.6,-5.2,6.4),(7.5,2.2,1),(1.0,0.92,0.72),2.0,rot=(math.radians(48),0,math.radians(-6)))
        strip((2.0,5.8,2.4),(7.5,3.4,1),(0.10,0.22,0.45),4.0,rot=(math.radians(90),0,0))
        # NO area light: rectangle reflected as square spots in bubbles
        cam((-0.9,-12.4,0.9),(0.55,0,0.0),lens=62,fstop=9.0)  # 1t deep focus, no DOF blur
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
        # BATCH1q BIG CHANGE: ROUND travertine cylinder plinth, cream editorial
        # studio + clay arch niche. Old square shoebox pedestal deleted.
        cyclorama((0.44,0.42,0.385), fz=-1.95)  # 1s neutral cream, no brown cast
        # travertine texture: horizontal bands + pits + veins
        S=512; rng=random.Random(5)
        grids={}
        for oct_ in (4,8,16,32,64):
            grids[oct_]=[[rng.random() for _ in range(oct_+1)] for _ in range(oct_+1)]
        def vn(u,v,oct_):
            g=grids[oct_]; x,y=u*oct_,v*oct_
            ix,iy=int(x)%oct_,int(y)%oct_; fx,fy=x-int(x),y-int(y)
            sx,sy=fx*fx*(3-2*fx),fy*fy*(3-2*fy)
            a=g[iy][ix]*(1-sx)+g[iy][ix+1]*sx; bb=g[iy+1][ix]*(1-sx)+g[iy+1][ix+1]*sx
            return a*(1-sy)+bb*sy
        timg=bpy.data.images.new('trav',S,S,alpha=False); tpix=[0.0]*(S*S*4)
        for py in range(S):
            v=py/S
            for pxx in range(S):
                u=pxx/S
                band=0.5+0.5*math.sin((v*9+0.35*vn(u,v,4))*2*math.pi)
                pit=vn(u,v,64)
                val=0.435+0.017*band+0.018*vn(u,v,32)+0.012*vn(u,v,64)-0.04*max(0,pit-0.86)*3  # brighter, uniform  # clean fine grain, no blotch
                idx=(py*S+pxx)*4
                tpix[idx:idx+4]=[val*1.06,val*1.0,val*0.91,1.0]  # neutral stone, not brown
        timg.pixels.foreach_set(tpix)
        trav=bpy.data.materials.new('travertine'); trav.use_nodes=True; nt=trav.node_tree
        b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=0.72
        tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value=(2,1,1)  # clean UV wrap, no seam stretch
        tex=nt.nodes.new('ShaderNodeTexImage'); tex.image=timg; tex.extension='REPEAT'
        bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.48; bump.inputs['Distance'].default_value=0.015
        nt.links.new(tc.outputs['UV'],mp.inputs['Vector']); nt.links.new(mp.outputs[0],tex.inputs['Vector'])
        nt.links.new(tex.outputs['Color'],b.inputs['Base Color'])
        nt.links.new(tex.outputs['Color'],bump.inputs['Height']); nt.links.new(bump.outputs[0],b.inputs['Normal'])
        clay=mat('clay',(0.235,0.115,0.072),rough=0.9)  # deeper terracotta arch
        # arch niche: ONE extruded profile mesh (panel+disc showed seam/black slivers)
        prof=[(-1.55,-2.0),(1.55,-2.0),(1.55,0.55)]
        for i in range(1,24):
            a=i/24*math.pi; prof.append((1.55*math.cos(a),0.55+1.55*math.sin(a)))
        prof.append((-1.55,0.55))
        verts=[(2.05+x,1.42,z) for x,z in prof]+[(2.05+x,1.66,z) for x,z in prof]
        n=len(prof); faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        for i in range(n):
            j=(i+1)%n; faces.append((i,j,j+n,i+n))
        me=bpy.data.meshes.new('arch'); me.from_pydata(verts,[],faces); me.update()
        arch=bpy.data.objects.new('arch',me); sc.collection.objects.link(arch)
        arch.data.materials.append(clay)
        # round plinth: taller narrower column, minimal overhang (not wooden spool)
        # 1s ONE unified cylinder (cap/base discs read as wooden spool + gradient seams)
        _pl=cyl((2.05,0,-0.60),0.98,2.70,trav)
        _bv=_pl.modifiers.new('bev','BEVEL'); _bv.width=0.035; _bv.segments=3; _bv.limit_method='ANGLE'
        # soft contact shadow disc grounding the base
        bpy.ops.mesh.primitive_circle_add(vertices=64,radius=1.42,fill_type='NGON',location=(2.05,0,-1.935))
        cs=bpy.context.object; cs.scale=(1,0.82,1)
        csm=bpy.data.materials.new('contact'); csm.use_nodes=True; cnt=csm.node_tree; cnt.nodes.clear()
        cout=cnt.nodes.new('ShaderNodeOutputMaterial')
        ctrans=cnt.nodes.new('ShaderNodeBsdfTransparent')
        cdiff=cnt.nodes.new('ShaderNodeBsdfDiffuse'); cdiff.inputs['Color'].default_value=(0.05,0.035,0.025,1)
        cmix=cnt.nodes.new('ShaderNodeMixShader'); cmix.inputs['Fac'].default_value=0.24
        cnt.links.new(ctrans.outputs[0],cmix.inputs[1]); cnt.links.new(cdiff.outputs[0],cmix.inputs[2])
        cnt.links.new(cmix.outputs[0],cout.inputs['Surface']); cs.data.materials.append(csm)
        area((-5.5,-4,5.0),3000,6,(1,0.97,0.93),look=(2.05,0,-0.5))
        area((6,-3.5,2.5),800,5,(0.98,0.97,0.96),look=(2.05,0,-0.5))
        area((0.4,-7.5,-1.6),850,7,(1,0.98,0.95),look=(2.05,0,-1.3))  # low front fill kills brown bottom gradient
        strip((-3.6,-4.4,4.8),(4.6,0.5,1),(1,0.94,0.86),5,rot=(math.radians(48),0,math.radians(-12)))
        cam((-2.1,-13.0,1.7),(0.35,0,-0.35),lens=58,fstop=6.3)  # full arch inside frame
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
        # BATCH1q BIG CHANGE: sunlit concrete STAIRWELL — ascending steps,
        # round steel handrail, window shadow stripes, aggregate texture.
        # Old smooth tile panels + black void + floating rail deleted.
        S=512; rng=random.Random(11); grids={}
        for oct_ in (4,8,16,32,64,128):
            grids[oct_]=[[rng.random() for _ in range(oct_+1)] for _ in range(oct_+1)]
        def vnoise(u,v,oct_):
            g=grids[oct_]; x,y=u*oct_,v*oct_
            ix,iy=int(x)%oct_,int(y)%oct_; fx,fy=x-int(x),y-int(y)
            sx,sy=fx*fx*(3-2*fx),fy*fy*(3-2*fy)
            a=g[iy][ix]*(1-sx)+g[iy][ix+1]*sx; bb=g[iy+1][ix]*(1-sx)+g[iy+1][ix+1]*sx
            return a*(1-sy)+bb*sy
        cimg=bpy.data.images.new('concrete_col',S,S,alpha=False); cpix=[0.0]*(S*S*4)
        for py in range(S):
            v=py/S
            for pxx in range(S):
                u=pxx/S
                n=(0.40*vnoise(u,v,4)+0.27*vnoise(u,v,8)+0.18*vnoise(u,v,16)
                   +0.10*vnoise(u,v,32)+0.05*vnoise(u,v,64))
                speck=vnoise(u,v,128)
                stain=0.88+0.12*vnoise(u*2%1,0.03,16)  # vertical rain streaks
                val=(0.20+0.11*n)*stain+(0.018 if speck>0.90 else -0.015 if speck<0.08 else 0)  # no camo blotches
                idx=(py*S+pxx)*4
                cpix[idx:idx+4]=[val*0.97,val*0.99,val*1.04,1.0]
        cimg.pixels.foreach_set(cpix)
        conc=bpy.data.materials.new('concrete'); conc.use_nodes=True; nt=conc.node_tree
        b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=0.97
        tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value=(2.2,2.2,1)
        tex=nt.nodes.new('ShaderNodeTexImage'); tex.image=cimg; tex.extension='REPEAT'
        bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.38; bump.inputs['Distance'].default_value=0.02  # 1s clean, less speckle grain
        nt.links.new(tc.outputs['UV'],mp.inputs['Vector']); nt.links.new(mp.outputs[0],tex.inputs['Vector'])
        nt.links.new(tex.outputs['Color'],b.inputs['Base Color'])
        nt.links.new(tex.outputs['Color'],bump.inputs['Height']); nt.links.new(bump.outputs[0],b.inputs['Normal'])
        conc2=brushed(mat('concstep',(0.125,0.125,0.13),rough=0.95),scale=(16,16,16),strength=0.32,rmin=0.85,rmax=1.0)  # 1s smoother steps  # steps not blown white
        # back wall fills frame (no black void) + floor
        box((0,1.6,0.6),(15,0.8,7.5),conc)
        box((0,-1.5,-2.55),(15,9,0.15),conc2)
        # ascending steps left->right
        for i in range(7):
            top=-2.05+i*0.52; h=top+2.55
            box((-3.9+i*1.18,0.05,-2.55+h/2),(1.20,2.7,h),conc2,bev=0.015)
        # form tie holes on wall, visible dark circles
        holem=mat('tiehole',(0.045,0.045,0.046),rough=0.98)
        for hx in (-4.6,-2.3,0.0,2.3,4.6):
            for hz in (2.15,0.55):
                bpy.ops.mesh.primitive_circle_add(vertices=32,radius=0.075,fill_type='NGON',location=(hx,1.195,hz),rotation=(math.radians(90),0,0))
                bpy.context.object.data.materials.append(holem)  # flat disc, not ball
        # round steel handrail diagonal + posts
        steel=mat('steel',(0.10,0.105,0.11),rough=0.28,metal=1.0)
        cu=bpy.data.curves.new('rail','CURVE'); cu.dimensions='3D'
        cu.bevel_depth=0.055; cu.bevel_resolution=8; cu.use_fill_caps=True
        sp=cu.splines.new('POLY')  # straight rail, no bezier cane-hook/sag
        pts=[(-4.55,-1.05,-1.22),(3.95,-1.05,2.52)]
        sp.points.add(len(pts)-1)
        for bp,co in zip(sp.points,pts): bp.co=(*co,1)
        rail=bpy.data.objects.new('rail',cu); sc.collection.objects.link(rail); rail.data.materials.append(steel); rail.visible_shadow=False  # 1s no telescope shadow on right wall
        for i in (0,2,4,6):
            top=-2.05+i*0.52; railz=-0.93+i*0.52  # posts meet rail underside
            _post=cyl((-3.9+i*1.18,-1.05,(top+railz)/2),0.036,railz-top,steel); _post.visible_shadow=False
            cyl((-3.9+i*1.18,-1.05,top+0.02),0.11,0.04,steel)  # base plate seated on tread
        # 1s NO mullion gobos: they threw messy telescope-like shadows on the
        # right wall (Gemini 1r blocker). Clean sun + rail shadows only.
        sun_d=bpy.data.lights.new('sun','SUN'); sun_d.energy=4.2; sun_d.angle=math.radians(0.7)  # softer clean shadow edges  # crisp shadow edges
        sun_d.color=(1,0.88,0.74)
        sun=bpy.data.objects.new('sun',sun_d); sc.collection.objects.link(sun)
        sun.rotation_euler=(math.radians(52),math.radians(-18),math.radians(-32))  # crisp gobo stripes
        area((-6.5,-4.5,6.0),650,4.5,(1,0.88,0.74),look=(0.3,0.6,-0.2))  # less wash, shadows stay crisp
        area((7.5,-5.0,2.6),1900,7,(0.90,0.94,1),look=(2.8,1.0,-0.2))  # 1s lift right wall, no dark shadow mass
        cam((-3.2,-16.2,1.9),(0.15,0.5,-0.30),lens=56,fstop=7.1)  # wider: whole stair + rail ends + margin

    elif scene_name == 'flutedpedestal':
        # BATCH2b-1 Gemini fix: low-wide plinth (not tall drum, differ from
        # Batch1 plinth), rectangular chamfered sage screen, luminous flutes.
        cyclorama((0.52,0.50,0.44), fz=-1.95)
        sc.cycles.transmission_bounces=12
        frost=glass('frostsage',(0.18,0.34,0.28),rough=0.30,ior=1.46)
        frost2=glass('frostclear',(0.88,0.95,0.92),rough=0.28,ior=1.46)
        core=mat('glowcore',(0.62,0.72,0.66),rough=0.55,**{'Emission Color':(0.72,0.84,0.78,1),'Emission Strength':0.42})  # 2b2 luminous core, no dark muddy band
        cream=brushed(mat('ivorytrav',(0.58,0.54,0.46),rough=0.72),scale=(10,10,10),strength=0.18,rmin=0.6,rmax=0.85)
        box((2.55,1.65,-0.25),(2.9,0.18,3.3),frost,bev=0.16)  # rectangular screen, grounded, off-centre
        cyl((2.15,0,-1.86),1.18,0.18,cream)
        cyl((2.15,0,-0.95),0.84,1.65,core)
        for i in range(40):
            a=i/40*math.tau
            cyl((2.15+0.90*math.cos(a),0.90*math.sin(a),-0.95),0.06,1.65,frost2,verts=20)
        cyl((2.15,0,-0.05),1.08,0.16,cream)
        strip((2.15,2.7,-0.6),(3.4,2.2,1),(1,0.92,0.80),2.6,rot=(math.radians(90),0,0))  # warm bounce behind flutes
        area((-5,-4.5,5.2),3200,7,(1,0.95,0.88),look=(2.15,0,-0.7))
        area((2.15,3.4,1.6),900,5,(1,0.94,0.84),look=(2.15,0,-0.8))
        area((6.5,-3.5,2.6),900,6,(0.92,0.97,1),look=(2.15,0,-0.7))
        strip((-3.2,-4.6,4.4),(5.5,1.6,1),(1,0.96,0.90),3.2,rot=(math.radians(46),0,math.radians(-10)))
        cam((-2.0,-13.8,1.4),(0.30,0,-0.35),lens=58,fstop=6.3)  # >=10% top margin
    elif scene_name == 'goldsteps':
        # BATCH2-2 Gemini: brushed champagne gold steps on limestone, upper-left
        # copy. Rules 7 object-coord grain, 9 wide softboxes rough 0.24.
        cyclorama((0.032,0.026,0.020), fz=-1.90)  # 2c2 emission wash: far darker  # 2c deep warm studio: gold separates, no pale wash
        lime=brushed(mat('limestone',(0.13,0.115,0.095),rough=0.85),scale=(9,9,9),strength=0.22,rmin=0.72,rmax=0.95)
        gold=brushed(mat('champagne',(0.62,0.38,0.13),rough=0.27,metal=1.0),scale=(1.2,36,1.2),strength=0.05,rmin=0.19,rmax=0.33)
        if 'Anisotropic' in gold.node_tree.nodes['Principled BSDF'].inputs:
            gold.node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value=0.75
        box((1.05,0.25,-1.78),(5.4,3.2,0.24),lime,bev=0.03)
        box((0.05,0.38,-1.28),(1.85,2.15,0.78),gold,bev=0.06)
        box((1.55,0.15,-0.86),(1.85,2.15,1.62),gold,bev=0.06)
        box((3.05,-0.08,-0.44),(1.85,2.15,2.46),gold,bev=0.06)
        _dc=box((5.6,-3.2,0.4),(0.1,4.5,4.2),mat('darkcard',(0.02,0.018,0.015),rough=0.9),rot=(0,0,math.radians(-18))); _dc.visible_camera=False  # 2c dark reflection band in gold faces
        area((-5,-4,5.4),3000,7,(1,0.93,0.82),look=(2.0,0,-0.7))
        area((6.5,-3.5,3.0),1000,6,(0.95,0.95,0.97),look=(2.0,0,-0.7))
        strip((0.5,-5.0,5.6),(9,2.2,1),(1,0.94,0.84),3.0,rot=(math.radians(48),0,0))
        strip((-4.8,-4.2,2.4),(2.4,5,1),(1,0.92,0.80),2.4,rot=(0,math.radians(48),math.radians(10)))
        strip((0.2,-7.2,2.6),(7,2.2,1),(0.98,0.90,0.78),2.2,rot=(math.radians(90),0,0))  # 2c narrower front card = bright/dark bands, not flat wash
        area((0.5,-7.5,1.2),2200,8,(1,0.94,0.86),look=(2.0,0,-0.7))  # front fill kills black side gaps
        area((-6.5,-3.0,6.5),1800,5,(1,0.94,0.84),look=(0.55,0.2,-0.9))  # 2b top-left rim
        cam((-1.7,-14.4,2.0),(0.30,0,-0.55),lens=58,fstop=6.3)  # 2b full base+steps inside frame
    elif scene_name == 'glasscards':
        # BATCH2-3 Gemini: frosted glass UI cards, right 45% copy.
        # Rules 4 rim+interior frost, 10 mid-slate gradient bg (no banding).
        cyclorama((0.055,0.075,0.105), fz=-2.05)  # 2c deep slate, frost pops
        sc.cycles.transmission_bounces=12
        silver=mat('silvertrim',(0.55,0.58,0.62),rough=0.28,metal=1.0)
        tints=[(0.10,0.42,0.55),(0.16,0.30,0.68),(0.12,0.55,0.42)]  # 2c saturated glass tints
        cards=[(-2.15,0.55,-0.62,2.5,3.0,-8),(-1.15,0.05,-0.04,2.5,3.0,-8),(-0.15,-0.45,0.54,2.5,3.0,-8)]  # 2c shifted right, balanced copy
        for (cx,cy,cz,w,h,tilt),tint in zip(cards,tints):
            gm=glass('cardglass',tint,rough=0.34,ior=1.48)  # 2c real frost
            box((cx,cy+0.10,cz),(w+0.10,0.07,h+0.10),silver,rot=(math.radians(-7),0,math.radians(tilt)),bev=0.14)
            box((cx,cy,cz),(w,0.16,h),gm,rot=(math.radians(-7),0,math.radians(tilt)),bev=0.14)
            # frosted inner panel = interior volume cue (rule 4)
            # 2d bar/pill/dot UI removed: clean frosted glass only
        area((-5.5,-4.5,5.0),2600,7,(0.94,0.97,1),look=(-1.5,0,0))
        area((5.5,-3.5,2.8),900,6,(0.85,0.92,1),look=(-1.5,0,0))
        strip((-4.6,-4.8,4.2),(5.5,1.8,1),(0.90,0.96,1),3.4,rot=(math.radians(46),0,math.radians(-12)))
        area((-1.5,-5.5,-1.6),800,6,(0.90,0.96,1),look=(-1.5,0,0.1))  # 2b under-front fill, airy shadow
        cam((1.9,-12.8,1.6),(-0.55,0,-0.05),lens=58,fstop=6.3)
    elif scene_name == 'terracottaarch':
        # BATCH2-4 Gemini: terracotta archway, sand niche, diagonal sun.
        # Rule 2 shadow only from visible arch; left copy space.
        cyclorama((0.34,0.27,0.20), fz=-2.0)  # 2c deeper sand, arch separates
        terra=brushed(mat('terracotta',(0.30,0.10,0.045),rough=0.80),scale=(70,70,70),strength=0.55,rmin=0.68,rmax=0.82)  # 2b fine mineral grain
        sand=brushed(mat('sandplaster',(0.48,0.39,0.28),rough=0.95),scale=(16,16,16),strength=0.22,rmin=0.86,rmax=1.0)
        # niche back panel (sand) + terracotta arch frame: pillars + arch band
        box((2.35,1.35,0.15),(3.7,0.35,4.6),sand,bev=0.03)
        box((0.95,1.05,-0.55),(0.55,0.5,3.1),terra,bev=0.04)
        box((3.75,1.05,-0.55),(0.55,0.5,3.1),terra,bev=0.04)
        # arch frame: extruded ring profile (outer arch minus inner arch)
        outer=[(-1.75,-2.0),(-1.75,0.55)]+[ (1.75*math.cos(math.pi-i/24*math.pi),0.55+1.75*math.sin(math.pi-i/24*math.pi)) for i in range(1,24)]+[(1.75,0.55),(1.75,-2.0),(1.05,-2.0),(1.05,0.55)]+[ (1.05*math.cos(i/24*math.pi),0.55+1.05*math.sin(i/24*math.pi)) for i in range(1,24)]+[(-1.05,0.55),(-1.05,-2.0)]
        verts=[(2.35+x,0.55,z) for x,z in outer]+[(2.35+x,1.25,z) for x,z in outer]
        n=len(outer); faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        for i in range(n):
            j=(i+1)%n; faces.append((i,j,j+n,i+n))
        me=bpy.data.meshes.new('archframe'); me.from_pydata(verts,[],faces); me.update()
        af=bpy.data.objects.new('archframe',me); sc.collection.objects.link(af); af.data.materials.append(terra)
        box((2.35,0.45,-1.92),(4.1,2.4,0.18),sand,bev=0.03)  # threshold step, anchored
        box((2.35,0.75,-1.55),(0.92,0.92,0.55),sand,bev=0.04)  # 2c inner plinth catches diagonal shadow, niche not empty
        sun_d=bpy.data.lights.new('sun','SUN'); sun_d.energy=5.2; sun_d.angle=math.radians(3.5); sun_d.color=(1,0.91,0.78)  # 2b late-afternoon sun
        sun=bpy.data.objects.new('sun',sun_d); sc.collection.objects.link(sun)
        sun.rotation_euler=(math.radians(48),math.radians(28),math.radians(38))  # 2c sun from upper-right: arch shadow falls lower-left into niche
        area((-6,-4.5,4.5),520,7,(1,0.92,0.82),look=(1.6,0.5,-0.3))  # low ambient, shadow contrast
        cam((-2.9,-15.2,1.7),(0.35,0.4,-0.25),lens=58,fstop=7.1)  # 2c top margin, arch not clipped
    elif scene_name == 'silkdrape':
        # BATCH2-5 Gemini: matte champagne-taupe silk wave, alabaster copy UL.
        # Rule 9 sheen + large overhead, high subdiv no facets.
        cyclorama((0.25,0.215,0.175), fz=-2.6)  # 2d bright warm alabaster
        silk=mat('silk',(0.33,0.225,0.125),rough=0.38,**{'Sheen Weight':0.45,'Sheen Roughness':0.45,'Sheen Color':(1.0,0.86,0.66,1)})  # 2d bright champagne
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=440,y_subdivisions=260,size=2,location=(0,0,-0.55))
        drape=bpy.context.object; drape.scale=(8.6,5.2,1); bpy.ops.object.transform_apply(scale=True)  # 2c7 comment must not swallow code
        for v in drape.data.vertices:
            x,y=v.co.x,v.co.y
            env=0.18+0.82/(1+math.exp(-(x*0.55-y*0.35-0.4)*0.75))  # 2c4 proven envelope
            _s=math.sin(x*1.85+y*0.95+0.6); _ridge=math.tanh(1.5*_s)/math.tanh(1.5)  # 2d smooth crest, no cusp zigzag
            v.co.z += env*(0.88*_ridge+0.07*math.sin(x*2.2+y*1.1+1.8))  # 2d no high-freq bump
        bpy.ops.object.shade_smooth(); drape.data.materials.append(silk)
        area((-6.5,-3.5,4.6),1350,7,(1,0.93,0.84),look=(1.4,0.4,-0.5))  # 2d bright champagne key
        area((5.5,-3,3.6),900,6,(0.96,0.94,0.92),look=(1.4,0.4,-0.5))
        strip((0.8,-5.0,5.8),(9.5,2.4,1),(1,0.95,0.88),3.0,rot=(math.radians(50),0,math.radians(-8)))
        cam((-1.4,-12.6,3.4),(0.55,0.9,-0.45),lens=62,fstop=7.1)  # 2c4 proven camera
    elif scene_name == 'woodslat':
        # BATCH2-6 Gemini: oak slats over charcoal felt right 60%, plaster left.
        # Rules 1 baseboard, 7 object-coord grain, 10 felt gradient.
        cyclorama((0.46,0.44,0.41), fz=-2.05)
        plaster=brushed(mat('plaster',(0.55,0.52,0.47),rough=0.94),scale=(15,15,15),strength=0.18,rmin=0.85,rmax=1.0)
        felt=brushed(mat('charcoalfelt',(0.035,0.035,0.038),rough=0.98),scale=(40,40,40),strength=0.12,rmin=0.92,rmax=1.0)
        box((-3.1,1.25,0.35),(5.6,0.35,5.3),plaster)          # left copy wall
        box((2.75,1.30,0.35),(6.3,0.30,5.3),felt)             # charcoal backing
        oaks=[brushed(mat('oak%d'%i,c,rough=0.58),scale=(30+i*7,1.2,0.8),strength=0.14,rmin=0.46,rmax=0.70)
              for i,c in enumerate([(0.15,0.085,0.04),(0.185,0.11,0.052),(0.125,0.068,0.033),(0.165,0.095,0.046),(0.14,0.078,0.038)])]  # 2b per-slat grain/tone +-6%
        for i in range(17):
            box((0.05+i*0.345,1.02,0.08),(0.235,0.22,4.5),oaks[i%5],bev=0.012)  # 2b2 slat top 2.33 under soffit
        box((0.35,1.02,2.50),(11.8,0.85,0.32),plaster,bev=0.02)  # 2b2 soffit inside frame  # 2b ceiling soffit, intentional top termination
        box((2.75,0.58,2.32),(6.1,0.05,0.045),emit('coveled',(1,0.82,0.58),3.2))  # 2b warm cove LED strip
        box((0.55,0.85,-1.95),(11.6,0.75,0.22),plaster,bev=0.02)  # baseboard/plinth, slats grounded
        area((5.5,-3.2,5.2),2400,6,(1,0.90,0.78),look=(2.6,1.0,0.2))  # cove grazing
        area((-6,-4,3.6),1300,7,(1,0.95,0.90),look=(-1.5,0.8,0.2))
        strip((2.8,-4.4,5.6),(7,1.4,1),(1,0.92,0.80),2.8,rot=(math.radians(52),0,0))
        cam((-0.7,-14.3,1.15),(0.35,0.9,0.05),lens=60,fstop=8.0)  # 2b soffit+baseboard in frame
    elif scene_name == 'precisionrings':
        # BATCH2b-7 Gemini fix: CNC chamfered rectangular ring profiles,
        # right-third, left 45% copy, dark-titanium vs silver contrast.
        cyclorama((0.16,0.185,0.22), fz=-1.85)
        titan=brushed(mat('titanium',(0.10,0.11,0.13),rough=0.30,metal=1.0),scale=(30,30,30),strength=0.03,rmin=0.22,rmax=0.36)
        silver=brushed(mat('silver',(0.76,0.78,0.80),rough=0.24,metal=1.0),scale=(30,30,30),strength=0.03,rmin=0.17,rmax=0.30)
        def ring(R,w,h,mm,dy):
            ch=0.045; prof=[(-w/2+ch,-h/2),(w/2-ch,-h/2),(w/2,-h/2+ch),(w/2,h/2-ch),(w/2-ch,h/2),(-w/2+ch,h/2),(-w/2,h/2-ch),(-w/2,-h/2+ch)]
            seg=160; verts=[]; faces=[]
            for i in range(seg):
                a=i/seg*math.tau
                for dr,dyy in prof: verts.append(((R+dr)*math.cos(a),dyy,(R+dr)*math.sin(a)))
            np_=len(prof)
            for i in range(seg):
                j=(i+1)%seg
                for k in range(np_):
                    k2=(k+1)%np_; faces.append((i*np_+k,j*np_+k,j*np_+k2,i*np_+k2))
            me=bpy.data.meshes.new('ring'); me.from_pydata(verts,[],faces); me.update()
            o=bpy.data.objects.new('ring',me); sc.collection.objects.link(o)
            o.location=(2.05+dy*0.38,dy,0.10); o.rotation_euler=(math.radians(-12),0,math.radians(34))  # 2c3 rotate about vertical Z: face turns sideways, true 3/4 ellipse
            o.data.materials.append(mm); return o
        ring(1.50,0.30,0.30,titan,0.42); ring(1.12,0.26,0.26,silver,0.02); ring(0.76,0.22,0.22,titan,-0.34)  # 2c stepped depths
        cyl((2.05,0.15,-1.76),0.95,0.18,titan)  # 2c slim base, no trophy
        cyl((2.05,0.15,-1.64),0.68,0.07,silver)
        area((-5,-4.5,5.0),2800,7,(0.94,0.97,1),look=(2.28,0,0))
        area((6.5,-3.5,2.8),1100,6,(0.85,0.93,1),look=(2.28,0,0))
        strip((-3.4,-4.8,4.4),(6,1.8,1),(0.90,0.96,1),3.2,rot=(math.radians(46),0,math.radians(-12)))
        strip((6.2,-4.2,3.4),(2.2,5,1),(0.70,0.88,1.0),2.2,rot=(0,math.radians(-50),math.radians(-10)))
        cam((-2.2,-12.2,1.7),(0.15,0,-0.15),lens=60,fstop=4.0)  # right-third, left copy
    elif scene_name == 'balancesculpture':
        # BATCH2-8 Gemini: limestone sphere in brass cradle on travertine block.
        # Rule 1 exact tangent contacts (computed), 8 hero ~45%.
        cyclorama((0.47,0.45,0.41), fz=-1.95)
        trav=brushed(mat('travblock',(0.44,0.39,0.32),rough=0.74),scale=(8,8,8),strength=0.20,rmin=0.62,rmax=0.86)
        lime=brushed(mat('limestoneball',(0.24,0.20,0.16),rough=0.68),scale=(12,12,12),strength=0.16,rmin=0.56,rmax=0.80)
        brass=brushed(mat('brass',(0.62,0.44,0.20),rough=0.26,metal=1.0),scale=(1.2,30,1.2),strength=0.03,rmin=0.18,rmax=0.32)
        box((2.0,0.15,-1.18),(3.3,2.2,1.15),trav,bev=0.04)   # block top z=-0.605
        # cradle: semicircle curve radius 0.82, centre z=0.28, tube 0.07 ->
        # bottom outer z=0.28-0.82-0.07=-0.61 tangent to block top
        cu=bpy.data.curves.new('cradle','CURVE'); cu.dimensions='3D'
        cu.bevel_depth=0.07; cu.bevel_resolution=10; cu.use_fill_caps=True
        sp=cu.splines.new('POLY'); n=49; sp.points.add(n-1)
        for i in range(n):
            a=math.pi+math.pi*i/(n-1)
            sp.points[i].co=(2.0+0.82*math.cos(a),0.15,0.28+0.82*math.sin(a),1)
        cr=bpy.data.objects.new('cradle',cu); sc.collection.objects.link(cr); cr.data.materials.append(brass)
        for dx in (-0.82,0.82):  # finial balls on cradle ends
            sphere((2.0+dx,0.15,0.28),0.105,brass)
        # sphere r0.62 tangent inside cradle: centre 0.75-0.62=0.13 below cradle centre
        sphere((2.0,0.15,0.15),0.62,lime)
        area((-5,-4.5,5.2),3000,7,(1,0.94,0.86),look=(2.0,0,-0.4))
        area((6.5,-3.5,2.8),900,6,(0.95,0.96,0.98),look=(2.0,0,-0.4))
        strip((-3.4,-4.8,4.6),(6,1.8,1),(1,0.95,0.88),3.0,rot=(math.radians(46),0,math.radians(-10)))
        cam((-1.9,-10.6,1.5),(0.45,0,-0.30),lens=58,fstop=6.3)
    elif scene_name == 'prism':
        # BATCH2-9 Gemini: glass prism + clean spectral fan, bright copy UL.
        # Rule 3 fake dispersion (no firefly caustics), 6 crisp bands.
        cyclorama((0.33,0.34,0.36), fz=-1.80)  # 2d light gray floor/studio
        sc.cycles.transmission_bounces=12
        gm=glass('prismglass',(0.72,0.83,0.87),rough=0.03,ior=1.52)
        # triangular prism resting on floor, axis along Y, apex up
        cx,cz,half,h,dep=0.35,-1.80,1.15,2.05,2.1
        tri=[(cx-half,cz),(cx+half,cz),(cx,cz+h)]
        verts=[(x,-dep/2,z) for x,z in tri]+[(x,dep/2,z) for x,z in tri]
        faces=[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
        me=bpy.data.meshes.new('prism'); me.from_pydata(verts,[],faces); me.update()
        pr=bpy.data.objects.new('prism',me); sc.collection.objects.link(pr)
        bev=pr.modifiers.new('bev','BEVEL'); bev.width=0.025; bev.segments=3
        pr.data.materials.append(gm)
        # soft-alpha spectral fan on floor toward lower-right (gradient image)
        S=256; img=bpy.data.images.new('band',S,64,alpha=True); pix=[0.0]*(S*64*4)
        for py in range(64):
            a=math.sin(math.pi*py/63)**0.38
            for pxx in range(S):
                fade=(1-pxx/S*0.55)*min(1,pxx/28)
                idx=(py*S+pxx)*4; pix[idx:idx+4]=[1,1,1,a*fade]
        img.pixels.foreach_set(pix)
        cols=[(1.0,0.25,0.18),(1.0,0.55,0.12),(1.0,0.85,0.20),(0.35,0.90,0.35),(0.20,0.65,1.0),(0.55,0.35,1.0)]
        for i,col in enumerate(cols):
            m=bpy.data.materials.new('spec%d'%i); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
            out=nt.nodes.new('ShaderNodeOutputMaterial')
            tex=nt.nodes.new('ShaderNodeTexImage'); tex.image=img
            emis=nt.nodes.new('ShaderNodeEmission'); emis.inputs['Color'].default_value=(*col,1); emis.inputs['Strength'].default_value=3.2  # 2c8 with wider band spacing, colour survives AgX  # 2c saturated on dark floor
            transp=nt.nodes.new('ShaderNodeBsdfTransparent')
            mix=nt.nodes.new('ShaderNodeMixShader')
            nt.links.new(tex.outputs['Alpha'],mix.inputs['Fac'])
            nt.links.new(transp.outputs[0],mix.inputs[1]); nt.links.new(emis.outputs[0],mix.inputs[2])
            nt.links.new(mix.outputs[0],out.inputs['Surface'])
            bpy.ops.mesh.primitive_plane_add(size=1,location=(2.35+i*0.14,-0.95+i*0.42,-1.775+i*0.002),
                                             rotation=(0,0,math.radians(-20-i*5.5)))  # 2c fan spreads diagonally
            o=bpy.context.object; o.scale=(3.7,0.31,1); o.data.materials.append(m)  # 2c crisper bands
            o.visible_shadow=False
        # 2b incoming beam: soft-alpha gradient plane, no hard 2D edges
        bimg=bpy.data.images.new('beamfeather',256,64,alpha=True); bpix=[0.0]*(256*64*4)
        for py in range(64):
            av=math.sin(math.pi*py/63)**1.8
            for pxx in range(256):
                au=math.sin(math.pi*min(1.0,pxx/300))**0.30
                idx=(py*256+pxx)*4; bpix[idx:idx+4]=[1,1,1,av*au]
        bimg.pixels.foreach_set(bpix)
        bm=bpy.data.materials.new('beam'); bm.use_nodes=True; nt=bm.node_tree; nt.nodes.clear()
        out=nt.nodes.new('ShaderNodeOutputMaterial'); tex=nt.nodes.new('ShaderNodeTexImage'); tex.image=bimg
        emis=nt.nodes.new('ShaderNodeEmission'); emis.inputs['Color'].default_value=(1,0.98,0.94,1); emis.inputs['Strength'].default_value=2.6  # 2c beam not white slab
        transp=nt.nodes.new('ShaderNodeBsdfTransparent'); mix=nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(tex.outputs['Alpha'],mix.inputs['Fac']); nt.links.new(transp.outputs[0],mix.inputs[1])
        nt.links.new(emis.outputs[0],mix.inputs[2]); nt.links.new(mix.outputs[0],out.inputs['Surface'])
        # quad beam in XZ plane aimed at prism left face, UV alpha gradient
        import math as _m
        _d=(_m.cos(_m.radians(-26)),_m.sin(_m.radians(-26))); _n=(-_d[1],_d[0]); _c=(-1.30,0.70); _L,_W=3.5,0.15  # 2c2 hairline beam  # 2c narrow beam ending at prism face
        _verts=[]
        for _u,_v in [(0,-1),(1,-1),(1,1),(0,1)]:
            _px=_c[0]+(_u-0.5)*_L*_d[0]+_v*_W*_n[0]; _pz=_c[1]+(_u-0.5)*_L*_d[1]+_v*_W*_n[1]
            _verts.append((_px,-0.55,_pz))
        _me=bpy.data.meshes.new('beam'); _me.from_pydata(_verts,[],[(0,1,2,3)]); _me.update()
        _uv=_me.uv_layers.new(name='UV')
        for _loop,_uvc in zip(_me.loops,[(0,0),(1,0),(1,1),(0,1)]): _uv.data[_loop.index].uv=_uvc
        bo=bpy.data.objects.new('beam',_me); sc.collection.objects.link(bo); bo.data.materials.append(bm); bo.visible_shadow=False
        area((-5,-4.5,5.4),1300,7,(1,0.97,0.93),look=(0.8,0,-0.6))  # 2c8 half light, spectrum not washed
        area((6,-3.5,3.0),400,6,(0.94,0.96,1),look=(0.8,0,-0.6))
        strip((-3.6,-4.6,4.8),(6,1.8,1),(1,0.98,0.95),3.4,rot=(math.radians(46),0,math.radians(-10)))
        cam((-1.4,-10.8,1.9),(0.55,0,-0.55),lens=58,fstop=7.1)
    elif scene_name == 'ceramictile':
        # BATCH2-10 Gemini: satin ceramic tile grid + ledge, diagonal window
        # bands. Rules 2 controlled parallel bands, 7 individual beveled tiles.
        cyclorama((0.60,0.59,0.56), fz=-2.05)
        grout=mat('grout',(0.42,0.42,0.41),rough=0.92)
        glazes=[mat('glaze%d'%i,c,rough=0.14,**{'Coat Weight':0.6,'Coat Roughness':0.18}) for i,c in enumerate([(0.78,0.77,0.74),(0.74,0.74,0.71),(0.81,0.80,0.77),(0.76,0.76,0.73),(0.79,0.78,0.75),(0.73,0.73,0.70)])]  # 2b glaze variation+clearcoat
        box((3.1,1.30,0.55),(8.2,0.30,5.1),grout)  # 2b backing past right edge  # grout backing, right hero
        for r in range(5):
            for c in range(7):
                box((0.05+c*1.02,1.10,-1.15+r*0.98),(0.94,0.14,0.90),glazes[(r*2+c)%6],rot=(0,0,math.radians(((r*7+c*3)%5-2)*0.1)),bev=0.035)  # 2b micro tilt/glaze
        # ledge step lower-left, clean for product/text
        box((1.9,0.15,-1.72),(10.6,2.5,0.34),glazes[0],bev=0.03)  # 2b ledge seamless past right border
        box((1.9,-0.55,-2.02),(10.6,1.1,0.28),grout,bev=0.02)
        # window louver blockers off-frame upper-left -> parallel soft bands
        blockm=mat('blocker',(0.2,0.2,0.2),rough=0.9)
        for i in range(4):
            b=box((-4.6+i*0.55,-3.4,3.6-i*0.85),(0.34,0.10,4.6),blockm,rot=(0,math.radians(18),math.radians(24)))
            b.visible_camera=False
        sun_d=bpy.data.lights.new('sun','SUN'); sun_d.energy=3.4; sun_d.angle=math.radians(2.2); sun_d.color=(1,0.92,0.82)
        sun=bpy.data.objects.new('sun',sun_d); sc.collection.objects.link(sun)
        sun.rotation_euler=(math.radians(52),math.radians(-10),math.radians(-30))
        area((-6,-4.5,4.2),1200,7,(1,0.95,0.90),look=(1.6,0.8,0))
        cam((-2.5,-13.0,1.7),(0.55,0.6,-0.15),lens=58,fstop=7.1)

    elif scene_name == 'glassorbs':
        cyclorama((0.42,0.40,0.36), fz=-1.95); sc.cycles.transmission_bounces=12
        trav=brushed(mat('trav',(0.46,0.41,0.34),rough=0.74),scale=(8,8,8),strength=0.2,rmin=0.62,rmax=0.86)
        box((1.9,0.2,-1.55),(4.6,2.6,0.8),trav,bev=0.04)
        for (x,z,r,t) in [(0.7,-0.55,0.62,(0.75,0.88,0.86)),(1.85,-0.35,0.82,(0.82,0.90,0.88)),(3.0,-0.62,0.55,(0.88,0.84,0.74)),(2.45,-0.78,0.38,(0.78,0.86,0.90))]:
            sphere((x,0.1,z),r,glass('orb',t,rough=0.03,ior=1.5))
        area((-5,-4.5,5.2),3000,7,(1,0.95,0.88),look=(1.9,0,-0.5)); area((6.5,-3.5,2.8),900,6,(0.94,0.97,1),look=(1.9,0,-0.5))
        strip((-3.4,-4.8,4.6),(6,1.8,1),(1,0.96,0.9),3.2,rot=(math.radians(46),0,math.radians(-10)))
        cam((-2.0,-11.5,1.6),(0.35,0,-0.45),lens=58,fstop=6.3)
    elif scene_name == 'velvetfold':
        cyclorama((0.015,0.045,0.035), fz=-2.6)
        vel=mat('velvet',(0.004,0.07,0.045),rough=0.62,**{'Sheen Weight':0.7,'Sheen Roughness':0.4,'Sheen Color':(0.12,0.55,0.38,1)})
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=380,y_subdivisions=220,size=2,location=(0,0,-0.5))
        d=bpy.context.object; d.scale=(8.8,5.4,1); bpy.ops.object.transform_apply(scale=True)
        for v in d.data.vertices:
            x,y=v.co.x,v.co.y; env=0.25+0.75/(1+math.exp(-(x*0.5-y*0.3-0.2)*0.8))
            v.co.z+=env*(0.95*math.tanh(1.4*math.sin(x*1.55+y*0.8))/math.tanh(1.4)+0.06*math.sin(x*2.0+y))
        bpy.ops.object.shade_smooth(); d.data.materials.append(vel)
        area((-6,-3.5,4.8),1300,7,(1,0.94,0.85),look=(1.2,0.3,-0.5)); area((5.5,-3,3.6),1000,6,(0.9,1,0.95),look=(1.2,0.3,-0.5))
        strip((0.5,-5,5.8),(9,2.2,1),(1,0.96,0.9),2.8,rot=(math.radians(50),0,math.radians(-8)))
        cam((-1.5,-12.4,3.2),(0.5,0.8,-0.45),lens=62,fstop=7.1)
    elif scene_name == 'marbleslab':
        cyclorama((0.30,0.29,0.27), fz=-1.95)
        mar=brushed(mat('marble',(0.52,0.51,0.49),rough=0.22,**{'Coat Weight':0.5,'Coat Roughness':0.15}),scale=(2,22,2),strength=0.45,rmin=0.14,rmax=0.3)
        box((2.2,0.7,-0.15),(3.4,0.35,3.6),mar,bev=0.05)
        sphere((1.35,-0.15,-1.25),0.72,mar); cyl((3.05,-0.1,-1.15),0.5,1.6,mar)
        area((-5,-4.5,5.2),2800,7,(1,0.95,0.89),look=(2.0,0,-0.5)); area((6.5,-3.5,2.8),800,6,(0.94,0.97,1),look=(2.0,0,-0.5))
        strip((-3.4,-4.8,4.6),(6,1.8,1),(1,0.96,0.9),3.0,rot=(math.radians(46),0,math.radians(-10)))
        cam((-2.1,-12.0,1.6),(0.35,0,-0.4),lens=58,fstop=6.3)
    elif scene_name == 'ceramicvases':
        cyclorama((0.50,0.46,0.40), fz=-1.95)
        box((1.9,0.3,-1.78),(5.2,2.8,0.34),brushed(mat('shelf',(0.42,0.37,0.30),rough=0.8),scale=(9,9,9),strength=0.18,rmin=0.7,rmax=0.92),bev=0.03)
        def vase(cx,h,r,col):
            prof=[(0.01,0),(r*0.72,0),(r,0.18*h),(r*0.92,0.55*h),(r*0.45,0.82*h),(r*0.38,h),(r*0.46,h)]
            seg=64; verts=[]; faces=[]
            for rr,zz in prof:
                for i in range(seg):
                    a=i/seg*math.tau; verts.append((cx+rr*math.cos(a),0.25+rr*math.sin(a),-1.61+zz))
            for j in range(len(prof)-1):
                for i in range(seg):
                    k=(i+1)%seg; faces.append((j*seg+i,j*seg+k,(j+1)*seg+k,(j+1)*seg+i))
            me=bpy.data.meshes.new('vase'); me.from_pydata(verts,[],faces); me.update()
            o=bpy.data.objects.new('vase',me); sc.collection.objects.link(o)
            for poly in me.polygons: poly.use_smooth=True
            o.data.materials.append(brushed(mat('ceramic',col,rough=0.42,**{'Coat Weight':0.35,'Coat Roughness':0.25}),scale=(24,24,24),strength=0.08,rmin=0.34,rmax=0.52))
        vase(0.75,2.5,0.62,(0.36,0.28,0.20)); vase(2.0,3.3,0.72,(0.03,0.16,0.14)); vase(3.15,2.1,0.55,(0.42,0.18,0.08))
        area((-5,-4.5,5.2),3000,7,(1,0.94,0.86),look=(1.9,0,-0.4)); area((6.5,-3.5,2.8),900,6,(0.95,0.97,1),look=(1.9,0,-0.4))
        strip((-3.4,-4.8,4.6),(6,1.8,1),(1,0.95,0.88),3.0,rot=(math.radians(46),0,math.radians(-10)))
        cam((-2.0,-12.2,1.7),(0.35,0,-0.35),lens=58,fstop=6.3)
    elif scene_name == 'icecrystal':
        cyclorama((0.36,0.42,0.47), fz=-1.95); sc.cycles.transmission_bounces=12
        ice=glass('ice',(0.62,0.80,0.90),rough=0.16,ior=1.31)
        box((1.9,0.3,-1.82),(5.0,2.8,0.26),mat('frostbase',(0.62,0.68,0.72),rough=0.6),bev=0.04)
        for (x,y,h,r,tilt) in [(0.9,0.4,2.2,0.42,10),(1.8,0.1,3.2,0.55,-6),(2.7,0.45,2.5,0.46,14),(3.4,0.0,1.7,0.34,-16),(1.35,-0.25,1.5,0.3,22)]:
            bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r,radius2=0.02,depth=h,location=(x,y,-1.69+h/2),rotation=(math.radians(tilt),0,math.radians(tilt*0.6)))
            o=bpy.context.object; o.data.materials.append(ice)
        area((-5,-4.5,5.2),2800,7,(0.92,0.97,1),look=(2.0,0,-0.4)); area((6.5,-3.5,2.8),1100,6,(0.85,0.93,1),look=(2.0,0,-0.4))
        strip((-3.4,-4.8,4.6),(6,1.8,1),(0.92,0.97,1),3.4,rot=(math.radians(46),0,math.radians(-10)))
        cam((-2.0,-12.0,1.7),(0.35,0,-0.35),lens=58,fstop=6.3)
    elif scene_name == 'pearlpyramid':
        cyclorama((0.28,0.25,0.22), fz=-1.95)
        pearl=mat('pearl',(0.62,0.55,0.47),rough=0.18,**{'Coat Weight':0.8,'Coat Roughness':0.12,'Sheen Weight':0.4,'Sheen Color':(1,0.9,0.95,1)})
        box((2.0,0.25,-1.72),(4.4,2.6,0.46),brushed(mat('stone',(0.40,0.37,0.33),rough=0.8),scale=(9,9,9),strength=0.18,rmin=0.68,rmax=0.9),bev=0.04)
        r=0.42
        for row in range(3):
            for i in range(3-row):
                sphere((1.15+i*0.88+row*0.44,0.25,-1.49+r+row*0.74),r,pearl)
        sphere((3.25,-0.35,-1.07),0.42,pearl)
        area((-5,-4.5,5.2),3000,7,(1,0.95,0.89),look=(2.0,0,-0.6)); area((6.5,-3.5,2.8),900,6,(0.96,0.94,1),look=(2.0,0,-0.6))
        strip((-3.4,-4.8,4.6),(6,1.8,1),(1,0.96,0.92),3.2,rot=(math.radians(46),0,math.radians(-10)))
        cam((-2.0,-11.8,1.6),(0.35,0,-0.5),lens=58,fstop=6.3)
    elif scene_name == 'glasstubes':
        cyclorama((0.10,0.11,0.12), fz=-2.0); sc.cycles.transmission_bounces=12
        tube=glass('tube',(0.85,0.90,0.90),rough=0.06,ior=1.48)
        warm=emit('warmcore',(1,0.72,0.42),2.6)
        box((2.0,0.45,-1.88),(5.2,2.2,0.24),mat('darkbase',(0.05,0.055,0.06),rough=0.5,metal=0.4),bev=0.03)
        for i,x in enumerate([0.45,1.25,2.05,2.85,3.65]):
            h=2.6+0.45*math.sin(i*1.1)
            cyl((x,0.45,-1.76+h/2),0.17,h,tube,verts=48)
            cyl((x,0.45,-1.76+h/2),0.055,h-0.25,warm,verts=24)
            cyl((x,0.45,-1.70),0.24,0.12,mat('cap',(0.35,0.30,0.22),rough=0.3,metal=1.0),verts=48)
        area((-5,-4.5,5.0),1500,7,(1,0.93,0.84),look=(2.0,0,-0.4)); area((6.5,-3.5,2.8),700,6,(0.92,0.96,1),look=(2.0,0,-0.4))
        cam((-2.1,-12.4,1.7),(0.35,0,-0.35),lens=58,fstop=6.3)
    elif scene_name == 'inkswirl':
        cyclorama((0.03,0.10,0.12), fz=-2.4); sc.cycles.transmission_bounces=12
        ink=mat('ink',(0.01,0.16,0.20),rough=0.25,**{'Transmission Weight':0.55,'IOR':1.35})
        ink2=mat('ink2',(0.02,0.30,0.34),rough=0.3,**{'Transmission Weight':0.65,'IOR':1.35})
        for (mr,mnr,zz,tilt,m) in [(1.25,0.20,0.35,18,ink),(0.95,0.16,-0.25,-24,ink2),(0.62,0.12,0.75,40,ink2)]:
            bpy.ops.mesh.primitive_torus_add(major_radius=mr,minor_radius=mnr,major_segments=96,minor_segments=32,location=(2.05,0.3,zz),rotation=(math.radians(72),math.radians(tilt),0))
            o=bpy.context.object; o.scale=(1,1,0.55); bpy.ops.object.shade_smooth(); o.data.materials.append(m)
        for i in range(18):
            a=i*2.4; sphere((2.05+1.35*math.cos(a),-0.1,0.1+0.8*math.sin(a)),0.035+0.002*i,ink2)
        area((-5,-4.5,5.2),2400,7,(0.9,0.98,1),look=(2.0,0,-0.2)); area((6.5,-3.5,2.8),900,6,(0.8,0.95,1),look=(2.0,0,-0.2))
        strip((-3.4,-4.8,4.6),(6,1.8,1),(0.9,0.98,1),3.0,rot=(math.radians(46),0,math.radians(-10)))
        cam((-2.0,-11.6,1.4),(0.35,0,-0.25),lens=58,fstop=5.6)
    elif scene_name == 'coppertorus':
        cyclorama((0.40,0.37,0.33), fz=-1.95)
        copper=brushed(mat('copper',(0.62,0.30,0.16),rough=0.26,metal=1.0),scale=(1.2,36,1.2),strength=0.04,rmin=0.18,rmax=0.34)
        box((2.0,0.25,-1.72),(4.2,2.4,0.46),brushed(mat('limestone',(0.44,0.40,0.34),rough=0.82),scale=(9,9,9),strength=0.2,rmin=0.7,rmax=0.92),bev=0.04)
        bpy.ops.mesh.primitive_torus_add(major_radius=1.15,minor_radius=0.34,major_segments=96,minor_segments=48,location=(2.0,0.25,-0.55),rotation=(math.radians(12),math.radians(-18),0))
        o=bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(copper)
        cyl((2.0,0.25,-1.32),0.16,0.35,mat('stem',(0.08,0.08,0.09),rough=0.35,metal=1.0))
        area((-5,-4.5,5.2),3000,7,(1,0.94,0.86),look=(2.0,0,-0.4)); area((6.5,-3.5,2.8),900,6,(0.94,0.96,1),look=(2.0,0,-0.4))
        strip((-3.4,-4.8,4.6),(6,1.8,1),(1,0.95,0.88),3.2,rot=(math.radians(46),0,math.radians(-10)))
        cam((-2.0,-11.8,1.6),(0.35,0,-0.4),lens=58,fstop=6.3)
    elif scene_name == 'linenwave':
        cyclorama((0.34,0.30,0.25), fz=-2.6)
        linen=brushed(mat('linen',(0.40,0.33,0.24),rough=0.82,**{'Sheen Weight':0.35,'Sheen Roughness':0.6,'Sheen Color':(1,0.95,0.85,1)}),scale=(90,90,90),strength=0.35,rmin=0.74,rmax=0.95)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=380,y_subdivisions=220,size=2,location=(0,0,-0.55))
        d=bpy.context.object; d.scale=(8.8,5.4,1); bpy.ops.object.transform_apply(scale=True)
        for v in d.data.vertices:
            x,y=v.co.x,v.co.y; env=0.2+0.8/(1+math.exp(-(x*0.5-y*0.35-0.3)*0.8))
            v.co.z+=env*(0.8*math.tanh(1.3*math.sin(x*1.7-y*0.7+0.5))/math.tanh(1.3)+0.05*math.sin(x*2.4+y))
        bpy.ops.object.shade_smooth(); d.data.materials.append(linen)
        area((-6,-3.5,4.8),2600,7,(1,0.94,0.86),look=(1.2,0.3,-0.5)); area((5.5,-3,3.6),1100,6,(0.97,0.95,0.92),look=(1.2,0.3,-0.5))
        strip((0.5,-5,5.8),(9,2.2,1),(1,0.96,0.9),2.8,rot=(math.radians(50),0,math.radians(-8)))
        cam((-1.5,-12.4,3.2),(0.5,0.8,-0.45),lens=62,fstop=7.1)
    elif scene_name in ('riverstones','pitcher','perforated','folders','toggle','rattan','beaker','pleatfan','coppervalve','pastcubes'):
        # Batch3 REDO exact Gemini concepts. Hero right ~42%, left copy space.
        def lights(look=(2.0,0,-0.4), e1=3000, e2=900):
            area((-5,-4.5,5.2),e1,7,(1,0.94,0.86),look=look); area((6.5,-3.5,2.8),e2,6,(0.94,0.97,1),look=look)
            strip((-3.4,-4.8,4.6),(6,1.8,1),(1,0.95,0.88),3.0,rot=(math.radians(46),0,math.radians(-10)))
        def lathe(cx,cy,base,prof,material,seg=72):
            verts=[]; faces=[]
            for rr,zz in prof:
                for i in range(seg):
                    a=i/seg*math.tau; verts.append((cx+rr*math.cos(a),cy+rr*math.sin(a),base+zz))
            for j in range(len(prof)-1):
                for i in range(seg):
                    k=(i+1)%seg; faces.append((j*seg+i,j*seg+k,(j+1)*seg+k,(j+1)*seg+i))
            me=bpy.data.meshes.new('lathe'); me.from_pydata(verts,[],faces); me.update()
            o=bpy.data.objects.new('lathe',me); sc.collection.objects.link(o)
            for p in me.polygons: p.use_smooth=True
            o.data.materials.append(material); return o
        if scene_name=='riverstones':
            # APPROVED 10/10 batch3redo - DO NOT RENDER, exact PNG copied. Code restored approx original.
            cyclorama((0.55,0.51,0.45),fz=-1.95)
            box((2.0,0.3,-1.86),(5.6,3.1,0.18),mat('slab',(0.62,0.58,0.51),rough=0.85),bev=0.05)
            cols=[(0.42,0.39,0.35),(0.60,0.53,0.44),(0.45,0.52,0.58),(0.68,0.62,0.54)]
            z=-1.77
            for i,(r,sx,sy,sz,dx) in enumerate([(1.0,1.3,0.98,0.44,0),(0.82,1.24,0.92,0.42,0.12),(0.62,1.18,0.9,0.40,-0.07),(0.44,1.12,0.86,0.38,0.06)]):
                sphere((2.0+dx,0.3,z+r*sz),r,mat('stone',cols[i],rough=0.6),scale=(sx,sy,sz)); z+=2*r*sz*0.84
            lights(); cam((-2.0,-12.0,1.5),(0.35,0,-0.45),lens=58,fstop=6.3)
        elif scene_name=='pitcher':
            # 3d Gemini a9fd exact: ceramic Roughness 0.56, Specular IOR Level 0.35, lower key
            # so shoulder highlight rolls off; backdrop/slab deepened a clear step (visible).
            cyclorama((0.16,0.15,0.135),fz=-1.95)
            box((2.0,0.3,-1.86),(5.4,3.0,0.18),mat('slab',(0.34,0.31,0.27),rough=0.85),bev=0.04)
            cer=brushed(mat('ceramic',(0.70,0.66,0.60),rough=0.56,**{'Specular IOR Level':0.35}),scale=(30,30,30),strength=0.05,rmin=0.50,rmax=0.64)
            lathe(1.6,0.35,-1.77,[(0.01,0),(0.54,0),(0.70,0.25),(0.75,0.95),(0.60,1.75),(0.43,2.2),(0.41,2.5),(0.52,2.62),(0.47,2.7)],cer)
            cu=bpy.data.curves.new('handle','CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.085; cu.bevel_resolution=8; cu.use_fill_caps=True
            sp=cu.splines.new('BEZIER'); sp.bezier_points.add(2)
            for bp,co in zip(sp.bezier_points,[(2.08,0.35,0.62),(2.95,0.35,0.18),(2.3,0.35,-1.08)]):
                bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
            ho=bpy.data.objects.new('handle',cu); sc.collection.objects.link(ho); ho.data.materials.append(cer)
            lathe(3.2,0.02,-1.77,[(0.01,0),(0.36,0),(0.45,0.12),(0.50,0.6),(0.52,0.8)],cer)
            lights(e1=2300,e2=800); cam((-2.0,-12.0,1.6),(0.35,0,-0.4),lens=58,fstop=6.3)
        elif scene_name=='perforated':
            # 3d Gemini a9fd exact: chamfered perimeter edge trim Roughness 0.28 Metallic 1.0,
            # backdrop deepened a clear step so plate edges separate (visible).
            cyclorama((0.20,0.22,0.25),fz=-2.0)
            steel=brushed(mat('steel',(0.30,0.33,0.36),rough=0.28,metal=1.0),scale=(2,80,2),strength=0.05,rmin=0.22,rmax=0.36)
            trim=mat('trim',(0.10,0.11,0.12),rough=0.28,metal=1.0)
            backing=mat('backing',(0.045,0.055,0.065),rough=0.85,metal=0.0)
            box((2.05,0.62,-0.3),(3.4,0.10,3.4),backing,bev=0.03)
            box((2.05,0.55,-0.3),(3.4,0.14,3.4),steel,bev=0.03)
            box((0.38,0.50,-0.3),(0.10,0.10,3.46),trim,bev=0.04); box((3.72,0.50,-0.3),(0.10,0.10,3.46),trim,bev=0.04)
            box((2.05,0.50,1.37),(3.46,0.10,0.10),trim,bev=0.04); box((2.05,0.50,-1.97),(3.46,0.10,0.10),trim,bev=0.04)
            for ix in range(4):
                for iz in range(5):
                    x=2.05-0.93+ix*0.62; zz=-0.3-1.24+iz*0.62
                    cyl((x,0.475,zz),0.165,0.05,backing,rot=(math.radians(90),0,0),verts=48)
                    bpy.ops.mesh.primitive_torus_add(major_radius=0.165,minor_radius=0.032,major_segments=48,minor_segments=12,location=(x,0.45,zz),rotation=(math.radians(90),0,0))
                    bpy.context.object.data.materials.append(steel)
            lights(e1=3200,e2=1200); cam((-2.0,-12.2,1.2),(0.35,0,-0.4),lens=58,fstop=7.1)
        elif scene_name=='folders':
            # 3d Gemini a9fd exact: top ivory (0.86,0.83,0.78) Roughness 0.74 + delicate paper
            # grain bump (amplified so crop shows it); backdrop deepened a clear step.
            cyclorama((0.14,0.12,0.10),fz=-1.95)
            cols=[(0.36,0.22,0.12),(0.60,0.55,0.47),(0.39,0.24,0.13),(0.56,0.51,0.44)]
            z=-1.95
            for i in range(4):
                m=brushed(mat('folder',cols[i],rough=0.74),scale=(240,240,240),strength=0.35,rmin=0.68,rmax=0.84)
                ang=math.radians(-3+2*i); dx=0.06*i
                box((2.0+dx,0.32,z+0.19),(3.7,2.55,0.38),m,rot=(0,0,ang),bev=0.03)
                box((3.55+dx,-0.55,z+0.42),(0.95,0.5,0.10),m,rot=(0,0,ang),bev=0.03)
                z+=0.40
            lights(e1=3200); area((2.0,2.5,4.5),1400,5,(1,0.96,0.9),look=(2.0,0.3,-0.6))
            cam((-2.1,-12.2,2.1),(0.35,0,-0.6),lens=58,fstop=6.3)
        elif scene_name=='toggle':
            # 3d Gemini a9fd exact: dial aluminium Roughness 0.30 + wider area light so left
            # knurl specular peak softens; backdrop deepened a clear step.
            cyclorama((0.16,0.19,0.23),fz=-2.0)
            plate=brushed(mat('gunmetal',(0.10,0.12,0.14),rough=0.38,metal=0.9),scale=(2,60,2),strength=0.04,rmin=0.30,rmax=0.46)
            alu=brushed(mat('alu',(0.38,0.41,0.44),rough=0.30,metal=1.0),scale=(40,40,40),strength=0.03,rmin=0.26,rmax=0.38)
            box((2.05,0.55,-0.45),(3.4,0.28,3.1),plate,bev=0.07)
            cyl((1.55,0.32,0.05),0.66,0.38,alu,rot=(math.radians(90),0,0),verts=96)
            for i in range(36):
                a=i/36*math.tau
                box((1.55+0.66*math.cos(a),0.32,0.05+0.66*math.sin(a)),(0.085,0.40,0.085),alu,rot=(0,-a,0),bev=0.035)
            sphere((1.55,0.08,0.05),0.16,plate)
            box((1.55,0.10,0.52),(0.06,0.06,0.34),mat('mark',(0.72,0.50,0.16),rough=0.4,metal=0.6))
            cyl((3.05,0.38,-0.75),0.30,0.22,alu,rot=(math.radians(90),0,0),verts=56)
            cyl((3.05,0.08,-0.55),0.075,0.8,alu,rot=(math.radians(52),0,0),verts=32)
            sphere((3.05,-0.22,-0.28),0.14,alu)
            for sx,sz in [(0.68,0.92),(3.42,0.92),(0.68,-1.82),(3.42,-1.82)]:
                sphere((sx,0.38,sz),0.09,alu)
            lights(e1=2100,e2=900); area((-3.5,-6.5,3.5),1500,10,(1,0.96,0.9),look=(1.8,0.3,-0.2)); cam((-2.0,-12.2,1.1),(0.35,0,-0.4),lens=58,fstop=7.1)
        elif scene_name=='rattan':
            # 3d Gemini a9fd exact (most work): backing warm mid-tone (0.52,0.42,0.30), fill
            # light inside weave so gaps stay soft, frame bevel softened; backdrop deeper warm.
            cyclorama((0.26,0.22,0.17),fz=-2.0)
            canes=[brushed(mat('cane',(0.34,0.20,0.09),rough=0.52),scale=(8,40,8),strength=0.10,rmin=0.46,rmax=0.60),
                   brushed(mat('cane2',(0.28,0.155,0.065),rough=0.52),scale=(40,8,8),strength=0.10,rmin=0.46,rmax=0.60),
                   brushed(mat('cane3',(0.39,0.24,0.11),rough=0.52),scale=(8,40,8),strength=0.10,rmin=0.46,rmax=0.60)]
            frame=mat('frame',(0.34,0.23,0.13),rough=0.55)
            cx,cy,cz=2.05,0.55,-0.3
            box((cx,cy+0.14,cz),(3.45,0.06,3.45),mat('backing',(0.30,0.20,0.11),rough=0.8),bev=0.02)
            box((cx-1.72,cy,cz),(0.13,0.16,3.54),frame,bev=0.055); box((cx+1.72,cy,cz),(0.13,0.16,3.54),frame,bev=0.055)
            box((cx,cy,cz+1.72),(3.57,0.16,0.13),frame,bev=0.055); box((cx,cy,cz-1.72),(3.57,0.16,0.13),frame,bev=0.055)
            nx,nz=8,8; dx=3.3/nx; dz=3.3/nz
            for ix in range(nx):
                for iz in range(nz):
                    front=((ix+iz)%2==0)
                    cyl((cx-1.65+dx*(ix+0.5),cy+(-0.07 if front else 0.07),cz-1.65+dz*(iz+0.5)),0.085,dz*1.02,canes[(ix+iz)%3],verts=20)
                    cyl((cx-1.65+dx*(ix+0.5),cy+(0.07 if front else -0.07),cz-1.65+dz*(iz+0.5)),0.085,dx*1.02,canes[(ix+2*iz)%3],rot=(0,math.radians(90),0),verts=20)
            lights(e1=3000,e2=1200); area((2.05,-3.0,-0.3),450,6,(1,0.95,0.88),look=(2.05,0.55,-0.3)); cam((-2.0,-12.4,1.1),(0.35,0,-0.4),lens=58,fstop=7.1)
        elif scene_name=='beaker':
            # 3d Gemini a9fd exact: base slab edge defined (bevel + contact shadow) - slab a
            # clear step darker than floor/wall; pastel liquids + glass kept as approved-look.
            cyclorama((0.30,0.33,0.36),fz=-1.95); sc.cycles.transmission_bounces=12; sc.cycles.caustics_refractive=False
            gl=glass('borosilicate',(0.92,0.96,0.97),rough=0.04,ior=1.47)
            box((2.0,0.3,-1.88),(5.4,3.0,0.14),mat('slab',(0.20,0.23,0.26),rough=0.45),bev=0.025)
            lathe(1.45,0.35,-1.81,[(0.01,0),(0.55,0),(0.62,0.08),(0.62,1.75),(0.67,1.86)],gl)
            lathe(1.45,0.35,-1.78,[(0.01,0),(0.52,0),(0.56,0.06),(0.56,0.92)],mat('liquid',(0.28,0.48,0.50),rough=0.12,**{'Transmission Weight':0.65,'IOR':1.33}))
            lathe(2.85,0.3,-1.81,[(0.01,0),(0.42,0),(0.30,0.1),(0.27,0.25),(0.27,2.5),(0.32,2.62)],gl)
            lathe(2.85,0.3,-1.78,[(0.01,0),(0.23,0),(0.23,1.55)],mat('liquid2',(0.44,0.52,0.32),rough=0.12,**{'Transmission Weight':0.65,'IOR':1.33}))
            tick=mat('tick',(0.35,0.38,0.40),rough=0.5)
            for i in range(6): box((2.85,-0.01,-1.2+i*0.42),(0.22 if i%2==0 else 0.14,0.03,0.035),tick)
            for i in range(4): box((1.45,-0.29,-1.35+i*0.4),(0.26 if i%2==0 else 0.16,0.03,0.035),tick)
            strip((4.6,-2.0,0.6),(0.5,3.6,1),(0.25,0.32,0.38),4.0,rot=(0,math.radians(-42),0))
            strip((0.2,-2.0,0.8),(0.5,3.6,1),(0.30,0.36,0.42),3.0,rot=(0,math.radians(42),0))
            lights(e1=3000,e2=1100); cam((-2.0,-12.0,1.5),(0.35,0,-0.4),lens=58,fstop=6.3)
        elif scene_name=='pleatfan':
            # 3d Gemini a9fd exact: backdrop grey (0.76,0.76,0.77) stepped deeper in linear
            # so outer arc separates clearly; warm paper fan kept.
            cyclorama((0.15,0.15,0.16),fz=-1.95)
            paper=brushed(mat('paper',(0.74,0.71,0.66),rough=0.76),scale=(60,60,60),strength=0.08,rmin=0.70,rmax=0.84)
            cx,cz=2.05,-1.9; n=26; verts=[]; faces=[]
            for j,r in enumerate([0.35,2.9]):
                for i in range(n+1):
                    a=math.radians(18+144*i/n); y=0.3+(0.17 if i%2 else -0.17)*(r/2.9)
                    verts.append((cx+r*math.cos(a),y,cz+r*math.sin(a)))
            for i in range(n): faces.append((i,i+1,n+1+i+1,n+1+i))
            me=bpy.data.meshes.new('fan'); me.from_pydata(verts,[],faces); me.update()
            o=bpy.data.objects.new('fan',me); sc.collection.objects.link(o); o.data.materials.append(paper)
            sol=o.modifiers.new('sol','SOLIDIFY'); sol.thickness=0.025
            cyl((cx,0.3,cz+0.1),0.16,0.4,mat('pivot',(0.60,0.57,0.52),rough=0.6),rot=(math.radians(90),0,0),verts=40)
            box((2.05,0.3,-1.92),(3.6,1.6,0.12),mat('base',(0.30,0.28,0.25),rough=0.7),bev=0.04)
            lights(); cam((-2.0,-12.2,1.4),(0.35,0,-0.4),lens=58,fstop=6.3)
        elif scene_name=='coppervalve':
            # 3d Gemini a9fd exact: brass Roughness 0.28, copper Roughness 0.30, soft wide
            # area light so wheel highlight stays broad; backdrop deepened a clear step.
            cyclorama((0.20,0.185,0.17),fz=-2.0)
            copper=brushed(mat('copper',(0.52,0.24,0.12),rough=0.30,metal=1.0),scale=(1.2,36,1.2),strength=0.04,rmin=0.26,rmax=0.38)
            brass=brushed(mat('brass',(0.55,0.38,0.14),rough=0.28,metal=1.0),scale=(30,30,30),strength=0.04,rmin=0.24,rmax=0.36)
            cyl((1.95,0.45,0.55),0.30,3.3,copper,rot=(0,math.radians(90),0),verts=56)
            sphere((3.55,0.45,0.55),0.32,copper)
            cyl((3.55,0.45,-0.7),0.30,2.5,copper,verts=56)
            cyl((0.34,0.45,0.55),0.52,0.14,copper,rot=(0,math.radians(90),0),verts=48)
            cyl((0.55,0.45,0.55),0.40,0.28,brass,rot=(0,math.radians(90),0),verts=48)
            for a in (45,135,225,315):
                cyl((0.26,0.45+0.40*math.cos(math.radians(a)),0.55+0.40*math.sin(math.radians(a))),0.055,0.08,brass,rot=(0,math.radians(90),0),verts=20)
            cyl((3.55,0.45,-1.92),0.5,0.16,copper,verts=48)
            cyl((1.15,0.45,0.55),0.38,0.18,brass,rot=(0,math.radians(90),0),verts=48)
            sphere((2.35,0.45,0.62),0.42,brass,scale=(1,0.9,1))
            cyl((2.35,0.12,0.62),0.13,0.55,brass,rot=(math.radians(90),0,0),verts=32)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.72,minor_radius=0.085,major_segments=72,minor_segments=20,location=(2.35,-0.18,0.62),rotation=(math.radians(90),0,0))
            w=bpy.context.object; bpy.ops.object.shade_smooth(); w.data.materials.append(brass)
            for a in (0,60,120):
                cyl((2.35,-0.18,0.62),0.055,1.36,brass,rot=(0,math.radians(90-a),0),verts=20)
            cyl((2.35,-0.18,0.62),0.17,0.2,brass,rot=(math.radians(90),0,0),verts=36)
            lights(e1=2000,e2=800); area((-3.0,-6.5,4.0),1600,10,(1,0.96,0.9),look=(2.2,0.4,0.2)); cam((-2.0,-12.2,1.2),(0.35,0,-0.4),lens=58,fstop=6.3)
        elif scene_name=='pastcubes':
            # APPROVED 10/10 batch3redo - DO NOT RENDER, exact PNG copied. Code restored approx original.
            cyclorama((0.58,0.56,0.52),fz=-1.95)
            cols=[(0.45,0.58,0.46),(0.72,0.55,0.52),(0.72,0.65,0.52),(0.58,0.68,0.74),(0.70,0.62,0.50)]
            specs=[(1.1,0.45,1.2),(2.45,0.5,1.35),(3.6,0.35,1.05),(2.45,0.1,1.0),(3.15,-0.15,0.85)]
            for i,(x,y,s) in enumerate(specs):
                z=-1.95+s/2+(1.35 if i==3 else 0)
                box((x,y,z),(s,s,s),mat('concrete',cols[i],rough=0.8),rot=(0,0,math.radians(-8+5*i)),bev=0.045)
            lights(); cam((-2.2,-12.4,2.2),(0.35,0,-0.6),lens=58,fstop=6.3)

    elif scene_name in ('steppingslabs','acrylicblocks','terrazzotray','alulouvers','whitecolumn','quiltedlinen','brasslamp','hexbolt','envelopetag','springcollar'):
        # Batch4 exact Gemini fd91 part2 concepts. Bright minimalist, hero right, left copy space.
        def lights(look=(2.0,0,-0.4), e1=3000, e2=900):
            area((-5,-4.5,5.2),e1,7,(1,0.94,0.86),look=look); area((6.5,-3.5,2.8),e2,6,(0.94,0.97,1),look=look)
            strip((-3.4,-4.8,4.6),(6,1.8,1),(1,0.95,0.88),3.0,rot=(math.radians(46),0,math.radians(-10)))
        def lathe(cx,cy,base,prof,material,seg=72):
            verts=[]; faces=[]
            for rr,zz in prof:
                for i in range(seg):
                    a=i/seg*math.tau; verts.append((cx+rr*math.cos(a),cy+rr*math.sin(a),base+zz))
            for j in range(len(prof)-1):
                for i in range(seg):
                    k=(i+1)%seg; faces.append((j*seg+i,j*seg+k,(j+1)*seg+k,(j+1)*seg+i))
            me=bpy.data.meshes.new('lathe'); me.from_pydata(verts,[],faces); me.update()
            o=bpy.data.objects.new('lathe',me); sc.collection.objects.link(o)
            for pp in me.polygons: pp.use_smooth=True
            o.data.materials.append(material); return o
        def tube(pts,r,material):
            cu=bpy.data.curves.new('tube','CURVE'); cu.dimensions='3D'
            cu.bevel_depth=r; cu.bevel_resolution=8; cu.use_fill_caps=True
            sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
            for bp,co in zip(sp.points,pts): bp.co=(*co,1)
            o=bpy.data.objects.new('tube',cu); sc.collection.objects.link(o); o.data.materials.append(material); return o
        if scene_name=='steppingslabs':
            cyclorama((0.16,0.15,0.13),fz=-1.95)
            box((2.0,0.35,-1.90),(5.8,3.4,0.10),mat('pale_ground',(0.34,0.31,0.26),rough=0.92),bev=0.04)
            slate=brushed(mat('slate',(0.045,0.060,0.075),rough=0.72),scale=(14,14,14),strength=0.30,rmin=0.62,rmax=0.86)
            sand=brushed(mat('sandstone',(0.34,0.21,0.11),rough=0.86),scale=(16,16,16),strength=0.35,rmin=0.76,rmax=0.95)
            sand2=brushed(mat('sandstone2',(0.42,0.28,0.16),rough=0.86),scale=(16,16,16),strength=0.35,rmin=0.76,rmax=0.95)
            for (cx,cy,rx,ry,m,seed) in [(0.95,0.80,0.95,0.68,slate,3),(2.35,-0.05,1.05,0.75,sand,7),(3.70,0.85,0.85,0.62,sand2,11)]:
                rng=random.Random(seed); seg=56; verts=[]; faces=[]
                for zz in (-1.85,-1.66):
                    for i in range(seg):
                        a=i/seg*math.tau; w=1+0.07*math.sin(a*3+seed)+0.04*math.sin(a*5+seed*2)
                        verts.append((cx+rx*w*math.cos(a),cy+ry*w*math.sin(a),zz))
                verts.append((cx,cy,-1.66))
                for i in range(seg):
                    k=(i+1)%seg; faces.append((i,k,k+seg,i+seg)); faces.append((seg+i,seg+k,2*seg))
                me=bpy.data.meshes.new('slab'); me.from_pydata(verts,[],faces); me.update()
                o=bpy.data.objects.new('slab',me); sc.collection.objects.link(o)
                for pp in me.polygons: pp.use_smooth=True
                o.data.materials.append(m)
            lights(); cam((-2.0,-12.0,2.3),(0.35,0,-0.7),lens=58,fstop=6.3)
        elif scene_name=='acrylicblocks':
            cyclorama((0.15,0.14,0.12),fz=-1.95); sc.cycles.transmission_bounces=10; sc.cycles.caustics_refractive=False
            box((2.0,0.3,-1.88),(5.6,3.1,0.14),mat('ivory',(0.62,0.58,0.51),rough=0.82),bev=0.04)
            acr=glass('acrylic',(0.93,0.97,0.98),rough=0.05,ior=1.49)
            slate=brushed(mat('slate',(0.055,0.065,0.08),rough=0.78),scale=(14,14,14),strength=0.25,rmin=0.68,rmax=0.88)
            box((1.25,0.35,-0.85),(1.35,1.35,1.95),acr,rot=(0,0,math.radians(-8)),bev=0.045)
            box((2.75,0.15,-1.25),(1.15,1.15,1.15),acr,rot=(0,0,math.radians(14)),bev=0.045)
            box((3.75,0.55,-1.05),(0.95,1.25,1.55),slate,rot=(0,0,math.radians(-5)),bev=0.035)
            strip((4.8,-2.2,1.2),(0.45,4.0,1),(0.9,0.96,1),5,rot=(0,math.radians(-42),0))
            strip((-0.2,-2.2,1.4),(0.45,4.0,1),(1,0.94,0.86),4,rot=(0,math.radians(42),0))
            lights(); cam((-2.0,-12.0,1.6),(0.35,0,-0.45),lens=58,fstop=6.3)
        elif scene_name=='terrazzotray':
            cyclorama((0.17,0.16,0.13),fz=-1.95)
            tz=bpy.data.materials.new('terrazzo'); tz.use_nodes=True; nt=tz.node_tree
            b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=0.62
            tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(3.2,3.2,3.2)
            vor=nt.nodes.new('ShaderNodeTexVoronoi'); vor.voronoi_dimensions='3D'
            if 'Scale' in vor.inputs: vor.inputs['Scale'].default_value=7.0
            ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation='CONSTANT'
            stops=[(0.0,(0.78,0.74,0.67,1)),(0.45,(0.62,0.50,0.38,1)),(0.65,(0.45,0.48,0.40,1)),(0.82,(0.70,0.58,0.46,1)),(1.0,(0.55,0.52,0.47,1))]
            ramp.color_ramp.elements[0].position,ramp.color_ramp.elements[0].color=stops[0]
            ramp.color_ramp.elements[1].position,ramp.color_ramp.elements[1].color=stops[-1]
            for pos,col in stops[1:-1]:
                e=ramp.color_ramp.elements.new(pos); e.color=col
            mixn=nt.nodes.new('ShaderNodeMixRGB'); mixn.blend_type='MIX'; mixn.inputs['Fac'].default_value=0.68
            mixn.inputs['Color1'].default_value=(0.80,0.76,0.69,1)
            nt.links.new(tc.outputs['Object'],mp.inputs['Vector']); nt.links.new(mp.outputs[0],vor.inputs['Vector'])
            nt.links.new(vor.outputs['Color'],ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'],mixn.inputs['Color2'])
            nt.links.new(mixn.outputs['Color'],b.inputs['Base Color'])
            box((2.05,0.3,-1.82),(3.9,2.5,0.24),tz,bev=0.05)
            box((2.05,0.3,-1.64),(3.55,2.18,0.14),tz,bev=0.04)
            vessel=brushed(mat('stoneware',(0.16,0.24,0.18),rough=0.58),scale=(24,24,24),strength=0.10,rmin=0.50,rmax=0.66)
            lathe(1.55,0.35,-1.57,[(0.01,0),(0.52,0),(0.68,0.18),(0.72,0.75),(0.55,1.25),(0.34,1.45),(0.32,1.62),(0.40,1.70)],vessel)
            lathe(3.05,0.05,-1.57,[(0.01,0),(0.38,0),(0.46,0.12),(0.46,0.55),(0.40,0.62)],brushed(mat('cup',(0.66,0.60,0.52),rough=0.6),scale=(24,24,24),strength=0.08,rmin=0.52,rmax=0.68))
            lights(); cam((-2.0,-12.0,2.0),(0.35,0,-0.6),lens=58,fstop=6.3)
        elif scene_name=='alulouvers':
            cyclorama((0.17,0.16,0.15),fz=-2.0)
            alu=brushed(mat('alu',(0.46,0.48,0.50),rough=0.25,metal=1.0),scale=(50,1.5,1.5),strength=0.04,rmin=0.20,rmax=0.32)
            frame=mat('frame',(0.72,0.71,0.68),rough=0.55,metal=0.25)
            backing=mat('backing',(0.28,0.32,0.36),rough=0.9)
            cx,cy,cz=2.15,0.55,-0.3
            box((cx,cy+0.18,cz),(3.3,0.08,3.6),backing,bev=0.02)
            for i in range(13):
                z=cz+1.55-i*0.26
                box((cx,cy,z),(3.15,0.42,0.045),alu,rot=(math.radians(-42),0,0),bev=0.012)
            box((cx-1.68,cy-0.05,cz),(0.14,0.30,3.75),frame,bev=0.03); box((cx+1.68,cy-0.05,cz),(0.14,0.30,3.75),frame,bev=0.03)
            box((cx,cy-0.05,cz+1.85),(3.5,0.30,0.14),frame,bev=0.03); box((cx,cy-0.05,cz-1.85),(3.5,0.30,0.14),frame,bev=0.03)
            lights(e1=3400); cam((-2.0,-12.2,1.2),(0.35,0,-0.4),lens=58,fstop=7.1)
        elif scene_name=='whitecolumn':
            cyclorama((0.11,0.11,0.10),fz=-1.95)
            plaster=brushed(mat('plaster',(0.58,0.57,0.54),rough=0.65),scale=(20,20,20),strength=0.08,rmin=0.58,rmax=0.74)
            box((2.35,0.45,-1.82),(2.5,1.9,0.26),plaster,bev=0.04)
            box((2.35,0.45,-1.62),(2.1,1.6,0.16),plaster,bev=0.03)
            seg=160; rows=[(-1.54,1.02),(-1.42,0.92),(2.6,0.92)]
            verts=[]; faces=[]
            for zz,rr in rows:
                for i in range(seg):
                    a=i/seg*math.tau; r=rr*(1+0.055*math.cos(a*18))
                    verts.append((2.35+r*math.cos(a),0.45+r*math.sin(a)*0.82,zz))
            for j in range(len(rows)-1):
                for i in range(seg):
                    k=(i+1)%seg; faces.append((j*seg+i,j*seg+k,(j+1)*seg+k,(j+1)*seg+i))
            me=bpy.data.meshes.new('column'); me.from_pydata(verts,[],faces); me.update()
            o=bpy.data.objects.new('column',me); sc.collection.objects.link(o)
            for pp in me.polygons: pp.use_smooth=True
            o.data.materials.append(plaster)
            area((-5.5,-4.0,3.5),3600,6,(1,0.95,0.88),look=(2.35,0.4,-0.2))
            area((6.5,-3.5,2.5),700,6,(0.94,0.96,1),look=(2.35,0.4,-0.2))
            strip((-0.6,-3.6,2.2),(0.5,5.0,1),(1,0.95,0.88),5,rot=(0,math.radians(40),0))
            cam((-2.0,-12.2,1.3),(0.35,0,-0.35),lens=58,fstop=7.1)
        elif scene_name=='quiltedlinen':
            cyclorama((0.16,0.14,0.12),fz=-2.0)
            linen=brushed(mat('linen',(0.44,0.36,0.26),rough=0.58,**{'Sheen Weight':0.8,'Sheen Roughness':0.55,'Sheen Color':(1,0.95,0.86,1)}),scale=(110,110,110),strength=0.28,rmin=0.52,rmax=0.72)
            seam=mat('seam',(0.40,0.34,0.26),rough=0.8)
            cx,cz,w,h=2.15,-0.25,3.3,3.5; nx,nz=120,120; verts=[]; faces=[]
            for iz in range(nz+1):
                for ix in range(nx+1):
                    u=ix/nx; v=iz/nz
                    puff=(math.sin(math.pi*(u*4%1))*math.sin(math.pi*(v*4%1)))**0.65
                    edge=min(u,1-u,v,1-v); ef=min(1,edge/0.06)
                    y=0.55-0.34*puff*ef
                    verts.append((cx-w/2+w*u,y,cz-h/2+h*v))
            for iz in range(nz):
                for ix in range(nx):
                    a=iz*(nx+1)+ix; faces.append((a,a+1,a+nx+2,a+nx+1))
            me=bpy.data.meshes.new('quilt'); me.from_pydata(verts,[],faces); me.update()
            o=bpy.data.objects.new('quilt',me); sc.collection.objects.link(o)
            for pp in me.polygons: pp.use_smooth=True
            o.data.materials.append(linen)
            sol=o.modifiers.new('sol','SOLIDIFY'); sol.thickness=0.14; sol.offset=1
            for i in range(1,4):
                box((cx-w/2+w*i/4,0.50,cz),(0.035,0.06,h-0.1),seam)
                box((cx,0.50,cz-h/2+h*i/4),(w-0.1,0.06,0.035),seam)
            lights(e1=3200); cam((-2.0,-12.2,1.2),(0.35,0,-0.4),lens=58,fstop=7.1)
        elif scene_name=='brasslamp':
            cyclorama((0.13,0.11,0.09),fz=-1.95)
            box((2.0,0.3,-1.88),(5.6,3.1,0.14),mat('putty',(0.48,0.43,0.36),rough=0.85),bev=0.04)
            brass=brushed(mat('brass',(0.58,0.40,0.15),rough=0.28,metal=1.0),scale=(30,30,30),strength=0.04,rmin=0.22,rmax=0.36)
            dark=mat('dark',(0.08,0.07,0.06),rough=0.5,metal=0.6)
            cyl((1.35,0.35,-1.72),0.78,0.20,brass,verts=64)
            cyl((1.35,0.35,-1.56),0.55,0.14,brass,verts=64)
            tube([(1.35,0.35,-1.55),(1.35,0.35,0.55)],0.075,brass)
            sphere((1.35,0.35,0.58),0.17,brass)
            tube([(1.35,0.35,0.58),(2.85,0.20,1.45)],0.07,brass)
            sphere((2.88,0.20,1.47),0.16,brass)
            lathe(3.15,0.15,0.55,[(0.78,0),(0.74,0.08),(0.42,0.72),(0.30,0.88),(0.32,0.95)],brass)
            sphere((3.15,0.15,0.68),0.20,emit('bulb',(1,0.78,0.48),3.5))
            area((3.15,-0.6,0.3),900,2.5,(1,0.80,0.55),look=(3.15,0.3,-1.8))
            lights(e1=2600); cam((-2.0,-12.0,1.5),(0.35,0,-0.4),lens=58,fstop=6.3)
        elif scene_name=='hexbolt':
            cyclorama((0.30,0.32,0.35),fz=-1.95)
            box((2.0,0.3,-1.88),(5.6,3.1,0.14),brushed(mat('surface',(0.38,0.40,0.43),rough=0.5,metal=0.7),scale=(2,60,2),strength=0.05,rmin=0.42,rmax=0.60),bev=0.04)
            steel=brushed(mat('steel',(0.48,0.51,0.55),rough=0.26,metal=1.0),scale=(30,30,30),strength=0.04,rmin=0.20,rmax=0.34)
            # bolt lying diagonally: hex head left, threaded shaft right
            bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=0.78,depth=0.62,location=(1.05,0.25,-1.12),rotation=(0,math.radians(90),math.radians(12)))
            head=bpy.context.object; bev=head.modifiers.new('bev','BEVEL'); bev.width=0.035; bev.segments=2; head.data.materials.append(steel)
            cyl((1.48,0.25,-1.12),0.52,0.16,steel,rot=(0,math.radians(90),0),verts=56)
            cyl((2.65,0.25,-1.12),0.38,2.2,steel,rot=(0,math.radians(90),0),verts=56)
            for i in range(11):
                bpy.ops.mesh.primitive_torus_add(major_radius=0.39,minor_radius=0.045,major_segments=48,minor_segments=12,location=(1.85+i*0.17,0.25,-1.12),rotation=(0,math.radians(90),0))
                bpy.context.object.data.materials.append(steel)
            cyl((3.85,0.25,-1.12),0.34,0.22,steel,rot=(0,math.radians(90),0),verts=48)
            # washer flat in front
            bpy.ops.mesh.primitive_torus_add(major_radius=0.52,minor_radius=0.17,major_segments=64,minor_segments=24,location=(3.15,-0.75,-1.70))
            w=bpy.context.object; w.scale=(1,1,0.42); bpy.ops.object.shade_smooth(); w.data.materials.append(steel)
            lights(e1=3200,e2=1200); cam((-2.0,-12.0,1.9),(0.35,0,-0.7),lens=58,fstop=6.3)
        elif scene_name=='envelopetag':
            cyclorama((0.14,0.13,0.11),fz=-1.95)
            box((2.0,0.3,-1.90),(5.8,3.3,0.10),mat('surface',(0.55,0.51,0.46),rough=0.88),bev=0.04)
            paper=brushed(mat('paper',(0.62,0.59,0.54),rough=0.78),scale=(220,220,220),strength=0.22,rmin=0.72,rmax=0.86)
            kraft=brushed(mat('kraft',(0.38,0.24,0.12),rough=0.82),scale=(200,200,200),strength=0.25,rmin=0.76,rmax=0.90)
            ang=math.radians(-7)
            box((2.0,0.35,-1.72),(3.6,2.45,0.10),paper,rot=(0,0,ang),bev=0.025)
            # flap: triangle prism on top face
            verts=[(0.28,-0.72,-1.66),(3.72,-0.72,-1.66),(2.0,0.55,-1.66),(0.28,-0.72,-1.60),(3.72,-0.72,-1.60),(2.0,0.55,-1.60)]
            faces=[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)]
            me=bpy.data.meshes.new('flap'); me.from_pydata(verts,[],faces); me.update()
            o=bpy.data.objects.new('flap',me); sc.collection.objects.link(o); o.rotation_euler=(0,0,ang)
            o.data.materials.append(brushed(mat('flap',(0.70,0.67,0.62),rough=0.78),scale=(220,220,220),strength=0.2,rmin=0.72,rmax=0.86))
            box((3.35,-0.55,-1.58),(1.05,1.55,0.07),kraft,rot=(0,0,math.radians(16)),bev=0.09)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.13,minor_radius=0.035,major_segments=40,minor_segments=12,location=(3.62,-1.12,-1.52))
            bpy.context.object.data.materials.append(mat('eyelet',(0.55,0.42,0.20),rough=0.3,metal=1.0))
            tube([(3.62,-1.12,-1.50),(3.05,-1.55,-1.48),(2.45,-1.35,-1.50)],0.028,mat('cord',(0.30,0.20,0.12),rough=0.85))
            lights(); cam((-2.0,-12.0,2.6),(0.35,0,-0.8),lens=58,fstop=6.3)
        elif scene_name=='springcollar':
            cyclorama((0.34,0.37,0.40),fz=-1.95)
            box((2.05,0.3,-1.88),(4.6,2.8,0.14),mat('slate_surface',(0.42,0.46,0.50),rough=0.72),bev=0.04)
            steel=brushed(mat('steel',(0.50,0.53,0.57),rough=0.24,metal=1.0),scale=(30,30,30),strength=0.03,rmin=0.18,rmax=0.32)
            collar=brushed(mat('collar',(0.10,0.11,0.13),rough=0.34,metal=0.95),scale=(40,40,40),strength=0.04,rmin=0.28,rmax=0.42)
            cyl((2.05,0.3,-1.62),0.95,0.38,collar,verts=72)
            cyl((2.05,0.3,1.28),0.95,0.38,collar,verts=72)
            for zz in (-1.40,1.06):
                bpy.ops.mesh.primitive_torus_add(major_radius=0.82,minor_radius=0.07,major_segments=72,minor_segments=16,location=(2.05,0.3,zz))
                bpy.context.object.data.materials.append(steel)
            cu=bpy.data.curves.new('spring','CURVE'); cu.dimensions='3D'
            cu.bevel_depth=0.115; cu.bevel_resolution=10; cu.use_fill_caps=True
            sp=cu.splines.new('POLY'); n=420; sp.points.add(n-1)
            for i in range(n):
                t=i/(n-1); a=t*math.tau*6.5
                sp.points[i].co=(2.05+0.68*math.cos(a),0.3+0.68*math.sin(a),-1.38+2.42*t,1)
            o=bpy.data.objects.new('spring',cu); sc.collection.objects.link(o); o.data.materials.append(steel)
            lights(e1=3200,e2=1200); cam((-2.0,-12.2,1.3),(0.35,0,-0.35),lens=58,fstop=6.3)

    else:
        print('UNKNOWN', scene_name); sys.exit(1)

sc.render.resolution_x = RESX; sc.render.resolution_y = int(RESX*9/16); sc.render.resolution_percentage = 100
sc.cycles.samples = max(SAMPLES,256) if scene_name in ('concretecorner','soap','liquid') else max(SAMPLES,160) if scene_name in ('plinth','flutedpedestal','glasscards','prism') else max(SAMPLES,96)
sc.render.dither_intensity = 1.2  # rule 10 anti-banding
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.010 if scene_name in ('concretecorner','soap','liquid') else 0.02  # 1t clean gradients, no banding/grain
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
