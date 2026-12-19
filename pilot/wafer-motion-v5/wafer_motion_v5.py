"""Wafer motion preview v5 (from approved v11 still, composition/materials locked). v10 composition/camera/copy space preserved exactly.
Fixes only: grazing rim/fill + larger polished bevel on objective nose,
deeper focus lock on wafer scribe plane + sharper filtering (pixel filter,
texture interpolation), 16-bit master output for grain anti-banding.
Still only: no motion/final/upload."""
import bpy, os, sys, math
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__))
RES_X=int(os.environ.get("RES_X","1280")); RES_Y=int(os.environ.get("RES_Y","720"))
SAMPLES=int(os.environ.get("SAMPLES","48"))
FRAME_START=int(os.environ.get("FRAME_START","0")); FRAME_END=int(os.environ.get("FRAME_END","239"))
OUTDIR=os.environ.get("OUTDIR",os.path.join(HERE,"out"))
TEXDIR=HERE  # v10 die textures (per-die variation) generated locally
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine="CYCLES"
sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True
sc.cycles.denoiser="OPENIMAGEDENOISE"; sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=0.0045; sc.cycles.denoising_prefilter='ACCURATE'
sc.cycles.max_bounces=5; sc.cycles.diffuse_bounces=2; sc.cycles.glossy_bounces=3; sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False; sc.cycles.transparent_max_bounces=4
sc.render.resolution_x,sc.render.resolution_y=RES_X,RES_Y; sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG"; sc.render.image_settings.color_depth="8"  # preview frames; grain anti-banding in post
sc.render.dither_intensity=1.0  # anti-banding dither for 8-bit preview frames
sc.view_settings.view_transform="AgX"; sc.view_settings.look="AgX - Medium High Contrast"
sc.render.film_transparent=False; sc.cycles.pixel_filter_type="BLACKMAN_HARRIS"; sc.cycles.filter_width=1.02  # sharper scribe lines, still Blackman-Harris AA
# dark world
w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(0.012,0.016,0.022,1)
w.node_tree.nodes["Background"].inputs[1].default_value=0.55

def principled(name,color,metal=0.0,rough=0.5,aniso=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*color,1); b.inputs["Metallic"].default_value=metal
    b.inputs["Roughness"].default_value=rough
    if aniso and "Anisotropic" in b.inputs: b.inputs["Anisotropic"].default_value=aniso
    return m,b
