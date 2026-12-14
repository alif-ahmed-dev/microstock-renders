import bpy, math, random, sys, os, time
from mathutils import Vector
# Gate3: Gemini audit fixes. Gel Blobs + Prism dropped.
# Usage: blender -b --python make_gate3.py -- <chip|chrome|silk> <outprefix> [samples] [resx]
argv = sys.argv[sys.argv.index('--')+1:]
scene_name, outprefix = argv[0], argv[1]
SAMPLES = int(argv[2]) if len(argv)>2 else 32
RESX = int(argv[3]) if len(argv)>3 else 1920
random.seed(23)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=SAMPLES; sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=0.05; sc.cycles.use_denoising=False  # local build: no OIDN
sc.cycles.device='CPU'; sc.cycles.max_bounces=6
sc.cycles.diffuse_bounces=3; sc.cycles.glossy_bounces=5
sc.cycles.transmission_bounces=4; sc.cycles.sample_clamp_indirect=4.0
sc.cycles.use_light_tree=True
sc.render.resolution_x=RESX; sc.render.resolution_y=int(RESX*9/16)
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=0.0
world=bpy.data.worlds.new('W'); sc.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(0.01,0.01,0.012,1)
world.node_tree.nodes['Background'].inputs[1].default_value=0.35

def mat(name,color,rough=0.4,metal=0.0,**kw):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1)
    b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    for k,v in kw.items():
        if k in b.inputs: b.inputs[k].default_value=v
    return m
def rough_variation(m,scale=18,lo=0.18,hi=0.42):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    tex=nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=scale; tex.inputs['Detail'].default_value=3
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(lo,lo,lo,1); ramp.color_ramp.elements[1].color=(hi,hi,hi,1)
    nt.links.new(tex.outputs['Fac'],ramp.inputs[0]); nt.links.new(ramp.outputs[0],b.inputs['Roughness'])
    bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.06; bump.inputs['Distance'].default_value=0.015
    nt.links.new(tex.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs[0],b.inputs['Normal'])
    return m
def emit_mat(name,color,strength=3.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); e=nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value=(*color,1); e.inputs['Strength'].default_value=strength
    nt.links.new(e.outputs[0],o.inputs[0]); return m
def gradient_bg(name,c1,c2,c3,emit=0.4):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree
    b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=0.92
    tc=nt.nodes.new('ShaderNodeTexCoord'); sep=nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=0.0; ramp.color_ramp.elements[0].color=(*c1,1)
    ramp.color_ramp.elements[1].position=1.0; ramp.color_ramp.elements[1].color=(*c3,1)
    el=ramp.color_ramp.elements.new(0.5); el.color=(*c2,1)
    nt.links.new(tc.outputs['Generated'],sep.inputs[0]); nt.links.new(sep.outputs['X'],ramp.inputs[0])
    nt.links.new(ramp.outputs[0],b.inputs['Base Color'])
    if 'Emission Color' in b.inputs:
        nt.links.new(ramp.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    return m
def backdrop(c1,c2,c3,floor_color,floor_rough=0.12,y=5.0,fz=-1.9):
    bpy.ops.mesh.primitive_plane_add(size=40,location=(0,y,3),rotation=(math.radians(90),0,0))
    bpy.context.object.data.materials.append(gradient_bg('bg',c1,c2,c3))
    bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,fz))
    fl=bpy.context.object; fl.data.materials.append(mat('floor',floor_color,rough=floor_rough,metal=0.12))
def add_cam(loc,look=(0,0,0),lens=55,fstop=None):
    cd=bpy.data.cameras.new('Cam'); cd.lens=lens
    cam=bpy.data.objects.new('Cam',cd); sc.collection.objects.link(cam); cam.location=loc
    d=Vector(look)-Vector(loc); cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    if fstop:
        cd.dof.use_dof=True; cd.dof.aperture_fstop=fstop; cd.dof.focus_distance=d.length
    sc.camera=cam; return cam
def area(loc,energy,size,color=(1,1,1),look=(0,0,0)):
    ld=bpy.data.lights.new('A','AREA'); ld.energy=energy; ld.shape='RECTANGLE'
    ld.size=size; ld.size_y=size*0.6; ld.color=color
    o=bpy.data.objects.new('A',ld); sc.collection.objects.link(o); o.location=loc
    d=Vector(look)-Vector(loc); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); return o
def point(loc,energy,color):
    ld=bpy.data.lights.new('P','POINT'); ld.energy=energy; ld.color=color; ld.shadow_soft_size=0.4
    o=bpy.data.objects.new('P',ld); sc.collection.objects.link(o); o.location=loc; return o
def strip(loc,scale,color,strength=5.0,rot=(0,0,0)):
    bpy.ops.mesh.primitive_plane_add(size=1,location=loc,rotation=rot)
    o=bpy.context.object; o.scale=scale
    o.data.materials.append(emit_mat('strip',color,strength)); o.visible_camera=False; return o
