"""Wafer motion preview v7 REALISM (still-gated; v6 tells fixed) (Alif: v5 looked like a model).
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
_bg=wn.nodes["Background"]; _bg.inputs[1].default_value=0.50
_env=wn.nodes.new("ShaderNodeTexEnvironment")
_hp=os.path.join(HERE,"lab_2k.hdr")
if os.path.exists(_hp): _env.image=bpy.data.images.load(_hp)
_etc=wn.nodes.new("ShaderNodeTexCoord"); _emap=wn.nodes.new("ShaderNodeMapping")
_emap.inputs["Rotation"].default_value=(0,0,-1.18)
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

def pbr(name, texid, tint=(1,1,1), repeat=(1,1), rough_mul=1.0, metal=0.0, bump_s=0.55):
    """Real captured CC0 PBR set from tex/ (Poly Haven), UV-mapped, tinted."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Metallic"].default_value = metal
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (repeat[0], repeat[1], 1)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def img(suffix, cs):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(HERE, "tex", f"{texid}_{suffix}.jpg"))
        t.image.colorspace_settings.name = cs
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    dif = img("Diffuse", "sRGB")
    if tint != (1,1,1):
        mx = nt.nodes.new("ShaderNodeMixRGB"); mx.blend_type = "MULTIPLY"
        mx.inputs[0].default_value = 1.0; mx.inputs[2].default_value = (*tint, 1)
        nt.links.new(dif.outputs["Color"], mx.inputs[1]); nt.links.new(mx.outputs[0], b.inputs["Base Color"])
    else:
        nt.links.new(dif.outputs["Color"], b.inputs["Base Color"])
    rgh = img("Rough", "Non-Color")
    if rough_mul != 1.0:
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Max"].default_value = rough_mul
        nt.links.new(rgh.outputs["Color"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    else:
        nt.links.new(rgh.outputs["Color"], b.inputs["Roughness"])
    nor = img("nor_gl", "Non-Color")
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump_s
    nt.links.new(nor.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m

def edge_wear(mat, worn=(0.17,0.18,0.19), lo=0.64, hi=0.88, rough_worn=0.22):
    """Pointiness-driven polished wear on ridges/edges (knurl, barrel)."""
    nt = mat.node_tree; b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = lo; mr.inputs["From Max"].default_value = hi
    mr.inputs["To Min"].default_value = 0.0; mr.inputs["To Max"].default_value = 0.50
    nt.links.new(geo.outputs["Pointiness"], mr.inputs["Value"])
    # reroute current base colour through wear mix
    old = None
    for l in list(b.inputs["Base Color"].links):
        old = l.from_socket; nt.links.remove(l)
    mx = nt.nodes.new("ShaderNodeMixRGB"); mx.inputs[2].default_value = (*worn, 1)
    if old: nt.links.new(old, mx.inputs[1])
    else: mx.inputs[1].default_value = b.inputs["Base Color"].default_value
    nt.links.new(mr.outputs["Result"], mx.inputs[0]); nt.links.new(mx.outputs[0], b.inputs["Base Color"])
    return mat

mat_chuck,_cb=principled("ChuckCeramic",(0.030,0.032,0.036),0.82,0.44)
_cnt=mat_chuck.node_tree; _ctc=_cnt.nodes.new("ShaderNodeTexCoord")
_cn=_cnt.nodes.new("ShaderNodeTexNoise"); _cn.inputs["Scale"].default_value=64
_cn.inputs["Detail"].default_value=6; _cn.inputs["Roughness"].default_value=0.9
_cmap=_cnt.nodes.new("ShaderNodeMapping"); _cmap.inputs["Scale"].default_value=(7,7,0.6)  # vertical side streaks + top wear
_cnt.links.new(_ctc.outputs["Object"],_cmap.inputs["Vector"]); _cnt.links.new(_cmap.outputs["Vector"],_cn.inputs["Vector"])
_cr2=_cnt.nodes.new("ShaderNodeValToRGB")
_cr2.color_ramp.elements[0].position=0.30; _cr2.color_ramp.elements[0].color=(0.020,0.021,0.024,1)  # v12 worn area smaller
_cr2.color_ramp.elements[1].position=0.70; _cr2.color_ramp.elements[1].color=(0.235,0.24,0.245,1)  # v12 worn patches less pale
_cnt.links.new(_cn.outputs["Fac"],_cr2.inputs["Fac"]); _cnt.links.new(_cr2.outputs["Color"],_cb.inputs["Base Color"])
_cmr=_cnt.nodes.new("ShaderNodeMapRange"); _cmr.inputs["From Min"].default_value=0.35; _cmr.inputs["From Max"].default_value=0.75
_cmr.inputs["To Min"].default_value=0.54; _cmr.inputs["To Max"].default_value=0.27  # v12 polished less mirror-like
_cnt.links.new(_cn.outputs["Fac"],_cmr.inputs["Value"]); _cnt.links.new(_cmr.outputs["Result"],_cb.inputs["Roughness"])
_cbump=_cnt.nodes.new("ShaderNodeBump"); _cbump.inputs["Strength"].default_value=0.7; _cbump.inputs["Distance"].default_value=0.00012
_cnt.links.new(_cn.outputs["Fac"],_cbump.inputs["Height"]); _cnt.links.new(_cbump.outputs["Normal"],_cb.inputs["Normal"])
edge_wear(mat_chuck,worn=(0.24,0.25,0.26),lo=0.60,hi=0.88)
# v10: horizontal machining rings (wave bands on Z) + dark grime at base
_cwv=_cnt.nodes.new("ShaderNodeTexWave"); _cwv.wave_type="BANDS"
try: _cwv.bands_direction="Z"
except Exception: pass
_cwv.inputs["Scale"].default_value=330  # v11 machining rings calmer; _cwv.inputs["Distortion"].default_value=2.2
_cwv.inputs["Detail"].default_value=3
_cnt.links.new(_ctc.outputs["Object"],_cwv.inputs["Vector"])
_cwr=_cnt.nodes.new("ShaderNodeValToRGB")
_cwr.color_ramp.elements[0].position=0.32; _cwr.color_ramp.elements[0].color=(0.80,0.80,0.81,1)
_cwr.color_ramp.elements[1].position=0.68; _cwr.color_ramp.elements[1].color=(1.04,1.04,1.04,1)
_cnt.links.new(_cwv.outputs["Fac"],_cwr.inputs["Fac"])
_csep=_cnt.nodes.new("ShaderNodeSeparateXYZ"); _cnt.links.new(_ctc.outputs["Object"],_csep.inputs["Vector"])
_cgr=_cnt.nodes.new("ShaderNodeValToRGB")  # grime dark at chuck base, worn above
_cgr.color_ramp.elements[0].position=0.02; _cgr.color_ramp.elements[0].color=(0.20,0.20,0.21,1)  # v12 base grime deeper
_cgr.color_ramp.elements[1].position=0.62; _cgr.color_ramp.elements[1].color=(0.94,0.94,0.95,1)
_czm=_cnt.nodes.new("ShaderNodeMapRange")
_czm.inputs["From Min"].default_value=-0.013; _czm.inputs["From Max"].default_value=0.013
_cnt.links.new(_csep.outputs["Z"],_czm.inputs["Value"]); _cnt.links.new(_czm.outputs["Result"],_cgr.inputs["Fac"])
for _l in list(_cb.inputs["Base Color"].links): _cnt.links.remove(_l)
_cmul=_cnt.nodes.new("ShaderNodeMixRGB"); _cmul.blend_type="MULTIPLY"; _cmul.inputs[0].default_value=1.0
_cnt.links.new(_cr2.outputs["Color"],_cmul.inputs[1]); _cnt.links.new(_cwr.outputs["Color"],_cmul.inputs[2])
_cmul2=_cnt.nodes.new("ShaderNodeMixRGB"); _cmul2.blend_type="MULTIPLY"; _cmul2.inputs[0].default_value=1.0
_cnt.links.new(_cmul.outputs[0],_cmul2.inputs[1]); _cnt.links.new(_cgr.outputs["Color"],_cmul2.inputs[2])
# v12 large-scale arc blotch: broad light/dark sectors around the side
_cbn=_cnt.nodes.new("ShaderNodeTexNoise"); _cbn.inputs["Scale"].default_value=2.6
_cbn.inputs["Detail"].default_value=4; _cbn.inputs["Roughness"].default_value=0.85
_cbm=_cnt.nodes.new("ShaderNodeMapping"); _cbm.inputs["Scale"].default_value=(2.0,2.0,9.0)
_cnt.links.new(_ctc.outputs["Object"],_cbm.inputs["Vector"]); _cnt.links.new(_cbm.outputs["Vector"],_cbn.inputs["Vector"])
_cbr=_cnt.nodes.new("ShaderNodeValToRGB")
_cbr.color_ramp.elements[0].position=0.28; _cbr.color_ramp.elements[0].color=(0.47,0.48,0.50,1)  # v12b arc variation stronger
_cbr.color_ramp.elements[1].position=0.72; _cbr.color_ramp.elements[1].color=(1.18,1.18,1.18,1)
_cnt.links.new(_cbn.outputs["Fac"],_cbr.inputs["Fac"])
_cmul3=_cnt.nodes.new("ShaderNodeMixRGB"); _cmul3.blend_type="MULTIPLY"; _cmul3.inputs[0].default_value=1.0
_cnt.links.new(_cmul2.outputs[0],_cmul3.inputs[1]); _cnt.links.new(_cbr.outputs["Color"],_cmul3.inputs[2])
_cnt.links.new(_cmul3.outputs[0],_cb.inputs["Base Color"])
_cb.inputs["Anisotropic"].default_value=0.55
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
edge_wear(mat_knurl)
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
bsdf=nt.nodes["Principled BSDF"]; bsdf.inputs["Metallic"].default_value=0.89; bsdf.inputs["Roughness"].default_value=0.12  # v18b less diffuse scatter under coat
if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value=0.55; bsdf.inputs["Coat Roughness"].default_value=0.004  # v18b coat dialled back from v18 0.75 mirror overshoot, still >> v17b 0.32
if "Coat Tint" in bsdf.inputs: bsdf.inputs["Coat Tint"].default_value=(0.82,0.90,1.0,1)  # v12 cool coat sheen
if "Thin Film Thickness" in bsdf.inputs: bsdf.inputs["Thin Film Thickness"].default_value=460; bsdf.inputs["Thin Film IOR"].default_value=1.46
tc=nt.nodes.new("ShaderNodeTexCoord")
# thin-film thickness shifts with viewing angle (facing -> grazing iridescence)
_lw=nt.nodes.new("ShaderNodeLayerWeight"); _lw.inputs["Blend"].default_value=0.35
_tf=nt.nodes.new("ShaderNodeMapRange"); _tf.inputs["From Min"].default_value=0.0; _tf.inputs["From Max"].default_value=1.0
_tf.inputs["To Min"].default_value=355.0; _tf.inputs["To Max"].default_value=585.0
nt.links.new(_lw.outputs["Facing"],_tf.inputs["Value"])
if "Thin Film Thickness" in bsdf.inputs: nt.links.new(_tf.outputs["Result"],bsdf.inputs["Thin Film Thickness"])
for fname,dest,cs in [("wafer_die_color_v11.png","Base Color","sRGB"),("wafer_die_rough_v11.png","Roughness","Non-Color")]:
    t=nt.nodes.new("ShaderNodeTexImage"); t.image=bpy.data.images.load(os.path.join(TEXDIR,fname))
    t.image.colorspace_settings.name=cs; t.extension="CLIP"; t.interpolation="Linear"  # Cubic softened scribe streets
    nt.links.new(tc.outputs["UV"],t.inputs["Vector"])
    if dest=="Base Color":
        hs=nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value=0.96; hs.inputs["Value"].default_value=1.27  # v12 foreground dies lift
        nt.links.new(t.outputs["Color"],hs.inputs["Color"]); nt.links.new(hs.outputs["Color"],bsdf.inputs[dest])
    else:
        mr=nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value=0.040; mr.inputs["To Max"].default_value=0.170  # v18b roughness-map scatter compressed (was 0.070-0.29): narrow sheen shoulder
        nt.links.new(t.outputs["Color"],mr.inputs["Value"]); nt.links.new(mr.outputs["Result"],bsdf.inputs[dest])
th=nt.nodes.new("ShaderNodeTexImage"); th.image=bpy.data.images.load(os.path.join(TEXDIR,"wafer_die_height_v11.png"))
th.image.colorspace_settings.name="Non-Color"; th.extension="CLIP"; th.interpolation="Linear"
bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=1.0; bump.inputs["Distance"].default_value=0.00014  # v18b normal scatter down, scribe relief kept in colour/height
nt.links.new(tc.outputs["UV"],th.inputs["Vector"]); nt.links.new(th.outputs["Color"],bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])
# wafer imperfections: process blotch, edge exclusion, dust specks, scratches
# (mixed into base colour after hue/sat node output reroute)
_hs=[n for n in nt.nodes if n.bl_idname=="ShaderNodeHueSaturation"][0]
for _l in list(_hs.outputs[0].links): nt.links.remove(_l)
_mixb=nt.nodes.new("ShaderNodeMixRGB"); _mixb.blend_type="MULTIPLY"; _mixb.inputs[0].default_value=0.23  # v11 blotch gentler
_bn=nt.nodes.new("ShaderNodeTexNoise"); _bn.inputs["Scale"].default_value=2.6; _bn.inputs["Detail"].default_value=4; _bn.inputs["Roughness"].default_value=0.8
nt.links.new(tc.outputs["Object"],_bn.inputs["Vector"])
_br=nt.nodes.new("ShaderNodeValToRGB")
_br.color_ramp.elements[0].position=0.25; _br.color_ramp.elements[0].color=(0.71,0.80,1.0,1)  # v12 cool blotch end lifted, less murk
_br.color_ramp.elements[1].position=0.75; _br.color_ramp.elements[1].color=(1.045,0.995,0.915,1)  # v11 warm end near-neutral
nt.links.new(_bn.outputs["Fac"],_br.inputs["Fac"])
nt.links.new(_hs.outputs[0],_mixb.inputs[1]); nt.links.new(_br.outputs[0],_mixb.inputs[2])
# edge exclusion: bare silicon ring near rim (UV radius)
_vm=nt.nodes.new("ShaderNodeVectorMath"); _vm.operation="DISTANCE"; _vm.inputs[1].default_value=(0.5,0.5,0)
nt.links.new(tc.outputs["UV"],_vm.inputs[0])
_emr=nt.nodes.new("ShaderNodeMapRange"); _emr.inputs["From Min"].default_value=0.468; _emr.inputs["From Max"].default_value=0.494
_emr.inputs["To Min"].default_value=0.0; _emr.inputs["To Max"].default_value=1.0
nt.links.new(_vm.outputs["Value"],_emr.inputs["Value"])
_mixe=nt.nodes.new("ShaderNodeMixRGB"); _mixe.inputs[2].default_value=(0.10,0.13,0.18,1)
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
grain(mat_label,420,0.22,0.00005,0.34,0.66); edge_wear(mat_label,worn=(0.20,0.20,0.21),lo=0.55,hi=0.85)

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

def lathe(name,loc,profile,mat,seg=48):
    """profile=[(r,z),...] bottom->top, UV u around / v along profile."""
    verts=[]; faces=[]; uvs=[]
    for r,z in profile:
        for i in range(seg):
            a=i/seg*2*math.pi; verts.append((r*math.cos(a),r*math.sin(a),z))
    for j in range(len(profile)-1):
        for i in range(seg):
            a=j*seg+i; b=j*seg+(i+1)%seg; faces.append((a,b,b+seg,a+seg))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    uv=me.uv_layers.new(name="UV")
    for loop in me.loops:
        vi=loop.vertex_index; uv.data[loop.index].uv=((vi%seg)/seg,(vi//seg)/max(1,len(profile)-1))
    o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); o.location=loc
    if mat: me.materials.append(mat)
    bpy.context.view_layer.objects.active=o; o.select_set(True)
    bpy.ops.object.shade_auto_smooth(angle=0.6); o.select_set(False)
    return o
def bottle_profile(r,h):
    return [(0.001,0),(r*0.86,0),(r*0.985,h*0.012),(r,h*0.06),(r,h*0.62),
            (r*0.97,h*0.72),(r*0.78,h*0.82),(r*0.46,h*0.90),(r*0.40,h*0.93),
            (r*0.40,h*0.985),(r*0.44,h*0.995),(r*0.44,h),(0.001,h)]
_label_mats={}
def bottle_label_mat(idx):
    if idx not in _label_mats:
        m=bpy.data.materials.new(f"BottleLabel{idx}"); m.use_nodes=True
        b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value=0.82
        t=m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image=bpy.data.images.load(os.path.join(HERE,f"bottle_label_v11_{idx%4}.png"))
        tc=m.node_tree.nodes.new("ShaderNodeTexCoord")
        m.node_tree.links.new(tc.outputs["UV"],t.inputs["Vector"])
        m.node_tree.links.new(t.outputs["Color"],b.inputs["Base Color"])
        _label_mats[idx]=m
    return _label_mats[idx]

# backdrop: dark sweep pushed back; faint frosted cleanroom panels + light
# strip far behind, defocused by DOF = depth cue only, no fake room detail.
# Left stays darkest for copy space.
mat_wall=pbr("LabWall","painted_plaster_wall",tint=(0.46,0.53,0.61),repeat=(2.2,1.3),bump_s=0.85)
mat_bench_top=pbr("BenchTop","concrete_floor_painted",tint=(0.30,0.35,0.40),repeat=(4.5,3),rough_mul=0.88,bump_s=0.6)
mat_esd=pbr("ESDMat","rubber_tiles",tint=(0.055,0.11,0.105),repeat=(9,7.5),rough_mul=0.98,bump_s=0.75)  # v17 bump up
# v15 ESD mat left foreground was the clean/smooth field: large+medium
# handling wear multiply over the rubber PBR (mean ~held, DOF-scale patches)
_ent=mat_esd.node_tree; _eb=_ent.nodes["Principled BSDF"]; _etc=_ent.nodes.new("ShaderNodeTexCoord")
_en=_ent.nodes.new("ShaderNodeTexNoise"); _en.inputs["Scale"].default_value=2.1  # v16 broader patches
_en.inputs["Detail"].default_value=2.6; _en.inputs["Roughness"].default_value=0.85  # v16 less fine detail for DOF to erase
_ent.links.new(_etc.outputs["Object"],_en.inputs["Vector"])
_er=_ent.nodes.new("ShaderNodeValToRGB")
_er.color_ramp.elements[0].position=0.37; _er.color_ramp.elements[0].color=(0.57,0.59,0.62,1)  # v17 lift  # v16b mean back  # v16
_er.color_ramp.elements[1].position=0.63; _er.color_ramp.elements[1].color=(1.74,1.74,1.69,1)  # v17 lift  # v16b  # v16 mean ~held, patch contrast up
_ent.links.new(_en.outputs["Fac"],_er.inputs["Fac"])
_eold=[l.from_socket for l in _eb.inputs["Base Color"].links][0]
for _l in list(_eb.inputs["Base Color"].links): _ent.links.remove(_l)
_emul=_ent.nodes.new("ShaderNodeMixRGB"); _emul.blend_type="MULTIPLY"; _emul.inputs[0].default_value=1.0
_ent.links.new(_eold,_emul.inputs[1]); _ent.links.new(_er.outputs["Color"],_emul.inputs[2])
_ent.links.new(_emul.outputs[0],_eb.inputs["Base Color"])
# v17 mid-scale handling texture (smooth-field fix): 2-4cm patches + fine mottle
_en2=_ent.nodes.new("ShaderNodeTexNoise"); _en2.inputs["Scale"].default_value=21.0
_en2.inputs["Detail"].default_value=5.0; _en2.inputs["Roughness"].default_value=0.88
_ent.links.new(_etc.outputs["Object"],_en2.inputs["Vector"])
_er2=_ent.nodes.new("ShaderNodeValToRGB")
_er2.color_ramp.elements[0].position=0.34; _er2.color_ramp.elements[0].color=(0.74,0.76,0.79,1)  # v17b
_er2.color_ramp.elements[1].position=0.66; _er2.color_ramp.elements[1].color=(1.26,1.26,1.23,1)  # v17b
_ent.links.new(_en2.outputs["Fac"],_er2.inputs["Fac"])
_eold2=[l.from_socket for l in _eb.inputs["Base Color"].links][0]
for _l in list(_eb.inputs["Base Color"].links): _ent.links.remove(_l)
_emul2=_ent.nodes.new("ShaderNodeMixRGB"); _emul2.blend_type="MULTIPLY"; _emul2.inputs[0].default_value=1.0
_ent.links.new(_eold2,_emul2.inputs[1]); _ent.links.new(_er2.outputs["Color"],_emul2.inputs[2])
_ent.links.new(_emul2.outputs[0],_eb.inputs["Base Color"])
_erm=_ent.nodes.new("ShaderNodeMapRange"); _erm.inputs["From Min"].default_value=0.37; _erm.inputs["From Max"].default_value=0.63
_erm.inputs["To Min"].default_value=0.96; _erm.inputs["To Max"].default_value=0.58  # v16 worn patches semi-polished
_ent.links.new(_en.outputs["Fac"],_erm.inputs["Value"])
_eoldr=[l.from_socket for l in _eb.inputs["Roughness"].links][0]
for _l in list(_eb.inputs["Roughness"].links): _ent.links.remove(_l)
_ermul=_ent.nodes.new("ShaderNodeMixRGB"); _ermul.blend_type="MULTIPLY"; _ermul.inputs[0].default_value=1.0
_ent.links.new(_eoldr,_ermul.inputs[1]); _ent.links.new(_erm.outputs["Result"],_ermul.inputs[2])
_ent.links.new(_ermul.outputs[0],_eb.inputs["Roughness"])
box("Backdrop",(0,0.72,0.16),(1.05,0.02,0.62),mat_wall,0)
box("Table",(0,0.02,-0.075),(0.95,0.62,0.014),mat_bench_top,0.003)
box("ESDMat",(0.02,-0.01,-0.0595),(0.44,0.36,0.0016),mat_esd,0.001)
box("BenchFrontEdge",(0,-0.585,-0.082),(0.95,0.012,0.021),mat_darksteel if False else mat_bench_top,0.002)
box("Skirting",(0,0.685,-0.045),(1.05,0.015,0.045),mat_bench_top,0.001)
def panel(name,loc,scale,strength):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(0.05,0.07,0.09,1); b.inputs["Roughness"].default_value=0.9
    if "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value=(0.45,0.58,0.72,1)
        b.inputs["Emission Strength"].default_value=strength
    return box(name,loc,scale,m,0)
# distant bench silhouette line behind wafer (soft, low contrast)
mat_bench=pbr("BenchFar","painted_plaster_wall",tint=(0.19,0.24,0.29),repeat=(4,1),rough_mul=0.95,bump_s=0.7)
box("BenchFar",(0,0.47,-0.005),(0.85,0.05,0.045),mat_bench,0.004)
# ---- real lab context (all background, DOF-blurred, dim) ----
mat_housing,_hb=principled("PaintedHousing",(0.10,0.105,0.11),0.25,0.58)
_hnt=mat_housing.node_tree; _htc=_hnt.nodes.new("ShaderNodeTexCoord")
_hn=_hnt.nodes.new("ShaderNodeTexNoise"); _hn.inputs["Scale"].default_value=55
_hn.inputs["Detail"].default_value=6; _hn.inputs["Roughness"].default_value=0.92
_hr=_hnt.nodes.new("ShaderNodeValToRGB")
_hr.color_ramp.elements[0].position=0.34; _hr.color_ramp.elements[0].color=(0.085,0.090,0.096,1)
_hr.color_ramp.elements[1].position=0.74; _hr.color_ramp.elements[1].color=(0.20,0.205,0.21,1)  # scuffed paint
_hnt.links.new(_htc.outputs["Object"],_hn.inputs["Vector"])
_hnt.links.new(_hn.outputs["Fac"],_hr.inputs["Fac"])
_hsep=_hnt.nodes.new("ShaderNodeSeparateXYZ"); _hnt.links.new(_htc.outputs["Object"],_hsep.inputs["Vector"])
_hgr=_hnt.nodes.new("ShaderNodeValToRGB")  # grime: dark at base, worn lighter above
_hgr.color_ramp.elements[0].position=0.08; _hgr.color_ramp.elements[0].color=(0.048,0.051,0.055,1)  # v11 base lifted
_hgr.color_ramp.elements[1].position=0.85; _hgr.color_ramp.elements[1].color=(0.150,0.155,0.161,1)
_hzm=_hnt.nodes.new("ShaderNodeMapRange"); _hzm.inputs["From Min"].default_value=-0.24; _hzm.inputs["From Max"].default_value=0.34
_hnt.links.new(_hsep.outputs["Z"],_hzm.inputs["Value"]); _hnt.links.new(_hzm.outputs["Result"],_hgr.inputs["Fac"])  # v11 real Z span
_hmix=_hnt.nodes.new("ShaderNodeMixRGB"); _hmix.inputs[0].default_value=0.52
_hnt.links.new(_hr.outputs["Color"],_hmix.inputs[1]); _hnt.links.new(_hgr.outputs["Color"],_hmix.inputs[2])
_hnt.links.new(_hmix.outputs[0],_hb.inputs["Base Color"])
_hmr=_hnt.nodes.new("ShaderNodeMapRange"); _hmr.inputs["From Min"].default_value=0.3; _hmr.inputs["From Max"].default_value=0.8
_hmr.inputs["To Min"].default_value=0.66; _hmr.inputs["To Max"].default_value=0.38
_hnt.links.new(_hn.outputs["Fac"],_hmr.inputs["Value"]); _hnt.links.new(_hmr.outputs["Result"],_hb.inputs["Roughness"])
_hbump=_hnt.nodes.new("ShaderNodeBump"); _hbump.inputs["Strength"].default_value=0.55; _hbump.inputs["Distance"].default_value=0.00010
_hnt.links.new(_hn.outputs["Fac"],_hbump.inputs["Height"]); _hnt.links.new(_hbump.outputs["Normal"],_hb.inputs["Normal"])
mat_housing2,_hb2=principled("PaintedHousing2",(0.055,0.058,0.062),0.25,0.62); grain(mat_housing2,420,0.20,0.00008,0.48,0.70)
_h2nt=mat_housing2.node_tree; _h2tc=_h2nt.nodes.new("ShaderNodeTexCoord")
_h2sep=_h2nt.nodes.new("ShaderNodeSeparateXYZ"); _h2nt.links.new(_h2tc.outputs["Object"],_h2sep.inputs["Vector"])
_h2gr=_h2nt.nodes.new("ShaderNodeValToRGB")
_h2gr.color_ramp.elements[0].position=0.05; _h2gr.color_ramp.elements[0].color=(0.052,0.055,0.059,1)  # v11 column no longer near-black
_h2gr.color_ramp.elements[1].position=0.9; _h2gr.color_ramp.elements[1].color=(0.128,0.133,0.139,1)
_h2zm=_h2nt.nodes.new("ShaderNodeMapRange"); _h2zm.inputs["From Min"].default_value=-0.24; _h2zm.inputs["From Max"].default_value=0.34
_h2nt.links.new(_h2sep.outputs["Z"],_h2zm.inputs["Value"]); _h2nt.links.new(_h2zm.outputs["Result"],_h2gr.inputs["Fac"]); _h2nt.links.new(_h2gr.outputs["Color"],_hb2.inputs["Base Color"])
mat_rubber,_=principled("Rubber",(0.008,0.008,0.009),0.0,0.88); grain(mat_rubber,500,0.3,0.0001,0.78,0.95)
mat_alu,_=principled("BrushedAlu",(0.30,0.32,0.35),0.92,0.42,0.7); grain(mat_alu,1100,0.14,0.00004,0.32,0.55)
mat_darksteel,_=principled("DarkSteel",(0.09,0.095,0.105),0.9,0.46,0.5); grain(mat_darksteel,800,0.16,0.00005,0.36,0.58)
# monitor: physical screen — real UI texture, glass front w/ reflection, LED
from mathutils import Quaternion as _Quat
def screen_plane(name, loc, w, h, mat, yaw=0.10):
    bpy.ops.mesh.primitive_plane_add(location=loc)
    o = bpy.context.object; o.name = name; o.scale = (w, h, 1)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = _Quat((0,0,1), yaw) @ _Quat((1,0,0), math.pi/2)
    o.data.materials.append(mat); return o
box("Monitor",(-0.195,0.360,0.062),(0.165,0.016,0.098),mat_housing2,0.006,rot=(0,0,0.10))
_ms=bpy.data.materials.new("MonitorScreen"); _ms.use_nodes=True
_mb=_ms.node_tree.nodes["Principled BSDF"]; _mb.inputs["Roughness"].default_value=0.32
_mt=_ms.node_tree.nodes.new("ShaderNodeTexImage")
_mt.image=bpy.data.images.load(os.path.join(HERE,"monitor_ui_v9.png"))
_mtc=_ms.node_tree.nodes.new("ShaderNodeTexCoord")
_ms.node_tree.links.new(_mtc.outputs["UV"],_mt.inputs["Vector"])
_ms.node_tree.links.new(_mt.outputs["Color"],_mb.inputs["Base Color"])
_ms.node_tree.links.new(_mt.outputs["Color"],_mb.inputs["Emission Color"])
_mb.inputs["Emission Strength"].default_value=0.92
screen_plane("MonitorScreen",(-0.195+0.0016,0.360-0.0165,0.066),0.152,0.0855,_ms)
_gl=bpy.data.materials.new("ScreenGlass"); _gl.use_nodes=True
_gb=_gl.node_tree.nodes["Principled BSDF"]
_gb.inputs["Base Color"].default_value=(0.9,0.95,1.0,1); _gb.inputs["Roughness"].default_value=0.10
_gnt=_gl.node_tree; _gtc=_gnt.nodes.new("ShaderNodeTexCoord")
_gn=_gnt.nodes.new("ShaderNodeTexNoise"); _gn.inputs["Scale"].default_value=26; _gn.inputs["Detail"].default_value=5
_gmr=_gnt.nodes.new("ShaderNodeMapRange"); _gmr.inputs["From Min"].default_value=0.35; _gmr.inputs["From Max"].default_value=0.75
_gmr.inputs["To Min"].default_value=0.03; _gmr.inputs["To Max"].default_value=0.16  # fingerprint smudge patches
_gnt.links.new(_gtc.outputs["Object"],_gn.inputs["Vector"])
_gnt.links.new(_gn.outputs["Fac"],_gmr.inputs["Value"]); _gnt.links.new(_gmr.outputs["Result"],_gb.inputs["Roughness"])
_gb.inputs["Alpha"].default_value=0.045; _gb.inputs["Metallic"].default_value=0.0
if "Coat Weight" in _gb.inputs: _gb.inputs["Coat Weight"].default_value=1.0; _gb.inputs["Coat Roughness"].default_value=0.04
screen_plane("ScreenGlass",(-0.195+0.0019,0.360-0.0185,0.066),0.152,0.0855,_gl)
box("MonitorNeck",(-0.195,0.385,-0.028),(0.024,0.020,0.042),mat_housing2,0.004,rot=(0,0,0.10))
box("MonitorFoot",(-0.195,0.360,-0.056),(0.085,0.055,0.005),mat_housing2,0.004,rot=(0,0,0.10))
_ledm=bpy.data.materials.new("MonLED"); _ledm.use_nodes=True
_lb=_ledm.node_tree.nodes["Principled BSDF"]
_lb.inputs["Emission Color"].default_value=(0.3,1.0,0.55,1); _lb.inputs["Emission Strength"].default_value=2.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=0.0016,location=(-0.065,0.335,-0.028))
bpy.context.object.name="MonLED"; bpy.context.object.data.materials.append(_ledm)
# wafer cassette (FOUP-like) left-mid, slot lines on front
mat_foup,_=principled("FOUP",(0.16,0.17,0.18),0.0,0.55); grain(mat_foup,300,0.2,0.0001,0.45,0.65)
box("Cassette",(-0.245,0.27,-0.02),(0.065,0.05,0.06),mat_foup,0.008,rot=(0,0,-0.12))
for _i in range(6):
    box(f"CassSlot{_i}",(-0.245+0.006*math.sin(0.12),0.218, -0.065+_i*0.020),(0.052,0.002,0.0025),mat_rubber,0.001,rot=(0,0,-0.12))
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
    _r.color_ramp.elements[0].position=0.54; _r.color_ramp.elements[0].color=(*_base,1)
    _r.color_ramp.elements[1].position=0.85; _r.color_ramp.elements[1].color=(0.115,0.115,0.12,1)
    _nt.links.new(_tc.outputs["Object"],_n.inputs["Vector"])
    _nt.links.new(_n.outputs["Fac"],_r.inputs["Fac"]); _nt.links.new(_r.outputs["Color"],_b.inputs["Base Color"])
box("WallOutlet",(0.24,0.688,0.02),(0.045,0.008,0.03),_mat_sticker,0.002)
# tweezers resting on stage plate left of chuck
for _s in (-1,1):
    box(f"Tweezer{_s}",(-0.155+_s*0.004,-0.085,-0.0175),(0.0016,0.055,0.0012),mat_darksteel,0.0004,rot=(0,0,0.35+_s*0.045))
# screwdriver on bench right foreground
cyl("ScrewHandle",(0.27,-0.14,-0.052),0.011,0.075,principled("HandleBlue",(0.03,0.08,0.16),0.0,0.5)[0],32,0.003).rotation_euler=(math.radians(90),0,0.5)
cyl("ScrewShaft",(0.235,-0.085,-0.055),0.003,0.07,mat_darksteel,24,0.001).rotation_euler=(math.radians(90),0,0.5)

# ---- v7 lab dressing: shelf w/ irregular bottles+boxes, lamp, notes, cables ----
import random as _dr; _drr=_dr.Random(23)
mat_shelf,_=principled("ShelfSteel",(0.048,0.052,0.058),0.7,0.64); grain(mat_shelf,500,0.28,0.00010,0.46,0.76)
for _sx in (-0.06,0.26):
    box(f"ShelfUpright{_sx}",(_sx,0.60,0.10),(0.014,0.09,0.30),mat_shelf,0.002)
for _sz in (-0.02,0.16,0.34):
    box(f"ShelfBoard{_sz}",(0.10,0.60,_sz),(0.175,0.10,0.008),mat_shelf,0.002)
_bottle_cols=[(0.105,0.062,0.030),(0.040,0.075,0.082),(0.135,0.138,0.14),(0.052,0.088,0.062),(0.125,0.108,0.078),(0.072,0.072,0.105)]
for _si,_sz in enumerate((-0.02,0.16,0.34)):
    _x=-0.035
    while _x<0.215:
        if _drr.random()<0.30:  # storage box, slight rotation
            _bw=_drr.uniform(0.045,0.075); _bh=_drr.uniform(0.05,0.10)
            _bm,_=principled(f"StoreBox{_si}_{_x:.2f}",_drr.choice([(0.115,0.108,0.092),(0.082,0.10,0.125),(0.128,0.122,0.115)]),0.0,0.8)
            box(f"StoreBox{_si}_{_x:.2f}",(_x+_bw/2,0.60,_sz+0.008+_bh/2),(_bw/2,0.075,_bh/2),_bm,0.003,rot=(0,0,_drr.uniform(-0.03,0.03)))
            _x+=_bw+0.008
        else:
            _br=_drr.uniform(0.016,0.028); _bh=_drr.uniform(0.07,0.15); _byy=0.60+_drr.uniform(-0.02,0.02)
            _bm,_=principled(f"ShelfBottle{_si}_{_x:.2f}",_drr.choice(_bottle_cols),0.0,_drr.uniform(0.14,0.32))
            lathe(f"ShelfBottle{_si}_{_x:.2f}",(_x+_br,_byy,_sz+0.008),bottle_profile(_br,_bh),_bm,36)
            cyl(f"ShelfCap{_si}_{_x:.2f}",(_x+_br,_byy,_sz+0.008+_bh+0.007),_br*0.50,0.018,mat_rubber,20,0.002)
            _slo=cyl(f"ShelfLabel{_si}_{_x:.2f}",(_x+_br,_byy,_sz+0.008+_bh*0.38),_br*1.04,_bh*0.58,bottle_label_mat(_si+int(_x*40)),36,0)
            _slo.rotation_euler=(0,0,-0.38+_drr.uniform(-0.45,0.45))
            _x+=_br*2+_drr.uniform(0.006,0.03)
# warm desk lamp right-back (practical light, colour contrast)
cyl("LampBase",(0.235,0.40,-0.052),0.045,0.014,mat_darksteel,40,0.003)
_cu2=bpy.data.curves.new("LampArm","CURVE"); _cu2.dimensions="3D"; _cu2.bevel_depth=0.006; _cu2.bevel_resolution=3
_sp2=_cu2.splines.new("BEZIER"); _sp2.bezier_points.add(2)
for _bp,_co in zip(_sp2.bezier_points,[(0.235,0.40,-0.045),(0.25,0.39,0.09),(0.20,0.36,0.16)]):
    _bp.co=_co; _bp.handle_left_type="AUTO"; _bp.handle_right_type="AUTO"
_la=bpy.data.objects.new("LampArm",_cu2); sc.collection.objects.link(_la); _cu2.materials.append(mat_darksteel)
bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=0.052,radius2=0.020,depth=0.075,location=(0.19,0.35,0.175))
_sh=bpy.context.object; _sh.name="LampShade"; _sh.rotation_euler=(0.9,0,0.5); _sh.data.materials.append(mat_darksteel)
_bulb=bpy.data.materials.new("LampBulb"); _bulb.use_nodes=True
_bb=_bulb.node_tree.nodes["Principled BSDF"]
_bb.inputs["Emission Color"].default_value=(1.0,0.72,0.42,1); _bb.inputs["Emission Strength"].default_value=3.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=10,radius=0.016,location=(0.182,0.335,0.158))
bpy.context.object.name="LampBulb"; bpy.context.object.data.materials.append(_bulb)
# paper notes pinned on wall (irregular, real text texture)
_notem=bpy.data.materials.new("PaperNote"); _notem.use_nodes=True
_nb=_notem.node_tree.nodes["Principled BSDF"]; _nb.inputs["Roughness"].default_value=0.9
_nt2=_notem.node_tree.nodes.new("ShaderNodeTexImage")
_nt2.image=bpy.data.images.load(os.path.join(HERE,"paper_note_v7.png"))
_ntc=_notem.node_tree.nodes.new("ShaderNodeTexCoord")
_notem.node_tree.links.new(_ntc.outputs["UV"],_nt2.inputs["Vector"])
_notem.node_tree.links.new(_nt2.outputs["Color"],_nb.inputs["Base Color"])
screen_plane("PaperNote1",(-0.30,0.688,0.31),0.055,0.069,_notem,yaw=0.045)
screen_plane("PaperNote2",(-0.185,0.690,0.24),0.048,0.060,_notem,yaw=-0.06)
# hanging cables from monitor + shelf (catenary-ish curves)
def hang_cable(name, pts, r=0.0035):
    cu=bpy.data.curves.new(name,"CURVE"); cu.dimensions="3D"; cu.bevel_depth=r; cu.bevel_resolution=3
    sp=cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts)-1)
    for bp,co in zip(sp.bezier_points,pts):
        bp.co=co; bp.handle_left_type="AUTO"; bp.handle_right_type="AUTO"
    o=bpy.data.objects.new(name,cu); sc.collection.objects.link(o); cu.materials.append(mat_rubber); return o