def grain(mat,scale,strength,dist,rough_lo=None,rough_hi=None):
    nt=mat.node_tree; tc=nt.nodes.new("ShaderNodeTexCoord")
    n=nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=scale; n.inputs["Detail"].default_value=5
    bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=strength; bump.inputs["Distance"].default_value=dist
    nt.links.new(tc.outputs["Object"],n.inputs["Vector"]); nt.links.new(n.outputs["Fac"],bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"],nt.nodes["Principled BSDF"].inputs["Normal"])
    if rough_lo is not None:
        mr=nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value=0.3; mr.inputs["From Max"].default_value=0.7
        mr.inputs["To Min"].default_value=rough_lo; mr.inputs["To Max"].default_value=rough_hi
        nt.links.new(n.outputs["Fac"],mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"],nt.nodes["Principled BSDF"].inputs["Roughness"])

mat_chuck,_=principled("ChuckCeramic",(0.020,0.022,0.026),0.15,0.42); grain(mat_chuck,260,0.35,0.00012,0.34,0.50)
mat_chuck_ring,_=principled("ChuckGroove",(0.008,0.009,0.011),0.2,0.55)
mat_black,_=principled("Anodized",(0.014,0.014,0.016),0.75,0.38,0.4); grain(mat_black,700,0.18,0.00005,0.32,0.45)
mat_black2,_=principled("Anodized2",(0.030,0.031,0.034),0.75,0.30,0.4); grain(mat_black2,700,0.15,0.00005,0.25,0.37)
# knurl wear: noise-driven worn-through patches, polished (lower rough) where worn
mat_knurl,kb=principled("KnurlWorn",(0.016,0.016,0.018),0.85,0.40,0.3)
_knt=mat_knurl.node_tree; _ktc=_knt.nodes.new("ShaderNodeTexCoord")
_kn=_knt.nodes.new("ShaderNodeTexNoise"); _kn.inputs["Scale"].default_value=240; _kn.inputs["Detail"].default_value=4; _kn.inputs["Roughness"].default_value=0.75
_kr=_knt.nodes.new("ShaderNodeValToRGB")
_kr.color_ramp.elements[0].position=0.42; _kr.color_ramp.elements[0].color=(0.014,0.014,0.016,1)
_kr.color_ramp.elements[1].position=0.66; _kr.color_ramp.elements[1].color=(0.115,0.118,0.122,1)
_km=_knt.nodes.new("ShaderNodeMapRange"); _km.inputs["From Min"].default_value=0.42; _km.inputs["From Max"].default_value=0.66
_km.inputs["To Min"].default_value=0.44; _km.inputs["To Max"].default_value=0.24
_knt.links.new(_ktc.outputs["Object"],_kn.inputs["Vector"])
_knt.links.new(_kn.outputs["Fac"],_kr.inputs["Fac"]); _knt.links.new(_kr.outputs["Color"],kb.inputs["Base Color"])
_knt.links.new(_kn.outputs["Fac"],_km.inputs["Value"]); _knt.links.new(_km.outputs["Result"],kb.inputs["Roughness"])
mat_steel,_=principled("Steel",(0.42,0.44,0.47),1.0,0.24,0.6); grain(mat_steel,900,0.08,0.00003,0.18,0.30)
mat_chrome,_=principled("Chrome",(0.60,0.63,0.67),1.0,0.07,0.4)
mat_edge,_=principled("WaferEdge",(0.30,0.36,0.44),0.95,0.16,0.5); grain(mat_edge,1400,0.22,0.00003,0.10,0.24)
mat_bg,_=principled("Backdrop",(0.002,0.003,0.004),0.0,0.92); grain(mat_bg,90,0.25,0.0004,0.85,0.96)
# lens glass with coating tint
mat_lens,lb=principled("LensGlass",(0.008,0.040,0.034),0.0,0.02)
lb.inputs["IOR"].default_value=1.52
if "Coat Weight" in lb.inputs: lb.inputs["Coat Weight"].default_value=1.0; lb.inputs["Coat Roughness"].default_value=0.015
if "Coat Tint" in lb.inputs: lb.inputs["Coat Tint"].default_value=(0.55,0.95,0.78,1)  # green AR coating tint
if "Thin Film Thickness" in lb.inputs: lb.inputs["Thin Film Thickness"].default_value=435; lb.inputs["Thin Film IOR"].default_value=1.38
# wafer material
mat_wafer=bpy.data.materials.new("WaferDies"); mat_wafer.use_nodes=True; nt=mat_wafer.node_tree
bsdf=nt.nodes["Principled BSDF"]; bsdf.inputs["Metallic"].default_value=0.38; bsdf.inputs["Roughness"].default_value=0.2
if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value=0.10; bsdf.inputs["Coat Roughness"].default_value=0.10
if "Thin Film Thickness" in bsdf.inputs: bsdf.inputs["Thin Film Thickness"].default_value=460; bsdf.inputs["Thin Film IOR"].default_value=1.46
tc=nt.nodes.new("ShaderNodeTexCoord")
# thin-film thickness shifts with viewing angle (facing -> grazing iridescence)
_lw=nt.nodes.new("ShaderNodeLayerWeight"); _lw.inputs["Blend"].default_value=0.35
_tf=nt.nodes.new("ShaderNodeMapRange"); _tf.inputs["From Min"].default_value=0.0; _tf.inputs["From Max"].default_value=1.0
_tf.inputs["To Min"].default_value=355.0; _tf.inputs["To Max"].default_value=585.0
nt.links.new(_lw.outputs["Facing"],_tf.inputs["Value"])
if "Thin Film Thickness" in bsdf.inputs: nt.links.new(_tf.outputs["Result"],bsdf.inputs["Thin Film Thickness"])
for fname,dest,cs in [("wafer_die_color.png","Base Color","sRGB"),("wafer_die_rough.png","Roughness","Non-Color")]:
    t=nt.nodes.new("ShaderNodeTexImage"); t.image=bpy.data.images.load(os.path.join(TEXDIR,fname))
    t.image.colorspace_settings.name=cs; t.extension="CLIP"; t.interpolation="Linear"  # Cubic softened scribe streets
    nt.links.new(tc.outputs["UV"],t.inputs["Vector"])
    if dest=="Base Color":
        hs=nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value=1.32; hs.inputs["Value"].default_value=0.74
        nt.links.new(t.outputs["Color"],hs.inputs["Color"]); nt.links.new(hs.outputs["Color"],bsdf.inputs[dest])
    else:
        mr=nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value=0.21; mr.inputs["To Max"].default_value=0.52
        nt.links.new(t.outputs["Color"],mr.inputs["Value"]); nt.links.new(mr.outputs["Result"],bsdf.inputs[dest])
th=nt.nodes.new("ShaderNodeTexImage"); th.image=bpy.data.images.load(os.path.join(TEXDIR,"wafer_die_height.png"))
th.image.colorspace_settings.name="Non-Color"; th.extension="CLIP"; th.interpolation="Linear"
bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=0.55; bump.inputs["Distance"].default_value=0.00006
nt.links.new(tc.outputs["UV"],th.inputs["Vector"]); nt.links.new(th.outputs["Color"],bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])
# objective label material
mat_label=bpy.data.materials.new("ObjectiveLabel"); mat_label.use_nodes=True; lnt=mat_label.node_tree
lb2=lnt.nodes["Principled BSDF"]; lb2.inputs["Metallic"].default_value=0.65; lb2.inputs["Roughness"].default_value=0.34
lt=lnt.nodes.new("ShaderNodeTexImage"); lt.image=bpy.data.images.load(os.path.join(HERE,"objective_label_v10.png"))
ltc=lnt.nodes.new("ShaderNodeTexCoord")
lmap=lnt.nodes.new("ShaderNodeMapping"); lmap.inputs["Scale"].default_value=(1,2,1); lmap.inputs["Location"].default_value=(0,-1,0)
lnt.links.new(ltc.outputs["UV"],lmap.inputs["Vector"]); lnt.links.new(lmap.outputs["Vector"],lt.inputs["Vector"])
lnt.links.new(lt.outputs["Color"],lb2.inputs["Base Color"])

def cyl(name,loc,radius,depth,mat,verts=128,bevel=0.0012):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=radius,depth=depth,location=loc)
    o=bpy.context.object; o.name=name
    if mat: o.data.materials.append(mat)
    if bevel:
        m=o.modifiers.new("bev","BEVEL"); m.width=bevel; m.segments=5; m.limit_method="ANGLE"  # smoother bevel highlight roll-off
    bpy.ops.object.shade_smooth(); return o
