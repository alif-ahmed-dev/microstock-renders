import bpy, os, math, random
from mathutils import Vector
random.seed(42)
ASSETS=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SAMPLES','48'))
sc.cycles.use_denoising=True; sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=float(os.environ.get('THRESH','0.02'))
sc.render.resolution_x=int(os.environ.get('RES_X','1280')); sc.render.resolution_y=int(os.environ.get('RES_Y','720'))
sc.render.fps=24; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium Low Contrast'; sc.view_settings.exposure=-3.0
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=0.4
sc.cycles.max_bounces=8; sc.cycles.transparent_max_bounces=4

def img(n,srgb=True):
    im=bpy.data.images.load(os.path.join(ASSETS,n))
    im.colorspace_settings.name='sRGB' if srgb else 'Non-Color'; return im
def photo(name,tex,tint=(1,1,1),scale=1.0,rough=1.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nd=m.node_tree.nodes; lk=m.node_tree.links
    b=nd['Principled BSDF']
    tc=nd.new('ShaderNodeTexCoord'); mp=nd.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,scale,scale)
    lk.new(tc.outputs['Object'],mp.inputs['Vector'])
    for suf,port in [('diff','Base Color'),('rough','Roughness')]:
        t=nd.new('ShaderNodeTexImage'); t.image=img(f"{tex}_{suf}_1k.jpg",suf=='diff'); t.extension='REPEAT'
        lk.new(mp.outputs['Vector'],t.inputs['Vector'])
        if suf=='diff':
            mx=nd.new('ShaderNodeMixRGB'); mx.blend_type='MULTIPLY'; mx.inputs['Fac'].default_value=1
            mx.inputs['Color2'].default_value=(*tint,1); lk.new(t.outputs['Color'],mx.inputs['Color1']); lk.new(mx.outputs['Color'],b.inputs['Base Color'])
        else:
            mr=nd.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=0.35*rough; mr.inputs['To Max'].default_value=0.95
            lk.new(t.outputs['Color'],mr.inputs['Value']); lk.new(mr.outputs['Result'],b.inputs['Roughness'])
    t=nd.new('ShaderNodeTexImage'); t.image=img(f"{tex}_nor_gl_1k.jpg",False); t.extension='REPEAT'
    lk.new(mp.outputs['Vector'],t.inputs['Vector'])
    nm=nd.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=0.55
    lk.new(t.outputs['Color'],nm.inputs['Color']); lk.new(nm.outputs['Normal'],b.inputs['Normal'])
    # grime variation
    nz=nd.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.2; nz.inputs['Detail'].default_value=5
    lk.new(mp.outputs['Vector'],nz.inputs['Vector'])
    ramp=nd.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=0.35; ramp.color_ramp.elements[0].color=(0.82,0.78,0.72,1)
    ramp.color_ramp.elements[1].position=0.75; ramp.color_ramp.elements[1].color=(1.05,1.03,1.0,1)
    lk.new(nz.outputs['Fac'],ramp.inputs['Fac'])
    return m
