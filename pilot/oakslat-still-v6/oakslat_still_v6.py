import bpy, os, math, random, json, urllib.request
from mathutils import Vector
random.seed(19)
BASE=os.path.dirname(os.path.abspath(__file__)); ASSETS=os.path.join(BASE,'assets')
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SAMPLES','64')); sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=0.015
sc.render.resolution_x=1280; sc.render.resolution_y=720; sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=0.75
sc.cycles.max_bounces=10

def download(url,path):
    if os.path.exists(path) and os.path.getsize(path)>1000: return
    os.makedirs(os.path.dirname(path),exist_ok=True)
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(req,timeout=120) as r, open(path,'wb') as f: f.write(r.read())
def model(asset):
    root=os.path.join(ASSETS,'models',asset); os.makedirs(root,exist_ok=True)
    req=urllib.request.Request(f'https://api.polyhaven.com/files/{asset}',headers={'User-Agent':'Mozilla/5.0'})
    d=json.load(urllib.request.urlopen(req,timeout=60))['gltf']['1k']['gltf']
    main=os.path.join(root,os.path.basename(d['url'])); download(d['url'],main)
    for rel,info in d.get('include',{}).items(): download(info['url'],os.path.join(root,rel))
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=main)
    return [o for o in bpy.data.objects if o not in before]
def place(objs,loc,rot_z=0,target_h=None,target_w=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    # world bbox
    pts=[]
    for o in objs:
        if o.type=='MESH': pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
    mx=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
    size=mx-mn; s=1
    if target_h: s=target_h/max(size.z,0.001)
    if target_w: s=target_w/max(size.x,size.y,0.001)
    root=bpy.data.objects.new('root',None); sc.collection.objects.link(root)
    for o in objs:
        if o.parent is None: o.parent=root
    root.scale=(s,s,s); root.rotation_euler=(0,0,rot_z); root.location=loc
    bpy.context.view_layer.update()
    # lift so min z = loc z
    pts=[]
    for o in objs:
        if o.type=='MESH': pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    root.location.z += loc[2]-min(p.z for p in pts)
    return root

def img(n,srgb=True):
    im=bpy.data.images.load(os.path.join(ASSETS,n)); im.colorspace_settings.name='sRGB' if srgb else 'Non-Color'; return im
def photo(name,tex,tint=(1,1,1),scale=1,rough=1,axes='XZ',offset=(0,0)):
    m=bpy.data.materials.new(name); m.use_nodes=True; nd=m.node_tree.nodes; lk=m.node_tree.links; b=nd['Principled BSDF']
    geo=nd.new('ShaderNodeNewGeometry'); sep=nd.new('ShaderNodeSeparateXYZ'); comb=nd.new('ShaderNodeCombineXYZ')
    lk.new(geo.outputs['Position'],sep.inputs['Vector']); lk.new(sep.outputs[axes[0]],comb.inputs['X']); lk.new(sep.outputs[axes[1]],comb.inputs['Y'])
    mp=nd.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,scale,1); mp.inputs['Location'].default_value=(*offset,0); lk.new(comb.outputs['Vector'],mp.inputs['Vector'])
    def tn(suf,srgb):
        t=nd.new('ShaderNodeTexImage'); t.image=img(f'{tex}_{suf}_1k.jpg',srgb); t.extension='REPEAT'; lk.new(mp.outputs['Vector'],t.inputs['Vector']); return t
    mx=nd.new('ShaderNodeMixRGB'); mx.blend_type='MULTIPLY'; mx.inputs['Fac'].default_value=1; mx.inputs['Color2'].default_value=(*tint,1)
    lk.new(tn('diff',True).outputs['Color'],mx.inputs['Color1']); lk.new(mx.outputs['Color'],b.inputs['Base Color'])
    mr=nd.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=.35*rough; mr.inputs['To Max'].default_value=.95*rough
    lk.new(tn('rough',False).outputs['Color'],mr.inputs['Value']); lk.new(mr.outputs['Result'],b.inputs['Roughness'])
    nm=nd.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=.28; lk.new(tn('nor_gl',False).outputs['Color'],nm.inputs['Color']); lk.new(nm.outputs['Normal'],b.inputs['Normal'])
    return m
def simple(name,col,rough=.85,metal=0,alpha=1):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Alpha'].default_value=alpha
    if alpha<1: m.surface_render_method='DITHERED'
    return m