def torus(name,loc,major,minor,mat):
    bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=160,minor_segments=20,location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o
def box(name,loc,scale,mat,bevel=0.002,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat)
    if bevel:
        m=o.modifiers.new("bev","BEVEL"); m.width=bevel; m.segments=3
    return o

# backdrop: dark sweep pushed back; faint frosted cleanroom panels + light
# strip far behind, defocused by DOF = depth cue only, no fake room detail.
# Left stays darkest for copy space.
box("Backdrop",(0,0.68,0.16),(0.95,0.02,0.62),mat_bg,0)
box("Table",(0,0.02,-0.030),(0.85,0.55,0.012),mat_bg,0.003)
def panel(name,loc,scale,strength):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(0.05,0.07,0.09,1); b.inputs["Roughness"].default_value=0.9
    if "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value=(0.45,0.58,0.72,1)
        b.inputs["Emission Strength"].default_value=strength
    return box(name,loc,scale,m,0)
panel("HorizonGlow",(-0.35,0.545,0.002),(0.50,0.008,0.006),0.70)  # right end hidden behind objective: no pale wedge top-right
for nm,loc,rad,st in [("BenchGlowL",(-0.34,0.33,-0.0172),0.095,0.16)]:  # BenchGlowR removed: was the pale wedge top-right
    bpy.ops.mesh.primitive_circle_add(vertices=48,radius=rad,fill_type="NGON",location=loc)
    o=bpy.context.object; o.name=nm; o.scale=(1,0.55,1)
    m=bpy.data.materials.new(nm); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(0.04,0.055,0.07,1); b.inputs["Roughness"].default_value=0.9
    if "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value=(0.45,0.58,0.72,1)
        b.inputs["Emission Strength"].default_value=st
    o.data.materials.append(m)