def simple(name,col,rough=0.85,metal=0.0,emit=None,estr=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=estr
    return m
def box(name,loc,dims,mat,bevel=0.004,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel>0:
        mod=o.modifiers.new('bev','BEVEL'); mod.width=bevel; mod.segments=3
    if mat: o.data.materials.append(mat)
    return o
def cyl(name,loc,r,d,mat,rot=(0,0,0),verts=32):
    bpy.ops.mesh.primitive_cylinder_add(location=loc,rotation=rot,radius=r,depth=d,vertices=verts)
    o=bpy.context.object; o.name=name
    if mat: o.data.materials.append(mat)
    return o
def plane(name,loc,size,mat,rot=(0,0,0)):
    bpy.ops.mesh.primitive_plane_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.scale=(size[0]/2,size[1]/2,1)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if mat: o.data.materials.append(mat)
    return o

# materials
plaster=photo('plaster','painted_plaster_wall',(0.92,0.86,0.76),0.55)
plaster2=photo('plaster2','painted_plaster_wall',(0.78,0.72,0.62),0.5)
floor=photo('floor','wood_floor_worn',(0.85,0.72,0.58),0.45,0.8)
linen=photo('linen','rough_linen',(0.72,0.66,0.56),1.6)
linen2=photo('linen2','rough_linen',(0.45,0.42,0.36),1.6)
rugm=photo('rug','rough_linen',(0.55,0.42,0.32),2.2)
oakmats=[]
for i in range(14):
    t=random.uniform(0.62,1.08); oakmats.append(photo(f'oak{i}','oak_veneer_01',(t,t*random.uniform(0.88,0.98),t*0.82),0.9,0.75))
darkwood=photo('darkwood','oak_veneer_01',(0.42,0.32,0.24),0.8,0.8)
black=simple('black',(0.03,0.03,0.03),0.55,0.4); brass=simple('brass',(0.45,0.30,0.12),0.35,0.9)
ceramic=simple('ceramic',(0.75,0.70,0.62),0.35); terra=simple('terra',(0.42,0.22,0.14),0.9)
leaf=simple('leaf',(0.10,0.24,0.08),0.75); leaf2=simple('leaf2',(0.16,0.34,0.11),0.7)
paper=simple('paper',(0.85,0.82,0.75),0.9)
bookcols=[(0.35,0.18,0.12),(0.16,0.25,0.28),(0.55,0.42,0.25),(0.25,0.30,0.18),(0.60,0.55,0.48)]

# room: back wall y=0, floor extends to camera y<0
plane('backwall',(0,0,1.6),(8,3.2),plaster,(math.radians(90),0,0))
plane('leftwall',(-3.4,-2.2,1.6),(4.6,3.2),plaster2,(math.radians(90),0,math.radians(90)))
plane('floor',(0,-2.4,0),(8,5.2),floor)
plane('rug',(0.1,-1.55,0.012),(3.6,2.3),rugm)
box('skirt-back',(0,-0.02,0.055),(8,0.03,0.11),simple('skirt',(0.80,0.76,0.70),0.7),0.002)
box('skirt-left',(-3.38,-2.2,0.055),(0.03,4.6,0.11),simple('skirt2',(0.76,0.72,0.66),0.7),0.002)
# slat panel on back wall, imperfect
box('slat-backing',(1.35,0.015,1.55),(3.1,0.03,2.95),simple('felt',(0.08,0.07,0.06),0.95),0)
x=-0.12
i=0
while x<2.82:
    w=random.uniform(0.040,0.050); h=random.uniform(2.86,2.94)
    box(f'slat{i}',(x+w/2,-0.035+random.uniform(-0.002,0.002),h/2+0.06),(w,0.035,h),random.choice(oakmats),0.0025,
        (0,random.uniform(-0.0015,0.0015),random.uniform(-0.0012,0.0012)))
    x+=w+random.uniform(0.016,0.024); i+=1
# left wall art + shelf + objects
box('art-frame',(-2.05,-0.06,1.85),(1.05,0.05,1.3),darkwood,0.005)
plane('art',(-2.05,-0.095,1.85),(0.92,1.17),photo('arttex','rough_linen',(0.62,0.55,0.44),0.8),(math.radians(90),0,0))
# abstract shapes on art
for j,(ax,az,r,c) in enumerate([(-2.25,2.05,0.20,(0.45,0.25,0.15)),(-1.85,1.65,0.26,(0.30,0.36,0.30)),(-2.0,1.45,0.14,(0.65,0.50,0.30))]):
    cyl(f'artshape{j}',(ax,-0.10,az),r,0.012,simple(f'artc{j}',c,0.9),(math.radians(90),0,0))
box('shelf',(-2.0,-0.22,0.95),(1.5,0.34,0.045),darkwood,0.004)
for j in range(6):
    box(f'shelfbook{j}',(-2.55+j*0.075,-0.22,1.10),(0.05,0.24,random.uniform(0.24,0.32)),simple(f'bk{j}',bookcols[j%5],0.85),0.003,(0,random.uniform(-0.03,0.03),0))
cyl('vase',(-1.55,-0.22,1.10),0.075,0.26,ceramic)
for j in range(7):
    a=random.uniform(-0.5,0.5)
    cyl(f'stem{j}',(-1.55+a*0.18,-0.22,1.42),0.006,0.5,leaf,(a,0,a*0.6),8)
    bpy.ops.mesh.primitive_uv_sphere_add(location=(-1.55+a*0.38,-0.22,1.66+random.uniform(-0.05,0.1)),scale=(0.05,0.02,0.11))
    o=bpy.context.object; o.rotation_euler=(random.uniform(-0.6,0.6),0,random.uniform(-0.8,0.8)); o.data.materials.append(leaf2)
# console under slats with lived objects
box('console',(1.35,-0.42,0.42),(2.5,0.42,0.06),darkwood,0.005)
for sx in (0.25,2.45):
    for sy in (-0.58,-0.26): box('cleg',(sx,sy,0.20),(0.045,0.045,0.40),black,0.003)
for j in range(3):
    box(f'cbook{j}',(0.65,-0.42,0.48+j*0.045),(0.42-j*0.04,0.30,0.04),simple(f'cb{j}',bookcols[(j+2)%5],0.85),0.004,(0,0,random.uniform(-0.06,0.06)))
cyl('bowl',(1.75,-0.42,0.50),0.16,0.09,ceramic)
cyl('candle',(2.25,-0.42,0.53),0.045,0.16,simple('candle',(0.85,0.80,0.70),0.6))
# sofa foreground cropped, cushions askew
sofa=box('sofa-base',(-1.15,-2.95,0.38),(2.9,1.05,0.55),linen,0.09)
box('sofa-back',(-1.15,-3.38,0.78),(2.9,0.28,0.75),linen,0.09)
box('sofa-armL',(-2.62,-2.95,0.62),(0.28,1.05,0.72),linen,0.08)
box('sofa-armR',(0.32,-2.95,0.62),(0.28,1.05,0.72),linen,0.08)
for j,cx in enumerate([-1.85,-0.55]):
    box(f'seat{j}',(cx,-2.90,0.68),(1.22,0.92,0.22),linen,0.09,(random.uniform(-0.02,0.02),0,random.uniform(-0.025,0.025)))
    box(f'backc{j}',(cx,-3.28,0.95),(1.18,0.24,0.62),linen,0.10,(math.radians(-8),0,random.uniform(-0.03,0.03)))
box('cushion1',(-2.05,-3.05,0.92),(0.52,0.18,0.52),linen2,0.10,(math.radians(-12),0,math.radians(7)))
box('cushion2',(-0.35,-3.02,0.90),(0.50,0.18,0.50),photo('cush','rough_linen',(0.58,0.36,0.24),1.8),0.10,(math.radians(-10),0,math.radians(-9)))
box('throw',(-2.45,-2.75,0.78),(0.55,0.85,0.07),photo('throw','rough_linen',(0.48,0.40,0.32),2.4),0.03,(0.06,0,0.10))
# coffee table + mug/books
box('table',(0.75,-1.85,0.40),(1.35,0.70,0.05),darkwood,0.006)
for sx in (0.18,1.32):
    for sy in (-2.12,-1.58): cyl('tleg',(sx,sy,0.19),0.022,0.38,black)
box('tbook',(0.55,-1.85,0.455),(0.46,0.33,0.045),simple('tb',bookcols[1],0.85),0.004,(0,0,0.12))
box('tbook2',(0.58,-1.83,0.50),(0.40,0.29,0.04),paper,0.003,(0,0,-0.05))
cyl('mug',(1.12,-1.70,0.485),0.05,0.11,ceramic)
bpy.ops.mesh.primitive_torus_add(location=(1.175,-1.70,0.485),major_radius=0.035,minor_radius=0.008,rotation=(0,math.radians(90),0))
bpy.context.object.data.materials.append(ceramic)
# plant right
cyl('pot',(2.85,-0.85,0.28),0.30,0.56,terra,verts=36)
cyl('soil',(2.85,-0.85,0.565),0.27,0.02,simple('soil',(0.12,0.08,0.05),1))
plant=bpy.data.objects.new('plant',None); sc.collection.objects.link(plant); plant.location=(2.85,-0.85,0.55)
for j in range(26):
    a=random.uniform(0,6.28); tilt=random.uniform(0.25,0.95); ln=random.uniform(0.55,1.25)
    ex=2.85+math.cos(a)*math.sin(tilt)*ln; ey=-0.85+math.sin(a)*math.sin(tilt)*ln*0.6; ez=0.55+math.cos(tilt)*ln
    bpy.ops.mesh.primitive_uv_sphere_add(location=(ex,ey,ez),scale=(0.055,0.018,0.16))
    o=bpy.context.object; o.rotation_euler=(random.uniform(-1,1),random.uniform(-0.5,0.5),a); o.data.materials.append(random.choice([leaf,leaf2])); o.parent=plant
    o.matrix_parent_inverse=plant.matrix_world.inverted()
# floor lamp left
cyl('lampbase',(-2.85,-1.15,0.02),0.16,0.035,black)
cyl('lamppole',(-2.85,-1.15,0.85),0.016,1.65,black)
bpy.ops.mesh.primitive_cone_add(location=(-2.85,-1.15,1.78),radius1=0.24,radius2=0.17,depth=0.34,vertices=36)
shade=bpy.context.object; shade.data.materials.append(simple('shade',(0.82,0.72,0.58),0.9,0,(1.0,0.72,0.42),0.85))
# window gobo bars left off-camera for sun stripes
for j in range(5):
    box(f'gobo{j}',(-3.25,-1.9+j*0.55,1.7),(0.04,0.10,3.0),black,0)
box('goboH',(-3.25,-0.8,2.35),(0.04,2.6,0.09),black,0)
# dust motes
dust=[]
dm=simple('dust',(0.9,0.85,0.75),1,0,(1,0.9,0.75),0.35)
for j in range(70):
    bpy.ops.mesh.primitive_uv_sphere_add(location=(random.uniform(-2.6,2.6),random.uniform(-2.6,-0.2),random.uniform(0.3,2.6)),scale=(0.004,0.004,0.004))
    o=bpy.context.object; o.data.materials.append(dm); dust.append((o,o.location.copy(),random.uniform(0,6.28)))
# world HDRI
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; nd=w.node_tree.nodes; lk=w.node_tree.links
bg=nd['Background']; env=nd.new('ShaderNodeTexEnvironment'); env.image=img('suburban_garden_1k.hdr')
lk.new(env.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=0.07
def light(name,typ,loc,energy,color,rot=(0,0,0),**kw):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    for k,v in kw.items(): setattr(ld,k,v)
    o=bpy.data.objects.new(name,ld); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; return o
sun=light('sun','SUN',(-4,-2,3.2),1.1,(1.0,0.82,0.62),(math.radians(52),0,math.radians(-58)),angle=math.radians(2.5))
win=light('window','AREA',(-3.1,-1.4,1.9),35,(1.0,0.88,0.72),(math.radians(90),0,math.radians(90)),shape='RECTANGLE',size=2.4,size_y=2.2)
lamp=light('lamp','POINT',(-2.85,-1.15,1.72),5,(1.0,0.72,0.45),shadow_soft_size=0.25)
fill=light('fill','AREA',(0.5,-4.2,2.4),7,(0.92,0.94,1.0),(math.radians(75),0,0),shape='RECTANGLE',size=3.5,size_y=2.0)
# camera
camd=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',camd); sc.collection.objects.link(cam); sc.camera=cam
camd.lens=34; camd.dof.use_dof=True; camd.dof.aperture_fstop=4.0; camd.dof.focus_distance=4.6
target=bpy.data.objects.new('target',None); sc.collection.objects.link(target)
con=cam.constraints.new('TRACK_TO'); con.target=target; con.track_axis='TRACK_NEGATIVE_Z'; con.up_axis='UP_Y'
def apply_frame(f):
    s=(1-math.cos(2*math.pi*f/240))/2
    cam.location=(-1.55+0.38*s,-4.75+0.42*s,1.58-0.10*s+0.008*math.sin(2*math.pi*f/47))
    target.location=(0.55+0.25*s,-0.2,1.28-0.06*s)
    sun.rotation_euler=(math.radians(52-5*s),0,math.radians(-58+9*s)); sun.data.energy=1.0+0.25*s
    win.location=(-3.1,-1.75+0.8*s,1.9); win.data.energy=32+10*s
    plant.rotation_euler=(0.012*math.sin(2*math.pi*f/240),0.018*math.sin(2*math.pi*f/240+1.2),0)
    for o,base,ph in dust:
        o.location=(base.x+0.05*math.sin(2*math.pi*f/240+ph),base.y+0.03*math.cos(2*math.pi*f/240+ph),base.z+0.04*math.sin(2*math.pi*f/240+ph*2))
out=os.environ.get('OUTDIR','out'); os.makedirs(out,exist_ok=True)
for f in range(int(os.environ.get('FRAME_START','0')),int(os.environ.get('FRAME_END','0'))+1):
    apply_frame(f); sc.frame_set(f); sc.render.filepath=os.path.join(out,f'f_{f:04d}.png')
    bpy.ops.render.render(write_still=True); print('DONE',f,flush=True)