def box(name,loc,dims,mat,bevel=.003,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel>0:
        mod=o.modifiers.new('bev','BEVEL'); mod.width=bevel; mod.segments=3
    if mat:o.data.materials.append(mat)
    return o
def cyl(name,loc,r,d,mat,rot=(0,0,0),verts=40):
    bpy.ops.mesh.primitive_cylinder_add(location=loc,rotation=rot,radius=r,depth=d,vertices=verts); o=bpy.context.object; o.name=name
    if mat:o.data.materials.append(mat)
    return o
def plane(name,loc,size,mat,rot=(0,0,0)):
    bpy.ops.mesh.primitive_plane_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.scale=(size[0]/2,size[1]/2,1)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if mat:o.data.materials.append(mat)
    return o

plaster=photo('plaster','painted_plaster_wall',(1.02,1.04,1.10),.42)
plaster_side=photo('plaster_side','painted_plaster_wall',(.92,.94,.98),.38,1,'YZ')
floor=photo('floor','wood_floor_worn',(.88,.78,.66),.38,.82,'XY')
rugm=photo('rug','rough_linen',(.58,.52,.44),3.2,1,'XY')
oak=[]
for i in range(18):
    t=random.uniform(.92,1.18); oak.append(photo(f'oak{i}','oak_veneer_01',(t,t*random.uniform(.88,.97),t*random.uniform(.76,.90)),random.uniform(.8,1.35),random.uniform(.65,.9),offset=(random.uniform(0,5),random.uniform(0,5))))
dark=simple('dark',(.035,.032,.03),.6,.25); paper=simple('paper',(.86,.83,.76),.95)
# room
plane('backwall',(0,0,1.55),(7.6,3.1),plaster,(math.radians(90),0,0))
plane('leftwall',(-3.25,-2.3,1.55),(4.8,3.1),plaster_side,(math.radians(90),0,math.radians(90)))
plane('rightwall',(3.25,-2.3,1.55),(4.8,3.1),plaster_side,(math.radians(90),0,math.radians(-90)))
plane('floor',(0,-2.35,0),(7.6,4.9),floor); plane('ceiling',(0,-2.35,3.1),(7.6,4.9),plaster_side,(math.radians(180),0,0))
box('skirt',(0,-.018,.05),(7.6,.035,.10),simple('skirtm',(.82,.80,.76),.65),.002)
box('rug',(.15,-1.75,.012),(3.7,2.35,.024),rugm,.01)
box('rug-border',(.15,-1.75,.026),(3.45,2.10,.006),photo('rug2','rough_linen',(.66,.60,.51),3.6,1,'XY'),.004)
# slat panel: real acoustic panel proportions, joints, slight depth/angle variation
box('felt',(1.28,.012,1.52),(3.05,.025,2.92),simple('feltm',(.055,.045,.038),1),0)
x=-.20; i=0
while x<2.76:
    w=random.uniform(.038,.044); gap=random.uniform(.018,.023); y=-.032+random.uniform(-.0015,.0015)
    for z0,z1 in [(0.08,2.96)]:
        box(f'slat{i}',(x+w/2,y,(z0+z1)/2),(w,.028,z1-z0),random.choice(oak),.0018,(0,random.uniform(-.001,.001),random.uniform(-.0008,.0008)))
    x+=w+gap; i+=1
# panel side trim
box('trimL',(-.235,-.035,1.52),(.035,.04,2.94),random.choice(oak),.002); box('trimR',(2.795,-.035,1.52),(.035,.04,2.94),random.choice(oak),.002)
# window on left wall: frame, bright exterior, sheer wavy curtain
winmat=simple('windowglow',(.92,.96,1),.4); winmat.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(.75,.84,.95,1); winmat.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.4
_w=plane('window',(-3.235,-1.55,1.75),(1.75,2.15),winmat,(math.radians(90),0,math.radians(90))); _w.hide_render=True
for yy in (-2.42,-.68): box('winframe',(-3.20,yy,1.75),(.06,.07,2.25),simple('framew',(.78,.76,.72),.55),.004)
for zz in (.66,2.84): box('winframeh',(-3.20,-1.55,zz),(.06,1.82,.07),simple('framew2',(.78,.76,.72),.55),.004)
box('winmull',(-3.20,-1.55,1.75),(.045,.035,2.15),simple('framew3',(.72,.70,.66),.55),.002)
# curtain mesh
verts=[]; faces=[]; rows=28; cols=18
for r in range(rows+1):
    z=.62+2.28*r/rows
    for c in range(cols+1):
        y=-2.38+1.66*c/cols; x=-3.13+.055*math.sin(c*2.35)+.018*math.sin(c*5.1+r*.25)
        verts.append((x,y,z))
for r in range(rows):
    for c in range(cols):
        a=r*(cols+1)+c; faces.append((a,a+1,a+cols+2,a+cols+1))
mesh=bpy.data.meshes.new('curtain'); mesh.from_pydata(verts,[],faces); cur=bpy.data.objects.new('curtain',mesh); sc.collection.objects.link(cur)
cur.data.materials.append(photo('curtainm','rough_linen',(.88,.86,.80),2.4,1,'YZ')); cur.hide_render=True
# scanned furniture/props (Poly Haven CC0)
sofa=model('modern_arm_chair_01'); place(sofa,(-1.25,-2.05,0),rot_z=math.radians(155),target_h=.92)
table=model('modern_coffee_table_01'); place(table,(.55,-1.95,0),rot_z=math.radians(-4),target_h=.42)
vase=model('ceramic_vase_01'); place(vase,(.92,-1.92,.43),target_h=.27)
plant=model('potted_plant_01'); place(plant,(2.78,-.72,0),rot_z=math.radians(20),target_h=1.05)
# detailed books on table: cover, page block with line grooves, spine wear
def book(loc,size,col,rot):
    g=[]
    g.append(box('bookcover',loc,size,photo('book'+str(random.random()),'rough_linen',col,2.2,1,'XY'),.004,(0,0,rot)))
    g.append(box('bookpages',(loc[0]+.012*math.cos(rot),loc[1]+.012*math.sin(rot),loc[2]),(size[0]-.018,size[1]-.014,size[2]-.010),paper,.002,(0,0,rot)))
    for k in range(5):
        off=-size[1]/2+.035+k*(size[1]-.07)/4
        g.append(box('pageline',(loc[0]-off*math.sin(rot)+size[0]/2*math.cos(rot),loc[1]+off*math.cos(rot)+size[0]/2*math.sin(rot),loc[2]),(.003,.004,size[2]-.014),simple('pline',(.55,.50,.42),1),0,(0,0,rot)))
book((.28,-1.98,.455),(.34,.25,.038),(.38,.30,.22),.16)
book((.30,-1.96,.493),(.30,.22,.034),(.24,.34,.36),-.07)
# mug with coffee, remote, glasses-ish torus
cer=simple('ceramic',(.82,.80,.76),.32); cyl('mug',(.72,-2.18,.485),.042,.095,cer)
cyl('coffee',(.72,-2.18,.532),.036,.004,simple('coffee',(.08,.04,.02),.22))
bpy.ops.mesh.primitive_torus_add(location=(.768,-2.18,.485),major_radius=.029,minor_radius=.006,rotation=(0,math.radians(90),0)); bpy.context.object.data.materials.append(cer)
box('remote',(.18,-2.24,.445),(.05,.16,.016),dark,.006,(0,0,.42))
# wall socket + cable, scuffs near floor (subtle geometry)
box('socket',(-2.65,-.025,.30),(.16,.025,.09),simple('sock',(.80,.78,.74),.5),.004)
for sx in (-2.685,-2.615): box('sockhole',(sx,-.042,.30),(.032,.006,.042),dark,.002)
# lights/world: indoor HDRI
try:
    download('https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/reading_room_1k.hdr',os.path.join(ASSETS,'reading_room_1k.hdr'))
    hdri='reading_room_1k.hdr'
except Exception: hdri='suburban_garden_1k.hdr'
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; nd=w.node_tree.nodes; lk=w.node_tree.links
bg=nd['Background']; env=nd.new('ShaderNodeTexEnvironment'); env.image=img(hdri); tc=nd.new('ShaderNodeTexCoord'); mp=nd.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,math.radians(-35))
lk.new(tc.outputs['Generated'],mp.inputs['Vector']); lk.new(mp.outputs['Vector'],env.inputs['Vector']); lk.new(env.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=1.0
def light(name,typ,loc,energy,color,rot=(0,0,0),**kw):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    for k,v in kw.items(): setattr(ld,k,v)
    o=bpy.data.objects.new(name,ld); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; return o
light('sun','SUN',(-4,-2,3),3.2,(1,.86,.70),(math.radians(58),0,math.radians(-62)),angle=math.radians(3))
light('windowlight','AREA',(-3.0,-1.55,1.85),95,(1,.92,.82),(math.radians(82),0,math.radians(-82)),shape='RECTANGLE',size=1.7,size_y=2.1)
light('bounce','AREA',(.4,-4.3,2.5),12,(.92,.94,1),(math.radians(72),0,0),shape='RECTANGLE',size=3.5,size_y=2)
# camera
camd=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',camd); sc.collection.objects.link(cam); sc.camera=cam
cam.location=(-1.05,-3.85,1.48); camd.lens=37; camd.dof.use_dof=True; camd.dof.aperture_fstop=5.6; camd.dof.focus_distance=4.7
tgt=bpy.data.objects.new('target',None); sc.collection.objects.link(tgt); tgt.location=(1.05,-.15,1.22)
con=cam.constraints.new('TRACK_TO'); con.target=tgt; con.track_axis='TRACK_NEGATIVE_Z'; con.up_axis='UP_Y'
out=os.environ.get('OUTDIR','out'); os.makedirs(out,exist_ok=True); sc.render.filepath=os.path.join(out,'f_0000.png')
bpy.ops.render.render(write_still=True); print('DONE',flush=True)
