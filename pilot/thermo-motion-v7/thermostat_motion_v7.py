import bpy, math, os, sys, json, urllib.request, random
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
mode=argv[0] if argv else 'still'; out=argv[1] if len(argv)>1 else 'out'
start=int(argv[2]) if len(argv)>2 else 1; samples=int(argv[3]) if len(argv)>3 else 256
res=int(argv[4]) if len(argv)>4 else 1280; end=int(argv[5]) if len(argv)>5 else start
angle=argv[6] if len(argv)>6 else 'front'
os.makedirs(out,exist_ok=True); random.seed(7)
DX=0.14  # device right of centre, copy space left
SCRIPT_DIR=os.path.dirname(os.path.abspath(__file__))
# --- CC0 assets from Poly Haven API (plastered_wall_04, lebombo HDRI) ---
def fetch(asset,want):
    try:
        req=urllib.request.Request(f'https://api.polyhaven.com/files/{asset}',headers={'User-Agent':'Mozilla/5.0'}); d=json.load(urllib.request.urlopen(req,timeout=30))
        def walk(o):
            if isinstance(o,dict):
                if 'url' in o: yield o['url']
                for v in o.values(): yield from walk(v)
        urls=list(walk(d)); got={}
        for key,pat in want.items():
            c=[u for u in urls if pat in u and ('2k' in u or '1k' in u)]
            c.sort(key=lambda u:(0 if '2k' in u else 1,len(u)))
            if c:
                p=os.path.join(out,os.path.basename(c[0].split('?')[0]))
                if not os.path.exists(p): open(p,'wb').write(urllib.request.urlopen(urllib.request.Request(c[0],headers={'User-Agent':'Mozilla/5.0'}),timeout=120).read())
                got[key]=p; print('ASSET',key,c[0])
        return got
    except Exception as e:
        print('ASSET FAIL',asset,e); return {}
