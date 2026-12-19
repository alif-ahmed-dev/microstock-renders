"""Wafer motion preview v6 REALISM REBUILD (Alif: v5 looked like a model).
Not a retime: real inspection station context (XY stage plate+rails+screws,
vacuum chuck+grip pins, nosepiece turret+2nd objective+housing+column+cable,
lab wall/monitor/cassette/ceiling panel blurred behind), CC0 Poly Haven
vintage_measuring_lab 2k HDRI for natural light/reflections (camera ray sees
dark lab geometry), wear/dust/scratches/blotch/edge-exclusion on wafer,
desaturated dies, worn metals, epi spot pool under objective, f/8 DOF,
motion blur shutter 0.35 via keyframes, grain in post.
Timing: stage trapezoidal-velocity scan f0->f106 peak, f106-120 dwell
(14f, damped settle), f120-240 symmetric return; peak +18mm X, -5mm Y,
yaw +3.8deg about wafer centre. Objective barrel LOCKED 0.00m in scene
(never keyframed, asserted). Camera axial push 65mm toward objective,
rock -1.1deg peak, no lateral/rise/aim-pan. Rim sheen sweep +-3deg.
1280x720 24fps frames 0-239, f240==f0 measured. Preview only."""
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
wn=w.node_tree
_bg=wn.nodes["Background"]; _bg.inputs[1].default_value=1.30
_env=wn.nodes.new("ShaderNodeTexEnvironment")
_hp=os.path.join(HERE,"lab_2k.hdr")
if os.path.exists(_hp): _env.image=bpy.data.images.load(_hp)
_etc=wn.nodes.new("ShaderNodeTexCoord"); _emap=wn.nodes.new("ShaderNodeMapping")
_emap.inputs["Rotation"].default_value=(0,0,-0.7)
wn.links.new(_etc.outputs["Generated"],_emap.inputs["Vector"])
wn.links.new(_emap.outputs["Vector"],_env.inputs["Vector"])
wn.links.new(_env.outputs["Color"],_bg.inputs[0])
_bg2=wn.nodes.new("ShaderNodeBackground")
_bg2.inputs[0].default_value=(0.010,0.014,0.019,1); _bg2.inputs[1].default_value=1.0
_lp=wn.nodes.new("ShaderNodeLightPath"); _mx=wn.nodes.new("ShaderNodeMixShader")
wn.links.new(_lp.outputs["Is Camera Ray"],_mx.inputs[0])
wn.links.new(_bg.outputs[0],_mx.inputs[1]); wn.links.new(_bg2.outputs[0],_mx.inputs[2])
wn.links.new(_mx.outputs[0],wn.nodes["World Output"].inputs[0])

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

mat_chuck,_=principled("ChuckCeramic",(0.055,0.060,0.068),0.15,0.46); grain(mat_chuck,260,0.35,0.00012,0.34,0.50)
mat_chuck_ring,_=principled("ChuckGroove",(0.008,0.009,0.011),0.2,0.55)
mat_black,_=principled("Anodized",(0.030,0.031,0.034),0.70,0.44,0.4); grain(mat_black,700,0.22,0.00006,0.36,0.52)
mat_black2,_=principled("Anodized2",(0.048,0.050,0.054),0.70,0.38,0.4); grain(mat_black2,700,0.20,0.00006,0.30,0.46)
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
mat_steel,_=principled("Steel",(0.38,0.40,0.43),1.0,0.33,0.6); grain(mat_steel,900,0.12,0.00004,0.24,0.42)
mat_chrome,_=principled("Chrome",(0.44,0.47,0.50),1.0,0.32,0.4); grain(mat_chrome,800,0.16,0.00005,0.23,0.42)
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
bsdf=nt.nodes["Principled BSDF"]; bsdf.inputs["Metallic"].default_value=0.64; bsdf.inputs["Roughness"].default_value=0.16
if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value=0.35; bsdf.inputs["Coat Roughness"].default_value=0.06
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
        hs=nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value=0.96; hs.inputs["Value"].default_value=1.08
        nt.links.new(t.outputs["Color"],hs.inputs["Color"]); nt.links.new(hs.outputs["Color"],bsdf.inputs[dest])
    else:
        mr=nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value=0.16; mr.inputs["To Max"].default_value=0.38
        nt.links.new(t.outputs["Color"],mr.inputs["Value"]); nt.links.new(mr.outputs["Result"],bsdf.inputs[dest])
