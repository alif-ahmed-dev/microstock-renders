import bpy, math, os, sys, random
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
out=argv[0] if argv else 'out'; samples=int(argv[1]) if len(argv)>1 else 192
os.makedirs(out,exist_ok=True); random.seed(11)
SD=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def mat(name,color,rough=0.5,metal=0.0,emit=None,es=0,alpha=1.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal; b.inputs['Alpha'].default_value=alpha
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    if alpha<1: m.surface_render_method='DITHERED'
    return m
def grain(m,scale,strength):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=3
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=strength; bp.inputs['Distance'].default_value=0.002
    nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'],b.inputs['Normal']); return m
brass=grain(mat('brass',(0.50,0.32,0.10),0.24,1.0),500,0.05)
brass_dark=grain(mat('brassD',(0.34,0.21,0.06),0.32,1.0),500,0.06)
glass=mat('amberGlass',(0.85,0.48,0.14),0.12,0,emit=(0.95,0.50,0.14),es=0.10,alpha=0.42)
flame=mat('flame',(1,0.7,0.3),0.5,0,emit=(1.0,0.62,0.20),es=7)
wall_m=grain(mat('wall',(0.014,0.095,0.088),0.94),160,0.55)   # deep emerald-teal
arch_m=grain(mat('arch',(0.022,0.12,0.11),0.92),160,0.45)
floor_m=grain(mat('floor',(0.16,0.10,0.05),0.55),140,0.25)
def box(name,loc,scale,material,rot=(0,0,0),bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(scale=True)
    if bevel>0:
        md=o.modifiers.new('bev','BEVEL'); md.width=bevel; md.segments=3
    o.data.materials.append(material); return o
def cyl(name,loc,radius,depth,material,verts=48,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=radius,depth=depth,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.data.materials.append(material); return o
def cone(name,loc,r1,r2,depth,material,verts=48):
    bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=r1,radius2=r2,depth=depth,location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(material); return o
def torus(name,loc,maj,minr,material,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=maj,minor_radius=minr,major_segments=64,minor_segments=16,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.data.materials.append(material); return o
def sphere(name,loc,r,material,scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=loc); o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.shade_smooth(); o.data.materials.append(material); return o
# room: wall behind (y+), floor
box('wall',(0,0.55,0.75),(3.4,0.1,2.2),wall_m)
box('floor',(0,-0.4,-0.36),(3.4,2.0,0.05),floor_m)
# arch niche outline on wall behind lantern (flat frame, slightly proud)
LX=0.34  # lantern x right
for sx in (-1,1):
    box('archCol',(LX+sx*0.34,0.48,0.62),(0.045,0.03,1.25),arch_m,bevel=0.008)
# lantern body centre
LZ=0.66; R=0.150
# glass hexagonal tapered: cone 6 verts amber
cone('glassBody',(LX,0,LZ),R*0.82,R,0.34,glass,verts=6)
# top + bottom pierced bands (hex rings) + ribs
for z,r in [(LZ+0.185,R*1.02),(LZ-0.185,R*0.86)]:
    cyl('band',(LX,0,z),r,0.045,brass_dark,verts=6)
    torus('bandTrim',(LX,0,z+0.024),r*0.99,0.006,brass)
    torus('bandTrim2',(LX,0,z-0.024),r*0.99,0.006,brass)
for i in range(6):
    a=math.radians(60*i+30)
    x,y=LX+R*0.96*math.cos(a),R*0.96*math.sin(a)
    box('rib',(x,y,LZ),(0.016,0.016,0.40),brass,rot=(0,0,a),bevel=0.003)
    sphere('ribBall',(x,y,LZ+0.21),0.013,brass)
    sphere('ribBallB',(x,y,LZ-0.21),0.011,brass)
# dome cap + crown + crescent finial
cone('dome',(LX,0,LZ+0.27),R*1.05,0.035,0.13,brass,verts=6)
torus('crown',(LX,0,LZ+0.345),0.038,0.008,brass)
cyl('stem',(LX,0,LZ+0.38),0.008,0.07,brass)
torus('crescent',(LX,0,LZ+0.455),0.034,0.0075,brass,rot=(0,math.radians(90),0))
sphere('cresBall',(LX,0,LZ+0.41),0.011,brass)
# bottom finial drop
cone('finial',(LX,0,LZ-0.255),0.012,R*0.55,0.09,brass,verts=6)
sphere('drop',(LX,0,LZ-0.325),0.016,brass,scale=(1,1,1.35))
# chain up out of frame
for i in range(9):
    torus('chain',(LX,0,LZ+0.52+i*0.045),0.016,0.0035,brass_dark,rot=(0,math.radians(90) if i%2 else 0,0))
# inner candle + flame
cyl('candle',(LX,0,LZ-0.10),0.028,0.13,mat('wax',(0.92,0.85,0.70),0.6))
sphere('bulb',(LX,0,LZ+0.01),0.034,mat('bulbGlass',(1,0.82,0.55),0.08,0,emit=(1.0,0.68,0.30),es=2.6,alpha=0.85),scale=(1,1,1.25))
sphere('flame',(LX,0,LZ+0.005),0.016,flame,scale=(0.75,0.75,1.7))
# pierced-band holes illusion: small dark diamonds around bands
hole_m=mat('hole',(0.05,0.02,0.0),0.85,0,emit=(1.0,0.52,0.14),es=0.55)
for z,r in [(LZ+0.185,R*0.995),(LZ-0.185,R*0.835)]:
    for i in range(24):
        a=math.radians(15*i); x,y=LX+r*math.cos(a),r*math.sin(a)
        box('pierce',(x,y,z),(0.009,0.0012,0.009),hole_m,rot=(0,0,a+math.radians(45)))
# gobo plane for mashrabiya projection onto left wall
gobo_m=bpy.data.materials.new('gobo'); gobo_m.use_nodes=True
nt=gobo_m.node_tree; nt.nodes.clear()
out_n=nt.nodes.new('ShaderNodeOutputMaterial'); transp=nt.nodes.new('ShaderNodeBsdfTransparent')
tex=nt.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(os.path.join(SD,'pattern.png'))
mix=nt.nodes.new('ShaderNodeMixShader')
nt.links.new(tex.outputs['Color'],mix.inputs['Fac']); nt.links.new(transp.outputs[0],mix.inputs[2])
dark=nt.nodes.new('ShaderNodeBsdfDiffuse'); dark.inputs['Color'].default_value=(0,0,0,1)
nt.links.new(dark.outputs[0],mix.inputs[1]); nt.links.new(mix.outputs[0],out_n.inputs['Surface'])
bpy.ops.mesh.primitive_plane_add(size=0.42,location=(LX-0.28,0.34,LZ+0.01),rotation=(math.radians(90),0,math.radians(52)))
gobo=bpy.context.object; gobo.name='gobo'; gobo.data.materials.append(gobo_m)
gobo.visible_camera=False; gobo.visible_diffuse=False; gobo.visible_glossy=False; gobo.visible_transmission=False
# lights
def light(name,typ,loc,energy,color,size=None,rot=(0,0,0)):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    if size: ld.shape='RECTANGLE'; ld.size=size[0]; ld.size_y=size[1]
    o=bpy.data.objects.new(name,ld); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; return o
light('flameLight','POINT',(LX,0,LZ),2.2,(1.0,0.55,0.18))
sp=light('projSpot','SPOT',(LX-0.02,0.05,LZ+0.02),85,(1.0,0.60,0.22))
sp.data.spot_size=math.radians(75); sp.data.spot_blend=0.35; sp.data.shadow_soft_size=0.01
sp.rotation_euler=(Vector((-0.62,0.50,0.72))-Vector(sp.location)).to_track_quat('-Z','Y').to_euler()
light('key','AREA',(-0.7,-0.9,1.5),20,(1.0,0.92,0.82),size=(0.9,0.7),rot=(math.radians(62),0,math.radians(-28)))
light('rim','AREA',(1.1,-0.5,1.3),18,(1.0,0.75,0.45),size=(0.5,0.9),rot=(math.radians(70),0,math.radians(38)))
light('fill','AREA',(-0.9,-0.8,0.4),5,(0.75,0.88,0.90),size=(1.0,0.8),rot=(math.radians(80),0,math.radians(-35)))
world=bpy.data.worlds.new('w'); sc.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(0.02,0.07,0.07,1)
world.node_tree.nodes['Background'].inputs[1].default_value=0.55
# camera
cam=bpy.data.cameras.new('cam'); cam.lens=52; cam.dof.use_dof=True; cam.dof.focus_distance=2.65; cam.dof.aperture_fstop=5.6
co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co); sc.camera=co
co.location=(-0.04,-2.65,0.82)
target=Vector((-0.04,0.2,0.68)); d=target-Vector(co.location)
co.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE'; sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=0.01
sc.render.resolution_x=1280; sc.render.resolution_y=720; sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
sc.render.filepath=os.path.join(out,'still_fanoos_v2_preview.png')
bpy.ops.render.render(write_still=True)
print('DONE',sc.render.filepath)