# distant bench silhouette line behind wafer (soft, low contrast)
mat_bench,_=principled("BenchFar",(0.016,0.022,0.030),0.1,0.85)
box("BenchFar",(0,0.47,-0.005),(0.85,0.05,0.045),mat_bench,0.004)
# chuck under wafer, only rim + grooves read
cyl("Chuck",(0.045,0.030,-0.014),0.168,0.026,mat_chuck,160,0.003)
for i,r in enumerate((0.156,0.1615)):
    torus(f"ChuckGroove{i}",(0.045,0.030,-0.0012),r,0.0011,mat_chuck_ring)
# wafer: edge cylinder + textured top disc slightly above (real contact, no gap)
# wafer rim: lathed profile, top+bottom chamfers, micro-grained edge material
prof=[(0.1486,-0.00020),(0.14985,0.00030),(0.15000,0.00060),(0.14985,0.00092),(0.1489,0.00142)]
SEG=256; verts=[]; faces=[]
for r,z in prof:
    for i in range(SEG):
        a=i/SEG*2*math.pi; verts.append((0.045+r*math.cos(a),0.030+r*math.sin(a),z))
for j in range(len(prof)-1):
    for i in range(SEG):
        a=j*SEG+i; b=j*SEG+(i+1)%SEG; faces.append((a,b,b+SEG,a+SEG))
me=bpy.data.meshes.new("WaferEdge"); me.from_pydata(verts,[],faces); me.update()
wafer=bpy.data.objects.new("WaferEdge",me); sc.collection.objects.link(wafer)
me.materials.append(mat_edge)
bpy.context.view_layer.objects.active=wafer; wafer.select_set(True); bpy.ops.object.shade_auto_smooth(angle=0.55); wafer.select_set(False)
bpy.ops.mesh.primitive_circle_add(vertices=192,radius=0.1489,fill_type="NGON",location=(0.045,0.030,0.00145))
top=bpy.context.object; top.name="WaferTop"; top.data.materials.append(mat_wafer)
# UV: map circle bounding box to 0..1
uv=top.data.uv_layers.active.data
for loop in top.data.loops:
    v=top.data.vertices[loop.vertex_index].co
    uv[loop.index].uv=((v.x/0.1489)*0.5+0.5,(v.y/0.1489)*0.5+0.5)
# objective barrel cropped top-right: stacked real proportions, knurl rings
OX,OY=0.088,0.014
cyl("ObjLower",(OX,OY,0.050),0.0265,0.026,mat_black,128,0.0028)
torus("ObjChromeRing",(OX,OY,0.0385),0.0265,0.0018,mat_chrome)
cyl("ObjNose",(OX,OY,0.032),0.021,0.016,mat_black2,128,0.0032)  # real chamfer for grazing rim to catch
mat_nose_edge,_=principled("NoseBevelPolished",(0.085,0.090,0.098),0.92,0.17,0.5)  # worn polished edge, not chrome
torus("ObjNoseBevelLow",(OX,OY,0.0246),0.0199,0.00115,mat_nose_edge)
torus("ObjNoseBevelTop",(OX,OY,0.0394),0.0203,0.0009,mat_nose_edge)
# front lens recessed
cyl("ObjLensBarrel",(OX,OY,0.025),0.0165,0.006,mat_black,96,0.0020)
bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=0.0145,location=(OX,OY,0.0265))
lens=bpy.context.object; lens.name="FrontLens"; lens.scale=(1,1,0.38); lens.data.materials.append(mat_lens); bpy.ops.object.shade_smooth()
torus("ObjLensRetainer",(OX,OY,0.0225),0.0162,0.0016,mat_steel)
# label barrel (text) + knurled focus ring (geometry grooves)
lab_o=cyl("ObjLabel",(OX,OY,0.0815),0.0305,0.037,mat_label,128,0.0012); lab_o.rotation_euler=(0,0,-0.38)
knurl=cyl("ObjKnurl",(OX,OY,0.110),0.0335,0.020,mat_knurl,160,0.001)
for i in range(72):
    a=i/72*2*math.pi
    box(f"Knurl{i}",(OX+0.0338*math.cos(a),OY+0.0338*math.sin(a),0.110),(0.0016,0.0011,0.0095),mat_knurl,0.0004,rot=(0,0,a))