th=nt.nodes.new("ShaderNodeTexImage"); th.image=bpy.data.images.load(os.path.join(TEXDIR,"wafer_die_height.png"))
th.image.colorspace_settings.name="Non-Color"; th.extension="CLIP"; th.interpolation="Linear"
bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=0.55; bump.inputs["Distance"].default_value=0.00006
nt.links.new(tc.outputs["UV"],th.inputs["Vector"]); nt.links.new(th.outputs["Color"],bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])
# wafer imperfections: process blotch, edge exclusion, dust specks, scratches
# (mixed into base colour after hue/sat node output reroute)
_hs=[n for n in nt.nodes if n.bl_idname=="ShaderNodeHueSaturation"][0]
for _l in list(_hs.outputs[0].links): nt.links.remove(_l)
_mixb=nt.nodes.new("ShaderNodeMixRGB"); _mixb.blend_type="MULTIPLY"; _mixb.inputs[0].default_value=0.46
_bn=nt.nodes.new("ShaderNodeTexNoise"); _bn.inputs["Scale"].default_value=2.6; _bn.inputs["Detail"].default_value=4; _bn.inputs["Roughness"].default_value=0.8
nt.links.new(tc.outputs["Object"],_bn.inputs["Vector"])
_br=nt.nodes.new("ShaderNodeValToRGB")
_br.color_ramp.elements[0].position=0.25; _br.color_ramp.elements[0].color=(0.62,0.72,1.0,1)
_br.color_ramp.elements[1].position=0.75; _br.color_ramp.elements[1].color=(1.12,0.98,0.78,1)
nt.links.new(_bn.outputs["Fac"],_br.inputs["Fac"])
nt.links.new(_hs.outputs[0],_mixb.inputs[1]); nt.links.new(_br.outputs[0],_mixb.inputs[2])
# edge exclusion: bare silicon ring near rim (UV radius)
_vm=nt.nodes.new("ShaderNodeVectorMath"); _vm.operation="DISTANCE"; _vm.inputs[1].default_value=(0.5,0.5,0)
nt.links.new(tc.outputs["UV"],_vm.inputs[0])
_emr=nt.nodes.new("ShaderNodeMapRange"); _emr.inputs["From Min"].default_value=0.452; _emr.inputs["From Max"].default_value=0.492
_emr.inputs["To Min"].default_value=0.0; _emr.inputs["To Max"].default_value=1.0
nt.links.new(_vm.outputs["Value"],_emr.inputs["Value"])
_mixe=nt.nodes.new("ShaderNodeMixRGB"); _mixe.inputs[2].default_value=(0.16,0.20,0.26,1)
nt.links.new(_emr.outputs["Result"],_mixe.inputs[0]); nt.links.new(_mixb.outputs[0],_mixe.inputs[1])
# dust specks: voronoi cell centres -> tiny dark dots
_vor=nt.nodes.new("ShaderNodeTexVoronoi"); _vor.inputs["Scale"].default_value=650
nt.links.new(tc.outputs["Object"],_vor.inputs["Vector"])
_vmr=nt.nodes.new("ShaderNodeMapRange"); _vmr.inputs["From Min"].default_value=0.0; _vmr.inputs["From Max"].default_value=0.012
_vmr.inputs["To Min"].default_value=0.55; _vmr.inputs["To Max"].default_value=0.0
nt.links.new(_vor.outputs["Distance"],_vmr.inputs["Value"])
_mixd=nt.nodes.new("ShaderNodeMixRGB"); _mixd.inputs[2].default_value=(0.05,0.05,0.055,1)
nt.links.new(_vmr.outputs["Result"],_mixd.inputs[0]); nt.links.new(_mixe.outputs[0],_mixd.inputs[1])
nt.links.new(_mixd.outputs[0],bsdf.inputs["Base Color"])
# objective label material
mat_label=bpy.data.materials.new("ObjectiveLabel"); mat_label.use_nodes=True; lnt=mat_label.node_tree
lb2=lnt.nodes["Principled BSDF"]; lb2.inputs["Metallic"].default_value=0.55; lb2.inputs["Roughness"].default_value=0.44
lt=lnt.nodes.new("ShaderNodeTexImage"); lt.image=bpy.data.images.load(os.path.join(HERE,"objective_label_v10.png"))
ltc=lnt.nodes.new("ShaderNodeTexCoord")
lmap=lnt.nodes.new("ShaderNodeMapping"); lmap.inputs["Scale"].default_value=(1,2,1); lmap.inputs["Location"].default_value=(0,-1,0)
lnt.links.new(ltc.outputs["UV"],lmap.inputs["Vector"]); lnt.links.new(lmap.outputs["Vector"],lt.inputs["Vector"])
_lm=lnt.nodes.new("ShaderNodeMixRGB"); _lm.blend_type="MULTIPLY"; _lm.inputs[0].default_value=1.0; _lm.inputs[2].default_value=(0.78,0.79,0.80,1)
lnt.links.new(lt.outputs["Color"],_lm.inputs[1]); lnt.links.new(_lm.outputs[0],lb2.inputs["Base Color"])
grain(mat_label,520,0.12,0.00003,0.38,0.56)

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
mat_wall,_=principled("LabWall",(0.105,0.125,0.145),0.0,0.92); grain(mat_wall,60,0.3,0.0006,0.85,0.97)
mat_bench_top,_=principled("BenchTop",(0.13,0.14,0.15),0.05,0.62); grain(mat_bench_top,180,0.25,0.0002,0.5,0.75)
box("Backdrop",(0,0.72,0.16),(1.05,0.02,0.62),mat_wall,0)
box("Table",(0,0.02,-0.075),(0.95,0.62,0.014),mat_bench_top,0.003)
# cleanroom wall mullions + frosted panels (blurred by DOF, copy space stays dark)
mat_mull,_=principled("Mullion",(0.10,0.11,0.12),0.8,0.45)
for _x in (-0.62,-0.24,0.14,0.52):
    box(f"Mull{_x}",(_x,0.695,0.20),(0.014,0.012,0.55),mat_mull,0.002)