wall_tex=fetch('plastered_wall_04',{'diff':'_diff_','nor':'_nor_gl_','arm':'_arm_'})
hdri=fetch('lebombo',{'hdri':'.hdr'})
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
# materials helpers
def mat(name,color,rough=0.5,metal=0.0,emit=None,emit_str=0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=emit_str
    return m
def noise_bump(m,scale,strength,rough_var=0.0):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=2; nz.inputs['Roughness'].default_value=0.8
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=strength; bp.inputs['Distance'].default_value=0.0038
    nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    if rough_var:
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        base=b.inputs['Roughness'].default_value
        ramp.color_ramp.elements[0].color=(max(0,base-rough_var),)*3+(1,)
        ramp.color_ramp.elements[1].color=(min(1,base+rough_var),)*3+(1,)
        nt.links.new(nz.outputs['Fac'],ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'],b.inputs['Roughness'])
    return m

def dust_specks(m,scale=900,amount=0.16,tone=(0.52,0.50,0.47)):
    # sparse micro dust: high-freq noise thresholded, mixes base colour slightly darker
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    base=tuple(b.inputs['Base Color'].default_value[:3])
    tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=2; nz.inputs['Roughness'].default_value=0.9
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=0.82; ramp.color_ramp.elements[0].color=(0,0,0,1)
    ramp.color_ramp.elements[1].position=0.92; ramp.color_ramp.elements[1].color=(amount,amount,amount,1)
    mix=nt.nodes.new('ShaderNodeMixRGB'); mix.inputs['Color1'].default_value=(*base,1); mix.inputs['Color2'].default_value=(*tone,1)
    nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'],mix.inputs['Fac']); nt.links.new(mix.outputs['Color'],b.inputs['Base Color'])
    return m
# wall with real PBR
wall_m=bpy.data.materials.new('wall'); wall_m.use_nodes=True
nt=wall_m.node_tree; bsdf=nt.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value=0.94
tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(0.55,0.55,0.55); mp.inputs['Location'].default_value=(0.20,0.70,0)
nt.links.new(tc.outputs['UV'],mp.inputs['Vector'])
def tex(path,srgb=True):
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(path)
    if not srgb: t.image.colorspace_settings.name='Non-Color'
    nt.links.new(mp.outputs['Vector'],t.inputs['Vector']); return t
if 'diff' in wall_tex:
    d=tex(wall_tex['diff'])
    # warm painted tint multiply
    mix=nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs['Fac'].default_value=1
    mix.inputs['Color2'].default_value=(1.07,1.07,1.04,1)  # v45 cooler neutral wall, less beige fake
    hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=0.32; hs.inputs['Value'].default_value=1.52
    nt.links.new(d.outputs['Color'],hs.inputs['Color']); nt.links.new(hs.outputs['Color'],mix.inputs['Color1'])
    flat=nt.nodes.new('ShaderNodeMixRGB'); flat.inputs['Fac'].default_value=0.45; flat.inputs['Color2'].default_value=(0.855,0.855,0.84,1)
    nt.links.new(mix.outputs['Color'],flat.inputs['Color1'])
    # v15 organic wall tonal variation: very large-scale, +-3% only, no streak/box
    wtc=nt.nodes.new('ShaderNodeTexCoord'); wnz=nt.nodes.new('ShaderNodeTexNoise')
    wnz.inputs['Scale'].default_value=1.5  # v33 wall imperfection patches; wnz.inputs['Detail'].default_value=3; wnz.inputs['Roughness'].default_value=0.75
    wramp=nt.nodes.new('ShaderNodeValToRGB')
    wramp.color_ramp.elements[0].color=(0.915,0.908,0.892,1); wramp.color_ramp.elements[1].color=(1.045,1.038,1.022,1)  # v47 organic tonal  # v33
    wmix=nt.nodes.new('ShaderNodeMixRGB'); wmix.blend_type='MULTIPLY'; wmix.inputs['Fac'].default_value=1
    nt.links.new(wtc.outputs['Object'],wnz.inputs['Vector']); nt.links.new(wnz.outputs['Fac'],wramp.inputs['Fac'])
    nt.links.new(flat.outputs['Color'],wmix.inputs['Color1']); nt.links.new(wramp.outputs['Color'],wmix.inputs['Color2'])
    # v33 wall scuffs: sparse faint grey-brown patches, low contrast, no streak/box
    snz=nt.nodes.new('ShaderNodeTexNoise'); snz.inputs['Scale'].default_value=7.0; snz.inputs['Detail'].default_value=4; snz.inputs['Roughness'].default_value=0.85
    sramp=nt.nodes.new('ShaderNodeValToRGB')
    sramp.color_ramp.elements[0].position=0.62; sramp.color_ramp.elements[0].color=(1,1,1,1)
    sramp.color_ramp.elements[1].position=0.88; sramp.color_ramp.elements[1].color=(0.865,0.85,0.82,1)  # v47 wall scuff organic
    smix=nt.nodes.new('ShaderNodeMixRGB'); smix.blend_type='MULTIPLY'; smix.inputs['Fac'].default_value=1
    nt.links.new(wtc.outputs['Object'],snz.inputs['Vector']); nt.links.new(snz.outputs['Fac'],sramp.inputs['Fac'])
    nt.links.new(wmix.outputs['Color'],smix.inputs['Color1']); nt.links.new(sramp.outputs['Color'],smix.inputs['Color2'])
    nt.links.new(smix.outputs['Color'],bsdf.inputs['Base Color'])
else: bsdf.inputs['Base Color'].default_value=(0.85,0.84,0.82,1)
if 'nor' in wall_tex:
    n=tex(wall_tex['nor'],False); nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=0.34
    nt.links.new(n.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],bsdf.inputs['Normal'])
if 'arm' in wall_tex:
    a=tex(wall_tex['arm'],False); sep=nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(a.outputs['Color'],sep.inputs['Color']); nt.links.new(sep.outputs['Green'],bsdf.inputs['Roughness'])
# geometry helpers
def box(name,loc,scale,material,bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('bev','BEVEL'); mod.width=min(bevel,0.0008); mod.segments=4  # v47 bevel .5-1mm seg3-5
        wn=o.modifiers.new('wn','WEIGHTED_NORMAL'); wn.keep_sharp=True  # v47 weighted normal
        bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o
def cyl(name,loc,radius,depth,material,verts=128):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=radius,depth=depth,location=loc,rotation=(math.pi/2,0,0))
    o=bpy.context.object; o.name=name; bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o
# wall + side return for depth (corner left, blurred)
bpy.ops.mesh.primitive_plane_add(size=2.4,location=(0,0.0535,0),rotation=(math.pi/2,0,0))  # v46 wall FLUSH with plate back y=0.0535, no floating gap
wall=bpy.context.object; wall.name='wall'; wall.data.materials.append(wall_m)
bpy.ops.mesh.primitive_plane_add(size=2.4,location=(-0.62,-0.55,0),rotation=(math.pi/2,0,math.pi/2))
side=bpy.context.object; side.data.materials.append(wall_m)
if angle.startswith('a'): wall.hide_render=True; side.hide_render=True
# v29 hero wall context: skirting board, floor strip, wall panel moulding (hero only)
_ctx=[]
_skirt_m=noise_bump(mat('skirting',(0.86,0.85,0.82),0.42),420,0.18,0.05)
_ctx.append(box('skirting',(0,0.048,-0.238),(2.4,0.024,0.070),_skirt_m,0.003))  # v34 skirting 30mm lower, raised mounting
_ctx.append(box('skirting_cap',(0,0.042,-0.201),(2.4,0.036,0.010),_skirt_m,0.003))
_ctx.append(box('skirting_groove',(0,0.040,-0.215),(2.4,0.040,0.004),mat('skirt_groove',(0.62,0.61,0.58),0.55),0.001))
_floor_m=noise_bump(mat('floor_oak',(0.42,0.30,0.20),0.17),260,0.30,0.08)  # v33 polished floor reflection
_fb=_floor_m.node_tree.nodes['Principled BSDF']
try:
    _fb.inputs['Coat Weight'].default_value=0.85; _fb.inputs['Coat Roughness'].default_value=0.10
except Exception: pass
bpy.ops.mesh.primitive_plane_add(size=2.4,location=(0,-0.55,-0.275))
_fl=bpy.context.object; _fl.name='floor'; _fl.data.materials.append(_floor_m); _ctx.append(_fl)
for _i in range(7):  # floor plank seams
    _ctx.append(box(f'plank_seam_{_i}',(-0.9+_i*0.30,-0.55,-0.2744),(0.003,1.8,0.0012),mat(f'ps{_i}',(0.32,0.24,0.17),0.7)))
if angle!='hero':
    for _o in _ctx: _o.hide_render=True

# thermostat: trim plate, housing, ring, glass, display
plate_m=dust_specks(noise_bump(mat('plate',(0.83,0.825,0.81),0.48),900,0.09,0.04),900,0.10)  # v47 organic micro-dust, not stucco  # v44 organic micro-dust  # v26 finer grain  # v24 visible molded plastic microtexture
# v8: recess box removed - it was the rectangular outline root cause
_plate=box('trim_plate',(DX,0.049,0),(0.130,0.009,0.130),plate_m,0.002)
# v46 contact shadow: soft dark halo on wall hugging plate perimeter (plate flush, grounded)
_cs_m=bpy.data.materials.new('contact_shadow'); _cs_m.use_nodes=True
_csn=_cs_m.node_tree; _csb=_csn.nodes['Principled BSDF']
_csb.inputs['Base Color'].default_value=(0.16,0.15,0.14,1); _csb.inputs['Roughness'].default_value=1.0
_ctc=_csn.nodes.new('ShaderNodeTexCoord'); _csep=_csn.nodes.new('ShaderNodeSeparateXYZ')
_cabs1=_csn.nodes.new('ShaderNodeMath'); _cabs1.operation='ABSOLUTE'
_cabs2=_csn.nodes.new('ShaderNodeMath'); _cabs2.operation='ABSOLUTE'
_cmax=_csn.nodes.new('ShaderNodeMath'); _cmax.operation='MAXIMUM'
_cmap=_csn.nodes.new('ShaderNodeMapRange'); _cmap.inputs['From Min'].default_value=0.058; _cmap.inputs['From Max'].default_value=0.072
_cramp=_csn.nodes.new('ShaderNodeValToRGB')
_cramp.color_ramp.elements[0].position=0.0; _cramp.color_ramp.elements[0].color=(0,0,0,1)
_cramp.color_ramp.elements[1].position=1.0; _cramp.color_ramp.elements[1].color=(0,0,0,1)
for _pos,_val in ((0.42,0.42),(0.62,0.20)):
    _el=_cramp.color_ramp.elements.new(_pos); _el.color=(_val,_val,_val,1)
_csn.links.new(_ctc.outputs['Object'],_csep.inputs['Vector'])
_csn.links.new(_csep.outputs['X'],_cabs1.inputs[0]); _csn.links.new(_csep.outputs['Y'],_cabs2.inputs[0])
_csn.links.new(_cabs1.outputs['Value'],_cmax.inputs[0]); _csn.links.new(_cabs2.outputs['Value'],_cmax.inputs[1])
_csn.links.new(_cmax.outputs['Value'],_cmap.inputs['Value']); _csn.links.new(_cmap.outputs['Result'],_cramp.inputs['Fac'])
_csn.links.new(_cramp.outputs['Color'],_csb.inputs['Alpha'])
bpy.ops.mesh.primitive_plane_add(size=0.144,location=(DX,0.05325,0),rotation=(math.pi/2,0,0))
_cs=bpy.context.object; _cs.name='contact_shadow'; _cs.data.materials.append(_cs_m); _cs.visible_shadow=False
if angle.startswith('a'): _cs.hide_render=True
print('V46 plate flush wall y=0.0535 + contact shadow halo')
  # v32 bigger plate, dial margin 21.6mm  # v28 sharp trim edge (was 6mm soft bevel); _plate.rotation_euler=(0,0,0)  # v18 exact symmetry rear holes

# v17 rear: generic clean (NO label text/barcode/brand), refined terminal block, micro-detail
_dark=mat('rear_dark',(0.07,0.07,0.075),0.72)
_steel=mat('rear_steel',(0.78,0.79,0.81),0.11,1.0)  # v43 machined metal, crisp bevel highlight  # v37 sharper metallic screws  # v26 steel screws vs brass washers
# v22: rear shroud panel + perimeter groove REMOVED entirely - screws/holes sit on clean flange, nothing near them
# v22 alignment channel lines: vertical, exactly through screw/hole column x=+-0.0525, segments stop clear of screw washers (z=+-0.047 r=0.004) and hole rims (z=0 r=0.0034)
_chan_m=mat('align_channel',(0.42,0.42,0.40),0.62)
for _cx in (-0.0575,0.0575):  # v32 screw column on bigger plate
    for _cz0,_cz1 in ((0.0055,0.0455),(-0.0455,-0.0055)):
        box('align_channel',(DX+_cx,0.0538,(_cz0+_cz1)/2),(0.0016,0.0008,abs(_cz1-_cz0)),_chan_m,0.0006)
print('ALIGN v32 channel x=+-0.0575 segments z 0.0055..0.0455 clear of washers/holes')
# blank rating area: clean matte inset, thin border only - no text, no barcode, no logo
# v23 molded recess label: sunken pocket floor + inner step + raised chamfered lip + inset plate (generic, NO text/barcode/logo)
_recess_m=noise_bump(mat('label_recess',(0.55,0.545,0.52),0.60),340,0.30,0.08)
_lip_m=noise_bump(mat('label_lip',(0.78,0.77,0.74),0.42),340,0.24,0.07)  # lower rough = chamfer highlight sheen
box('label_recess_floor',(DX,0.05355,0.024),(0.060,0.0009,0.034),_recess_m,0.0025)
box('label_recess_step',(DX,0.05395,0.024),(0.056,0.0007,0.030),noise_bump(mat('label_step',(0.66,0.655,0.63),0.54),340,0.28,0.08),0.002)
for _gx,_gz,_sx,_sz in [(0,0.0415,0.064,0.0032),(0,0.0065,0.064,0.0032),(-0.0305,0.024,0.0032,0.032),(0.0305,0.024,0.0032,0.032)]:
    box('label_lip',(DX+_gx,0.0546,_gz),(_sx,0.0022,_sz),_lip_m,0.0012)
_blank_m=noise_bump(mat('blank_label',(0.74,0.735,0.71),0.64),380,0.22,0.07)
_lab=box('blank_label',(DX,0.05415,0.024),(0.050,0.0007,0.025),_blank_m,0.0018)
# v24 generic rating symbols printed on label: circle-check, triangle, house, thermometer - NO brand/text/barcode/logo
_sym_m=mat('rating_symbol',(0.02,0.02,0.02),0.42)  # v43 silk-screen crisp, near-black
def _sym_box(name,x,z,sx,sz,rot_y=0.0):
    _o=box(name,(DX+x,0.05462,z),(sx,0.00055,sz),_sym_m,0.00008); _o.rotation_euler=(0,rot_y,0); return _o  # v43 sharp silk-screen edge, minimal bevel
def _sym_torus(name,x,z,r,tube=0.00115):  # v43 bolder icon stroke
    bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=tube,major_segments=40,minor_segments=10,location=(DX+x,0.05462,z),rotation=(math.pi/2,0,0))
    _o=bpy.context.object; _o.name=name; _o.data.materials.append(_sym_m); return _o
_sz=0.0296  # v38 icons raised, breathing room above divider
# 1 circle + check
_sym_torus('sym_circle',0.0165,_sz,0.0046)
_sym_box('sym_check_a',0.0176,_sz-0.0008,0.0036,0.00115,-0.7)
_sym_box('sym_check_b',0.0154,_sz+0.0003,0.0050,0.00115,0.65)
# 2 triangle outline + dot
_sym_box('sym_tri_base',0.0055,_sz-0.0039,0.0096,0.00115)
_sym_box('sym_tri_l',0.0079,_sz+0.0002,0.0102,0.00115,1.05)
_sym_box('sym_tri_r',0.0031,_sz+0.0002,0.0102,0.00115,-1.05)
cyl('sym_tri_dot',(DX+0.0055,0.05462,_sz-0.0018),0.00095,0.00045,_sym_m,20)
# 3 house: walls + roof
_sym_box('sym_house_l',-0.0024,_sz-0.0016,0.00115,0.0056)
_sym_box('sym_house_r',-0.0086,_sz-0.0016,0.00115,0.0056)
_sym_box('sym_house_base',-0.0055,_sz-0.0043,0.0073,0.00115)
_sym_box('sym_roof_l',-0.0034,_sz+0.0028,0.0062,0.00115,0.72)
_sym_box('sym_roof_r',-0.0076,_sz+0.0028,0.0062,0.00115,-0.72)
# 4 thermometer: bulb + stem
_sym_torus('sym_thermo_bulb',-0.0165,_sz-0.0030,0.0024,0.00085)
_sym_box('sym_thermo_stem',-0.0165,_sz+0.0020,0.0017,0.0070)
# v37 second row: printed specification lines (no fake text/barcode/brand), divider under icons
_sym_box('sym_divider',0,0.0214,0.042,0.0008)  # v38 divider lowered, ~3mm clear of icon bottoms
for _i,(_z,_w) in enumerate(((0.0187,0.038),(0.0160,0.031),(0.0133,0.035))):
    _sym_box(f'sym_spec_line_{_i}',-0.021+_w/2,_z,_w,0.00115)