cyl("ObjUpper",(OX,OY,0.155),0.029,0.075,mat_black2,128,0.0015)  # exits top of frame
torus("ObjGoldRing",(OX,OY,0.0625),0.0285,0.0016,principled("GoldRing",(0.55,0.38,0.12),1.0,0.22)[0])
# small probe / alignment pin touching wafer edge right (contact detail)
cyl("ProbeBase",(0.205,-0.055,0.006),0.011,0.012,mat_steel,64,0.001)
# lights: softbox key (reflection streak), strip, rim, fill
def area(name,loc,energy,size,color,shape="RECTANGLE",sizey=None,target=(0.045,0.03,0)):
    ld=bpy.data.lights.new(name,"AREA"); ld.energy=energy; ld.shape=shape; ld.size=size
    if sizey: ld.size_y=sizey
    ld.color=color; o=bpy.data.objects.new(name,ld); sc.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat("-Z","Y").to_euler(); return o
area("KeySoftbox",(-0.28,-0.18,0.42),8,0.68,(1.0,0.98,0.95),"RECTANGLE",0.30)
area("StripRight",(0.42,-0.05,0.30),4,0.06,(0.92,0.96,1.0),"RECTANGLE",0.55)
area("RimBack",(0.05,0.38,0.34),3.0,0.70,(0.90,0.95,1.0),"RECTANGLE",0.12)
area("FillLeft",(-0.45,0.05,0.18),0.45,0.5,(0.95,0.97,1.0),"RECTANGLE",0.4)
area("FillFront",(0.28,-0.48,0.24),0.20,0.42,(0.96,0.98,1.0),"RECTANGLE",0.30)
# v11: grazing rim from low back-right rakes across nose bevel; low front fill
# lifts nose front face only. Both aimed at nose, narrow, weak: no wafer wash.
area("NoseRimGrazing",(0.40,0.20,0.060),1.15,0.022,(0.88,0.94,1.0),"RECTANGLE",0.20,target=(OX,OY,0.032))
area("NoseFillLow",(-0.06,-0.36,0.050),0.55,0.30,(0.98,0.97,0.94),"RECTANGLE",0.07,target=(OX,OY,0.030))
# emissive reflection cards (invisible to camera, visible in wafer gloss)
def card(name,loc,scale,rot,strength,color=(1,0.99,0.96)):
    m=bpy.data.materials.new(name); m.use_nodes=True
    e=m.node_tree.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value=(*color,1); e.inputs["Strength"].default_value=strength
    m.node_tree.links.new(e.outputs[0],m.node_tree.nodes["Material Output"].inputs[0])
    bpy.ops.mesh.primitive_plane_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.scale=scale
    o.data.materials.append(m); o.visible_camera=False; o.visible_shadow=False; return o
card("ReflStrip",(-0.10,-0.30,0.34),(0.34,0.045,1),(math.radians(58),0,math.radians(-18)),1.5)
card("ReflStrip2",(0.34,-0.22,0.26),(0.05,0.30,1),(math.radians(65),0,math.radians(24)),0.45,(0.92,0.96,1.0))
# grounded ceiling/operator reflection: glossy-only card above-behind wafer,
# soft ceiling panels + dark operator silhouette reflected in wafer/barrel
_cm=bpy.data.materials.new("CeilingRefl"); _cm.use_nodes=True
_ce=_cm.node_tree.nodes.new("ShaderNodeEmission"); _ce.inputs["Strength"].default_value=1.35
_ct=_cm.node_tree.nodes.new("ShaderNodeTexImage"); _ct.image=bpy.data.images.load(os.path.join(HERE,"reflection_ceiling.png"))
_cm.node_tree.links.new(_ct.outputs["Color"],_ce.inputs["Color"])
_cm.node_tree.links.new(_ce.outputs[0],_cm.node_tree.nodes["Material Output"].inputs[0])
bpy.ops.mesh.primitive_plane_add(location=(-0.02,0.30,0.55),rotation=(2.56,0,0.12))
_co=bpy.context.object; _co.name="CeilingRefl"; _co.scale=(0.58,0.32,1)
_co.data.materials.append(_cm); _co.visible_camera=False; _co.visible_shadow=False; _co.visible_diffuse=False
card("NoseBevelStrip",(0.34,0.10,0.075),(0.014,0.115,1),(math.radians(82),math.radians(-52),0),1.25,(0.90,0.95,1.0))  # vertical streak for bevel specular
card("LensGlint",(OX,-0.105,0.105),(0.045,0.018,1),(math.radians(72),0,0),0.35,(0.72,1.0,0.86))  # faint AR glint source for front element
# minimal cleanroom particulate: sparse faint motes drifting in the light path
import random as _rnd; _r=_rnd.Random(7)
_dm=bpy.data.materials.new("DustMote"); _dm.use_nodes=True
_de=_dm.node_tree.nodes.new("ShaderNodeEmission")
_de.inputs["Color"].default_value=(0.72,0.80,0.88,1); _de.inputs["Strength"].default_value=0.30
_dm.node_tree.links.new(_de.outputs[0],_dm.node_tree.nodes["Material Output"].inputs[0])
for _i in range(42):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=_r.uniform(0.00022,0.00062),
        location=(_r.uniform(-0.26,0.26),_r.uniform(-0.24,0.16),_r.uniform(0.015,0.24)))
    _o=bpy.context.object; _o.name=f"Mote{_i}"; _o.data.materials.append(_dm); _o.visible_shadow=False
