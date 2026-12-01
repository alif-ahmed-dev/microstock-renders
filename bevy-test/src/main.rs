// Bevy 0.20 headless gold torus-knot test.
// Adapted from Bevy's official `externally_driven_headless_renderer`
// example: DefaultPlugins with no window, WinitPlugin disabled, the
// update loop pumped manually, one Screenshot per frame to PNG.
// Same scene as the Godot v2 test: (2,3) trefoil knot (parallel-transport
// tube), gold PBR metal, emissive core sphere, key+rim directional
// lights + front point light, camera z=3.8, fov 60, pure black clear.
// One full Y turn over N frames (N=900 => 15 s @ 60 fps).
// Usage: bevy-knot --frames 900 --out out/ --w 1280 --h 720
use bevy::{
    app::SubApps,
    asset::RenderAssetUsages,
    camera::{PerspectiveProjection, Projection, RenderTarget},
    image::Image,
    prelude::*,
    render::{
        mesh::{Indices, Mesh, PrimitiveTopology},
        render_resource::{PollType, TextureFormat},
        renderer::RenderDevice,
        view::screenshot::{save_to_disk, Screenshot},
        RenderPlugin,
    },
    window::ExitCondition,
    winit::WinitPlugin,
};
use std::{
    env,
    f32::consts::{PI, TAU},
    fs,
    path::PathBuf,
    time::{Duration, Instant},
};

#[derive(Component)]
struct KnotMarker;

// ---- torus knot geometry (port of the Godot v2 parallel-transport tube) ----
fn build_torus_knot() -> (Vec<[f32; 3]>, Vec<[f32; 3]>, Vec<u32>) {
    let (p, q) = (2.0f32, 3.0f32);
    let (scale, tube_r) = (0.5f32, 0.28f32);
    let (tubular, radial) = (360usize, 20usize);
    let mut pts = Vec::with_capacity(tubular);
    for i in 0..tubular {
        let t = TAU * i as f32 / tubular as f32;
        let a = 2.0 + (q * t).cos();
        pts.push(Vec3::new(a * (p * t).cos(), a * (p * t).sin(), (q * t).sin()) * scale);
    }
    let mut tang = Vec::with_capacity(tubular);
    for i in 0..tubular {
        let prev = pts[(i + tubular - 1) % tubular];
        let next = pts[(i + 1) % tubular];
        tang.push((next - prev).normalize());
    }
    let mut norms = vec![Vec3::ZERO; tubular];
    let mut r = Vec3::Y;
    if tang[0].y.abs() > 0.9 {
        r = Vec3::X;
    }
    norms[0] = (r - tang[0] * r.dot(tang[0])).normalize();
    for i in 1..tubular {
        let n = norms[i - 1] - tang[i] * norms[i - 1].dot(tang[i]);
        norms[i] = n.normalize();
    }
    let mut n_end = norms[tubular - 1] - tang[0] * norms[tubular - 1].dot(tang[0]);
    n_end = n_end.normalize();
    let twist = norms[0].cross(n_end).dot(tang[0]).atan2(norms[0].dot(n_end));
    let mut verts = Vec::with_capacity(tubular * radial);
    let mut vnorms = Vec::with_capacity(tubular * radial);
    for i in 0..tubular {
        let mut ni = norms[i];
        let mut bi = tang[i].cross(ni);
        let tw = twist * i as f32 / tubular as f32;
        ni = ni * tw.cos() + bi * tw.sin();
        bi = tang[i].cross(ni);
        for j in 0..radial {
            let ang = TAU * j as f32 / radial as f32;
            let d = ni * ang.cos() + bi * ang.sin();
            verts.push((pts[i] + d * tube_r).to_array());
            vnorms.push(d.to_array());
        }
    }
    let mut idx = Vec::with_capacity(tubular * radial * 6);
    for i in 0..tubular {
        let i2 = (i + 1) % tubular;
        for j in 0..radial {
            let j2 = (j + 1) % radial;
            let a = (i * radial + j) as u32;
            let b = (i2 * radial + j) as u32;
            let c = (i2 * radial + j2) as u32;
            let d = (i * radial + j2) as u32;
            idx.extend_from_slice(&[a, d, b, b, d, c]);
        }
    }
    (verts, vnorms, idx)
}