hang_cable("MonCable",[(-0.30,0.385,0.02),(-0.33,0.40,-0.06),(-0.26,0.38,-0.10),(-0.16,0.36,-0.058)])
hang_cable("ShelfCable",[(0.24,0.58,0.30),(0.29,0.55,0.12),(0.27,0.50,-0.04),(0.20,0.42,-0.058)])
hang_cable("StageCable",[(0.33,0.03,-0.045),(0.40,-0.02,-0.055),(0.44,-0.12,-0.058),(0.40,-0.24,-0.058)],0.0045)
hang_cable("ESDCord",[(-0.36,-0.28,-0.057),(-0.44,-0.36,-0.058),(-0.52,-0.30,-0.058)],0.0022)
# keyboard keys (irregular grid reads real when blurred) + mouse
for _kr in range(4):
    for _kc in range(13):
        _kx=-0.16+(_kc-6)*0.0215; _ky=0.30+(_kr-1.5)*0.0215
        _ca,_sa=math.cos(0.16),math.sin(0.16)
        box(f"Key{_kr}_{_kc}",(-0.16+(_kx+0.16)*_ca-(_ky-0.30)*_sa,0.30+(_kx+0.16)*_sa+(_ky-0.30)*_ca,-0.0405),
            (0.0085,0.0085,0.0035),mat_housing2,0.0012,rot=(0,0,0.16))
bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=14,radius=0.032,location=(0.055,0.295,-0.048))
_mo=bpy.context.object; _mo.name="Mouse"; _mo.scale=(0.72,1.05,0.42); _mo.rotation_euler=(0,0,-0.25)
_mo.data.materials.append(mat_housing2); bpy.ops.object.shade_smooth()
for _i in range(7):  # scope housing vent slots (right face, in frame edge)
    box(f"HousingVent{_i}",(0.168,0.008,0.245+_i*0.011),(0.045,0.003,0.0028),mat_rubber,0.0008)
box("HousingLabel",(0.145,0.007,0.300),(0.038,0.003,0.020),_mat_sticker,0.0005,rot=(0,0,-0.02))
for _i in range(3):
    box(f"HousingLabelLine{_i}",(0.145,0.004,0.308-_i*0.008),(0.028,0.002,0.0018),mat_rubber,0)
box("CassetteLabel",(-0.245,0.216,0.028),(0.042,0.003,0.026),_mat_sticker,0.0005,rot=(0,0,-0.12))
# foreground out-of-focus cassette corner bottom-left (depth, real lab clutter)
box("FGCassette",(-0.34,-0.30,-0.045),(0.11,0.09,0.075),mat_foup,0.010,rot=(0,0,0.30))
for _i in range(5):
    box(f"FGSlot{_i}",(-0.30,-0.225,-0.085+_i*0.026),(0.085,0.004,0.0035),mat_rubber,0.001,rot=(0,0,0.30))
