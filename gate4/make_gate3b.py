import bpy, math, random, sys, os, time
from mathutils import Vector
# Gate3b: Gemini fixes round 2 — Chrome + Silk only
# Chrome: seamless curved cyclorama (NO horizon line), smaller knot right-third,
#         clean left negative space, brushed roughness variation + anisotropy
# Silk:   hanging soft drapes (vertical S-folds, NOT terrain waves),
#         sheen + woven micro-bump, calmer framing/lighting
# Usage: blender -b --python make_gate3b.py -- <chrome|silk> <outprefix> [samples] [resx]
argv = sys.argv[sys.argv.index('--')+1:]
scene_name, outprefix = argv[0], argv[1]
SAMPLES = int(argv[2]) if len(argv)>2 else 48
RESX = int(argv[3]) if len(argv)>3 else 1920
random.seed(23)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=SAMPLES; sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=0.03; sc.cycles.use_denoising=False  # local build: no OIDN
sc.cycles.device='CPU'; sc.cycles.max_bounces=6
sc.cycles.diffuse_bounces=3; sc.cycles.glossy_bounces=5
sc.cycles.transmission_bounces=4; sc.cycles.sample_clamp_indirect=4.0
sc.cycles.use_light_tree=True
sc.render.resolution_x=RESX; sc.render.resolution_y=int(RESX*9/16)
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
world=bpy.data.worlds.new('W'); sc.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(0.012,0.011,0.010,1)
world.node_tree.nodes['Background'].inputs[1].default_value=0.3

def mat(name,color,rough=0.4,metal=0.0,**kw):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1)
    b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    for k,v in kw.items():
        if k in b.inputs: b.inputs[k].default_value=v
    return m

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

def emit_mat(name,color,strength=3.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); e=nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value=(*color,1); e.inputs['Strength'].default_value=strength
    nt.links.new(e.outputs[0],o.inputs[0]); return m

def strip(loc,scale,color,strength=5.0,rot=(0,0,0)):
    bpy.ops.mesh.primitive_plane_add(size=1,location=loc,rotation=rot)
    o=bpy.context.object; o.scale=scale
    o.data.materials.append(emit_mat('strip',color,strength)); o.visible_camera=False; return o