fn spawn_knot_scene(
    mut commands: Commands,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<StandardMaterial>>,
) {
    let (verts, vnorms, idx) = build_torus_knot();
    let mut mesh = Mesh::new(
        PrimitiveTopology::TriangleList,
        RenderAssetUsages::RENDER_WORLD,
    );
    mesh.insert_attribute(Mesh::ATTRIBUTE_POSITION, verts);
    mesh.insert_attribute(Mesh::ATTRIBUTE_NORMAL, vnorms);
    mesh.insert_indices(Indices::U32(idx));
    let gold = materials.add(StandardMaterial {
        base_color: Color::srgb(0.95, 0.78, 0.30),
        metallic: 0.9,
        perceptual_roughness: 0.1,
        ..default()
    });
    commands.spawn((
        KnotMarker,
        Mesh3d(meshes.add(mesh)),
        MeshMaterial3d(gold),
        Transform::from_rotation(Quat::from_rotation_x(0.6)),
    ));
    let core_mat = materials.add(StandardMaterial {
        base_color: Color::srgb(1.0, 0.78, 0.40),
        metallic: 0.0,
        perceptual_roughness: 0.35,
        emissive: LinearRgba::new(2.0, 1.44, 0.6, 1.0),
        ..default()
    });
    commands.spawn((
        Mesh3d(meshes.add(Sphere::new(0.2))),
        MeshMaterial3d(core_mat),
        Transform::IDENTITY,
    ));
    commands.spawn((
        DirectionalLight {
            illuminance: 50000.0,
            color: Color::srgb(1.0, 0.95, 0.8),
            ..default()
        },
        Transform::from_rotation(Quat::from_euler(
            EulerRot::XYZ,
            -0.7,
            0.6,
            0.0,
        )),
    ));
    commands.spawn((
        DirectionalLight {
            illuminance: 25000.0,
            color: Color::srgb(0.7, 0.85, 1.0),
            ..default()
        },
        Transform::from_rotation(Quat::from_euler(EulerRot::XYZ, -0.4, -2.4, 0.0)),
    ));
    commands.spawn((
        PointLight {
            intensity: 150000.0,
            color: Color::srgb(1.0, 0.83, 0.48),
            range: 12.0,
            ..default()
        },
        Transform::from_xyz(0.0, 0.0, 5.0),
    ));
    commands.insert_resource(AmbientLight {
        color: Color::srgb(0.4, 0.35, 0.25),
        brightness: 500.0,
        ..default()
    });
    commands.insert_resource(ClearColor(Color::BLACK));
}

struct BevyWrapper(SubApps);

impl BevyWrapper {
    fn new() -> Self {
        let render_plugin = RenderPlugin {
            synchronous_pipeline_compilation: true,
            ..default()
        };
        let window_plugin = WindowPlugin {
            primary_window: None,
            exit_condition: ExitCondition::DontExit,
            ..default()
        };
        let mut app = App::new();
        app.add_plugins(
            DefaultPlugins
                .set(window_plugin)
                .set(render_plugin)
                .disable::<WinitPlugin>(),
        )
        .add_systems(Startup, spawn_knot_scene);
        app.finish();
        app.cleanup();
        Self(std::mem::take(app.sub_apps_mut()))
    }

    fn new_render_target(&mut self, width: u32, height: u32) -> RenderTarget {
        let mut target = Image::new_target_texture(
            width,
            height,
            TextureFormat::Rgba8UnormSrgb,
            None,
        );
        target.asset_usage = RenderAssetUsages::RENDER_WORLD;
        self.0
            .main
            .world_mut()
            .resource_mut::<Assets<Image>>()
            .add(target)
            .into()
    }

