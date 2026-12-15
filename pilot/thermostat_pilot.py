import bpy, math, os, sys, json, urllib.request, random
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
mode=argv[0] if argv else 'still'; out=argv[1] if len(argv)>1 else 'out'
start=int(argv[2]) if len(argv)>2 else 1; samples=int(argv[3]) if len(argv)>3 else 256
res=int(argv[4]) if len(argv)>4 else 1280; end=int(argv[5]) if len(argv)>5 else start
os.makedirs(out,exist_ok=True); random.seed(7)
# --- CC0 assets from Poly Haven API (plastered_wall_04, lebombo HDRI) ---
def fetch(asset,want):
    try:
        req=urllib.request.Request(f'https://api.polyhaven.com/files/{asset}',headers={'User-Agent':'Mozilla/5.0'}); d=json.load(urllib.request.urlopen(req,timeout=30))
        def walk(o):
            if isinstance(o,dict):
                if 'url' in o: yield o['url']
                for v in o.values(): yield from walk(v)
        urls=list(walk(d)); got={}
        for key,pat in want.items():
            c=[u for u in urls if pat in u and ('2k' in u or '1k' in u)]
            c.sort(key=lambda u:(0 if '2k' in u else 1,len(u)))
            if c:
                p=os.path.join(out,os.path.basename(c[0].split('?')[0]))
                if not os.path.exists(p): open(p,'wb').write(urllib.request.urlopen(urllib.request.Request(c[0],headers={'User-Agent':'Mozilla/5.0'}),timeout=120).read())
                got[key]=p; print('ASSET',key,c[0])
        return got
    except Exception as e:
        print('ASSET FAIL',asset,e); return {}