box("MullH",(0,0.695,0.34),(1.0,0.012,0.014),mat_mull,0.002)
box("MullH2",(0,0.695,-0.02),(1.0,0.012,0.014),mat_mull,0.002)
_frost=bpy.data.materials.new("FrostedGlass"); _frost.use_nodes=True
_fb=_frost.node_tree.nodes["Principled BSDF"]; _fb.inputs["Base Color"].default_value=(0.35,0.42,0.48,1)
_fb.inputs["Roughness"].default_value=0.85
_fb.inputs["Emission Color"].default_value=(0.55,0.66,0.78,1); _fb.inputs["Emission Strength"].default_value=0.75
for _px,_pw in ((-0.43,0.17),(-0.05,0.17),(0.33,0.17)):
    box(f"Frost{_px}",(_px,0.702,0.02),(_pw,0.006,0.15),_frost,0.001)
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
mat_bench,_=principled("BenchFar",(0.075,0.085,0.095),0.1,0.85)
box("BenchFar",(0,0.47,-0.005),(0.85,0.05,0.045),mat_bench,0.004)
# ---- real lab context (all background, DOF-blurred, dim) ----
mat_housing,_=principled("PaintedHousing",(0.10,0.105,0.11),0.25,0.58); grain(mat_housing,420,0.20,0.00008,0.44,0.66)
mat_housing2,_=principled("PaintedHousing2",(0.065,0.068,0.072),0.25,0.62); grain(mat_housing2,420,0.20,0.00008,0.48,0.70)
mat_rubber,_=principled("Rubber",(0.008,0.008,0.009),0.0,0.88); grain(mat_rubber,500,0.3,0.0001,0.78,0.95)
mat_alu,_=principled("BrushedAlu",(0.42,0.44,0.47),0.95,0.44,0.7); grain(mat_alu,1100,0.14,0.00004,0.32,0.55)
mat_darksteel,_=principled("DarkSteel",(0.09,0.095,0.105),0.9,0.46,0.5); grain(mat_darksteel,800,0.16,0.00005,0.36,0.58)
# monitor with dim screen, left-back
box("Monitor",(-0.205,0.385,0.045),(0.15,0.014,0.085),mat_housing2,0.006,rot=(0,0,0.10))
_ms=bpy.data.materials.new("MonitorScreen"); _ms.use_nodes=True
_mb=_ms.node_tree.nodes["Principled BSDF"]; _mb.inputs["Base Color"].default_value=(0.02,0.03,0.04,1)
_mb.inputs["Emission Color"].default_value=(0.30,0.42,0.52,1); _mb.inputs["Emission Strength"].default_value=0.42
box("MonitorScreen",(-0.205,0.369,0.045),(0.137,0.004,0.074),_ms,0.002,rot=(0,0,0.10))
_ui=bpy.data.materials.new("ScreenUI"); _ui.use_nodes=True
_ub=_ui.node_tree.nodes["Principled BSDF"]; _ub.inputs["Emission Color"].default_value=(0.65,0.78,0.88,1); _ub.inputs["Emission Strength"].default_value=0.55
for _ux,_uz,_uw,_uh in ((-0.27,0.07,0.06,0.038),(-0.14,0.085,0.04,0.016),(-0.14,0.045,0.04,0.03),(-0.235,0.002,0.09,0.015)):
    box(f"UI{_ux}_{_uz}",(_ux,0.363,_uz),(_uw,0.003,_uh),_ui,0.001,rot=(0,0,0.10))
box("MonitorStand",(-0.205,0.405,-0.05),(0.02,0.03,0.035),mat_housing2,0.004)
# wafer cassette (FOUP-like) left-mid, slot lines on front
mat_foup,_=principled("FOUP",(0.16,0.17,0.18),0.0,0.55); grain(mat_foup,300,0.2,0.0001,0.45,0.65)
box("Cassette",(-0.245,0.27,-0.02),(0.065,0.05,0.06),mat_foup,0.008,rot=(0,0,-0.12))
for _i in range(6):
    box(f"CassSlot{_i}",(-0.245+0.006*math.sin(0.12),0.218, -0.065+_i*0.020),(0.052,0.002,0.0025),mat_rubber,0.001,rot=(0,0,-0.12))
# ceiling light panel glow, top-left background (visible source for key)
_cp=bpy.data.materials.new("CeilPanel"); _cp.use_nodes=True
_cb=_cp.node_tree.nodes["Principled BSDF"]; _cb.inputs["Base Color"].default_value=(0.5,0.55,0.6,1)
_cb.inputs["Emission Color"].default_value=(0.85,0.92,1.0,1); _cb.inputs["Emission Strength"].default_value=1.8
box("CeilPanel",(-0.30,0.60,0.46),(0.30,0.10,0.008),_cp,0.002,rot=(0.5,0,0.06))
box("CeilPanel2",(0.28,0.62,0.50),(0.26,0.09,0.008),_cp,0.002,rot=(0.5,0,-0.04))
mat_bottle,_=principled("Bottle",(0.20,0.23,0.25),0.0,0.35); grain(mat_bottle,300,0.15,0.00008,0.28,0.45)
for _bx,_bh,_br in ((0.295,0.075,0.026),(0.355,0.055,0.020)):
    cyl(f"Bottle{_bx}",(_bx,0.34,_bh-0.06),_br,_bh*2,mat_bottle,48,0.004)
    cyl(f"BottleCap{_bx}",(_bx,0.34,_bh*2-0.055),_br*0.55,0.018,mat_rubber,32,0.002)