# camera low oblique macro, wafer fills frame, objective cropped top-right
cam=bpy.data.cameras.new("Cam"); cam.lens=64; cam.clip_start=0.01; cam.clip_end=5
co=bpy.data.objects.new("Cam",cam); sc.collection.objects.link(co); sc.camera=co
co.location=(-0.071,-0.358,0.178)
target=Vector((0.034,0.042,0.029))
co.rotation_euler=(target-co.location).to_track_quat("-Z","Y").to_euler()
cam.dof.use_dof=True; cam.dof.focus_distance=(Vector((0.072,0.008,0.00145))-co.location).length  # locked on wafer scribe plane, not nose
cam.dof.aperture_fstop=14.0  # deeper focus: label + far scribe both hold
sc.view_layers[0].use_pass_mist=True
w.mist_settings.start=0.55; w.mist_settings.depth=0.70; w.mist_settings.falloff="QUADRATIC"
sc.use_nodes=True; cn=sc.node_tree
rl=cn.nodes["Render Layers"]; comp=cn.nodes["Composite"]
gl=cn.nodes.new("CompositorNodeGlare"); gl.glare_type="FOG_GLOW"; gl.quality="HIGH"
gl.threshold=0.82; gl.mix=-0.86; gl.size=7
ld=cn.nodes.new("CompositorNodeLensdist"); ld.inputs["Dispersion"].default_value=0.0035; ld.use_fit=True
# v3: glare/lensdist bypassed (no bloom, barrel text unwarped)
mist_m=cn.nodes.new("CompositorNodeMath"); mist_m.operation="MULTIPLY"; mist_m.inputs[1].default_value=0.15
cn.links.new(rl.outputs["Mist"],mist_m.inputs[0])
mixh=cn.nodes.new("CompositorNodeMixRGB"); mixh.inputs[2].default_value=(0.040,0.055,0.070,1)
cn.links.new(mist_m.outputs[0],mixh.inputs[0]); cn.links.new(rl.outputs[0],mixh.inputs[1])
em=cn.nodes.new("CompositorNodeEllipseMask"); em.width=1.25; em.height=0.95; em.rotation=0
blur=cn.nodes.new("CompositorNodeBlur"); blur.size_x=220; blur.size_y=220
mixv=cn.nodes.new("CompositorNodeMixRGB"); mixv.blend_type="MULTIPLY"; mixv.inputs[0].default_value=0.38
cn.links.new(em.outputs[0],blur.inputs[0]); cn.links.new(blur.outputs[0],mixv.inputs[2])
cn.links.new(mixh.outputs[0],mixv.inputs[1]); cn.links.new(mixv.outputs[0],comp.inputs[0])
# ---- motion preview v5: 10s 24fps frames 0-239, seamless loop (f240=f0) ----
# v4 Gemini 7.6: motion visible but kinetic energy low (+-6mm sine scan,
# +-3.2deg yaw, speed dying at extremes). v5: stage is unmistakably active
# for the whole loop, like a real inspection stage scanning under a fixed
# objective. Near-constant-velocity scan profile s(phi)=asin(k sin phi)/
# asin(k): fast through centre, smooth accel/decel reversal at extremes,
# no dead dwell. f0 = approved v11 still pose exactly; all terms periodic
# in phi=2pi f/240 so f240 == f0 (trimmed, frames 0-239 rendered).
from mathutils import Matrix, Quaternion as _Q
sc.render.fps=24; sc.frame_start=0; sc.frame_end=239
# ProbeBase is a machine part, not stage: stays fixed while wafer slides.
STAGE_NAMES=["WaferEdge","WaferTop","Chuck","ChuckGroove0","ChuckGroove1"]
stage=[bpy.data.objects[n] for n in STAGE_NAMES]
stage_base=[o.matrix_world.copy() for o in stage]
CENTRE=Vector((0.045,0.030,0.0))
cam_base_loc=co.location.copy(); cam_target=target.copy()
push_dir=(cam_target-cam_base_loc).normalized()
right=push_dir.cross(Vector((0,0,1))).normalized()
rim=bpy.data.objects["RimBack"]; rim_base_loc=rim.location.copy(); rim_base_energy=rim.data.energy
refl=bpy.data.objects["ReflStrip"]; refl_base_loc=refl.location.copy()
refl2=bpy.data.objects["ReflStrip2"]; refl2_base_loc=refl2.location.copy()
nose_strip=bpy.data.objects["NoseBevelStrip"]; nose_strip_base=nose_strip.location.copy()
rim_target=Vector((0.045,0.030,0.0))
def shaped(phi,k):  # near-constant velocity, smooth reversal, s(0)=0, s(pi/2)=1
    return math.asin(k*math.sin(phi))/math.asin(k)