wall_tex=fetch('plastered_wall_04',{'diff':'_diff_','nor':'_nor_gl_','arm':'_arm_'})
hdri=fetch('lebombo',{'hdri':'.hdr'})
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
# materials helpers
def mat(name,color,rough=0.5,metal=0.0,emit=None,emit_str=0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=emit_str
    return m
def noise_bump(m,scale,strength,rough_var=0.0):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=6; nz.inputs['Roughness'].default_value=0.8
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=strength; bp.inputs['Distance'].default_value=0.002
    nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    if rough_var:
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        base=b.inputs['Roughness'].default_value
        ramp.color_ramp.elements[0].color=(max(0,base-rough_var),)*3+(1,)
        ramp.color_ramp.elements[1].color=(min(1,base+rough_var),)*3+(1,)
        nt.links.new(nz.outputs['Fac'],ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'],b.inputs['Roughness'])
    return m
# wall with real PBR
wall_m=bpy.data.materials.new('wall'); wall_m.use_nodes=True
nt=wall_m.node_tree; bsdf=nt.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value=0.94
tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(0.55,0.55,0.55)
nt.links.new(tc.outputs['UV'],mp.inputs['Vector'])
def tex(path,srgb=True):
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(path)
    if not srgb: t.image.colorspace_settings.name='Non-Color'
    nt.links.new(mp.outputs['Vector'],t.inputs['Vector']); return t
if 'diff' in wall_tex:
    d=tex(wall_tex['diff'])
    # warm painted tint multiply
    mix=nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs['Fac'].default_value=1
    mix.inputs['Color2'].default_value=(1.25,1.18,1.05,1)
    hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=0.32; hs.inputs['Value'].default_value=1.18
    nt.links.new(d.outputs['Color'],hs.inputs['Color']); nt.links.new(hs.outputs['Color'],mix.inputs['Color1']); nt.links.new(mix.outputs['Color'],bsdf.inputs['Base Color'])
else: bsdf.inputs['Base Color'].default_value=(0.72,0.69,0.64,1)
if 'nor' in wall_tex:
    n=tex(wall_tex['nor'],False); nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=0.85
    nt.links.new(n.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],bsdf.inputs['Normal'])
if 'arm' in wall_tex:
    a=tex(wall_tex['arm'],False); sep=nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(a.outputs['Color'],sep.inputs['Color']); nt.links.new(sep.outputs['Green'],bsdf.inputs['Roughness'])
# geometry helpers
def box(name,loc,scale,material,bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('bev','BEVEL'); mod.width=bevel; mod.segments=4
        bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o
def cyl(name,loc,radius,depth,material,verts=128):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=radius,depth=depth,location=loc,rotation=(math.pi/2,0,0))
    o=bpy.context.object; o.name=name; bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o
# wall + side return for depth (corner left, blurred)
bpy.ops.mesh.primitive_plane_add(size=2.4,location=(0,0.06,0),rotation=(math.pi/2,0,0))
wall=bpy.context.object; wall.name='wall'; wall.data.materials.append(wall_m)
bpy.ops.mesh.primitive_plane_add(size=2.4,location=(-0.62,-0.55,0),rotation=(math.pi/2,0,math.pi/2))
side=bpy.context.object; side.data.materials.append(wall_m)
# skirting board bottom, out of focus
skirt_m=noise_bump(mat('skirt',(0.78,0.76,0.72),0.55),180,0.15,0.1)
box('skirting',(0,0.035,-0.46),(2.4,0.05,0.09),skirt_m,0.004)
box('skirt_top',(0,0.028,-0.412),(2.4,0.064,0.012),skirt_m,0.003)
# picture frame edge right, blurred foreground depth cue
frame_m=noise_bump(mat('frame_wood',(0.16,0.10,0.06),0.45),60,0.2,0.15)
box('frame_r',(0.52,-0.10,0.05),(0.035,0.03,0.62),frame_m,0.004)
box('frame_art',(0.545,-0.085,0.05),(0.02,0.012,0.56),mat('art',(0.55,0.58,0.52),0.85),0.002)
# thermostat: trim plate, housing, ring, glass, display
plate_m=noise_bump(mat('plate',(0.82,0.81,0.78),0.42),300,0.12,0.08)
box('trim_plate',(0,0.045,0),(0.132,0.012,0.132),plate_m,0.008)
housing_m=noise_bump(mat('housing',(0.75,0.74,0.72),0.38),260,0.1,0.08)
cyl('housing',(0,0.028,0),0.052,0.034,housing_m)
ring_m=noise_bump(mat('ring_metal',(0.62,0.63,0.65),0.32,1.0),420,0.35,0.18)
ring=cyl('ring',(0,0.006,0),0.0505,0.020,ring_m,160)
# knurl ridges around ring
ridge_m=mat('ridge',(0.55,0.56,0.58),0.38,1.0)
for i in range(72):
    a=i/72*2*math.pi
    bpy.ops.mesh.primitive_cube_add(location=(math.cos(a)*0.0505,0.006,math.sin(a)*0.0505))
    o=bpy.context.object; o.dimensions=(0.0016,0.019,0.0028); o.rotation_euler=(0,-a,0)
    o.data.materials.append(ridge_m)
# display disc with radial gradient emission
disp_m=bpy.data.materials.new('display'); disp_m.use_nodes=True
nt=disp_m.node_tree; b=nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value=0.25; b.inputs['Emission Strength'].default_value=1.15
tc=nt.nodes.new('ShaderNodeTexCoord'); grad=nt.nodes.new('ShaderNodeTexGradient'); grad.gradient_type='SPHERICAL'
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color=(0.02,0.10,0.22,1); ramp.color_ramp.elements[0].position=0.15
ramp.color_ramp.elements[1].color=(0.0,0.015,0.05,1); ramp.color_ramp.elements[1].position=0.85
nt.links.new(tc.outputs['Object'],grad.inputs['Vector']); nt.links.new(grad.outputs['Color'],ramp.inputs['Fac'])
nt.links.new(ramp.outputs['Color'],b.inputs['Base Color']); nt.links.new(ramp.outputs['Color'],b.inputs['Emission Color'])
cyl('display',(0,-0.0045,0),0.0445,0.003,disp_m,128)
# glass cover: fingerprints via roughness noise, clearcoat-ish
glass_m=bpy.data.materials.new('glass'); glass_m.use_nodes=True
nt=glass_m.node_tree; b=nt.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=(0.9,0.95,1,1); b.inputs['Roughness'].default_value=0.06
b.inputs['Transmission Weight'].default_value=1.0; b.inputs['IOR'].default_value=1.52
b.inputs['Alpha'].default_value=0.18
noise_bump(glass_m,140,0.02,0.10)
glass=cyl('glass',(0,-0.0075,0),0.046,0.0025,glass_m,128)
# display UI: ticks arc + text (no brand)
tick_m=mat('tick',(0.75,0.85,1.0),0.4,0,emit=(0.55,0.75,1.0),emit_str=1.6)
tick_dim=mat('tick_dim',(0.25,0.35,0.5),0.4,0,emit=(0.2,0.35,0.6),emit_str=0.5)
for i in range(41):
    a=math.radians(225-i*(270/40))  # arc
    lit=i<=27
    bpy.ops.mesh.primitive_cube_add(location=(math.cos(a)*0.0395,-0.0068,math.sin(a)*0.0395))
    o=bpy.context.object; o.dimensions=(0.0009,0.0006,0.0042 if i%5==0 else 0.0026)
    o.rotation_euler=(0,-a+math.pi/2,0); o.data.materials.append(tick_m if lit else tick_dim)
def text_obj(body,loc,size,material,align='CENTER'):
    bpy.ops.object.text_add(location=loc,rotation=(math.pi/2,0,0))
    o=bpy.context.object; o.data.body=body; o.data.size=size; o.data.align_x=align; o.data.align_y='CENTER'
    o.data.extrude=0.0002
    try:
        o.data.font=bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    except Exception: pass
    o.data.materials.append(material); return o
white=mat('ui_white',(1,1,1),0.4,0,emit=(1,1,1),emit_str=2.2)
soft=mat('ui_soft',(0.8,0.88,1),0.4,0,emit=(0.7,0.85,1),emit_str=1.2)
text_obj('72°',(0,-0.0072,0.002),0.030,white)
text_obj('COOLING',(0,-0.0072,-0.020),0.0062,soft)
text_obj('71',(0.033,-0.0072,0.026),0.006,soft)
text_obj('HUMIDITY 46%',(0,-0.0072,-0.030),0.0042,soft)
# LED + sensor holes + screws
led=mat('led',(0.2,1,0.45),0.3,0,emit=(0.2,1,0.45),emit_str=3)
cyl('led',(0,-0.006,-0.0475),0.0016,0.001,led,24)
hole_m=mat('hole',(0.05,0.05,0.05),0.8)
for i in range(5):
    cyl('sensor',(-0.012+i*0.006,0.012,-0.0505),0.0011,0.002,hole_m,16)
screw_m=mat('screw',(0.5,0.5,0.52),0.35,1.0)
for sx,sz in [(-0.055,0.055),(0.055,0.055),(-0.055,-0.055),(0.055,-0.055)]:
    cyl('screw',(sx,0.037,sz),0.0032,0.002,screw_m,32)
    box('slot',(sx,0.0358,sz),(0.0048,0.0012,0.0009),hole_m)
# dust specks on wall near device
dust_m=mat('dust',(0.35,0.32,0.28),0.95)
for i in range(60):
    x=random.uniform(-0.35,0.35); z=random.uniform(-0.3,0.3)
    if abs(x)<0.09 and abs(z)<0.09: continue
    bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(0.0004,0.0011),location=(x,0.058,z))
    bpy.context.object.data.materials.append(dust_m)