box("Keyboard",(-0.16,0.30,-0.052),(0.16,0.055,0.009),mat_housing2,0.004,rot=(0,0,0.16))
cyl("SpareWafer",(-0.245,0.235,0.02),0.05,0.0012,mat_edge,96,0.0005).rotation_euler=(math.radians(82),0,-0.12)
box("BenchDrawerSeam",(-0.25,0.418,-0.005),(0.34,0.004,0.0025),mat_rubber,0)
box("BenchHandle",(-0.25,0.410,0.012),(0.07,0.008,0.006),mat_darksteel,0.002)
_mat_sticker,_=principled("Sticker",(0.55,0.56,0.54),0.0,0.7)
box("BenchSticker",(0.18,0.417,0.008),(0.035,0.003,0.022),_mat_sticker,0.0005,rot=(0,0,0.03))
for _i in range(3):
    box(f"StickerLine{_i}",(0.18,0.413,0.016-_i*0.008),(0.026,0.002,0.0016),mat_rubber,0)
box("PowerStrip",(0.30,0.30,-0.052),(0.09,0.022,0.012),mat_foup,0.004,rot=(0,0,-0.2))
# objective barrel dust/wear speckle (light grey patches in roughness+colour)
for _mname,_base in (("Anodized",(0.030,0.031,0.034)),("Anodized2",(0.048,0.050,0.054))):
    _m=bpy.data.materials[_mname]; _nt=_m.node_tree; _b=_nt.nodes["Principled BSDF"]
    _tc=_nt.nodes.new("ShaderNodeTexCoord"); _n=_nt.nodes.new("ShaderNodeTexNoise")
    _n.inputs["Scale"].default_value=160; _n.inputs["Detail"].default_value=5; _n.inputs["Roughness"].default_value=0.85
    _r=_nt.nodes.new("ShaderNodeValToRGB")
    _r.color_ramp.elements[0].position=0.55; _r.color_ramp.elements[0].color=(*_base,1)
    _r.color_ramp.elements[1].position=0.85; _r.color_ramp.elements[1].color=(0.13,0.13,0.135,1)
    _nt.links.new(_tc.outputs["Object"],_n.inputs["Vector"])
    _nt.links.new(_n.outputs["Fac"],_r.inputs["Fac"]); _nt.links.new(_r.outputs["Color"],_b.inputs["Base Color"])
box("WallOutlet",(0.24,0.688,0.02),(0.045,0.008,0.03),_mat_sticker,0.002)
box("WallSeam",(0,0.69,0.10),(1.0,0.006,0.003),mat_rubber,0)
# tweezers resting on stage plate left of chuck
for _s in (-1,1):
    box(f"Tweezer{_s}",(-0.155+_s*0.004,-0.085,-0.0175),(0.0016,0.055,0.0012),mat_darksteel,0.0004,rot=(0,0,0.35+_s*0.045))
# screwdriver on bench right foreground
cyl("ScrewHandle",(0.27,-0.14,-0.052),0.011,0.075,principled("HandleBlue",(0.03,0.08,0.16),0.0,0.5)[0],32,0.003).rotation_euler=(math.radians(90),0,0.5)
cyl("ScrewShaft",(0.235,-0.085,-0.055),0.003,0.07,mat_darksteel,24,0.001).rotation_euler=(math.radians(90),0,0.5)
# ---- XY stage: fixed base + rails, moving plate (stage group) ----
box("StageBase",(0.045,0.030,-0.058),(0.25,0.21,0.016),mat_housing2,0.004)
box("RailFront",(0.045,-0.150,-0.040),(0.24,0.011,0.007),mat_darksteel,0.002)
box("RailBack",(0.045,0.205,-0.040),(0.24,0.011,0.007),mat_darksteel,0.002)
box("XYPlate",(0.045,0.030,-0.0305),(0.228,0.188,0.0105),mat_alu,0.003)
for _sx,_sy in ((-0.175,-0.135),(0.265,-0.135),(-0.175,0.195),(0.265,0.195)):
    cyl(f"PlateScrew{_sx}_{_sy}",(_sx,_sy,-0.0192),0.0062,0.0022,mat_darksteel,32,0.0008)
    cyl(f"PlateSocket{_sx}_{_sy}",(_sx,_sy,-0.0179),0.0029,0.0012,mat_rubber,6,0)
for _i,_ty in enumerate((-0.115,0.175)):
    box(f"TSlot{_i}",(0.045,_ty,-0.0196),(0.205,0.0038,0.0009),mat_rubber,0.0005)