def box(name,loc,scale,material,bevel=0.0,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.scale=scale
    if bevel:
        mod=o.modifiers.new('bev','BEVEL'); mod.width=bevel; mod.segments=3
        bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o
def sphere(name,loc,r,material,scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=loc,segments=48,ring_count=32)
    o=bpy.context.object; o.name=name; o.scale=scale; bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o

# ================= CHIP: dark silicon die, gold traces =================
if scene_name=='chip':
    # deep charcoal-green PCB (not pure black, not neon)
    pcb=rough_variation(mat('pcb',(0.006,0.022,0.016),rough=0.34,metal=0.2),scale=28,lo=0.26,hi=0.45)
    box('board',(0,0,-0.16),(6.4,4.0,0.16),pcb,bevel=0.04)
    gold=mat('gold',(0.83,0.53,0.13),rough=0.24,metal=1.0)
    gold_dim=mat('golddim',(0.62,0.38,0.10),rough=0.32,metal=1.0)
    silver=mat('silver',(0.72,0.75,0.79),rough=0.2,metal=1.0)
    dark=rough_variation(mat('chipbody',(0.014,0.016,0.022),rough=0.3,metal=0.35),scale=40,lo=0.24,hi=0.4)
    # gold traces: orthogonal routed, thicker, no glow
    for i in range(52):
        y=-2.95+i*0.115; x0=random.uniform(-5.4,1.2); ln=random.uniform(1.4,4.6)
        mm=gold if i%4 else gold_dim
        box(f'tr{i}',(x0+ln/2,y,0.014),(ln/2,0.02,0.013),mm)
        if i%3==0:
            box(f'tv{i}',(x0+ln,y+0.34,0.014),(0.02,0.34,0.013),mm)
            sphere(f'via{i}',(x0+ln,y+0.68,0.02),0.05,gold,scale=(1,1,0.35))
    # fine gold fan-out around chip
    for side in range(4):
        for i in range(16):
            tt=-1.3+i*(2.6/15)
            if side==0: box(f'fan{side}_{i}',(0.1+tt,-1.95,0.014),(0.016,0.42,0.012),gold_dim)
            elif side==1: box(f'fan{side}_{i}',(0.1+tt,2.45,0.014),(0.016,0.42,0.012),gold_dim)
            elif side==2: box(f'fan{side}_{i}',(-2.15,0.25+tt,0.014),(0.42,0.016,0.012),gold_dim)
            else: box(f'fan{side}_{i}',(2.35,0.25+tt,0.014),(0.42,0.016,0.012),gold_dim)
    box('chip',(0.1,0.25,0.34),(1.6,1.6,0.34),dark,bevel=0.07)
    # dark silicon die: near-black blue-grey, metallic sheen, roughness variation (no blue glow core)
    die=rough_variation(mat('die',(0.020,0.030,0.045),rough=0.16,metal=0.85),scale=60,lo=0.10,hi=0.24)
    box('die',(0.1,0.25,0.73),(1.08,1.08,0.08),die,bevel=0.04)
    # engraved gold die grid + central gold square (restrained, no emission)
    for i in range(9):
        off=-0.8+i*0.2
        box(f'dl{i}',(0.1+off,0.25,0.815),(0.011,0.96,0.006),gold_dim)
        box(f'dh{i}',(0.1,0.25+off,0.815),(0.96,0.011,0.006),gold_dim)
    box('diecore',(0.1,0.25,0.83),(0.34,0.34,0.025),gold,bevel=0.015)
    box('diecore2',(0.1,0.25,0.86),(0.18,0.18,0.02),die,bevel=0.01)
    # gold bond pads ring on die edge
    for side in range(4):
        for i in range(12):
            tt=-0.88+i*(1.76/11)
            if side==0: loc=(0.1+tt,0.25-0.98,0.82)
            elif side==1: loc=(0.1+tt,0.25+0.98,0.82)
            elif side==2: loc=(0.1-0.98,0.25+tt,0.82)
            else: loc=(0.1+0.98,0.25+tt,0.82)
            box(f'pad{side}_{i}',loc,(0.035,0.035,0.008),gold)
    for side in range(4):
        for i in range(18):
            tt=-1.4+i*(2.8/17)
            if side==0: loc=(0.1+tt,0.25-1.85,0.1); s_=(0.045,0.26,0.05)
            elif side==1: loc=(0.1+tt,0.25+1.85,0.1); s_=(0.045,0.26,0.05)
            elif side==2: loc=(0.1-1.85,0.25+tt,0.1); s_=(0.26,0.045,0.05)
            else: loc=(0.1+1.85,0.25+tt,0.1); s_=(0.26,0.045,0.05)
            box(f'pin{side}_{i}',loc,s_,gold if i%2 else silver,bevel=0.015)
    cap_m=mat('cap',(0.016,0.020,0.030),rough=0.28,metal=0.6)
    for i,(x,y,r,h) in enumerate([(-3.9,2.0,0.3,0.85),(-3.0,2.3,0.24,0.65),(3.9,1.9,0.32,0.95),(4.7,1.1,0.22,0.6),(-4.5,-1.7,0.26,0.7),(4.2,-2.1,0.28,0.8)]):
        bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,location=(x,y,h/2),vertices=40)
        o=bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(cap_m)
        bpy.ops.mesh.primitive_cylinder_add(radius=r*0.92,depth=0.04,location=(x,y,h+0.02),vertices=40)
        bpy.context.object.data.materials.append(gold_dim)
    for i,(x,y,sx,sy) in enumerate([(-3.6,-0.4,0.8,0.5),(3.7,-0.5,0.9,0.55),(-3.1,0.9,0.55,0.55),(3.4,0.85,0.6,0.4)]):
        box(f'small{i}',(x,y,0.16),(sx,sy,0.16),dark,bevel=0.04)
        box(f'smalltop{i}',(x,y,0.34),(sx*0.7,sy*0.7,0.025),gold_dim,bevel=0.02)
    # warm key, restrained cool rim — motivated studio light, no neon points
    area((-4.5,-4,6.5),1250,6,(1,0.93,0.84),look=(0.1,0.25,0.3))
    area((5.5,-2,4),420,4,(0.78,0.87,1.0),look=(0.1,0.25,0.3))
    strip((0,-3.5,6.5),(5,0.5,1),(1,0.95,0.88),4.5,rot=(math.radians(38),0,0))
    add_cam((3.5,-7.3,5.3),(0,0.2,0.25),lens=58,fstop=3.5)