hang_cable("FGCable",[(0.34,-0.34,-0.058),(0.20,-0.40,-0.058),(0.02,-0.36,-0.058),(-0.12,-0.42,-0.058)],0.004)
for _bi,(_bx,_bh,_br,_bc) in enumerate(((-0.02,0.11,0.024,(0.16,0.085,0.03)),(0.035,0.085,0.019,(0.05,0.11,0.12)),(0.085,0.13,0.027,(0.22,0.225,0.23)),(0.145,0.09,0.020,(0.07,0.13,0.085)))):
    _bm,_bb=principled(f"BenchBottle{_bx}",tuple(c*0.62 for c in _bc),0.0,0.16)
    if "Coat Weight" in _bb.inputs: _bb.inputs["Coat Weight"].default_value=0.65; _bb.inputs["Coat Roughness"].default_value=0.20
    grain(_bm,320,0.18,0.00007,0.10,0.30)
    _tilt=_drr.uniform(-0.012,0.012)
    _by=0.44+_drr.uniform(-0.006,0.006)
    _bo=lathe(f"BenchBottle{_bx}",(_bx,_by,0.04),bottle_profile(_br,_bh),_bm,48)
    _bo.rotation_euler=(_tilt,0,_drr.uniform(0,6.28))
    cyl(f"BenchLiquid{_bx}",(_bx,_by,0.04+_bh*0.30),_br*0.965,_bh*0.56,
        principled(f"Liquid{_bx}",tuple(c*0.4 for c in _bc),0.0,0.35)[0],36,0)
    _capm,_=principled(f"BenchCap{_bx}",_drr.choice([(0.10,0.10,0.11),(0.16,0.05,0.04),(0.05,0.09,0.14),(0.13,0.11,0.05)]),0.0,0.55)
    cyl(f"BenchBottleCap{_bx}",(_bx,_by,0.04+_bh+0.007),_br*0.50,0.018,_capm,28,0.002)
    for _ki in range(18):
        _ka=_ki/18*2*math.pi
        box(f"CapKnurl{_bx}_{_ki}",(_bx+_br*0.51*math.cos(_ka),_by+_br*0.51*math.sin(_ka),0.04+_bh+0.007),
            (0.0011,0.0011,0.0075),_capm,0.0003,rot=(0,0,_ka))
    _lo2=cyl(f"BenchBottleLabel{_bx}",(_bx,_by,0.04+_bh*0.38),_br*1.04,_bh*0.60,bottle_label_mat(_bi),48,0)
    _lo2.rotation_euler=(0,0,-0.38+_drr.uniform(-0.14,0.14))
# ---- v8 depth: wall panel seams, conduit, second rack, shelf brackets ----
for _px in (-0.52,-0.18,0.16,0.50):  # cleanroom wall panel seams
    box(f"WallSeam{_px}",(_px,0.697,0.16),(0.0022,0.004,0.60),mat_rubber,0)
box("WallSeamH",(0,0.697,0.42),(1.05,0.004,0.0022),mat_rubber,0)
cyl("Conduit",(0,0.665,0.50),0.011,1.7,mat_darksteel,20,0.001).rotation_euler=(0,math.radians(90),0)
for _cx2 in (-0.5,-0.1,0.3,0.65):
    box(f"ConduitClip{_cx2}",(_cx2,0.672,0.50),(0.016,0.010,0.030),mat_housing2,0.001)
hang_cable("WallCableDrop",[(0.30,0.66,0.50),(0.33,0.64,0.30),(0.29,0.60,0.08),(0.26,0.55,-0.04)],0.0032)
for _sx in (-0.06,0.26):  # shelf brackets + darker board edge strip
    for _sz in (-0.02,0.16,0.34):
        box(f"ShelfBracket{_sx}_{_sz}",(_sx+0.02,0.545,_sz-0.028),(0.010,0.045,0.006),mat_darksteel,0.001,rot=(0.7,0,0))
for _sz in (-0.02,0.16,0.34):
    box(f"ShelfEdge{_sz}",(0.10,0.498,_sz),(0.175,0.003,0.010),mat_darksteel,0.001)
# second darker rack far right-back (depth layer)
mat_rack,_=principled("RackDark",(0.055,0.06,0.068),0.6,0.62); grain(mat_rack,420,0.2,0.00008,0.5,0.72)
for _rx in (0.42,0.72):
    box(f"RackUpright{_rx}",(_rx,0.62,0.12),(0.013,0.08,0.32),mat_rack,0.002)
for _rz in (0.0,0.20,0.40):
    box(f"RackBoard{_rz}",(0.57,0.62,_rz),(0.16,0.09,0.008),mat_rack,0.002)
    _rx2=0.45
    while _rx2<0.66:
        _bw=_drr.uniform(0.05,0.09); _bh=_drr.uniform(0.06,0.13)
        _bm,_=principled(f"RackBox{_rz}_{_rx2:.2f}",_drr.choice([(0.16,0.17,0.19),(0.20,0.18,0.15),(0.13,0.16,0.20)]),0.0,0.82)
        box(f"RackBox{_rz}_{_rx2:.2f}",(_rx2+_bw/2,0.62,_rz+0.008+_bh/2),(_bw/2,0.07,_bh/2),_bm,0.003,rot=(0,0,_drr.uniform(-0.02,0.02)))
        _rx2+=_bw+0.01
# housing seams/screws/handle/fan grill (front face reads manufactured)
box("HousingSeam",(0.215,0.0085,0.275),(0.113,0.002,0.0022),mat_rubber,0)
box("HousingSeamV",(0.215,0.0085,0.275),(0.0022,0.002,0.063),mat_rubber,0)
for _hx,_hz in ((0.115,0.222),(0.315,0.222),(0.115,0.328),(0.315,0.328)):
    cyl(f"HousingScrew{_hx}_{_hz}",(_hx,0.007,_hz),0.0032,0.002,mat_darksteel,20,0.0005).rotation_euler=(math.radians(90),0,0)
box("HousingHandle",(0.215,0.002,0.345),(0.055,0.008,0.007),mat_darksteel,0.002)
for _i in range(5):  # fan grill rings on column front
    torus(f"FanRing{_i}",(0.275,0.118,0.10),0.012+_i*0.009,0.0016,mat_rubber).rotation_euler=(math.radians(90),0,0)
box("WarnLabel",(0.155,0.007,0.205),(0.030,0.0025,0.016),principled("WarnYellow",(0.55,0.42,0.06),0.0,0.7)[0],0.0005,rot=(0,0,0.015))
# chuck engraved label plate + dust ring on stage plate
box("ChuckPlate",(0.045,-0.1365,-0.004),(0.030,0.002,0.007),mat_darksteel,0.0008)
# bench scuffs: dark streak decals on bench top near stage
for _i in range(24):
    box(f"BenchScuff{_i}",(_drr.uniform(-0.42,0.42),_drr.uniform(-0.34,0.20),-0.0602),
        (_drr.uniform(0.02,0.09),0.0016,0.0004),mat_rubber,0,rot=(0,0,_drr.uniform(0,3.14)))
# ---- v8c: BenchFar drawer front (kills grey slab) + real clutter ----
_mat_drawer=pbr("DrawerFront","painted_plaster_wall",tint=(0.20,0.23,0.26),repeat=(5,2.2),rough_mul=0.8,metal=0.45,bump_s=0.55)
_mat_drawer2=pbr("DrawerFront2","painted_plaster_wall",tint=(0.16,0.185,0.215),repeat=(5,2.2),rough_mul=0.85,metal=0.45,bump_s=0.55)
for _di,_dx in enumerate((-0.42,-0.14,0.14,0.42)):
    _proud=0.012 if _di==2 else 0.0  # one drawer left slightly open
    box(f"Drawer{_di}",(_dx,0.416-_proud,-0.006),(0.132,0.006,0.040),
        _mat_drawer if _di%2==0 else _mat_drawer2,0.002)
    if _proud: box("DrawerGap",(_dx,0.424,0.036),(0.132,0.004,0.004),mat_rubber,0)
    # inset panel frame (relief, catches grazing light) + recessed pull channel
    _fy=0.409-_proud
    box(f"DrawerFrameT{_di}",(_dx,_fy,0.028),(0.118,0.0035,0.0032),mat_darksteel,0.001)
    box(f"DrawerFrameB{_di}",(_dx,_fy,-0.040),(0.118,0.0035,0.0032),mat_darksteel,0.001)
    box(f"DrawerFrameL{_di}",(_dx-0.118,_fy,-0.006),(0.0032,0.0035,0.034),mat_darksteel,0.001)
    box(f"DrawerFrameR{_di}",(_dx+0.118,_fy,-0.006),(0.0032,0.0035,0.034),mat_darksteel,0.001)
    box(f"DrawerPull{_di}",(_dx,0.408-_proud,0.020),(0.062,0.004,0.006),mat_rubber,0.001)
    box(f"DrawerHandle{_di}",(_dx,0.404-_proud,0.014),(0.055,0.005,0.004),mat_darksteel,0.002)
    box(f"DrawerSeam{_di}",(_dx+0.14,0.412,-0.006),(0.0022,0.004,0.042),mat_rubber,0)
    for _si2 in range(7):
        box(f"DrawerScuffB{_di}_{_si2}",(_dx+_drr.uniform(-0.11,0.11),0.4085-_proud,_drr.uniform(-0.038,0.026)),
            (_drr.uniform(0.008,0.045),0.002,0.0011),mat_rubber if _si2%2 else mat_darksteel,0,
            rot=(0,0,_drr.uniform(-0.35,0.35)))
    for _sx2,_sz2 in ((-0.122,0.032),(0.122,0.032),(-0.122,-0.044),(0.122,-0.044)):
        cyl(f"DrawerScrew{_di}_{_sx2}",(_dx+_sx2,0.408-_proud,_sz2),0.0026,0.002,mat_darksteel,16,0.0004).rotation_euler=(math.radians(90),0,0)
    box(f"DrawerLabel{_di}",(_dx-0.07,0.408-_proud,-0.018),(0.024,0.003,0.008),_mat_drawer2,0.0005)
    for _li in range(2):
        box(f"DrawerLabelLine{_di}_{_li}",(_dx-0.07,0.404-_proud,-0.014-_li*0.008),(0.024,0.002,0.0015),mat_rubber,0)
    box(f"DrawerScuff{_di}",(_dx+_drr.uniform(-0.08,0.08),0.408-_proud,-0.038),
        (_drr.uniform(0.03,0.07),0.003,0.0022),mat_rubber,0,rot=(0,0,_drr.uniform(-0.06,0.06)))
hang_cable("DrawerCable",[(-0.52,0.40,0.03),(-0.38,0.385,-0.03),(-0.20,0.40,0.02),(-0.05,0.39,-0.045)],0.003)
# clutter on BenchFar top (z=0.04): wafer-box stack, binders, bin, papers, spray, coil
for _i in range(3):
    cyl(f"WaferBoxStack{_i}",(-0.30+_i*0.004,0.45,0.048+_i*0.017),0.052,0.016,mat_foup,48,0.003)
    cyl(f"WaferBoxLid{_i}",(-0.30+_i*0.004,0.45,0.057+_i*0.017),0.054,0.003,mat_housing2,48,0.001)
for _i,_bc2 in enumerate([(0.09,0.11,0.16),(0.14,0.09,0.05),(0.07,0.12,0.09),(0.12,0.12,0.125)]):
    _bm2,_=principled(f"Binder{_i}",_bc2,0.0,0.78); grain(_bm2,300,0.2,0.00008,0.68,0.88)
    box(f"Binder{_i}",(0.205+_i*0.026,0.47,0.105),(0.011,0.055,0.065),_bm2,0.002,
        rot=(0,0.10 if _i==3 else _drr.uniform(-0.02,0.02),0))
    box(f"BinderLabel{_i}",(0.205+_i*0.026,0.412,0.125),(0.008,0.003,0.028),_mat_sticker,0.0005)