for _i in range(35):  # ruler ticks along front top edge
    _tx=-0.155+_i*0.0115; _tl=0.010 if _i%5==0 else 0.0055
    box(f"Tick{_i}",(_tx,-0.150+_tl/2,-0.0195),(0.00045,_tl/2,0.0006),mat_housing2,0)
for _bx in (-0.10,0.19):
    box(f"RailBlock{_bx}",(_bx,-0.150,-0.036),(0.028,0.016,0.009),mat_darksteel,0.002)
# stage motor housings at plate corners (fixed to base, real XY stage cue)
box("MotorX",(0.315,0.030,-0.045),(0.035,0.055,0.030),mat_housing,0.005)
box("MotorY",(0.045,0.265,-0.045),(0.055,0.035,0.030),mat_housing,0.005)
# chuck under wafer, only rim + grooves read
cyl("Chuck",(0.045,0.030,-0.014),0.168,0.026,mat_chuck,160,0.003)
for i,r in enumerate((0.156,0.1615)):
    torus(f"ChuckGroove{i}",(0.045,0.030,-0.0012),r,0.0011,mat_chuck_ring)
for _i in range(28):  # vacuum holes in chuck ring outside wafer
    _a=_i/28*2*math.pi
    cyl(f"VacHole{_i}",(0.045+0.159*math.cos(_a),0.030+0.159*math.sin(_a),-0.0009),0.0017,0.0012,mat_rubber,16,0)
for _i,_deg in enumerate((205,325,85)):  # edge grip pins touching wafer rim
    _a=math.radians(_deg); _gx=0.045+0.1535*math.cos(_a); _gy=0.030+0.1535*math.sin(_a)
    cyl(f"GripPin{_i}",(_gx,_gy,0.002),0.0032,0.009,mat_darksteel,24,0.0008)
    cyl(f"GripCap{_i}",(_gx,_gy,0.0072),0.0042,0.0022,mat_rubber,24,0.0008)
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
# ---- microscope body: turret disc objective screws into, housing, column ----
cyl("Turret",(0.150,0.070,0.206),0.088,0.030,mat_housing,128,0.004)
torus("TurretRim",(0.150,0.070,0.192),0.086,0.0035,mat_darksteel)
box("ScopeHousing",(0.215,0.105,0.275),(0.115,0.095,0.065),mat_housing,0.010)
box("ScopeColumn",(0.275,0.175,0.060),(0.052,0.055,0.230),mat_housing2,0.008)
box("DICSlider",(0.185,0.030,0.186),(0.055,0.011,0.0045),mat_darksteel,0.0015)
cyl("DICKnob",(0.243,0.030,0.186),0.0075,0.012,mat_rubber,32,0.0015).rotation_euler=(0,math.radians(90),0)
# second objective on turret, behind-left, shorter, muted red band, no text
SX,SY=0.078,0.112
cyl("Obj2Upper",(SX,SY,0.150),0.027,0.085,mat_black,96,0.0015)
cyl("Obj2Label",(SX,SY,0.098),0.0285,0.030,mat_black2,96,0.0012)
torus("Obj2Band",(SX,SY,0.086),0.0285,0.0016,principled("RedBand",(0.11,0.020,0.016),0.6,0.5)[0])
cyl("Obj2Nose",(SX,SY,0.072),0.019,0.020,mat_black2,96,0.0025)
torus("Obj2Ring",(SX,SY,0.063),0.0195,0.0014,mat_chrome)
# third objective stub top-right edge (mostly cropped)
TX,TY=0.233,0.038
cyl("Obj3Upper",(TX,TY,0.160),0.027,0.075,mat_black,96,0.0015)
torus("Obj3Band",(TX,TY,0.126),0.0275,0.0016,principled("YellowBand",(0.30,0.21,0.035),0.6,0.45)[0])
cyl("Obj3Nose",(TX,TY,0.108),0.019,0.022,mat_black2,96,0.0025)
# cable drooping from housing down right side
_cu=bpy.data.curves.new("Cable","CURVE"); _cu.dimensions="3D"; _cu.bevel_depth=0.0055; _cu.bevel_resolution=4
_sp=_cu.splines.new("BEZIER"); _sp.bezier_points.add(3)
for _bp,_co in zip(_sp.bezier_points,[(0.26,0.10,0.24),(0.315,0.02,0.14),(0.30,-0.06,0.0),(0.27,-0.13,-0.055)]):
    _bp.co=_co; _bp.handle_left_type="AUTO"; _bp.handle_right_type="AUTO"