print('LABEL generic rating symbols only, no brand/text/barcode')
# v21 panel dots removed
# cable channel groove from terminal block to bottom edge + strain-relief ribs
# v30 wire routing channel: recessed trough terminal->bottom edge, side rails, strain-relief clamp
box('cable_channel',(DX,0.0539,-0.054),(0.062,0.0012,0.026),mat('channel',(0.13,0.13,0.125),0.68),0.001)  # v38 wide trough, all 6 vertical wires inside
for _rx in (-0.0325,0.0325):  # v38 rails outside outer wires x=+-27.5mm
    box('channel_rail',(DX+_rx,0.0552,-0.054),(0.003,0.0038,0.026),noise_bump(mat('chan_rail',(0.52,0.515,0.49),0.5),340,0.25,0.07),0.001)
for _i in range(4):  # strain-relief ribs across channel floor
    box(f'strain_rib_{_i}',(DX,0.0548,-0.0465-_i*0.0034),(0.060,0.0014,0.0016),mat(f'sr{_i}',(0.55,0.54,0.51),0.55))
# strain-relief clamp bar over wire bundle + 2 screws (wires pass under it)
box('strain_clamp',(DX,0.0615,-0.058),(0.070,0.0032,0.007),noise_bump(mat('clamp',(0.38,0.38,0.37),0.48),340,0.25,0.07),0.0012)
for _cx in (-0.0325,0.0325):  # v38 clamp screws on rails, 5mm clear of outer wires, no overlap
    cyl('clamp_screw',(DX+_cx,0.0635,-0.058),0.0026,0.0016,_steel,32)
    box('clamp_cross',(DX+_cx,0.0644,-0.058),(0.0036,0.0004,0.0009),_dark)
print('ROUTING channel+rails+ribs+clamp, labels above screws')
# alignment notch top centre + QC dot (plain)
# v39 moulded snap-fit latch pocket: recessed floor + raised chamfered lip frame + snap tab inside slot + side ribs with functional context
_pocket_m=noise_bump(mat('latch_pocket',(0.50,0.495,0.475),0.58),340,0.28,0.08)
_latch_lip=noise_bump(mat('latch_lip',(0.76,0.75,0.72),0.44),340,0.24,0.07)
box('latch_pocket_floor',(DX,0.05375,0.0535),(0.024,0.0010,0.019),_pocket_m,0.002)
for _lx,_lz,_sx,_sz in [(0,0.0632,0.027,0.0030),(0,0.0438,0.027,0.0030),(-0.0122,0.0535,0.0030,0.0165),(0.0122,0.0535,0.0030,0.0165)]:
    box('latch_pocket_lip',(DX+_lx,0.0546,_lz),(_sx,0.0024,_sz),_latch_lip,0.0012)
box('latch_slot',(DX,0.0545,0.0585),(0.011,0.0018,0.0032),_dark,0.0008)  # snap slot mouth inside pocket
box('latch_snap_tab',(DX,0.0549,0.0558),(0.0085,0.0016,0.0026),_latch_lip,0.0007)  # sprung tab below slot
for _gx in (-0.006,0.006): box('latch_guide_rib',(DX+_gx,0.0543,0.0488),(0.0018,0.0016,0.0075),_pocket_m,0.0006)  # guide ribs run into pocket floor
print('LATCH v39 moulded snap pocket floor+lip+tab+ribs')
# --- refined terminal block: plinth, 6 individual cells, dividers, wire tunnels, screw wells ---
_term_m=noise_bump(mat('terminals',(0.21,0.22,0.23),0.58),360,0.30,0.08)  # v23 grain + deeper tone
_term_top=mat('term_top',(0.25,0.26,0.27),0.50)
# v19 terminal flush INSIDE plate: recessed pocket, rim rear y=0.0578, all terminal parts below rim
box('pocket_base',(DX,0.0543,-0.032),(0.086,0.0016,0.032),mat('pocket_base',(0.36,0.355,0.34),0.55),0.002)  # v22 fills plate-to-pocket gap after shroud removal
box('pocket_floor',(DX,0.0551,-0.032),(0.084,0.0006,0.030),mat('pocket_floor',(0.16,0.16,0.17),0.72),0.002)
_rim_m=noise_bump(mat('pocket_rim',(0.40,0.395,0.38),0.44),340,0.26,0.07)  # v23 chamfer sheen on rim
for _rx,_rz,_sx,_sz in [(0,-0.0165,0.086,0.003),(0,0.0165,0.086,0.003),(-0.0415,0,0.003,0.030),(0.0415,0,0.003,0.030)]:
    box('pocket_rim',(DX+_rx,0.0564,-0.032+_rz),(_sx,0.0028,_sz),_rim_m,0.001)
for _rx,_rz,_sx,_sz in [(-0.0392,0,0.0018,0.027),(0.0392,0,0.0018,0.027)]:  # side shadow walls only; top/bottom caused pure-black cells
    box('pocket_shadow_wall',(DX+_rx,0.0556,-0.032+_rz),(_sx,0.0026,_sz),mat('psw',(0.10,0.10,0.105),0.85),0.0006)
box('terminal_plinth',(DX,0.0539,-0.032),(0.078,0.0012,0.026),mat('plinth',(0.24,0.25,0.26),0.55),0.002)
box('terminal_block',(DX,0.0539,-0.032),(0.072,0.0024,0.021),_term_m,0.0025)
box('terminal_lid',(DX,0.0557,-0.032),(0.070,0.0006,0.019),_term_top,0.0015)
for _i in range(7):  # cell divider ribs
    box(f'term_divider_{_i}',(DX-0.033+_i*0.011,0.0554,-0.032),(0.0016,0.0028,0.020),mat(f'td{_i}',(0.10,0.11,0.12),0.6))
for _i in range(6):
    _x=DX-0.0275+_i*0.011
    # screw well (recess ring) + washer + screw head + phillips cross
    cyl(f'term_well_{_i}',(_x,0.0558,-0.032),0.0045,0.0008,_dark,40)
    cyl(f'term_washer_{_i}',(_x,0.0561,-0.032),0.0037,0.0006,mat(f'twa{_i}',(0.82,0.58,0.24),0.22,0.98),40)  # v26 brass contact washer
    cyl(f'term_screw_{_i}',(_x,0.0563,-0.032),0.0031,0.0009,_steel,48)
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=0.0031,radius2=0.00245,depth=0.00055,location=(_x,0.05695,-0.032),rotation=(math.pi/2,0,0))  # v43 machined chamfer bevel on screw head
    _bv=bpy.context.object; _bv.name=f'term_screw_bevel_{_i}'; _bv.data.materials.append(_steel); bpy.ops.object.shade_smooth()
    box(f'term_cross_a_{_i}',(_x,0.05725,-0.032),(0.0038,0.00035,0.00095),mat(f'tcx{_i}',(0.015,0.015,0.015),0.5),0.00005)
    box(f'term_cross_b_{_i}',(_x,0.05725,-0.032),(0.00095,0.00035,0.0038),mat(f'tcy{_i}',(0.015,0.015,0.015),0.5),0.00005)
    # wire entry tunnel on top edge: dark mouth + inner throat + guide ribs
    box(f'wire_mouth_{_i}',(_x,0.0549,-0.0208),(0.0072,0.0024,0.0028),_dark,0.001)
    box(f'wire_throat_{_i}',(_x,0.0544,-0.0222),(0.0048,0.0016,0.002),mat(f'wt{_i}',(0.02,0.02,0.02),0.85))
    box(f'wire_guide_{_i}',(_x,0.0559,-0.0198),(0.0082,0.0010,0.0016),_term_top)
    # v21 cell pips removed

# v27 terminal generic letters (industry-standard designations, no brand)
_lab_m=mat('term_letters',(0.97,0.97,0.95),0.42,emit=(0.9,0.9,0.88),emit_str=0.35)  # v30 labels bright
box('label_strip',(DX,0.05595,-0.0258),(0.068,0.0007,0.0075),mat('label_strip',(0.05,0.05,0.055),0.6),0.001)  # v30 dark backing so letters read
for _i,_ch in enumerate('OGWYCR'):  # rear view reads R C Y W G O
    _x=DX-0.0275+_i*0.011
    bpy.ops.object.text_add(location=(_x,0.05645,-0.0258),rotation=(math.pi/2,0,math.pi))  # v30 above screw, clear of wires
    _t=bpy.context.object; _t.name=f'term_letter_{_ch}'; _t.data.body=_ch
    _t.data.size=0.0062  # v30 larger channel labels; _t.data.align_x='CENTER'; _t.data.align_y='CENTER'
    _t.data.extrude=0.00018; _t.data.materials.append(_lab_m)
