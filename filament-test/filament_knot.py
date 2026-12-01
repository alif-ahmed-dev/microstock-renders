# Filament (via filly, MIT / Apache 2.0) gold torus-knot test.
# Same scene as the Godot v2 test: (2,3) trefoil knot, gold PBR metal fed by
# a procedural warm HDR environment, bright emissive core sphere, pure
# black background. One full Y turn over N frames (N=900 => 15 s @ 60 fps).
# Usage: python3 filament_knot.py --frames 900 --out out/ --w 1280 --h 720
import argparse, math, os, sys, time
import numpy as np


def build_torus_knot(p=2, q=3, scale=0.5, tube_r=0.28, tubular=360, radial=20):
    ts = np.linspace(0, 2 * np.pi, tubular, endpoint=False)
    a = 2.0 + np.cos(q * ts)
    pts = np.stack([a * np.cos(p * ts), a * np.sin(p * ts), np.sin(q * ts)],
                   axis=1) * scale
    # Tangents (central difference, closed loop).
    tang = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    # Parallel-transport normals.
    norms = np.zeros_like(pts)
    ref = np.array([0.0, 1.0, 0.0])
    if abs(tang[0, 1]) > 0.9:
        ref = np.array([1.0, 0.0, 0.0])
    n = ref - tang[0] * ref.dot(tang[0])
    norms[0] = n / np.linalg.norm(n)
    for i in range(1, tubular):
        n = norms[i - 1] - tang[i] * norms[i - 1].dot(tang[i])
        norms[i] = n / np.linalg.norm(n)
    # Closure twist, distributed evenly.
    n_end = norms[-1] - tang[0] * norms[-1].dot(tang[0])
    n_end /= np.linalg.norm(n_end)
    twist = math.atan2(np.cross(norms[0], n_end).dot(tang[0]),
                       norms[0].dot(n_end))
    verts, vnorms, idx = [], [], []
    for i in range(tubular):
        # Rotate normal by distributed twist around tangent.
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
    verts = np.array(verts, dtype=np.float32)
    vnorms = np.array(vnorms, dtype=np.float32)
    for i in range(tubular):
        i2 = (i + 1) % tubular
        for j in range(radial):
            j2 = (j + 1) % radial
            a0, b0 = i * radial + j, i2 * radial + j
            c0, d0 = i2 * radial + j2, i * radial + j2
            idx += [(a0, d0, b0), (b0, d0, c0)]
    return verts, vnorms, np.array(idx, dtype=np.uint32)


def build_env(w=1024, h=512):
    # Procedural warm studio HDR equirect: dark top, bright warm horizon
    # band, dark bottom, plus two bright softbox blobs for punchy gold
    # reflections. v=0 is the top (+Y).
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = yy / (h - 1)
    u = xx / (w - 1)
    env = np.zeros((h, w, 3), dtype=np.float32)
    env[:] = np.array([0.02, 0.02, 0.05]) * 0.5
    horizon = np.exp(-((v - 0.50) ** 2) / (2 * 0.08 ** 2))
    env += horizon[..., None] * np.array([1.0, 0.82, 0.5]) * 3.0
    ground = np.exp(-((v - 0.75) ** 2) / (2 * 0.10 ** 2))
    env += ground[..., None] * np.array([0.35, 0.22, 0.08]) * 0.5
    for cu, cv, s, col, e in [(0.25, 0.35, 0.06, (1.0, 0.95, 0.85), 8.0),
                             (0.70, 0.60, 0.05, (1.0, 0.90, 0.70), 6.0)]:
        du = np.minimum(np.abs(u - cu), 1.0 - np.abs(u - cu))
        blob = np.exp(-(du ** 2 + (v - cv) ** 2) / (2 * s ** 2))
        env += blob[..., None] * np.array(col) * e
    return env.astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', type=int, default=900)
    ap.add_argument('--out', default='out')
    ap.add_argument('--w', type=int, default=1280)
    ap.add_argument('--h', type=int, default=720)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    import filly
    from PIL import Image

    t0 = time.time()
    with filly.Renderer() as renderer:
        scene = renderer.create_scene()
        scene.environment = renderer.create_environment(build_env())
        scene.environment_intensity = 1.0
        try:
            scene.environment_visible = False
        except Exception as e:
            print('env_visible set failed:', e)
        try:
            scene.background = (0.0, 0.0, 0.0, 1.0)
        except Exception as e:
            print('background set failed:', e)
        verts, vnorms, idx = build_torus_knot()
        knot = renderer.create_mesh_asset(
            verts, idx, normals=vnorms,
            base_color=(0.95, 0.78, 0.30, 1.0), metallic=0.9, roughness=0.1)
        knot_model = scene.add(knot)
        sph = filly.shapes.uv_sphere(radius=0.2, segments=48, rings=24)
        print('uv_sphere keys:', sorted(sph.keys()))
        core = renderer.create_mesh_asset(
            np.ascontiguousarray(sph['positions'], dtype=np.float32),
            np.ascontiguousarray(sph['indices'], dtype=np.uint32),
            normals=np.ascontiguousarray(sph['normals'], dtype=np.float32),
            base_color=(1.0, 0.78, 0.40, 1.0), metallic=0.0, roughness=0.35,
            emissive=(1.0, 0.72, 0.30))
        scene.add(core)
        scene.add_directional_light(direction=(-0.5, -0.8, -0.4),
                                    intensity=100000.0,
                                    color=(1.0, 0.95, 0.8))
        scene.add_directional_light(direction=(0.6, -0.3, -0.5),
                                    intensity=50000.0,
                                    color=(0.7, 0.85, 1.0))
        scene.add_point_light(position=(0.0, 0.0, 5.0), intensity=150000.0,
                              color=(1.0, 0.83, 0.48), range=12.0)
        cam = renderer.create_camera()
        cam.set_perspective(fov_y_deg=60.0, aspect=args.w / args.h,
                            near=0.1, far=100.0)
        cam.position = (0.0, 0.0, 3.8)
        cam.look_at((0.0, 0.0, 0.0))
        scene.camera = cam
        target = renderer.create_render_target(width=args.w, height=args.h)
        print(f'setup took {time.time() - t0:.1f}s', flush=True)
        times = []
        for f in range(args.frames):
            ft0 = time.time()
            knot_model.rotation_euler_deg = (34.38, 360.0 * f / args.frames, 0.0)
            renderer.render(scene, target)
            img = Image.fromarray(target.read())
            img.save(os.path.join(args.out, f'frame_{f:04d}.png'))
            times.append(time.time() - ft0)
            if f in (0, 1) or (f + 1) % 100 == 0:
                print(f'frame {f + 1}/{args.frames} '
                      f'{times[-1]:.3f}s', flush=True)
        times = np.array(times)
        print(f'RENDER_FRAMES={args.frames}', flush=True)
        print(f'RENDER_TOTAL={times.sum():.1f}s', flush=True)
        print(f'RENDER_AVG={times[1:].mean():.4f}s/frame '
              f'(excl frame 0 warmup {times[0]:.3f}s)', flush=True)
        print(f'RENDER_MEDIAN={np.median(times[1:]):.4f}s/frame', flush=True)


if __name__ == '__main__':
    main()
