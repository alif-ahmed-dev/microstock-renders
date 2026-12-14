import bpy, math, sys, os, time
from mathutils import Vector
# Silk final chance: closer 70mm angled, calm zone ~30% (left), emerald #0B3B2E,
# roughness .28-.42, sheen .75, visible crossed weave bump, raking light.
argv=sys.argv[sys.argv.index('--')+1:]
outprefix=argv[0]; SAMPLES=int(argv[1]) if len(argv)>1 else 64; RESX=int(argv[2]) if len(argv)>2 else 1920
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'
sc.cycles.samples=SAMPLES; sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=0.02
sc.cycles.use_denoising=False; sc.cycles.device='CPU'; sc.cycles.max_bounces=6
sc.cycles.diffuse_bounces=3; sc.cycles.glossy_bounces=5; sc.cycles.sample_clamp_indirect=4
sc.render.resolution_x=RESX; sc.render.resolution_y=int(RESX*9/16); sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
world=bpy.data.worlds.new('W'); sc.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(0.004,0.018,0.013,1)
world.node_tree.nodes['Background'].inputs[1].default_value=0.35

def area(loc,energy,size,color,look=(0,0,0),sizey=None):
    ld=bpy.data.lights.new('A','AREA'); ld.energy=energy; ld.shape='RECTANGLE'
    ld.size=size; ld.size_y=sizey or size*0.5; ld.color=color
    o=bpy.data.objects.new('A',ld); sc.collection.objects.link(o); o.location=loc
    d=Vector(look)-Vector(loc); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); return o

# Cloth: large vertical sheet, diagonal flowing folds
bpy.ops.mesh.primitive_grid_add(x_subdivisions=260,y_subdivisions=160,size=2,location=(0,0,0))
cloth=bpy.context.object
cloth.rotation_euler=(math.radians(90),0,math.radians(-6))
cloth.scale=(6.2,3.8,1)
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
base=[(v.co.x,v.co.z) for v in cloth.data.vertices]
bpy.ops.object.shade_smooth()
sub=cloth.modifiers.new('sub','SUBSURF'); sub.levels=1; sub.render_levels=1

def smoothstep(a,b,x):
    t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
me=cloth.data
for v,(x,z) in zip(me.vertices,base):
    # calm zone: left ~30% of frame (x < -1.6) nearly flat gentle swell
    calm=smoothstep(-2.2,0.6,x)          # 0 left -> 1 right
    amp=0.10+0.90*calm
    # diagonal fold coordinate: folds sweep from upper-right to lower-left
    u=x*0.92+z*0.55
    fold=(0.62*math.sin(u*1.35+0.7)
          +0.34*math.sin(u*2.6-z*0.35+2.0)
          +0.13*math.sin(u*5.2+z*0.8+4.1))
    # gentle large swell even in calm zone so it is not dead flat
    swell=0.22*math.sin(x*0.45+z*0.30+1.0)
    v.co.y=fold*amp+swell
    # slight drape sag toward bottom-right
    v.co.z=z-0.10*smoothstep(0,6,x)*smoothstep(2,-3,z)
me.update()

# Material
m=bpy.data.materials.new('silk'); m.use_nodes=True; nt=m.node_tree
b=nt.nodes['Principled BSDF']
# #0B3B2E in linear approx, fresnel lift to lighter emerald at grazing
fres=nt.nodes.new('ShaderNodeFresnel'); fres.inputs['IOR'].default_value=1.38
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=0.0; ramp.color_ramp.elements[0].color=(0.003,0.045,0.028,1)   # #0B3B2E-ish
ramp.color_ramp.elements[1].position=1.0; ramp.color_ramp.elements[1].color=(0.10,0.42,0.28,1)
el=ramp.color_ramp.elements.new(0.55); el.color=(0.015,0.22,0.14,1)
el2=ramp.color_ramp.elements.new(0.82); el2.color=(0.06,0.38,0.24,1)
nt.links.new(fres.outputs[0],ramp.inputs[0]); nt.links.new(ramp.outputs[0],b.inputs['Base Color'])
for k,v in [('Sheen Weight',0.9),('Sheen Roughness',0.32),('Specular IOR Level',0.55)]:
    if k in b.inputs: b.inputs[k].default_value=v