# ================= CHROME =================
if scene_name=='chrome':
    # --- Seamless cyclorama: ONE curved mesh, floor sweeps into wall, no horizon ---
    # Profile in Y-Z: flat floor -> quarter-circle cove -> vertical wall
    prof=[]
    for i in range(9):   # floor, y -9 .. 1.2
        prof.append((-9.0+i*1.275, -1.55))
    R=2.6; cy,cz=1.2, -1.55+R  # cove centre
    for i in range(1,17):  # quarter circle
        a=-math.pi/2 + (i/16)*(math.pi/2)
        prof.append((cy+R*math.cos(a)*0+ (R*math.sin(a+math.pi/2)), cz+R*math.sin(a)))
    # fix cove param: y from 1.2 to 3.8, z from -1.55 to 1.05
    prof=prof[:9]
    for i in range(1,17):
        a=(i/16)*(math.pi/2)
        prof.append((1.2+R*math.sin(a), -1.55+R*(1-math.cos(a))))
    for i in range(1,7):   # wall up
        prof.append((3.8, 1.05+i*1.1))
    xs=[-11+i*1.375 for i in range(17)]
    verts=[(x,y,z) for (y,z) in prof for x in xs]
    faces=[]
    W=len(xs)
    for j in range(len(prof)-1):
        for i in range(W-1):
            a=j*W+i; faces.append((a,a+1,a+1+W,a+W))
    me=bpy.data.meshes.new('cyc'); me.from_pydata(verts,[],faces); me.update()
    cyc=bpy.data.objects.new('cyc',me); sc.collection.objects.link(cyc)
    bpy.context.view_layer.objects.active=cyc; cyc.select_set(True)
    bpy.ops.object.shade_smooth()
    # travertine-ish material: warm sand, gentle left->right value falloff, fine noise
    m=bpy.data.materials.new('cycmat'); m.use_nodes=True; nt=m.node_tree
    b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=0.88
    tc=nt.nodes.new('ShaderNodeTexCoord'); sep=nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=0.0; ramp.color_ramp.elements[0].color=(0.115,0.082,0.055,1)
    ramp.color_ramp.elements[1].position=1.0; ramp.color_ramp.elements[1].color=(0.30,0.225,0.155,1)
    el=ramp.color_ramp.elements.new(0.55); el.color=(0.20,0.148,0.10,1)
    nt.links.new(tc.outputs['Object'],sep.inputs[0])
    # map object X (-11..11) via ramp factor needs 0..1: use Map Range
    mr=nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value=-11; mr.inputs['From Max'].default_value=11
    nt.links.new(sep.outputs['X'],mr.inputs['Value']); nt.links.new(mr.outputs['Result'],ramp.inputs[0])
    nt.links.new(ramp.outputs[0],b.inputs['Base Color'])
    noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=6; noise.inputs['Detail'].default_value=3
    bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.05; bump.inputs['Distance'].default_value=0.02
    nt.links.new(noise.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs[0],b.inputs['Normal'])
    cyc.data.materials.append(m)

    # --- Torus knot: smaller, right-third, rounder (not squashed) ---
    cu=bpy.data.curves.new('knot','CURVE'); cu.dimensions='3D'
    cu.bevel_depth=0.36; cu.bevel_resolution=10; cu.resolution_u=4
    sp=cu.splines.new('POLY'); N=220; sp.points.add(N-1)
    for i in range(N):
        a=i/N*2*math.pi; p,q=2,3
        r=1.55+0.62*math.cos(q*a)
        sp.points[i].co=(r*math.cos(p*a)*0.78, r*math.sin(p*a)*0.78, 0.78*math.sin(q*a),1)
    sp.use_cyclic_u=True
    knot=bpy.data.objects.new('knot',cu); sc.collection.objects.link(knot)
    knot.scale=(0.63,0.63,0.69)
    knot.location=(1.82,0,0.12)
    knot.rotation_euler=(math.radians(24), math.radians(-14), math.radians(38))
    # brushed chrome: roughness 0.05..0.11 variation, anisotropy, micro bump
    cm=mat('chrome',(0.93,0.94,0.96),rough=0.08,metal=1.0)
    cnt=cm.node_tree; cb=cnt.nodes['Principled BSDF']
    if 'Anisotropic' in cb.inputs: cb.inputs['Anisotropic'].default_value=0.35
    cnoise=cnt.nodes.new('ShaderNodeTexNoise'); cnoise.inputs['Scale'].default_value=90; cnoise.inputs['Detail'].default_value=2
    cramp=cnt.nodes.new('ShaderNodeValToRGB')
    cramp.color_ramp.elements[0].color=(0.045,0.045,0.045,1); cramp.color_ramp.elements[1].color=(0.115,0.115,0.115,1)
    cnt.links.new(cnoise.outputs['Fac'],cramp.inputs[0]); cnt.links.new(cramp.outputs[0],cb.inputs['Roughness'])
    cbump=cnt.nodes.new('ShaderNodeBump'); cbump.inputs['Strength'].default_value=0.03; cbump.inputs['Distance'].default_value=0.006
    cnt.links.new(cnoise.outputs['Fac'],cbump.inputs['Height']); cnt.links.new(cbump.outputs[0],cb.inputs['Normal'])
    knot.data.materials.append(cm)

    # reflection strips: warm/neutral only, no neon
    strip((-4.5,-2.5,3.2),(3.2,0.5,1),(1.0,0.88,0.72),6,rot=(0,math.radians(58),math.radians(25)))
    strip((6.5,-2.5,2.6),(3.2,0.5,1),(0.92,0.95,1.0),5,rot=(0,math.radians(-58),math.radians(-25)))
    strip((2.0,-3.5,6.2),(4.6,0.5,1),(1,0.97,0.92),7,rot=(math.radians(38),0,0))
    strip((2.0,3.0,4.5),(4.6,0.65,1),(0.85,0.68,0.45),4,rot=(math.radians(-40),0,0))
    strip((0,-6.8,1.4),(8,2.8,1),(0.85,0.78,0.68),2.4,rot=(math.radians(90),0,0))
    area((-3,-4,5),480,5,(1,0.92,0.84),look=(1.82,0,0.12))
    area((6,-3,3),340,4,(0.92,0.95,1.0),look=(1.82,0,0.12))
    # camera looks left of knot: left ~55% clean negative space, knot right-third
    add_cam((0,-10.4,1.1),(0.1,0,0.05),lens=56,fstop=4.5)