box("PartsBin",(0.315,0.45,0.065),(0.045,0.040,0.025),principled("BinBlue",(0.045,0.085,0.14),0.0,0.7)[0],0.004,rot=(0,0,-0.08))
for _i in range(6):
    cyl(f"BinPart{_i}",(0.315+_drr.uniform(-0.03,0.03),0.45+_drr.uniform(-0.025,0.025),0.092),
        _drr.uniform(0.004,0.008),0.012,mat_darksteel,16,0.001)
for _i in range(5):
    box(f"PaperStack{_i}",(-0.145+_drr.uniform(-0.003,0.003),0.445,0.042+_i*0.0016),
        (0.052,0.038,0.0007),_mat_sticker,0,rot=(0,0,_drr.uniform(-0.09,0.09)))
box("Clipboard",(-0.145,0.445,0.052),(0.055,0.040,0.002),principled("ClipBoard",(0.10,0.075,0.05),0.0,0.8)[0],0.001,rot=(0,0,0.05))
cyl("SprayBottle",(0.165,0.435,0.085),0.020,0.09,principled("SprayBody",(0.16,0.17,0.175),0.0,0.45)[0],28,0.004)
box("SprayTrigger",(0.165,0.42,0.14),(0.008,0.026,0.010),mat_rubber,0.002,rot=(0.35,0,0))
for _i in range(3):
    torus(f"CableCoil{_i}",(-0.415,0.44,0.046+_i*0.007),0.034-_i*0.003,0.0032,mat_rubber)
# shelf front dust strips + hanging tags (shelf reads used, not slab)
_mat_dust,_=principled("ShelfDust",(0.105,0.10,0.09),0.0,0.95); grain(_mat_dust,600,0.3,0.00006,0.88,0.98)
for _sz in (-0.02,0.16,0.34):
    box(f"ShelfDust{_sz}",(0.10,0.505,_sz+0.009),(0.17,0.006,0.0012),_mat_dust,0)
    for _ti in range(3):
        box(f"ShelfTag{_sz}_{_ti}",(_drr.uniform(-0.03,0.23),0.496,_sz-0.016),
            (0.014,0.002,0.010),_mat_sticker,0.0005,rot=(0,0,_drr.uniform(-0.12,0.12)))
# chuck dust + polished arc scratches on rim (stage group: Chuck* prefix)
for _i in range(46):
    _a=_drr.uniform(math.radians(150),math.radians(390)); _rr2=_drr.uniform(0.152,0.167)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=6,radius=_drr.uniform(0.0004,0.0010),
        location=(0.045+_rr2*math.cos(_a),0.030+_rr2*math.sin(_a),0.0002))
    _do=bpy.context.object; _do.name=f"ChuckDust{_i}"; _do.scale=(1,1,0.35)
    _do.data.materials.append(_mat_dust); _do.visible_shadow=False
_mat_scratch,_=principled("ChuckScratchMetal",(0.27,0.28,0.29),0.95,0.26)
for _i in range(12):  # v11 rim arc scratches fewer
    _a=_drr.uniform(math.radians(170),math.radians(370)); _rr2=_drr.uniform(0.154,0.167)
    box(f"ChuckScratch{_i}",(0.045+_rr2*math.cos(_a),0.030+_rr2*math.sin(_a),0.0004),
        (_drr.uniform(0.005,0.016),0.00022,0.00018),_mat_scratch,0,rot=(0,0,_a+math.pi/2+_drr.uniform(-0.15,0.15)))
# dust film on XY plate corners near chuck
for _i in range(34):  # v12 plate dust moderate
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=6,radius=_drr.uniform(0.001,0.0026),
        location=(_drr.uniform(-0.17,0.26),_drr.uniform(-0.14,0.19),-0.0196))
    _do=bpy.context.object; _do.name=f"XYPlateDust{_i}"; _do.scale=(1,1,0.25)
    _do.data.materials.append(_mat_dust); _do.visible_shadow=False
# housing column two-tone panel + vents + grime streaks (right flat face)
_mat_panel,_=principled("ColumnPanel",(0.082,0.087,0.094),0.3,0.58); grain(_mat_panel,300,0.34,0.00013,0.44,0.72)
_mat_panel_top,_=principled("ColumnPanelTop",(0.108,0.114,0.122),0.3,0.54); grain(_mat_panel_top,260,0.32,0.00015,0.42,0.68)  # v12 upper door lighter
_mat_panel2,_=principled("ColumnPanelLow2",(0.050,0.053,0.058),0.3,0.64); grain(_mat_panel2,300,0.34,0.00013,0.50,0.76)  # v12 lower door clearly darker
box("ColumnPanel",(0.275,0.117,0.185),(0.046,0.004,0.085),_mat_panel,0.003)
box("ColumnPanelLow",(0.275,0.118,0.015),(0.046,0.003,0.055),mat_housing2,0.003)
box("ColumnVentCavity",(0.275,0.104,0.230),(0.027,0.002,0.034),mat_rubber,0.001)  # v13 one dark vent cavity, inside upper door
box("ColumnLabel",(0.275,0.108,0.145),(0.032,0.003,0.020),_mat_sticker,0.0005,rot=(0,0,0.012))  # v12 proud of lower door
for _i in range(3):
    box(f"ColumnLabelLine{_i}",(0.275,0.1045,0.152-_i*0.007),(0.024,0.002,0.0016),mat_rubber,0)
for _i in range(5):
    box(f"GrimeStreak{_i}",(0.245+_i*0.015,0.114,0.055),(0.0022,0.002,0.045),mat_rubber,0)
for _hx,_hz in ((0.235,0.262),(0.315,0.262),(0.235,0.108),(0.315,0.108)):
    cyl(f"ColumnScrew{_hx}_{_hz}",(_hx,0.113,_hz),0.0028,0.002,mat_darksteel,18,0.0005).rotation_euler=(math.radians(90),0,0)
box("HousingBand",(0.215,0.009,0.222),(0.113,0.003,0.010),mat_housing2,0.001)
# v9 housing relief (flat panel -> manufactured stepped enclosure)
box("ColumnPanelStep",(0.275,0.108,0.226),(0.036,0.005,0.041),_mat_panel_top,0.004)  # v12 upper door 10mm proud
box("ColumnPanelStepLow",(0.275,0.112,0.140),(0.036,0.0026,0.038),_mat_panel2,0.003)  # v12 lower door recessed+darker
box("ColumnDoorGap",(0.275,0.107,0.1835),(0.038,0.003,0.0045),mat_rubber,0)  # v12 thick shadow gap survives DOF
box("ColumnStileL",(0.233,0.106,0.185),(0.0045,0.004,0.082),mat_darksteel,0.0015)  # v12 proud left stile, silhouette edge
box("ColumnInnerField",(0.275,0.1015,0.226),(0.026,0.0022,0.029),_mat_panel,0.002)  # v12 raised inner field on upper door
box("ColumnVentCavityFront",(0.275,0.0990,0.230),(0.024,0.0012,0.031),mat_rubber,0.001)  # v13 cavity face proud of field, behind slats
# v13 fine groove removed (blurred to smudge); thick door gap carries the split
_mat_louver,_=principled("LouverSteel",(0.20,0.205,0.215),0.85,0.42); grain(_mat_louver,500,0.2,0.00008,0.34,0.55)
for _i in range(4):  # v13 four thick louvers, 17mm pitch, inside door (z<=0.261<0.267)
    _lz=0.205+_i*0.017
    box(f"ColumnLouver{_i}",(0.275,0.0975,_lz),(0.026,0.005,0.0042),_mat_louver,0.0008,rot=(0.65,0,0))
    box(f"ColumnLouverEdge{_i}",(0.275,0.0935,_lz-0.0045),(0.026,0.0012,0.0011),mat_alu,0.0003)  # light-catching lower edge
box("ColumnHandleRecess",(0.275,0.112,0.062),(0.030,0.003,0.009),mat_rubber,0.001)
box("ColumnHandleBar",(0.275,0.108,0.062),(0.026,0.003,0.0035),mat_darksteel,0.001)
cyl("ColumnPort",(0.248,0.112,0.032),0.006,0.004,mat_rubber,24,0.001).rotation_euler=(math.radians(90),0,0)
cyl("ColumnPlug",(0.248,0.104,0.032),0.0045,0.014,mat_housing2,20,0.001).rotation_euler=(math.radians(90),0,0)
hang_cable("ColumnCable",[(0.248,0.098,0.032),(0.255,0.05,-0.01),(0.28,0.0,-0.052),(0.33,-0.05,-0.057)],0.0032)
box("ColumnFrameT",(0.275,0.110,0.272),(0.048,0.004,0.004),mat_darksteel,0.001)
box("ColumnFrameB",(0.275,0.110,0.098),(0.048,0.004,0.004),mat_darksteel,0.001)
box("ColumnFrameL",(0.227,0.110,0.185),(0.004,0.004,0.087),mat_darksteel,0.001)
box("ColumnFrameR",(0.323,0.110,0.185),(0.004,0.004,0.087),mat_darksteel,0.001)
box("ColumnStepLow",(0.275,0.1135,0.015),(0.038,0.004,0.046),_mat_panel,0.003)
for _hx,_hz in ((0.235,0.262),(0.315,0.262),(0.235,0.108),(0.315,0.108),
                (0.240,-0.028),(0.310,-0.028)):
    cyl(f"ColumnBolt{_hx}_{_hz}",(_hx,0.108,_hz),0.0034,0.003,mat_steel,6,0.0004).rotation_euler=(math.radians(90),0,0)
# v13 fine panel seams removed; large latch + hinges instead
box("ColumnLatch",(0.304,0.104,0.140),(0.006,0.004,0.020),mat_darksteel,0.0015)
box("ColumnLatchSlot",(0.304,0.0995,0.140),(0.002,0.0012,0.012),mat_rubber,0)
for _hz in (0.205,0.250):
    cyl(f"ColumnHinge{_hz}",(0.240,0.104,_hz),0.0045,0.022,mat_darksteel,20,0.001)
box("ColumnLowSeamH",(0.275,0.1085,0.042),(0.038,0.002,0.0032),mat_rubber,0)  # v13 one thick low seam only
box("HousingDoor",(0.215,0.006,0.275),(0.098,0.003,0.052),mat_housing2,0.003)
box("HousingDoorGroove",(0.215,0.0045,0.275),(0.102,0.0015,0.0016),mat_rubber,0)
for _hz in (0.238,0.312):
    cyl(f"HousingHinge{_hz}",(0.118,0.005,_hz),0.004,0.018,mat_darksteel,20,0.001)
box("HousingLatch",(0.302,0.003,0.275),(0.008,0.004,0.016),mat_darksteel,0.001)
for _i in range(10):
    box(f"HousingScuff{_i}",(_drr.uniform(0.13,0.31),0.004,_drr.uniform(0.23,0.32)),
        (_drr.uniform(0.008,0.04),0.0015,0.001),mat_rubber,0,rot=(0,0,_drr.uniform(-0.4,0.4)))
# ---- v9 foreground imperfection density: scratches/stains/dust ----
_mat_stain,_=principled("BenchStain",(0.010,0.012,0.012),0.0,0.92); grain(_mat_stain,300,0.2,0.00006,0.3,0.55)
_mat_scratch2,_=principled("ScratchBright",(0.20,0.205,0.21),0.9,0.42)  # v12b scratch reads on darker plate  # v12 just above plate tone
for _i in range(34):  # v11 foreground scratches halved, shorter
    _on_esd=_drr.random()<0.72
    box(f"FGScratch{_i}",(_drr.uniform(-0.40,0.44),_drr.uniform(-0.34,0.16) if _on_esd else _drr.uniform(-0.55,-0.36),
        -0.05755 if _on_esd else -0.06065),
        (_drr.uniform(0.005,0.020),0.00018,0.00011),
        _mat_scratch2 if _i%5==0 else mat_rubber,0,rot=(0,0,_drr.uniform(0,3.14)))
for _i in range(0):   # v10: stain discs removed (read as puddle)
    cyl(f"FGStain{_i}",(_drr.uniform(-0.36,0.40),_drr.uniform(-0.32,0.14),-0.0577),
        _drr.uniform(0.004,0.014),0.00012,_mat_stain,36,0)
for _i in range(30):   # v12 XY plate scratches moderate
    box(f"XYPlateScratch{_i}",(_drr.uniform(-0.17,0.10) if _i<20 else _drr.uniform(-0.05,0.26),
        _drr.uniform(-0.145,0.02) if _i<20 else _drr.uniform(-0.10,0.20),-0.01968),
        (_drr.uniform(0.005,0.022),0.00024,0.00010),  # v12 clustered visible field
        _mat_scratch2 if _i%4 else mat_rubber,0,rot=(0,0,_drr.uniform(0,3.14)))
for _i in range(0):   # v10: plate stain discs removed
    _a=_drr.uniform(0,6.28); _rr3=_drr.uniform(0.175,0.23)
    cyl(f"XYPlateStain{_i}",(0.045+_rr3*math.cos(_a),0.030+_rr3*math.sin(_a)*0.8,-0.01975),
        _drr.uniform(0.003,0.010),0.0001,_mat_stain,32,0)
