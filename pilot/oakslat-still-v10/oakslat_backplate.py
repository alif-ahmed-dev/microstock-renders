import bpy,os,math,random,urllib.request
random.seed(7); BASE=os.path.dirname(os.path.abspath(__file__)); A=os.path.join(BASE,'assets'); os.makedirs(A,exist_ok=True)
def dl(u,p):
 if os.path.exists(p) and os.path.getsize(p)>1000:return
 req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'})
 with urllib.request.urlopen(req,timeout=120) as r,open(p,'wb') as f:f.write(r.read())
for tex in ('oak_veneer_03','oak_veneer_05'):
 for suf in ('diff','rough','nor_gl'):
  fn=f'{tex}_{suf}_2k.jpg'; dl(f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{tex}/{fn}',os.path.join(A,fn))
dl('https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/anniversary_lounge_4k.hdr',os.path.join(A,'anniversary_lounge_4k.hdr'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.use_denoising=True; sc.render.resolution_x=1280; sc.render.resolution_y=720
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.15
def img(n,s=True):
 im=bpy.data.images.load(os.path.join(A,n)); im.colorspace_settings.name='sRGB' if s else 'Non-Color'; return im
def oakmat(i):
 m=bpy.data.materials.new(f'oak{i}');m.use_nodes=True;nd=m.node_tree.nodes;lk=m.node_tree.links;b=nd['Principled BSDF']
 tc=nd.new('ShaderNodeTexCoord');mp=nd.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(random.uniform(2,3.5),random.uniform(.3,.5),1);mp.inputs['Location'].default_value=(random.uniform(0,5),random.uniform(0,5),0);lk.new(tc.outputs['UV'],mp.inputs['Vector'])
 tex=random.choice(['oak_veneer_03','oak_veneer_05'])
 for suf,srgb,inp in [('diff',True,'Base Color'),('rough',False,'Roughness'),('nor_gl',False,None)]:
  t=nd.new('ShaderNodeTexImage');t.image=img(f'{tex}_{suf}_2k.jpg',srgb);t.extension='REPEAT';lk.new(mp.outputs['Vector'],t.inputs['Vector'])
  if inp=='Base Color':
   mx=nd.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs['Factor'].default_value=1;mx.inputs['B'].default_value=(.30,.19,.10,1);lk.new(t.outputs['Color'],mx.inputs['A']);lk.new(mx.outputs['Result'],b.inputs[inp])
  elif inp:lk.new(t.outputs['Color'],b.inputs[inp])
  else:
   nm=nd.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.35;lk.new(t.outputs['Color'],nm.inputs['Color']);lk.new(nm.outputs['Normal'],b.inputs['Normal'])
 return m
mats=[oakmat(i) for i in range(24)]
for m in mats:
 b=m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value=.18
def box(loc,dims,mat):
 bpy.ops.mesh.primitive_cube_add(location=loc);o=bpy.context.object;o.dimensions=dims;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 mod=o.modifiers.new('bev','BEVEL');mod.width=.0015;mod.segments=2;o.data.materials.append(mat);return o
# felt backing + slats on wall plane y=0, camera at y=-4
dark=bpy.data.materials.new('felt');dark.use_nodes=True;dark.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.04,.035,.03,1);dark.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1
box((.35,.02,1.62),(1.9,.04,2.25),dark)
x=-.58;i=0
while x<1.28:
 w=random.uniform(.038,.047);box((x+w/2,-.035,1.62),(w,.035,2.21),random.choice(mats));x+=w+random.uniform(.016,.025);i+=1
# world backplate
w=bpy.data.worlds.new('W');sc.world=w;w.use_nodes=True;nd=w.node_tree.nodes;lk=w.node_tree.links;bg=nd['Background']
env=nd.new('ShaderNodeTexEnvironment');env.image=img('anniversary_lounge_4k.hdr');tc=nd.new('ShaderNodeTexCoord');mp=nd.new('ShaderNodeMapping')
lk.new(tc.outputs['Generated'],mp.inputs['Vector']);lk.new(mp.outputs['Vector'],env.inputs['Vector']);bg2=nd.new('ShaderNodeBackground');bg2.inputs['Strength'].default_value=.06;lk.new(env.outputs['Color'],bg2.inputs['Color']);lk.new(env.outputs['Color'],bg.inputs['Color']);bg.inputs['Strength'].default_value=.55
lp=nd.new('ShaderNodeLightPath');mixs=nd.new('ShaderNodeMixShader');lk.new(lp.outputs['Is Camera Ray'],mixs.inputs['Fac']);lk.new(bg2.outputs['Background'],mixs.inputs[1]);lk.new(bg.outputs['Background'],mixs.inputs[2]);lk.new(mixs.outputs['Shader'],nd['World Output'].inputs['Surface'])
# sun from window
ld=bpy.data.lights.new('sun','SUN');ld.energy=.35;ld.color=(1,.88,.72);ld.angle=math.radians(4);sun=bpy.data.objects.new('sun',ld);sc.collection.objects.link(sun);sun.rotation_euler=(math.radians(62),0,math.radians(-48))
camd=bpy.data.cameras.new('cam');cam=bpy.data.objects.new('cam',camd);sc.collection.objects.link(cam);sc.camera=cam;cam.location=(0,-4.15,1.55);cam.rotation_euler=(math.radians(90),0,0);camd.lens=30
out=os.environ.get('OUTDIR','out');os.makedirs(out,exist_ok=True)
for yaw in [int(v) for v in os.environ.get('YAWS','0').split(',')]:
 mp.inputs['Rotation'].default_value=(0,0,math.radians(yaw));sc.render.filepath=os.path.join(out,f'yaw{yaw}.png');bpy.ops.render.render(write_still=True);print('DONE',yaw,flush=True)