# mounting screws: countersink washer + head + phillips cross + rubber pads beside
# v20 corner screws on outer flange: washer x 0.046..0.054 clears groove(0.0435) and pocket rim(<=0.043), z 0.040..0.048 clears plate edge(0.059)
for _sx,_sz in [(-0.0575,0.052),(0.0575,0.052),(-0.0575,-0.052),(0.0575,-0.052)]:  # v32  # v21 washer inner |x|=0.0485 clears panel/shroud half 0.048 by 0.5mm
    cyl('mount_gasket',(DX+_sx,0.0542,_sz),0.0052,0.0008,mat('mg',(0.05,0.05,0.055),0.9),44)  # v37 gasket seat, no abrupt protrusion
    cyl('mount_washer',(DX+_sx,0.0548,_sz),0.0044,0.0010,mat('mw',(0.42,0.42,0.41),0.38,0.7),44)  # v37 chamfered seat washer
    cyl('mount_screw',(DX+_sx,0.0555,_sz),0.0032,0.0018,_steel,48)
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=0.0032,radius2=0.00255,depth=0.00055,location=(DX+_sx,0.05665,_sz),rotation=(math.pi/2,0,0))  # v43 machined bevel
    _mb=bpy.context.object; _mb.name='mount_screw_bevel'; _mb.data.materials.append(_steel); bpy.ops.object.shade_smooth()
    box('mount_cross_a',(DX+_sx,0.05655,_sz),(0.0044,0.0005,0.0011),_dark)
    box('mount_cross_b',(DX+_sx,0.05655,_sz),(0.0011,0.0005,0.0044),_dark)
# v20 side mounting holes aligned with screw columns, mirror symmetric pair
for _sx in (-0.0575,0.0575):  # v32 holes aligned screw columns
    cyl('mount_hole_rim',(DX+_sx,0.0544,0.0),0.0034,0.0008,mat('mhr',(0.30,0.30,0.29),0.55),36)
    cyl('mount_hole',(DX+_sx,0.0549,0.0),0.0024,0.0012,mat('pad',(0.05,0.05,0.05),0.85),36)

# v29 rear wiring: coloured thermostat wires O G W Y C R into terminal, bundled down behind plate
_wire_cols=[(0.85,0.38,0.06),(0.10,0.55,0.22),(0.92,0.92,0.90),(0.95,0.75,0.08),(0.08,0.28,0.85),(0.82,0.10,0.08)]
for _i,_wc in enumerate(_wire_cols):
    _x=DX-0.0275+_i*0.011
    _wm=noise_bump(mat(f'wire_{_i}',_wc,0.42),700,0.12,0.04)
    _cu=bpy.data.curves.new(f'wire_{_i}','CURVE'); _cu.dimensions='3D'; _cu.bevel_depth=0.0017; _cu.bevel_resolution=4; _cu.resolution_u=24
    _sp=_cu.splines.new('BEZIER'); _sp.bezier_points.add(5)  # v30b 6 points
    _pts=[(_x,0.0565,-0.0355),(_x,0.0580,-0.052),(_x,0.0605,-0.068),(DX+(_i-2.5)*0.0020,0.0662,-0.086),(DX+(_i-2.5)*0.0008,0.0675,-0.100),(DX+(_i-2.5)*0.0005,0.0675,-0.114)]  # v43 bundle dead-centre on boot axis (y=67.5) before boot top; red x=DX+5mm->centre, no front-edge entry
    for _bp,_co in zip(_sp.bezier_points,_pts):
        _bp.co=_co; _bp.handle_left_type='VECTOR'; _bp.handle_right_type='VECTOR'  # v32 straight clean segments, no loops
    _wo=bpy.data.objects.new(f'wire_{_i}',_cu); sc.collection.objects.link(_wo); _cu.materials.append(_wm)
    if angle=='hero': _wo.hide_render=True
    cyl(f'wire_copper_{_i}',(_x,0.0562,-0.0418),0.0009,0.004,mat(f'cu{_i}',(0.72,0.38,0.18),0.30,1.0),20)
# v40 outer cable sheath: SAME centreline as wire convergence + boot, radius 7.0mm fully encloses
# wire bundle (max wire extent from axis 5.8mm at z=-100, 3.9mm at z=-114) — no clipping possible
_cu=bpy.data.curves.new('cable_sheath','CURVE'); _cu.dimensions='3D'; _cu.bevel_depth=0.0070; _cu.bevel_resolution=6; _cu.resolution_u=24
_sp=_cu.splines.new('BEZIER'); _sp.bezier_points.add(2)
for _bp,_co in zip(_sp.bezier_points,[(DX,0.0675,-0.096),(DX,0.0675,-0.150),(DX+0.002,0.0685,-0.230)]):  # v42 sheath vertical axis y=67.5, centred on DX/boot
    _bp.co=_co; _bp.handle_left_type='AUTO'; _bp.handle_right_type='AUTO'
_wo=bpy.data.objects.new('cable_sheath',_cu); sc.collection.objects.link(_wo)
if angle=='hero': _wo.hide_render=True
_cu.materials.append(noise_bump(mat('sheath',(0.78,0.77,0.74),0.55),500,0.20,0.06))
print('WIRES O G W Y C R coloured, enclosed in centred sheath r=7.0mm')
# v40 strain-relief boot: tapered frustum on the SAME axis (tilt 0.156 rad = axis dy/dz), wires enter
# wide top, white sheath exits round bottom centred — grommet centred, no tilt/offset vs cable core
_grom_m=noise_bump(mat('grommet_rubber',(0.030,0.030,0.032),0.92),420,0.25,0.06)
# v41 flange ears REMOVED (Gemini asymmetric ears) — boot alone, symmetric about DX
bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=0.0076,radius2=0.0105,depth=0.036,location=(DX,0.0675,-0.102),rotation=(0,0,0))  # v42 boot axis vertical, on sheath centreline
_go=bpy.context.object; _go.name='grommet_boot'; _go.data.materials.append(_grom_m); _go.scale=(1.0,1,1)  # v42 boot circular, symmetric
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
for _ri,(_rz,_rr) in enumerate(((-0.098,0.0096),(-0.106,0.0088),(-0.114,0.0080))):  # ribs follow boot taper, centred on axis
    _ry=0.0675  # v42 ribs on vertical boot axis
    bpy.ops.mesh.primitive_torus_add(major_radius=_rr,minor_radius=0.0013,major_segments=64,minor_segments=10,location=(DX,_ry,_rz),rotation=(0,0,0))
    _ro=bpy.context.object; _ro.name=f'grommet_rib_{_ri}'; _ro.data.materials.append(_grom_m); _ro.scale=(1.0,1,1)  # v42 ribs circular on axis
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
print('GROMMET v40 centred tapered boot + 3 ribs on sheath axis, wires enclosed')
if angle=='hero':
    for _o in bpy.data.objects:
        if _o.name.startswith(('grommet','wire_grommet')): _o.hide_render=True

print('SYMMETRY v32 screws x=+-0.0575 z=+-0.052 plate_half=0.0650 dial_margin=0.0216')
print('SYMMETRY v32 holes x=+-0.0575 z=0 vent_rows=0.0260/0.0380')
# v19 vent DEEP recessed holes: real boolean cuts through housing wall to dark inner core
housing_m=dust_specks(noise_bump(mat('housing',(0.70,0.695,0.685),0.54),900,0.10,0.04),900,0.10)  # v47 organic micro-dust  # v26 finer grain  # v24 visible plastic microtexture
_housing=cyl('housing',(DX,0.032,0),0.0415,0.030,housing_m,160)  # v24 dial smaller, plate margin 7mm->11.5mm
cyl('vent_sleeve',(DX,0.032,0),0.0390,0.029,mat('vent_sleeve',(0.018,0.018,0.020),0.96),128)
cyl('vent_core',(DX,0.032,0),0.0360,0.028,noise_bump(mat('vent_core',(0.012,0.012,0.014),0.97),300,0.30,0.05),128)  # v24 vent depth 4.0mm + channel recess wall-to-core
_cutters=bpy.data.collections.new('vent_cutters'); sc.collection.children.link(_cutters)
for _row,_vy in enumerate((0.0260,0.0380)):  # v20 rows symmetric about housing centre 0.032 (+-0.006)
    for _i in range(36):  # v42 finer vent, less chunky
        _a=_i/36*2*math.pi  # v42 rows aligned, pitch 6.81mm at r39, slot=strut=3.4
        bpy.ops.mesh.primitive_cube_add(location=(DX+math.cos(_a)*0.0390,_vy,math.sin(_a)*0.0390))
        _v=bpy.context.object; _v.name=f'vent_cut_{_row}_{_i}'
        _v.dimensions=(0.024,0.0042 if _row==0 else 0.0036,0.0034)  # v43 top row 3.9 vs bottom 4.2 optical compensation (elevation), slot=strut tangential, rhythm reads equal in profile
        _v.rotation_euler=(0,-_a,0)  # v31 rotation actually applied (was inside comment)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        for _c in list(_v.users_collection): _c.objects.unlink(_v)
        _cutters.objects.link(_v); _v.hide_render=True
