import bpy, math, os, sys, random
from mathutils import Vector, Matrix
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
out=argv[0] if argv else 'out'; samples=int(argv[1]) if len(argv)>1 else 64
FSTART=int(argv[2]) if len(argv)>2 else 0; FEND=int(argv[3]) if len(argv)>3 else 239
RESPCT=int(argv[4]) if len(argv)>4 else 100
os.makedirs(out,exist_ok=True); random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene

def mat(name,color,rough=0.5,metal=0.0,emit=None,es=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1)
    b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    if emit:
        b.inputs['Emission Color'].default_value=(*emit,1)
        b.inputs['Emission Strength'].default_value=es
    return m

def grain(m,scale,bump,rough_var=0.0):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=5
    nz.inputs['Roughness'].default_value=0.75
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump
    bp.inputs['Distance'].default_value=0.0015
    nt.links.new(tc.outputs['Object'],nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'],bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    if rough_var:
        ramp=nt.nodes.new('ShaderNodeMapRange')
        base=b.inputs['Roughness'].default_value
        ramp.inputs['From Min'].default_value=0.25; ramp.inputs['From Max'].default_value=0.75
        ramp.inputs['To Min'].default_value=max(0.05,base-rough_var)
        ramp.inputs['To Max'].default_value=min(0.95,base+rough_var)
        nt.links.new(nz.outputs['Fac'],ramp.inputs['Value'])
        nt.links.new(ramp.outputs['Result'],b.inputs['Roughness'])
    return m

brass      = grain(mat('brass',(0.46,0.28,0.085),0.32,1.0),650,0.045,0.10)  # v5 dome highlight spread
brass_dark = grain(mat('brassDark',(0.30,0.18,0.05),0.34,1.0),650,0.04,0.08)
iron_dark  = grain(mat('iron',(0.075,0.068,0.06),0.34,0.95),500,0.05,0.08)
bracket_m  = grain(mat('bracketIron',(0.23,0.19,0.15),0.20,0.95),500,0.04,0.05)  # v5 lifts off wall shadow
bracket_m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=0.55
bracket_m.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value=0.08
wall_m     = grain(mat('wall',(0.018,0.115,0.105),0.95),520,0.28,0.03)  # v8 fine plaster grain +-0.03 rough
trim_m     = grain(mat('trim',(0.02,0.115,0.105),0.9),420,0.22,0.03)
floor_m    = grain(mat('floor',(0.13,0.08,0.04),0.5),160,0.3,0.12)
wax_m      = mat('wax',(0.74,0.60,0.42),0.62)  # v5 wax/flame separation
wax_m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=0.15  # v5 less white column
wax_m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value=(0.02,0.012,0.006)
brass_pol  = grain(mat('brassPolished',(0.54,0.34,0.11),0.12,1.0),650,0.02,0.05)  # v5 chain rim
flame_m    = mat('flame',(1,0.52,0.12),0.5,0,emit=(1.0,0.38,0.05),es=7)  # v5
flame_blue = mat('flameBlue',(0.20,0.42,1.0),0.5,0,emit=(0.12,0.32,1.0),es=12)  # v5 blue base visible
flame_core = mat('flameCore',(1,0.90,0.66),0.5,0,emit=(1.0,0.76,0.34),es=34)  # v5 core bright but narrow

# real glass: transmission, warm tint, slight roughness (frosted antique pane)
glass_m=bpy.data.materials.new('glass'); glass_m.use_nodes=True
gb=glass_m.node_tree.nodes['Principled BSDF']
gb.inputs['Base Color'].default_value=(1.0,0.72,0.42,1)  # v5 deeper amber pane
gb.inputs['Transmission Weight'].default_value=1.0
gb.inputs['Roughness'].default_value=0.030  # v5 flame legible through glass
gb.inputs['Coat Weight'].default_value=0.45  # v5 pane reflection presence
gb.inputs['Coat Roughness'].default_value=0.06
gb.inputs['IOR'].default_value=1.51
grain(glass_m,900,0.015,0.02)  # v8 vintage waviness, grazing Fresnel glint
gb.inputs['Emission Color'].default_value=(1.0,0.55,0.18,1)
gb.inputs['Emission Strength'].default_value=0.030  # v5

def box(name,loc,scale,material,rot=(0,0,0),bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=(0,0,0)); o=bpy.context.object
    o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(scale=True)
    o.location=loc; o.rotation_euler=rot
    if bevel>0:
        md=o.modifiers.new('bev','BEVEL'); md.width=bevel; md.segments=3
        wn=o.modifiers.new('wn','WEIGHTED_NORMAL')
    o.data.materials.append(material); return o

def bar(name,center,dirv,length,thick,depth,material,normal):
    """oriented thin bar: local X=dirv, Y=normal, Z=X x Y"""
    X=Vector(dirv).normalized(); Y=Vector(normal).normalized()
    Z=X.cross(Y).normalized(); Y=Z.cross(X).normalized()
    bpy.ops.mesh.primitive_cube_add(location=(0,0,0)); o=bpy.context.object; o.name=name
    o.dimensions=(length,depth,thick); bpy.ops.object.transform_apply(scale=True)
    m=Matrix((X,Y,Z)).transposed().to_4x4(); m.translation=Vector(center)
    o.matrix_world=m
    md=o.modifiers.new('bev','BEVEL'); md.width=min(0.0012,thick*0.25); md.segments=2
    o.data.materials.append(material); return o

def cyl(name,loc,radius,depth,material,verts=48,rot=(0,0,0),smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=radius,depth=depth,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name
    if smooth: bpy.ops.object.shade_smooth()
    o.data.materials.append(material); return o

def cone(name,loc,r1,r2,depth,material,verts=48):
    bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=r1,radius2=r2,depth=depth,location=loc)
    o=bpy.context.object; o.name=name; bpy.ops.object.shade_smooth()
    o.data.materials.append(material); return o

def torus(name,loc,maj,minr,material,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=maj,minor_radius=minr,major_segments=72,minor_segments=18,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; bpy.ops.object.shade_smooth()
    o.data.materials.append(material); return o

def sphere(name,loc,r,material,scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=r,location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; bpy.ops.object.shade_smooth()
    o.data.materials.append(material); return o

def tube(name,p1,p2,r,material):
    p1,p2=Vector(p1),Vector(p2); d=p2-p1
    o=cyl(name,(p1+p2)/2,r,d.length,material)
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
    return o

# ---------- room ----------
box('wall',(0,0.55,0.70),(3.6,0.1,2.4),wall_m)          # front face y=0.50
box('floor',(0,-0.45,-0.42),(3.6,2.1,0.05),floor_m)
# ONE wall panel, left copy area only. Lantern hangs on plain wall (v5 user fault:
# lantern/bracket must not sit over a wall frame). Proper joined frame: rails meet
# under solid corner blocks, inner bead continuous -> no black corner gaps/notches.
def wall_panel(cx,cz,cw,ch):
    rw=0.034; y=0.491; dep=0.018
    for dz in (-ch/2+rw/2,ch/2-rw/2):   # horizontal rails, full width
        box('mouldH',(cx,y,cz+dz),(cw,dep,rw),trim_m,bevel=0.0025)
    for dx in (-cw/2+rw/2,cw/2-rw/2):   # vertical rails between horizontals
        box('mouldV',(cx+dx,y,cz),(rw,dep,ch-2*rw),trim_m,bevel=0.0025)
    for dx in (-cw/2+rw/2,cw/2-rw/2):   # solid corner blocks cover every joint
        for dz in (-ch/2+rw/2,ch/2-rw/2):
            box('mouldCorner',(cx+dx,y-0.001,cz+dz),(rw+0.012,dep+0.002,rw+0.012),trim_m,bevel=0.003)
            cyl('cornerRosette',(cx+dx,y-0.012,cz+dz),0.0085,0.004,trim_m,rot=(math.radians(90),0,0))
    bw=0.010; iy=0.488                   # inner bead, continuous, joints overlapped
    iw,ih=cw-2*rw-0.016,ch-2*rw-0.016
    for dz in (-ih/2,ih/2):
        box('beadH',(cx,iy,cz+dz),(iw+bw,0.012,bw),trim_m,bevel=0.002)
    for dx in (-iw/2,iw/2):
        box('beadV',(cx+dx,iy,cz),(bw,0.012,ih+bw),trim_m,bevel=0.002)
wall_panel(-0.64,0.67,1.02,1.02)  # v8 bottom moulding margin (Gemini v7)
box('skirting',(0,0.485,-0.30),(3.6,0.03,0.16),trim_m,bevel=0.008)

# ---------- lantern ----------
LX,LY,LZ=0.282,0.16,0.585
R=0.145; AP=R*math.cos(math.radians(30)); BH=0.36   # hex radius, apothem, body height
Z0,Z1=LZ-BH/2,LZ+BH/2                                # 0.42 .. 0.78

CAGE_ROT=5.5  # v8 deg: flame centred in lattice cell, not behind struts
for fi in range(6):
    na=math.radians(30+CAGE_ROT+60*fi)                        # face normal; fi=4 -> 270 = front
    n=Vector((math.cos(na),math.sin(na),0)); t=Vector((-math.sin(na),math.cos(na),0))
    fc=Vector((LX,LY,0))+n*AP
    # glass pane just inside lattice; does not block light (transparent in reality)
    g=bar('glassPane',(fc.x-n.x*0.005,fc.y-n.y*0.005,LZ),t,R-0.012,BH-0.01,0.002,glass_m,n)
    g.visible_shadow=False
    # lattice: border rails
    for dz in (-BH/2+0.008,BH/2-0.008):
        bar('latRail',(fc.x,fc.y,LZ+dz),t,R-0.004,0.016,0.006,brass_dark,n)
    for du in (-R/2+0.008,R/2-0.008):
        c=fc+t*du; bar('latSide',(c.x,c.y,LZ),Vector((0,0,1)),BH,0.016,0.006,brass_dark,n)
    # vertical + horizontal lattice bars (real geometry -> real projected pattern)
    for du in (-0.048,-0.024,0.0,0.024,0.048):
        c=fc+t*du; bar('latV',(c.x,c.y,LZ),Vector((0,0,1)),BH-0.016,0.0045,0.005,brass,n)
    for dz in (-0.12,-0.06,0.0,0.06,0.12):
        bar('latH',(fc.x,fc.y,LZ+dz),t,R-0.016,0.0045,0.005,brass,n)
    # diamond diagonals in the two middle rows
    for row_z in (-0.03,0.03):
        for cu in (-0.036,-0.012,0.012,0.036):
            for sgn in (1,-1):
                d=(t*0.024+Vector((0,0,sgn*0.06))).normalized()
                c=fc+t*cu
                bar('latD',(c.x,c.y,LZ+row_z),d,0.064,0.0035,0.0045,brass,n)
    # pierced bands top/bottom: rails + stiles with real slots between
    for bz in (Z1+0.026,Z0-0.026):
        for dz in (-0.020,0.020):
            bar('bandRail',(fc.x+n.x*0.004,fc.y+n.y*0.004,bz+dz),t,R+0.006,0.010,0.008,brass,n)
        for i in range(7):
            du=-R/2+0.012+i*(R-0.024)/6
            c=fc+t*du+n*0.004
            bar('bandStile',(c.x,c.y,bz),Vector((0,0,1)),0.034,0.007,0.008,brass_dark,n)

# corner ribs + balls
for i in range(6):
    a=math.radians(CAGE_ROT+60*i); x,y=LX+R*math.cos(a),LY+R*math.sin(a)
    cyl('rib',(x,y,LZ),0.009,BH+0.10,brass)
    sphere('ribBallT',(x,y,Z1+0.055),0.0125,brass)
    sphere('ribBallB',(x,y,Z0-0.055),0.011,brass)
# top/bottom hex plates (thin, bevelled) closing body
for z in (Z1+0.052,Z0-0.052):
    p=cyl('plate',(LX,LY,z),R+0.008,0.012,brass_dark,verts=6,smooth=False)
    p.rotation_euler=(0,0,math.radians(30+CAGE_ROT))
    md=p.modifiers.new('bev','BEVEL'); md.width=0.004; md.segments=3
# dome: smooth hemisphere + skirt + rings
cone('skirt',(LX,LY,Z1+0.085),R+0.012,0.105,0.055,brass)
sphere('dome',(LX,LY,Z1+0.105),0.105,brass,scale=(1,1,0.78))
torus('domeRing',(LX,LY,Z1+0.058),R+0.010,0.006,brass_dark)
# rivets SEATED on the skirt cone surface (v5 user fault: screws floating).
# Skirt cone: r1=R+0.012 at z=Z1+0.0575, r2=0.105 at z=Z1+0.1125.
# Rivet centre = surface radius at its z minus 40% of rivet radius -> half-embedded.
for i in range(18):
    a=math.radians(20*i); rz=Z1+0.072
    surf=(R+0.012)+(0.105-(R+0.012))*((rz-(Z1+0.0575))/0.055)
    rr=surf-0.0018
    sphere('rivet',(LX+rr*math.cos(a),LY+rr*math.sin(a),rz),0.0045,brass_dark)
cyl('stem',(LX,LY,Z1+0.205),0.007,0.045,brass)
sphere('stemBall',(LX,LY,Z1+0.185),0.013,brass)
torus('hangRing',(LX,LY,Z1+0.245),0.020,0.0045,brass,rot=(0,math.radians(90),0))
# dome detail: six raised ribs following dome profile + engraved rings
for i in range(6):
    a=math.radians(30+CAGE_ROT+60*i); pts=[]
    for t in (0.08,0.35,0.62,0.88):
        rr=0.105*math.cos(t*1.25)+0.003; zz=Z1+0.105+0.082*math.sin(t*1.25)
        pts.append((LX+rr*math.cos(a),LY+rr*math.sin(a),zz))
    for j in range(3): tube('domeRib',pts[j],pts[j+1],0.0032,brass_dark)
torus('domeGroove',(LX,LY,Z1+0.132),0.096,0.0022,brass_dark)
# bottom finial
cone('finial',(LX,LY,Z0-0.095),0.014,0.085,0.075,brass)
sphere('drop',(LX,LY,Z0-0.155),0.015,brass,scale=(1,1,1.4))
torus('botRing',(LX,LY,Z0-0.058),R+0.010,0.006,brass_dark)

# ---------- candle inside ----------
cyl('dish',(LX,LY,Z0+0.018),0.052,0.008,brass_dark)
torus('dishRim',(LX,LY,Z0+0.022),0.050,0.004,brass)
cyl('candle',(LX,LY,Z0+0.085),0.026,0.125,wax_m)
torus('meltRim',(LX,LY,Z0+0.148),0.023,0.005,wax_m)
for i,(dx,dy,ln) in enumerate([(0.024,0.006,0.05),(-0.020,0.016,0.035),(0.008,-0.025,0.065)]):
    sphere('drip',(LX+dx,LY+dy,Z0+0.148-ln/2),0.0055,wax_m,scale=(1,1,ln/0.011))
tube('wick',(LX,LY,Z0+0.148),(LX+0.003,LY,Z0+0.165),0.0016,iron_dark)
FLAME_Z=Z0+0.185
f1=sphere('flame',(LX,LY,FLAME_Z+0.004),0.0125,flame_m,scale=(0.78,0.78,1.85))  # v5 fuller teardrop; f1.visible_shadow=False  # v3 fuller flame
f2=sphere('flameCore',(LX,LY,FLAME_Z-0.001),0.0058,flame_core,scale=(0.50,0.50,1.90)); f2.visible_shadow=False  # v5 teardrop core
f3=sphere('flameBlue',(LX,LY,FLAME_Z-0.014),0.0050,flame_blue,scale=(0.90,0.90,1.20)); f3.visible_shadow=False  # v5

# ---------- wall bracket (grounded: backplate on wall -> arm -> chain -> ring) ----------
ARM_Z=Z1+0.335
box('backplate',(LX,0.482,ARM_Z-0.045),(0.075,0.036,0.24),bracket_m,bevel=0.012)
box('backplatePanel',(LX,0.460,ARM_Z-0.045),(0.052,0.010,0.205),brass_dark,bevel=0.008)
box('backplateInset',(LX,0.454,ARM_Z-0.045),(0.036,0.006,0.175),bracket_m,bevel=0.006)
cyl('rosette',(LX,0.462,ARM_Z-0.045),0.023,0.012,brass_dark,rot=(math.radians(90),0,0))
for dz in (-0.085,0.085):
    # washer flush on inset front face (y=0.451), domed head seated on washer
    cyl('screwWasher',(LX,0.450,ARM_Z-0.045+dz),0.0105,0.003,brass_dark,rot=(math.radians(90),0,0))
    hd=sphere('screwHead',(LX,0.448,ARM_Z-0.045+dz),0.0075,brass,scale=(1,0.55,1))
    box('screwSlot',(LX,0.4435,ARM_Z-0.045+dz),(0.010,0.002,0.0022),iron_dark,rot=(0,0,math.radians(28 if dz>0 else -18)))
tube('arm',(LX,0.475,ARM_Z),(LX,LY+0.01,ARM_Z),0.010,bracket_m)
tube('brace',(LX,0.470,ARM_Z-0.145),(LX,0.30,ARM_Z-0.004),0.006,bracket_m)
sphere('armBall',(LX,LY+0.01,ARM_Z),0.014,brass_dark)
for yy in (0.43,0.30,0.20): torus('armCollar',(LX,yy,ARM_Z),0.013,0.0035,brass,rot=(math.radians(90),0,0))
tube('hook',(LX,LY+0.01,ARM_Z),(LX,LY,ARM_Z-0.035),0.005,bracket_m)
# chain links hook -> hang ring
top_z,bottom_z=ARM_Z-0.035,Z1+0.262
for i in range(3):
    z=top_z-(i+0.5)*(top_z-bottom_z)/3
    torus('chain',(LX,LY,z),0.013,0.0042,brass_pol,rot=(0,math.radians(90) if i%2 else 0,0))  # v5 thicker links

# ---------- lights ----------
def light(name,typ,loc,energy,color,size=None,rot=(0,0,0)):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    if size: ld.shape='RECTANGLE'; ld.size=size[0]; ld.size_y=size[1]
    o=bpy.data.objects.new(name,ld); sc.collection.objects.link(o)
    o.location=loc; o.rotation_euler=rot; return o
# THE pattern source: point light at the flame; lattice/bands cast it on the wall
pl=light('flameLight','POINT',(LX,LY,FLAME_Z+0.002),10.5,(1.0,0.52,0.16))
pl.data.shadow_soft_size=0.008  # v5 lattice shadow definition  # v3 crisper lattice projection
light('key','AREA',(-0.85,-0.95,1.45),3.0,(0.92,0.96,1.0),size=(0.9,0.7),
      rot=(math.radians(60),0,math.radians(-30)))
light('rim','AREA',(1.05,-0.30,1.35),12.5,(1.0,0.78,0.50),size=(0.45,0.9),  # v5 dome not blown
      rot=(math.radians(72),0,math.radians(40)))
light('fill','AREA',(-0.64,-1.10,0.75),6.0,(0.75,0.88,0.90),size=(1.0,0.8),  # v5 aimed at copy panel
      rot=(math.radians(90),0,0))
light('wallBounce','AREA',(0.90,-0.95,0.02),1.4,(1.0,0.72,0.45),size=(0.9,0.6),rot=(math.radians(72),0,math.radians(28)))  # v8 lower-right wall grain in shadow
light('bracketRim','AREA',(LX+0.58,-0.36,ARM_Z+0.38),40.0,(1.0,0.84,0.60),size=(0.16,0.42),rot=(math.radians(62),0,math.radians(38)))  # v3 narrow glossy rim, bracket+chain
world=bpy.data.worlds.new('w'); sc.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(0.015,0.05,0.05,1)
world.node_tree.nodes['Background'].inputs[1].default_value=0.12

# ---------- camera ----------
cam=bpy.data.cameras.new('cam'); cam.lens=48
cam.dof.use_dof=True; cam.dof.focus_distance=2.45; cam.dof.aperture_fstop=6.3
co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co); sc.camera=co
co.location=(-0.07,-2.62,0.81)
target=Vector((0.0,0.22,0.65))
co.rotation_euler=(target-Vector(co.location)).to_track_quat('-Z','Y').to_euler()


# ---------- motion: gentle sway about hook + flame flicker, seamless 240f loop ----------
pivot=bpy.data.objects.new('swayPivot',None); sc.collection.objects.link(pivot)
pivot.location=(LX,LY,ARM_Z-0.035)
bpy.context.view_layer.update()
MOVING=('glassPane','lat','band','rib','plate','skirt','dome','rivet','stem','hangRing',
 'finial','drop','botRing','dish','candle','meltRim','drip','wick','flame','chain')
for o in list(bpy.data.objects):
    if o.name.startswith(MOVING) or o is pl:
        o.parent=pivot
        o.matrix_parent_inverse=pivot.matrix_world.inverted()
flames=[(f1,tuple(f1.scale)),(f2,tuple(f2.scale)),(f3,tuple(f3.scale))]
emit_nodes=[(flame_m,7.0),(flame_core,34.0),(flame_blue,12.0)]  # v5
sc.frame_start,sc.frame_end=0,239
sc.render.fps=24
glass_emit=gb.inputs['Emission Strength']
for f in range(240):
    ph=2*math.pi*f/240.0
    # sway v3: +-1.55deg / +-0.86deg elliptical + faint 2nd harmonic, periodic -> seamless
    pivot.rotation_euler=(0.033*math.sin(2*ph)+0.0025*math.sin(4*ph+1.1),  # v5 1.89deg readable sway
                          0.018*math.sin(2*ph+math.pi/2),0)
    pivot.keyframe_insert('rotation_euler',frame=f)
    # flame flicker v3: layered low-frequency breathing + mid + fine, integer cycles only
    n=(0.50*math.sin(2*ph+0.7)+0.32*math.sin(5*ph+1.9)
       +0.12*math.sin(11*ph+4.1)+0.06*math.sin(19*ph+0.3))  # v4 low-freq dominant breathing
    pl.data.energy=10.5*(1+0.52*n)  # v4 readable wall breathing (0.53x-1.50x)
    pl.data.keyframe_insert('energy',frame=f)
    # warm colour shift: deep orange at low flame -> brighter amber at high
    t=0.5+0.5*n
    pl.data.color=(1.0,0.36+0.30*t,0.06+0.24*t)  # v4 wider warmth shift
    pl.data.keyframe_insert('color',frame=f)
    # flame body: stretch/squeeze + lean lagging the sway (tip trails motion)
    lean=0.13*math.sin(2*ph-0.9)+0.06*math.sin(5*ph+1.2)  # v4
    for o,base in flames:
        o.scale=(base[0]*(1-0.13*n),base[1]*(1-0.13*n),base[2]*(1+0.30*n))  # v4 flame stretch readable
        o.keyframe_insert('scale',frame=f)
        o.rotation_euler=(0.35*lean,lean,0)
        o.keyframe_insert('rotation_euler',frame=f)
    for m,base in emit_nodes:
        m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=base*(1+0.50*n)  # v4 emission swing
        m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value',frame=f)
    glass_emit.default_value=0.030*(1+0.90*n)  # v5  # v4 pane glow breathes harder  # pane glow breathes with flame
    glass_emit.keyframe_insert('default_value',frame=f)
print('ANIM keyed 240 frames, sway+flicker periodic')

sc.render.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE'; sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=0.005  # v3 lattice/shadow detail
sc.cycles.max_bounces=10; sc.cycles.transmission_bounces=6; sc.cycles.transparent_max_bounces=8
sc.render.resolution_x=1920; sc.render.resolution_y=1080; sc.render.resolution_percentage=RESPCT  # v4 1080p: lattice/banding fault
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=0.35  # v3 crisper struts
try: sc.cycles.denoising_prefilter='ACCURATE'
except Exception: pass
sc.frame_start,sc.frame_end=FSTART,FEND
sc.render.filepath=os.path.join(out,'frame_')
sc.render.image_settings.file_format='PNG'
bpy.ops.render.render(animation=True)
print('DONE',sc.render.filepath)