    fn spawn_camera(&mut self, target: RenderTarget, width: u32, height: u32) -> Entity {
        self.0
            .main
            .world_mut()
            .spawn((
                Camera3d::default(),
                Projection::Perspective(PerspectiveProjection {
                    fov: 60f32.to_radians(),
                    aspect_ratio: width as f32 / height as f32,
                    near: 0.1,
                    far: 100.0,
                    ..default()
                }),
                target,
                Transform::from_xyz(0.0, 0.0, 3.8).looking_at(Vec3::ZERO, Vec3::Y),
            ))
            .id()
    }

    fn update(&mut self) {
        self.0.update();
        self.0
            .main
            .world()
            .resource::<RenderDevice>()
            .wgpu_device()
            .poll(PollType::Wait {
                submission_index: None,
                timeout: None,
            })
            .unwrap();
    }

    fn screenshot(&mut self, target: RenderTarget, path: String) {
        self.0
            .main
            .world_mut()
            .spawn(Screenshot::image(
                target.as_image().unwrap().clone(),
            ))
            .observe(save_to_disk(path));
    }
}

fn main() {
    let mut frames = 900usize;
    let mut out = PathBuf::from("out");
    let mut w = 1280u32;
    let mut h = 720u32;
    let mut it = env::args().skip(1);
    while let Some(a) = it.next() {
        match a.as_str() {
            "--frames" => frames = it.next().unwrap().parse().unwrap(),
            "--out" => out = PathBuf::from(it.next().unwrap()),
            "--w" => w = it.next().unwrap().parse().unwrap(),
            "--h" => h = it.next().unwrap().parse().unwrap(),
            _ => {}
        }
    }
    fs::create_dir_all(&out).unwrap();
    let out_abs = fs::canonicalize(&out).unwrap();

    let t0 = Instant::now();
    let mut bw = BevyWrapper::new();
    let target = bw.new_render_target(w, h);
    bw.spawn_camera(target.clone(), w, h);
    // Warm-up update runs Startup (spawns the scene) and compiles pipelines.
    bw.update();
    println!("setup took {:.1}s", t0.elapsed().as_secs_f32());

    let knot_entity = {
        let world = bw.0.main.world_mut();
        let mut q = world.query::<(Entity, &KnotMarker)>();
        q.iter(world).next().map(|(e, _)| e).expect("knot not found")
    };

    let mut times: Vec<f32> = Vec::with_capacity(frames);
    for f in 0..frames {
        let ft0 = Instant::now();
        let angle = TAU * f as f32 / frames as f32;
        {
            let world = bw.0.main.world_mut();
            let mut t = world.get_mut::<Transform>(knot_entity).unwrap();
            t.rotation = Quat::from_rotation_y(angle) * Quat::from_rotation_x(0.6);
        }
        let path = out_abs.join(format!("frame_{:04}.png", f));
        bw.screenshot(target.clone(), path.to_string_lossy().into_owned());
        bw.update();
        times.push(ft0.elapsed().as_secs_f32());
        if f == 0 || (f + 1) % 100 == 0 {
            println!("frame {}/{} {:.3}s", f + 1, frames, times[f]);
        }
    }
    // Let async screenshot readbacks + disk writes finish.
    for _ in 0..5 {
        bw.update();
    }
    let deadline = Instant::now() + Duration::from_secs(120);
    loop {
        let n = fs::read_dir(&out_abs).unwrap().count();
        if n >= frames || Instant::now() > deadline {
            println!("files on disk: {n}/{frames}");
            break;
        }
        std::thread::sleep(Duration::from_millis(500));
    }
    let total: f32 = times.iter().sum();
    let avg = if frames > 1 {
        times[1..].iter().sum::<f32>() / (frames - 1) as f32
    } else {
        times[0]
    };
    let mut sorted = times[1..].to_vec();
    sorted.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let median = sorted[sorted.len() / 2];
    println!("RENDER_FRAMES={frames}");
    println!("RENDER_TOTAL={total:.1}s");
    println!("RENDER_AVG={avg:.4}s/frame (excl frame 0 warmup {:.3}s)", times[0]);
    println!("RENDER_MEDIAN={median:.4}s/frame");
}