_bool=_housing.modifiers.new('vents','BOOLEAN'); _bool.operation='DIFFERENCE'
try:
    _bool.operand_type='COLLECTION'; _bool.collection=_cutters
except Exception as _e:
    print('VENT BOOL collection fail',_e)
_bool.solver='EXACT'
bpy.context.view_layer.objects.active=_housing
bpy.ops.object.modifier_apply(modifier=_bool.name)
print('VENT HOLES applied, housing verts',len(_housing.data.vertices))
# v24 vent channel ribs: raised bands flank vent rows so holes sit in a recessed channel (depth read)
for _ry in (0.0200,0.0320,0.0440):
    cyl('vent_channel_rib',(DX,_ry,0),0.0420,0.0028,housing_m,160)  # v41 ribs 2.8mm, slot-rib gaps uniform 2.1mm  # v28 ribs thicker, even 3.0mm
# v26 groove removed: coincided with bottom vent rib, made ribs uneven
# v24 gasket transitions: dark rubber seals plate->housing and housing->ring
_gasket_m=noise_bump(mat('gasket_rubber',(0.028,0.028,0.030),0.90),420,0.25,0.06)
cyl('gasket_seat_plate',(DX,0.0464,0),0.0434,0.0016,mat('seat_plate',(0.42,0.415,0.40),0.55),160)  # v27 machined seat lip, overlaps plate
cyl('gasket_plate',(DX,0.0442,0),0.0426,0.0036,_gasket_m,160)
cyl('gasket_ring',(DX,0.0186,0),0.0410,0.0032,_gasket_m,160)
cyl('gasket_seat_ring',(DX,0.0166,0),0.0418,0.0014,mat('seat_ring',(0.40,0.40,0.42),0.45,0.6),160)  # v27 seat lip ring side
ring_m=noise_bump(mat('ring_metal',(0.50,0.52,0.55),0.58,0.95),460,0.006,0.03)  # v6 groove shading deeper  # v47 noise roughness  # v42 rim rolloff smoother  # v36 rim smoother  # v35 rim highlight smoother rolloff  # v34 smooth highlight rolloff  # v27 specular contrast  # v19 bezel even satin, no dashed white
ring=cyl('ring',(DX,0.010,0),0.0402,0.018,ring_m,160)  # v24 smaller dial
# knurl ridges around ring
ridges=[]
ridge_m=noise_bump(mat('ridge_satin',(0.30,0.32,0.35),0.42,0.94),460,0.005,0.025)  # v7 ridge contrast up  # v6 knurl contrast  # v5 knurl readable: darker+specular travel  # v47 noise roughness  # v42 knurl highlight even  # v36 rim smoother  # v35 knurl rim smooth  # v34 knurl highlight smooth  # v20 grip ribs darker than ring for read
for i in range(96):
    a=i/96*2*math.pi
    bpy.ops.mesh.primitive_cube_add(location=(DX+math.cos(a)*0.0407,0.010,math.sin(a)*0.0407))  # v6 ridge centre out
    o=bpy.context.object; o.dimensions=(0.0028,0.0155,0.0017); o.rotation_euler=(0,-a,0)  # v6 ridge protrudes 1.9mm, groove deeper  # outer 0.0472 > ring 0.0460, grip protrudes 1.2mm
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    _bm=o.modifiers.new('bev','BEVEL'); _bm.width=0.00020; _bm.segments=2  # v6 sharper groove edge
    o.data.materials.append(ridge_m); ridges.append(o)
# v2 index marker: visible dial rotation proof (Gemini motion fault)
bpy.ops.mesh.primitive_cube_add(location=(DX,0.0008,0.0385))
_marker=bpy.context.object; _marker.name='dial_index'; _marker.dimensions=(0.0035,0.0012,0.0075)  # v7 marker wider for rotation read (v6 0.0032)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
_marker.data.materials.append(mat('dial_index_m',(0.95,0.62,0.18),0.35,0.2,emit=(1.0,0.55,0.12),emit_str=0.95))
ridges.append(_marker)
# v6 index notch: dark inlaid groove strip across knurl depth, centred on marker axis,
# rotates with dial (breaks knurl periodicity so physical ring rotation is unmistakable)
bpy.ops.mesh.primitive_cube_add(location=(DX,0.010,0.0419))
_notch=bpy.context.object; _notch.name='dial_notch'; _notch.dimensions=(0.0050,0.0165,0.0014)  # v7 notch wider (v6 0.0042)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
_nb=_notch.modifiers.new('bev','BEVEL'); _nb.width=0.00030; _nb.segments=2
_notch.data.materials.append(mat('dial_notch_m',(0.022,0.022,0.026),0.50,0.30))
ridges.append(_notch)
# display: crisp 2048 UI texture planes (72->71->70), flat glass, no bubble
cyl('display_back',(DX,0.002,0),0.0365,0.004,mat('disp_back',(0.0,0.008,0.045),0.25),128)  # v28 deep navy
cyl('gasket_display',(DX,0.0004,0),0.0372,0.0016,_gasket_m,128)  # v24 display seal ring
ui_m=bpy.data.materials.new('ui_mix'); ui_m.use_nodes=True
nt=ui_m.node_tree; b=nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value=0.60; b.inputs['Emission Strength'].default_value=1.85; b.inputs['Base Color'].default_value=(0,0,0,1)  # v46 sublabel sharp/bright through glass  # v45 display not blown flat  # v44 subtext edge clarity at 4K, no bloom clip; b.inputs['Base Color'].default_value=(0,0,0,1)
texs=[]
for temp in (72,71,70):
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.join(SCRIPT_DIR,f'ui_{temp}.png')); t.interpolation='Cubic'; texs.append(t)  # v47 UI 4096 cubic  # v35 4096 UI, smart interp
mix1=nt.nodes.new('ShaderNodeMixRGB'); mix2=nt.nodes.new('ShaderNodeMixRGB')
nt.links.new(texs[0].outputs['Color'],mix1.inputs['Color1']); nt.links.new(texs[1].outputs['Color'],mix1.inputs['Color2'])
nt.links.new(mix1.outputs['Color'],mix2.inputs['Color1']); nt.links.new(texs[2].outputs['Color'],mix2.inputs['Color2'])
nt.links.new(mix2.outputs['Color'],b.inputs['Emission Color'])
nt.links.new(texs[0].outputs['Alpha'],b.inputs['Alpha'])
bpy.ops.mesh.primitive_plane_add(size=0.070,location=(DX,-0.0005,0),rotation=(math.pi/2,0,0))
ui_plane=bpy.context.object; ui_plane.name='ui'; ui_plane.data.materials.append(ui_m); ui_plane.pass_index=1  # v7 denoise-exclusion mask

# v4 (arc sync from v3) ARC SYNC root fix: tick ring is GEOMETRY (texture arc removed). Angle phi from top,
# clockwise positive as seen from camera: x=DX+r*sin(phi), z=r*cos(phi). Endpoint phi equals
# dial rotation degrees exactly (72->0, 71->-24, 70->-48): cooling moves endpoint AND dial
# marker counter-clockwise together; warming moves both clockwise. Filled arc = -150..phi.
ARC_TICKS=[]
for _ti in range(51):
    _phi=-150+_ti*6  # -150..+150 step 6, bottom gap like v2
    _pr=math.radians(_phi); _tr=0.0312
    bpy.ops.mesh.primitive_cube_add(location=(DX+math.sin(_pr)*_tr,-0.00078,math.cos(_pr)*_tr))
    _to=bpy.context.object; _to.name=f'arc_tick_{_ti:02d}'
    _to.dimensions=(0.00068,0.00045,0.0031); _to.rotation_euler=(0,_pr,0)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    _tm=bpy.data.materials.new(f'arc_tick_m_{_ti:02d}'); _tm.use_nodes=True
    _tb=_tm.node_tree.nodes['Principled BSDF']
    _tb.inputs['Base Color'].default_value=(0.05,0.09,0.16,1); _tb.inputs['Roughness'].default_value=0.45
    _tb.inputs['Emission Color'].default_value=(0.72,0.86,1.0,1); _tb.inputs['Emission Strength'].default_value=0.16
    _to.data.materials.append(_tm)
    _to.pass_index=1  # v7 arc ticks also excluded from denoise
    ARC_TICKS.append((_phi,_to,_tb.inputs['Emission Strength']))
print('ARC v3 geometry tick ring 51 ticks phi -150..150 step6 endpoint=dial_deg')
# flat glass cover, subtle
glass_m=bpy.data.materials.new('glass'); glass_m.use_nodes=True
nt=glass_m.node_tree; b=nt.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=(0.95,0.97,1,1); b.inputs['Roughness'].default_value=0.045  # v47 Gemini glass rough .03-.06 continuous reflection  # v34 broader glossy sheen  # v32 sharper glass highlight  # v26 glass reflection visible
b.inputs['Transmission Weight'].default_value=0.0; b.inputs['IOR'].default_value=1.5  # v47 Gemini IOR1.5
try:
 b.inputs['Coat Weight'].default_value=0.5; b.inputs['Coat Roughness'].default_value=0.08  # v47 coat .35-.6