if 'Sheen Color' in b.inputs: b.inputs['Sheen Color'].default_value=(0.95,0.80,0.55,1)  # champagne

# Crossed weave: wave X * wave Y + noise -> bump (visible in crop, no single-direction stripes)
tc=nt.nodes.new('ShaderNodeTexCoord')
def wave(direction,scale):
    w=nt.nodes.new('ShaderNodeTexWave'); w.wave_type='BANDS'; w.bands_direction=direction
    w.inputs['Scale'].default_value=scale; w.inputs['Distortion'].default_value=0.4; w.inputs['Detail'].default_value=1.5
    nt.links.new(tc.outputs['Generated'],w.inputs['Vector']); return w
wx=wave('X',160); wy=wave('Y',160)
mul=nt.nodes.new('ShaderNodeMath'); mul.operation='MULTIPLY'
nt.links.new(wx.outputs['Fac'],mul.inputs[0]); nt.links.new(wy.outputs['Fac'],mul.inputs[1])
noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=140; noise.inputs['Detail'].default_value=3
nt.links.new(tc.outputs['Generated'],noise.inputs['Vector'])
mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='FLOAT'; mix.inputs[0].default_value=0.35
nt.links.new(mul.outputs[0],mix.inputs[2]); nt.links.new(noise.outputs['Fac'],mix.inputs[3])
bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.14; bump.inputs['Distance'].default_value=0.012
nt.links.new(mix.outputs[0],bump.inputs['Height']); nt.links.new(bump.outputs[0],b.inputs['Normal'])
# roughness variation .28-.42
rr=nt.nodes.new('ShaderNodeValToRGB')
rr.color_ramp.elements[0].color=(0.28,0.28,0.28,1); rr.color_ramp.elements[1].color=(0.42,0.42,0.42,1)
nt.links.new(noise.outputs['Fac'],rr.inputs[0]); nt.links.new(rr.outputs[0],b.inputs['Roughness'])
cloth.data.materials.append(m)

# backdrop deep emerald-black
bpy.ops.mesh.primitive_plane_add(size=50,location=(0,3,0),rotation=(math.radians(90),0,0))
bd=bpy.context.object
bm=bpy.data.materials.new('bd'); bm.use_nodes=True
bm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.002,0.016,0.011,1)
bm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.95
bd.data.materials.append(bm)

# Raking key: low, far left, grazing across folds; warm. Cool gentle fill right.
area((-7.5,-1.6,1.2),3000,7,(1,0.88,0.70),look=(1.2,0,-0.2),sizey=2.2)
area((6,-4.5,3.5),650,6,(0.85,0.92,0.90),look=(0,0,0))
area((-1,-5,6),1100,5,(1,0.94,0.84),look=(0.5,0,0))  # soft top sheen catcher

# Camera: closer, 70mm, angled from left-above, calm zone left of frame
cd=bpy.data.cameras.new('Cam'); cd.lens=70
cam=bpy.data.objects.new('Cam',cd); sc.collection.objects.link(cam)
cam.location=(-2.6,-7.6,1.55)
look=Vector((0.55,0,-0.15)); d=look-Vector(cam.location)
cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
cd.dof.use_dof=True; cd.dof.aperture_fstop=4.0; cd.dof.focus_distance=d.length
sc.camera=cam

t0=time.time(); os.makedirs(os.path.dirname(outprefix) or '.',exist_ok=True)
sc.render.filepath=outprefix+'.png'; bpy.ops.render.render(write_still=True)
print(f'DONE silk {time.time()-t0:.1f}s -> {outprefix}.png')