# ================= SILK =================
elif scene_name=='silk':
    # Hanging drape: vertical plane facing camera, gentle vertical S-folds.
    # NOT a horizontal terrain/wave sheet.
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=200,y_subdivisions=120,size=2,location=(0,0,0))
    cloth=bpy.context.object
    cloth.rotation_euler=(math.radians(90),0,0)  # grid XY -> XZ facing -Y camera
    cloth.scale=(5.6,3.4,1)
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    base=[(v.co.x,v.co.z) for v in cloth.data.vertices]
    bpy.ops.object.shade_smooth()
    sub=cloth.modifiers.new('sub','SUBSURF'); sub.levels=1; sub.render_levels=1
    m=bpy.data.materials.new('silk'); m.use_nodes=True
    nt=m.node_tree; bsdf=nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value=0.42
    for k,v in [('Sheen Weight',1.0),('Sheen Roughness',0.30),('Specular IOR Level',0.6)]:
        if k in bsdf.inputs: bsdf.inputs[k].default_value=v
    if 'Sheen Color' in bsdf.inputs: bsdf.inputs['Sheen Color'].default_value=(1.0,0.84,0.58,1)
    fres=nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value=1.35
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=0.0; ramp.color_ramp.elements[0].color=(0.008,0.13,0.085,1)
    ramp.color_ramp.elements[1].position=1.0; ramp.color_ramp.elements[1].color=(0.88,0.72,0.47,1)
    el=ramp.color_ramp.elements.new(0.45); el.color=(0.016,0.30,0.20,1)
    el2=ramp.color_ramp.elements.new(0.70); el2.color=(0.09,0.48,0.32,1)
    el3=ramp.color_ramp.elements.new(0.87); el3.color=(0.58,0.52,0.29,1)
    nt.links.new(fres.outputs[0],ramp.inputs[0]); nt.links.new(ramp.outputs[0],bsdf.inputs['Base Color'])
    # woven micro-texture: fine crossed wave bands + noise, subtle bump
    tc=nt.nodes.new('ShaderNodeTexCoord')
    wave=nt.nodes.new('ShaderNodeTexWave'); wave.wave_type='BANDS'; wave.bands_direction='X'
    wave.inputs['Scale'].default_value=260; wave.inputs['Distortion'].default_value=0.8; wave.inputs['Detail'].default_value=2
    nt.links.new(tc.outputs['Generated'],wave.inputs['Vector'])
    noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=320; noise.inputs['Detail'].default_value=2
    mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='FLOAT'; mix.inputs[0].default_value=0.4
    nt.links.new(wave.outputs['Fac'],mix.inputs[2]); nt.links.new(noise.outputs['Fac'],mix.inputs[3])
    bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.10; bump.inputs['Distance'].default_value=0.008
    nt.links.new(mix.outputs[0],bump.inputs['Height']); nt.links.new(bump.outputs[0],bsdf.inputs['Normal'])
    rramp=nt.nodes.new('ShaderNodeValToRGB')
    rramp.color_ramp.elements[0].color=(0.34,0.34,0.34,1); rramp.color_ramp.elements[1].color=(0.52,0.52,0.52,1)
    nt.links.new(noise.outputs['Fac'],rramp.inputs[0]); nt.links.new(rramp.outputs[0],bsdf.inputs['Roughness'])
    cloth.data.materials.append(m)
    # deep emerald seamless backdrop behind drape edges (same family, darker)
    bpy.ops.mesh.primitive_plane_add(size=44,location=(0,2.2,0),rotation=(math.radians(90),0,0))
    bd=bpy.context.object
    bd.data.materials.append(mat('bd',(0.004,0.040,0.028),rough=0.95))
    # calmer lighting: large soft key grazing folds, gentle fill, no hotspots
    area((-6.5,-3.2,3.5),1150,8,(1,0.90,0.76),look=(0.4,0,0))
    area((5.5,-3.5,1.5),260,6,(0.88,0.93,0.88),look=(0,0,0))
    strip((-2.5,-3.5,5.5),(5,0.6,1),(1,0.90,0.70),7.0,rot=(math.radians(38),0,math.radians(-12)))
    add_cam((-0.6,-9.6,0.55),(0.15,0,0.05),lens=58,fstop=5.6)
    # soft drapes: broad vertical folds, slight diagonal drift, amplitude
    # calmer top-left (editor space), deeper lower-right. No sharp peaks.
    me=cloth.data
    for v,(x,z) in zip(me.vertices,base):
        taper=0.55+0.45*((x+5.6)/11.2)*0.7+0.30*((1.7-z)/3.4)
        fold=(0.85*math.sin(x*1.15+z*0.55+0.6)
              +0.45*math.sin(x*2.3-z*0.5+2.1)
              +0.18*math.sin(x*4.0+z*1.0+4.0))
        sag=0.18*math.sin(x*0.55+1.2)*(1.7-z)/3.4
        v.co.y=fold*taper
        v.co.z=z-sag*0.35
    me.update()
else:
    print('UNKNOWN',scene_name); sys.exit(1)

t0=time.time()
os.makedirs(os.path.dirname(outprefix) or '.',exist_ok=True)
sc.render.filepath=outprefix+'.png'
bpy.ops.render.render(write_still=True)
print(f'DONE {scene_name} {time.time()-t0:.1f}s -> {outprefix}.png')