except Exception: pass
b.inputs['Alpha'].default_value=0.020  # v32  # v28 glass veil near-zero so navy stays deep
try: b.inputs['Specular IOR Level'].default_value=1.0  # v34 glossy whisper  # v32 glass highlight  # v28 no milky lift
except Exception: pass
# v15 fingerprint smudge: sparse soft patch, alpha 0.002->0.030 + roughness up, lower-right of glass
gtc=nt.nodes.new('ShaderNodeTexCoord'); gmap=nt.nodes.new('ShaderNodeMapping')
gmap.inputs['Location'].default_value=(0.35,0,0.30); gmap.inputs['Scale'].default_value=(1,1,1)
gnz=nt.nodes.new('ShaderNodeTexNoise'); gnz.inputs['Scale'].default_value=14; gnz.inputs['Detail'].default_value=5; gnz.inputs['Roughness'].default_value=0.85
gramp=nt.nodes.new('ShaderNodeValToRGB')
gramp.color_ramp.elements[0].position=0.62; gramp.color_ramp.elements[0].color=(0.020,0.020,0.020,1)  # v46  # v42 veil halved  # v34 glass alpha up, still whisper  # v28 fingerprint alpha down
gramp.color_ramp.elements[1].position=0.85; gramp.color_ramp.elements[1].color=(0.034,0.034,0.034,1)  # v46
nt.links.new(gtc.outputs['Object'],gmap.inputs['Vector']); nt.links.new(gmap.outputs['Vector'],gnz.inputs['Vector'])
nt.links.new(gnz.outputs['Fac'],gramp.inputs['Fac']); nt.links.new(gramp.outputs['Color'],b.inputs['Alpha'])
glass=cyl('glass',(DX,-0.0018,0),0.0365,0.0012,glass_m,128); glass.visible_glossy=True  # v24 reflection visible, subtle
# v28 glass edge highlight: polished rim torus catching key light as a bright edge line
_edge_m=mat('glass_edge',(0.85,0.92,1.0),0.14,0.0,emit=(0.55,0.68,0.90),emit_str=0.035)  # v47 rim no abrupt step, no abrupt white step  # v36 rim smooth no abrupt step, no abrupt step  # v34 edge highlight  # v32 edge highlight
bpy.ops.mesh.primitive_torus_add(major_radius=0.0362,minor_radius=0.00045,major_segments=160,minor_segments=12,location=(DX,-0.0022,0),rotation=(math.pi/2,0,0))
_gedge=bpy.context.object; _gedge.name='glass_edge'; _gedge.data.materials.append(_edge_m)
# v32 glass crescent highlight: thin emissive arc upper-left, reads as window reflection, no milky veil
_hl_m=mat('glass_highlight',(0.90,0.95,1.0),0.05,0.0,emit=(0.75,0.85,1.0),emit_str=0.0)  # v45 fake crescent streak OFF, real glass sheen only  # v42 crescent near-invisible, real sheen carries  # v36 crescent softer, broader sheen carries  # v34 crescent stronger
_hcu=bpy.data.curves.new('glass_highlight','CURVE'); _hcu.dimensions='3D'; _hcu.bevel_depth=0.00045; _hcu.bevel_resolution=3; _hcu.resolution_u=32  # v34 crescent wider
_hsp=_hcu.splines.new('BEZIER'); _hsp.bezier_points.add(4)
for _bp,_deg in zip(_hsp.bezier_points,(168,150,132,114,98)):
    _a=math.radians(_deg); _bp.co=(DX+math.cos(_a)*0.0332,-0.0027,math.sin(_a)*0.0332)
    _bp.handle_left_type='AUTO'; _bp.handle_right_type='AUTO'
_hwo=bpy.data.objects.new('glass_highlight',_hcu); sc.collection.objects.link(_hwo); _hcu.materials.append(_hl_m)
print('GLASS v35 specular 1.0 rough 0.045 alpha 0.030-0.055 edge emit 0.50 crescent emit 0.65')
# v35 diagonal glass reflection: soft double window-pane band across display, alpha-only, no veil over text
_diag_m=bpy.data.materials.new('glass_diag'); _diag_m.use_nodes=True
_dnt=_diag_m.node_tree; _db=_dnt.nodes['Principled BSDF']
_db.inputs['Base Color'].default_value=(0.88,0.93,1.0,1); _db.inputs['Roughness'].default_value=0.05
_db.inputs['Emission Color'].default_value=(0.80,0.88,1.0,1); _db.inputs['Emission Strength'].default_value=0.13  # v48b sheen wide but not washed  # v48 wide sheen visible  # v47 continuous glass gradient  # v45 diag sheen whisper
_dtc=_dnt.nodes.new('ShaderNodeTexCoord'); _dmap=_dnt.nodes.new('ShaderNodeMapping')
_dmap.inputs['Location'].default_value=(0.5,0.5,0); _dmap.inputs['Rotation'].default_value=(0,0,0.72); _dmap.inputs['Scale'].default_value=(3.1,3.1,3.1)  # v48 wider glass sheen  # v47 continuous full-face sheen  # v36 broader diagonal sheen
_dsep=_dnt.nodes.new('ShaderNodeSeparateXYZ'); _dramp=_dnt.nodes.new('ShaderNodeValToRGB')
_dramp.color_ramp.elements[0].position=0.08; _dramp.color_ramp.elements[0].color=(0,0,0,1)
_dramp.color_ramp.elements[1].position=0.78; _dramp.color_ramp.elements[1].color=(0,0,0,1)
for _pos,_val in ((0.22,0.042),(0.55,0.022)):  # v48 wider/softer  # v47 smooth continuous gradient, no isolated streak/dip  # v42 sheen whisper, text razor
    _el=_dramp.color_ramp.elements.new(_pos); _el.color=(_val,_val,_val,1)
_dnt.links.new(_dtc.outputs['Object'],_dmap.inputs['Vector']); _dnt.links.new(_dmap.outputs['Vector'],_dsep.inputs['Vector'])
_dnt.links.new(_dsep.outputs['X'],_dramp.inputs['Fac']); _dnt.links.new(_dramp.outputs['Color'],_db.inputs['Alpha'])
_diag=cyl('glass_diag',(DX,-0.0029,0),0.0363,0.0003,_diag_m,128); _diag.visible_shadow=False
print('GLASS v36 broader diagonal sheen scale 8.5 alpha 0.045/0.022, rim emit 0.38 crescent 0.45')

# dial empty: ring+ridges rotate around Y (device axis)
dial=bpy.data.objects.new('dial',None); sc.collection.objects.link(dial); dial.location=(DX,0.010,0)
bpy.context.view_layer.update()
for o in [ring]+ridges:
    o.parent=dial
    o.matrix_parent_inverse=dial.matrix_world.inverted()
# v26 dial up 4mm: bottom clearance 13.5->17.5mm, top 13.5->9.5mm (plate half 59, housing r45.5)
DZ=0.0008  # v48 dial DOWN 1.7mm: v47 pixel margins top55 bottom64, 4.5px@2.64px/mm -> equal ~59.5  # v47b Gemini dial +1.5mm (from +1.0) ortho-verify; pixel v46 margins 57/62 v46: plate top91 bottom433@cx, dial top148 bottom371, margins 57 vs 62px, dial centre 259.5 vs plate 262 -> down 1.0mm (~2.6px) = equal  # v44 OPTICAL margin +3.0mm (test at +4.5 overcompensated: top margin read tight; +3.0 balances projection drop): dial +2.5mm compensates projection drop at 8-9deg elevation; physical top 19.1 bottom 24.1, projected hero margins equal
for _o in bpy.data.objects:
    if _o.name.startswith(('housing','vent_sleeve','vent_core','vent_channel_rib','gasket_plate','gasket_ring','gasket_display','gasket_seat_plate','gasket_seat_ring','display_back','ui','glass','glass_edge','glass_diag','glass_highlight','dial','arc_tick')):
        _o.location.z+=DZ
print('V38 icon spacing wire vertical no screw overlap cable boot un-bunched')
print('DIAL v42 dz=+2.5mm optical centre, projected margins equal')
# v7: contact-shadow plane removed (rectangular box artifact); real shadow only
# no LED/sensor protrusions (v6)
# world HDRI
world=bpy.data.worlds.new('W'); sc.world=world; world.use_nodes=True
bg=world.node_tree.nodes['Background']; bg.inputs['Strength'].default_value=0.18  # v28 directional: less ambient wash
if False and 'hdri' in hdri:
    env=world.node_tree.nodes.new('ShaderNodeTexEnvironment'); env.image=bpy.data.images.load(hdri['hdri'])
    mpw=world.node_tree.nodes.new('ShaderNodeMapping'); mpw.inputs['Rotation'].default_value=(0,0,4.2)
    tcw=world.node_tree.nodes.new('ShaderNodeTexCoord')
    world.node_tree.links.new(tcw.outputs['Generated'],mpw.inputs['Vector'])
    world.node_tree.links.new(mpw.outputs['Vector'],env.inputs['Vector'])
    world.node_tree.links.new(env.outputs['Color'],bg.inputs['Color'])
