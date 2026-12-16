import bpy,math,os,sys,random
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
out=argv[0] if argv else 'out'; samples=int(argv[1]) if len(argv)>1 else 192
os.makedirs(out,exist_ok=True); random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene

def mat(name,c,r=0.6,m=0.0):
 d=bpy.data.materials.new(name);d.use_nodes=True;b=d.node_tree.nodes['Principled BSDF']
 b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m;return d

def grain(d,scale,bump,rv=0.0,dist=0.0012):
 nt=d.node_tree;b=nt.nodes['Principled BSDF'];tc=nt.nodes.new('ShaderNodeTexCoord');nz=nt.nodes.new('ShaderNodeTexNoise')
 nz.inputs['Scale'].default_value=scale;nz.inputs['Detail'].default_value=6;nz.inputs['Roughness'].default_value=.75
 bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=dist
 nt.links.new(tc.outputs['Object'],nz.inputs['Vector']);nt.links.new(nz.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
 if rv:
  mr=nt.nodes.new('ShaderNodeMapRange');base=b.inputs['Roughness'].default_value
  mr.inputs['From Min'].default_value=.22;mr.inputs['From Max'].default_value=.78
  mr.inputs['To Min'].default_value=max(.05,base-rv);mr.inputs['To Max'].default_value=min(.95,base+rv)
  nt.links.new(nz.outputs['Fac'],mr.inputs['Value']);nt.links.new(mr.outputs['Result'],b.inputs['Roughness'])
 return d

# ---- oak slats: cathedral grain (wave distorted by noise) + fine pore grain,
# per-slat random tint / roughness / grain offset (Gemini v3 fault 1) ----
oak=bpy.data.materials.new('oak');oak.use_nodes=True;nt=oak.node_tree;b=nt.nodes['Principled BSDF']
oi=nt.nodes.new('ShaderNodeObjectInfo')
tc=nt.nodes.new('ShaderNodeTexCoord')
# per-slat grain offset: random -> z shift of mapping
mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=2.7
comb=nt.nodes.new('ShaderNodeCombineXYZ')
nt.links.new(oi.outputs['Random'],mul.inputs[0]);nt.links.new(mul.outputs[0],comb.inputs['Z'])
mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(55,55,0.85)
nt.links.new(tc.outputs['Object'],mp.inputs['Vector']);nt.links.new(comb.outputs['Vector'],mp.inputs['Location'])
# cathedral bands: wave along x, distorted
wv=nt.nodes.new('ShaderNodeTexWave');wv.wave_type='BANDS';wv.bands_direction='X'
wv.inputs['Scale'].default_value=2.6;wv.inputs['Distortion'].default_value=7.0
wv.inputs['Detail'].default_value=5.0;wv.inputs['Detail Scale'].default_value=2.2
nt.links.new(mp.outputs['Vector'],wv.inputs['Vector'])
# fine vertical pore streaks
mp2=nt.nodes.new('ShaderNodeMapping');mp2.inputs['Scale'].default_value=(260,260,1.6)
nt.links.new(tc.outputs['Object'],mp2.inputs['Vector']);nt.links.new(comb.outputs['Vector'],mp2.inputs['Location'])
nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=3.0;nz.inputs['Detail'].default_value=7;nz.inputs['Roughness'].default_value=.85
nt.links.new(mp2.outputs['Vector'],nz.inputs['Vector'])
# blend cathedral + pores
mixf=nt.nodes.new('ShaderNodeMix');mixf.data_type='FLOAT';mixf.inputs[0].default_value=0.62
nt.links.new(wv.outputs['Fac'],mixf.inputs[2]);nt.links.new(nz.outputs['Fac'],mixf.inputs[3])
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=.10;ramp.color_ramp.elements[0].color=(0.055,0.022,0.006,1)
e=ramp.color_ramp.elements.new(.45);e.color=(0.30,0.16,0.065,1)
ramp.color_ramp.elements[1].position=.90;ramp.color_ramp.elements[1].color=(0.66,0.44,0.23,1)
nt.links.new(mixf.outputs[0],ramp.inputs['Fac'])
# per-slat tint +-10% brightness/warmth
gr=nt.nodes.new('ShaderNodeValToRGB');gr.color_ramp.elements[0].color=(0.60,0.53,0.46,1);gr.color_ramp.elements[1].color=(1.16,1.07,0.96,1)
nt.links.new(oi.outputs['Random'],gr.inputs['Fac'])
mix=nt.nodes.new('ShaderNodeMix');mix.data_type='RGBA';mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
nt.links.new(ramp.outputs['Color'],mix.inputs[6]);nt.links.new(gr.outputs['Color'],mix.inputs[7])
nt.links.new(mix.outputs[2],b.inputs['Base Color'])
# roughness: grain-driven 0.38-0.56 + per-slat shift
mr=nt.nodes.new('ShaderNodeMapRange')
mr.inputs['From Min'].default_value=.15;mr.inputs['From Max'].default_value=.85
mr.inputs['To Min'].default_value=.38;mr.inputs['To Max'].default_value=.56
nt.links.new(mixf.outputs[0],mr.inputs['Value']);nt.links.new(mr.outputs['Result'],b.inputs['Roughness'])
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.7;bp.inputs['Distance'].default_value=.00035
nt.links.new(mixf.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])