_cab=bpy.data.objects.new("Cable",_cu); sc.collection.objects.link(_cab); _cu.materials.append(mat_rubber)
# tiny amber status LED on housing front (no bloom: glare bypassed)
_led=bpy.data.materials.new("LED"); _led.use_nodes=True
_lb3=_led.node_tree.nodes["Principled BSDF"]; _lb3.inputs["Emission Color"].default_value=(1.0,0.55,0.12,1); _lb3.inputs["Emission Strength"].default_value=1.6
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=0.0022,location=(0.155,0.008,0.245))
_lo=bpy.context.object; _lo.name="StatusLED"; _lo.data.materials.append(_led)
# foreground focus knob bottom-right, out of focus depth cue
_fk=cyl("FocusKnob",(0.285,-0.205,-0.025),0.037,0.026,mat_knurl,96,0.003); _fk.rotation_euler=(math.radians(90),0,0)
# lights: softbox key (reflection streak), strip, rim, fill
def area(name,loc,energy,size,color,shape="RECTANGLE",sizey=None,target=(0.045,0.03,0)):
    ld=bpy.data.lights.new(name,"AREA"); ld.energy=energy; ld.shape=shape; ld.size=size
    if sizey: ld.size_y=sizey
    ld.color=color; o=bpy.data.objects.new(name,ld); sc.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat("-Z","Y").to_euler(); return o
area("KeySoftbox",(-0.28,-0.18,0.42),5.6,0.68,(0.96,1.0,0.97),"RECTANGLE",0.30)
area("StripRight",(0.42,-0.05,0.30),2.2,0.06,(0.92,0.96,1.0),"RECTANGLE",0.55)
area("RimBack",(0.05,0.38,0.34),2.0,0.70,(0.90,0.95,1.0),"RECTANGLE",0.12)
area("FillLeft",(-0.45,0.05,0.18),0.55,0.5,(0.95,0.97,1.0),"RECTANGLE",0.4)
area("FillFront",(0.28,-0.48,0.24),0.30,0.42,(0.96,0.98,1.0),"RECTANGLE",0.30)
# v11: grazing rim from low back-right rakes across nose bevel; low front fill
# lifts nose front face only. Both aimed at nose, narrow, weak: no wafer wash.
area("NoseRimGrazing",(0.40,0.20,0.060),0.65,0.022,(0.88,0.94,1.0),"RECTANGLE",0.20,target=(OX,OY,0.032))
area("NoseFillLow",(-0.06,-0.36,0.050),0.30,0.30,(0.98,0.97,0.94),"RECTANGLE",0.07,target=(OX,OY,0.030))
_cr=bpy.data.materials.new("CeilReflPanel"); _cr.use_nodes=True
_ce2=_cr.node_tree.nodes.new("ShaderNodeEmission"); _ce2.inputs["Color"].default_value=(0.92,0.96,1.0,1); _ce2.inputs["Strength"].default_value=3.0
_cr.node_tree.links.new(_ce2.outputs[0],_cr.node_tree.nodes["Material Output"].inputs[0])
bpy.ops.mesh.primitive_plane_add(location=(-0.05,0.02,0.58),rotation=(0.35,0,0.08))
_cro=bpy.context.object; _cro.name="CeilReflPanel"; _cro.scale=(0.42,0.20,1); _cro.data.materials.append(_cr)
_cro.visible_camera=False; _cro.visible_shadow=False; _cro.visible_diffuse=False
# epi-illumination pool under objective (physical inspection light)
_spd=bpy.data.lights.new("EpiSpot","SPOT"); _spd.energy=0.85; _spd.spot_size=0.62; _spd.spot_blend=1.0
_spd.color=(0.96,0.98,1.0); _spo=bpy.data.objects.new("EpiSpot",_spd); sc.collection.objects.link(_spo)
_spo.location=(OX,OY,0.17); _spo.rotation_euler=(0,0,0)
# emissive reflection cards (invisible to camera, visible in wafer gloss)
def card(name,loc,scale,rot,strength,color=(1,0.99,0.96)):
    m=bpy.data.materials.new(name); m.use_nodes=True
    e=m.node_tree.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value=(*color,1); e.inputs["Strength"].default_value=strength
    m.node_tree.links.new(e.outputs[0],m.node_tree.nodes["Material Output"].inputs[0])
    bpy.ops.mesh.primitive_plane_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.scale=scale
    o.data.materials.append(m); o.visible_camera=False; o.visible_shadow=False; return o
