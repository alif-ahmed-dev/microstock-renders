# Build a gold torus-knot GLB for OSPRay Studio batch rendering.
# Same scene as the Godot v2 test: (2,3) trefoil knot (parallel-transport
# tube), gold PBR metal, emissive core sphere, KHR_lights_punctual lights,
# tilt parent node + optional 15 s / 360 deg Y-rotation animation
# (8 keyframes, LINEAR). Pure Python + NumPy, no other deps.
# Usage: python3 make_knot_glb.py --out knot.glb [--angle DEG] [--animate]
import argparse, json, math, struct
import numpy as np


def build_torus_knot(p=2, q=3, scale=0.5, tube_r=0.28, tubular=360, radial=20):
    ts = np.linspace(0, 2 * np.pi, tubular, endpoint=False)
    a = 2.0 + np.cos(q * ts)
    pts = np.stack([a * np.cos(p * ts), a * np.sin(p * ts), np.sin(q * ts)],
                   axis=1) * scale
    tang = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    norms = np.zeros_like(pts)
    ref = np.array([0.0, 1.0, 0.0])
    if abs(tang[0, 1]) > 0.9:
        ref = np.array([1.0, 0.0, 0.0])
    n = ref - tang[0] * ref.dot(tang[0])
    norms[0] = n / np.linalg.norm(n)
    for i in range(1, tubular):
        n = norms[i - 1] - tang[i] * norms[i - 1].dot(tang[i])
        norms[i] = n / np.linalg.norm(n)
    n_end = norms[-1] - tang[0] * norms[-1].dot(tang[0])
    n_end /= np.linalg.norm(n_end)
    twist = math.atan2(np.cross(norms[0], n_end).dot(tang[0]),
                       norms[0].dot(n_end))
    verts, vnorms, idx = [], [], []
    for i in range(tubular):
        ni = norms[i]
        bi = np.cross(tang[i], ni)
        ang_tw = twist * i / tubular
        ni = ni * math.cos(ang_tw) + bi * math.sin(ang_tw)
        bi = np.cross(tang[i], ni)
        for j in range(radial):
            ang = 2 * np.pi * j / radial
            d = ni * math.cos(ang) + bi * math.sin(ang)
            verts.append(pts[i] + d * tube_r)
            vnorms.append(d)
    for i in range(tubular):
        i2 = (i + 1) % tubular
        for j in range(radial):
            j2 = (j + 1) % radial
            a0, b0 = i * radial + j, i2 * radial + j
            c0, d0 = i2 * radial + j2, i * radial + j2
            idx += [(a0, d0, b0), (b0, d0, c0)]
    return (np.array(verts, dtype=np.float32),
            np.array(vnorms, dtype=np.float32),
            np.array(idx, dtype=np.uint32))


def build_sphere(radius=0.2, segments=48, rings=24):
    verts, norms, idx = [], [], []
    for i in range(rings + 1):
        phi = math.pi * i / rings
        for j in range(segments + 1):
            th = 2 * math.pi * j / segments
            d = np.array([math.sin(phi) * math.cos(th), math.cos(phi),
                          math.sin(phi) * math.sin(th)])
            verts.append(d * radius)
            norms.append(d)
    for i in range(rings):
        for j in range(segments):
            a0 = i * (segments + 1) + j
            b0 = a0 + segments + 1
            idx += [(a0, b0, a0 + 1), (a0 + 1, b0, b0 + 1)]
    return (np.array(verts, dtype=np.float32),
            np.array(norms, dtype=np.float32),
            np.array(idx, dtype=np.uint32))


def quat_from_to(a, b):
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    axis = np.cross(a, b)
    s = np.linalg.norm(axis)
    if s < 1e-9:
        return np.array([0.0, 0.0, 0.0, 1.0])
    axis /= s
    ang = math.atan2(s, float(a.dot(b)))
    return np.concatenate([axis * math.sin(ang / 2), [math.cos(ang / 2)]])


def quat_y(angle_rad):
    return np.array([0.0, math.sin(angle_rad / 2), 0.0, math.cos(angle_rad / 2)])


