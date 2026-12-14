import bpy, math, random, sys, os, time
from mathutils import Vector

argv = sys.argv[sys.argv.index('--')+1:]
# scene outprefix frames samples engine resx mode(start-end or 'still')
scene_name, outprefix = argv[0], argv[1]
FRAMES, SAMPLES, ENGINE, RESX = int(argv[2]), int(argv[3]), argv[4], int(argv[5])
MODE = argv[6] if len(argv) > 6 else 'anim'
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = ENGINE  # CYCLES or BLENDER_EEVEE_NEXT
if ENGINE == 'CYCLES':
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.07
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.device = 'CPU'
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 4
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 4.0
    sc.cycles.use_light_tree = True
else:
    try:
        sc.eevee.taa_render_samples = 32
        sc.eevee.use_raytracing = True
    except Exception as e:
        print('eevee opts', e)
sc.render.resolution_x = RESX
sc.render.resolution_y = int(RESX*9/16)
sc.render.resolution_percentage = 100
sc.render.fps = 24
sc.frame_start = 1
sc.frame_end = FRAMES
sc.render.image_settings.file_format = 'PNG'
sc.render.use_persistent_data = True
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = 0.1
world = bpy.data.worlds.new('W'); sc.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.004,0.006,0.02,1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.5

ANIM = []  # fn(t) t in radians 0..2pi seamless
def on_frame(scene):
    t = (scene.frame_current-1)/FRAMES*2*math.pi
    for f in ANIM: f(t)
bpy.app.handlers.frame_change_pre.append(on_frame)

def mat(name, color, rough=0.4, metal=0.0, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*color,1)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    for k,v in kw.items():
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    return m

def glass_mat(name, color, rough=0.03):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    g = nt.nodes.new('ShaderNodeBsdfGlass')
    g.inputs['Color'].default_value = (*color,1)
    g.inputs['Roughness'].default_value = rough
    g.inputs['IOR'].default_value = 1.45
    nt.links.new(g.outputs[0], o.inputs[0])
    return m

def emit_mat(name, color, strength=3.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*color,1)
    e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0])
    return m

def gradient_bg(name, c1, c2, c3, emit=0.55):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.9
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*c1,1)
    ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (*c3,1)
    el = ramp.color_ramp.elements.new(0.5); el.color = (*c2,1)
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['X'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bsdf.inputs['Base Color'])
    if 'Emission Color' in bsdf.inputs:
        nt.links.new(ramp.outputs[0], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = emit
    return m

def backdrop(c1,c2,c3, floor_color=(0.01,0.008,0.04), floor_rough=0.1, y=4.5, fz=-1.5):
    bpy.ops.mesh.primitive_plane_add(size=34, location=(0,y,3), rotation=(math.radians(90),0,0))
    bpy.context.object.data.materials.append(gradient_bg('bg',c1,c2,c3))
    bpy.ops.mesh.primitive_plane_add(size=34, location=(0,0,fz))
    fl = bpy.context.object
    fl.data.materials.append(mat('floor',floor_color,rough=floor_rough,metal=0.15))

def add_cam(loc, look=(0,0,0), lens=52, fstop=None):
    cd = bpy.data.cameras.new('Cam'); cd.lens = lens
    cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam)
    cam.location = loc
    d = Vector(look)-Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z','Y').to_euler()
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = d.length
    sc.camera = cam
    return cam

def area(loc, energy, size, color=(1,1,1), look=(0,0,0)):
    ld = bpy.data.lights.new('A','AREA'); ld.energy = energy; ld.shape='RECTANGLE'
    ld.size = size; ld.size_y = size*0.6; ld.color = color
    o = bpy.data.objects.new('A', ld); sc.collection.objects.link(o); o.location = loc
    d = Vector(look)-Vector(loc); o.rotation_euler = d.to_track_quat('-Z','Y').to_euler()
    return o

def point(loc, energy, color):
    ld = bpy.data.lights.new('P','POINT'); ld.energy = energy; ld.color = color
    ld.shadow_soft_size = 0.4
    o = bpy.data.objects.new('P', ld); sc.collection.objects.link(o); o.location = loc
    return o

