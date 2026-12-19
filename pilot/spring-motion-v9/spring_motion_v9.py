import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector

random.seed(7); np.random.seed(7)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT", os.path.join(HERE, "render_master.png"))
RESX = int(os.environ.get("RESX", "1600")); SAMPLES = int(os.environ.get("SAMPLES", "160"))

bpy.ops.wm.read_factory_settings(use_empty=True)
# ---------- procedural textures (PIL inside blender python? use bpy images + numpy) ----------
def save_img(name, arr):
    """arr: HxWx3 or HxWx4 float 0..1 (row0=top)"""
    h, w = arr.shape[:2]
    if arr.shape[2] == 3:
        arr = np.dstack([arr, np.ones((h, w), np.float32)])
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels = np.flipud(arr).astype(np.float32).ravel().tolist()
    img.pack()
    return img

def blur(a, r):
    if r <= 0: return a
    k = np.ones(2*r+1, np.float32)/(2*r+1)
    a = np.apply_along_axis(lambda m: np.convolve(np.pad(m, r, mode='edge'), k, mode='valid'), 1, a)
    a = np.apply_along_axis(lambda m: np.convolve(np.pad(m, r, mode='edge'), k, mode='valid'), 0, a)
    return a

# --- bench steel plate: brushed, scratched, stained ---
BW, BH = 2048, 1024
base = np.zeros((BH, BW, 3), np.float32)
tone = 0.355 + 0.022*np.random.randn(BH, 1).astype(np.float32)          # horizontal brushing bands
tone = blur(tone, 2)
fine = 0.020*np.random.randn(BH, BW).astype(np.float32)
fine = blur(fine, 1)
# large tonal patches
patch = blur(np.random.randn(32, 64).astype(np.float32), 3)
patch = np.kron(patch, np.ones((BH//32, BW//64), np.float32))[:BH, :BW]
patch = blur(patch, 24)
lum = tone + fine + 0.045*patch
# scratches: many thin bright/dark lines, mostly horizontal-ish
scratch = np.zeros((BH, BW), np.float32)
for _ in range(420):
    x, y = random.randrange(BW), random.randrange(BH)
    ln = random.randint(15, 220); ang = random.gauss(0, 0.06) + (random.choice([0,0,0,0,0.5,-0.4]))
    v = random.uniform(0.03, 0.16) * random.choice([1, 1, -0.8])
    for s in range(ln):
        xx, yy = int(x + s*math.cos(ang)), int(y + s*math.sin(ang))
        if 0 <= xx < BW and 0 <= yy < BH:
            scratch[yy, xx] += v * (1 - s/ln*0.5)
# dark stains / oil smears
stain = np.zeros((BH, BW), np.float32)
yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
for _ in range(26):
    cx, cy = random.uniform(0, BW), random.uniform(0, BH)
    rx, ry = random.uniform(60, 380), random.uniform(25, 130)
    d = ((xx-cx)/rx)**2 + ((yy-cy)/ry)**2
    stain += random.uniform(0.04, 0.16) * np.exp(-d*2.2)
lum = np.clip(lum + scratch - stain, 0.05, 0.85)
_rs,_ns = random.getstate(), np.random.get_state(); random.seed(1010); np.random.seed(1010)
# v10: anisotropic wear arcs (polished, directional) on the slate
arc = np.zeros((BH, BW), np.float32)
for _ in range(58):
    cx, cy = random.uniform(1260, 1810), random.uniform(240, 530)
    rad = random.uniform(45, 320); a0 = random.uniform(0, 6.28)
    span = random.uniform(0.25, 1.25) * random.choice([1, -1])
    val = random.uniform(0.008, 0.030)
    steps = max(12, int(abs(span)*rad))
    for k in range(steps):
        t = k/steps; ang = a0 + span*t
        fade = math.sin(math.pi*t)**0.7
        for dr in (0, 1):
            xx2 = int(cx + (rad+dr)*math.cos(ang)); yy2 = int(cy + (rad+dr)*math.sin(ang)*0.92)
            if 0 <= xx2 < BW and 0 <= yy2 < BH:
                arc[yy2, xx2] += val*fade*(1.0 if dr == 0 else 0.45)
# v10: faint slate seams with chipped edges (foreground seam + two cross seams,
# broken/faded so the bench pattern and composition do not change)
seam = np.zeros((BH, BW), np.float32); chip_b = np.zeros((BH, BW), np.float32)
def seam_line(horizontal, fixed, lo, hi):
    for pos in range(lo, hi):
        if random.random() < 0.06:
            continue  # worn-away gaps in the seam
        jit = int(round(1.2*math.sin(pos*0.011 + fixed) + random.gauss(0, 0.5)))
        fade = 0.55 + 0.45*math.sin(pos*0.004 + fixed*0.01)
        for wdt, vv in ((-1, 0.35), (0, 1.0), (1, 0.5)):
            r, c = (fixed+jit+wdt, pos) if horizontal else (pos, fixed+jit+wdt)
            if 0 <= r < BH and 0 <= c < BW:
                seam[r, c] = max(seam[r, c], vv*fade)
    for _ in range((hi-lo)//15):  # edge chips: pale fresh slate + dark notch
        pos = random.randrange(lo, hi); side = random.choice([-1, 1])
        off = side*random.randint(2, 3); sz = random.randint(1, 4)
        for dy in range(-sz//2, sz//2+1):
            for dx in range(-sz, sz+1):
                if (dx/sz)**2 + (dy/max(1, sz//2))**2 > 1:
                    continue
                r, c = (fixed+off+dy, pos+dx) if horizontal else (pos+dx, fixed+off+dy)
                if 0 <= r < BH and 0 <= c < BW:
                    chip_b[r, c] = max(chip_b[r, c], random.uniform(0.35, 0.8))
seam_line(True, 295, 1240, 1830)    # foreground left-right seam (world y~-0.18)
seam_line(False, 1601, 250, 520)    # cross seam left (world x~-0.28)
seam_line(False, 1438, 250, 400)    # cross seam right foreground (world x~0.42)
lum = np.clip(lum + arc + chip_b*0.042 - seam*0.065, 0.05, 0.85)
# v11 slate high-frequency micro-grain (RNG-isolated seed 1110):
# 2px-clustered grain reads at render scale, 1px grain + sparse
# bright/dark mineral specks on top; mean tone unchanged
_rs2, _ns2 = random.getstate(), np.random.get_state()
random.seed(1110); np.random.seed(1110)
_g2 = np.kron(np.random.randn(BH//2, BW//2).astype(np.float32), np.ones((2, 2), np.float32))[:BH, :BW]
_g1 = np.random.randn(BH, BW).astype(np.float32)
slate_grain = 0.72*_g2 + 0.28*_g1
_spk = np.random.rand(BH, BW)
slate_speck = ((_spk > 0.9972).astype(np.float32) - (_spk < 0.0028).astype(np.float32))
slate_speck = blur(slate_speck, 1)
lum = np.clip(lum + slate_grain*0.0085 + slate_speck*0.030, 0.05, 0.85)
random.setstate(_rs2); np.random.set_state(_ns2)
random.setstate(_rs); np.random.set_state(_ns)
warm = np.array([0.97, 1.0, 1.05], np.float32)
bench_col = np.clip(lum[..., None] * warm, 0, 1)
# roughness: stained areas smoother (oil), scratches rougher/brighter metal
bench_rgh = np.clip(0.52 - stain*1.4 + np.abs(scratch)*0.5 + 0.10*patch + 0.05*np.random.randn(BH, BW).astype(np.float32) - arc*0.9 + chip_b*0.22 + seam*0.12 + slate_grain*0.042 + np.abs(slate_speck)*0.06, 0.12, 0.9)  # v10 arcs/chips; v11 micro-grain relief via roughness-bump
bench_rgh_img = save_img("bench_rgh", np.repeat(bench_rgh[..., None], 3, 2))
bench_col_img = save_img("bench_col", bench_col)

# --- spring wire texture v9: u along length (repeat ~0.42m), v around.
# Coarse 5-30mm worn fields with hard contrast so the highlight band
# breaks into polished rub / matte oxide / oil / dust, not a smooth streak.
SW, SH = 2048, 512
_rng9 = np.random.default_rng(9009)
def _blotch9(cells_y, cells_x, blur_r):
    # iter19: smoothstep-bilinear upsample instead of kron blocks -
    # rectangular cells read as straight vertical patch edges on bends.
    # Same RNG shape/layout; 0.68 scale matches old field std.
    a = blur(_rng9.standard_normal((cells_y, cells_x)).astype(np.float32), 1)
    _ys9 = np.linspace(0, cells_y - 1, SH); _xs9 = np.linspace(0, cells_x - 1, SW)
    _y09 = np.floor(_ys9).astype(int); _x09 = np.floor(_xs9).astype(int)
    _y19 = np.minimum(_y09 + 1, cells_y - 1); _x19 = np.minimum(_x09 + 1, cells_x - 1)
    _fy9 = _ys9 - _y09; _fx9 = _xs9 - _x09
    _fy9 = (_fy9 * _fy9 * (3 - 2 * _fy9)).astype(np.float32)
    _fx9 = (_fx9 * _fx9 * (3 - 2 * _fx9)).astype(np.float32)
    _top9 = a[_y09][:, _x09] * (1 - _fx9) + a[_y09][:, _x19] * _fx9
    _bot9 = a[_y19][:, _x09] * (1 - _fx9) + a[_y19][:, _x19] * _fx9
    a = (_top9 * (1 - _fy9[:, None]) + _bot9 * _fy9[:, None]).astype(np.float32)
    return blur(a, max(2, blur_r)) * 0.62  # iter20: no dapple spots
_wear9 = _blotch9(14, 64, 10)                       # broad wear tone
_rub9 = np.clip((_blotch9(34, 140, 3) - 0.16) * 1.7, 0, 1)   # iter20 softer rub
_oil9 = np.clip((_blotch9(20, 84, 8) - 0.26) * 1.9, 0, 1)    # glossy oil film
_matte9 = np.clip((_blotch9(30, 120, 4) + 0.05) * 1.6, 0, 1)  # matte oxide/dust
_ox9 = np.clip((_blotch9(30, 105, 5) - 0.40) * 1.6, 0, 1)     # iter20
_scr_pol = np.zeros((SH, SW), np.float32)   # bright polished longitudinal scratches
_scr_gouge = np.zeros((SH, SW), np.float32) # dark rough gouges
for _ in range(460):
    # iter4: short, dashed, slightly wandering marks (was 30-760px straight
    # 1px lines = the longitudinal streaking seen in tight crops)
    _y = int(_rng9.integers(2, SH - 3)); _x = int(_rng9.integers(0, SW - 220))
    _ln = int(_rng9.integers(14, 190)); _v = float(_rng9.uniform(0.12, 0.48))
    _tgt = _scr_pol if _rng9.random() < 0.55 else _scr_gouge
    _drift = float(_rng9.uniform(-2.2, 2.2))
    _pos = 0
    while _pos < _ln:
        _seg = int(_rng9.integers(6, 34)); _gap = int(_rng9.integers(3, 22))
        _yy = int(np.clip(_y + _drift * (_pos + _seg / 2) / _ln, 0, SH - 2))
        _fade = 0.55 + 0.45 * math.sin(math.pi * min(1.0, (_pos + _seg / 2) / _ln))
        _tgt[_yy:_yy + 2, _x + _pos:_x + _pos + _seg] += _v * _fade * np.array([[1.0], [0.55]], np.float32)
        _pos += _seg + _gap
_circ9 = np.zeros((SH, SW), np.float32)     # circumferential scuffs (handling/tool marks)
for _ in range(980):  # iter19: feathered width + sin length fade
    _x = int(_rng9.integers(0, SW - 5)); _y = int(_rng9.integers(0, SH - 160))
    _ln = int(_rng9.integers(14, 150))
    _fade9 = np.clip(np.sin(np.pi * np.linspace(0, 1, _ln, dtype=np.float32)), 0, 1) ** 0.7
    _circ9[_y:_y + _ln, _x:_x + 4] += (float(_rng9.uniform(0.05, 0.22))
        * _fade9[:, None] * np.array([0.35, 1.0, 0.8, 0.3], np.float32)[None, :])
_circ9 = blur(_circ9, 3) * 0.42  # iter24: circ scuffs no longer segment bends
_contact9 = np.zeros((SH, SW), np.float32)  # coil-contact rub bands top/bottom of wire
_rows9 = np.linspace(0, 1, SH, dtype=np.float32)[:, None]
_band9 = np.exp(-((_rows9 - 0.25) / 0.10) ** 2) + np.exp(-((_rows9 - 0.75) / 0.10) ** 2)
for _ in range(34):  # iter18: sin-feathered x edges, no hard slice step
    _x = int(_rng9.integers(0, SW - 60)); _w = int(_rng9.integers(8, 52))
    _xf9 = np.clip(np.sin(np.pi * np.linspace(0, 1, _w, dtype=np.float32)), 0, 1) ** 0.8
    _contact9[:, _x:_x + _w] += _band9 * float(_rng9.uniform(0.30, 0.85)) * _xf9[None, :]
_pit9 = np.zeros((SH, SW), np.float32)      # clustered pitting
for _ in range(110):
    _cx9, _cy9 = int(_rng9.integers(0, SW)), int(_rng9.integers(0, SH))
    for _ in range(int(_rng9.integers(6, 42))):
        _px9 = int(np.clip(_cx9 + _rng9.normal(0, 26), 0, SW - 1))
        _py9 = int(np.clip(_cy9 + _rng9.normal(0, 14), 0, SH - 1))
        _pit9[_py9, _px9] += float(_rng9.uniform(0.5, 1.0))
_pit9 = np.clip(blur(_pit9, 1), 0, 1)
_grain9 = blur(_rng9.standard_normal((SH, SW)).astype(np.float32), 1)
# iter15: transverse matte break bands across the wire - front highlight
# stretches were smooth because every worn field runs long along u;
# short cross-bands (0.8-3.6mm along length, partial around v) break it
_rng15 = np.random.default_rng(1515)
_break15 = np.zeros((SH, SW), np.float32)
for _ in range(340):  # iter22: along-wire blobs, not transverse slices
    _x15 = int(_rng15.integers(30, SW - 140)); _w15 = int(_rng15.integers(28, 105))  # iter22 long along u
    _y15 = int(_rng15.integers(0, SH - 40)); _h15 = min(int(_rng15.integers(28, 95)), SH - _y15)  # iter22 short around v
    _a15 = float(_rng15.uniform(0.18, 0.42))  # iter24 softer still, no patch edge
    _shear15 = float(_rng15.uniform(-0.55, 0.55))  # iter22 diagonal, never a ring
    _prof15 = np.clip(np.sin(np.pi * np.linspace(0, 1, _h15, dtype=np.float32)), 0, 1) ** 1.2  # iter22
    _xprof15 = np.clip(np.sin(np.pi * np.linspace(0, 1, _w15, dtype=np.float32)), 0, 1) ** 1.4  # iter22 no band edge
    _rn15 = np.convolve(np.pad(_rng15.standard_normal(_h15).astype(np.float32), 6, mode='edge'),
                        np.ones(13, np.float32) / 13, mode='valid')
    _rn15 = np.clip(0.78 + 0.45 * _rn15, 0.35, 1.15).astype(np.float32)
    for _j15 in range(_h15):
        _xo15 = int(_x15 + _shear15 * (_j15 - _h15 / 2))
        _break15[_y15 + _j15, _xo15:_xo15 + _w15] = np.maximum(
            _break15[_y15 + _j15, _xo15:_xo15 + _w15],
            _a15 * _prof15[_j15] * _rn15[_j15] * _xprof15)
for _ in range(220):  # iter21: more matte speck clusters
    _cx15, _cy15 = int(_rng15.integers(0, SW)), int(_rng15.integers(0, SH))
    for _ in range(int(_rng15.integers(10, 44))):
        _px15 = int(np.clip(_cx15 + _rng15.normal(0, 26), 0, SW - 1))
        _py15 = int(np.clip(_cy15 + _rng15.normal(0, 13), 0, SH - 1))
        _break15[_py15, _px15] = max(_break15[_py15, _px15], float(_rng15.uniform(0.3, 0.75)))
_break15 = np.clip(blur(_break15, 7), 0, 1)  # iter24: blob field, softer edge
# iter23: diagonal matte interruptions, short along u so the front
# highlight cannot run smooth for a long stretch; strong shear +
# feather + blur so no edge reads as transverse banding (iter21 fault)
_rng23 = np.random.default_rng(2323)
_break23 = np.zeros((SH, SW), np.float32)
for _ in range(260):  # iter24: denser so lower coil cannot run smooth
    _x23 = int(_rng23.integers(60, SW - 100)); _w23 = int(_rng23.integers(16, 44))
    _y23 = int(_rng23.integers(0, SH - 40)); _h23 = min(int(_rng23.integers(48, 130)), SH - _y23)
    _a23 = float(_rng23.uniform(0.14, 0.34))  # iter24 softer, wider
    _shear23 = float(_rng23.uniform(-0.9, 0.9))
    _prof23 = np.clip(np.sin(np.pi * np.linspace(0, 1, _h23, dtype=np.float32)), 0, 1) ** 1.3
    _xprof23 = np.clip(np.sin(np.pi * np.linspace(0, 1, _w23, dtype=np.float32)), 0, 1) ** 1.3
    _rn23 = np.convolve(np.pad(_rng23.standard_normal(_h23).astype(np.float32), 6, mode='edge'),
                        np.ones(13, np.float32) / 13, mode='valid')
    _rn23 = np.clip(0.78 + 0.45 * _rn23, 0.35, 1.15).astype(np.float32)
    for _j23 in range(_h23):
        _xo23 = int(np.clip(_x23 + _shear23 * (_j23 - _h23 / 2), 0, SW - _w23))
        _break23[_y23 + _j23, _xo23:_xo23 + _w23] = np.maximum(
            _break23[_y23 + _j23, _xo23:_xo23 + _w23],
            _a23 * _prof23[_j23] * _rn23[_j23] * _xprof23)
_break23 = np.clip(blur(_break23, 7), 0, 1)  # iter24: no band/patch edge
# iter25: stratified matte interruptions - random placement left a whole
# lower-coil front stretch in a coverage gap. One jittered diagonal patch
# per u-stratum guarantees no long smooth highlight run anywhere; jitter,
# varied size/shear/alpha + feather + blur keep it from banding.
_rng25 = np.random.default_rng(2525)
_break25 = np.zeros((SH, SW), np.float32)
for _i25 in range(84):  # iter27 denser: middle-coil smooth stretch left of paint
    _cx25 = int((_i25 + float(_rng25.uniform(0.1, 0.9))) * SW / 84)
    _w25 = int(_rng25.integers(18, 42)); _h25 = int(_rng25.integers(70, 160))
    _y25 = int(_rng25.integers(0, SH - _h25))
    _a25 = float(_rng25.uniform(0.20, 0.40))  # iter27 stronger matte interruption
    _shear25 = float(_rng25.uniform(-0.85, 0.85))
    _prof25 = np.clip(np.sin(np.pi * np.linspace(0, 1, _h25, dtype=np.float32)), 0, 1) ** 1.3
    _xprof25 = np.clip(np.sin(np.pi * np.linspace(0, 1, _w25, dtype=np.float32)), 0, 1) ** 1.3
    _rn25 = np.convolve(np.pad(_rng25.standard_normal(_h25).astype(np.float32), 6, mode='edge'),
                        np.ones(13, np.float32) / 13, mode='valid')
    _rn25 = np.clip(0.78 + 0.45 * _rn25, 0.35, 1.15).astype(np.float32)
    for _j25 in range(_h25):
        _xo25 = int(np.clip(_cx25 - _w25 // 2 + _shear25 * (_j25 - _h25 / 2), 0, SW - _w25))
        _break25[_y25 + _j25, _xo25:_xo25 + _w25] = np.maximum(
            _break25[_y25 + _j25, _xo25:_xo25 + _w25],
            _a25 * _prof25[_j25] * _rn25[_j25] * _xprof25)
_break25 = np.clip(blur(_break25, 6), 0, 1)  # iter25: no band/patch edge
spring_rgh = np.clip(0.58 + 0.20 * np.clip(_wear9, -1, 1)
                     - 0.34 * _rub9 - 0.28 * _oil9 + 0.44 * _matte9 + 0.48 * _break15 + 0.70 * _break23 + 0.62 * _break25  # iter27 roughness-only highlight break
                     - 0.30 * np.clip(_scr_pol, 0, 1) + 0.30 * np.clip(_scr_gouge, 0, 1)
                     - 0.18 * np.clip(_circ9, 0, 1) - 0.34 * np.clip(_contact9, 0, 1)  # iter24
                     + 0.38 * _pit9 + 0.14 * _grain9, 0.26, 0.95)  # iter25 floor up, no mirror-smooth stretch
spring_rgh_img = save_img("spring_rgh", np.repeat(spring_rgh[..., None], 3, 2))
_spring_bmp = np.clip(0.52 + (spring_rgh - 0.56) * 0.32 - 0.42 * _pit9  # iter27 bump mottling eased on bends
                      - 0.30 * np.clip(_scr_gouge, 0, 1)
                      + 0.16 * np.clip(_scr_pol, 0, 1) + 0.13 * _grain9 - 0.04 * _break15 - 0.03 * _break25, 0, 1)  # iter25
spring_bmp_img = save_img("spring_bmp", np.repeat(_spring_bmp[..., None], 3, 2))
_bright9 = np.clip(_rub9 * 0.55 + np.clip(_scr_pol, 0, 1) * 0.52  # iter20
                   + np.clip(_contact9, 0, 1) * 0.50 + np.clip(_circ9, 0, 1) * 0.28, 0, 1)  # iter24
_dark9 = np.array([0.27, 0.28, 0.295], np.float32)  # iter25: dirtiness back a notch (iter24 too clean)
_lite9 = np.array([0.615, 0.625, 0.635], np.float32)
scol = _dark9[None, None, :] * (1 - _bright9[..., None]) + _lite9[None, None, :] * _bright9[..., None]
scol = scol * (1 - _matte9[..., None] * 0.32) + np.array([0.35, 0.315, 0.255], np.float32) * _matte9[..., None] * 0.32  # iter27
scol = scol * (1 - _ox9[..., None] * 0.42) + np.array([0.30, 0.175, 0.095], np.float32) * _ox9[..., None] * 0.42  # iter27
scol = scol * (1 - _oil9[..., None] * 0.37) + np.array([0.075, 0.07, 0.065], np.float32) * _oil9[..., None] * 0.37  # iter27
scol -= _pit9[..., None] * 0.11
scol = scol * (1 - _break15[..., None] * 0.11) + np.array([0.29, 0.255, 0.20], np.float32) * _break15[..., None] * 0.11  # iter27 colour only; roughness kept
scol = scol * (1 - _break23[..., None] * 0.05) + np.array([0.29, 0.255, 0.20], np.float32) * _break23[..., None] * 0.05  # iter24 roughness-only in effect
scol = scol * (1 - _break25[..., None] * 0.05) + np.array([0.29, 0.255, 0.20], np.float32) * _break25[..., None] * 0.05  # iter25 faint warm matte only
scol -= np.clip(_scr_gouge, 0, 1)[..., None] * 0.07
scol *= (1 + 0.08 * np.clip(_wear9, -1, 1) + 0.030 * _grain9)[..., None]  # iter27
# dust film settling on the upward face of the wire
_dust9 = np.clip(0.45 + 0.55 * np.clip(_blotch9(16, 64, 10), -1, 1), 0, 1) \
    * np.exp(-((_rows9 - 0.25) / 0.085) ** 2)
scol = scol * (1 - _dust9[..., None] * 0.30) + np.array([0.40, 0.365, 0.29], np.float32) * _dust9[..., None] * 0.42
spring_col_img = save_img("spring_col", np.clip(scol, 0, 1))

# --- ruler texture: steel, etched cm/mm ticks + numbers (drawn as tick blocks, numbers via tiny segment font) ---
RW, RH = 2048, 192
rcol = np.ones((RH, RW, 3), np.float32)*np.array([0.62, 0.64, 0.66], np.float32)
rcol += (0.03*np.random.randn(RH, RW, 1)).astype(np.float32)
rcol += blur(np.random.randn(RH, 1).astype(np.float32), 1)[..., None]*0.04
# 30 cm over width; mm ticks
for mm in range(0, 301):
    x = int(40 + mm*(RW-80)/300)
    if mm % 10 == 0: ln, wd = 62, 4
    elif mm % 5 == 0: ln, wd = 42, 3
    else: ln, wd = 26, 2
    rcol[0:ln, max(0,x-wd//2):x+wd//2+1] *= 0.18
    rcol[RH-ln//2:RH, max(0,x-wd//2):x+wd//2+1] *= 0.25
# segment digits for cm numbers
SEG = {'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abfgcd'}
def digit(img, ch, x, y, s=7, t=4):
    segs = {'a':(x,y,3*s,t),'b':(x+3*s,y,t,3*s),'c':(x+3*s,y+3*s,t,3*s),'d':(x,y+6*s,3*s,t),
            'e':(x,y+3*s,t,3*s),'f':(x,y,t,3*s),'g':(x,y+3*s,3*s,t)}
    for k in SEG[ch]:
        sx, sy, sw, sh = segs[k]
        img[sy:sy+sh, sx:sx+sw] *= 0.15
for cm in range(0, 31, 1):
    x = int(40 + cm*(RW-80)/30)
    s = str(cm)
    for i, ch in enumerate(s):
        digit(rcol, ch, x-14+i*30, 78, s=6, t=4)
ruler_img = save_img("ruler", np.clip(rcol, 0, 1))

# --- oil ring alpha under spring ---
OW = 512
oy, ox2 = np.mgrid[0:OW, 0:OW].astype(np.float32)
d = np.sqrt(((ox2-OW/2)/(OW*0.46))**2 + ((oy-OW/2)/(OW*0.46))**2)
noise = blur(np.random.randn(64, 64).astype(np.float32), 2)
noise = np.kron(noise, np.ones((8, 8), np.float32))[:OW, :OW]; noise = blur(noise, 8)
oil_a = np.clip(1.02 - d*1.85 + noise*0.28, 0, 1)**1.7 * 0.62
oil_img = save_img("oil", np.dstack([np.ones((OW, OW, 3), np.float32)*0.02, oil_a]))
# contact ring: dark annulus exactly under the base coil (R=66mm on a 300mm plane -> d=0.48)
ring_a = np.exp(-(((d-0.48)/0.034)**2))*0.92 + np.clip(1.02-d*2.1, 0, 1)**2*0.42
ring_a = np.clip(ring_a + noise*0.03, 0, 0.95)
ring_img = save_img("ring", np.dstack([np.ones((OW, OW, 3), np.float32)*0.01, ring_a]))
# tight contact disc for nut/washers: dark under footprint (d~0.56), fast falloff outside
dd = np.sqrt(((ox2-OW/2)/(OW*0.5))**2 + ((oy-OW/2)/(OW*0.5))**2)
disc_a = np.clip(0.96/(1.0+np.exp((dd-0.62)/0.024)) * (0.95+noise*0.05), 0, 0.97)  # v11: tighter contact AO
disc_img = save_img("disc", np.dstack([np.ones((OW, OW, 3), np.float32)*0.01, disc_a]))
# iter13 irregular oil-stain alpha: noise-eroded broken edge + smear tails,
# never a clean ellipse (independent RNG, downstream randomness unchanged)
_rng13 = np.random.default_rng(1313)
_sn13 = blur(_rng13.standard_normal((48, 48)).astype(np.float32), 2)
_sn13 = np.kron(_sn13, np.ones((OW//48+1, OW//48+1), np.float32))[:OW, :OW]
_sn13 = blur(_sn13, 9)
_stain_a13 = np.clip(0.88 - dd*1.25 + _sn13*0.62, 0, 1)**1.6 * 0.46
for _i13 in range(6):  # dragged smear tails
    _tx13, _ty13 = _rng13.uniform(0.18, 0.82)*OW, _rng13.uniform(0.18, 0.82)*OW
    _ta13 = _rng13.uniform(0, 6.28); _tl13 = _rng13.uniform(60, 170)
    _ca13, _sa13 = math.cos(_ta13), math.sin(_ta13)
    _u13 = (ox2-_tx13)*_ca13 + (oy-_ty13)*_sa13
    _v13 = -(ox2-_tx13)*_sa13 + (oy-_ty13)*_ca13
    _stain_a13 = np.maximum(_stain_a13, np.exp(-((_u13/_tl13)**2 + (_v13/13.0)**2)) * float(_rng13.uniform(0.10, 0.26)) * np.clip(0.7+_sn13*0.6, 0, 1))
_stain_col13 = np.ones((OW, OW, 3), np.float32)*np.array([0.030, 0.025, 0.018], np.float32)
stain_img = save_img("stain13", np.dstack([_stain_col13, np.clip(_stain_a13, 0, 1).astype(np.float32)]))
# iter25: soft bench stain - mid+upper planes stack 3-4 deep at x~0,y~0.43,
# near-black alpha-peak 0.46 stacking into one dark elongated patch.
_stain_soft_col25 = np.ones((OW, OW, 3), np.float32)*np.array([0.076, 0.066, 0.051], np.float32)  # iter27 bench tone
stain_soft_img = save_img("stain_soft25", np.dstack([_stain_soft_col25, np.clip(_stain_a13*0.22, 0, 1).astype(np.float32)]))  # iter27 fainter smudge

# ---------- scene setup ----------
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.samples = SAMPLES; cy.use_adaptive_sampling = True; cy.adaptive_threshold = float(os.environ.get('THR','0.007'))
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 5; cy.transmission_bounces = 2; cy.caustics_reflective=False; cy.caustics_refractive=False; cy.sample_clamp_indirect=2.5; cy.use_light_tree=True
sc.render.resolution_x = RESX; sc.render.resolution_y = int(RESX*9/16)
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Base Contrast'
sc.view_settings.exposure = -0.05
sc.render.film_transparent = False

world = bpy.data.worlds.new("W"); sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
bg = wn["Background"]; bg.inputs[0].default_value = (0.16, 0.15, 0.14, 1); bg.inputs[1].default_value = 0.8

def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links

def principled(nodes):
    return nodes["Principled BSDF"]

def tex_node(nodes, links, img, srgb=True):
    t = nodes.new('ShaderNodeTexImage'); t.image = img
    t.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    return t

# spring material
m, N, L = mat("SpringSteel"); bsdf = principled(N)
tc = N.new('ShaderNodeTexCoord')
tcol = tex_node(N, L, spring_col_img); trgh = tex_node(N, L, spring_rgh_img, False)
tbmp = tex_node(N, L, spring_bmp_img, False)
for _t9 in (tcol, trgh, tbmp): L.new(tc.outputs['UV'], _t9.inputs['Vector'])
L.new(tcol.outputs['Color'], bsdf.inputs['Base Color'])
L.new(trgh.outputs['Color'], bsdf.inputs['Roughness'])
bsdf.inputs['Metallic'].default_value = 0.88
try: bsdf.inputs['Anisotropic'].default_value = 0.0
except Exception: pass
bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.0; bump.inputs['Distance'].default_value = 0.00075
L.new(tbmp.outputs['Color'], bump.inputs['Height'])
# v9 mid-scale (mm) + fine scale noise bump: highlight edge wobbles like worn wire
_nzm = N.new('ShaderNodeTexNoise'); _nzm.inputs['Scale'].default_value = 340; _nzm.inputs['Detail'].default_value = 5; _nzm.inputs['Roughness'].default_value = 0.9
L.new(tc.outputs['Object'], _nzm.inputs['Vector'])
_bpm = N.new('ShaderNodeBump'); _bpm.inputs['Strength'].default_value = 1.0; _bpm.inputs['Distance'].default_value = 0.0010
L.new(_nzm.outputs['Fac'], _bpm.inputs['Height']); L.new(bump.outputs['Normal'], _bpm.inputs['Normal'])
_nz = N.new('ShaderNodeTexNoise'); _nz.inputs['Scale'].default_value = 1400; _nz.inputs['Detail'].default_value = 5; _nz.inputs['Roughness'].default_value = 0.9
L.new(tc.outputs['Object'], _nz.inputs['Vector'])
_bp2 = N.new('ShaderNodeBump'); _bp2.inputs['Strength'].default_value = 0.95; _bp2.inputs['Distance'].default_value = 0.00042
L.new(_nz.outputs['Fac'], _bp2.inputs['Height']); L.new(_bpm.outputs['Normal'], _bp2.inputs['Normal'])
L.new(_bp2.outputs['Normal'], bsdf.inputs['Normal'])
spring_mat = m

_rs,_ns = random.getstate(), np.random.get_state(); random.seed(1011); np.random.seed(1011)
# v10 ground end-face material: fine lathe/grinding rings across the flat.
# UV on ground faces is remapped to (radius from spring axis, angle), so
# texture-x stripes become concentric grinding rings following the coil.
GW, GH = 1024, 512
gx = np.tile(np.arange(GW, dtype=np.float32)[None, :], (GH, 1))
ring_jit = blur(np.random.randn(GH, 1).astype(np.float32), 6)
ring = np.sin(2*math.pi*(gx + ring_jit*3.0)/6.5)          # ~0.3mm ring pitch
ring2 = np.sin(2*math.pi*gx/23.0 + 1.7)
tang_streak = blur(np.random.randn(128, 16).astype(np.float32), 2)
tang_streak = np.kron(tang_streak, np.ones((GH//128, GW//16), np.float32))[:GH, :GW]
tang_streak = blur(tang_streak, 5)
g_lum = 0.43 + 0.038*ring + 0.016*ring2 + 0.028*np.clip(tang_streak, -1, 1) \
        + 0.012*np.random.randn(GH, GW).astype(np.float32)
ground_col_img = save_img("ground_col", np.clip(g_lum[..., None]*np.array([0.96, 1.0, 1.06], np.float32), 0, 1))
g_rgh = np.clip(0.34 + 0.075*ring + 0.05*np.clip(tang_streak, -1, 1), 0.16, 0.62)
ground_rgh_img = save_img("ground_rgh", np.repeat(g_rgh[..., None], 3, 2))
m, N, L = mat("GroundFace"); bsdf = principled(N)
tc = N.new('ShaderNodeTexCoord')
tcol = tex_node(N, L, ground_col_img); trgh = tex_node(N, L, ground_rgh_img, False)
L.new(tc.outputs['UV'], tcol.inputs['Vector']); L.new(tc.outputs['UV'], trgh.inputs['Vector'])
L.new(tcol.outputs['Color'], bsdf.inputs['Base Color'])
L.new(trgh.outputs['Color'], bsdf.inputs['Roughness'])
bsdf.inputs['Metallic'].default_value = 0.92
bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.55; bump.inputs['Distance'].default_value = 0.00018
L.new(trgh.outputs['Color'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
ground_mat = m
# v11 end-cap material: grinding relief only on the recessed cut caps
_cap_ring = np.sin(2*math.pi*(gx + ring_jit*2.0)/4.6)
_cap_groove = np.sign(_cap_ring)*np.abs(_cap_ring)**0.55  # flatter lands, sharper grooves
_cap_scr = np.zeros((GH, GW), np.float32)
for _ in range(520):  # short arc scratches: radius const, angle span
    _x = random.randrange(GW); _y = random.randrange(GH); _ln = random.randint(14, 130)
    _v = random.uniform(0.18, 0.5)
    for _s in range(_ln):
        _yy = (_y + _s) % GH
        _cap_scr[_yy, _x] -= _v*math.sin(math.pi*_s/_ln)
        if _x + 1 < GW: _cap_scr[_yy, _x+1] -= _v*0.4*math.sin(math.pi*_s/_ln)
_cap_bmp = np.clip(0.55 + 0.30*_cap_groove + 0.10*np.clip(tang_streak, -1, 1) + _cap_scr, 0, 1)
cap_bmp_img = save_img('cap_bmp', np.repeat(_cap_bmp[..., None], 3, 2))
cap_col_img = save_img('cap_col', np.clip(g_lum[..., None]*0.50*np.array([0.98, 1.0, 1.03], np.float32), 0, 1))
cap_rgh_img = save_img('cap_rgh', np.repeat(np.clip(g_rgh+0.30, 0.3, 0.92)[..., None], 3, 2))
m, N, L = mat('GroundCap'); bsdf = principled(N)
tc = N.new('ShaderNodeTexCoord')
tcol = tex_node(N, L, cap_col_img); trgh = tex_node(N, L, cap_rgh_img, False)
tbmp = tex_node(N, L, cap_bmp_img, False)
for _t in (tcol, trgh, tbmp): L.new(tc.outputs['UV'], _t.inputs['Vector'])
L.new(tcol.outputs['Color'], bsdf.inputs['Base Color'])
L.new(trgh.outputs['Color'], bsdf.inputs['Roughness'])
bsdf.inputs['Metallic'].default_value = 0.92
bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.9; bump.inputs['Distance'].default_value = 0.00011
L.new(tbmp.outputs['Color'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
cap_mat = m
random.setstate(_rs); np.random.set_state(_ns)

# ---------- v6 photo assets (Poly Haven CC0: wood_table_worn,
# plastered_wall_05, metal_plate_02, machine_shop_02 HDRI) ----------
ASSET_DIR = os.environ.get("ASSET_DIR", os.path.join(HERE, "assets"))
def load_asset(fname, srgb=True):
    fp = os.path.join(ASSET_DIR, fname)
    if not os.path.exists(fp):
        print("ASSET MISSING (procedural fallback)", fp, flush=True); return None
    img = bpy.data.images.load(fp)
    img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    print("ASSET", fname, img.size[0], img.size[1], flush=True)
    return img
def photo_mat(name, prefix, scale=1.0, tint=(1,1,1), rough_mul=1.0, metal=0.0, offset=(0,0), rot=0.0, grunge=0.0, normal_strength=0.85, wear=0.0, compress=0.0, compress_col=(0.15,0.13,0.11), rough_floor=0.0, grunge_scale=6.0):
    diff = load_asset(prefix+"_diff.jpg", True)
    if diff is None: return None
    m, N, L = mat(name); b = principled(N)
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    mp.inputs['Location'].default_value = (offset[0], offset[1], 0)
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    L.new(tc.outputs['UV'], mp.inputs['Vector'])
    td = N.new('ShaderNodeTexImage'); td.image = diff
    L.new(mp.outputs['Vector'], td.inputs['Vector'])
    if tint != (1,1,1):
        mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
        mx.inputs[2].default_value = (*tint, 1)
        L.new(td.outputs['Color'], mx.inputs[1]); L.new(mx.outputs['Color'], b.inputs['Base Color'])
    else:
        L.new(td.outputs['Color'], b.inputs['Base Color'])
    if compress > 0:  # iter10: pull diffuse toward mid-tone, pale worn
        # fields stop reading as white blotches, texture stays
        _src10 = b.inputs['Base Color'].links[0].from_socket
        L.remove(b.inputs['Base Color'].links[0])
        _mx10 = N.new('ShaderNodeMixRGB'); _mx10.blend_type = 'MIX'
        _mx10.inputs[0].default_value = compress
        _mx10.inputs[2].default_value = (*compress_col, 1)
        L.new(_src10, _mx10.inputs[1]); L.new(_mx10.outputs['Color'], b.inputs['Base Color'])
    rgh = load_asset(prefix+"_rough.jpg", False)
    if rgh is not None:
        tr = N.new('ShaderNodeTexImage'); tr.image = rgh
        L.new(mp.outputs['Vector'], tr.inputs['Vector'])
        if rough_mul != 1.0:
            mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul
            L.new(tr.outputs['Color'], mm.inputs[0]); L.new(mm.outputs[0], b.inputs['Roughness'])
        else:
            L.new(tr.outputs['Color'], b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = 0.85
    nrm = load_asset(prefix+"_nor.jpg", False)
    if nrm is not None:
        tn = N.new('ShaderNodeTexImage'); tn.image = nrm
        L.new(mp.outputs['Vector'], tn.inputs['Vector'])
        nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal_strength
        L.new(tn.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = metal
    if grunge > 0:
        gn = N.new('ShaderNodeTexNoise'); gn.inputs['Scale'].default_value = grunge_scale
        gn.inputs['Detail'].default_value = 6; gn.inputs['Roughness'].default_value = 0.9
        L.new(tc.outputs['Object'], gn.inputs['Vector'])
        gn2 = N.new('ShaderNodeTexNoise'); gn2.inputs['Scale'].default_value = 55.0
        gn2.inputs['Detail'].default_value = 4
        L.new(tc.outputs['Object'], gn2.inputs['Vector'])
        ramp = N.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (1-grunge*0.80, 1-grunge*0.92, 1-grunge, 1)  # iter16 warm
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = (1.07, 1.03, 0.96, 1)
        L.new(gn.outputs['Fac'], ramp.inputs['Fac'])
        base_src = b.inputs['Base Color'].links[0].from_socket
        L.remove(b.inputs['Base Color'].links[0])
        mxg = N.new('ShaderNodeMixRGB'); mxg.blend_type = 'MULTIPLY'; mxg.inputs[0].default_value = 1.0
        L.new(base_src, mxg.inputs[1]); L.new(ramp.outputs['Color'], mxg.inputs[2])
        L.new(mxg.outputs['Color'], b.inputs['Base Color'])
        if b.inputs['Roughness'].links:
            r_src = b.inputs['Roughness'].links[0].from_socket
            L.remove(b.inputs['Roughness'].links[0])
            cen = N.new('ShaderNodeMath'); cen.operation = 'SUBTRACT'; cen.inputs[1].default_value = 0.5
            L.new(gn2.outputs['Fac'], cen.inputs[0])
            mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = grunge*0.55
            L.new(cen.outputs[0], mul.inputs[0])
            add2 = N.new('ShaderNodeMath'); add2.operation = 'ADD'
            L.new(r_src, add2.inputs[0]); L.new(mul.outputs[0], add2.inputs[1])
            cl = N.new('ShaderNodeClamp'); cl.inputs['Min'].default_value = 0.42; cl.inputs['Max'].default_value = 0.97
            L.new(add2.outputs[0], cl.inputs['Value']); L.new(cl.outputs['Result'], b.inputs['Roughness'])
    if wear > 0:
        # v9 irregular dark wear: matte grime fields vs semi-gloss rub,
        # large blotches + finer breakup; obscures any repeating pattern
        wn = N.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 7.0
        wn.inputs['Detail'].default_value = 6; wn.inputs['Roughness'].default_value = 0.92
        L.new(tc.outputs['Object'], wn.inputs['Vector'])
        wn2 = N.new('ShaderNodeTexNoise'); wn2.inputs['Scale'].default_value = 38.0
        wn2.inputs['Detail'].default_value = 5; wn2.inputs['Roughness'].default_value = 0.9
        L.new(tc.outputs['Object'], wn2.inputs['Vector'])
        wmix = N.new('ShaderNodeMath'); wmix.operation = 'ADD'
        wmul = N.new('ShaderNodeMath'); wmul.operation = 'MULTIPLY'; wmul.inputs[1].default_value = 0.38
        L.new(wn2.outputs['Fac'], wmul.inputs[0])
        L.new(wn.outputs['Fac'], wmix.inputs[0]); L.new(wmul.outputs[0], wmix.inputs[1])
        wramp = N.new('ShaderNodeValToRGB')
        wramp.color_ramp.elements[0].position = 0.50
        wramp.color_ramp.elements[0].color = (0.62, 0.55, 0.47, 1)
        wramp.color_ramp.elements[1].position = 0.90
        wramp.color_ramp.elements[1].color = (1.05, 0.99, 0.90, 1)
        L.new(wmix.outputs[0], wramp.inputs['Fac'])
        base_src = b.inputs['Base Color'].links[0].from_socket
        L.remove(b.inputs['Base Color'].links[0])
        mxw = N.new('ShaderNodeMixRGB'); mxw.blend_type = 'MULTIPLY'; mxw.inputs[0].default_value = wear
        L.new(base_src, mxw.inputs[1]); L.new(wramp.outputs['Color'], mxw.inputs[2])
        L.new(mxw.outputs['Color'], b.inputs['Base Color'])
        rramp = N.new('ShaderNodeValToRGB')
        rramp.color_ramp.elements[0].position = 0.50
        rramp.color_ramp.elements[0].color = (0.88, 0.88, 0.88, 1)
        rramp.color_ramp.elements[1].position = 0.90
        rramp.color_ramp.elements[1].color = (0.52, 0.52, 0.52, 1)
        L.new(wmix.outputs[0], rramp.inputs['Fac'])
        if b.inputs['Roughness'].links:
            L.remove(b.inputs['Roughness'].links[0])
        L.new(rramp.outputs['Color'], b.inputs['Roughness'])
        wbp = N.new('ShaderNodeBump'); wbp.inputs['Strength'].default_value = 0.95
        wbp.inputs['Distance'].default_value = 0.00075
        L.new(wn2.outputs['Fac'], wbp.inputs['Height'])
        if b.inputs['Normal'].links:
            n_src = b.inputs['Normal'].links[0].from_socket
            L.remove(b.inputs['Normal'].links[0])
            L.new(n_src, wbp.inputs['Normal'])
        L.new(wbp.outputs['Normal'], b.inputs['Normal'])
    if rough_floor > 0 and b.inputs['Roughness'].links:  # iter11
        _rsrc11 = b.inputs['Roughness'].links[0].from_socket
        L.remove(b.inputs['Roughness'].links[0])
        _rmx11 = N.new('ShaderNodeMath'); _rmx11.operation = 'MAXIMUM'
        _rmx11.inputs[1].default_value = rough_floor
        L.new(_rsrc11, _rmx11.inputs[0]); L.new(_rmx11.outputs[0], b.inputs['Roughness'])
    return m

# bench material
m, N, L = mat("BenchSteel"); bsdf = principled(N)
tc = N.new('ShaderNodeTexCoord')
tcol = tex_node(N, L, bench_col_img); trgh = tex_node(N, L, bench_rgh_img, False)
for t in (tcol, trgh): L.new(tc.outputs['UV'], t.inputs['Vector'])
L.new(tcol.outputs['Color'], bsdf.inputs['Base Color'])
L.new(trgh.outputs['Color'], bsdf.inputs['Roughness'])
bsdf.inputs['Metallic'].default_value = 0.85
bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.55; bump.inputs['Distance'].default_value = 0.0005
L.new(trgh.outputs['Color'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
bench_mat = m
_pm = photo_mat('BenchSteelPhoto', 'benchsteel', scale=2.35, tint=(0.36,0.282,0.19), rough_mul=1.5, metal=0.08, offset=(0.47,0.23), rot=0.34, grunge=0.82, compress=0.12, compress_col=(0.12,0.10,0.078), rough_floor=0.72, normal_strength=1.15, grunge_scale=1.35)  # iter21 DOF-scale blotches  # iter19: plate seams diagonal, not horizontal
if _pm: bench_mat = _pm

def simple_mat(name, color, rough, metal=0.0):
    m, N, L = mat(name); b = principled(N)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    # fine grain bump
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900
    nz.inputs['Detail'].default_value = 2
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.0002
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


# wall: soft vertical/lateral gradient + faint stains (sRGB texture)
WW, WH = 1024, 512
wy, wx = np.mgrid[0:WH, 0:WW].astype(np.float32)
grad = 0.42 - 0.11*(wy/WH) - 0.035*(wx/WW) + 0.030*np.exp(-(((wx-WW*0.40)/ (WW*0.50))**2 + ((wy-WH*0.30)/(WH*0.55))**2))
wnoise = blur(np.random.randn(32,64).astype(np.float32),2)
wnoise = np.kron(wnoise, np.ones((WH//32, WW//64), np.float32))[:WH,:WW]; wnoise = blur(wnoise,16)
grad = np.clip(grad + 0.025*wnoise, 0.1, 0.8)
wall_img = save_img("wall", np.clip(grad[...,None]*np.array([0.94,1.0,0.97],np.float32),0,1))
m, N, L = mat("WallGrad"); _b = principled(N)
_tc = N.new('ShaderNodeTexCoord'); _t = tex_node(N, L, wall_img)
L.new(_tc.outputs['UV'], _t.inputs['Vector']); L.new(_t.outputs['Color'], _b.inputs['Base Color'])
_b.inputs['Roughness'].default_value = 0.94
_nz = N.new('ShaderNodeTexNoise'); _nz.inputs['Scale'].default_value = 700
_bp = N.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value=0.2; _bp.inputs['Distance'].default_value=0.0003
L.new(_nz.outputs['Fac'], _bp.inputs['Height']); L.new(_bp.outputs['Normal'], _b.inputs['Normal'])
wall_mat = m
_pm = photo_mat('WallPlasterPhoto', 'wall', scale=0.7, tint=(0.36,0.37,0.36), rot=0.03, grunge=0.48)
if _pm: wall_mat = _pm
plate_mat = photo_mat('SteelPlatePhoto', 'plate', scale=6.2, tint=(0.39,0.28,0.185), rough_mul=1.0, metal=0.18, offset=(0.13,0.29), rot=0.83, grunge=0.72, normal_strength=0.18, wear=1.0, grunge_scale=3.6)

wall_dark = simple_mat("WallDark", (0.14, 0.15, 0.14), 0.95)
_rs,_ns = random.getstate(), np.random.get_state(); random.seed(1012); np.random.seed(1012)
# v10 zinc with micro-scratches (washers + hex nut flats); same base tone as v9
ZW, ZH = 1024, 512
z_mottle = blur(np.random.randn(32, 64).astype(np.float32), 2)
z_mottle = np.kron(z_mottle, np.ones((ZH//32, ZW//64), np.float32))[:ZH, :ZW]; z_mottle = blur(z_mottle, 10)
z_scr = np.zeros((ZH, ZW), np.float32)
for _ in range(1100):
    x, y = random.randrange(ZW), random.randrange(ZH)
    ln = random.randint(6, 95)
    ang = random.gauss(0, 0.35) + random.choice([0, 0, 0, 1.57, -0.8, 0.7])
    v = random.uniform(0.16, 0.58) * random.choice([1, 1, 1, -0.85])
    for s2 in range(ln):
        xx2, yy2 = int(x + s2*math.cos(ang)), int(y + s2*math.sin(ang))
        if 0 <= xx2 < ZW and 0 <= yy2 < ZH:
            z_scr[yy2, xx2] += v*(1 - s2/ln*0.4)
for _ in range(46):  # short rotational arc scratches (washer spin marks)
    cx, cy = random.uniform(0, ZW), random.uniform(0, ZH)
    rad = random.uniform(25, 150); a0 = random.uniform(0, 6.28); span = random.uniform(0.2, 0.8)
    for k in range(max(8, int(span*rad))):
        ang = a0 + span*k/max(8, int(span*rad))
        xx2, yy2 = int(cx+rad*math.cos(ang)), int(cy+rad*math.sin(ang))
        if 0 <= xx2 < ZW and 0 <= yy2 < ZH:
            z_scr[yy2, xx2] += random.uniform(0.10, 0.26)
z_grime = blur(np.random.randn(24, 48).astype(np.float32), 2)
z_grime = np.kron(z_grime, np.ones((ZH//24+1, ZW//48+1), np.float32))[:ZH, :ZW]; z_grime = blur(z_grime, 9)
z_grime = np.clip((z_grime + 0.02) * 1.3, 0, 1)          # dark handling grime fields
z_rust = np.clip(blur((np.random.rand(ZH, ZW) > 0.9968).astype(np.float32), 1) * 2.2, 0, 1)
# iter15: coarse fields at nut-flat scale - fine scratches/mottle are
# invisible at nut size under DOF, front flat read plain
_rngz15 = np.random.default_rng(1516)
_zpatch15 = blur(_rngz15.standard_normal((14, 28)).astype(np.float32), 2)  # iter18 finer spangle
_zpatch15 = np.kron(_zpatch15, np.ones((ZH//14+1, ZW//28+1), np.float32))[:ZH, :ZW]
_zpatch15 = blur(_zpatch15, 5)
_zcoarse15 = np.zeros((ZH, ZW), np.float32)
for _ in range(420):  # iter18: more, wider flat-scale scratches
    _x15, _y15 = int(_rngz15.integers(0, ZW)), int(_rngz15.integers(0, ZH))
    _ln15 = int(_rngz15.integers(25, 170))
    _ang15 = float(_rngz15.normal(0, 0.4) + _rngz15.choice([0, 0, 1.57, -0.8, 0.7]))
    _v15 = float(_rngz15.uniform(0.28, 0.68) * _rngz15.choice([1, 1, -0.9]))  # iter19
    for _s15 in range(_ln15):
        _xx15 = int(_x15 + _s15*math.cos(_ang15)); _yy15 = int(_y15 + _s15*math.sin(_ang15))
        if 0 <= _xx15 < ZW-2 and 1 <= _yy15 < ZH-3:  # iter19 wider stamp
            _f15 = _v15 * (1 - 0.45*_s15/_ln15)
            _zcoarse15[_yy15, _xx15] += _f15
            _zcoarse15[_yy15+1, _xx15] += _f15*0.75
            _zcoarse15[_yy15+2, _xx15] += _f15*0.42
            _zcoarse15[_yy15-1, _xx15] += _f15*0.55
            _zcoarse15[_yy15, _xx15+1] += _f15*0.60
            _zcoarse15[_yy15, _xx15+2] += _f15*0.30
_zrust15 = np.zeros((ZH, ZW), np.float32)
for _ in range(70):  # rust/grime speck clusters, mm scale
    _cx15, _cy15 = int(_rngz15.integers(0, ZW)), int(_rngz15.integers(0, ZH))
    for _ in range(int(_rngz15.integers(6, 30))):
        _px15 = int(np.clip(_cx15 + _rngz15.normal(0, 9), 0, ZW-1))
        _py15 = int(np.clip(_cy15 + _rngz15.normal(0, 6), 0, ZH-1))
        _zrust15[_py15, _px15] = max(_zrust15[_py15, _px15], float(_rngz15.uniform(0.35, 0.9)))
_zrust15 = np.clip(blur(_zrust15, 1), 0, 1)
z_lum = np.clip(0.345 + 0.030*np.clip(z_mottle, -1, 1) + z_scr*0.62 - z_grime*0.07
                + 0.062*np.clip(_zpatch15, -1, 1) + np.clip(_zcoarse15, -1, 1)*0.34
                - _zrust15*0.09, 0.06, 0.90)  # iter19: front flat not dark
_zcol = z_lum[..., None]*np.array([1.02, 1.0, 0.96], np.float32)  # iter16 warm zinc
_zcol = _zcol*(1-z_rust[..., None]*0.55) + np.array([0.24, 0.13, 0.06], np.float32)*z_rust[..., None]*0.55
_zcol = _zcol*(1-_zrust15[..., None]*0.42) + np.array([0.23, 0.125, 0.06], np.float32)*_zrust15[..., None]*0.42  # iter18
zinc_col_img = save_img("zinc_col", np.clip(_zcol, 0, 1))
z_rgh = np.clip(0.52 - np.clip(z_scr, 0, 1)*0.26 + np.clip(-z_scr, 0, 1)*0.20 + 0.08*np.clip(z_mottle, -1, 1) + z_grime*0.22 + z_rust*0.25 + 0.14*np.clip(_zpatch15, -1, 1) - np.clip(_zcoarse15, 0, 1)*0.18 + np.clip(-_zcoarse15, 0, 1)*0.12 + _zrust15*0.20, 0.16, 0.92)  # iter19
zinc_rgh_img = save_img("zinc_rgh", np.repeat(z_rgh[..., None], 3, 2))
m, N, L = mat("ZincScratched"); _b = principled(N)
_tc = N.new('ShaderNodeTexCoord'); _mp = N.new('ShaderNodeMapping')
_mp.inputs['Scale'].default_value = (1.25, 0.95, 1.0); L.new(_tc.outputs['UV'], _mp.inputs['Vector'])  # iter19 true flat-scale
_t1 = tex_node(N, L, zinc_col_img); _t2 = tex_node(N, L, zinc_rgh_img, False)
L.new(_mp.outputs['Vector'], _t1.inputs['Vector']); L.new(_mp.outputs['Vector'], _t2.inputs['Vector'])
L.new(_t1.outputs['Color'], _b.inputs['Base Color']); L.new(_t2.outputs['Color'], _b.inputs['Roughness'])
_b.inputs['Metallic'].default_value = 0.87  # iter19: diffuse fill on flats
_bp = N.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value = 1.0; _bp.inputs['Distance'].default_value = 0.00045  # iter18
L.new(_t2.outputs['Color'], _bp.inputs['Height']); L.new(_bp.outputs['Normal'], _b.inputs['Normal'])
# iter15: sector grime on zinc flats (2-3 blotches per nut flat, finer
# and weaker than chamfer ring grime so no single diagonal blotch)
_gnz15 = N.new('ShaderNodeTexNoise'); _gnz15.inputs['Scale'].default_value = 95.0  # iter18
_gnz15.inputs['Detail'].default_value = 4; _gnz15.inputs['Roughness'].default_value = 0.85
L.new(_tc.outputs['Object'], _gnz15.inputs['Vector'])
_grz15 = N.new('ShaderNodeValToRGB')
_grz15.color_ramp.elements[0].position = 0.35
_grz15.color_ramp.elements[0].color = (0.74, 0.72, 0.68, 1)  # iter19: grime no longer crushes front
_grz15.color_ramp.elements[1].position = 0.75
_grz15.color_ramp.elements[1].color = (1.04, 1.03, 1.01, 1)  # iter18
L.new(_gnz15.outputs['Fac'], _grz15.inputs['Fac'])
_srcz15 = _b.inputs['Base Color'].links[0].from_socket
L.remove(_b.inputs['Base Color'].links[0])
_mxz15 = N.new('ShaderNodeMixRGB'); _mxz15.blend_type = 'MULTIPLY'; _mxz15.inputs[0].default_value = 1.0
L.new(_srcz15, _mxz15.inputs[1]); L.new(_grz15.outputs['Color'], _mxz15.inputs[2])
L.new(_mxz15.outputs['Color'], _b.inputs['Base Color'])
zinc_mat = m
# v11 chamfer/edge-wear zinc: same scratch field, worn brighter,
# scratch grooves deeper in bump so chamfers catch scratch highlights
_ch_lum = np.clip(z_lum*0.52 + np.clip(z_scr, 0, 1)*0.04 - z_grime*0.26 - z_rust*0.22, 0.04, 0.88)  # iter24 annulus
_ch_col = _ch_lum[..., None]*np.array([1.02, 1.0, 0.94], np.float32)  # iter21 warm ring
_ch_col = _ch_col*(1-z_rust[..., None]*0.6) + np.array([0.24, 0.13, 0.06], np.float32)*z_rust[..., None]*0.6
chamfer_col_img = save_img('chamfer_col', np.clip(_ch_col, 0, 1))
_ch_rgh = np.clip(z_rgh + 0.26 - np.clip(z_scr, 0, 1)*0.03 + z_grime*0.30 + z_rust*0.25, 0.48, 0.95)  # iter24 no faceted specular
chamfer_rgh_img = save_img('chamfer_rgh', np.repeat(_ch_rgh[..., None], 3, 2))
_ch_bmp = np.clip(0.55 + z_scr*0.95 + 0.14*np.clip(z_mottle, -1, 1) - z_grime*0.28 - z_rust*0.35, 0, 1)
chamfer_bmp_img = save_img('chamfer_bmp', np.repeat(_ch_bmp[..., None], 3, 2))
m, N, L = mat('ZincChamfer'); _b = principled(N)
_tc = N.new('ShaderNodeTexCoord'); _mp = N.new('ShaderNodeMapping')
_mp.inputs['Scale'].default_value = (2.2, 1.6, 1.0); L.new(_tc.outputs['UV'], _mp.inputs['Vector'])  # iter21 ring-scale detail
_t1 = tex_node(N, L, chamfer_col_img); _t2 = tex_node(N, L, chamfer_rgh_img, False); _t3 = tex_node(N, L, chamfer_bmp_img, False)
for _t in (_t1, _t2, _t3): L.new(_mp.outputs['Vector'], _t.inputs['Vector'])
L.new(_t1.outputs['Color'], _b.inputs['Base Color']); L.new(_t2.outputs['Color'], _b.inputs['Roughness'])
_b.inputs['Metallic'].default_value = 0.68  # iter24: annulus specular dies
_bp = N.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value = 0.55; _bp.inputs['Distance'].default_value = 0.00018  # iter24
L.new(_t3.outputs['Color'], _bp.inputs['Height']); L.new(_bp.outputs['Normal'], _b.inputs['Normal'])
# iter10: low-frequency sector grime so the ring is not uniform at
# normal size (object-space: ~2-3 blotches across a nut/washer)
_gn10 = N.new('ShaderNodeTexNoise'); _gn10.inputs['Scale'].default_value = 52.0
_gn10.inputs['Detail'].default_value = 4; _gn10.inputs['Roughness'].default_value = 0.85
L.new(_tc.outputs['Object'], _gn10.inputs['Vector'])
_gr10 = N.new('ShaderNodeValToRGB')
_gr10.color_ramp.elements[0].position = 0.32
_gr10.color_ramp.elements[0].color = (0.36, 0.34, 0.32, 1)  # iter22
_gr10.color_ramp.elements[1].position = 0.72
_gr10.color_ramp.elements[1].color = (0.74, 0.73, 0.71, 1)  # iter24: no bright sector on ring
L.new(_gn10.outputs['Fac'], _gr10.inputs['Fac'])
_src10 = _b.inputs['Base Color'].links[0].from_socket
L.remove(_b.inputs['Base Color'].links[0])
_mx10 = N.new('ShaderNodeMixRGB'); _mx10.blend_type = 'MULTIPLY'; _mx10.inputs[0].default_value = 1.0
L.new(_src10, _mx10.inputs[1]); L.new(_gr10.outputs['Color'], _mx10.inputs[2])
L.new(_mx10.outputs['Color'], _b.inputs['Base Color'])
chamfer_mat = m
random.setstate(_rs); np.random.set_state(_ns)
darksteel = simple_mat("DarkSteel", (0.028, 0.030, 0.033), 0.45, 0.92)
# --- paint band material: real dabbed paint, gloss variation, chipped/worn edges ---
# texture axes: u across band width (edges at u=0/1), v around the wire
PW = PH = 512
pu = np.tile(np.linspace(0, 1, PW, dtype=np.float32)[None, :], (PH, 1))
mottle = blur(np.random.randn(32, 32).astype(np.float32), 2)
mottle = np.kron(mottle, np.ones((PH//32, PW//32), np.float32))[:PH, :PW]; mottle = blur(mottle, 8)
streak = blur(np.random.randn(48, 48).astype(np.float32), 1)   # broken dab fields, no lanes
streak = np.kron(streak, np.ones((PH//48+1, PW//48+1), np.float32))[:PH, :PW]; streak = blur(streak, 10)
chip_n = blur(np.random.randn(128, 128).astype(np.float32), 1)
chip_n = np.kron(chip_n, np.ones((4, 4), np.float32))[:PH, :PW]; chip_n = blur(chip_n, 2)
edge_d = np.minimum(pu, 1-pu)
chip = np.clip((chip_n - edge_d*2.7 - 0.02 + np.clip(pu-0.72, 0, None)*1.15 - np.clip(0.28-pu, 0, None)*0.25)*4.0, 0, 1)  # iter9: right edge erodes harder
speck = blur((np.random.rand(PH, PW) > 0.9958).astype(np.float32), 1)
chip = np.maximum(chip, np.clip(speck*3.0, 0, 1)*0.9)           # sparse chips in the field
for _ in range(7):                                               # fine scratches through paint, mostly near edges
    x = int(random.choice([random.uniform(0, 0.22), random.uniform(0.78, 1.0), random.uniform(0.3, 0.7)])*PW)
    y = random.randrange(PH); ln = random.randint(30, 200)
    chip[y:min(PH, y+ln), max(0, x-1):x+1] = np.maximum(chip[y:min(PH, y+ln), max(0, x-1):x+1], 0.85)
_rs,_ns = random.getstate(), np.random.get_state(); random.seed(1013); np.random.seed(1013)
# v10 faint oil smudges: glossy dark blotches concentrated at the stripe
# edges (handling marks), a few weaker ones in the field
smudge = np.zeros((PH, PW), np.float32)
syy, sxx = np.mgrid[0:PH, 0:PW].astype(np.float32)
for _ in range(34):
    edge = random.random() < 0.78
    cx = random.choice([random.uniform(0, 0.20), random.uniform(0.80, 1.0)])*PW if edge else random.uniform(0.25, 0.75)*PW
    cy = random.uniform(0, PH)
    rx, ry = random.uniform(18, 64), random.uniform(16, 54)
    d2 = ((sxx-cx)/rx)**2 + ((syy-cy)/ry)**2
    smudge += random.uniform(0.25, 0.62 if edge else 0.34)*np.exp(-d2*1.9)
for _ in range(0):  # iter8: wiped streaks removed (read as lanes)
    x = int(random.choice([random.uniform(0, 0.16), random.uniform(0.84, 1.0)])*PW)
    y = random.randrange(PH); ln = random.randint(60, 240)
    smudge[y:min(PH, y+ln), max(0, x-2):x+3] += np.linspace(0.30, 0.05, min(PH, y+ln)-y)[:, None]
smudge = np.clip(blur(smudge, 3), 0, 0.85)
random.setstate(_rs); np.random.set_state(_ns)
paint_base = np.array([0.40, 0.20, 0.065], np.float32)  # v6 faded/dirty paint mark
pcol = paint_base[None, None, :] * (0.82 + 0.26*np.clip(mottle, -1, 1)[..., None] + 0.02*streak[..., None])
pcol += np.clip(mottle, 0, 1)[..., None]*np.array([0.02, 0.07, -0.02], np.float32)  # yellower where thick
pcol -= (edge_d < 0.05)[..., None]*0.10                          # grime darkening at the paint edge
steel_chip = np.array([0.17, 0.18, 0.20], np.float32)*(0.85+0.3*np.clip(mottle, -1, 1)[..., None])
oil_col = np.array([0.055, 0.038, 0.022], np.float32)  # v10 oil film over paint
pcol = pcol*(1-smudge[..., None]*0.42) + oil_col*smudge[..., None]*0.42
pcol = pcol*(1-chip[..., None]) + steel_chip*chip[..., None]
paint_col_img = save_img("paint_col", np.clip(pcol, 0, 1))
paint_rgh = np.clip(0.58 + 0.32*np.clip(mottle, -1, 1) + 0.05*streak, 0.16, 0.90)*(1-chip) + 0.42*chip
paint_rgh = paint_rgh*(1-smudge) + 0.10*smudge  # v10: oil smudges are glossy
paint_rgh_img = save_img("paint_rgh", np.repeat(paint_rgh[..., None], 3, 2))
paint_met_img = save_img("paint_met", np.repeat((chip*0.95)[..., None], 3, 2))
paint_bmp = 0.78 + 0.13*np.clip(mottle, -1, 1) + 0.015*streak
paint_bmp = paint_bmp*(1-chip) + 0.30*chip                       # chips recessed below paint surface
paint_bmp_img = save_img("paint_bmp", np.repeat(np.clip(paint_bmp, 0, 1)[..., None], 3, 2))
m, N, L = mat("PaintMark"); bsdf = principled(N)
tc = N.new('ShaderNodeTexCoord')
for img, srgb, sock in ((paint_col_img, True, 'Base Color'), (paint_rgh_img, False, 'Roughness'),
                        (paint_met_img, False, 'Metallic')):
    t = tex_node(N, L, img, srgb)
    L.new(tc.outputs['UV'], t.inputs['Vector']); L.new(t.outputs['Color'], bsdf.inputs[sock])
tb = tex_node(N, L, paint_bmp_img, False); L.new(tc.outputs['UV'], tb.inputs['Vector'])
bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.7; bump.inputs['Distance'].default_value = 0.00035
L.new(tb.outputs['Color'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
bsdf.inputs['Coat Weight'].default_value = 0.10
bsdf.inputs['Coat Roughness'].default_value = 0.38
paint_yellow = m
rubber = simple_mat("Rubber", (0.03, 0.03, 0.03), 0.9)

def box(name, loc, dims, material, bevel=0.002, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = o.modifiers.new("bev", 'BEVEL'); mod.width = bevel; mod.segments = 3
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if material: o.data.materials.append(material)
    return o

def cyl(name, loc, radius, depth, material, verts=64, rot=(0,0,0), bevel=0.0015):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    if bevel > 0:
        mod = o.modifiers.new("bev", 'BEVEL'); mod.width = bevel; mod.segments = 2
        mod.limit_method = 'ANGLE'
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o

# ---------- environment: bench + wall ----------
bench = box("BenchTop", (0, 0.42, -0.023), (2.4, 1.54, 0.042), bench_mat, bevel=0.003)
box("BenchApron", (0, -0.315, -0.085), (2.2, 0.03, 0.09), bench_mat, bevel=0.002)
# worn steel plate inlaid flush in the bench under the spring (top z=0)
if plate_mat:
    # iter10: irregular worn sheet, not a perfect box: outline random-
    # walk jitter (front/left strongest), warped edge height, so the
    # front/left boundary has no straight manufactured segment
    _rngpl = np.random.default_rng(1010)
    def _edge10(n, amp):
        _w = np.cumsum(_rngpl.normal(0, amp*0.55, n)).astype(np.float32)
        _w = _w - np.linspace(_w[0], _w[-1], n)  # corners meet
        return np.clip(_w, -amp, amp)
    _fx = np.linspace(-0.298, 0.298, 15); _fj = _edge10(15, 0.007)
    _ry = np.linspace(-0.208, 0.208, 11); _rj = _edge10(11, 0.003)
    _bx = np.linspace(0.298, -0.298, 15); _bj = _edge10(15, 0.003)
    _ly = np.linspace(0.208, -0.208, 11); _lj = _edge10(11, 0.007)
    _out10 = ([(float(x), -0.22+float(j)) for x, j in zip(_fx, _fj)]
              + [(0.31+float(j), float(y)) for y, j in zip(_ry, _rj)]
              + [(float(x), 0.22+float(j)) for x, j in zip(_bx, _bj)]
              + [(-0.31+float(j), float(y)) for y, j in zip(_ly, _lj)])
    _zt10 = _edge10(len(_out10), 0.0007)  # warped/bent edge height
    _nv10 = len(_out10)
    _verts10 = ([(x, y, 0.004+float(z)) for (x, y), z in zip(_out10, _zt10)]
                + [(0.0, 0.0, 0.004)]
                + [(x, y, -0.004) for x, y in _out10]
                + [(0.0, 0.0, -0.004)])
    _faces10 = []
    for _i10 in range(_nv10):
        _j10 = (_i10+1) % _nv10
        _faces10.append((_nv10, _i10, _j10))                       # top fan
        _faces10.append((_i10, _nv10+1+_i10, _nv10+1+_j10, _j10))  # side
        _faces10.append((2*_nv10+1, _nv10+1+_j10, _nv10+1+_i10))   # bottom
    _me10 = bpy.data.meshes.new("SteelPlateMesh")
    _me10.from_pydata(_verts10, [], _faces10); _me10.update()
    _uv10 = _me10.uv_layers.new(name="UV")
    for _lp10 in _me10.loops:
        _vx10, _vy10, _vz10 = _verts10[_lp10.vertex_index]
        _uv10.data[_lp10.index].uv = (_vx10/0.62+0.5, _vy10/0.44+0.5)
    _po10 = bpy.data.objects.new("SteelPlate", _me10)
    bpy.context.collection.objects.link(_po10)
    _po10.location = (0.10, 0.0, -0.004); _po10.rotation_euler.z = -0.038
    _me10.materials.append(plate_mat)
    _bev10 = _po10.modifiers.new("bev", 'BEVEL')
    _bev10.width = 0.0012; _bev10.segments = 2
    _bev10.limit_method = 'ANGLE'; _bev10.angle_limit = 0.6
    bpy.context.view_layer.objects.active = _po10
    try: bpy.ops.object.modifier_apply(modifier=_bev10.name)
    except Exception: pass
# ---------- v8 captured background plate (Poly Haven CC0 'workshop' HDRI,
# perspective-reprojected still; real wall/welder/bottle/jars, DOF-blurred) ----------
tool_mat = simple_mat("ToolSteelWorn", (0.038,0.040,0.044), 0.56, 0.90)
dark_tool = simple_mat("ToolDarkSteel", (0.045,0.047,0.05), 0.38, 0.92)
grip_mat = simple_mat("GripRed", (0.055, 0.014, 0.010), 0.62)
grip2_mat = simple_mat("GripBlack", (0.020, 0.020, 0.022), 0.72)
_hamwood = simple_mat("BrushWood", (0.20, 0.13, 0.07), 0.85)
def extrude_xz(name, pts, loc, thick, material, rotz=0.0):
    """Flat profile (x,z) extruded in y: wrench/plier silhouettes with real shape."""
    n = len(pts); verts = []
    for yy in (-thick/2, thick/2):
        verts += [(x, yy, z) for x, z in pts]
    faces = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, n+j, n+i))
    me = bpy.data.meshes.new(name+"Mesh"); me.from_pydata(verts, [], faces); me.update()
    # simple planar UVs so scratched-zinc texture lands on the faces
    uv = me.uv_layers.new(name="UV")
    for loop in me.loops:
        vx, vy, vz = verts[loop.vertex_index]
        uv.data[loop.index].uv = (vx*6.0+0.5, vz*6.0+0.5)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler.z = rotz
    if material: o.data.materials.append(material)
    bev = o.modifiers.new("bev", 'BEVEL'); bev.width = 0.0012; bev.segments = 2
    bpy.context.view_layer.objects.active = o
    try: bpy.ops.object.modifier_apply(modifier=bev.name)
    except Exception: pass
    return o

_plate_img = load_asset("plate.jpg", True)
if _plate_img is not None:
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0.06, 1.36, -0.06))
    _po = bpy.context.object; _po.name = "BgPlate"
    _po.dimensions = (2.55, 1.47, 0)
    _po.rotation_euler = (math.radians(82), 0, 0)
    _pm8, _N8, _L8 = mat("BgPlateMat")
    _em8 = _N8.new('ShaderNodeEmission'); _em8.inputs['Strength'].default_value = 0.66
    _t8 = tex_node(_N8, _L8, _plate_img)
    _tc8 = _N8.new('ShaderNodeTexCoord')
    _L8.new(_tc8.outputs['UV'], _t8.inputs['Vector'])
    _hs8 = _N8.new('ShaderNodeHueSaturation')
    _hs8.inputs['Saturation'].default_value = 0.70
    _hs8.inputs['Value'].default_value = 0.94
    _L8.new(_t8.outputs['Color'], _hs8.inputs['Color'])
    _L8.new(_hs8.outputs['Color'], _em8.inputs['Color'])
    _out8 = _N8["Material Output"]
    for _lk in list(_out8.inputs['Surface'].links): _L8.remove(_lk)
    _L8.new(_em8.outputs[0], _out8.inputs['Surface'])
    _po.data.materials.append(_pm8)
    _po.visible_shadow = False; _po.visible_diffuse = False
    _po.visible_glossy = False; _po.visible_transmission = False
    _po.visible_volume_scatter = False
# bench back-edge falloff: soft dark gradient strip so steel bench meets
# the plate without a hard CG seam line
_gw, _gh = 512, 256
_gy = np.linspace(0, 1, _gh, dtype=np.float32)[:, None]
_rngg9 = np.random.default_rng(5150)
_gnoise = blur(_rngg9.standard_normal((10, 36)).astype(np.float32), 1)
_gy19 = np.linspace(0, 9, _gh); _gx19 = np.linspace(0, 35, _gw)
_gy019 = np.floor(_gy19).astype(int); _gx019 = np.floor(_gx19).astype(int)
_gy119 = np.minimum(_gy019 + 1, 9); _gx119 = np.minimum(_gx019 + 1, 35)
_gfy19 = (_gy19 - _gy019); _gfx19 = (_gx19 - _gx019)
_gfy19 = (_gfy19 * _gfy19 * (3 - 2 * _gfy19)).astype(np.float32)
_gfx19 = (_gfx19 * _gfx19 * (3 - 2 * _gfx19)).astype(np.float32)
_gtop19 = _gnoise[_gy019][:, _gx019] * (1 - _gfx19) + _gnoise[_gy019][:, _gx119] * _gfx19
_gbot19 = _gnoise[_gy119][:, _gx019] * (1 - _gfx19) + _gnoise[_gy119][:, _gx119] * _gfx19
_gnoise = blur((_gtop19 * (1 - _gfy19[:, None]) + _gbot19 * _gfy19[:, None]).astype(np.float32), 6)  # iter19: no kron row banding
_grad_a = np.clip(np.clip((_gy - 0.16) / 0.84, 0, 1) ** 1.25
           * (0.35 + 1.00 * np.clip(_gnoise, -1, 1)) * 0.17, 0, 0.26)  # iter22: far bench not a flat sheet
_grad_col = (np.ones((_gh, _gw, 3), np.float32) * np.array([0.045, 0.039, 0.031], np.float32)
             * (0.72 + 0.55 * np.clip(_gnoise, -1, 1))[..., None]
             * np.array([1.06, 1.0, 0.92], np.float32))  # iter18 mottled warm
_grad_img = save_img("bench_grad", np.dstack([_grad_col, _grad_a.astype(np.float32)]))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.88, 0.0006))
_go = bpy.context.object; _go.name = "BenchBackGrad"; _go.dimensions = (2.6, 0.72, 0)
_gm8, _Ng8, _Lg8 = mat("BenchGradMat"); _bg8 = principled(_Ng8)
_tg8 = tex_node(_Ng8, _Lg8, _grad_img); _tcg8 = _Ng8.new('ShaderNodeTexCoord')
_Lg8.new(_tcg8.outputs['UV'], _tg8.inputs['Vector'])
_Lg8.new(_tg8.outputs['Color'], _bg8.inputs['Base Color'])
_Lg8.new(_tg8.outputs['Alpha'], _bg8.inputs['Alpha'])
_bg8.inputs['Roughness'].default_value = 0.95; _gm8.blend_method = 'BLEND'
_go.data.materials.append(_gm8); _go.visible_shadow = False
def contact_shadow(name, x, y, size, z=0.0004, img=None):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(x, y, z))
    o = bpy.context.object; o.name = name
    m2, N2, L2 = mat(name+"Mat"); b2 = principled(N2)
    t2 = tex_node(N2, L2, img if img is not None else disc_img)
    L2.new(t2.outputs['Color'], b2.inputs['Base Color'])
    L2.new(t2.outputs['Alpha'], b2.inputs['Alpha'])
    b2.inputs['Roughness'].default_value = 0.95
    m2.blend_method = 'BLEND'
    o.data.materials.append(m2)
    return o
# extra bench breakup: irregular oil stains, bright gouges, steel chips
_rng8 = np.random.default_rng(88)
for _i in range(7):
    _sx8, _sy8 = float(_rng8.uniform(-0.75, 0.75)), float(_rng8.uniform(-0.30, 0.42))
    if math.hypot(_sx8-0.105, _sy8-0.02) < 0.13: continue
    _st = contact_shadow("OilStain8", _sx8, _sy8, float(_rng8.uniform(0.07, 0.14)), z=0.00045, img=stain_img)
    _st.scale = (1.0, float(_rng8.uniform(0.45, 0.8)), 1.0)
    _st.rotation_euler.z = float(_rng8.uniform(0, 3.14))
_scr8 = simple_mat("GougeBright", (0.105, 0.10, 0.09), 0.68, 0.55)
for _i in range(16):
    _sx8, _sy8 = float(_rng8.uniform(-0.80, 0.80)), float(_rng8.uniform(-0.32, 0.45))
    if math.hypot(_sx8-0.105, _sy8-0.02) < 0.10: continue
    box("BenchGouge", (_sx8, _sy8, 0.0006),
        (float(_rng8.uniform(0.015, 0.09)), 0.0009, 0.0005), _scr8, bevel=0,
        rot=(0, 0, float(_rng8.uniform(-0.7, 0.7))))
for _i in range(22):
    _sx8, _sy8 = float(_rng8.uniform(-0.70, 0.75)), float(_rng8.uniform(-0.30, 0.38))
    if math.hypot(_sx8-0.105, _sy8-0.02) < 0.10: continue
    box("SteelChip", (_sx8, _sy8, 0.0012),
        (float(_rng8.uniform(0.004, 0.012)), float(_rng8.uniform(0.002, 0.005)), 0.0016),
        dark_tool, bevel=0.0004, rot=(0, 0, float(_rng8.uniform(0, 3.14))))

# iter15: bench midground breakup - low-contrast scuff streaks + stain
# patches behind the plate, sized (3-16cm) to survive f/1.8 DOF blur
_rngm15 = np.random.default_rng(1517)
_mid_mats15 = [simple_mat("MidScuffDark", (0.034, 0.029, 0.022), 0.92),
               simple_mat("MidScuffWarm", (0.062, 0.050, 0.036), 0.90),
               simple_mat("MidScuffPale", (0.082, 0.070, 0.054), 0.88)]  # iter20: bench-tone, not pale sticks
for _i15 in range(64):  # iter19: shorter/wider/diagonal, no seam streaks
    _sx15 = float(_rngm15.uniform(-0.72, 0.72)); _sy15 = float(_rngm15.uniform(0.20, 0.64))
    box("BenchMidScuff", (_sx15, _sy15, 0.00035),
        (float(_rngm15.uniform(0.025, 0.085)), float(_rngm15.uniform(0.004, 0.010)), 0.00025),  # iter20 flush
        _mid_mats15[int(_rngm15.integers(0, 3))], bevel=0,
        rot=(0, 0, float(_rngm15.choice([-1, 1]) * _rngm15.uniform(0.22, 0.95))))
for _i15 in range(14):
    _sx15 = float(_rngm15.uniform(-0.68, 0.68)); _sy15 = float(_rngm15.uniform(0.22, 0.60))
    _st15 = contact_shadow("BenchMidStain", _sx15, _sy15,
                           float(_rngm15.uniform(0.11, 0.21)), z=0.00042, img=stain_soft_img)  # iter27 smaller
    _st15.scale = (1.0, float(_rngm15.uniform(0.72, 0.95)), 1.0)  # iter27 rounder, less elongated
    _st15.rotation_euler.z = float(_rngm15.uniform(0, 3.14))
for _i15 in range(70):  # grit clusters, midground
    _sx15 = float(_rngm15.uniform(-0.70, 0.70)); _sy15 = float(_rngm15.uniform(0.20, 0.62))
    _sz15 = float(_rngm15.uniform(0.002, 0.0055))
    box("BenchMidGrit", (_sx15, _sy15, 0.0007),
        (_sz15, _sz15*float(_rngm15.uniform(0.5, 1.3)), 0.0012),
        _mid_mats15[int(_rngm15.integers(0, 3))], bevel=0.0003,
        rot=(0, 0, float(_rngm15.uniform(0, 3.14))))

# iter18: upper mid-left bench breakup - large scuffs/stains/grit in
# the zone the wash+DOF left flat (x -0.62..0.10, y 0.36..0.84),
# raised above BenchBackGrad (z 0.0006) so they are not washed out
_upper_mats21 = [simple_mat("UpperScuffDark", (0.042, 0.036, 0.027), 0.95),
                 simple_mat("UpperScuffWarm", (0.068, 0.056, 0.041), 0.93),
                 simple_mat("UpperScuffPale", (0.088, 0.075, 0.057), 0.92)]  # iter24 contrast compressed toward bench tone, like far zone
for _i18 in range(52):  # iter21: more/wider diagonal breakup, no seam streaks
    _sx18 = float(_rngm15.uniform(-0.68, 0.10)); _sy18 = float(_rngm15.uniform(0.34, 0.86))
    box("BenchUpperScuff", (_sx18, _sy18, 0.0008),
        (float(_rngm15.uniform(0.030, 0.09)), float(_rngm15.uniform(0.006, 0.015)), 0.00025),  # iter24 shorter/narrower, no shards
        _upper_mats21[int(_rngm15.integers(0, 3))], bevel=0,
        rot=(0, 0, float(_rngm15.choice([-1, 1]) * _rngm15.uniform(0.25, 0.95))))
for _i18 in range(16):  # iter21: more/bigger DOF-scale stains upper-left
    _sx18 = float(_rngm15.uniform(-0.66, 0.08)); _sy18 = float(_rngm15.uniform(0.36, 0.84))
    _st18 = contact_shadow("BenchUpperStain", _sx18, _sy18,
                           float(_rngm15.uniform(0.12, 0.24)), z=0.00075, img=stain_soft_img)  # iter27 smaller
    _st18.scale = (1.0, float(_rngm15.uniform(0.72, 0.95)), 1.0)  # iter27 rounder, less elongated
    _st18.rotation_euler.z = float(_rngm15.uniform(0, 3.14))
for _i18 in range(42):
    _sx18 = float(_rngm15.uniform(-0.62, 0.10)); _sy18 = float(_rngm15.uniform(0.36, 0.84))
    _sz18 = float(_rngm15.uniform(0.0025, 0.006))  # iter24
    box("BenchUpperGrit", (_sx18, _sy18, 0.0011),
        (_sz18, _sz18*float(_rngm15.uniform(0.5, 1.3)), 0.0012),
        _mid_mats15[int(_rngm15.integers(0, 3))], bevel=0.0003,
        rot=(0, 0, float(_rngm15.uniform(0, 3.14))))

# iter22 far bench, iter23 contrast-compressed: distance+DOF must lower
# contrast, full-contrast rectangles read as shards/camo. Far mats sit
# close to bench tone; fewer/shorter scuffs, smaller stains/grit.
_far_mats23 = [simple_mat("FarScuffDark", (0.048, 0.041, 0.032), 0.95),
               simple_mat("FarScuffWarm", (0.072, 0.060, 0.045), 0.93),
               simple_mat("FarScuffPale", (0.090, 0.077, 0.059), 0.92)]
for _i22 in range(18):
    _sx22 = float(_rngm15.uniform(-0.92, 0.02)); _sy22 = float(_rngm15.uniform(0.82, 1.12))
    box("BenchFarScuff", (_sx22, _sy22, 0.0009),
        (float(_rngm15.uniform(0.05, 0.13)), float(_rngm15.uniform(0.010, 0.022)), 0.00025),
        _far_mats23[int(_rngm15.integers(0, 3))], bevel=0,
        rot=(0, 0, float(_rngm15.choice([-1, 1]) * _rngm15.uniform(0.25, 0.95))))
for _i22 in range(14):
    _sx22 = float(_rngm15.uniform(-0.90, 0.0)); _sy22 = float(_rngm15.uniform(0.84, 1.12))
    _st22 = contact_shadow("BenchFarStain", _sx22, _sy22,
                           float(_rngm15.uniform(0.22, 0.42)), z=0.00085, img=stain_img)
    _st22.scale = (1.0, float(_rngm15.uniform(0.4, 0.7)), 1.0)
    _st22.rotation_euler.z = float(_rngm15.uniform(0, 3.14))
for _i22 in range(18):
    _sx22 = float(_rngm15.uniform(-0.90, 0.02)); _sy22 = float(_rngm15.uniform(0.82, 1.14))
    _sz22 = float(_rngm15.uniform(0.005, 0.010))
    box("BenchFarGrit", (_sx22, _sy22, 0.0012),
        (_sz22, _sz22*float(_rngm15.uniform(0.5, 1.3)), 0.0014),
        _far_mats23[int(_rngm15.integers(0, 3))], bevel=0.0004,
        rot=(0, 0, float(_rngm15.uniform(0, 3.14))))

# v9 bench-back shapes: low, dark, far back, edges only (iter1 clutter
# read as clean CG blocks; extended bench + irregular falloff hide seam)
_rngc9 = np.random.default_rng(777)
_clut_mats9 = [darksteel, grip2_mat, simple_mat("ClutCard", (0.07, 0.055, 0.038), 0.96),
               simple_mat("ClutRust", (0.065, 0.04, 0.026), 0.9)]
for _cx9, _w9, _h9, _y9 in ((-0.92,0.20,0.075,1.02),(-0.66,0.13,0.05,0.96),
                            (0.68,0.16,0.06,1.0),(0.92,0.22,0.09,1.05),
                            (-0.44,0.10,0.035,1.08),(0.46,0.11,0.04,1.09)):
    _m9 = _clut_mats9[int(_rngc9.integers(0, len(_clut_mats9)))]
    if True:  # iter7: round cans only
        cyl("BackClutter", (_cx9, _y9, _h9 / 2), _w9 / 2, _h9, _m9, verts=24, bevel=0.002)
    else:
        box("BackClutter", (_cx9, _y9, _h9 / 2), (_w9, 0.10, _h9), _m9, bevel=0.003,
            rot=(0, 0, float(_rngc9.uniform(-0.07, 0.07))))
# iter6 plate surface-life decal: fine scratches, arc scuffs, speckle and
# irregular stain breakup (alpha mostly 0; no flat grime ovals, no pattern)
_rngp6 = np.random.default_rng(2027)
_PW6, _PH6 = 1600, 1120
_pdec = np.zeros((_PH6, _PW6, 4), np.float32)
for _ in range(950):  # thin scratches, mostly along bench direction
    _x, _y = int(_rngp6.integers(0, _PW6)), int(_rngp6.integers(0, _PH6))
    _ln = int(_rngp6.integers(18, 330)); _ang = float(_rngp6.normal(0, 0.16)) + float(_rngp6.choice([0,0,0,0.6,-0.5,1.2]))
    _bright = _rngp6.random() < 0.58
    _col = np.array([0.22,0.21,0.20,1.0], np.float32) if _bright else np.array([0.015,0.015,0.014,1.0], np.float32)
    _a = float(_rngp6.uniform(0.06, 0.17))
    for _s6 in range(_ln):
        _xx, _yy = int(_x + _s6*math.cos(_ang)), int(_y + _s6*math.sin(_ang)*0.72)
        if 0 <= _xx < _PW6 and 0 <= _yy < _PH6:
            _f = _a * (1 - 0.55*_s6/_ln)
            _pdec[_yy, _xx, :3] = _pdec[_yy, _xx, :3]*(1-_f) + _col[:3]*_f
            _pdec[_yy, _xx, 3] = max(_pdec[_yy, _xx, 3], _f)
for _ in range(150):  # arc scuffs from parts dragged/turned on the plate
    _cx, _cy = float(_rngp6.uniform(0, _PW6)), float(_rngp6.uniform(0, _PH6))
    _rad = float(_rngp6.uniform(40, 420)); _a0 = float(_rngp6.uniform(0, 6.28))
    _span = float(_rngp6.uniform(0.2, 1.1)) * float(_rngp6.choice([1,-1]))
    _bright = _rngp6.random() < 0.7; _a = float(_rngp6.uniform(0.06, 0.15))
    _col = np.array([0.24,0.23,0.22], np.float32) if _bright else np.array([0.02,0.02,0.02], np.float32)
    _steps = max(16, int(abs(_span)*_rad))
    for _k in range(_steps):
        _t = _k/_steps; _ang = _a0 + _span*_t
        _xx, _yy = int(_cx + _rad*math.cos(_ang)), int(_cy + _rad*math.sin(_ang)*0.72)
        if 0 <= _xx < _PW6 and 0 <= _yy < _PH6:
            _f = _a * math.sin(math.pi*_t)**0.7
            _pdec[_yy, _xx, :3] = _pdec[_yy, _xx, :3]*(1-_f) + _col*_f
            _pdec[_yy, _xx, 3] = max(_pdec[_yy, _xx, 3], _f)
_sp6 = _rngp6.random((_PH6, _PW6))
_speck6 = ((_sp6 > 0.9982).astype(np.float32) - (_sp6 < 0.0016).astype(np.float32))
_speck6 = blur(_speck6, 1)
_pdec[..., :3] += np.clip(_speck6, 0, 1)[..., None]*0.08
_pdec[..., 3] = np.maximum(_pdec[..., 3], np.abs(_speck6)*0.25)
_stain6 = blur(_rngp6.standard_normal((28, 40)).astype(np.float32), 2)
_stain6 = np.kron(_stain6, np.ones((_PH6//28+1, _PW6//40+1), np.float32))[:_PH6, :_PW6]
_stain6 = np.clip((blur(_stain6, 18) - 0.25) * 0.55, 0, 0.16)  # irregular, broken edges
_pdec[..., :3] = _pdec[..., :3]*(1-_stain6[..., None]) + np.array([0.03,0.026,0.02], np.float32)*_stain6[..., None]
_pdec[..., 3] = np.maximum(_pdec[..., 3], _stain6)
plate_decal_img = save_img("plate_decal", np.clip(_pdec, 0, 1))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0.10, -0.01, 0.00022))
_pdo = bpy.context.object; _pdo.name = "PlateDecal"; _pdo.dimensions = (0.70, 0.52, 0)
_pdo.rotation_euler.z = -0.038
_pdm, _pN, _pL = mat("PlateDecalMat"); _pb = principled(_pN)
_pt = tex_node(_pN, _pL, plate_decal_img); _ptc = _pN.new('ShaderNodeTexCoord')
_pL.new(_ptc.outputs['UV'], _pt.inputs['Vector'])
_pL.new(_pt.outputs['Color'], _pb.inputs['Base Color'])
_pL.new(_pt.outputs['Alpha'], _pb.inputs['Alpha'])
_pb.inputs['Roughness'].default_value = 0.62; _pb.inputs['Metallic'].default_value = 0.35
_pdm.blend_method = 'BLEND'; _pdo.data.materials.append(_pdm); _pdo.visible_shadow = False

# v9 plate rub streaks only (grime decals read as flat ovals, removed iter2)
_rngd9 = np.random.default_rng(31337)
_rub_mat9 = simple_mat("PlateRub", (0.085, 0.082, 0.08), 0.58, 0.65)
for _i9 in range(9):
    _dx9 = float(_rngd9.uniform(-0.18, 0.38)); _dy9 = float(_rngd9.uniform(-0.19, 0.19))
    if math.hypot(_dx9 - 0.105, _dy9 - 0.02) < 0.09:
        continue
    box("PlateRubStreak", (_dx9, _dy9, 0.0007),
        (float(_rngd9.uniform(0.02, 0.07)), 0.0013, 0.0005), _rub_mat9, bevel=0,
        rot=(0, 0, float(_rngd9.uniform(-0.8, 0.8))))

# iter9: grit/dust + grime streaks straddling plate front edge so the
# straight manufactured line is broken by use, not drawn clean
_rnge9 = np.random.default_rng(909)
_edge_mats9 = [darksteel, simple_mat("EdgeRust", (0.052, 0.036, 0.025), 0.95),
               simple_mat("EdgeDust", (0.08, 0.068, 0.052), 1.0),
               simple_mat("EdgeGrime", (0.030, 0.026, 0.020), 0.92)]
for _i9 in range(70):
    _lx9 = float(_rnge9.uniform(-0.305, 0.305))
    _off9 = float(_rnge9.normal(0, 0.0095))          # across the edge line
    _ly9 = -0.22 + _off9
    _ca9, _sa9 = math.cos(-0.038), math.sin(-0.038)
    _wx9 = 0.10 + _lx9*_ca9 - _ly9*_sa9
    _wy9 = _lx9*_sa9 + _ly9*_ca9
    _sz9 = float(_rnge9.uniform(0.0012, 0.0032))
    box("PlateEdgeGrit", (_wx9, _wy9, 0.0006),
        (_sz9, _sz9*float(_rnge9.uniform(0.5, 1.4)), 0.0011),
        _edge_mats9[int(_rnge9.integers(0, len(_edge_mats9)))], bevel=0.0003,
        rot=(0, 0, float(_rnge9.uniform(0, 3.14))))
for _i9 in range(72):  # iter10: same grit straddling the LEFT edge
    _ly9 = float(_rnge9.uniform(-0.205, 0.205))
    _lx9 = -0.31 + float(_rnge9.normal(0, 0.0095))
    _ca9, _sa9 = math.cos(-0.038), math.sin(-0.038)
    _wx9 = 0.10 + _lx9*_ca9 - _ly9*_sa9
    _wy9 = _lx9*_sa9 + _ly9*_ca9
    _sz9 = float(_rnge9.uniform(0.0012, 0.0032))
    box("PlateEdgeGritL", (_wx9, _wy9, 0.0006),
        (_sz9, _sz9*float(_rnge9.uniform(0.5, 1.4)), 0.0011),
        _edge_mats9[int(_rnge9.integers(0, len(_edge_mats9)))], bevel=0.0003,
        rot=(0, 0, float(_rnge9.uniform(0, 3.14))))
for _i9 in range(11):  # grime streaks crossing the left edge
    _ly9 = float(_rnge9.uniform(-0.19, 0.19)); _lx9 = -0.31
    _ca9, _sa9 = math.cos(-0.038), math.sin(-0.038)
    _wx9 = 0.10 + _lx9*_ca9 - _ly9*_sa9
    _wy9 = _lx9*_sa9 + _ly9*_ca9
    box("PlateEdgeStreakL", (_wx9, _wy9, 0.00045),
        (float(_rnge9.uniform(0.02, 0.055)), float(_rnge9.uniform(0.0015, 0.0035)), 0.0007),
        _edge_mats9[3], bevel=0, rot=(0, 0, -0.038 + float(_rnge9.normal(0, 0.35))))
for _i9 in range(16):  # dragged grime streaks crossing the edge
    _lx9 = float(_rnge9.uniform(-0.29, 0.29)); _ly9 = -0.22
    _ca9, _sa9 = math.cos(-0.038), math.sin(-0.038)
    _wx9 = 0.10 + _lx9*_ca9 - _ly9*_sa9
    _wy9 = _lx9*_sa9 + _ly9*_ca9
    box("PlateEdgeStreak", (_wx9, _wy9, 0.00045),
        (float(_rnge9.uniform(0.0015, 0.0035)), float(_rnge9.uniform(0.02, 0.055)), 0.0007),
        _edge_mats9[3], bevel=0, rot=(0, 0, -0.038 + float(_rnge9.normal(0, 0.35))))

# iter13: grime transition wash straddling plate LEFT edge - bench tone
# darkens gradually into the plate so no tonal step line reads; alpha peak
# at the edge, noise-broken along its length, fades both sides
_rngw13 = np.random.default_rng(1314)
_WW13, _WH13 = 256, 1024
_wu13 = np.linspace(0, 1, _WW13, dtype=np.float32)[None, :]
_wprof13 = np.where(_wu13 < 0.8, np.exp(-((_wu13-0.8)/0.42)**2), np.exp(-((_wu13-0.8)/0.14)**2))
_wn13 = blur(_rngw13.standard_normal((64, 16)).astype(np.float32), 2)
_wn13 = np.kron(_wn13, np.ones((_WH13//64+1, _WW13//16+1), np.float32))[:_WH13, :_WW13]
_wn13 = blur(_wn13, 7)
_wash_a13 = (_wprof13 * np.clip(0.62+0.62*_wn13, 0.08, 1.0) * 0.58).astype(np.float32)
_wash_col13 = np.ones((_WH13, _WW13, 3), np.float32)*np.array([0.050, 0.040, 0.028], np.float32)
wash_img = save_img("plate_wash13", np.dstack([_wash_col13, _wash_a13]))
bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.258, 0.0136, 0.00035))
_wo13 = bpy.context.object; _wo13.name = "PlateLeftWash"; _wo13.dimensions = (0.16, 0.46, 0)
_wo13.rotation_euler.z = -0.038
_wm13, _wN13, _wL13 = mat("PlateWashMat"); _wb13 = principled(_wN13)
_wt13 = tex_node(_wN13, _wL13, wash_img); _wtc13 = _wN13.new('ShaderNodeTexCoord')
_wL13.new(_wtc13.outputs['UV'], _wt13.inputs['Vector'])
_wL13.new(_wt13.outputs['Color'], _wb13.inputs['Base Color'])
_wL13.new(_wt13.outputs['Alpha'], _wb13.inputs['Alpha'])
_wb13.inputs['Roughness'].default_value = 0.95; _wm13.blend_method = 'BLEND'
_wo13.data.materials.append(_wm13); _wo13.visible_shadow = False

# ---------- bench-back cans: printed labels, dents, rust, drips, rims ----------
def label_mat(name, base, stripe, accent):
    W2, H2 = 1024, 512
    img = np.ones((H2, W2, 3), np.float32)*np.array(base, np.float32)
    img += (0.025*np.random.randn(H2, W2, 1)).astype(np.float32)
    img[58:98, :] = np.array(stripe, np.float32)                  # top band
    img[408:434, :] = np.array(stripe, np.float32)                 # bottom band
    img[150:235, 90:560] = np.array(accent, np.float32)            # brand block
    for _r in range(165, 225, 20):                                 # brand text lines
        _x = 115
        while _x < 500:
            _ln = int(np.random.randint(22, 70))
            img[_r:_r+9, _x:_x+_ln] *= 0.16
            _x += _ln + 14
    for _r in range(262, 385, 26):                                 # small print
        _x = 95
        while _x < 640:
            _ln = int(np.random.randint(16, 58))
            img[_r:_r+6, _x:_x+_ln] *= 0.32
            _x += _ln + 11
    _x = 720                                                       # barcode
    while _x < 935:
        _bw = int(np.random.randint(2, 9))
        img[250:390, _x:_x+_bw] *= 0.10
        _x += _bw + int(np.random.randint(2, 8))
    img[150:235, 700:940] = np.array(stripe, np.float32)*0.85      # hazard square
    img[168:218, 745:895] *= 0.25
    for _ in range(46):                                            # rust weep streaks
        _x = int(np.random.randint(0, W2)); _y = int(np.random.randint(0, 200))
        _ln = int(np.random.randint(40, 300)); _w = int(np.random.randint(2, 9))
        img[_y:min(H2,_y+_ln), _x:_x+_w] = img[_y:min(H2,_y+_ln), _x:_x+_w]*0.45 \
            + np.array([0.30,0.15,0.06], np.float32)*0.55
    for _ in range(90):                                            # scratches / scuffs
        _x, _y = int(np.random.randint(0,W2)), int(np.random.randint(0,H2))
        _ln = int(np.random.randint(10, 130))
        img[_y, _x:min(W2,_x+_ln)] = img[_y, _x:min(W2,_x+_ln)]*0.5 + 0.42
    for _ in range(14):                                            # paint/oil drips over label
        _x = int(np.random.randint(0, W2)); _ln = int(np.random.randint(50, 220))
        img[0:_ln, _x:_x+7] = img[0:_ln, _x:_x+7]*0.35 + np.array(stripe, np.float32)*0.65
    _grime = blur(np.random.randn(32, 64).astype(np.float32), 2)
    _grime = np.kron(_grime, np.ones((H2//32, W2//64), np.float32))[:H2, :W2]
    _grime = blur(_grime, 12)
    img *= (0.72 + 0.20*np.clip(_grime, -1, 1))[..., None]     # aged, faded print
    img = img*0.82 + np.array([0.30,0.27,0.22], np.float32)*0.18
    limg = save_img(name+"_img", np.clip(img, 0, 1))
    m2, N2, L2 = mat(name); b2 = principled(N2)
    t2 = tex_node(N2, L2, limg); tc2 = N2.new('ShaderNodeTexCoord')
    L2.new(tc2.outputs['UV'], t2.inputs['Vector'])
    L2.new(t2.outputs['Color'], b2.inputs['Base Color'])
    nz = N2.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 38
    nz.inputs['Detail'].default_value = 5
    L2.new(tc2.outputs['UV'], nz.inputs['Vector'])
    ramp = N2.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.34,0.34,0.34,1)
    ramp.color_ramp.elements[1].color = (0.82,0.82,0.82,1)
    L2.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    L2.new(ramp.outputs['Color'], b2.inputs['Roughness'])
    bp = N2.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5
    bp.inputs['Distance'].default_value = 0.0006
    L2.new(nz.outputs['Fac'], bp.inputs['Height']); L2.new(bp.outputs['Normal'], b2.inputs['Normal'])
    b2.inputs['Metallic'].default_value = 0.25
    return m2

def contact_shadow(name, x, y, size, z=0.0004, img=None):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(x, y, z))
    o = bpy.context.object; o.name = name
    m2, N2, L2 = mat(name+"Mat"); b2 = principled(N2)
    t2 = tex_node(N2, L2, img if img is not None else disc_img)
    L2.new(t2.outputs['Color'], b2.inputs['Base Color'])
    L2.new(t2.outputs['Alpha'], b2.inputs['Alpha'])
    b2.inputs['Roughness'].default_value = 0.95
    m2.blend_method = 'BLEND'
    o.data.materials.append(m2)
    return o

def bench_can(x, y, r, h, lab, lid=True, dent=0.0016, brush=False):
    contact_shadow("CanAO", x+0.006, y-0.004, r*3.1)
    body = cyl("BenchCan", (x, y, h/2), r, h, lab, verts=48, bevel=0.0012)
    _rngd = np.random.default_rng(int(abs(x)*1000)+7)
    for v in body.data.vertices:                                   # dents + slight bulge
        th = math.atan2(v.co.y, v.co.x)
        d = dent*math.sin(3*th+1.7)*math.sin(math.pi*min(1.0, max(0.0, v.co.z/h+0.5)))
        d += dent*0.7*math.exp(-((th-2.2)**2)/0.08)*math.exp(-((v.co.z/h)**2)/0.05)
        rr = math.hypot(v.co.x, v.co.y)
        if rr > 1e-6:
            v.co.x *= (rr+d)/rr; v.co.y *= (rr+d)/rr
    body.rotation_euler.z = float(_rngd.uniform(0, 6.28))
    for zz, nm in ((h-0.004, "CanRimT"), (0.005, "CanRimB")):      # rolled rims
        bpy.ops.mesh.primitive_torus_add(major_radius=r-0.0015, minor_radius=0.0028,
            major_segments=44, minor_segments=8, location=(x, y, zz))
        o = bpy.context.object; o.name = nm; o.data.materials.append(dark_tool)
    if lid:
        cyl("CanLid", (x, y, h+0.002), r*0.94, 0.005, dark_tool, verts=44, bevel=0.001)
        bpy.ops.mesh.primitive_torus_add(major_radius=r*0.62, minor_radius=0.0016,
            major_segments=40, minor_segments=6, location=(x, y, h+0.005))
        o = bpy.context.object; o.name = "CanLidRing"; o.data.materials.append(dark_tool)
    else:                                                          # open can, dark contents
        cyl("CanContents", (x, y, h-0.012), r*0.92, 0.004,
            simple_mat("CanOilTop", (0.012,0.010,0.008), 0.08), verts=40, bevel=0)
        if brush:                                                  # brush resting in the can
            cyl("BrushHandle", (x+0.018, y-0.006, h+0.055), 0.007, 0.15, _hamwood,
                verts=14, rot=(0.32, -0.22, 0))
            box("BrushFerrule", (x+0.004, y-0.002, h-0.005), (0.034, 0.010, 0.030),
                zinc_mat, bevel=0.002, rot=(0.32,-0.22,0))
    return body

# v8 real label artwork (assets-src/can_label.jpg, printed spec/barcode/hazard)
def real_label_mat():
    img = load_asset("can_label.jpg", True)
    if img is None:
        return label_mat("CanLabelFallback", (0.58,0.55,0.50), (0.34,0.10,0.08), (0.66,0.62,0.55))
    m2, N2, L2 = mat("CanLabelReal"); b2 = principled(N2)
    t2 = tex_node(N2, L2, img); tc2 = N2.new('ShaderNodeTexCoord')
    L2.new(tc2.outputs['UV'], t2.inputs['Vector'])
    L2.new(t2.outputs['Color'], b2.inputs['Base Color'])
    nz = N2.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 42
    nz.inputs['Detail'].default_value = 5
    L2.new(tc2.outputs['UV'], nz.inputs['Vector'])
    ramp = N2.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.30,0.30,0.30,1)
    ramp.color_ramp.elements[1].color = (0.78,0.78,0.78,1)
    L2.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    L2.new(ramp.outputs['Color'], b2.inputs['Roughness'])
    bp = N2.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.45
    bp.inputs['Distance'].default_value = 0.0005
    L2.new(nz.outputs['Fac'], bp.inputs['Height']); L2.new(bp.outputs['Normal'], b2.inputs['Normal'])
    b2.inputs['Metallic'].default_value = 0.18
    return m2
_can_real = real_label_mat()
# foreground can, left edge cropped, slightly OOF (lens depth cue)
_fg_can = bench_can(-0.262, -0.27, 0.046, 0.148, _can_real, lid=True, dent=0.0012)
_fg_can.rotation_euler.z = 2.30   # TORQUE front panel toward camera
# back-left can on bench against plate, DOF-soft
_bk_can = bench_can(-0.355, 0.40, 0.040, 0.128, _can_real, lid=False, dent=0.0020)
_bk_can.rotation_euler.z = 2.45

# ---------- THE SPRING (hero) ----------
R = 0.066; WIRE = 0.0102; TURNS = 7.25; H = 0.315
SX, SY = 0.105, 0.02   # hero right of centre
# pitch profile: closed ends
NSEG = 1400
thetas = np.linspace(0, TURNS*2*math.pi, NSEG) + 0.30  # iter10 phase: top tip behind coil centre, not back-left silhouette
turn = (thetas-0.30)/(2*math.pi)
def pitch_factor(t):
    # 1 = closed (pitch=wire dia), active ~2.55
    end = 0.85
    if t < end: f = 1.0 + 0.12*(t/end)
    elif t < end+0.75: f = 1.12 + (2.55-1.12)*((t-end)/0.75)**1.4
    elif t > TURNS-end: f = 1.0 + 0.12*((TURNS-t)/end)
    elif t > TURNS-end-0.75: f = 1.12 + (2.55-1.12)*(((TURNS-end)-t)/0.75)**1.4
    else: f = 2.55
    return f
dz = np.array([pitch_factor(t) for t in turn]) * (2*WIRE) / (2*math.pi)  # per radian
zs = np.cumsum(dz) * (thetas[1]-thetas[0])
zs = zs / zs[-1] * (H - 2*WIRE) + WIRE - 0.0022  # end coils sit 2.2mm into the ground planes
zs = zs - 0.0045*np.exp(-turn/0.55) + 0.0045*np.exp(-(TURNS-turn)/0.55)  # end coils pressed into ground planes: wide flat, not a tangent touch
zs = zs - 0.0072*np.clip((turn-(TURNS-0.55))/0.55, 0, 1)**2  # iter10: top tip droops onto coil below, below top clamp plane
# slight real imperfection: radius breathing + axis wander
rr = R + 0.0011*np.sin(turn*2*math.pi*0.7+1.3) + 0.0006*np.sin(turn*9.0) + 0.0004*np.sin(turn*23.0+0.7)
rr = rr - 0.0075*np.clip((turn-(TURNS-0.38))/0.38, 0, 1)**2  # iter10: tip pulls in behind top coil diameter
cx = SX + 0.0018*np.sin(zs/H*math.pi) + 0.0016*(zs/H)  # slight lean, used spring
centers = np.stack([cx + rr*np.cos(thetas), SY + rr*np.sin(thetas), zs], 1)
# frames
tang = np.gradient(centers, axis=0); tang /= np.linalg.norm(tang, axis=1, keepdims=True)
radial = np.stack([np.cos(thetas), np.sin(thetas), np.zeros_like(thetas)], 1)
binorm = np.cross(tang, radial); binorm /= np.linalg.norm(binorm, axis=1, keepdims=True)
norm2 = np.cross(binorm, tang)
SIDES = 40
verts = []; uvs = []
lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(centers, axis=0), axis=1))])
# v9 worn-wire geometry: along-length waviness + circumferential lobing +
# localised dents (0.1-0.3mm on 20.4mm wire) so no perfect tube highlight
_rngw9 = np.random.default_rng(4242)
_ii9 = np.arange(NSEG, dtype=np.float32)
_along9 = np.zeros(NSEG, np.float32)
for _wl9, _amp9 in ((3.0, 0.00010), (5.0, 0.00014), (9.0, 0.00017), (16.0, 0.00014), (31.0, 0.00010)):
    _along9 += _amp9 * np.sin(2 * math.pi * _ii9 / _wl9 + float(_rngw9.uniform(0, 6.28)))
_lobe_amp9 = 0.00014 * (0.55 + 0.45 * np.sin(2 * math.pi * _ii9 / 173.0 + 1.1))
_lobe_ph9 = 2 * math.pi * _ii9 / 211.0 + 0.7 * np.sin(2 * math.pi * _ii9 / 67.0)
_dent9 = np.zeros((NSEG, SIDES), np.float32)
for _ in range(30):
    _ci9 = int(_rngw9.integers(70, NSEG - 70)); _ca9 = float(_rngw9.uniform(0, 2 * math.pi))
    _dep9 = float(_rngw9.uniform(0.00030, 0.00060))
    _si9 = float(_rngw9.uniform(3.5, 9.0)); _sa9 = float(_rngw9.uniform(0.45, 0.95))
    _di9 = (_ii9 - _ci9) / _si9
    _da9 = np.array([min(abs(j / SIDES * 2 * math.pi - _ca9),
                           2 * math.pi - abs(j / SIDES * 2 * math.pi - _ca9)) for j in range(SIDES)],
                    np.float32) / _sa9
    _dent9 -= _dep9 * np.exp(-(_di9 ** 2))[:, None] * np.exp(-(_da9 ** 2))[None, :]
for i in range(NSEG):
    for j in range(SIDES):
        a = j/SIDES*2*math.pi
        _sb = min(1.0, i/26.0); _st = min(1.0, (NSEG-1-i)/34.0)
        _s = min(_sb, _st); _ss = _s*_s*(3-2*_s)
        _sst = _st*_st*(3-2*_st)  # iter10: top tip tapers thinner than bottom
        taper_r = 0.97 + 0.03*_ss - 0.10*(1-_sst) if i > NSEG//2 else 0.97 + 0.03*_ss
        taper_v = (0.34 + 0.66*_sst) if i > NSEG//2 else (0.56 + 0.44*_ss)
        _disp9 = (_along9[i] + _lobe_amp9[i] * math.cos(3 * a + _lobe_ph9[i])
                  + 0.6 * _lobe_amp9[i] * math.cos(5 * a - 1.3 * _lobe_ph9[i])
                  + _dent9[i, j]) * _ss
        off = (WIRE + _disp9)*(math.cos(a)*taper_r*radial[i] + math.sin(a)*taper_v*binorm[i])
        p = centers[i] + off
        # closed+ground ends: smooth clamp to flat faces ON the bench (z=0.12mm) and top plane
        z = p[2]
        z = 0.5*((z+0.00005) + math.sqrt((z-0.00005)**2 + 8e-8))
        top = H - 0.0052
        z = 0.5*((z+top) - math.sqrt((z-top)**2 + 8e-8))
        verts.append((p[0], p[1], z))
        uvs.append((lengths[i]*2.4, j/SIDES))
faces = []
for i in range(NSEG-1):
    for j in range(SIDES):
        a = i*SIDES+j; b = i*SIDES+(j+1)%SIDES; c = (i+1)*SIDES+(j+1)%SIDES; d = (i+1)*SIDES+j
        faces.append((a, b, c, d))
# end caps (fan to centre, slightly inset)
for end_i, flip in ((0, True), (NSEG-1, False)):
    ci = len(verts)
    c = centers[end_i] + tang[end_i]*WIRE*0.05*(1 if end_i == 0 else -1)  # near-flush ground face (was recessed dark cone)
    verts.append(tuple(c)); uvs.append((lengths[end_i]*2.4, 0.5))
    for j in range(SIDES):
        a = end_i*SIDES+j; b = end_i*SIDES+(j+1)%SIDES
        faces.append((ci, b, a) if flip else (ci, a, b))
mesh = bpy.data.meshes.new("SpringMesh")
mesh.from_pydata(verts, [], faces); mesh.update()
uv_layer = mesh.uv_layers.new(name="UV")
for loop in mesh.loops:
    uv_layer.data[loop.index].uv = uvs[loop.vertex_index]
spring = bpy.data.objects.new("CompressionSpring", mesh)
bpy.context.collection.objects.link(spring)
spring.data.materials.append(spring_mat)
spring.data.materials.append(ground_mat)  # v10 slot 1: ground end faces
spring.data.materials.append(cap_mat)     # v11 slot 2: end caps, grinding bump
for p in mesh.polygons: p.use_smooth = True
# v10: polygons in the last ~0.3 turn whose outward side faces the ground
# plane (top end: sin(a)>0.62, bottom end: sin(a)<-0.68; ranges kept short
# so the material boundary stays at the back, off the front arc) + caps get the
# grinding-ring material, with UV remapped to (axis radius, angle)
_nquad = (NSEG-1)*SIDES
for pi, p in enumerate(mesh.polygons):
    if pi < _nquad:
        i, j = pi//SIDES, pi % SIDES
        s_a = math.sin((j+0.5)/SIDES*2*math.pi)
        is_ground = (i < 55 and s_a < -0.68) or (i > NSEG-71 and s_a > 0.62)
    else:
        is_ground = True  # recessed cut caps are ground faces too
    if is_ground:
        p.material_index = 1 if pi < _nquad else 2  # v11: caps get grinding-bump material
        for li in p.loop_indices:
            vx, vy, vz = verts[mesh.loops[li].vertex_index]
            r_ax = math.hypot(vx-SX, vy-SY)
            th = math.atan2(vy-SY, vx-SX)
            uv_layer.data[li].uv = ((r_ax-0.042)*16.0, th/(2*math.pi)+0.5)

# yellow paint band around wire (colour-code stripe, follows the coil)
idx = int(3.05/TURNS*(NSEG-1))
best = min(range(idx-160, idx+160), key=lambda i: abs(math.sin(thetas[i])+1) + abs(i-idx)*0.002)
bverts=[]; bfaces=[]; buvs=[]
ROWS = 21; HALF = 3.4  # ~14mm wide band, interpolated along the coil
_rngb7 = np.random.default_rng(707)
def _ragged7(amp=0.20, passes=2):
    _r = _rngb7.standard_normal(SIDES).astype(np.float32)
    for _ in range(passes):
        _r = (_r + np.roll(_r, 1) + np.roll(_r, -1)) / 3.0
    _r = _r / (np.abs(_r).max() + 1e-6) * amp
    _r[int(_rngb7.integers(0, SIDES))] += 0.38  # one paint drip run
    _r[int(_rngb7.integers(0, SIDES))] -= 0.30  # one worn notch
    return [float(x) for x in _r]
jit0 = _ragged7(0.20, 2); jit1 = _ragged7(0.42, 1)  # iter9: right edge rougher
# front-facing arc is j~13-27 (j=20 faces camera): worn notches + drip there
jit1[14] -= 0.30; jit1[17] -= 0.55; jit1[21] += 0.30; jit1[24] -= 0.42
_thick7 = _rngb7.random((ROWS, SIDES)).astype(np.float32)
_thick7 = (_thick7 + np.roll(_thick7, 1, axis=1) + np.roll(_thick7, -1, axis=1)) / 3.0
for ri in range(ROWS):
    t = -1.0 + 2.0*ri/(ROWS-1)
    for j in range(SIDES):
        a = j/SIDES*2*math.pi + math.pi  # UV seam on the inward face, hidden
        fi = best + t*HALF*(1.0 + (jit0[j] if t < 0 else jit1[j]))
        i0 = int(math.floor(fi)); fr = fi - i0
        c = centers[i0]*(1-fr) + centers[i0+1]*fr
        rd = radial[i0]*(1-fr) + radial[i0+1]*fr
        bn = binorm[i0]*(1-fr) + binorm[i0+1]*fr
        thick = WIRE + 0.00040*math.sqrt(max(0.0, 1-t*t))*(0.55+0.75*float(_thick7[ri, j])) + 0.00007*float(_thick7[ri, j]) + 0.00022*(float(_thick7[ri, j])-0.5)*abs(t)**3
        p = c + thick*(math.cos(a)*rd + math.sin(a)*bn)
        bverts.append(tuple(p)); buvs.append(((t+1)/2, j/SIDES))
for i in range(ROWS-1):
    for j in range(SIDES):
        a=i*SIDES+j; b=i*SIDES+(j+1)%SIDES; c=(i+1)*SIDES+(j+1)%SIDES; d=(i+1)*SIDES+j
        bfaces.append((a,b,c,d))
bmesh_data=bpy.data.meshes.new("PaintBandMesh"); bmesh_data.from_pydata(bverts,[],bfaces); bmesh_data.update()
buv_layer = bmesh_data.uv_layers.new(name="UV")
for loop in bmesh_data.loops:
    buv_layer.data[loop.index].uv = buvs[loop.vertex_index]
band=bpy.data.objects.new("PaintBand", bmesh_data); bpy.context.collection.objects.link(band)
band.data.materials.append(paint_yellow)
for p in bmesh_data.polygons: p.use_smooth=True
BAND_CZ = sum(v[2] for v in bverts) / len(bverts)  # motion: band translates, never distorts

# oil stain under spring
bpy.ops.mesh.primitive_plane_add(size=0.30, location=(SX, SY, 0.0006))
oil = bpy.context.object; oil.name = "OilStain"
m, N, L = mat("Oil"); b = principled(N)
t = tex_node(N, L, oil_img)
L.new(t.outputs['Color'], b.inputs['Base Color']); L.new(t.outputs['Alpha'], b.inputs['Alpha'])
b.inputs['Roughness'].default_value = 0.08; b.inputs['Metallic'].default_value = 0.0
m.blend_method = 'BLEND'
oil.data.materials.append(m)


# soft contact AO under spring base
bpy.ops.mesh.primitive_plane_add(size=0.30, location=(SX, SY, 0.0008))
ao_o = bpy.context.object; ao_o.name="ContactAO"
m, N, L = mat("ContactAO"); b = principled(N)
t = tex_node(N, L, ring_img)
L.new(t.outputs['Color'], b.inputs['Base Color']); L.new(t.outputs['Alpha'], b.inputs['Alpha'])
b.inputs['Roughness'].default_value = 0.9
m.blend_method='BLEND'
ao_o.data.materials.append(m)

# ---------- bench props (engineering context, kept subordinate) ----------
# washers + hex nut near spring base (front-right)
def washer(name, loc, r_out=0.021, r_in=0.011, th=0.0035):
    bpy.ops.mesh.primitive_torus_add(major_radius=(r_out+r_in)/2, minor_radius=(r_out-r_in)/2,
                                     major_segments=48, minor_segments=12, location=loc)
    o = bpy.context.object; o.name = name; o.scale.z = th/((r_out-r_in))
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth(); o.data.materials.append(zinc_mat)
    o.data.materials.append(chamfer_mat)  # v11 slot 1: worn chamfer edges
    for _p in o.data.polygons:  # outer + inner rounded edges, top side
        _r = math.hypot(_p.center.x, _p.center.y)
        if _p.normal.z > 0.12 and (_r > r_out-0.0032 or _r < r_in+0.0032):
            _p.material_index = 1
    return o
def contact_disc(name, loc, size):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc)
    o = bpy.context.object; o.name = name
    m, N, L = mat(name+"Mat"); b = principled(N)
    t = tex_node(N, L, disc_img)
    L.new(t.outputs['Color'], b.inputs['Base Color']); L.new(t.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 0.9
    m.blend_method = 'BLEND'
    o.data.materials.append(m)
    return o
AO_DISCS = [(contact_disc("WasherAO_A", (-0.038, -0.100, 0.00035), 0.068), -0.038, -0.100),
            (contact_disc("WasherAO_B", (-0.020, -0.084, 0.00035), 0.068), -0.020, -0.084),
            (contact_disc("NutAO", (0.228, -0.088, 0.00035), 0.072), 0.228, -0.088)]
washer("WasherA", (-0.038, -0.100, 0.0018))
washer("WasherB", (-0.020, -0.084, 0.0052))
# hex nut with real hole (boolean)
nut = cyl("HexNut", (0.228, -0.088, 0.011), 0.023, 0.022, zinc_mat, verts=6, bevel=0.003, rot=(0, 0, 0.95))  # iter23 wider rim, highlight spreads not a line
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0115, depth=0.05, location=(0.228, -0.088, 0.011))
cutter = bpy.context.object
mod = nut.modifiers.new("hole", 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cutter
bpy.context.view_layer.objects.active = nut
bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(cutter, do_unlink=True)
# iter10: subdivide so ring displacement has interior vertices (hex
# corners alone kept the top ring straight/uniform between corners)
_bm10 = bmesh.new(); _bm10.from_mesh(nut.data)
bmesh.ops.subdivide_edges(_bm10, edges=_bm10.edges[:], cuts=2, use_grid_fill=True)
_bm10.to_mesh(nut.data); _bm10.free()
for _v in nut.data.vertices:  # forged flats/ring are not perfectly planar
    _r = math.hypot(_v.co.x, _v.co.y)
    _a = math.atan2(_v.co.y, _v.co.x)
    if _r > 0.017:
        _d = (0.00026*math.sin(_a*7.0 + _v.co.z*35.0)
              + 0.00017*math.sin(_a*13.0 - _v.co.z*25.0)
              + 0.00016*math.sin(_a*9.4 + 2.1))
        _v.co.x += _d*math.cos(_a); _v.co.y += _d*math.sin(_a)
    if _v.co.z > 0.005:  # non-harmonic worn height, hole rim included
        _v.co.z += (0.00038*math.sin(_a*5.3 + 1.7) + 0.00024*math.sin(_a*11.7 - 0.6)
                    + 0.00014*math.sin(_a*23.1 + 2.9)
                    + 0.00018*math.sin(_a*3.1 - _r*180.0)) * (0.45 + 0.55*_r/0.023)  # iter24 half: no facet mountains
        _da10 = math.atan2(math.sin(_a-2.2), math.cos(_a-2.2))
        _v.co.z -= 0.00045*math.exp(-(_da10/0.55)**2)  # one worn-down sector
        _da10 = math.atan2(math.sin(_a+0.7), math.cos(_a+0.7))
        _v.co.z += 0.00022*math.exp(-(_da10/0.4)**2)   # one proud sector
nut.data.materials.append(chamfer_mat)  # v11 slot 1: bevel/chamfer rings
nut.data.materials.append(simple_mat("NutHoleMat", (0.040, 0.038, 0.034), 0.74, 0.48))  # iter27 slot 2: grimy but not uniform black
for _p in nut.data.polygons:  # bevel rings: normal between side and face
    if math.hypot(_p.center.x, _p.center.y) < 0.0135 and abs(_p.normal.z) < 0.5:
        _p.material_index = 2  # iter25: hole wall was bright zinc -> rear rim crescent
    elif 0.28 < abs(_p.normal.z) < 0.92 or (_p.normal.z > 0.92 and math.hypot(_p.center.x, _p.center.y) > 0.010):
        _p.material_index = 1  # iter9: top annulus is worn chamfer, not clean zinc
    _p.use_smooth = math.hypot(_p.center.x, _p.center.y) < 0.014 or _p.normal.z > 0.28  # iter24: annulus/bevel smooth (was flat facets), hex flats stay flat
# thread ridges inside nut hole: 5 rings (iter27 detail readable in zoom)
for i, z in enumerate((0.0035, 0.0075, 0.0115, 0.0155, 0.0190)):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0108, minor_radius=0.0009,
                                     major_segments=32, minor_segments=8, location=(0.228, -0.088, z))
    o = bpy.context.object; o.name = "NutThread"; o.data.materials.append(simple_mat("NutThreadMat", (0.058, 0.056, 0.053), 0.52, 0.65))  # iter27 ridges catch light, still dark
# bench corner bolts (recessed hex-socket look: dark cylinder + hex recess disc)
for (bx, by) in ((-0.62, -0.34), (0.66, -0.34), (-0.62, 0.40), (0.66, 0.40)):
    cyl("BenchBolt", (bx, by, 0.0015), 0.013, 0.003, darksteel, verts=32, bevel=0.001)
    cyl("BoltSocket", (bx, by, 0.0032), 0.006, 0.0012, rubber, verts=6, bevel=0)
# ---------- v6 bench props: used workshop, not a product set ----------
# hex keys lying on plate
for _i, (_hx2, _hy2, _ha) in enumerate(((-0.24,-0.14,0.5),(-0.20,-0.18,0.9),(0.36,0.10,2.4))):
    cyl("HexKey", (_hx2, _hy2, 0.0035), 0.0032, 0.085, darksteel, verts=6, rot=(math.pi/2,0,_ha), bevel=0)
    cyl("HexKeyBend", (_hx2+math.sin(_ha)*0.042+math.cos(_ha)*0.014, _hy2+math.cos(_ha)*0.042-math.sin(_ha)*0.014, 0.0035), 0.0032, 0.028, darksteel, verts=6, rot=(math.pi/2,0,_ha+math.pi/2), bevel=0)
# scattered bolts/screws
for _i, (_bx, _by, _ba) in enumerate(((-0.12,-0.16,0.4),(0.02,-0.22,1.2),(0.34,0.14,2.1),(-0.42,0.02,0.9),(0.40,-0.18,0.2))):
    cyl("BoltHead", (_bx, _by, 0.006), 0.009, 0.008, zinc_mat, verts=6, rot=(0,0,_ba), bevel=0.001)
    cyl("BoltShaft", (_bx+math.cos(_ba)*0.020, _by+math.sin(_ba)*0.020, 0.0045), 0.0042, 0.030, tool_mat, verts=12, rot=(math.pi/2,0,_ba+math.pi/2), bevel=0)
# (rag removed v6b: read as flat metal sheet)
# cardboard box edge, back-left on bench
box("BenchBox", (-0.68, 0.34, 0.080), (0.34, 0.26, 0.16), simple_mat("BenchCard", (0.13,0.095,0.06), 0.96), bevel=0.005, rot=(0,0,0.10))
box("BenchBoxTape", (-0.68, 0.34, 0.162), (0.35, 0.055, 0.004), simple_mat("Tape", (0.32,0.28,0.22), 0.7), bevel=0, rot=(0,0,0.10))
# dark oil stains soaked into plate/bench (glossy, irregular discs)
for _i, (_ox, _oy, _or) in enumerate(((0.34,0.20,0.055),(-0.22,-0.26,0.045),(0.46,-0.08,0.04),(-0.48,0.14,0.05))):
    bpy.ops.mesh.primitive_circle_add(vertices=28, radius=_or, fill_type='NGON', location=(_ox,_oy,0.00045))
    _o = bpy.context.object; _o.name = "OilStainBench"; _o.scale.y = 0.62; _o.rotation_euler.z = _i*0.9
    for _v13 in _o.data.vertices:  # iter13: eroded outline, no clean oval
        _a13 = math.atan2(_v13.co.y, _v13.co.x)
        _f13 = 1.0 + 0.30*math.sin(_a13*3+_i*2.1) + 0.19*math.sin(_a13*7-_i*1.3) + 0.11*math.sin(_a13*13+_i*4.0)
        _v13.co.x *= _f13; _v13.co.y *= _f13
    _om, _N3, _L3 = mat("OilStainMat%d"%_i); _b3 = principled(_N3)
    _b3.inputs['Base Color'].default_value = (0.012,0.010,0.008,1); _b3.inputs['Roughness'].default_value = 0.30
    _b3.inputs['Alpha'].default_value = 0.20; _om.blend_method = 'BLEND'
    _o.data.materials.append(_om)
# dust/grit specks settled on bench + plate
_dust_mat = simple_mat("BenchDust", (0.16, 0.14, 0.11), 1.0)
_rng2 = np.random.default_rng(97)
for _i in range(170):
    _dx, _dy = _rng2.uniform(-0.62, 0.58), _rng2.uniform(-0.30, 0.34)
    if math.hypot(_dx-0.105, _dy-0.02) < 0.085: continue
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=float(_rng2.uniform(0.0004, 0.0009)), location=(_dx, _dy, 0.0006))
    _o = bpy.context.object; _o.name = "DustSpeck"; _o.scale.z = 0.45; _o.data.materials.append(_dust_mat)
# floating dust motes in the window light (drift in motion loop, subtle)
_mote_mat = simple_mat("DustMote", (0.30, 0.29, 0.26), 1.0)
MOTES = []
for _i in range(16):
    _mx, _my, _mz = _rng2.uniform(-0.55, 0.35), _rng2.uniform(-0.25, 0.30), _rng2.uniform(0.03, 0.48)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=float(_rng2.uniform(0.0003, 0.0006)), location=(_mx, _my, _mz))
    _o = bpy.context.object; _o.name = "DustMote"; _o.data.materials.append(_mote_mat)
    MOTES.append((_o, _mx, _my, _mz, float(_rng2.uniform(0, 6.28))))

# ---------- v7 bench surface life: rag, shavings, sawdust, scratches ----------
# plate corner screws (slotted, worn, one missing leaving a dark hole)
for _i, (_px0, _py0) in enumerate(((-0.175,-0.185),(0.375,-0.185),(-0.175,0.185),(0.375,0.185))):
    _ca9, _sa9 = math.cos(-0.038), math.sin(-0.038)
    _px = 0.10 + (_px0 - 0.10) * _ca9 - _py0 * _sa9
    _py = (_px0 - 0.10) * _sa9 + _py0 * _ca9
    if _i == 2:
        cyl("PlateHole", (_px, _py, 0.0006), 0.0055, 0.0012, rubber, verts=18, bevel=0); continue
    cyl("PlateScrew", (_px, _py, 0.0016), 0.0075, 0.0032, zinc_mat, verts=24, bevel=0.001)
    box("PlateScrewSlot", (_px, _py, 0.0033), (0.011, 0.0022, 0.0009), darksteel,
        bevel=0, rot=(0,0,_i*0.9+0.4))
# denim shop rag, right foreground: displaced plane, folded ridge, oil-dark centre
_rag_mat = photo_mat("ShopRag", "denim", scale=2.4, tint=(0.40,0.44,0.52), rough_mul=1.1, grunge=0.42) \
    or simple_mat("ShopRagFb", (0.05,0.07,0.11), 0.95)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=42, y_subdivisions=30, size=1,
                                location=(0.45, -0.17, 0.004), rotation=(0,0,-0.35))
_rag = bpy.context.object; _rag.name = "ShopRag"; _rag.scale = (0.30, 0.20, 1.0)
bpy.ops.object.transform_apply(scale=True)
_rngr = np.random.default_rng(733)
for v in _rag.data.vertices:
    _d = math.hypot(v.co.x*1.4, v.co.y)
    v.co.z += 0.010*math.exp(-(_d**2)/0.012) \
        + 0.006*math.sin(v.co.x*55+1.2)*math.exp(-abs(v.co.y)*6) \
        + 0.004*math.sin(v.co.y*70)*math.exp(-abs(v.co.x)*5) \
        + float(_rngr.normal(0, 0.0008))
    if abs(v.co.x) > 0.135 or abs(v.co.y) > 0.085:
        v.co.z *= 0.25  # edges settle to the bench
_sol = _rag.modifiers.new("sol", 'SOLIDIFY'); _sol.thickness = 0.0022
bpy.context.view_layer.objects.active = _rag
try: bpy.ops.object.modifier_apply(modifier=_sol.name)
except Exception: pass
bpy.ops.object.shade_smooth(); _rag.data.materials.append(_rag_mat)
contact_shadow("RagAO", 0.45, -0.17, 0.42, z=0.0003)
# metal shavings: tiny curled spirals near the plate, bright cut edges
for _i in range(26):
    _sx3, _sy3 = float(_rngr.uniform(-0.30, 0.42)), float(_rngr.uniform(-0.26, 0.20))
    if math.hypot(_sx3-0.105, _sy3-0.02) < 0.09: continue
    bpy.ops.mesh.primitive_torus_add(major_radius=float(_rngr.uniform(0.0025,0.005)),
        minor_radius=0.00055, major_segments=14, minor_segments=5,
        location=(_sx3, _sy3, 0.0016),
        rotation=(float(_rngr.uniform(0,3)), float(_rngr.uniform(0,3)), float(_rngr.uniform(0,3))))
    _o = bpy.context.object; _o.name = "Shaving"; _o.data.materials.append(chamfer_mat)
# sawdust / grit piles: flattened noisy mounds, tan, near bench front + box
_dustpile = simple_mat("Sawdust", (0.30, 0.23, 0.14), 1.0)
for _i, (_dx2, _dy2, _dr) in enumerate(((-0.48,-0.26,0.055),(0.18,-0.33,0.042),(-0.62,0.10,0.06),(0.62,0.16,0.038))):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=_dr, location=(_dx2,_dy2,0.0))
    _o = bpy.context.object; _o.name = "DustPile"; _o.scale.z = 0.10
    bpy.ops.object.transform_apply(scale=True)
    for v in _o.data.vertices:
        v.co.z += float(_rngr.normal(0, 0.0012)) + 0.0015*math.sin(v.co.x*220)
        if v.co.z < 0: v.co.z = 0
    _o.data.materials.append(_dustpile)
# bright scratch lines gouged in bench front + plate (thin inset strips)
_scr_mat = simple_mat("BenchScratch", (0.11,0.10,0.085), 0.78, 0.1)
for _i in range(9):
    _sx4, _sy4 = float(_rngr.uniform(-0.65, 0.60)), float(_rngr.uniform(-0.34, 0.28))
    if math.hypot(_sx4-0.105, _sy4-0.02) < 0.085: continue
    box("BenchScratch", (_sx4, _sy4, 0.0005),
        (float(_rngr.uniform(0.02,0.07)), 0.0006, 0.0004), _scr_mat, bevel=0,
        rot=(0,0,float(_rngr.uniform(-0.5,0.5))))
# foreground out-of-focus wrench lying bottom-left (lens depth cue, cropped)
extrude_xz("FgWrench", [(-0.016,-0.16),(0.016,-0.16),(0.012,0.05),(0.030,0.10),
                        (0.026,0.15),(-0.026,0.15),(-0.030,0.10),(-0.012,0.05)],
           (-0.40, -0.40, 0.012), 0.010, dark_tool, rotz=0.0)
_fg = bpy.context.scene.objects["FgWrench"]
_fg.rotation_euler = (math.pi/2 - 0.06, 0, 0.85)   # lying flat, diagonal
bpy.ops.mesh.primitive_torus_add(major_radius=0.030, minor_radius=0.011,
    major_segments=26, minor_segments=10, location=(-0.295, -0.485, 0.012))
_o = bpy.context.object; _o.name = "FgWrenchRing"; _o.scale.z = 0.45
bpy.ops.object.transform_apply(scale=True); _o.data.materials.append(dark_tool)
contact_shadow("FgWrenchAO", -0.36, -0.44, 0.34, z=0.0003)
# loose screws + a wing nut in the near foreground
for _i, (_lx2, _ly2, _la) in enumerate(((-0.10,-0.34,0.7),(0.30,-0.38,2.2),(0.44,-0.20,1.1))):
    cyl("FgScrewHead", (_lx2,_ly2,0.004), 0.007, 0.005, zinc_mat, verts=18, rot=(0,0,_la), bevel=0.001)
    cyl("FgScrewShaft", (_lx2+math.cos(_la)*0.016, _ly2+math.sin(_la)*0.016, 0.003),
        0.0032, 0.026, dark_tool, verts=10, rot=(math.pi/2,0,_la+math.pi/2), bevel=0)
    contact_shadow("FgScrewAO", _lx2+0.008, _ly2, 0.055)

# ---------- lights: window key + strip rims for coil streaks ----------
def area(name, loc, rot, size, size_y, energy, color=(1,1,1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'
    ld.size = size; ld.size_y = size_y; ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    return o
def look_rot(loc, target):
    d = (Vector(target)-Vector(loc)).normalized()
    return d.to_track_quat('-Z', 'Y').to_euler()
KEY = (-0.85, -0.55, 0.85)
area("WindowKey", KEY, look_rot(KEY, (SX, 0, 0.12)), 0.22, 0.36, 34, (1.0, 0.97, 0.91))
STRIP_L = (-0.55, -0.35, 0.30)
area("StripL", STRIP_L, look_rot(STRIP_L, (SX, SY, 0.16)), 0.055, 0.62, 2.5, (0.94, 0.97, 1.0))
STRIP_R = (0.85, 0.15, 0.42)
strip_r = area("StripR", STRIP_R, look_rot(STRIP_R, (SX, SY, 0.16)), 0.045, 0.66, 3.5, (1.0, 0.97, 0.92))
TOP = (0.05, -0.15, 1.15)
area("TopSoft", TOP, look_rot(TOP, (0, 0, 0)), 0.8, 0.5, 1.6, (1, 1, 1))
FILL = (-0.15, -1.0, 0.25)
area("Fill", FILL, look_rot(FILL, (0, 0, 0.15)), 1.2, 0.7, 1.9, (0.97, 0.97, 0.99))
GRAZE = (-0.78, -0.38, 0.17)  # iter4 low grazing light: plate/bench-back relief reads
area("BenchGraze", GRAZE, look_rot(GRAZE, (0.05, 0.55, 0.0)), 0.55, 0.16, 0.8, (1.0, 0.94, 0.85))


# reflection-only softbox cards: paint broad streaks on the coils, invisible to camera
def reflector(name, loc, w, h, strength, color=(1,1,1)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=(w,h,0)
    o.rotation_euler=look_rot(loc,(SX,SY,0.16))
    m,N,L=mat(name+"Mat")
    out=N["Material Output"]
    em=N.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(*color,1); em.inputs['Strength'].default_value=strength
    tr=N.new('ShaderNodeBsdfTransparent')
    lp=N.new('ShaderNodeLightPath'); mix=N.new('ShaderNodeMixShader')
    L.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
    L.new(em.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    # remove default principled link
    for lk in list(out.inputs['Surface'].links):
        if lk.from_node.name=='Principled BSDF': L.remove(lk)
    o.data.materials.append(m)
    o.visible_shadow=False
    return o
# segmented window card: muntin bars + irregular panes -> broken reflections
_ww8, _wh8 = 512, 512
_win = np.ones((_wh8,_ww8,3), np.float32)*np.array([1.0,0.99,0.95], np.float32)
_rngw = np.random.default_rng(31)
for _py in range(3):
    for _px in range(2):
        _win[_py*171:(_py+1)*171, _px*256:(_px+1)*256] *= float(_rngw.uniform(0.16, 1.28))
_win[0:171, 256:512] *= 0.22   # one pane mostly blocked/dirty
_win[168:180, :] *= 0.05; _win[337:347, :] *= 0.05; _win[:, 250:262] *= 0.05
for _ in range(26):            # dirt smudges on the glass
    _sxw, _syw = int(_rngw.integers(0, _ww8)), int(_rngw.integers(0, _wh8))
    _rw = int(_rngw.integers(18, 90))
    _yyw, _xxw = np.mgrid[0:_wh8, 0:_ww8]
    _win *= (1 - 0.55 * np.exp(-(((_xxw - _sxw) / _rw) ** 2 + ((_yyw - _syw) / (_rw * 0.7)) ** 2)))[..., None].astype(np.float32)
_win *= (0.78 + 0.42*_rngw.random((_wh8//8,_ww8//8)).repeat(8,0).repeat(8,1)[...,None].astype(np.float32))
win_card_img = save_img("win_card", np.clip(_win, 0, 1.4))
def reflector_tex(name, loc, w, h, strength):
    o = reflector(name, loc, w, h, strength)
    m8 = o.data.materials[0]; N8, L8 = m8.node_tree.nodes, m8.node_tree.links
    em8 = [n for n in N8 if n.type == 'EMISSION'][0]
    t8 = tex_node(N8, L8, win_card_img); tc8 = N8.new('ShaderNodeTexCoord')
    L8.new(tc8.outputs['UV'], t8.inputs['Vector'])
    L8.new(t8.outputs['Color'], em8.inputs['Color'])
    return o
reflector_tex("CardWin", (-0.78,-0.62,0.46), 0.62, 0.78, 3.0)
for _i, (_cz, _ch, _cs) in enumerate(((0.34,0.16,0.17),(0.10,0.22,0.34))):
    reflector_tex("CardL%d"%_i, (-0.75,-0.65,_cz), 0.55, _ch, _cs)
card_r = reflector_tex("CardR", (0.95,-0.25,0.52), 0.22, 0.46, 1.1)
reflector_tex("CardR2", (0.95,-0.25,0.14), 0.16, 0.20, 0.45)
reflector_tex("CardTop", (-0.18,-0.35,1.05), 0.55, 0.40, 0.9)
reflector("CardTop2", (0.42,-0.30,1.02), 0.30, 0.34, 0.35, (0.94,0.96,1.0))
# v9 black reflection cards: dark workshop objects reflected in the wire
# cut dark breaks into the highlight band (invisible to camera)
reflector("CardDarkR", (0.58,-0.78,0.28), 0.42, 0.62, 0.0)
reflector("CardDarkL", (-0.48,-0.85,0.10), 0.38, 0.30, 0.0)
reflector("CardDarkTop", (-0.28,-0.88,0.78), 0.55, 0.30, 0.02)
reflector("CardDarkMid", (0.05,-0.82,0.34), 0.31, 0.55, 0.0)  # iter21 wider dark break
reflector("CardDarkMid2", (-0.30,-0.80,0.20), 0.19, 0.42, 0.0)  # iter21 wider, middle coils

# HDRI environment: real workshop reflections/light (CC0 machine_shop_02)
_hdri = load_asset("hdri.hdr", False)
if _hdri is not None:
    _wn, _wl = world.node_tree.nodes, world.node_tree.links
    _env = _wn.new('ShaderNodeTexEnvironment'); _env.image = _hdri
    _tc = _wn.new('ShaderNodeTexCoord'); _mp = _wn.new('ShaderNodeMapping')
    _mp.inputs['Rotation'].default_value = (0, 0, 0.12)
    _wl.new(_tc.outputs['Generated'], _mp.inputs['Vector'])
    _wl.new(_mp.outputs['Vector'], _env.inputs['Vector'])
    _wl.new(_env.outputs['Color'], _wn["Background"].inputs[0])
    _wn["Background"].inputs[1].default_value = 0.75

# ---------- camera ----------
cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 58
cam_data.dof.use_dof = True; cam_data.dof.aperture_fstop = 3.2  # iter22: far bench less DOF-erased
cam = bpy.data.objects.new("Cam", cam_data); bpy.context.collection.objects.link(cam)
CAM = (-0.08, -1.12, 0.30); TGT = (-0.02, 0.02, 0.14)  # v7c framing (v7d tighter crop rejected: top coil cut)  # v6 58mm closer framing, nut/washers uncropped at push peak (projected)
cam.location = CAM; cam.rotation_euler = look_rot(CAM, TGT)
cam_data.dof.focus_distance = (Vector((SX, SY-0.05, 0.16))-Vector(CAM)).length
sc.camera = cam

# ---------- MOTION v7 (preview only; realism-rebuilt workshop scene) ----------
# 10 s, 24 fps, frames 0-239, seamless: frame 240 == frame 0 (verified by
# rendering f240 in the still job and diffing raw frames).
# Height change h(f), EaseInOutSine in every segment (crisp, no hold,
# no hesitation): f0 0 -> f72 -20.0% -> f115 +2.5% rebound overshoot ->
# f168 -6.0% settle -> f240 0.
# Physics: per-coil helical pitch change (rigid ring translation by
# D*w(turn)), bottom coil locked z=0, wire thickness change <=0.6%
# (radial breathing only), slight lateral bow under load, paint band
# translates undistorted. Camera: yaw peak -3.0 deg + push-in 0.045 m
# (k=0.5-0.5cos, peak f120, returns f240) + periodic handheld micro-move
# (integer cycles/loop, seamless). Rim/softbox sweep +-5.5 deg sin.
# Contact AO under spring/washers/nut responds to load + light sweep.
# Dust motes drift on loop-periodic paths. Focus tracks the spring.
FRAME_START = int(os.environ.get("FRAME_START", "0"))
FRAME_END = int(os.environ.get("FRAME_END", "239"))
_frame_list = os.environ.get("FRAME_LIST", "")
FRAMES = [int(x) for x in _frame_list.split(",") if x.strip()] if _frame_list else list(range(FRAME_START, FRAME_END + 1))
OUTDIR = os.environ.get("OUTDIR", os.path.join(HERE, "out"))
os.makedirs(OUTDIR, exist_ok=True)
sc.render.fps = 24
sc.render.image_settings.file_format = 'PNG'
CAM0 = Vector(CAM); TGTV = Vector(TGT)
STRIP_R0 = Vector(STRIP_R); CARD_R0 = Vector((0.95, -0.25, 0.40))
RIM_TGT = (SX, SY, 0.16)
STRIP_R_ENERGY = strip_r.data.energy

def smoothstep(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)

def ease_inout_sine(u):
    u = min(1.0, max(0.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * u)

_KEYS = [(0, 0.0), (72, -0.20), (115, 0.025), (168, -0.060), (240, 0.0)]
def height_frac(f):
    """Height change as fraction of H (negative = compressed)."""
    for (f0, h0), (f1, h1) in zip(_KEYS, _KEYS[1:]):
        if f0 <= f <= f1:
            return h0 + (h1 - h0) * ease_inout_sine((f - f0) / (f1 - f0))
    return 0.0

def compression_frac(f):
    return -height_frac(f)

# coil activity / displacement weight per centreline ring
def coil_activity(t):
    if t <= 0.85 or t >= TURNS - 0.85:
        return 0.0
    if t < 1.60:
        return smoothstep((t - 0.85) / 0.75)
    if t > TURNS - 1.60:
        return smoothstep(((TURNS - 0.85) - t) / 0.75)
    return 1.0

_act = np.array([coil_activity(t) for t in turn], np.float64)
_w = np.concatenate([[0.0], np.cumsum(0.5 * (_act[1:] + _act[:-1]) * np.diff(turn))])
_w /= _w[-1]                       # 0 at bottom coil, 1 at top coil
assert _w[0] == 0.0 and abs(_w[-1] - 1.0) < 1e-12
assert np.all(np.diff(_w) >= -1e-12)
_vert_w = np.concatenate([np.repeat(_w, SIDES), [0.0, 1.0]]).astype(np.float32)
_base_co = np.empty(len(spring.data.vertices) * 3, np.float32)
spring.data.vertices.foreach_get("co", _base_co)
_base_co = _base_co.reshape(-1, 3)
assert len(_vert_w) == len(_base_co), (len(_vert_w), len(_base_co))
BAND_W = float(_w[best])
_D_MAX = 0.20 * H
_pitch = np.array([pitch_factor(t) for t in turn]) * 2 * WIRE
_gap = _pitch - 2 * WIRE - _D_MAX * _act / (np.trapz(_act, turn))
print(f"MOTION v6 Dmax={_D_MAX*1000:.1f}mm overshoot={0.025*H*1000:.1f}mm settle={0.060*H*1000:.1f}mm "
      f"band_w={BAND_W:.4f} band_cz={BAND_CZ:.4f} "
      f"active_pitch {2.55*2*WIRE*1000:.1f}->{(2.55*2*WIRE-_D_MAX/np.trapz(_act, turn))*1000:.1f}mm "
      f"min_gap_outside_closed={_gap[(turn>0.85)&(turn<TURNS-0.85)].min()*1000:.1f}mm "
      f"frames={FRAMES} res={RESX} samples={SAMPLES}", flush=True)
assert _gap[(turn > 0.85) & (turn < TURNS - 0.85)].min() > 0.002, "coils would interpenetrate"
assert height_frac(0) == 0.0 and abs(height_frac(72) + 0.20) < 1e-12
assert abs(height_frac(115) - 0.025) < 1e-12 and abs(height_frac(168) + 0.060) < 1e-12
assert height_frac(240) == 0.0
# bottom coil locked: vertices with w=0 never move in z
assert np.all(_vert_w[:55*SIDES] < 0.02)

def rot_z_about(p, cx, cy, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    dx, dy = p[0] - cx, p[1] - cy
    return Vector((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca, p[2]))

for f in FRAMES:
    sc.frame_set(f)
    th = 2 * math.pi * f / 240.0
    h = height_frac(f)                 # -0.20 .. +0.025
    D = -h * H                         # top drop (negative in overshoot)
    load = min(1.0, max(-0.15, -h / 0.20))   # 1 at peak compression
    # helical pitch change + radial breathing (+0.6% at peak) + lateral bow
    radial = 1.0 + 0.006 * load
    bow = 0.0013 * load
    co = _base_co.copy()
    co[:, 2] -= (D * _vert_w).astype(np.float32)
    co[:, 0] = SX + (co[:, 0] - SX) * radial + bow * np.sin(math.pi * _vert_w)
    co[:, 1] = SY + (co[:, 1] - SY) * radial
    spring.data.vertices.foreach_set("co", co.ravel())
    spring.data.update()
    band.location = (bow * math.sin(math.pi * BAND_W), -0.006 * load * R, -D * BAND_W)
    # contact AO response: spring base ring + washer/nut discs
    ao_o.scale = (1.0 + 0.035 * load, 1.0 + 0.035 * load, 1.0)
    for _disc, _ax, _ay in AO_DISCS:
        _s = 1.0 + 0.030 * load
        _disc.scale = (_s, _s, 1.0)
        _disc.location = (_ax - 0.0016 * math.sin(th), _ay + 0.0008 * math.sin(th), 0.00035)
    # camera: yaw -3.0 deg peak + push-in 0.045 m peak + handheld micro-move
    k_cam = 0.5 - 0.5 * math.cos(th)
    cam_ang = math.radians(-3.0) * k_cam
    pos = rot_z_about(CAM0, TGTV.x, TGTV.y, cam_ang)
    pos = pos + (TGTV - pos).normalized() * (0.045 * k_cam)   # push in
    pos.x += 0.0006 * math.sin(3 * th + 1.0)
    pos.z += 0.0005 * math.sin(5 * th + 0.4)
    tgt = TGTV + Vector((0.0004 * math.sin(2 * th + 2.0), 0.0, 0.0004 * math.sin(4 * th)))
    cam.location = pos
    cam.rotation_euler = look_rot(tuple(pos), tuple(tgt))
    cam_data.dof.focus_distance = (Vector((SX, SY - 0.05, 0.16)) - pos).length
    # rim/softbox sweep +-5.5 deg, energy breathing with the sweep
    rim_ang = math.radians(5.5) * math.sin(th)
    for obj, p0 in ((strip_r, STRIP_R0), (card_r, CARD_R0)):
        p = rot_z_about(p0, SX, SY, rim_ang)
        obj.location = p
        obj.rotation_euler = look_rot(tuple(p), RIM_TGT)
    strip_r.data.energy = STRIP_R_ENERGY * (1.0 + 0.10 * math.sin(th))
    # dust motes drift (loop-periodic)
    for _o, _mx, _my, _mz, _ph in MOTES:
        _o.location = (_mx + 0.012 * math.sin(th + _ph),
                       _my + 0.008 * math.sin(2 * th + _ph * 1.7),
                       _mz + 0.010 * math.sin(th * 1.0 + _ph * 2.3) - 0.006 * (0.5 - 0.5 * math.cos(th)))
    sc.render.filepath = os.path.join(OUTDIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"DONE f={f} h={h*100:.3f}% D={D*1000:.2f}mm load={load:.3f} "
          f"cam_deg={math.degrees(cam_ang):.3f} push={0.045*k_cam:.3f}m rim_deg={math.degrees(rim_ang):.3f}", flush=True)
print("RENDERED", FRAMES, OUTDIR)