else:
    bg.inputs['Color'].default_value=(0.80,0.82,0.85,1)
    _wnt=world.node_tree
    _bg2=_wnt.nodes.new('ShaderNodeBackground'); _bg2.inputs['Strength'].default_value=0.92
    # v29 background gradient: deep slate bottom -> soft warm-grey top (camera ray only)
    _tc=_wnt.nodes.new('ShaderNodeTexCoord'); _sep=_wnt.nodes.new('ShaderNodeSeparateXYZ')
    _ramp=_wnt.nodes.new('ShaderNodeValToRGB')
    _ramp.color_ramp.elements[0].position=0.18; _ramp.color_ramp.elements[0].color=(0.06,0.08,0.12,1)
    _ramp.color_ramp.elements[1].position=0.82; _ramp.color_ramp.elements[1].color=(0.78,0.78,0.76,1)
    _map=_wnt.nodes.new('ShaderNodeMapRange'); _map.inputs['From Min'].default_value=-0.55; _map.inputs['From Max'].default_value=0.55
    _wnt.links.new(_tc.outputs['Normal'],_sep.inputs['Vector']); _wnt.links.new(_sep.outputs['Z'],_map.inputs['Value'])
    _wnt.links.new(_map.outputs['Result'],_ramp.inputs['Fac']); _wnt.links.new(_ramp.outputs['Color'],_bg2.inputs['Color'])
    _lp=_wnt.nodes.new('ShaderNodeLightPath'); _mixsh=_wnt.nodes.new('ShaderNodeMixShader')
    _wnt.links.new(_lp.outputs['Is Camera Ray'],_mixsh.inputs['Fac'])
    _wnt.links.new(bg.outputs['Background'],_mixsh.inputs[1]); _wnt.links.new(_bg2.outputs['Background'],_mixsh.inputs[2])
    _wnt.links.new(_mixsh.outputs['Shader'],_wnt.nodes['World Output'].inputs['Surface'])  # v23 bg contrast, lighting untouched
# lights: window left (cool), warm practical right
def area(name,loc,energy,size,color):
    d=bpy.data.lights.new(name,'AREA'); d.energy=energy; d.shape='RECTANGLE'; d.size=size; d.size_y=size*1.6; d.color=color
    o=bpy.data.objects.new(name,d); sc.collection.objects.link(o); o.location=loc
    o.rotation_euler=((Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y')).to_euler(); return o
area('window',(-0.70,-0.80,0.70),38,0.42,(1.0,0.95,0.86))  # v46 softer plate shadow  # v34 larger key, smoother bezel highlight  # v33 warm window sun  # v28 directional key: smaller+higher = defined shadows/specular
area('bounce',(0.10,-0.85,-0.55),1.0,1.3,(0.98,0.97,0.95))  # v28 fill halved
area('fill',(1.00,-0.65,-0.20),0.9,0.9,(0.92,0.96,1.0))  # v33  # v28 fill halved
area('backfill',(0.30,0.85,0.45),7,1.1,(1.0,0.99,0.97))
area('backfill2',(-0.55,0.80,-0.30),4,1.0,(0.95,0.97,1.0))
area('rear_rim',(0.75,0.75,0.85),8,0.42,(1.0,0.99,0.96))  # v28 directional rear rim, sharper trim edge light
area('rear_low',(-0.35,0.80,-0.75),4.2,0.9,(0.94,0.96,1.0))  # v23 terminal depth fill
# neutral reflector card right-front: glossy-only, invisible to camera (kills warm/dark ring arc)
bpy.ops.mesh.primitive_plane_add(size=1.1,location=(0.45,-0.42,-0.18),rotation=(0,0,0))
refl=bpy.context.object; refl.name='reflector'
refl.rotation_euler=((Vector((DX,0,0))-refl.location).to_track_quat('Z','Y')).to_euler()
rm=bpy.data.materials.new('refl'); rm.use_nodes=True
em=rm.node_tree.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(0.94,0.97,1.0,1); em.inputs['Strength'].default_value=1.05  # v46 glass/bezel continuous reflection  # v34 broad reflector, even bezel/glass sheen  # v28 reflector down, directional shading kept
rm.node_tree.links.new(em.outputs['Emission'],rm.node_tree.nodes['Material Output'].inputs['Surface'])
refl.data.materials.append(rm)
refl.visible_camera=False; refl.visible_shadow=False; refl.visible_diffuse=False; refl.visible_transmission=False
# v19 mirrored left reflector for even bezel shading both sides
bpy.ops.mesh.primitive_plane_add(size=1.1,location=(-0.20,-0.42,0.22),rotation=(0,0,0))
refl2=bpy.context.object; refl2.name='reflector_left'
refl2.rotation_euler=((Vector((DX,0,0))-refl2.location).to_track_quat('Z','Y')).to_euler()
refl2.data.materials.append(rm)
refl2.visible_camera=False; refl2.visible_shadow=False; refl2.visible_diffuse=False; refl2.visible_transmission=False
# v33 interior realism: window-frame gobo + plant leaf shadow casters (hero only, invisible to camera)
if angle=='hero':
    _gobo_m=mat('gobo',(0.05,0.05,0.05),0.9)
    def _caster(o):
        o.visible_camera=False; o.visible_diffuse=False; o.visible_glossy=False
        o.visible_transmission=False; o.visible_shadow=True
        return o
    _ge=bpy.data.objects.new('window_gobo',None); sc.collection.objects.link(_ge)
    _ge.location=(-0.30,-0.14,0.30)  # v33b gobo near wall = defined pattern
    _ge.rotation_euler=((Vector((-0.70,-0.80,0.70))-Vector(_ge.location)).to_track_quat('Z','Y')).to_euler()
    def _bar(name,loc,dims):
        bpy.ops.mesh.primitive_cube_add(location=(0,0,0)); o=bpy.context.object; o.name=name
        o.dimensions=dims; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        o.data.materials.append(_gobo_m); o.parent=_ge; o.location=loc
        return _caster(o)
    # frame 0.62 x 0.82, 2 cols x 3 rows of panes
    _bar('gobo_top',(0,0.41,0),(0.66,0.045,0.012)); _bar('gobo_bot',(0,-0.41,0),(0.66,0.045,0.012))
    _bar('gobo_left',(-0.31,0,0),(0.045,0.86,0.012)); _bar('gobo_right',(0.31,0,0),(0.045,0.86,0.012))
    _bar('gobo_mull_v',(0,0,0),(0.032,0.82,0.012))
    _bar('gobo_mull_h1',(0,0.137,0),(0.62,0.032,0.012)); _bar('gobo_mull_h2',(0,-0.137,0),(0.62,0.032,0.012))
    # plant: stems + ellipsoid leaves lower-left, soft shadow on wall/skirting
    _leaf_m=mat('leaf_shadow',(0.04,0.06,0.04),0.9)
    import random as _rnd; _rnd.seed(11)
    for _i in range(18):
        _a=_rnd.uniform(-0.9,0.9); _h=_rnd.uniform(0.02,0.30)
        _lx=-0.30+math.sin(_a)*0.18*_rnd.uniform(0.4,1.0); _lz=-0.14+_h  # v33b
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=(_lx,-0.17+_rnd.uniform(-0.02,0.02),_lz))
        _lf=bpy.context.object; _lf.name=f'plant_leaf_{_i}'
        _lf.scale=(0.028,_rnd.uniform(0.003,0.005),_rnd.uniform(0.08,0.13))  # v33b bigger leaves
        _lf.rotation_euler=(_rnd.uniform(-0.5,0.5),_a,_rnd.uniform(-0.6,0.6))
        _lf.data.materials.append(_leaf_m); _caster(_lf)
    for _i in range(7):
        _a=-0.7+_i*0.23
        bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=0.0022,depth=0.34,location=(-0.30+math.sin(_a)*0.08,-0.17,0.0))
        _st=bpy.context.object; _st.name=f'plant_stem_{_i}'
        _st.rotation_euler=(0,_a*0.7,0); _st.data.materials.append(_leaf_m); _caster(_st)
    _sun_d=bpy.data.lights.new('window_sun','SUN'); _sun_d.energy=2.0; _sun_d.angle=0.018; _sun_d.color=(1.0,0.94,0.84)
    _sun=bpy.data.objects.new('window_sun',_sun_d); sc.collection.objects.link(_sun)
    _sun.rotation_euler=((Vector((0.45,0.75,-0.40))).to_track_quat('-Z','Y')).to_euler()  # v33b sun dir upper-left-front -> wall
    print('V33 gobo+plant casters placed')
# camera macro, slight angle, DOF
cam_d=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cam_d); sc.collection.objects.link(cam); sc.camera=cam
cam_d.lens=55; cam_d.sensor_width=36; cam_d.clip_start=0.05; cam_d.shift_x=0.0; cam_d.shift_y=0.0
cam_d.dof.use_dof=True; cam_d.dof.focus_distance=0.72; cam_d.dof.aperture_fstop=6.3 if angle=='hero' else 8.0  # v44 slight DOF hero, wall/skirting fall off like real lens
try:
    cam_d.dof.aperture_blades=6; cam_d.dof.aperture_ratio=1.0
except Exception: pass
def cam_at(frame,loc,target=(DX-0.085,0,0.0)):
    sc.frame_set(frame); cam.location=loc
    cam.rotation_euler=((Vector(target)-Vector(loc)).to_track_quat('-Z','Y')).to_euler()
    cam.keyframe_insert('location',frame=frame); cam.keyframe_insert('rotation_euler',frame=frame)