card("ReflStrip",(-0.10,-0.30,0.34),(0.34,0.045,1),(math.radians(58),0,math.radians(-18)),0.95)
card("ReflStrip2",(0.34,-0.22,0.26),(0.05,0.30,1),(math.radians(65),0,math.radians(24)),0.20,(0.92,0.96,1.0))
# grounded ceiling/operator reflection: glossy-only card above-behind wafer,
# soft ceiling panels + dark operator silhouette reflected in wafer/barrel
_cm=bpy.data.materials.new("CeilingRefl"); _cm.use_nodes=True
_ce=_cm.node_tree.nodes.new("ShaderNodeEmission"); _ce.inputs["Strength"].default_value=0.45
_ct=_cm.node_tree.nodes.new("ShaderNodeTexImage"); _ct.image=bpy.data.images.load(os.path.join(HERE,"reflection_ceiling.png"))
_cm.node_tree.links.new(_ct.outputs["Color"],_ce.inputs["Color"])
_cm.node_tree.links.new(_ce.outputs[0],_cm.node_tree.nodes["Material Output"].inputs[0])
bpy.ops.mesh.primitive_plane_add(location=(-0.02,0.30,0.55),rotation=(2.56,0,0.12))
_co=bpy.context.object; _co.name="CeilingRefl"; _co.scale=(0.58,0.32,1)
_co.data.materials.append(_cm); _co.visible_camera=False; _co.visible_shadow=False; _co.visible_diffuse=False
card("NoseBevelStrip",(0.34,0.10,0.075),(0.014,0.115,1),(math.radians(82),math.radians(-52),0),0.65,(0.90,0.95,1.0))  # vertical streak for bevel specular
card("LensGlint",(OX,-0.105,0.105),(0.045,0.018,1),(math.radians(72),0,0),0.35,(0.72,1.0,0.86))  # faint AR glint source for front element
# minimal cleanroom particulate: sparse faint motes drifting in the light path
import random as _rnd; _r=_rnd.Random(7)
_dm=bpy.data.materials.new("DustMote"); _dm.use_nodes=True
_de=_dm.node_tree.nodes.new("ShaderNodeEmission")
_de.inputs["Color"].default_value=(0.72,0.80,0.88,1); _de.inputs["Strength"].default_value=0.16
_dm.node_tree.links.new(_de.outputs[0],_dm.node_tree.nodes["Material Output"].inputs[0])
for _i in range(22):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=_r.uniform(0.00022,0.00062),
        location=(_r.uniform(-0.26,0.26),_r.uniform(-0.24,0.16),_r.uniform(0.015,0.24)))
    _o=bpy.context.object; _o.name=f"Mote{_i}"; _o.data.materials.append(_dm); _o.visible_shadow=False
# camera low oblique macro, wafer fills frame, objective cropped top-right
cam=bpy.data.cameras.new("Cam"); cam.lens=56; cam.clip_start=0.01; cam.clip_end=5
co=bpy.data.objects.new("Cam",cam); sc.collection.objects.link(co); sc.camera=co
co.location=(-0.095,-0.485,0.168)
target=Vector((0.026,0.050,0.026))
co.rotation_euler=(target-co.location).to_track_quat("-Z","Y").to_euler()
cam.dof.use_dof=True; cam.dof.focus_distance=(Vector((0.074,0.010,0.018))-co.location).length  # between label and scribe plane
cam.dof.aperture_fstop=6.3  # real lens DOF: lab/foreground fall off, text+scribedies hold
sc.view_settings.exposure=0.48
sc.view_layers[0].use_pass_mist=True
w.mist_settings.start=0.55; w.mist_settings.depth=0.70; w.mist_settings.falloff="QUADRATIC"
sc.use_nodes=True; cn=sc.node_tree
rl=cn.nodes["Render Layers"]; comp=cn.nodes["Composite"]
gl=cn.nodes.new("CompositorNodeGlare"); gl.glare_type="FOG_GLOW"; gl.quality="HIGH"
gl.threshold=0.82; gl.mix=-0.86; gl.size=7
ld=cn.nodes.new("CompositorNodeLensdist"); ld.inputs["Dispersion"].default_value=0.0035; ld.use_fit=True
# v3: glare/lensdist bypassed (no bloom, barrel text unwarped)
mist_m=cn.nodes.new("CompositorNodeMath"); mist_m.operation="MULTIPLY"; mist_m.inputs[1].default_value=0.07
cn.links.new(rl.outputs["Mist"],mist_m.inputs[0])
mixh=cn.nodes.new("CompositorNodeMixRGB"); mixh.inputs[2].default_value=(0.040,0.055,0.070,1)
cn.links.new(mist_m.outputs[0],mixh.inputs[0]); cn.links.new(rl.outputs[0],mixh.inputs[1])
em=cn.nodes.new("CompositorNodeEllipseMask"); em.width=1.25; em.height=0.95; em.rotation=0
blur=cn.nodes.new("CompositorNodeBlur"); blur.size_x=220; blur.size_y=220
mixv=cn.nodes.new("CompositorNodeMixRGB"); mixv.blend_type="MULTIPLY"; mixv.inputs[0].default_value=0.30
cn.links.new(em.outputs[0],blur.inputs[0]); cn.links.new(blur.outputs[0],mixv.inputs[2])
cn.links.new(mixh.outputs[0],mixv.inputs[1]); cn.links.new(mixv.outputs[0],comp.inputs[0])
# ---- motion preview v6: timing/physics (see header) ----
from mathutils import Matrix, Quaternion as _Q
sc.render.fps=24; sc.frame_start=0; sc.frame_end=240
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=0.35
STAGE_PREFIX=("WaferEdge","WaferTop","Chuck","VacHole","Grip","XYPlate","PlateScrew","PlateSocket","TSlot","Tick","RailBlock")
stage=[o for o in bpy.data.objects if o.name.startswith(STAGE_PREFIX)]
stage_base=[o.matrix_world.copy() for o in stage]
OBJ_NAMES=["ObjLower","ObjNose","ObjLabel","ObjKnurl","ObjUpper","Turret","ScopeHousing"]
obj_base={n:bpy.data.objects[n].matrix_world.copy() for n in OBJ_NAMES}
CENTRE=Vector((0.045,0.030,0.0))
cam_base_loc=co.location.copy(); cam_target=target.copy()
push_dir=(Vector((0.072,0.020,0.030))-cam_base_loc).normalized()  # dolly toward objective: barrel stays framed
rim=bpy.data.objects["RimBack"]; rim_base_loc=rim.location.copy(); rim_base_energy=rim.data.energy
refl=bpy.data.objects["ReflStrip"]; refl_base_loc=refl.location.copy()
refl2=bpy.data.objects["ReflStrip2"]; refl2_base_loc=refl2.location.copy()
nose_strip=bpy.data.objects["NoseBevelStrip"]; nose_strip_base=nose_strip.location.copy()
rim_target=Vector((0.045,0.030,0.0))
def _trap_table(n,accel_frac=0.24):
    # trapezoidal velocity (smoothstep ramps), position 0..1 over n steps
    v=[]
    for i in range(n):
        t=(i+0.5)/n
        if t<accel_frac: u=t/accel_frac; v.append(u*u*(3-2*u))
        elif t>1-accel_frac: u=(1-t)/accel_frac; v.append(u*u*(3-2*u))
        else: v.append(1.0)
    pos=[0.0]
    for x in v: pos.append(pos[-1]+x)
    tot=pos[-1]; return [p/tot for p in pos]