# ---- XY stage: fixed base + rails, moving plate (stage group) ----
box("StageBase",(0.045,0.030,-0.058),(0.25,0.21,0.016),mat_housing2,0.004)
box("RailFront",(0.045,-0.150,-0.040),(0.24,0.011,0.007),mat_darksteel,0.002)
box("RailBack",(0.045,0.205,-0.040),(0.24,0.011,0.007),mat_darksteel,0.002)
mat_xy=bpy.data.materials.new("XYPlateMachinedAlu"); mat_xy.use_nodes=True
_xnt=mat_xy.node_tree; _xb=_xnt.nodes["Principled BSDF"]
_xb.inputs["Metallic"].default_value=0.88
if "Anisotropic" in _xb.inputs: _xb.inputs["Anisotropic"].default_value=0.65
_xtc=_xnt.nodes.new("ShaderNodeTexCoord")
for _fn,_dest,_cs in (("alu_plate_diffuse.png","Base Color","sRGB"),
                      ("alu_plate_rough.png","Roughness","Non-Color")):
    _xt=_xnt.nodes.new("ShaderNodeTexImage")
    _xt.image=bpy.data.images.load(os.path.join(HERE,"tex",_fn))
    _xt.image.colorspace_settings.name=_cs; _xt.extension="CLIP"
    _xnt.links.new(_xtc.outputs["UV"],_xt.inputs["Vector"])
    if _dest=="Base Color":
        _xmul=_xnt.nodes.new("ShaderNodeMixRGB"); _xmul.blend_type="MULTIPLY"
        _xmul.inputs[0].default_value=1.0; _xmul.inputs[2].default_value=(0.68,0.70,0.75,1)  # v17 lift  # v12 plate no longer pale-clean
        _xnt.links.new(_xt.outputs["Color"],_xmul.inputs[1])
        # v13 large-scale wear blotch over uniform machining
        _xbn=_xnt.nodes.new("ShaderNodeTexNoise"); _xbn.inputs["Scale"].default_value=4.2  # v16 broader
        _xbn.inputs["Detail"].default_value=3.0; _xbn.inputs["Roughness"].default_value=0.85  # v16
        _xnt.links.new(_xtc.outputs["Object"],_xbn.inputs["Vector"])
        _xbr=_xnt.nodes.new("ShaderNodeValToRGB")
        _xbr.color_ramp.elements[0].position=0.38; _xbr.color_ramp.elements[0].color=(0.63,0.64,0.67,1)  # v17 lift  # v16b  # v16 DOF-scale patch
        _xbr.color_ramp.elements[1].position=0.62; _xbr.color_ramp.elements[1].color=(1.44,1.44,1.44,1)  # v17 lift  # v16b  # v16
        _xnt.links.new(_xbn.outputs["Fac"],_xbr.inputs["Fac"])
        _xmul2=_xnt.nodes.new("ShaderNodeMixRGB"); _xmul2.blend_type="MULTIPLY"; _xmul2.inputs[0].default_value=1.0
        _xnt.links.new(_xmul.outputs[0],_xmul2.inputs[1]); _xnt.links.new(_xbr.outputs["Color"],_xmul2.inputs[2])
        _xnt.links.new(_xmul2.outputs[0],_xb.inputs[_dest])
        # v17 mid-scale machining/handling mottle on plate (smooth-field fix)
        _xmn=_xnt.nodes.new("ShaderNodeTexNoise"); _xmn.inputs["Scale"].default_value=24.0
        _xmn.inputs["Detail"].default_value=5.0; _xmn.inputs["Roughness"].default_value=0.88
        _xnt.links.new(_xtc.outputs["Object"],_xmn.inputs["Vector"])
        _xmr=_xnt.nodes.new("ShaderNodeValToRGB")
        _xmr.color_ramp.elements[0].position=0.34; _xmr.color_ramp.elements[0].color=(0.77,0.78,0.81,1)  # v17b
        _xmr.color_ramp.elements[1].position=0.66; _xmr.color_ramp.elements[1].color=(1.23,1.23,1.23,1)  # v17b
        _xnt.links.new(_xmn.outputs["Fac"],_xmr.inputs["Fac"])
        _xold=[l.from_socket for l in _xb.inputs["Base Color"].links][0]
        for _l in list(_xb.inputs["Base Color"].links): _xnt.links.remove(_l)
        _xmul3=_xnt.nodes.new("ShaderNodeMixRGB"); _xmul3.blend_type="MULTIPLY"; _xmul3.inputs[0].default_value=1.0
        _xnt.links.new(_xold,_xmul3.inputs[1]); _xnt.links.new(_xmr.outputs["Color"],_xmul3.inputs[2])
        _xnt.links.new(_xmul3.outputs[0],_xb.inputs["Base Color"])
    else:
        _xnt.links.new(_xt.outputs["Color"],_xb.inputs[_dest])