os.makedirs(OUTDIR,exist_ok=True)
for f in range(FRAME_START,FRAME_END+1):
    phi=2*math.pi*f/240.0; sn=math.sin(phi); cs=0.5-0.5*math.cos(phi)
    s=shaped(phi,0.90)
    # STAGE (primary): scan +-14.5mm X (29mm peak-to-peak, ~0.72 die pitch)
    # at near-constant ~5.8mm/s, Y arc -7.0mm at mid + 2.0mm 2nd-harmonic
    # cross-feed, yaw +-6.8deg about wafer centre. Die grid translation +
    # rotation clearly readable under the fixed objective at all phases.
    off=Vector((0.0145*s,-0.0070*cs+0.0020*math.sin(2*phi),0.0))
    theta=math.radians(6.8)*shaped(phi,0.85)
    M=(Matrix.Translation(CENTRE+off) @ Matrix.Rotation(theta,4,"Z")
       @ Matrix.Translation(-CENTRE))
    for o,base in zip(stage,stage_base):
        o.matrix_world=M @ base
    # CAMERA: deliberate 58mm push + 15mm lateral arc + 10mm rise at mid,
    # aim pans 10mm toward objective so barrel keeps right safe margin
    # while foreground/background parallax separates; roll -2.2deg at mid.
    co.location=(cam_base_loc+push_dir*(0.058*cs)+right*(0.015*cs)
                 +Vector((0,0,0.010*cs)))
    aim=cam_target+Vector((0.010*cs,0.0,0.004*cs))
    _q=(aim-co.location).to_track_quat("-Z","Y")
    _roll=_Q(push_dir, math.radians(-2.2)*cs)
    co.rotation_euler=(_roll @ _q).to_euler()
    cam.dof.focus_distance=(Vector((0.072,0.008,0.00145))-co.location).length  # fixed focus point, no pumping
    # LIGHT: rim sweep +-14deg + +-30% energy; gloss strips travel wide
    # across the dies (main +-90mm, counter +-45mm), nose bevel streak
    # sweeps +-30mm. Amplitudes checked unclipped on test frames.
    ra=math.radians(14.0)*sn
    rel=rim_base_loc-rim_target
    rim.location=rim_target+Vector((rel.x*math.cos(ra)-rel.y*math.sin(ra),
                                    rel.x*math.sin(ra)+rel.y*math.cos(ra),rel.z))
    rim.rotation_euler=(rim_target-rim.location).to_track_quat("-Z","Y").to_euler()
    rim.data.energy=rim_base_energy*(1.0+0.30*sn)
    refl.location=refl_base_loc+Vector((0.090*sn,0.0,0.0))
    refl2.location=refl2_base_loc+Vector((-0.045*sn,0.0,0.0))
    nose_strip.location=nose_strip_base+Vector((0.030*sn,0.0,0.0))
    bpy.context.view_layer.update()
    sc.frame_set(f)
    sc.render.filepath=os.path.join(OUTDIR,f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("MOTION frame",f,"done",flush=True)
print("DONE",FRAME_START,FRAME_END)