import math as _m
_angs={f'a{d:03d}':(d,8,0.60) for d in range(0,360,30)}  # v39 orbit pulled back: full plate + cable exit in frame
_az,_el,_d=_angs.get(angle,(8,6,0.70) if angle=='hero' else (0,0,0.69))
if angle=='ortho':
    cam_d.type='ORTHO'; cam_d.ortho_scale=0.19; cam_d.dof.use_dof=False  # v30 hero wider for trim context
_loc=(DX+_d*_m.sin(_m.radians(_az))*_m.cos(_m.radians(_el)),-_d*_m.cos(_m.radians(_az))*_m.cos(_m.radians(_el)),_d*_m.sin(_m.radians(_el)))
_tgt=(DX-0.070,0,-0.032) if angle=='hero' else ((DX,0,0) if angle=='ortho' else (DX,0,-0.038))  # v39 orbit target down: plate top + boot/sheath exit both visible, no bottom crop
cam_at(0,_loc,_tgt); cam_at(239,_loc,_tgt)
cam_d.dof.focus_distance=_d-0.012 if angle=='hero' else _d  # v5 focus on dial/text plane  # v44 focus on dial front plane, plate/wall slightly soft

# animation frames 0..239 seamless loop: dial harmonic, digit hard-step (real thermostat, no ghost)
# v2 Gemini plan: 24deg/step, hold-rotate-hold, temp steps mid-turn 48/108/156/204
for fr,deg in [(0,0),(36,0),(60,-24),(96,-24),(120,-48),(144,-48),(168,-24),(192,-24),(216,0),(239,0)]:
    dial.rotation_euler=(0,math.radians(deg),0)
    dial.keyframe_insert('rotation_euler',frame=fr)
for fr,f1,f2 in [(0,0,0),(47,0,0),(48,1,0),(107,1,0),(108,1,1),(155,1,1),(156,1,0),(203,1,0),(204,0,0),(239,0,0)]:
    mix1.inputs['Fac'].default_value=f1; mix1.inputs['Fac'].keyframe_insert('default_value',frame=fr)
    mix2.inputs['Fac'].default_value=f2; mix2.inputs['Fac'].keyframe_insert('default_value',frame=fr)
for fc in dial.animation_data.action.fcurves:  # v7 explicit Bezier detent easing
    for kp in fc.keyframe_points: kp.interpolation='BEZIER'; kp.handle_left_type='AUTO_CLAMPED'; kp.handle_right_type='AUTO_CLAMPED'
for fc in ui_m.node_tree.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation='CONSTANT'

# v3 arc endpoint keyed from the dial's own evaluated rotation every frame (same easing,
# exact sync). Keys only where theta changes or at hold boundaries (no drift during holds).
_thetas=[]
for _f in range(240):
    sc.frame_set(_f); _thetas.append(math.degrees(dial.rotation_euler.y))
_key_frames=sorted(set([0,239]+[_f for _f in range(240)
    if (_f>0 and abs(_thetas[_f]-_thetas[_f-1])>1e-9) or (_f<239 and abs(_thetas[_f+1]-_thetas[_f])>1e-9)]))
for _f in _key_frames:
    _th=_thetas[_f]
    for _phi,_to,_ei in ARC_TICKS:
        _fill=max(0.0,min(1.0,(_th-_phi)/6.0+1.0))  # smooth sweep into next tick
        _g=math.exp(-((_phi-_th)/5.0)**2)           # endpoint emphasis
        _ei.default_value=0.16+2.35*(_fill**1.5)+1.7*_g
        _ei.keyframe_insert('default_value',frame=_f)
        _to.scale=(1.0+0.75*_g,1.0,1.0+0.60*_g)    # endpoint tick wider+longer
        _to.keyframe_insert('scale',frame=_f)
for _f in (0,48,72,108,132,156,180,204,239):
    print('ARC SYNC frame',_f,'dial_deg',round(_thetas[_f],3),'endpoint_deg',round(_thetas[_f],3))
print('ARC v3 keyed frames',len(_key_frames))
# render settings: Cycles, AgX, high samples, motion blur
sc.render.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_denoising=False  # v7 denoise in compositor, display masked out
try: sc.cycles.denoiser='OPENIMAGEDENOISE'
except Exception: sc.cycles.use_denoising=False
sc.cycles.max_bounces=4; sc.cycles.diffuse_bounces=2; sc.cycles.glossy_bounces=3
sc.cycles.transmission_bounces=2; sc.cycles.transparent_max_bounces=4
sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=0.0032  # v7 = v6 proven (0.0024 timed out GH chunk 120min, run 50079404457 cancelled)  # v6 cleaner small-text convergence  # preview only  # v47 denoise light, sublabel razor, denoise no smear; sc.cycles.adaptive_min_samples=16  # v44 4K subtext razor at 100%, denoise must not smear
try:
    sc.cycles.denoising_prefilter='ACCURATE'  # v47 denoise light; sc.cycles.denoising_quality='HIGH'
except Exception: pass
try:
    sc.cycles.pixel_filter_type='BLACKMAN_HARRIS'; sc.cycles.filter_width=1.0  # v46 sharper  # v44 sharper reconstruction, real-lens microcontrast
except Exception: pass
sc.cycles.sample_clamp_direct=10; sc.cycles.sample_clamp_indirect=5
sc.render.use_persistent_data=True
sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False
sc.render.resolution_x=res; sc.render.resolution_y=int(res*9/16); sc.render.resolution_percentage=100
sc.render.fps=24  # v48 motion preview 10s 24fps frames0-239; sc.frame_start=0; sc.frame_end=239
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=0.5
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=0.52  # v45 less washed beige
sc.render.image_settings.file_format='PNG'

# v47 emission bloom glare (compositor, subtle)
sc.use_nodes=True
_vl=bpy.context.view_layer
_vl.use_pass_object_index=True; _vl.use_pass_normal=True; _vl.use_pass_diffuse_color=True
_cnt=sc.node_tree; _rl=_cnt.nodes.get('Render Layers'); _comp=_cnt.nodes.get('Composite')
if _rl and _comp:
    _dn=_cnt.nodes.new('CompositorNodeDenoise')
    try: _dn.prefilter='ACCURATE'
    except Exception: pass
    _cnt.links.new(_rl.outputs['Image'],_dn.inputs['Image'])
    _cnt.links.new(_rl.outputs['Normal'],_dn.inputs['Normal'])
    _cnt.links.new(_rl.outputs['DiffCol'],_dn.inputs['Albedo'])
    _idm=_cnt.nodes.new('CompositorNodeIDMask'); _idm.index=1; _idm.use_antialiasing=True
    _cnt.links.new(_rl.outputs['IndexOB'],_idm.inputs['ID value'])
    _mix=_cnt.nodes.new('CompositorNodeMixRGB')  # v7 raw blend gated by luminance: bright text/ticks/dot keep raw pixels, dark navy fully denoised (full-raw + 55% tests rejected: navy speckle)
    _bw=_cnt.nodes.new('CompositorNodeRGBToBW')
    _cnt.links.new(_rl.outputs['Image'],_bw.inputs['Image'])
    _lr=_cnt.nodes.new('CompositorNodeValToRGB')
    _lr.color_ramp.elements[0].position=0.22; _lr.color_ramp.elements[0].color=(0,0,0,0)  # alpha carries the gate
    _lr.color_ramp.elements[1].position=0.55; _lr.color_ramp.elements[1].color=(1,1,1,1)
    _cnt.links.new(_bw.outputs['Val'],_lr.inputs['Fac'])
    _mf=_cnt.nodes.new('CompositorNodeMath'); _mf.operation='MULTIPLY'
    _cnt.links.new(_idm.outputs['Alpha'],_mf.inputs[0])
    _cnt.links.new(_lr.outputs['Alpha'],_mf.inputs[1])
    _mf2=_cnt.nodes.new('CompositorNodeMath'); _mf2.operation='MULTIPLY'; _mf2.inputs[1].default_value=0.85
    _cnt.links.new(_mf.outputs['Value'],_mf2.inputs[0])
    _cnt.links.new(_mf2.outputs['Value'],_mix.inputs['Fac'])
    _cnt.links.new(_dn.outputs['Image'],_mix.inputs[1])
    _cnt.links.new(_rl.outputs['Image'],_mix.inputs[2])
    _gl=_cnt.nodes.new('CompositorNodeGlare')
    try:
        _gl.glare_type='BLOOM'; _gl.threshold=0.92; _gl.mix=-0.90; _gl.size=6  # v6 less bloom halo over sub-label/dot
    except Exception as e: print('glare',e)
    for _l in list(_comp.inputs['Image'].links): _cnt.links.remove(_l)
    _cnt.links.new(_mix.outputs['Image'],_gl.inputs['Image']); _cnt.links.new(_gl.outputs['Image'],_comp.inputs['Image'])
    print('V7 compositor OIDN, bright display text raw-gated, navy denoised (object index 1)')
if mode=='still':
    sc.frame_set(start); sc.render.filepath=os.path.join(out,f'still_{angle}.png')
    bpy.ops.render.render(write_still=True)
else:
    sc.frame_start=start; sc.frame_end=end
    sc.render.filepath=os.path.join(out,'f_')
    bpy.ops.render.render(animation=True)
print('DONE',mode,start,end)