_xh=_xnt.nodes.new("ShaderNodeTexImage")
_xh.image=bpy.data.images.load(os.path.join(HERE,"tex","alu_plate_height.png"))
_xh.image.colorspace_settings.name="Non-Color"; _xh.extension="CLIP"
_xbump=_xnt.nodes.new("ShaderNodeBump"); _xbump.inputs["Strength"].default_value=1.0
_xbump.inputs["Distance"].default_value=0.00034  # v17 bead relief up  # v15 bead relief, still isotropic (no bands)
_xnt.links.new(_xtc.outputs["UV"],_xh.inputs["Vector"])
_xnt.links.new(_xh.outputs["Color"],_xbump.inputs["Height"])
_xnt.links.new(_xbump.outputs["Normal"],_xb.inputs["Normal"])
edge_wear(mat_xy,worn=(0.42,0.43,0.45),lo=0.55,hi=0.85)
# v14 scuff-band boxes removed (read as sticks); wear is in the texture
for _i in range(38):  # v15 dust clusters, left field denser
    _cx,_cy=_drr.choice(((-0.14,-0.10),(-0.10,0.0),(-0.16,0.06)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=6,radius=_drr.uniform(0.00035,0.0009),  # v15 dust specks, not pellets
        location=(_cx+_drr.uniform(-0.03,0.03),_cy+_drr.uniform(-0.025,0.025),-0.01955))
    _do=bpy.context.object; _do.name=f"XYPlateDustCluster{_i}"; _do.scale=(1,1,0.15)
    _do.data.materials.append(_mat_dust); _do.visible_shadow=False
box("XYPlate",(0.045,0.030,-0.0305),(0.228,0.188,0.0105),mat_xy,0.003)
_mat_edgeworn,_=principled("PlateEdgeWorn",(0.40,0.41,0.43),0.95,0.28,0.6)
box("XYPlateEdgeFront",(0.045,-0.1575,-0.0208),(0.226,0.0016,0.0012),_mat_edgeworn,0.0004)
box("XYPlateEdgeLeft",(-0.1825,0.030,-0.0208),(0.0016,0.186,0.0012),_mat_edgeworn,0.0004)
box("XYPlateEdgeRight",(0.2725,0.030,-0.0208),(0.0016,0.186,0.0012),_mat_edgeworn,0.0004)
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
for i,r in enumerate((0.1555,0.1640)):  # v11 two grooves, not four
    torus(f"ChuckGroove{i}",(0.045,0.030,-0.0012),r,0.0007,mat_chuck_ring)
for _i in range(16):  # v11 vacuum holes fewer
    _a=_i/16*2*math.pi+0.19
    cyl(f"VacHole{_i}",(0.045+0.1595*math.cos(_a),0.030+0.1595*math.sin(_a),-0.0009),0.00125,0.0012,mat_rubber,16,0)
for _i,_deg in enumerate((205,325,85)):  # edge grip pins touching wafer rim
    _a=math.radians(_deg); _gx=0.045+0.1535*math.cos(_a); _gy=0.030+0.1535*math.sin(_a)
    cyl(f"GripPin{_i}",(_gx,_gy,0.002),0.0032,0.009,mat_darksteel,24,0.0008)
    cyl(f"GripCap{_i}",(_gx,_gy,0.0072),0.0042,0.0022,mat_rubber,24,0.0008)
for _i in range(8):  # v11 rim screws fewer
    _a=_i/8*2*math.pi+0.13
    cyl(f"ChuckScrew{_i}",(0.045+0.1635*math.cos(_a),0.030+0.1635*math.sin(_a),-0.0006),0.0028,0.0016,mat_darksteel,24,0.0005)
    cyl(f"ChuckSocket{_i}",(0.045+0.1635*math.cos(_a),0.030+0.1635*math.sin(_a),0.0003),0.0013,0.0008,mat_rubber,6,0)
for _gz in (-0.0048,-0.0135):  # v12 two side grooves, uneven spacing
    torus(f"ChuckSideGroove{_gz}",(0.045,0.030,_gz),0.1678,0.00055,mat_chuck_ring)
_mat_chuckband,_=principled("ChuckWearBand",(0.17,0.175,0.18),0.95,0.34)
torus("ChuckWearBand",(0.045,0.030,-0.0205),0.1676,0.0007,_mat_chuckband)  # v12 raised polished wear band, low
# v14 flush arc wear: curved patches following the chuck radius
def _arc_patch(name,a0,a1,z0,z1,mat,r=0.16812):
    _seg=max(3,int(abs(a1-a0)/0.03)); _verts=[]; _faces=[]
    for _j,_z in enumerate((z0,z1)):
        for _i in range(_seg+1):
            _a=a0+(a1-a0)*_i/_seg
            _verts.append((0.045+r*math.cos(_a),0.030+r*math.sin(_a),_z))
    for _i in range(_seg):
        _faces.append((_i,_i+1,_seg+2+_i,_seg+1+_i))
    _me=bpy.data.meshes.new(name); _me.from_pydata(_verts,[],_faces); _me.update()
    _o=bpy.data.objects.new(name,_me); sc.collection.objects.link(_o); _me.materials.append(mat)
    bpy.context.view_layer.objects.active=_o; _o.select_set(True)
    bpy.ops.object.shade_smooth(); _o.select_set(False); _o.visible_shadow=False
    return _o
_mat_pad_l,_=principled("ChuckWearLight",(0.155,0.158,0.162),0.92,0.34); grain(_mat_pad_l,300,0.25,0.00008,0.27,0.44)
_mat_pad_m,_=principled("ChuckWearMid",(0.095,0.097,0.100),0.90,0.42); grain(_mat_pad_m,300,0.25,0.00008,0.35,0.52)
_mat_pad_d,_=principled("ChuckWearDark",(0.052,0.054,0.057),0.85,0.50); grain(_mat_pad_d,300,0.25,0.00008,0.43,0.58)
_pad_mats=(_mat_pad_m,_mat_pad_l,_mat_pad_d,_mat_pad_m,_mat_pad_l,_mat_pad_m,_mat_pad_d,_mat_pad_l,_mat_pad_m)
_deg=196.0
for _i,_w in enumerate((17,15,18,14,17,15,18,14,16)):
    _a0=math.radians(_deg+0.75); _a1=math.radians(_deg+_w-0.75)
    _arc_patch(f"ChuckFrontWear{_i}",_a0,_a1,-0.0192+_drr.uniform(-0.0006,0.0006),
               -0.0102+_drr.uniform(-0.0006,0.0006),_pad_mats[_i])
    _deg+=_w
for _i,_deg2 in enumerate(range(212,330,19)):  # flush vertical grip streaks
    _a=math.radians(_deg2+_drr.uniform(-3,3))
    _arc_patch(f"ChuckGripStreak{_i}",_a-0.006,_a+0.006,-0.0205,-0.0075,
               _mat_pad_l if _i%2 else _mat_pad_d,r=0.16816)
_mat_chuckscuff,_=principled("ChuckSideScuff",(0.16,0.165,0.17),0.95,0.40)  # v11 scuffs darker
for _i in range(23):  # v12 side scuffs moderate, clustered heights
    _a=_drr.uniform(math.radians(165),math.radians(375))
    _sz=_drr.choice((_drr.uniform(-0.009,-0.0035),_drr.uniform(-0.017,-0.011),_drr.uniform(-0.026,-0.019)))  # v12 scuffs cluster per band
    box(f"ChuckSideScuff{_i}",(0.045+0.16808*math.cos(_a),0.030+0.16808*math.sin(_a),_sz),  # v14 scuffs flush
        (_drr.uniform(0.004,0.012),0.00012,_drr.uniform(0.0003,0.0006)),
        _mat_chuckscuff if _i%3 else mat_rubber,0,rot=(0,0,_a+math.pi/2+_drr.uniform(-0.06,0.06)))
for _i in range(8):  # v12 drips moderate
    _a=_drr.uniform(math.radians(180),math.radians(360))
    box(f"ChuckSideDrip{_i}",(0.045+0.1683*math.cos(_a),0.030+0.1683*math.sin(_a),-0.016),
        (0.0009,0.00035,0.010),mat_rubber,0,rot=(0,0,_a+math.pi/2))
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
import random as _kr2; _krr=_kr2.Random(11)
for i in range(72):
    a=i/72*2*math.pi+_krr.uniform(-0.004,0.004)
    _kh=0.0095*_krr.uniform(0.82,1.0)  # worn teeth, uneven height
    box(f"Knurl{i}",(OX+0.0338*math.cos(a),OY+0.0338*math.sin(a),0.110+_krr.uniform(-0.0006,0.0006)),(0.0016,0.0011,_kh),mat_knurl,0.0004,rot=(0,0,a))
torus("KnurlDustRing",(OX,OY,0.1205),0.0328,0.00045,principled("BarrelDust",(0.075,0.072,0.065),0.0,0.95)[0])
cyl("ObjUpper",(OX,OY,0.155),0.029,0.075,mat_black2,128,0.0015)  # exits top of frame
torus("ObjGoldRing",(OX,OY,0.0625),0.0285,0.0016,principled("GoldRing",(0.42,0.29,0.10),1.0,0.36)[0])
# small probe / alignment pin touching wafer edge right (contact detail)
cyl("ProbeBase",(0.205,-0.055,0.006),0.011,0.012,mat_steel,64,0.001)
# ---- microscope body: turret disc objective screws into, housing, column ----
cyl("Turret",(0.150,0.070,0.206),0.088,0.030,mat_housing,128,0.004)
torus("TurretRim",(0.150,0.070,0.192),0.086,0.0035,mat_darksteel)
box("ScopeHousing",(0.215,0.105,0.275),(0.115,0.095,0.065),mat_housing,0.010)
# v12 dedicated column paint: large-scale breakup, not uniform grey
_mat_col,_colb=principled("ColumnPaint",(0.075,0.080,0.086),0.25,0.60)
_clnt=_mat_col.node_tree; _cltc=_clnt.nodes.new("ShaderNodeTexCoord")
_cln=_clnt.nodes.new("ShaderNodeTexNoise"); _cln.inputs["Scale"].default_value=14.0  # v13 ~7cm blotch features on 11cm flank
_cln.inputs["Detail"].default_value=5; _cln.inputs["Roughness"].default_value=0.88
_clnt.links.new(_cltc.outputs["Object"],_cln.inputs["Vector"])
_clr=_clnt.nodes.new("ShaderNodeValToRGB")
_clr.color_ramp.elements[0].position=0.30; _clr.color_ramp.elements[0].color=(0.031,0.033,0.037,1)  # v12b blotch contrast up
_clr.color_ramp.elements[1].position=0.72; _clr.color_ramp.elements[1].color=(0.138,0.144,0.152,1)
_clnt.links.new(_cln.outputs["Fac"],_clr.inputs["Fac"])
_clsn=_clnt.nodes.new("ShaderNodeTexNoise"); _clsn.inputs["Scale"].default_value=3.0
_clsn.inputs["Detail"].default_value=4; _clsn.inputs["Roughness"].default_value=0.8
_clsm=_clnt.nodes.new("ShaderNodeMapping"); _clsm.inputs["Scale"].default_value=(16.0,16.0,1.6)  # vertical streaks
_clnt.links.new(_cltc.outputs["Object"],_clsm.inputs["Vector"]); _clnt.links.new(_clsm.outputs["Vector"],_clsn.inputs["Vector"])
_clsr=_clnt.nodes.new("ShaderNodeValToRGB")
_clsr.color_ramp.elements[0].position=0.30; _clsr.color_ramp.elements[0].color=(0.60,0.61,0.63,1)  # v13 streaks bite
_clsr.color_ramp.elements[1].position=0.72; _clsr.color_ramp.elements[1].color=(1.20,1.20,1.20,1)
_clnt.links.new(_clsn.outputs["Fac"],_clsr.inputs["Fac"])
_clmul=_clnt.nodes.new("ShaderNodeMixRGB"); _clmul.blend_type="MULTIPLY"; _clmul.inputs[0].default_value=1.0
_clnt.links.new(_clr.outputs["Color"],_clmul.inputs[1]); _clnt.links.new(_clsr.outputs["Color"],_clmul.inputs[2])
_clnt.links.new(_clmul.outputs[0],_colb.inputs["Base Color"])
_clmr=_clnt.nodes.new("ShaderNodeMapRange"); _clmr.inputs["From Min"].default_value=0.3; _clmr.inputs["From Max"].default_value=0.75
_clmr.inputs["To Min"].default_value=0.72; _clmr.inputs["To Max"].default_value=0.46
_clnt.links.new(_cln.outputs["Fac"],_clmr.inputs["Value"]); _clnt.links.new(_clmr.outputs["Result"],_colb.inputs["Roughness"])
_clbump=_clnt.nodes.new("ShaderNodeBump"); _clbump.inputs["Strength"].default_value=0.7; _clbump.inputs["Distance"].default_value=0.0004  # v13 relief at DOF scale
_clnt.links.new(_cln.outputs["Fac"],_clbump.inputs["Height"]); _clnt.links.new(_clbump.outputs["Normal"],_colb.inputs["Normal"])
box("ScopeColumn",(0.275,0.175,0.060),(0.052,0.055,0.230),_mat_col,0.008)
# v12 side access plate on the smooth left flank: large relief rectangle
# + shadow gap + corner screws, sized to read through DOF
_mat_side,_sb=principled("ColumnSidePlate",(0.068,0.072,0.078),0.25,0.56)  # v14 powder-coat, column family
_snt=_mat_side.node_tree; _stc=_snt.nodes.new("ShaderNodeTexCoord")
_sbn=_snt.nodes.new("ShaderNodeTexNoise"); _sbn.inputs["Scale"].default_value=16.0  # ~6cm blotch on 22cm plate
_sbn.inputs["Detail"].default_value=5; _sbn.inputs["Roughness"].default_value=0.88
_snt.links.new(_stc.outputs["Object"],_sbn.inputs["Vector"])
_sbr=_snt.nodes.new("ShaderNodeValToRGB")
_sbr.color_ramp.elements[0].position=0.30; _sbr.color_ramp.elements[0].color=(0.040,0.043,0.048,1)
_sbr.color_ramp.elements[1].position=0.72; _sbr.color_ramp.elements[1].color=(0.112,0.117,0.125,1)
_snt.links.new(_sbn.outputs["Fac"],_sbr.inputs["Fac"]); _snt.links.new(_sbr.outputs["Color"],_sb.inputs["Base Color"])
_smr=_snt.nodes.new("ShaderNodeMapRange"); _smr.inputs["From Min"].default_value=0.3; _smr.inputs["From Max"].default_value=0.75
_smr.inputs["To Min"].default_value=0.66; _smr.inputs["To Max"].default_value=0.44
_snt.links.new(_sbn.outputs["Fac"],_smr.inputs["Value"]); _snt.links.new(_smr.outputs["Result"],_sb.inputs["Roughness"])
_sop=_snt.nodes.new("ShaderNodeTexNoise"); _sop.inputs["Scale"].default_value=420  # orange-peel
_sop.inputs["Detail"].default_value=4; _sop.inputs["Roughness"].default_value=0.85
_snt.links.new(_stc.outputs["Object"],_sop.inputs["Vector"])
_sbump=_snt.nodes.new("ShaderNodeBump"); _sbump.inputs["Strength"].default_value=0.45; _sbump.inputs["Distance"].default_value=0.00007
_snt.links.new(_sop.outputs["Fac"],_sbump.inputs["Height"]); _snt.links.new(_sbump.outputs["Normal"],_sb.inputs["Normal"])
edge_wear(_mat_side,worn=(0.20,0.205,0.21),lo=0.62,hi=0.90)
box("ColumnSideGap",(0.2225,0.175,0.055),(0.0016,0.041,0.115),mat_rubber,0)
box("ColumnSidePlate",(0.2205,0.175,0.055),(0.0022,0.037,0.108),_mat_side,0.002)
# v14 recessed vent field: bezel proud (face x=0.2148), cavity behind it
# (face x=0.2178), slats angled inside the depth, light lip per slot.
_mat_bezel,_=principled("SideBezel",(0.052,0.055,0.060),0.35,0.50); grain(_mat_bezel,420,0.3,0.00007,0.40,0.60)
box("SideVentCavity",(0.2186,0.175,0.108),(0.0008,0.026,0.033),mat_rubber,0.0008)
for _rz in (0.1435,0.0725):  # bezel top/bottom rails
    box(f"SideVentRail{_rz}",(0.2166,0.175,_rz),(0.0018,0.030,0.0035),_mat_bezel,0.0012)
for _ry in (0.1435,0.2065):  # bezel side rails
    box(f"SideVentStile{_ry}",(0.2166,_ry,0.108),(0.0018,0.0035,0.037),_mat_bezel,0.0012)
_mat_slat,_=principled("SideSlat",(0.13,0.135,0.145),0.8,0.42); grain(_mat_slat,500,0.2,0.00006,0.34,0.52)
_mat_lip2,_=principled("SideLipDull",(0.15,0.155,0.165),0.85,0.50); grain(_mat_lip2,500,0.2,0.00005,0.42,0.60)
# v15 slats manufactured-but-lived-in: pitch 16.5/17.5/16.5, angles/depths/
# lengths/lip wear all differ; slat 2 two halves at a kink (slight bend),
# slat 1 carries a grime patch. Subtle: no cartoon damage.
for _vi,(_vz,_va,_vy,_vx,_lo,_lm) in enumerate((
        (0.1305,0.56,0.0235,0.2176,-0.0034,mat_alu),
        (0.1140,0.66,0.0245,0.2172,-0.0041,_mat_lip2),
        (0.0965,0.60,0.0228,0.2175,-0.0037,mat_alu),
        (0.0800,0.71,0.0240,0.2171,-0.0044,_mat_lip2))):
    if _vi==2:
        box(f"ColumnSideVent{_vi}a",(_vx,0.1635,_vz),(0.0016,0.0118,0.0026),_mat_slat,0.0007,rot=(0,_va,0))
        box(f"ColumnSideVent{_vi}b",(_vx-0.0004,0.1865,_vz-0.0007),(0.0016,0.0118,0.0026),_mat_slat,0.0007,rot=(0,0.69,0.012))
    else:
        box(f"ColumnSideVent{_vi}",(_vx,0.175,_vz),(0.0016,_vy,0.0026),_mat_slat,0.0007,rot=(0,_va,0))
    box(f"ColumnSideVentLip{_vi}",(0.2149,0.175,_vz+_lo),(0.0008,_vy-0.0007,0.0009),_lm,0.0003)
box("SideVentGrime",(0.2159,0.161,0.1115),(0.0005,0.0075,0.0016),mat_rubber,0.0004,rot=(0,0.66,0))  # v15 dust film on slat 1
# v14 pull: recess frame + bar standing off the dark pocket, shadow gap
box("ColumnSidePull",(0.2184,0.175,0.032),(0.0009,0.021,0.0085),mat_rubber,0.001)
for _rz in (0.0425,0.0215):
    box(f"SidePullRail{_rz}",(0.2170,0.175,_rz),(0.0014,0.024,0.0022),_mat_bezel,0.0008)
box("ColumnSidePullBar",(0.2158,0.175,0.032),(0.0013,0.017,0.0030),mat_darksteel,0.0008)
for _ry in (0.159,0.191):  # pull bar standoffs
    box(f"SidePullPost{_ry}",(0.2172,_ry,0.032),(0.0016,0.0022,0.0030),mat_darksteel,0.0006)
# v14 port: bezel ring + dark centre + pin, not a rubber disc
cyl("ColumnSidePortRing",(0.2172,0.175,-0.020),0.0105,0.0032,_mat_bezel,32,0.001).rotation_euler=(0,math.radians(90),0)
cyl("ColumnSidePort",(0.2178,0.175,-0.020),0.0078,0.002,mat_rubber,28,0.0008).rotation_euler=(0,math.radians(90),0)
cyl("ColumnSidePortPin",(0.2152,0.175,-0.020),0.0022,0.002,mat_steel,16,0.0004).rotation_euler=(0,math.radians(90),0)
# v15 lower side plate: recessed hatch field enclosing pull+port, frame
# rails proud, divider rib with worn lip, stamped ribs by the port, corner
# screws -- manufactured relief so the lower half is not one flat field.
_mat_lowfield,_=principled("SideLowField",(0.030,0.033,0.037),0.25,0.66); grain(_mat_lowfield,380,0.3,0.00009,0.52,0.76)  # v16 recess clearly darker
_mat_lowrail,_=principled("SideLowRailWorn",(0.115,0.120,0.128),0.55,0.42); grain(_mat_lowrail,420,0.3,0.00007,0.34,0.54)  # v16 proud rails catch rake
box("SideLowGap",(0.2182,0.175,0.005),(0.0007,0.0305,0.0485),mat_rubber,0.001)  # v16 shadow gap frame
box("SideLowField",(0.2187,0.175,0.005),(0.0006,0.027,0.044),_mat_lowfield,0.0012)  # v16 recessed deeper
for _rz in (0.052,-0.042):
    box(f"SideLowRail{_rz}",(0.2156,0.175,_rz),(0.0018,0.030,0.0034),_mat_lowrail,0.0012)  # v16 proud+thicker
for _ry in (0.1465,0.2035):
    box(f"SideLowStile{_ry}",(0.2156,_ry,0.005),(0.0018,0.0034,0.0496),_mat_lowrail,0.0012)  # v16
box("SideLowRib",(0.2158,0.175,0.004),(0.0016,0.027,0.0024),_mat_lowrail,0.0008)  # v16 rib proud
box("SideLowRibLip",(0.2146,0.175,0.0012),(0.0007,0.027,0.0009),mat_alu,0.0003)  # v16 worn lip line
for _ry in (0.156,0.194):  # stamped ribs flanking the port
    box(f"SideLowStamp{_ry}",(0.2164,_ry,-0.020),(0.0014,0.0024,0.013),_mat_lowrail,0.0007)  # v16
for _sy,_sz in ((0.152,0.046),(0.198,0.046),(0.152,-0.036),(0.198,-0.036)):
    cyl(f"SideLowScrew{_sy}_{_sz}",(0.2160,_sy,_sz),0.0038,0.0030,mat_darksteel,18,0.0006).rotation_euler=(0,math.radians(90),0)  # v16 bigger, proud
    box(f"SideLowScrewSlot{_sy}_{_sz}",(0.2144,_sy,_sz),(0.0006,0.0026,0.0007),mat_rubber,0,rot=(0,0,0.5+_sy*7))
for _gy,_gz,_gl in ((0.160,-0.008,0.010),(0.191,-0.006,0.008),(0.166,0.014,0.007)):  # faint grime runs
    box(f"SideLowGrime{_gy}",(0.2177,_gy,_gz),(0.00035,0.0011,_gl),mat_rubber,0.0003)
box("ColumnSideDivider",(0.2182,0.138,0.055),(0.0014,0.0022,0.104),mat_darksteel,0.0005)  # vertical divider breaks flank
# v14 front-panel relief INSIDE frame: hinge barrels + latch + slot column
# on the visible left stile / lower door (x 0.236-0.262, z -0.03..0.075,
# px ~1205-1260). Upper louvers stay (out of frame, harmless).
for _hz in (-0.012,0.048):
    cyl(f"FrontHinge{_hz}",(0.2385,0.106,_hz),0.0052,0.026,mat_darksteel,24,0.0012)
    cyl(f"FrontHingeCap{_hz}",(0.2385,0.106,_hz+0.0145),0.0038,0.003,mat_steel,20,0.0008)
box("FrontLatchPlate",(0.256,0.1065,0.018),(0.007,0.0035,0.021),_mat_bezel,0.0015)
box("FrontLatchSlot",(0.256,0.1022,0.018),(0.0022,0.0012,0.013),mat_rubber,0)
cyl("FrontLatchKnob",(0.256,0.100,0.018),0.0042,0.006,mat_darksteel,24,0.001).rotation_euler=(math.radians(90),0,0)
for _vi,_vz in enumerate((0.056,-0.016)):  # slots above/below latch, on StepLow face y=0.1095
    box(f"FrontSlot{_vi}",(0.252,0.1107,_vz),(0.013,0.0022,0.0026),mat_rubber,0.0007)
    box(f"FrontSlotLip{_vi}",(0.252,0.1078,_vz-0.0032),(0.013,0.0010,0.0009),mat_alu,0.0003)
box("FrontDoorGapLow",(0.275,0.115,0.076),(0.040,0.004,0.0038),mat_rubber,0)  # thick split, visible segment in frame
for _sy,_sz in ((0.145,0.145),(0.205,0.145),(0.145,-0.035),(0.205,-0.035)):
    cyl(f"ColumnSideScrew{_sy}_{_sz}",(0.218,_sy,_sz),0.0034,0.0024,mat_darksteel,18,0.0005).rotation_euler=(0,math.radians(90),0)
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
area("KeySoftbox",(-0.44,-0.20,0.54),5.0,0.20,(0.965,0.98,1.0),"RECTANGLE",0.028)  # v17b narrower  # v17 narrowed: hard fixture line  # v11 cooler+narrower: sheen band, not warm wash
_pl=bpy.data.lights.new("LampPoint","POINT"); _pl.energy=0.36  # v11 warm practical weaker on wafer; _pl.color=(1.0,0.70,0.40); _pl.shadow_soft_size=0.03
_plo=bpy.data.objects.new("LampPoint",_pl); sc.collection.objects.link(_plo); _plo.location=(0.182,0.33,0.155)
area("StripRight",(0.42,-0.05,0.30),2.2,0.06,(0.92,0.96,1.0),"RECTANGLE",0.55)
area("RimBack",(0.05,0.38,0.34),2.0,0.50,(0.90,0.95,1.0),"RECTANGLE",0.010)  # v17b narrower  # v17 narrowed: hard fixture line  # v15 narrower+taller peak  # v14b narrow fixture, not milky softbox
area("FillLeft",(-0.45,0.05,0.18),0.26,0.5,(0.95,0.97,1.0),"RECTANGLE",0.4)  # v17 left lift
area("FillFront",(0.28,-0.48,0.24),0.16,0.42,(0.96,0.98,1.0),"RECTANGLE",0.30)
area("HousingRake",(-0.55,-0.02,0.32),1.85,0.10,(0.97,0.97,0.95),"RECTANGLE",0.38,target=(0.275,0.11,0.16))  # v12 grazing rake, relief shadows
area("ColumnFill",(-0.22,-0.38,0.22),0.42,0.22,(0.94,0.96,1.0),"RECTANGLE",0.30,target=(0.275,0.13,0.05))  # v12 gentler, breakup carries it
area("BottleDrawerLift",(-0.02,-0.12,0.30),1.55,0.34,(0.97,0.98,1.0),"RECTANGLE",0.16,target=(0.05,0.44,0.09))
# v11: grazing rim from low back-right rakes across nose bevel; low front fill
# lifts nose front face only. Both aimed at nose, narrow, weak: no wafer wash.
area("NoseRimGrazing",(0.40,0.20,0.060),0.65,0.022,(0.88,0.94,1.0),"RECTANGLE",0.20,target=(OX,OY,0.032))
area("NoseFillLow",(-0.06,-0.36,0.050),0.30,0.30,(0.98,0.97,0.94),"RECTANGLE",0.07,target=(OX,OY,0.030))
_cr=bpy.data.materials.new("CeilReflPanel"); _cr.use_nodes=True
_ce2=_cr.node_tree.nodes.new("ShaderNodeEmission"); _ce2.inputs["Color"].default_value=(0.92,0.96,1.0,1); _ce2.inputs["Strength"].default_value=0.0
_cr.node_tree.links.new(_ce2.outputs[0],_cr.node_tree.nodes["Material Output"].inputs[0])
bpy.ops.mesh.primitive_plane_add(location=(-0.17,0.06,0.58),rotation=(0.35,0,0.08))
_cro=bpy.context.object; _cro.name="CeilReflPanel"; _cro.scale=(0.46,0.072,1); _cro.data.materials.append(_cr)
_cro.visible_camera=False; _cro.visible_shadow=False; _cro.visible_diffuse=False
# epi-illumination pool under objective (physical inspection light)
_spd=bpy.data.lights.new("EpiSpot","SPOT"); _spd.energy=0.34; _spd.spot_size=0.34; _spd.spot_blend=1.0
_spd.color=(0.96,0.98,1.0); _spo=bpy.data.objects.new("EpiSpot",_spd); sc.collection.objects.link(_spo)
_spo.location=(OX,OY,0.17); _spo.rotation_euler=(0,0,0)
# emissive reflection cards (invisible to camera, visible in wafer gloss)
def card(name,loc,scale,rot,strength,color=(1,0.99,0.96)):
    m=bpy.data.materials.new(name); m.use_nodes=True
    e=m.node_tree.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value=(*color,1); e.inputs["Strength"].default_value=strength
    m.node_tree.links.new(e.outputs[0],m.node_tree.nodes["Material Output"].inputs[0])
    bpy.ops.mesh.primitive_plane_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.scale=scale
    o.data.materials.append(m); o.visible_camera=False; o.visible_shadow=False; return o
card("ReflStrip",(-0.16,-0.30,0.34),(0.34,0.010,1),(math.radians(58),0,math.radians(-18)),0.10)
card("ReflStrip2",(0.34,-0.22,0.26),(0.05,0.30,1),(math.radians(65),0,math.radians(24)),0.0,(0.92,0.96,1.0))
# grounded ceiling/operator reflection: glossy-only card above-behind wafer,
# soft ceiling panels + dark operator silhouette reflected in wafer/barrel
_cm=bpy.data.materials.new("CeilingRefl"); _cm.use_nodes=True
_ce=_cm.node_tree.nodes.new("ShaderNodeEmission"); _ce.inputs["Strength"].default_value=0.17  # v16 large soft ceiling veil down, cards carry the line
_ct=_cm.node_tree.nodes.new("ShaderNodeTexImage"); _ct.image=bpy.data.images.load(os.path.join(HERE,"refl_ceiling_v10.png"))
_cm.node_tree.links.new(_ct.outputs["Color"],_ce.inputs["Color"])
_cm.node_tree.links.new(_ce.outputs[0],_cm.node_tree.nodes["Material Output"].inputs[0])
bpy.ops.mesh.primitive_plane_add(location=(-0.02,0.30,0.55),rotation=(2.56,0,0.12))
_co=bpy.context.object; _co.name="CeilingRefl"; _co.scale=(0.52,0.28,1)
_co.data.materials.append(_cm); _co.visible_camera=False; _co.visible_shadow=False; _co.visible_diffuse=False
card("NoseBevelStrip",(0.34,0.10,0.075),(0.014,0.115,1),(math.radians(82),math.radians(-52),0),0.65,(0.90,0.95,1.0))  # vertical streak for bevel specular
_sc=card("ScreenStreak",(-0.42,-0.30,0.34),(0.30,0.040,1),(math.radians(55),0,math.radians(-24)),0.34,(0.95,0.98,1.0))  # v14 narrower
# v12 cool ceiling strips far back-high: what grazing foreground dies
# physically reflect. Glossy-only, cool, structured (wide + narrow row).
_fg1=card("FGCoolCeilWide",(0.05,0.62,0.48),(0.50,0.013,1),(2.35,0,0.06),0.62,(0.84,0.91,1.0))  # v15 narrow fixture, not milky veil
_fg1.visible_diffuse=False
_fg2=card("FGCoolCeilNarrow",(-0.16,0.56,0.38),(0.32,0.005,1),(2.35,0,0.06),6.4,(0.88,0.94,1.0))  # v15
_fg2.visible_diffuse=False
_fg3=card("FGCoolCeilRight",(0.48,0.60,0.34),(0.36,0.045,1),(2.35,0,-0.10),2.6,(0.85,0.92,1.0))  # v13 source bottom-right dies reflect
_fg3.visible_diffuse=False
_fg4=card("FGCoolCeilRightNarrow",(0.40,0.54,0.27),(0.20,0.010,1),(2.35,0,-0.10),4.2,(0.88,0.94,1.0))
_fg4.visible_diffuse=False
_sc.visible_diffuse=False
_ck=card("ChuckFrontStrip",(0.0,-0.58,0.015),(0.42,0.035,1),(math.radians(88),0,0),0.55,(0.88,0.93,1.0))  # v13 low cool strip: front chuck specular
_ck.visible_diffuse=False
card("LensGlint",(OX,-0.105,0.105),(0.045,0.018,1),(math.radians(72),0,0),0.35,(0.72,1.0,0.86))  # faint AR glint source for front element
# minimal cleanroom particulate: sparse faint motes drifting in the light path
import random as _rnd; _r=_rnd.Random(7)
_dm=bpy.data.materials.new("DustMote"); _dm.use_nodes=True
_de=_dm.node_tree.nodes.new("ShaderNodeEmission")
_de.inputs["Color"].default_value=(0.72,0.80,0.88,1); _de.inputs["Strength"].default_value=0.16
_dm.node_tree.links.new(_de.outputs[0],_dm.node_tree.nodes["Material Output"].inputs[0])
for _i in range(36):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=_r.uniform(0.00022,0.00062),
        location=(_r.uniform(-0.26,0.26),_r.uniform(-0.24,0.16),_r.uniform(0.015,0.24)))
    _o=bpy.context.object; _o.name=f"Mote{_i}"; _o.data.materials.append(_dm); _o.visible_shadow=False
