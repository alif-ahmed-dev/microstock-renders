import bpy,math,os,sys,random
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
out=argv[0] if argv else 'out'; samples=int(argv[1]) if len(argv)>1 else 192
os.makedirs(out,exist_ok=True); random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene

def mat(name,c,r=0.6,m=0.0):
 d=bpy.data.materials.new(name);d.use_nodes=True;b=d.node_tree.nodes['Principled BSDF']
 b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m;return d
def grain(d,scale,bump,rv=0.0):
 nt=d.node_tree;b=nt.nodes['Principled BSDF'];tc=nt.nodes.new('ShaderNodeTexCoord');nz=nt.nodes.new('ShaderNodeTexNoise')
 nz.inputs['Scale'].default_value=scale;nz.inputs['Detail'].default_value=5
 bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=0.0012
 nt.links.new(tc.outputs['Object'],nz.inputs['Vector']);nt.links.new(nz.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
 if rv:
  mr=nt.nodes.new('ShaderNodeMapRange');base=b.inputs['Roughness'].default_value
  mr.inputs['From Min'].default_value=.25;mr.inputs['From Max'].default_value=.75
  mr.inputs['To Min'].default_value=max(.05,base-rv);mr.inputs['To Max'].default_value=min(.95,base+rv)
  nt.links.new(nz.outputs['Fac'],mr.inputs['Value']);nt.links.new(mr.outputs['Result'],b.inputs['Roughness'])
 return d

# oak: stretched noise grain + per-object tint variation
oak=bpy.data.materials.new('oak');oak.use_nodes=True;nt=oak.node_tree;b=nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value=0.48
tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping')
mp.inputs['Scale'].default_value=(220,220,1.6)  # long vertical grain
nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=4;nz.inputs['Detail'].default_value=8;nz.inputs['Roughness'].default_value=.8
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(0.16,0.07,0.02,1)
ramp.color_ramp.elements[1].position=.82;ramp.color_ramp.elements[1].color=(0.66,0.45,0.24,1)
oi=nt.nodes.new('ShaderNodeObjectInfo');mr=nt.nodes.new('ShaderNodeMapRange')
mr.inputs['To Min'].default_value=.88;mr.inputs['To Max'].default_value=1.06
mix=nt.nodes.new('ShaderNodeMix');mix.data_type='RGBA';mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
nt.links.new(tc.outputs['Object'],mp.inputs['Vector']);nt.links.new(mp.outputs['Vector'],nz.inputs['Vector'])
nt.links.new(nz.outputs['Fac'],ramp.inputs['Fac']);nt.links.new(oi.outputs['Random'],mr.inputs['Value'])
nt.links.new(ramp.outputs['Color'],mix.inputs[6])
# multiply tint via second color = grey of random: use mr to drive a mix factor instead simpler: link ramp direct, random to roughness var
gr=nt.nodes.new('ShaderNodeValToRGB');gr.color_ramp.elements[0].color=(0.78,0.74,0.70,1);gr.color_ramp.elements[1].color=(1.08,1.02,0.94,1)
nt.links.new(oi.outputs['Random'],gr.inputs['Fac']);nt.links.new(gr.outputs['Color'],mix.inputs[7])
nt.links.new(mix.outputs[2],b.inputs['Base Color'])
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.0008
nt.links.new(nz.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])

plaster=grain(mat('plaster',(0.58,0.51,0.42),0.94),420,0.3,0.04)
felt=grain(mat('felt',(0.10,0.09,0.08),0.98),900,0.55,0.04)
brass=grain(mat('brass',(0.45,0.30,0.10),0.3,1.0),600,0.03,0.07)
floor_m=grain(mat('floor',(0.45,0.32,0.18),0.42),140,0.25,0.1)
skirt=grain(mat('skirt',(0.82,0.80,0.76),0.7),500,0.08,0.03)

def box(name,loc,dim,material,bevel=0.0):
 bpy.ops.mesh.primitive_cube_add(location=(0,0,0));o=bpy.context.object;o.name=name
 o.dimensions=dim;bpy.ops.object.transform_apply(scale=True);o.location=loc
 if bevel:
  md=o.modifiers.new('bev','BEVEL');md.width=bevel;md.segments=3;o.modifiers.new('wn','WEIGHTED_NORMAL')
 o.data.materials.append(material);return o

# wall plane y=0, camera at -y. Slat panel right, plaster copy left.
box('plasterWall',(-0.75,0.01,1.25),(1.7,0.04,2.6),plaster)
box('feltBacking',(1.05,0.005,1.25),(2.6,0.02,2.6),felt)
# slats: 27mm wide, 13mm gap, 21mm deep, front face y=-0.026
x=1.05-2.6/2+0.02
i=0
while x<1.05+2.6/2-0.02:
 box(f'slat{i}',(x+0.0135,-0.0155,1.345),(0.027,0.021,2.41),oak,bevel=0.0012)
 x+=0.04;i+=1
print('slats',i)
# brass divider trim flush between plaster and slats, attached full height
box('brassTrim',(-0.155,-0.012,1.345),(0.012,0.03,2.41),brass,bevel=0.001)
box('panelShadowGap',(1.12,-0.008,0.115),(2.45,0.02,0.012),felt)
# floor + skirting grounded
box('floor',(0.35,-0.75,-0.01),(4.6,1.7,0.02),floor_m)
box('skirting',(0.35,-0.020,0.045),(4.2,0.02,0.09),skirt,bevel=0.002)
box('skirtingTop',(0.35,-0.022,0.093),(4.2,0.024,0.008),skirt,bevel=0.001)

for k in range(9):
 box(f'plankGroove{k}',(0.35,-0.12-k*0.16,0.001),(4.6,0.004,0.002),felt)
def light(name,typ,loc,energy,color,size=None,rot=None):
 d=bpy.data.lights.new(name,typ);d.energy=energy;d.color=color
 if size:d.shape='RECTANGLE';d.size=size[0];d.size_y=size[1]
 o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=loc
 if rot:o.rotation_euler=rot
 return o
# window daylight from left-front, grazing slats -> real slat shadows in gaps
light('sun','SUN',(-2,-2,3),2.6,(1,0.90,0.76),rot=(math.radians(58),math.radians(-18),math.radians(-38)))
sc.objects['sun'].data.angle=math.radians(6)
light('window','AREA',(-1.6,-1.4,1.7),70,(1,0.95,0.88),size=(1.4,2.0),rot=(math.radians(90),0,math.radians(-50)))
light('fill','AREA',(1.2,-1.8,1.4),38,(0.95,0.97,1.0),size=(1.6,1.6),rot=(math.radians(90),0,math.radians(25)))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.72,0.66,1)
w.node_tree.nodes['Background'].inputs[1].default_value=0.2

cam=bpy.data.cameras.new('cam');cam.lens=36
co=bpy.data.objects.new('cam',cam);sc.collection.objects.link(co);sc.camera=co
co.location=(-0.28,-3.25,1.48)
target=Vector((0.10,0,0.92));d=target-Vector(co.location)
co.rotation_euler=d.to_track_quat('-Z','Y').to_euler()

sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.render.resolution_x=1280;sc.render.resolution_y=720
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.render.filepath=os.path.join(out,'still_oakslat_v2_preview.png')
bpy.ops.render.render(write_still=True)
print('DONE')