# world HDRI
world=bpy.data.worlds.new('W'); sc.world=world; world.use_nodes=True
bg=world.node_tree.nodes['Background']; bg.inputs['Strength'].default_value=0.55
if 'hdri' in hdri:
    env=world.node_tree.nodes.new('ShaderNodeTexEnvironment'); env.image=bpy.data.images.load(hdri['hdri'])
    mpw=world.node_tree.nodes.new('ShaderNodeMapping'); mpw.inputs['Rotation'].default_value=(0,0,2.4)
    tcw=world.node_tree.nodes.new('ShaderNodeTexCoord')
    world.node_tree.links.new(tcw.outputs['Generated'],mpw.inputs['Vector'])
    world.node_tree.links.new(mpw.outputs['Vector'],env.inputs['Vector'])
    world.node_tree.links.new(env.outputs['Color'],bg.inputs['Color'])
else: bg.inputs['Color'].default_value=(0.55,0.58,0.62,1)
# lights: window left (cool), warm practical right
def area(name,loc,energy,size,color):
    d=bpy.data.lights.new(name,'AREA'); d.energy=energy; d.shape='RECTANGLE'; d.size=size; d.size_y=size*1.6; d.color=color
    o=bpy.data.objects.new(name,d); sc.collection.objects.link(o); o.location=loc
    o.rotation_euler=((Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y')).to_euler(); return o
area('window',(-0.85,-0.75,0.35),14,0.7,(0.85,0.92,1.0))
area('warm',(0.9,-0.6,-0.15),5,0.4,(1.0,0.78,0.55))
# camera macro, slight angle, DOF
cam_d=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cam_d); sc.collection.objects.link(cam); sc.camera=cam
cam_d.lens=55; cam_d.sensor_width=36; cam_d.clip_start=0.05
cam_d.dof.use_dof=True; cam_d.dof.focus_distance=0.60; cam_d.dof.aperture_fstop=4.0
def cam_at(frame,loc,target=(0,0,0.005)):
    sc.frame_set(frame); cam.location=loc
    cam.rotation_euler=((Vector(target)-Vector(loc)).to_track_quat('-Z','Y')).to_euler()
    cam.keyframe_insert('location',frame=frame); cam.keyframe_insert('rotation_euler',frame=frame)
cam_at(1,(-0.20,-0.58,0.06)); cam_at(90,(-0.14,-0.50,0.04))
# render settings: Cycles, AgX, high samples, motion blur
sc.render.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE'; sc.cycles.max_bounces=10
sc.cycles.transmission_bounces=8; sc.cycles.transparent_max_bounces=8
sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False
sc.render.resolution_x=res; sc.render.resolution_y=int(res*9/16); sc.render.resolution_percentage=100
sc.render.fps=30; sc.frame_start=1; sc.frame_end=90
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=0.5
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=0.45
sc.render.image_settings.file_format='PNG'
if mode=='still':
    sc.frame_set(start); sc.render.filepath=os.path.join(out,f'still_{start:03d}.png')
    bpy.ops.render.render(write_still=True)
else:
    sc.frame_start=start; sc.frame_end=end
    sc.render.filepath=os.path.join(out,'f_')
    bpy.ops.render.render(animation=True)
print('DONE',mode,start,end)