# ---- plaster: broad tonal variation + fine roller stipple (fault 3) ----
plaster=mat('plaster',(0.60,0.53,0.44),0.92)
nt=plaster.node_tree;b=nt.nodes['Principled BSDF']
tc=nt.nodes.new('ShaderNodeTexCoord')
broad=nt.nodes.new('ShaderNodeTexNoise');broad.inputs['Scale'].default_value=1.4;broad.inputs['Detail'].default_value=4
nt.links.new(tc.outputs['Object'],broad.inputs['Vector'])
pr=nt.nodes.new('ShaderNodeValToRGB');pr.color_ramp.elements[0].color=(0.50,0.43,0.35,1);pr.color_ramp.elements[1].color=(0.68,0.61,0.52,1)
nt.links.new(broad.outputs['Fac'],pr.inputs['Fac']);nt.links.new(pr.outputs['Color'],b.inputs['Base Color'])
fine=nt.nodes.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=650;fine.inputs['Detail'].default_value=5
nt.links.new(tc.outputs['Object'],fine.inputs['Vector'])
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.45;bp.inputs['Distance'].default_value=.00025
nt.links.new(fine.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs['From Min'].default_value=.25;mr.inputs['From Max'].default_value=.75
mr.inputs['To Min'].default_value=.45;mr.inputs['To Max'].default_value=.60
nt.links.new(fine.outputs['Fac'],mr.inputs['Value']);nt.links.new(mr.outputs['Result'],b.inputs['Roughness'])

felt=grain(mat('felt',(0.030,0.028,0.027),0.98),900,0.55,0.04)
brass=grain(mat('brass',(0.45,0.30,0.10),0.3,1.0),600,0.03,0.07)
skirt=grain(mat('skirt',(0.82,0.80,0.76),0.62),500,0.10,0.04,dist=0.0004)
ceil_m=grain(mat('ceiling',(0.80,0.78,0.74),0.95),650,0.25,0.03,dist=0.0003)

# ---- floor: oak planks running toward wall, grain along depth, satin coat ----
floor_m=bpy.data.materials.new('floor');floor_m.use_nodes=True;nt=floor_m.node_tree;b=nt.nodes['Principled BSDF']
b.inputs['Coat Weight'].default_value=0.35;b.inputs['Coat Roughness'].default_value=0.25
tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(140,1.1,1)
nt.links.new(tc.outputs['Object'],mp.inputs['Vector'])
nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=3.2;nz.inputs['Detail'].default_value=7;nz.inputs['Roughness'].default_value=.85
nt.links.new(mp.outputs['Vector'],nz.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=.15;ramp.color_ramp.elements[0].color=(0.10,0.055,0.02,1)
ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(0.48,0.32,0.17,1)
nt.links.new(nz.outputs['Fac'],ramp.inputs['Fac']);nt.links.new(ramp.outputs['Color'],b.inputs['Base Color'])
mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs['From Min'].default_value=.2;mr.inputs['From Max'].default_value=.8
mr.inputs['To Min'].default_value=.30;mr.inputs['To Max'].default_value=.48
nt.links.new(nz.outputs['Fac'],mr.inputs['Value']);nt.links.new(mr.outputs['Result'],b.inputs['Roughness'])
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.0004
nt.links.new(nz.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])

def box(name,loc,dim,material,bevel=0.0):
 bpy.ops.mesh.primitive_cube_add(location=(0,0,0));o=bpy.context.object;o.name=name
 o.dimensions=dim;bpy.ops.object.transform_apply(scale=True);o.location=loc
 if bevel:
  md=o.modifiers.new('bev','BEVEL');md.width=bevel;md.segments=3;o.modifiers.new('wn','WEIGHTED_NORMAL')
 o.data.materials.append(material);return o

# wall y=0, camera -y. Plaster copy left, slat panel right, ceiling above.
box('plasterWall',(-1.10,0.01,1.31),(1.9,0.04,2.62),plaster)
box('feltBacking',(1.05,0.005,1.31),(2.6,0.02,2.62),felt)
x=1.05-2.6/2+0.02;i=0
while x<1.05+2.6/2-0.02:
 box(f'slat{i}',(x+0.0135,-0.0155,1.325),(0.027,0.021,2.456),oak,bevel=0.0012)
 x+=0.04;i+=1
print('slats',i)
box('brassTrim',(-0.155,-0.012,1.325),(0.012,0.03,2.456),brass,bevel=0.001)
# panel top rail + ceiling + cove so upper edge breathes (fault 4)
box('topRail',(1.05,-0.014,2.562),(2.6,0.026,0.018),oak,bevel=0.001)
_c=box('ceiling',(0.35,-0.85,2.645),(5.4,1.9,0.05),ceil_m);_c.visible_shadow=False
_v=box('cove',(0.35,-0.025,2.605),(5.4,0.05,0.03),skirt,bevel=0.002);_v.visible_shadow=False
# plaster picture-frame moulding on copy wall: detail without stealing copy space
for nm,loc,dim in [
 ('mouldT',(-0.92,-0.016,2.18),(1.14,0.012,0.035)),
 ('mouldB',(-0.92,-0.016,0.42),(1.14,0.012,0.035)),
 ('mouldL',(-1.475,-0.016,1.30),(0.035,0.012,1.80)),
 ('mouldR',(-0.365,-0.016,1.30),(0.035,0.012,1.80))]:
 box(nm,loc,dim,skirt,bevel=0.002)
for cx in (-1.475,-0.365):
 for cz in (0.42,2.18):
  box('mouldCorner',(cx,-0.017,cz),(0.055,0.014,0.055),skirt,bevel=0.002)
# floor + skirting grounded, contact shadow gap line
box('floor',(0.2,-0.85,-0.01),(5.4,1.9,0.02),floor_m)
box('skirting',(0.35,-0.020,0.045),(5.2,0.02,0.09),skirt,bevel=0.002)
box('skirtingTop',(0.35,-0.022,0.093),(5.2,0.024,0.008),skirt,bevel=0.001)
box('shadowGap',(0.35,-0.032,0.004),(5.2,0.006,0.008),felt)
# plank grooves running toward wall + staggered end joints
for k in range(24):
 gx=-1.75+k*0.19
 box(f'plankGroove{k}',(gx,-0.85,0.001),(0.004,1.9,0.002),felt)
for k in range(24):
 gx=-1.75+k*0.19+0.095; gy=-0.25-((k*37)%5)*0.34
 box(f'plankJoint{k}',(gx,gy,0.001),(0.19,0.004,0.002),felt)

def light(name,typ,loc,energy,color,size=None,rot=None):
 d=bpy.data.lights.new(name,typ);d.energy=energy;d.color=color
 if size:d.shape='RECTANGLE';d.size=size[0];d.size_y=size[1]
 o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=loc
 if rot:o.rotation_euler=rot
 return o
# raking window daylight from far left (fault 2): groove shadows + plaster gradient
light('sun','SUN',(-3,-2,3),3.4,(1,0.87,0.70),rot=(math.radians(58),math.radians(-16),math.radians(-40)))
sc.objects['sun'].data.angle=math.radians(1.4)
light('window','AREA',(-2.3,-1.5,2.0),110,(1,0.94,0.86),size=(1.3,2.2),rot=(math.radians(90),0,math.radians(-62)))
light('fill','AREA',(1.6,-2.0,1.5),9,(0.94,0.96,1.0),size=(1.8,1.8),rot=(math.radians(90),0,math.radians(28)))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.72,0.69,0.63,1)
w.node_tree.nodes['Background'].inputs[1].default_value=0.07

cam=bpy.data.cameras.new('cam');cam.lens=36
co=bpy.data.objects.new('cam',cam);sc.collection.objects.link(co);sc.camera=co
co.location=(-0.36,-4.35,1.56)
target=Vector((0.04,0,1.16));d=target-Vector(co.location)
co.rotation_euler=d.to_track_quat('-Z','Y').to_euler()

sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.render.resolution_x=1280;sc.render.resolution_y=720
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.render.filepath=os.path.join(out,'still_oakslat_v4_preview.png')
bpy.ops.render.render(write_still=True)
print('DONE')