_RISE=_trap_table(106); _RET=_trap_table(120)
def envelope(f):
    if f<=106: e=_RISE[f]
    elif f<=120: e=1.0+0.005*math.exp(-(f-106)/3.5)*math.sin((f-106)*1.9)  # stage settle
    else: e=1.0-_RET[f-120]
    return e
def smoother(t): return t*t*t*(t*(t*6-15)+10)
os.makedirs(OUTDIR,exist_ok=True)
for f in range(0,241):
    e=envelope(f)
    off=Vector((0.018*e,-0.005*e,0.0)); theta=math.radians(3.8)*e
    M=(Matrix.Translation(CENTRE+off) @ Matrix.Rotation(theta,4,"Z")
       @ Matrix.Translation(-CENTRE))
    for o,base in zip(stage,stage_base):
        o.matrix_world=M @ base
        o.keyframe_insert("location",frame=f); o.keyframe_insert("rotation_euler",frame=f)
    # camera: axial push 65mm in 0-120, back 120-240; rock -1.1deg peak f120
    cs=smoother(f/120.0) if f<=120 else smoother((240-f)/120.0)
    co.location=cam_base_loc+push_dir*(0.065*cs)
    _q=(cam_target-co.location).to_track_quat("-Z","Y")
    _roll=_Q(push_dir, math.radians(-1.1)*math.sin(math.pi*f/240.0))
    co.rotation_euler=(_roll @ _q).to_euler()
    cam.dof.focus_distance=(Vector((0.074,0.010,0.018))-co.location).length
    co.keyframe_insert("location",frame=f); co.keyframe_insert("rotation_euler",frame=f)
    cam.keyframe_insert("dof.focus_distance",frame=f)
    # rim sheen sweep +-3deg, energy +-8%; gloss strips travel +-12mm
    sn=math.sin(2*math.pi*f/240.0); ra=math.radians(3.0)*sn
    rel=rim_base_loc-rim_target
    rim.location=rim_target+Vector((rel.x*math.cos(ra)-rel.y*math.sin(ra),
                                    rel.x*math.sin(ra)+rel.y*math.cos(ra),rel.z))
    rim.rotation_euler=(rim_target-rim.location).to_track_quat("-Z","Y").to_euler()
    rim.data.energy=rim_base_energy*(1.0+0.08*sn)
    rim.keyframe_insert("location",frame=f); rim.keyframe_insert("rotation_euler",frame=f)
    rim.data.keyframe_insert("energy",frame=f)
    refl.location=refl_base_loc+Vector((0.012*sn,0.0,0.0)); refl.keyframe_insert("location",frame=f)
    refl2.location=refl2_base_loc+Vector((-0.008*sn,0.0,0.0)); refl2.keyframe_insert("location",frame=f)
    nose_strip.location=nose_strip_base+Vector((0.006*sn,0.0,0.0)); nose_strip.keyframe_insert("location",frame=f)
    if f in (0,53,106,113,120,180,239,240):
        print(f"MOTIONQ f={f} e={e:.5f} off_mm=({off.x*1000:.2f},{off.y*1000:.2f}) yaw_deg={math.degrees(theta):.3f} "
              f"push_mm={65*cs:.2f} rock_deg={-1.1*math.sin(math.pi*f/240.0):.3f} rim_deg={math.degrees(ra):.3f}",flush=True)
# objective locked assertion: never keyframed, matrices identical
for n,b in obj_base.items():
    d=max(abs(bpy.data.objects[n].matrix_world[i][j]-b[i][j]) for i in range(4) for j in range(4))
    print(f"OBJLOCK {n} maxdiff={d:.2e} anim={bpy.data.objects[n].animation_data is not None}",flush=True)
    assert d<1e-9 and bpy.data.objects[n].animation_data is None
for f in range(FRAME_START,FRAME_END+1):
    sc.frame_set(f)
    sc.render.filepath=os.path.join(OUTDIR,f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("MOTION frame",f,"done",flush=True)
print("DONE",FRAME_START,FRAME_END)