# ================= CHROME KNOT: smaller, right-third, negative space, no balls =================
elif scene_name=='chrome':
    # warm bronze-brown backdrop, left side clean negative space for editor text
    backdrop((0.055,0.038,0.026),(0.14,0.095,0.055),(0.07,0.05,0.035),
             floor_color=(0.085,0.06,0.04),floor_rough=0.16,fz=-1.45)
    cu=bpy.data.curves.new('knot','CURVE'); cu.dimensions='3D'
    cu.bevel_depth=0.40; cu.bevel_resolution=10; cu.resolution_u=4
    sp=cu.splines.new('POLY'); N=220; sp.points.add(N-1)
    for i in range(N):
        a=i/N*2*math.pi; p,q=2,3
        r=1.55+0.62*math.cos(q*a)
        sp.points[i].co=(r*math.cos(p*a)*0.78,r*math.sin(p*a)*0.78,0.62*math.sin(q*a),1)
    sp.use_cyclic_u=True
    knot=bpy.data.objects.new('knot',cu); sc.collection.objects.link(knot)
    # smaller + right-third; hero still pose t=0.9
    knot.scale=(0.70,0.70,0.70)
    knot.location=(1.55,0,0.30)
    knot.rotation_euler=(math.radians(18)+0.35*math.sin(0.9),0.3*math.sin(1.9),0.9)
    knot.data.materials.append(mat('chrome',(0.93,0.94,0.96),rough=0.07,metal=1.0))
    # NO small orbiting balls (Gemini audit)
    # restrained warm/neutral reflection strips — no cyan/pink neon
    strip((-4.5,-2.5,3.2),(3.2,0.5,1),(1.0,0.88,0.72),6,rot=(0,math.radians(58),math.radians(25)))
    strip((6.0,-2.5,2.6),(3.2,0.5,1),(0.92,0.95,1.0),5,rot=(0,math.radians(-58),math.radians(-25)))
    strip((1.6,-3.5,6.2),(4.6,0.5,1),(1,0.97,0.92),7,rot=(math.radians(38),0,0))
    strip((1.6,3.2,4.5),(4.6,0.65,1),(0.85,0.68,0.45),4,rot=(math.radians(-40),0,0))
    strip((0,-6.8,1.4),(8,2.8,1),(0.85,0.78,0.68),2.6,rot=(math.radians(90),0,0))
    area((-3,-4,5),520,5,(1,0.92,0.84),look=(1.62,0,0.28))
    area((6,-3,3),380,4,(0.92,0.95,1.0),look=(1.62,0,0.28))
    point((1.6,-3,3),45,(1,0.96,0.9))
    # look slightly left of knot so left 2/3 stays clean negative space
    add_cam((0,-9.8,1.35),(0.15,0,0.2),lens=54,fstop=4.5)