def strip(loc, scale, color, strength=6.0, rot=(0,0,0)):
    """Emissive plane = reflection strip for chrome/glass."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = scale
    o.data.materials.append(emit_mat('strip', color, strength))
    o.visible_camera = False
    return o

def box(name, loc, scale, material, bevel=0.0, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = scale  # no transform_apply: it bakes location, breaks animated boxes
    if bevel:
        mod = o.modifiers.new('bev','BEVEL'); mod.width = bevel; mod.segments = 3
        bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o

def sphere(name, loc, r, material, scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=48, ring_count=32)
    o = bpy.context.object; o.name = name; o.scale = scale
    bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o

def float_anim(obj, base_z, amp, phase=0.0, rot_speed=0.0):
    bx, by = obj.location.x, obj.location.y
    br = tuple(obj.rotation_euler)
    def f(t, o=obj, bz=base_z, a=amp, p=phase, rs=rot_speed, br=br):
        o.location.z = bz + a*math.sin(t+p)
        if rs: o.rotation_euler = (br[0]+rs*math.sin(t+p), br[1], br[2]+rs*0.7*math.sin(t*1.0+p))
    ANIM.append(f)

# ============ 1 GLASS / GEL ============
if scene_name == 'glass':
    backdrop((0.62,0.52,0.50),(0.85,0.74,0.70),(0.55,0.68,0.75), floor_color=(0.55,0.48,0.46), floor_rough=0.12)
    bpy.ops.object.metaball_add(type='BALL', location=(-1.15,0,0.05))
    mb = bpy.context.object; mb.data.resolution = 0.07; mb.data.render_resolution = 0.05
    mb.data.materials.append(glass_mat('gelpink',(1.0,0.5,0.85),0.02))
    for loc,r in [((-0.15,0.1,0.5),0.9),((0.7,-0.1,-0.2),0.75),((-0.5,0.25,-0.7),0.65),((0.2,0.3,0.95),0.5)]:
        el = mb.data.elements.new(); el.co = loc; el.radius = r; el.stiffness = 2.0
    bpy.ops.mesh.primitive_torus_add(major_radius=0.88, minor_radius=0.32, major_segments=80, minor_segments=40,
                                     location=(1.95,0.15,0.3), rotation=(math.radians(65),math.radians(15),math.radians(20)))
    tor = bpy.context.object; bpy.ops.object.shade_smooth()
    tor.data.materials.append(glass_mat('glasscyan',(0.5,0.95,1.0),0.015))
    sph = []
    for i,(loc,r,c) in enumerate([
        ((-2.45,-0.5,-0.7),0.5,(0.6,0.9,1.0)), ((2.75,-0.7,-0.8),0.44,(1.0,0.7,0.95)),
        ((0.9,-1.0,-0.9),0.34,(0.75,1.0,0.85)), ((-2.0,0.8,1.1),0.3,(1.0,0.8,0.65)),
        ((2.8,0.9,1.3),0.27,(0.7,0.8,1.0)), ((-2.9,0.5,0.4),0.38,(0.95,0.65,1.0))]):
        s = sphere(f's{i}', loc, r, glass_mat(f'g{i}', c, 0.01)); sph.append((s,loc[2],i))
    core = sphere('core', (-1.1,0.05,0.1), 0.15, emit_mat('core',(1.0,0.35,0.75),2.2))
    sphere('core2', (1.95,0.15,0.3), 0.08, emit_mat('core2',(0.2,0.85,1.0),2.5))
    area((-4,-4,5),900,5,(1,0.9,1)); area((5,-3,3),500,4,(0.6,0.9,1))
    point((-3.5,-2,1.5),120,(1,0.3,0.8)); point((4,-2,0.5),100,(0.1,0.8,1)); point((0,-3,3.5),80,(1,1,1))
    add_cam((0,-9.4,1.0),(0,0,0.05),lens=52,fstop=4.5)
    def anim(t):
        mb.location.z = 0.05 + 0.16*math.sin(t)
        s = 1+0.035*math.sin(2*t); mb.scale = (s,s,2-s if False else 1-0.03*math.sin(2*t))
        tor.rotation_euler = (math.radians(65)+0.5*math.sin(t), math.radians(15)+t*0.5, math.radians(20)+0.4*math.cos(t))
        tor.location.z = 0.3+0.14*math.sin(t+1.2)
        core.location.z = 0.1+0.16*math.sin(t)
        for o,bz,i in sph: o.location.z = bz+0.13*math.sin(t+i*1.05)
    ANIM.append(anim)

# ============ 2 SILK ============
elif scene_name == 'silk':
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=150,y_subdivisions=85,size=2,location=(0,0,0))
    cloth = bpy.context.object; cloth.scale=(6.4,4.6,1)
    bpy.ops.object.transform_apply(scale=True)
    base = [(v.co.x, v.co.y) for v in cloth.data.vertices]
    bpy.ops.object.shade_smooth()
    sub = cloth.modifiers.new('sub','SUBSURF'); sub.levels=1; sub.render_levels=1
    m = bpy.data.materials.new('silk'); m.use_nodes=True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.36
    for k,v in [('Sheen Weight',1.0),('Sheen Roughness',0.3),('Specular IOR Level',0.7)]:
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if 'Sheen Color' in bsdf.inputs: bsdf.inputs['Sheen Color'].default_value = (1.0,0.7,0.6,1)
    fres = nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value = 1.35
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=0.0; ramp.color_ramp.elements[0].color=(0.35,0.16,0.10,1)
    ramp.color_ramp.elements[1].position=1.0; ramp.color_ramp.elements[1].color=(1.0,0.82,0.62,1)
    el=ramp.color_ramp.elements.new(0.45); el.color=(0.78,0.42,0.30,1)
    el2=ramp.color_ramp.elements.new(0.75); el2.color=(0.95,0.62,0.45,1)
    nt.links.new(fres.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bsdf.inputs['Base Color'])
    tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=260; tex.inputs['Detail'].default_value=2
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.12; bump.inputs['Distance'].default_value=0.02
    nt.links.new(tex.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs[0], bsdf.inputs['Normal'])
    cloth.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=40,location=(0,3.5,-2.4))
    bpy.context.object.data.materials.append(gradient_bg('bd',(0.72,0.60,0.50),(0.90,0.80,0.68),(0.62,0.50,0.42)))
    area((-5,-4,5),1300,7,(1,0.88,0.8)); area((5.5,-3,3.5),650,5,(0.65,0.85,1))
    point((0,-4,2.5),70,(1,0.75,0.65)); point((-6,1,1),90,(1,0.4,0.55))
    add_cam((0,-8.4,3.1),(0,0.35,0.1),lens=55,fstop=5.6)
    me = cloth.data
    def anim(t):
        # travelling wave left->right, seamless (phase = t)
        for v,(x,y) in zip(me.vertices, base):
            v.co.z = (0.55*math.sin(x*1.15 + y*0.55 - t)
                      + 0.34*math.sin(x*2.3 - y*1.1 + 1.7 - 2*t)
                      + 0.16*math.sin(x*4.6 + y*2.2 - 3*t)
                      + 0.30*math.sin(y*1.6 - x*0.4 + 0.6 - t)
                      + 0.05*math.sin(x*11.0 + y*7.0 - 4*t))
        me.update()
    ANIM.append(anim)

# ============ 3 CHIP ============
elif scene_name == 'chip':
    pcb = mat('pcb',(0.004,0.03,0.02),rough=0.32,metal=0.25)
    box('board',(0,0,-0.16),(5.2,3.1,0.16),pcb,bevel=0.04)
    gold = mat('gold',(0.85,0.55,0.12),rough=0.22,metal=1.0)
    copper = mat('copper',(0.72,0.35,0.15),rough=0.3,metal=1.0)
    silver = mat('silver',(0.75,0.78,0.82),rough=0.18,metal=1.0)
    dark = mat('chipbody',(0.012,0.014,0.02),rough=0.28,metal=0.4)
    glow_trace = emit_mat('traceglow',(1.0,0.62,0.15),1.1)
    for i in range(46):
        y = -2.7 + i*0.12; x0 = random.uniform(-5,1.5); ln = random.uniform(1.2,4.2)
        mm = glow_trace if i%5==0 else gold
        box(f'tr{i}',(x0+ln/2,y,0.012),(ln/2,0.016,0.012),mm)
        if i%3==0:
            box(f'tv{i}',(x0+ln,y+0.35,0.012),(0.016,0.35,0.012),mm)
            sphere(f'via{i}',(x0+ln,y+0.7,0.02),0.045,gold,scale=(1,1,0.35))
    box('chip',(0.1,0.25,0.32),(1.55,1.55,0.32),dark,bevel=0.07)
    box('die',(0.1,0.25,0.68),(1.05,1.05,0.07),mat('die',(0.05,0.09,0.16),rough=0.12,metal=0.9),bevel=0.04)
    core_m = emit_mat('core',(0.05,0.5,0.9),1.2)
    box('diecore',(0.1,0.25,0.77),(0.55,0.55,0.03),core_m,bevel=0.02)
    for i in range(9):
        off = -0.8+i*0.2
        box(f'dl{i}',(0.1+off,0.25,0.755),(0.012,0.95,0.006),silver)
        box(f'dh{i}',(0.1,0.25+off,0.755),(0.95,0.012,0.006),silver)
    for side in range(4):
        for i in range(18):
            tt = -1.35 + i*(2.7/17)
            if side==0: loc=(0.1+tt,0.25-1.78,0.1); s_=(0.045,0.24,0.05)
            elif side==1: loc=(0.1+tt,0.25+1.78,0.1); s_=(0.045,0.24,0.05)
            elif side==2: loc=(0.1-1.78,0.25+tt,0.1); s_=(0.24,0.045,0.05)
            else: loc=(0.1+1.78,0.25+tt,0.1); s_=(0.24,0.045,0.05)
            box(f'pin{side}_{i}',loc,s_,silver,bevel=0.015)
    cap_m = mat('cap',(0.02,0.05,0.22),rough=0.25,metal=0.7)
    for i,(x,y,r,h) in enumerate([(-3.6,1.9,0.3,0.85),(-2.8,2.15,0.24,0.65),(3.7,1.8,0.32,0.95),(4.4,1.1,0.22,0.6),(-4.2,-1.6,0.26,0.7),(3.9,-2.0,0.28,0.8)]):
        bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,location=(x,y,h/2),vertices=40)
        o=bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(cap_m)
        bpy.ops.mesh.primitive_cylinder_add(radius=r*0.92,depth=0.04,location=(x,y,h+0.02),vertices=40)
        bpy.context.object.data.materials.append(silver)
    for i,(x,y,sx,sy) in enumerate([(-3.3,-0.4,0.8,0.5),(3.4,-0.5,0.9,0.55),(-2.9,0.9,0.55,0.55),(3.1,0.85,0.6,0.4)]):
        box(f'small{i}',(x,y,0.16),(sx,sy,0.16),dark,bevel=0.04)
        box(f'smalltop{i}',(x,y,0.34),(sx*0.7,sy*0.7,0.025),silver,bevel=0.02)
    pulses = []
    for i in range(14):
        y = random.uniform(-2.6,2.6)
        p = sphere(f'pulse{i}',(0,y,0.06),0.05,
               emit_mat(f'pu{i}',(0.2,0.85,1.0) if i%2 else (1.0,0.65,0.15),4.0),scale=(1,1,0.6))
        pulses.append((p,y,random.random()))
    area((-4,-4,6),1100,6,(1,0.95,0.9)); area((5,-2,4),450,4,(0.55,0.8,1))
    point((0.1,-1.5,2.2),60,(0.2,0.8,1)); point((-4,2.5,1.5),50,(1,0.6,0.2))
    cam = add_cam((3.4,-6.4,4.6),(0,0.2,0.2),lens=58,fstop=3.2)
    core_node = core_m.node_tree.nodes['Emission']
    def anim(t):
        # slow orbit sway, seamless
        ang = 0.14*math.sin(t)
        r = 7.9
        base_ang = math.atan2(-6.4,3.4)
        cam.location = (r*math.cos(base_ang+ang)*0.92, r*math.sin(base_ang+ang)*0.92, 4.6+0.35*math.sin(t+0.8))
        d = Vector((0,0.2,0.2))-Vector(cam.location)
        cam.rotation_euler = d.to_track_quat('-Z','Y').to_euler()
        for p,y,ph in pulses:
            frac = ((t/(2*math.pi)) + ph) % 1.0
            p.location.x = -4.6 + frac*9.2
            p.location.y = y
        core_node.inputs['Strength'].default_value = 1.2+0.7*math.sin(2*t)
    ANIM.append(anim)

# ============ 4 LIQUID METAL ============
elif scene_name == 'liquidmetal':
    backdrop((0.45,0.62,0.78),(0.75,0.86,0.95),(0.58,0.72,0.88), floor_color=(0.42,0.55,0.68), floor_rough=0.08)
    chrome = mat('chrome',(0.72,0.86,1.0),rough=0.10,metal=0.92)
    bpy.ops.object.metaball_add(type='BALL', location=(0,0,0.1))
    mb = bpy.context.object; mb.data.resolution = 0.06; mb.data.render_resolution = 0.045
    mb.data.materials.append(chrome)
    els = []
    for i in range(5):
        el = mb.data.elements.new(); el.radius = 0.85; el.stiffness = 2.0; els.append(el)
    drops = []
    for i,(loc,r) in enumerate([((-2.6,-0.4,-0.6),0.34),((2.7,-0.5,-0.5),0.4),((-2.0,0.6,1.2),0.24),((2.2,0.7,1.35),0.28),((0.2,-1.0,-1.0),0.3)]):
        drops.append((sphere(f'd{i}',loc,r,chrome),loc[2],i))
    strip((-5,-3,3),(3.2,0.5,1),(0.2,0.9,1.0),7,rot=(0,math.radians(55),math.radians(20)))
    strip((5,-3,2.5),(3.2,0.5,1),(1.0,0.35,0.75),6,rot=(0,math.radians(-55),math.radians(-20)))
    strip((0,-4,5.5),(4.5,0.45,1),(1,1,1),8,rot=(math.radians(35),0,0))
    strip((0,-6.5,1.2),(7,2.6,1),(0.55,0.8,0.95),2.6,rot=(math.radians(90),0,0))
    strip((-4.5,-5,0.2),(0.7,2.4,1),(0.1,0.85,1.0),5,rot=(math.radians(90),0,math.radians(18)))
    strip((4.5,-5,0.2),(0.7,2.4,1),(1.0,0.4,0.8),4.5,rot=(math.radians(90),0,math.radians(-18)))
    area((-4,-4,5),1000,5,(0.8,0.95,1)); area((5,-3,3),650,4,(1,0.8,0.95))
    strip((0,1.0,6),(7,3,1),(0.65,0.9,1.0),4.5,rot=(math.radians(50),0,0))
    point((0,-3,3),60,(1,1,1))
    add_cam((0,-9.2,1.2),(0,0,0.1),lens=52,fstop=4.5)
    def anim(t):
        # 5 lobes orbit centre, merging/splitting liquid
        for i,el in enumerate(els):
            a = t + i*2*math.pi/5
            rad = 0.85+0.45*math.sin(2*t+i)
            el.co = (rad*math.cos(a), 0.25*math.sin(2*a), 0.55*math.sin(a+0.6))
            el.radius = 0.78+0.14*math.sin(3*t+i*1.3)
        mb.location.z = 0.1+0.12*math.sin(t)
        for o,bz,i in drops: o.location.z = bz+0.16*math.sin(t+i*1.4)
    ANIM.append(anim)

# ============ 5 CRYSTAL ============
elif scene_name == 'crystal':
    backdrop((0.01,0.05,0.06),(0.02,0.12,0.13),(0.04,0.08,0.10), floor_color=(0.01,0.04,0.045), floor_rough=0.08, fz=-1.6)
    cols = [(0.55,0.95,0.90),(0.35,0.85,0.95),(0.70,1.0,0.85),(0.25,0.90,0.80),(0.60,0.95,0.75),(0.85,1.0,0.90),(0.40,0.80,0.95)]
    group = bpy.data.objects.new('grp', None); sc.collection.objects.link(group)
    specs = [(0,0,2.7,0.55,0,0),(-1.1,0.25,1.95,0.42,0.26,0.14),(1.1,0.2,2.15,0.46,-0.28,-0.1),
             (-2.0,0.5,1.35,0.34,0.48,0.28),(2.0,0.55,1.5,0.36,-0.48,0.18),(-0.58,-0.35,1.15,0.3,0.16,-0.32),
             (0.68,-0.4,1.0,0.27,-0.18,0.38)]
    for i,(x,y,h,r,tx,tz) in enumerate(specs):
        gm = glass_mat(f'cr{i}', cols[i], 0.02)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=r,depth=h,location=(x,y,-1.6+h/2),rotation=(tx,0,tz))
        body = bpy.context.object; body.data.materials.append(gm); body.parent = group
        bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r,radius2=0.0,depth=r*1.7,
            location=(x-math.sin(tz)*(h/2+r*0.8), y+math.sin(tx)*(h/2), -1.6+h+r*0.8),rotation=(tx,0,tz))
        tip = bpy.context.object; tip.data.materials.append(gm); tip.parent = group
        # inner glow core
    # rock base
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1.6,location=(0,0.25,-1.95))
    rock = bpy.context.object; rock.scale=(1.7,0.9,0.55)
    rock.data.materials.append(mat('rock',(0.03,0.02,0.07),rough=0.55,metal=0.2)); rock.parent = group
    # floating shards
    shards=[]
    for i,(loc,r) in enumerate([((-2.7,-0.3,0.9),0.2),((2.8,-0.2,1.2),0.24),((-1.6,-0.6,1.9),0.15),((1.7,-0.5,2.0),0.17)]):
        bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r,radius2=0.0,depth=r*3.2,location=loc,
                                        rotation=(math.radians(160),0,math.radians(20*i)))
        s=bpy.context.object; s.data.materials.append(glass_mat(f'sh{i}',cols[i],0.02)); shards.append((s,loc[2],i))
    area((-4,-4,5),900,5,(0.9,0.85,1)); area((5,-3,3),600,4,(0.5,0.85,1))
    point((-3,-2,1),110,(0.7,0.3,1)); point((3.2,-2,0.8),100,(0.1,0.8,1)); point((0,-3,3.5),70,(1,1,1))
    strip((0,-4,6),(5,0.5,1),(0.85,0.8,1),6,rot=(math.radians(35),0,0))
    add_cam((0,-9.0,0.9),(0,0,0.25),lens=52,fstop=4.5)
    sweep = point((-4,-2.5,2.5),140,(1,0.9,1))
    def anim(t):
        group.rotation_euler = (0,0,0.16*math.sin(t))
        sweep.location.x = 4.2*math.sin(t)
        for o,bz,i in shards:
            o.location.z = bz+0.18*math.sin(t+i*1.6)
            o.rotation_euler = (math.radians(160)+0.3*math.sin(t+i),0,math.radians(20*i)+0.4*math.sin(t*1.0+i))
    ANIM.append(anim)

# ============ 6 GEL BLOBS ============
elif scene_name == 'gelblobs':
    backdrop((0.88,0.72,0.58),(0.96,0.84,0.70),(0.82,0.64,0.52), floor_color=(0.72,0.56,0.44), floor_rough=0.1)
    def gel(name,color):
        kw = {'Coat Weight':1.0,'Coat Roughness':0.08,'Subsurface Weight':0.22}
        m = mat(name,color,rough=0.14,**kw)
        bsdf = m.node_tree.nodes['Principled BSDF']
        if 'Subsurface Radius' in bsdf.inputs: bsdf.inputs['Subsurface Radius'].default_value = (0.6,0.25,0.35)
        if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = 0.8
        return m
    blobs=[]
    specs=[((-1.65,0,0.1),0.92,(0.62,0.10,0.12)),((0.15,-0.25,0.42),1.05,(0.72,0.28,0.06)),
           ((1.8,0.05,0.05),0.85,(0.55,0.06,0.24)),((-2.7,-0.5,-0.8),0.48,(0.80,0.42,0.10)),
           ((2.8,-0.45,-0.75),0.52,(0.68,0.16,0.08)),((-0.15,0.65,1.45),0.4,(0.85,0.50,0.28))]
    for i,(loc,r,c) in enumerate(specs):
        b = sphere(f'blob{i}',loc,r,gel(f'gel{i}',c))
        # glossy highlight dot cap: small white-ish sphere embedded top-left
        blobs.append((b,loc,r,i))
    area((-4,-4,5.5),700,5,(1,0.92,0.95)); area((5,-3,3.5),420,4,(0.65,0.9,1))
    point((-3.5,-2,1.5),90,(1,0.35,0.6)); point((4,-2,0.8),90,(0.1,0.85,0.9)); point((0,-3,3.5),70,(1,1,1))
    strip((0,-4,6),(5,0.6,1),(1,1,1),5,rot=(math.radians(35),0,0))
    add_cam((0,-9.4,1.1),(0,0,0.15),lens=52,fstop=4.5)
    def anim(t):
        for b,loc,r,i in blobs:
            ph = t+i*1.05
            b.location.z = loc[2]+0.20*math.sin(ph)
            sq = 0.07*math.sin(2*ph)  # squash-stretch, volume-ish preserve
            b.scale = (1+sq,1+sq,1-1.6*sq)
    ANIM.append(anim)

# ============ 7 CHROME TORUS KNOT ============
elif scene_name == 'chrome':
    backdrop((0.10,0.06,0.03),(0.22,0.13,0.06),(0.08,0.05,0.04), floor_color=(0.06,0.04,0.02), floor_rough=0.05, fz=-1.9)
    # torus knot as bevelled curve
    cu = bpy.data.curves.new('knot','CURVE'); cu.dimensions='3D'
    cu.bevel_depth = 0.42; cu.bevel_resolution = 10; cu.resolution_u = 4
    sp = cu.splines.new('POLY'); N=220; sp.points.add(N-1)
    for i in range(N):
        a = i/N*2*math.pi; p,q = 2,3
        r = 1.55+0.62*math.cos(q*a)
        sp.points[i].co = (r*math.cos(p*a)*0.78, r*math.sin(p*a)*0.78, 0.62*math.sin(q*a), 1)
    sp.use_cyclic_u = True
    knot = bpy.data.objects.new('knot', cu); sc.collection.objects.link(knot)
    knot.location = (0,0,0.25); knot.rotation_euler = (math.radians(18),0,0)
    knot.data.materials.append(mat('chrome',(0.92,0.94,1.0),rough=0.06,metal=1.0))
    # small chrome spheres orbit ring
    orbs=[]
    for i in range(6):
        o = sphere(f'orb{i}',(0,0,0),0.16+0.03*(i%3),mat(f'ch{i}',(0.95,0.96,1.0),rough=0.05,metal=1.0))
        orbs.append(o)
    strip((-5.5,-2.5,3),(3.4,0.55,1),(0.15,0.85,1.0),9,rot=(0,math.radians(58),math.radians(25)))
    strip((5.5,-2.5,2.5),(3.4,0.55,1),(1.0,0.25,0.7),8,rot=(0,math.radians(-58),math.radians(-25)))
    strip((0,-3.5,6),(5,0.5,1),(1,1,1),9,rot=(math.radians(38),0,0))
    strip((0,3,4.5),(5,0.7,1),(0.45,0.2,1.0),7,rot=(math.radians(-40),0,0))
    strip((0,-6.5,1.4),(7.5,2.8,1),(0.6,0.72,0.95),2.4,rot=(math.radians(90),0,0))
    strip((-4.5,-5,0.4),(0.7,2.6,1),(0.1,0.85,1.0),5.5,rot=(math.radians(90),0,math.radians(18)))
    strip((4.5,-5,0.4),(0.7,2.6,1),(1.0,0.3,0.75),5,rot=(math.radians(90),0,math.radians(-18)))
    area((-4,-4,5),650,5,(0.85,0.95,1)); area((5,-3,3),450,4,(1,0.85,0.95))
    point((0,-3,3),50,(1,1,1))
    add_cam((0,-9.6,1.3),(0,0,0.2),lens=52,fstop=4.5)
    def anim(t):
        knot.rotation_euler = (math.radians(18)+0.35*math.sin(t), 0.3*math.sin(t+1.0), t)  # full turn = seamless
        knot.location.z = 0.25+0.14*math.sin(2*t)
        for i,o in enumerate(orbs):
            a = -t + i*math.pi/3
            o.location = (2.85*math.cos(a), 0.7*math.sin(a), 0.25+1.05*math.sin(a+0.5))
    ANIM.append(anim)

# ============ 8 SOAP BUBBLE ============
elif scene_name == 'bubble':
    backdrop((0.55,0.78,0.82),(0.80,0.93,0.94),(0.62,0.85,0.88), floor_color=(0.48,0.70,0.74), floor_rough=0.08)
    def bubble_mat(name, hue_shift=0.0):
        m = bpy.data.materials.new(name); m.use_nodes=True
        nt = m.node_tree; nt.nodes.clear()
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        fres = nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value = 1.12
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        stops = [(0.0,(0.1,0.8,1.0)),(0.25,(0.4,0.3,1.0)),(0.5,(1.0,0.3,0.85)),(0.75,(1.0,0.75,0.25)),(1.0,(0.2,1.0,0.7))]
        ramp.color_ramp.elements[0].position=stops[0][0]; ramp.color_ramp.elements[0].color=(*stops[0][1],1)
        ramp.color_ramp.elements[1].position=stops[-1][0]; ramp.color_ramp.elements[1].color=(*stops[-1][1],1)
        for pos,c in stops[1:-1]:
            el=ramp.color_ramp.elements.new(pos); el.color=(*c,1)
        glossy = nt.nodes.new('ShaderNodeBsdfGlossy'); glossy.inputs['Roughness'].default_value=0.03
        transp = nt.nodes.new('ShaderNodeBsdfTransparent')
        mix = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(fres.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], glossy.inputs['Color'])
        # fresnel drives mix: centre transparent, rim glossy rainbow
        mathn = nt.nodes.new('ShaderNodeMath'); mathn.operation='MULTIPLY_ADD'
        mathn.inputs[1].default_value=0.85; mathn.inputs[2].default_value=0.10
        nt.links.new(fres.outputs[0], mathn.inputs[0])
        nt.links.new(mathn.outputs[0], mix.inputs[0])
        nt.links.new(transp.outputs[0], mix.inputs[1])
        nt.links.new(glossy.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], o.inputs[0])
        return m
    big = sphere('big',(0,0,0.25),1.55,bubble_mat('bub'))
    big.data.materials[0].blend_method = 'BLEND' if hasattr(big.data.materials[0],'blend_method') else None
    smalls=[]
    for i,(loc,r) in enumerate([((-2.5,-0.3,1.15),0.52),((2.45,-0.2,1.3),0.6),((-2.65,-0.6,-0.75),0.42),
                                ((2.65,-0.5,-0.65),0.46),((-1.55,0.5,-1.0),0.3),((1.6,0.55,-1.05),0.34)]):
        smalls.append((sphere(f'sb{i}',loc,r,bubble_mat(f'bub{i}')),loc,i))
    # sparkle points inside big bubble
    for i in range(26):
        a=random.uniform(0,2*math.pi); rr=random.uniform(0.2,1.25); zz=random.uniform(-1.1,1.1)
        sphere(f'sp{i}',(rr*math.cos(a),rr*math.sin(a)*0.5,0.25+zz),0.022,
               emit_mat(f'spe{i}',(0.7,0.9,1.0),2.5))
    area((-4,-4,5),900,5,(1,0.95,1)); area((5,-3,3),550,4,(0.6,0.9,1))
    point((-3.5,-2,1.5),110,(1,0.4,0.9)); point((4,-2,0.8),110,(0.1,0.85,1)); point((0,-3,3.5),80,(1,1,1))
    strip((-5,-2.5,3.5),(3,0.5,1),(0.3,0.9,1),7,rot=(0,math.radians(55),math.radians(25)))
    strip((5,-2.5,3),(3,0.5,1),(1,0.4,0.85),7,rot=(0,math.radians(-55),math.radians(-25)))
    add_cam((0,-9.4,1.1),(0,0,0.2),lens=52,fstop=4.5)
    def anim(t):
        w = 0.02*math.sin(2*t)
        big.scale = (1+w,1+w,1-1.4*w)
        big.location.z = 0.25+0.15*math.sin(t)
        for o,loc,i in smalls:
            o.location.z = loc[2]+0.22*math.sin(t+i*1.15)
            o.location.x = loc[0]+0.10*math.sin(t*1.0+i*2.0)
    ANIM.append(anim)

# ============ 9 METALLIC WAVE ============
elif scene_name == 'metalwave':
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=150,y_subdivisions=85,size=2,location=(0,0,0))
    cloth = bpy.context.object; cloth.scale=(6.6,4.8,1)
    bpy.ops.object.transform_apply(scale=True)
    base = [(v.co.x, v.co.y) for v in cloth.data.vertices]
    bpy.ops.object.shade_smooth()
    sub = cloth.modifiers.new('sub','SUBSURF'); sub.levels=1; sub.render_levels=1
    # liquid chrome with deep blue-teal tint via fresnel
    m = bpy.data.materials.new('metalwave'); m.use_nodes=True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Metallic'].default_value = 0.86
    bsdf.inputs['Roughness'].default_value = 0.16
    fres = nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value = 1.6
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=0.0; ramp.color_ramp.elements[0].color=(0.015,0.22,0.55,1)
    ramp.color_ramp.elements[1].position=1.0; ramp.color_ramp.elements[1].color=(0.55,0.85,0.98,1)
    el=ramp.color_ramp.elements.new(0.5); el.color=(0.02,0.42,0.62,1)
    nt.links.new(fres.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bsdf.inputs['Base Color'])
    cloth.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=40,location=(0,3.5,-2.6))
    bpy.context.object.data.materials.append(gradient_bg('bd',(0.0,0.03,0.12),(0.0,0.10,0.24),(0.01,0.02,0.14)))
    strip((-5.5,-2,4),(3.6,0.55,1),(0.2,0.9,1.0),10,rot=(0,math.radians(55),math.radians(25)))
    strip((5.5,-2,3.5),(3.6,0.55,1),(0.35,0.5,1.0),9,rot=(0,math.radians(-55),math.radians(-25)))
    strip((0,-3,6.5),(6,0.5,1),(1,1,1),10,rot=(math.radians(40),0,0))
    area((-5,-4,5),1400,6,(0.85,0.95,1)); area((5.5,-3,3.5),900,5,(0.6,0.85,1))
    strip((0,-6.5,2.2),(8,3,1),(0.5,0.78,0.95),3.0,rot=(math.radians(90),0,0))
    strip((0,1.5,6.5),(8,3.5,1),(0.55,0.85,1.0),2.6,rot=(math.radians(50),0,0))
    point((0,-4,2.5),70,(0.7,0.95,1))
    add_cam((0,-8.6,3.4),(0,0.35,0.0),lens=55,fstop=5.6)
    me = cloth.data
    def anim(t):
        for v,(x,y) in zip(me.vertices, base):
            v.co.z = (0.42*math.sin(x*1.05 + y*0.5 - t)
                      + 0.26*math.sin(x*2.1 - y*1.2 + 1.4 - 2*t)
                      + 0.12*math.sin(x*4.2 + y*2.6 - 3*t)
                      + 0.22*math.sin(y*1.5 - x*0.35 + 0.5 - t))
        me.update()
    ANIM.append(anim)

# ============ 10 PRISM ============
elif scene_name == 'prism':
    backdrop((0.01,0.01,0.07),(0.03,0.02,0.13),(0.0,0.05,0.12), floor_color=(0.006,0.006,0.03), floor_rough=0.06, fz=-1.7)
    # triangular prism: cylinder 3 verts, axis along Y
    bpy.ops.mesh.primitive_cylinder_add(vertices=3,radius=1.35,depth=1.6,location=(-0.75,0,0.35),
                                        rotation=(math.radians(90),0,math.radians(0)))
    prism = bpy.context.object
    prism.data.materials.append(glass_mat('prismglass',(0.88,0.95,1.0),0.01))
    # glowing edges so the glass form reads
    bpy.ops.mesh.primitive_cylinder_add(vertices=3,radius=1.36,depth=1.61,location=(-0.75,0,0.35),
                                        rotation=(math.radians(90),0,math.radians(0)))
    edges = bpy.context.object
    wf = edges.modifiers.new('wf','WIREFRAME'); wf.thickness = 0.016
    edges.data.materials.append(emit_mat('edge',(0.55,0.85,1.0),1.8))
    # white beam in from left, ending at prism left face
    beam_m = emit_mat('beam',(1,1,1),5.0)
    beam = box('beam',(-2.05,0,0.72),(0.72,0.028,0.028),beam_m,rot=(0,math.radians(-6),0))
    glow = box('beamglow',(-2.05,0,0.72),(0.72,0.045,0.045),emit_mat('bg2',(0.9,0.95,1.0),0.7),rot=(0,math.radians(-6),0))
    # rainbow fan out right-down, kept inside frame
    rainbow = [(1,0.08,0.05),(1,0.45,0.02),(1,0.85,0.05),(0.1,0.9,0.25),(0.05,0.55,1),(0.25,0.15,0.95),(0.65,0.1,0.9)]
    fan=[]
    for i,c in enumerate(rainbow):
        ang = math.radians(-6 - i*3.6)
        cx = 0.05 + 1.35*math.cos(ang); cz = 0.28 + 1.35*math.sin(ang)
        b = box(f'ray{i}',(cx,0,cz),(1.35,0.035,0.055),emit_mat(f'raym{i}',c,3.4),rot=(0,-ang,0))
        fan.append((b,ang,i))
        g = box(f'rayg{i}',(cx,0,cz),(1.35,0.07,0.11),emit_mat(f'raygm{i}',c,0.5),rot=(0,-ang,0))
        fan.append((g,ang,i))
    # sparkle dust
    for i in range(30):
        sphere(f'dust{i}',(random.uniform(-3.4,3.6),random.uniform(-0.8,0.8),random.uniform(-1.3,1.9)),
               random.uniform(0.012,0.03),emit_mat(f'dm{i}',(0.85,0.92,1.0),2.0))
    area((-4,-4,5),700,5,(1,0.97,0.95)); area((5,-3,3),400,4,(0.7,0.85,1))
    point((-3.2,-1.5,1.2),90,(1,1,1)); point((2.5,-2,0),70,(0.6,0.7,1))
    strip((0,-3.5,6),(5,0.5,1),(1,1,1),7,rot=(math.radians(38),0,0))
    add_cam((0,-9.8,1.0),(0.1,0,0.1),lens=52,fstop=5.0)
    def anim(t):
        sway = 0.05*math.sin(t)
        prism.rotation_euler = (math.radians(90), sway, 0.04*math.sin(t+0.7))
        prism.location.z = 0.35+0.08*math.sin(t)
        edges.rotation_euler = prism.rotation_euler
        edges.location.z = prism.location.z
        for b,ang,i in fan:
            a = ang + 0.035*math.sin(t+i*0.35)
            b.location = (0.05+1.35*math.cos(a), 0, 0.28+0.08*math.sin(t)+1.35*math.sin(a))
            b.rotation_euler = (0,-a,0)
    ANIM.append(anim)

else:
    print('UNKNOWN SCENE', scene_name); sys.exit(1)

# ---- render ----
t0 = time.time()
if MODE == 'still':
    sc.frame_set(FRAMES//2)
    sc.render.filepath = outprefix + '.png'
    bpy.ops.render.render(write_still=True)
else:
    a,b = MODE.split('-'); a,b = int(a),int(b)
    os.makedirs(os.path.dirname(outprefix), exist_ok=True)
    for fr in range(a,b+1):
        sc.frame_set(fr)
        sc.render.filepath = f'{outprefix}{fr:04d}.png'
        bpy.ops.render.render(write_still=True)
        print(f'FRAME {fr} elapsed {time.time()-t0:.1f}s', flush=True)
print(f'DONE {scene_name} {MODE} total {time.time()-t0:.1f}s')