def quat_x(angle_rad):
    return np.array([math.sin(angle_rad / 2), 0.0, 0.0, math.cos(angle_rad / 2)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--angle', type=float, default=0.0)
    ap.add_argument('--animate', action='store_true')
    args = ap.parse_args()

    kv, kn, ki = build_torus_knot()
    sv, sn, si = build_sphere()
    blobs = []  # (bytes, ) appended in order; track offsets
    views = []
    accessors = []

    def add_blob(arr):
        off = sum(len(b) for b in blobs)
        raw = arr.tobytes()
        pad = (-len(raw)) % 4
        blobs.append(raw + b'\x00' * pad)
        return off, len(raw)

    def add_view(arr, target=None):
        off, ln = add_blob(arr)
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': ln}
        if target is not None:
            v['target'] = target
        views.append(v)
        return len(views) - 1

    def add_acc(view, comp, count, typ, mn=None, mx=None):
        a = {'bufferView': view, 'componentType': comp, 'count': int(count),
             'type': typ}
        if mn is not None:
            a['min'] = [float(x) for x in mn]
        if mx is not None:
            a['max'] = [float(x) for x in mx]
        accessors.append(a)
        return len(accessors) - 1

    # Knot mesh accessors.
    kvv = add_view(kv, 34962)
    kpos = add_acc(kvv, 5126, len(kv), 'VEC3', kv.min(0), kv.max(0))
    knv = add_view(kn, 34962)
    knor = add_acc(knv, 5126, len(kn), 'VEC3')
    kiv = add_view(ki, 34963)
    kidx = add_acc(kiv, 5125, len(ki), 'SCALAR')
    # Sphere mesh accessors.
    svv = add_view(sv, 34962)
    spos = add_acc(svv, 5126, len(sv), 'VEC3', sv.min(0), sv.max(0))
    snv = add_view(sn, 34962)
    snor = add_acc(snv, 5126, len(sn), 'VEC3')
    siv = add_view(si, 34963)
    sidx = add_acc(siv, 5125, len(si), 'SCALAR')

    anim = None
    if args.animate:
        times = np.linspace(0, 15, 9, dtype=np.float32)
        rots = np.array([quat_y(2 * math.pi * k / 8) for k in range(9)],
                        dtype=np.float32)
        tv = add_view(times)
        tacc = add_acc(tv, 5126, len(times), 'SCALAR', [0.0], [15.0])
        rv = add_view(rots)
        racc = add_acc(rv, 5126, len(rots), 'VEC4')
        anim = (tacc, racc)

    # Lights: key warm directional from front-top-right, cool rim from back-left.
    def light_quat(direction):
        # glTF directional light shines along the node's -Z axis.
        return quat_from_to(np.array([0.0, 0.0, -1.0]),
                            np.array(direction, dtype=float))

    gltf = {
        'asset': {'version': '2.0', 'generator': 'make_knot_glb.py'},
        'scene': 0,
        'scenes': [{'nodes': [0, 2, 3, 4]}],
        'nodes': [
            {'name': 'Tilt', 'rotation': quat_x(0.6).tolist(), 'children': [1]},
            {'name': 'Knot',
             'mesh': 0,
             'rotation': quat_y(math.radians(args.angle)).tolist()},
            {'name': 'Core', 'mesh': 1},
            {'name': 'KeyLight', 'rotation': light_quat([-0.45, -0.75, -0.5]).tolist(),
             'extensions': {'KHR_lights_punctual': {'light': 0}}},
            {'name': 'RimLight', 'rotation': light_quat([0.6, -0.3, 0.6]).tolist(),
             'extensions': {'KHR_lights_punctual': {'light': 1}}},
        ],
        'meshes': [
            {'name': 'Knot', 'primitives': [
                {'attributes': {'POSITION': kpos, 'NORMAL': knor},
                 'indices': kidx, 'material': 0}]},
            {'name': 'Core', 'primitives': [
                {'attributes': {'POSITION': spos, 'NORMAL': snor},
                 'indices': sidx, 'material': 1}]},
        ],
        'materials': [
            {'name': 'Gold',
             'pbrMetallicRoughness': {
                 'baseColorFactor': [0.95, 0.78, 0.30, 1.0],
                 'metallicFactor': 0.9, 'roughnessFactor': 0.1}},
            {'name': 'CoreGlow',
             'pbrMetallicRoughness': {
                 'baseColorFactor': [1.0, 0.78, 0.40, 1.0],
                 'metallicFactor': 0.0, 'roughnessFactor': 0.35},
             'emissiveFactor': [1.0, 0.72, 0.30],
             'extensions': {'KHR_materials_emissive_strength':
                            {'emissiveStrength': 2.0}}},
        ],
        'extensionsUsed': ['KHR_lights_punctual',
                           'KHR_materials_emissive_strength'],
        'extensions': {
            'KHR_lights_punctual': {
                'lights': [
                    {'name': 'Key', 'type': 'directional',
                     'color': [1.0, 0.95, 0.8], 'intensity': 3.0},
                    {'name': 'Rim', 'type': 'directional',
                     'color': [0.7, 0.85, 1.0], 'intensity': 1.5},
                ]}},
        'bufferViews': views,
        'accessors': accessors,
        'buffers': [{'byteLength': sum(len(b) for b in blobs)}],
    }
    if anim is not None:
        gltf['animations'] = [{
            'name': 'Spin',
            'channels': [{'sampler': 0, 'target': {'node': 1, 'path': 'rotation'}}],
            'samplers': [{'input': anim[0], 'output': anim[1],
                          'interpolation': 'LINEAR'}]}]

    js = json.dumps(gltf, separators=(',', ':')).encode()
    js += b' ' * ((-len(js)) % 4)
    bin_data = b''.join(blobs)
    with open(args.out, 'wb') as f:
        f.write(b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + 8 + len(bin_data)))
        f.write(struct.pack('<I', len(js)) + b'JSON' + js)
        f.write(struct.pack('<I', len(bin_data)) + b'BIN\x00' + bin_data)
    print(f'wrote {args.out}: {len(kv)} knot verts, {len(sv)} sphere verts, '
          f'animate={args.animate}')


if __name__ == '__main__':
    main()