# ================= SILK: emerald/champagne, woven sheen, broader curves =================
elif scene_name=='silk':
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=170,y_subdivisions=95,size=2,location=(0,0,0))
    cloth=bpy.context.object; cloth.scale=(7.2,5.6,1)
    bpy.ops.object.transform_apply(scale=True)
    base=[(v.co.x,v.co.y) for v in cloth.data.vertices]
    bpy.ops.object.shade_smooth()
    sub=cloth.modifiers.new('sub','SUBSURF'); sub.levels=1; sub.render_levels=1
    m=bpy.data.materials.new('silk'); m.use_nodes=True
    nt=m.node_tree; bsdf=nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value=0.38
    for k,v in [('Sheen Weight',1.0),('Sheen Roughness',0.28),('Specular IOR Level',0.65)]:
        if k in bsdf.inputs: bsdf.inputs[k].default_value=v
    if 'Sheen Color' in bsdf.inputs: bsdf.inputs['Sheen Color'].default_value=(1.0,0.82,0.55,1)  # champagne sheen
    fres=nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value=1.35
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    # deep emerald shadow -> emerald -> champagne highlight (60/30/10, no neon)
    ramp.color_ramp.elements[0].position=0.0; ramp.color_ramp.elements[0].color=(0.004,0.070,0.045,1)
    ramp.color_ramp.elements[1].position=1.0; ramp.color_ramp.elements[1].color=(0.92,0.76,0.50,1)
    el=ramp.color_ramp.elements.new(0.42); el.color=(0.008,0.19,0.125,1)
    el2=ramp.color_ramp.elements.new(0.68); el2.color=(0.05,0.36,0.24,1)
    el3=ramp.color_ramp.elements.new(0.86); el3.color=(0.62,0.55,0.30,1)
    nt.links.new(fres.outputs[0],ramp.inputs[0]); nt.links.new(ramp.outputs[0],bsdf.inputs['Base Color'])
    # woven texture: fine wave stripes both directions via noise+wave bump, subtle
    tc=nt.nodes.new('ShaderNodeTexCoord')
    wave=nt.nodes.new('ShaderNodeTexWave'); wave.wave_type='BANDS'; wave.bands_direction='X'
    wave.inputs['Scale'].default_value=140; wave.inputs['Distortion'].default_value=1.2; wave.inputs['Detail'].default_value=2
    nt.links.new(tc.outputs['Generated'],wave.inputs['Vector'])
    noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=220; noise.inputs['Detail'].default_value=2
    mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='FLOAT'; mix.inputs[0].default_value=0.45
    nt.links.new(wave.outputs['Fac'],mix.inputs[2]); nt.links.new(noise.outputs['Fac'],mix.inputs[3])
    bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.14; bump.inputs['Distance'].default_value=0.012
    nt.links.new(mix.outputs[0],bump.inputs['Height']); nt.links.new(bump.outputs[0],bsdf.inputs['Normal'])
    # roughness variation so sheen breaks up (not plastic)
    rramp=nt.nodes.new('ShaderNodeValToRGB')
    rramp.color_ramp.elements[0].color=(0.30,0.30,0.30,1); rramp.color_ramp.elements[1].color=(0.48,0.48,0.48,1)
    nt.links.new(noise.outputs['Fac'],rramp.inputs[0]); nt.links.new(rramp.outputs[0],bsdf.inputs['Roughness'])
    cloth.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=44,location=(0,4.2,2.0),rotation=(math.radians(90),0,0))
    bpy.context.object.data.materials.append(gradient_bg('bd',(0.004,0.045,0.032),(0.008,0.10,0.07),(0.003,0.035,0.028),emit=0.18))
    area((-5,-4,5.5),950,7,(1,0.88,0.72))
    area((5.5,-3,3.5),340,5,(0.85,0.92,0.86))
    point((0,-4,2.6),60,(1,0.85,0.65))
    strip((0,-3.5,6.5),(6,0.55,1),(1,0.88,0.66),6.0,rot=(math.radians(38),0,0))
    add_cam((0,-8.2,2.7),(0,0.4,0.0),lens=55,fstop=5.6)
    # broader curves: lower frequencies, larger smooth folds, hero phase t=1.1
    t=1.1; me=cloth.data
    for v,(x,y) in zip(me.vertices,base):
        v.co.z=(0.72*math.sin(x*0.72+y*0.34-t)
                +0.42*math.sin(x*1.35-y*0.62+1.7-1.6*t)
                +0.20*math.sin(y*1.05-x*0.28+0.6-t)
                +0.07*math.sin(x*3.1+y*1.8-2.4*t))
    me.update()
else:
    print('UNKNOWN',scene_name); sys.exit(1)

t0=time.time()
os.makedirs(os.path.dirname(outprefix) or '.',exist_ok=True)
sc.render.filepath=outprefix+'.png'
bpy.ops.render.render(write_still=True)
print(f'DONE {scene_name} {time.time()-t0:.1f}s -> {outprefix}.png')
