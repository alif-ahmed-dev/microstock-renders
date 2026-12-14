import bpy, math, sys, os, time
from mathutils import Vector, Quaternion
# Gate4 motion previews: approved Gate3 looks, animated seamless 300f @30fps
# Usage: blender -b --python make_gate4.py -- <chip|chrome|silk> <outdir> <start> <end> <basedir>
argv = sys.argv[sys.argv.index('--')+1:]
scene_name, outdir, start, end, basedir = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]
N = 300

# --- Build approved scene by exec'ing its Gate3 script minus final still render ---
if scene_name == 'chip':
    src = os.path.join(basedir, 'make_gate3.py'); fake = ['chip', '/tmp/g4', '16', '1280']
elif scene_name == 'chrome':
    src = os.path.join(basedir, 'make_gate3b.py'); fake = ['chrome', '/tmp/g4', '16', '1280']
elif scene_name == 'silk':
    src = os.path.join(basedir, 'make_silk_gate3c.py'); fake = ['/tmp/g4', '16', '1280']
else:
    print('UNKNOWN', scene_name); sys.exit(1)
code = open(src).read()
for marker in ('\nt0=time.time()', '\nt0=time.time();'):
    if marker in code:
        code = code.split(marker)[0]; break
g = {'__name__': '__main__'}
old_argv = sys.argv
sys.argv = ['blender', '--'] + fake
exec(compile(code, src, 'exec'), g)
sys.argv = old_argv

sc = bpy.context.scene
sc.render.resolution_x = 1280; sc.render.resolution_y = 720; sc.render.resolution_percentage = 100
sc.cycles.samples = 16; sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.03
if os.environ.get('G4_DENOISE', '1') == '1':
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
        sc.cycles.use_denoising = True
    except Exception as e:
        print('denoise unavailable', e); sc.cycles.use_denoising = False
else:
    sc.cycles.use_denoising = False
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.5
sc.render.image_settings.file_format = 'PNG'
os.makedirs(outdir, exist_ok=True)

cam = sc.camera
cam_base_loc = Vector(cam.location)
look = Vector((0, 0.2, 0.25))
knot = g.get('knot')
knot_base_q = knot.rotation_euler.to_quaternion() if knot else None
cloth = g.get('cloth'); base = g.get('base'); smoothstep = g.get('smoothstep')

def apply_motion(p):
    if scene_name == 'chip':
        # arc +-4deg around subject + gentle push-in, both seamless (return at p=1)
        ang = math.radians(4.0) * math.sin(2*math.pi*p)
        push = 1.0 - 0.055*(0.5-0.5*math.cos(2*math.pi*p))
        rel = cam_base_loc - look
        ca, sa = math.cos(ang), math.sin(ang)
        rel2 = Vector((rel.x*ca - rel.y*sa, rel.x*sa + rel.y*ca, rel.z)) * push
        cam.location = look + rel2
        d = look - Vector(cam.location)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        if cam.data.dof.use_dof:
            cam.data.dof.focus_distance = d.length
    elif scene_name == 'chrome':
        # continuous 360deg twist around knot's own axis, seamless
        q = knot_base_q @ Quaternion((0, 0, 1), 2*math.pi*p)
        knot.rotation_mode = 'QUATERNION'
        knot.rotation_quaternion = q
    elif scene_name == 'silk':
        # diagonal ripple travelling, exactly 2 cycles over loop, seamless
        ph = 4*math.pi*p
        me = cloth.data
        for v, (x, z) in zip(me.vertices, base):
            calm = smoothstep(-2.2, 0.6, x)
            amp = 0.10 + 0.90*calm
            u = x*0.92 + z*0.55
            fold = (0.62*math.sin(u*1.35 + 0.7 - ph)
                    + 0.34*math.sin(u*2.6 - z*0.35 + 2.0 - 2*ph)
                    + 0.13*math.sin(u*5.2 + z*0.8 + 4.1 - 4*ph))
            swell = 0.22*math.sin(x*0.45 + z*0.30 + 1.0)
            v.co.y = fold*amp + swell
            v.co.z = z - 0.10*smoothstep(0, 6, x)*smoothstep(2, -3, z)
        me.update()

for f in range(start, end+1):
    p = (f-1)/N
    apply_motion(p)
    sc.frame_set(f)
    sc.render.filepath = os.path.join(outdir, f'f{f:04d}.png')
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'FRAME {f} {time.time()-t0:.1f}s', flush=True)
print('DONE', scene_name, start, end)