# venetian blind slats off-camera left: real striped shadows = window light
for _i in range(9):
    _sl=box(f"BlindSlat{_i}",(-0.46,-0.30,0.16+_i*0.052),(0.30,0.004,0.016),mat_rubber,0,rot=(0.62,0,0.18))
    _sl.visible_camera=False; _sl.visible_diffuse=False; _sl.visible_glossy=False
# camera low oblique macro, wafer fills frame, objective cropped top-right
cam=bpy.data.cameras.new("Cam"); cam.lens=56; cam.clip_start=0.01; cam.clip_end=5
co=bpy.data.objects.new("Cam",cam); sc.collection.objects.link(co); sc.camera=co
co.location=(-0.095,-0.485,0.168)
target=Vector((0.026,0.050,0.026))
co.rotation_euler=(target-co.location).to_track_quat("-Z","Y").to_euler()
cam.dof.use_dof=True; cam.dof.focus_distance=(Vector((0.045,-0.005,0.012))-co.location).length  # v18 focus on wafer centre-front, left plate nearer plane
cam.dof.aperture_fstop=5.6  # v18 DOF decision: stop down from f/4.5 so left texture+sheen hold, bg still falls off
sc.view_settings.exposure=0.54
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
mixv=cn.nodes.new("CompositorNodeMixRGB"); mixv.blend_type="MULTIPLY"; mixv.inputs[0].default_value=0.36
cn.links.new(em.outputs[0],blur.inputs[0]); cn.links.new(blur.outputs[0],mixv.inputs[2])
cn.links.new(mixh.outputs[0],ld.inputs[0]); cn.links.new(ld.outputs[0],mixv.inputs[1]); cn.links.new(mixv.outputs[0],comp.inputs[0])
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
    cam.dof.focus_distance=(Vector((0.045,-0.005,0.012))-co.location).length  # v18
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
if os.environ.get("TEST_CROPS"):
    sc.frame_set(0); sc.render.use_border=True; sc.render.use_crop_to_border=True
    for _nm,_bx in (("crop_bottle",(0.24,0.60,0.70,1.0)),("crop_fg",(0.0,0.0,0.58,0.44)),
                    ("crop_housing",(0.76,0.30,1.0,1.0)),("crop_wafer",(0.12,0.04,0.96,0.64))):
        sc.render.border_min_x,sc.render.border_min_y=_bx[0],_bx[1]
        sc.render.border_max_x,sc.render.border_max_y=_bx[2],_bx[3]
        sc.render.filepath=os.path.join(OUTDIR,_nm+".png")
        bpy.ops.render.render(write_still=True); print("TESTCROP",_nm,"done",flush=True)
    print("DONE crops")
else:
  for f in range(FRAME_START,FRAME_END+1):
    sc.frame_set(f)
    sc.render.filepath=os.path.join(OUTDIR,f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("MOTION frame",f,"done",flush=True)
  print("DONE",FRAME_START,FRAME_END)
