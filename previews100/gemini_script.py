import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

CONFIG = {
    "fps": 30,
    "frame_start": 0,
    "frame_end": 299,
    "render_frame": 75,
    "width": 1920,
    "height": 1080,
    "samples": 96,
    "noise_threshold": 0.015,
    "motion_blur_shutter": 0.5,
    "preview720_frames": 12,
    "clips": {
        "carbon": {
            "label": "1_CARBON_FIBRE_TITANIUM_SEAM",
            "title": "1 CARBON FIBRE + TITANIUM SEAM",
            "lens_mm": 85.0,
            "fstop": 4.5,
            "cam_pos": (-0.085, -0.240, 0.145),
            "target": (0.018, 0.000, 0.012),
            "yaw_deg": -28.0,
            "pitch_deg": 24.0,
            "push_fraction": 0.04,
            "light_sweep_deg": 12.0,
            "twill_scale": 140.0,
            "twill_bump": 0.045,
            "clearcoat": 0.70,
            "clearcoat_rough": 0.11,
            "carbon_rough": 0.30,
            "ti_rough": 0.27,
            "bg_hex": "#14171C",
            "key_kelvin": 5000,
        },
        "fibre": {
            "label": "2_FIBRE_OPTIC_PORT_MACRO",
            "title": "2 FIBRE OPTIC PORT MACRO",
            "lens_mm": 75.0,
            "fstop": 4.0,
            "cam_pos": (0.095, -0.225, 0.135),
            "target": (-0.025, 0.000, 0.018),
            "arc_deg": 5.0,
            "depth_push_m": 0.012,
            "port_count": 4,
            "port_rough": 0.34,
            "strand_ior": 1.48,
            "strand_trans": 0.90,
            "tip_kelvin": 5400,
            "bg_hex": "#0B0E13",
            "key_kelvin": 5000,
        },
        "concrete": {
            "label": "3_CONCRETE_STEEL_CORNER",
            "title": "3 CONCRETE + STEEL CORNER",
            "lens_mm": 65.0,
            "fstop": 5.6,
            "cam_pos": (-0.820, -1.350, 0.740),
            "target": (0.140, 0.120, 0.420),
            "shadow_sweep_deg": 18.0,
            "conc_rough": 0.78,
            "conc_bump": 0.070,
            "steel_rough": 0.30,
            "bg_hex": "#22262B",
            "key_kelvin": 4850,
        },
    },
}


# ---------------------------------------------------------------------------
# Shared Scene, Node, Geometry & Validation Helpers
# ---------------------------------------------------------------------------

def parse_cli_args():
    argv = sys.argv
    if "--" in argv:
        cli_argv = argv[argv.index("--") + 1 :]
    else:
        cli_argv = []
    parser = argparse.ArgumentParser(description="Batch 1g Blender 4.x Gate 3 Fix Generator")
    parser.add_argument("--out", required=True, type=str, help="Output directory path")
    parser.add_argument(
        "--only",
        default="all",
        choices=["all", "carbon", "fibre", "concrete"],
        help="Clip key to generate",
    )
    parser.add_argument("--samples", type=int, default=CONFIG["samples"])
    parser.add_argument("--width", type=int, default=CONFIG["width"])
    parser.add_argument("--height", type=int, default=CONFIG["height"])
    parser.add_argument(
        "--preview720",
        action="store_true",
        help="Also render a short 1280x720 preview strip from frames 0..N-1 (0..299 loop setup remains active)",
    )
    return parser.parse_args(cli_argv)


def reset_scene_clean(clip_key: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = bpy.data.collections.new(f"COL_{clip_key.upper()}")
    scene.collection.children.link(col)
    return scene, col


def link_obj(col, obj):
    col.objects.link(obj)
    for c in list(obj.users_collection):
        if c != col:
            c.objects.unlink(obj)
    return obj


def set_smooth_shading(obj, auto_angle_deg: float = 35.0):
    if obj.type != "MESH" or obj.data is None:
        return
    mesh = obj.data
    n_polys = len(mesh.polygons)
    if n_polys > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * n_polys)
    if hasattr(mesh, "use_auto_smooth"):
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = math.radians(auto_angle_deg)
    mesh.update()


def apply_scale_and_check(obj):
    if obj.type != "MESH":
        return
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.select_set(False)
    for axis, val in enumerate(obj.scale):
        assert abs(val - 1.0) < 1e-5, f"Non-unit scale on {obj.name} axis {axis}: {val}"


def hex_to_rgba(hex_str: str, alpha: float = 1.0):
    h = hex_str.lstrip("#")
    assert len(h) == 6, f"Invalid hex colour: {hex_str}"
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    # Convert sRGB to linear approximation for shader/world inputs
    def to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (to_lin(r), to_lin(g), to_lin(b), alpha)


def kelvin_to_rgba(kelvin: int):
    # Tanner Helland approximation in [0..1] sRGB-like space for area light tint
    temp = max(2000.0, min(10000.0, float(kelvin))) / 100.0
    if temp <= 66.0:
        red = 1.0
        green = max(0.0, min(1.0, (99.4708025861 * math.log(temp) - 161.1195681661) / 255.0))
        if temp <= 19.0:
            blue = 0.0
        else:
            blue = max(0.0, min(1.0, (138.5177312231 * math.log(temp - 10.0) - 305.0447927307) / 255.0))
    else:
        red = max(0.0, min(1.0, (329.698727446 * ((temp - 60.0) ** -0.1332047592)) / 255.0))
        green = max(0.0, min(1.0, (288.1221695283 * ((temp - 60.0) ** -0.0755148492)) / 255.0))
        blue = 1.0
    return (red, green, blue, 1.0)


def set_bsdf_input(bsdf, names, value):
    if isinstance(names, str):
        names = [names]
    for name in names:
        if name in bsdf.inputs:
            inp = bsdf.inputs[name]
            try:
                inp.default_value = value
                return inp
            except TypeError:
                if len(value) == 3 and len(inp.default_value) == 4:
                    inp.default_value = (value[0], value[1], value[2], 1.0)
                    return inp
                raise
    return None


def get_bsdf_input(bsdf, names):
    if isinstance(names, str):
        names = [names]
    for name in names:
        if name in bsdf.inputs:
            return bsdf.inputs[name]
    return None


def make_bevel_box(col, name, dims_xyz, loc_xyz, rot_deg_xyz=(0.0, 0.0, 0.0), bevel_w=0.002, segs=3):
    sx, sy, sz = dims_xyz
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_xyz)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (sx, sy, sz)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg_xyz], "XYZ")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel_w > 0.0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel_w
        bev.segments = segs
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(30.0)
        bpy.ops.object.modifier_apply(modifier=bev.name)
    set_smooth_shading(obj, 35.0)
    apply_scale_and_check(obj)
    return link_obj(col, obj)


def make_cylinder(col, name, radius, depth, loc_xyz, rot_deg_xyz=(0.0, 0.0, 0.0), verts=48, bevel_w=0.001):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc_xyz)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg_xyz], "XYZ")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel_w > 0.0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel_w
        bev.segments = 2
        bpy.ops.object.modifier_apply(modifier=bev.name)
    set_smooth_shading(obj, 35.0)
    apply_scale_and_check(obj)
    return link_obj(col, obj)


def add_area_light(col, name, size_x, size_y, energy, kelvin, loc_xyz, target_xyz, spread_deg=None):
    ldata = bpy.data.lights.new(name=f"{name}_DATA", type="AREA")
    ldata.shape = "RECTANGLE" if abs(size_x - size_y) > 1e-5 else "SQUARE"
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.energy = energy
    ldata.color = kelvin_to_rgba(kelvin)[:3]  # FIX: light color is RGB, kelvin helper returns RGBA
    if spread_deg is not None and hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = Vector(loc_xyz)
    direction = Vector(target_xyz) - Vector(loc_xyz)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return link_obj(col, lobj)


def create_tracked_camera(col, name, loc_xyz, target_xyz, lens_mm, fstop):
    cdata = bpy.data.cameras.new(name=f"{name}_DATA")
    cdata.lens = lens_mm
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 100.0
    cdata.dof.use_dof = True
    cdata.dof.aperture_fstop = fstop
    cam_obj = bpy.data.objects.new(name=name, object_data=cdata)
    cam_obj.location = Vector(loc_xyz)
    link_obj(col, cam_obj)

    empty = bpy.data.objects.new(name=f"{name}_TARGET", object_data=None)
    empty.location = Vector(target_xyz)
    empty.empty_display_size = 0.02
    link_obj(col, empty)

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    dist = (Vector(target_xyz) - Vector(loc_xyz)).length
    cdata.dof.focus_distance = max(0.02, dist)
    return cam_obj, empty


def add_driver(data_path_owner, prop_name: str, expr: str, index: int = -1):
    if index >= 0:
        fcurve = data_path_owner.driver_add(prop_name, index)
    else:
        fcurve = data_path_owner.driver_add(prop_name)
    drv = fcurve.driver
    drv.type = "SCRIPTED"
    drv.expression = expr
    # Clear default variables and bind 'frame' explicitly
    while len(drv.variables) > 0:
        drv.variables.remove(drv.variables[0])
    var = drv.variables.new()
    var.name = "frame"
    var.type = "SINGLE_PROP"
    target = var.targets[0]
    target.id_type = "SCENE"
    target.id = bpy.context.scene
    target.data_path = "frame_current"
    return fcurve


def configure_render_and_color(scene, width: int, height: int, samples: int, noise_thresh: float, shutter: float, bg_hex: str):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = noise_thresh
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 12
    scene.cycles.transparent_max_bounces = 8

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = CONFIG["fps"]
    scene.frame_start = CONFIG["frame_start"]
    scene.frame_end = CONFIG["frame_end"]

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = shutter
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # AgX colour management with fallback for environments lacking AgX
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.look = "None"
        except Exception:
            pass
    scene.view_settings.exposure = 0.0

    world = bpy.data.worlds.new(name="WORLD_GATE3")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = hex_to_rgba(bg_hex)
    bg.inputs["Strength"].default_value = 0.35
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def validate_and_render(scene, col, cam_obj, out_dir: Path, clip_key: str, args):
    out_dir.mkdir(parents=True, exist_ok=True)
    assert out_dir.exists() and os.access(out_dir, os.W_OK), f"Output directory not writable: {out_dir}"

    assert scene.camera is not None and scene.camera == cam_obj, "Active scene camera mismatch"
    assert scene.render.resolution_x == args.width and scene.render.resolution_y == args.height
    assert scene.render.fps == CONFIG["fps"]
    assert scene.frame_start == 0 and scene.frame_end == 299
    assert "AgX" in scene.view_settings.view_transform or scene.view_settings.view_transform == "Filmic"

    mesh_objs = [o for o in col.objects if o.type == "MESH"]
    assert len(mesh_objs) >= 2, f"Expected structured geometry for {clip_key}, found {len(mesh_objs)}"
    for m in mesh_objs:
        assert len(m.data.materials) > 0, f"Mesh {m.name} has no assigned material"
        for slot in m.material_slots:
            assert slot.material is not None, f"Empty material slot on {m.name}"

    label = CONFIG["clips"][clip_key]["label"]
    still_path = out_dir / f"{label}_gate3_still.png"
    blend_path = out_dir / f"{label}_gate3.blend"
    manifest_path = out_dir / f"{label}_manifest.json"

    scene.frame_set(CONFIG["render_frame"])
    scene.render.filepath = str(still_path)
    bpy.ops.render.render(write_still=True)
    assert still_path.exists() and still_path.stat().st_size > 0, f"Failed to write still: {still_path}"

    if args.preview720:
        prev_dir = out_dir / f"{label}_preview720"
        prev_dir.mkdir(parents=True, exist_ok=True)
        orig_x, orig_y, orig_s = scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples
        orig_start, orig_end = scene.frame_start, scene.frame_end
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        scene.cycles.samples = max(32, min(48, args.samples // 2))
        scene.frame_start = 0
        scene.frame_end = min(CONFIG["frame_end"], CONFIG["preview720_frames"] - 1)
        scene.render.filepath = str(prev_dir / "frame_")
        bpy.ops.render.render(animation=True)
        scene.render.resolution_x = orig_x
        scene.render.resolution_y = orig_y
        scene.cycles.samples = orig_s
        scene.frame_start = orig_start
        scene.frame_end = orig_end
        scene.frame_set(CONFIG["render_frame"])

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    assert blend_path.exists() and blend_path.stat().st_size > 0, f"Failed to save blend: {blend_path}"

    manifest = {
        "clip_key": clip_key,
        "title": CONFIG["clips"][clip_key]["title"],
        "gate": "Gate 3 Hero Still",
        "blender_version": bpy.app.version_string,
        "resolution": [args.width, args.height],
        "samples": args.samples,
        "noise_threshold": scene.cycles.adaptive_threshold,
        "fps": scene.render.fps,
        "frame_range_loop": [scene.frame_start, scene.frame_end],
        "virtual_frame_300_rendered": False,
        "motion_blur_shutter": scene.render.motion_blur_shutter,
        "view_transform": scene.view_settings.view_transform,
        "denoiser_passes": "RGB_ALBEDO_NORMAL",
        "object_count_total": len(col.objects),
        "mesh_count": len(mesh_objs),
        "outputs": {
            "still_png": str(still_path),
            "blend_file": str(blend_path),
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[{clip_key.upper()}] Rendered still -> {still_path} | Saved -> {blend_path}")


# ---------------------------------------------------------------------------
# Procedural Materials & Clip Builders
# ---------------------------------------------------------------------------

def build_carbon_twill_material(cfg):
    mat = bpy.data.materials.new("MAT_CARBON_2X2_TWILL")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf_input(bsdf, ["Base Color"], (0.045, 0.048, 0.054, 1.0))
    set_bsdf_input(bsdf, ["Metallic"], 0.15)
    set_bsdf_input(bsdf, ["Roughness"], cfg["carbon_rough"])
    set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], cfg["clearcoat"])
    set_bsdf_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], cfg["clearcoat_rough"])
    set_bsdf_input(bsdf, ["Anisotropic"], 0.65)
    set_bsdf_input(bsdf, ["Anisotropic Rotation"], 0.125)  # 45 deg in [0..1] turns

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    mapping.inputs["Scale"].default_value = (cfg["twill_scale"], cfg["twill_scale"], cfg["twill_scale"])

    # 2x2 twill step pattern via Wave + Modulo/Math nodes
    wave_u = nt.nodes.new("ShaderNodeTexWave")
    wave_u.wave_type = "BANDS"
    wave_u.bands_direction = "X"
    wave_u.wave_profile = "SAW"
    wave_u.inputs["Scale"].default_value = 1.0
    wave_u.inputs["Distortion"].default_value = 0.0

    wave_v = nt.nodes.new("ShaderNodeTexWave")
    wave_v.wave_type = "BANDS"
    wave_v.bands_direction = "Y"
    wave_v.wave_profile = "SAW"
    wave_v.inputs["Scale"].default_value = 1.0
    wave_v.inputs["Distortion"].default_value = 0.0

    # Quantize to 2-tow step (0 or 1) and alternate weft/warp
    step_u = nt.nodes.new("ShaderNodeMath")
    step_u.operation = "GREATER_THAN"
    step_u.inputs[1].default_value = 0.5

    step_v = nt.nodes.new("ShaderNodeMath")
    step_v.operation = "GREATER_THAN"
    step_v.inputs[1].default_value = 0.5

    # Diagonal 2x2 twill phase: (u_step + v_step) mod 2
    add_uv = nt.nodes.new("ShaderNodeMath")
    add_uv.operation = "ADD"

    mod_2 = nt.nodes.new("ShaderNodeMath")
    mod_2.operation = "PINGPONG"
    mod_2.inputs[1].default_value = 1.0

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = cfg["twill_bump"]
    bump.inputs["Distance"].default_value = 0.0005

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave_u.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave_v.inputs["Vector"])
    nt.links.new(wave_u.outputs["Fac"], step_u.inputs[0])
    nt.links.new(wave_v.outputs["Fac"], step_v.inputs[0])
    nt.links.new(step_u.outputs["Value"], add_uv.inputs[0])
    nt.links.new(step_v.outputs["Value"], add_uv.inputs[1])
    nt.links.new(add_uv.outputs["Value"], mod_2.inputs[0])
    nt.links.new(mod_2.outputs["Value"], bump.inputs["Height"])

    n_inp = get_bsdf_input(bsdf, ["Normal"])
    if n_inp:
        nt.links.new(bump.outputs["Normal"], n_inp)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_brushed_metal_material(name: str, base_rgba, metallic: float, roughness: float, bump_strength: float = 0.025):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf_input(bsdf, ["Base Color"], base_rgba)
    set_bsdf_input(bsdf, ["Metallic"], metallic)
    set_bsdf_input(bsdf, ["Roughness"], roughness)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (12.0, 120.0, 12.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 8.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.6

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.2
    map_r.inputs["From Max"].default_value = 0.8
    map_r.inputs["To Min"].default_value = max(0.05, roughness - 0.04)
    map_r.inputs["To Max"].default_value = min(0.95, roughness + 0.04)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0004

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    r_inp = get_bsdf_input(bsdf, ["Roughness"])
    if r_inp:
        nt.links.new(map_r.outputs["Result"], r_inp)
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    n_inp = get_bsdf_input(bsdf, ["Normal"])
    if n_inp:
        nt.links.new(bump.outputs["Normal"], n_inp)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_fibre_strand_material(cfg):
    mat = bpy.data.materials.new("MAT_FIBRE_STRAND")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf_input(bsdf, ["Base Color"], (0.68, 0.78, 0.86, 1.0))
    set_bsdf_input(bsdf, ["Metallic"], 0.0)
    set_bsdf_input(bsdf, ["Roughness"], 0.06)
    set_bsdf_input(bsdf, ["IOR"], cfg["strand_ior"])
    set_bsdf_input(bsdf, ["Transmission Weight", "Transmission"], cfg["strand_trans"])

    em_inp = get_bsdf_input(bsdf, ["Emission Color", "Emission"])
    if em_inp:
        em_inp.default_value = kelvin_to_rgba(cfg["tip_kelvin"])
    em_str = get_bsdf_input(bsdf, ["Emission Strength"])
    if em_str:
        em_str.default_value = 0.45

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_concrete_material(cfg):
    mat = bpy.data.materials.new("MAT_ARCHITECTURAL_CONCRETE")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf_input(bsdf, ["Metallic"], 0.0)
    set_bsdf_input(bsdf, ["Roughness"], cfg["conc_rough"])

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Macro trowel variation + fine pores in #5A5E62..#7A7E82 linear range
    trowel = nt.nodes.new("ShaderNodeTexNoise")
    trowel.inputs["Scale"].default_value = 3.5
    trowel.inputs["Detail"].default_value = 5.0
    trowel.inputs["Roughness"].default_value = 0.65

    pores = nt.nodes.new("ShaderNodeTexNoise")
    pores.inputs["Scale"].default_value = 85.0
    pores.inputs["Detail"].default_value = 8.0
    pores.inputs["Roughness"].default_value = 0.75

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = hex_to_rgba("#5A5E62")
    mix_col.inputs["B"].default_value = hex_to_rgba("#7A7E82")

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.2
    map_r.inputs["From Max"].default_value = 0.8
    map_r.inputs["To Min"].default_value = 0.70
    map_r.inputs["To Max"].default_value = 0.85

    add_h = nt.nodes.new("ShaderNodeMath")
    add_h.operation = "MULTIPLY_ADD"
    add_h.inputs[1].default_value = 0.35

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = cfg["conc_bump"]
    bump.inputs["Distance"].default_value = 0.003

    nt.links.new(tc.outputs["Object"], trowel.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], pores.inputs["Vector"])
    nt.links.new(trowel.outputs["Fac"], mix_col.inputs["Factor"])
    c_inp = get_bsdf_input(bsdf, ["Base Color"])
    if c_inp:
        nt.links.new(mix_col.outputs["Result"], c_inp)

    nt.links.new(trowel.outputs["Fac"], map_r.inputs["Value"])
    r_inp = get_bsdf_input(bsdf, ["Roughness"])
    if r_inp:
        nt.links.new(map_r.outputs["Result"], r_inp)

    nt.links.new(pores.outputs["Fac"], add_h.inputs[0])
    nt.links.new(trowel.outputs["Fac"], add_h.inputs[2])
    nt.links.new(add_h.outputs["Value"], bump.inputs["Height"])
    n_inp = get_bsdf_input(bsdf, ["Normal"])
    if n_inp:
        nt.links.new(bump.outputs["Normal"], n_inp)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_carbon_clip(scene, col, args):
    cfg = CONFIG["clips"]["carbon"]
    mat_carbon = build_carbon_twill_material(cfg)
    mat_ti = build_brushed_metal_material("MAT_BRUSHED_TITANIUM", (0.22, 0.24, 0.28, 1.0), 1.0, cfg["ti_rough"], 0.025)
    mat_bolt = build_brushed_metal_material("MAT_TITANIUM_BOLT", (0.30, 0.32, 0.36, 1.0), 1.0, 0.22, 0.015)

    # Diagonal assembly rotated around Z so seam runs diagonally with clean copy space
    rig = bpy.data.objects.new("CARBON_RIG", None)
    rig.location = (0.0, 0.0, 0.0)
    rig.rotation_euler = (0.0, 0.0, math.radians(cfg["yaw_deg"]))
    link_obj(col, rig)
    add_driver(
        rig,
        "rotation_euler",
        f"radians({cfg['yaw_deg']} + 2.0 * sin(2.0 * pi * (frame / 300.0)))",
        index=2,
    )

    # Left carbon weave panel (0.14m x 0.14m x 0.006m)
    c_panel = make_bevel_box(col, "CARBON_TWILL_PANEL", (0.140, 0.140, 0.006), (-0.072, 0.0, 0.003), bevel_w=0.0006)
    c_panel.parent = rig
    c_panel.data.materials.append(mat_carbon)

    # Right titanium plate meeting along X=0 seam (0.14m x 0.14m x 0.007m)
    t_plate = make_bevel_box(col, "TITANIUM_SEAM_PLATE", (0.140, 0.140, 0.007), (0.072, 0.0, 0.0035), bevel_w=0.0008)
    t_plate.parent = rig
    t_plate.data.materials.append(mat_ti)

    # Recessed seam reveal strip along X=0
    seam_strip = make_bevel_box(col, "SEAM_REVEAL_GROOVE", (0.002, 0.140, 0.002), (0.0, 0.0, 0.0055), bevel_w=0.0002)
    seam_strip.parent = rig
    seam_strip.data.materials.append(mat_bolt)

    # Four low-profile hex fasteners along the titanium plate
    for idx, y_off in enumerate([-0.042, -0.014, 0.014, 0.042]):
        bolt = make_cylinder(col, f"TI_FASTENER_{idx}", radius=0.0045, depth=0.0025, loc_xyz=(0.024, y_off, 0.008), verts=6, bevel_w=0.0004)
        bolt.parent = rig
        bolt.data.materials.append(mat_bolt)

    # Soft 5000K key and subtle rim light (with periodic sweep over 0..299)
    key_light = add_area_light(
        col,
        "LIGHT_CARBON_KEY_5000K",
        size_x=0.26,
        size_y=0.14,
        energy=3.2,
        kelvin=cfg["key_kelvin"],
        loc_xyz=(-0.14, -0.18, 0.22),
        target_xyz=(0.01, 0.0, 0.005),
        spread_deg=75.0,
    )
    add_driver(
        key_light,
        "location",
        f"-0.14 + 0.025 * sin(2.0 * pi * (frame / 300.0))",
        index=0,
    )
    add_area_light(
        col,
        "LIGHT_CARBON_RIM_5200K",
        size_x=0.18,
        size_y=0.08,
        energy=1.6,
        kelvin=5200,
        loc_xyz=(0.16, 0.14, 0.14),
        target_xyz=(0.0, 0.0, 0.005),
    )

    cam_obj, target_empty = create_tracked_camera(col, "CAM_CARBON", cfg["cam_pos"], cfg["target"], cfg["lens_mm"], cfg["fstop"])
    target_empty.rotation_euler = (math.radians(cfg["pitch_deg"]), 0.0, 0.0)
    # 4% periodic distance push-in over 300 frames (frame 300 == frame 0)
    base_vec = Vector(cfg["cam_pos"]) - Vector(cfg["target"])
    add_driver(
        cam_obj,
        "location",
        f"{target_empty.location.x} + ({base_vec.x}) * (1.0 - {cfg['push_fraction'] * 0.5} * (1.0 - cos(2.0 * pi * (frame / 300.0))))",
        index=0,
    )
    add_driver(
        cam_obj,
        "location",
        f"{target_empty.location.y} + ({base_vec.y}) * (1.0 - {cfg['push_fraction'] * 0.5} * (1.0 - cos(2.0 * pi * (frame / 300.0))))",
        index=1,
    )
    add_driver(
        cam_obj,
        "location",
        f"{target_empty.location.z} + ({base_vec.z}) * (1.0 - {cfg['push_fraction'] * 0.5} * (1.0 - cos(2.0 * pi * (frame / 300.0))))",
        index=2,
    )
    scene.camera = cam_obj
    return cam_obj


def build_fibre_clip(scene, col, args):
    cfg = CONFIG["clips"]["fibre"]
    mat_housing = build_brushed_metal_material("MAT_PORT_HOUSING_ANODIZED", (0.06, 0.07, 0.09, 1.0), 1.0, cfg["port_rough"], 0.02)
    mat_ferrule = build_brushed_metal_material("MAT_FERRULE_STEEL", (0.52, 0.55, 0.60, 1.0), 1.0, 0.22, 0.015)
    mat_strand = build_fibre_strand_material(cfg)

    rig = bpy.data.objects.new("FIBRE_RIG", None)
    rig.location = (0.0, 0.0, 0.0)
    rig.rotation_euler = (0.0, 0.0, math.radians(-32.0))
    link_obj(col, rig)
    # Slow 5-degree arc loop over 300 frames
    add_driver(
        rig,
        "rotation_euler",
        f"radians(-32.0 + {cfg['arc_deg'] * 0.5} * sin(2.0 * pi * (frame / 300.0)))",
        index=2,
    )

    # Anodized chassis block (0.18m wide x 0.055m high x 0.065m deep)
    chassis = make_bevel_box(col, "OPTICAL_CHASSIS", (0.180, 0.065, 0.055), (0.0, 0.0, 0.0275), bevel_w=0.0012)
    chassis.parent = rig
    chassis.data.materials.append(mat_housing)

    # Row of 4 precision ports + ferrules + slim curved fibre-optic strands
    x_positions = [-0.054, -0.018, 0.018, 0.054]
    for i, px in enumerate(x_positions):
        port_collar = make_cylinder(
            col,
            f"PORT_COLLAR_{i}",
            radius=0.0095,
            depth=0.012,
            loc_xyz=(px, -0.034, 0.028),
            rot_deg_xyz=(90.0, 0.0, 0.0),
            verts=32,
            bevel_w=0.0005,
        )
        port_collar.parent = rig
        port_collar.data.materials.append(mat_housing)

        ferrule = make_cylinder(
            col,
            f"FERRULE_{i}",
            radius=0.0042,
            depth=0.016,
            loc_xyz=(px, -0.044, 0.028),
            rot_deg_xyz=(90.0, 0.0, 0.0),
            verts=24,
            bevel_w=0.0003,
        )
        ferrule.parent = rig
        ferrule.data.materials.append(mat_ferrule)

        # Slim structured fibre strand curve sweeping forward and curving gently
        curve_data = bpy.data.curves.new(name=f"FIBRE_STRAND_CURVE_{i}", type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.bevel_depth = 0.0016
        curve_data.bevel_resolution = 6
        spline = curve_data.splines.new("BEZIER")
        pts = [
            (px, -0.052, 0.028),
            (px + 0.004 * (i - 1.5), -0.095, 0.022),
            (px + 0.012 * (i - 1.5), -0.145, 0.012),
        ]
        spline.bezier_points.add(len(pts) - 1)
        for idx_p, co in enumerate(pts):
            bp = spline.bezier_points[idx_p]
            bp.co = co
            bp.handle_left_type = "AUTO"
            bp.handle_right_type = "AUTO"
        strand_obj = bpy.data.objects.new(f"FIBRE_STRAND_{i}", curve_data)
        strand_obj.parent = rig
        strand_obj.data.materials.append(mat_strand)
        link_obj(col, strand_obj)

    add_area_light(
        col,
        "LIGHT_FIBRE_KEY_5000K",
        size_x=0.22,
        size_y=0.12,
        energy=2.6,
        kelvin=cfg["key_kelvin"],
        loc_xyz=(0.14, -0.18, 0.20),
        target_xyz=(0.0, -0.04, 0.025),
        spread_deg=70.0,
    )
    add_area_light(
        col,
        "LIGHT_FIBRE_RIM_5800K",
        size_x=0.14,
        size_y=0.06,
        energy=1.5,
        kelvin=5800,
        loc_xyz=(-0.15, -0.10, 0.16),
        target_xyz=(0.0, -0.03, 0.028),
    )

    cam_obj, target_empty = create_tracked_camera(col, "CAM_FIBRE", cfg["cam_pos"], cfg["target"], cfg["lens_mm"], cfg["fstop"])
    # Gentle depth push loop over 0..299
    base_vec = Vector(cfg["cam_pos"]) - Vector(cfg["target"])
    add_driver(
        cam_obj,
        "location",
        f"{target_empty.location.x} + ({base_vec.x}) - ({cfg['depth_push_m'] * 0.5} * (1.0 - cos(2.0 * pi * (frame / 300.0)))) * 0.35",
        index=0,
    )
    add_driver(
        cam_obj,
        "location",
        f"{target_empty.location.y} + ({base_vec.y}) + ({cfg['depth_push_m'] * 0.5} * (1.0 - cos(2.0 * pi * (frame / 300.0))))",
        index=1,
    )
    add_driver(
        cam_obj,
        "location",
        f"{target_empty.location.z} + ({base_vec.z}) - ({cfg['depth_push_m'] * 0.5} * (1.0 - cos(2.0 * pi * (frame / 300.0)))) * 0.50",
        index=2,
    )
    scene.camera = cam_obj
    return cam_obj


def build_concrete_clip(scene, col, args):
    cfg = CONFIG["clips"]["concrete"]
    mat_conc = build_concrete_material(cfg)
    mat_steel = build_brushed_metal_material("MAT_DARK_BRUSHED_STEEL", (0.14, 0.16, 0.19, 1.0), 1.0, cfg["steel_rough"], 0.02)

    # Intersecting 90-degree architectural corner walls + floor slab (no bolts, no hatch)
    floor_slab = make_bevel_box(col, "ARCH_FLOOR_SLAB", (2.40, 2.40, 0.08), (0.60, 0.60, -0.04), bevel_w=0.004)
    floor_slab.data.materials.append(mat_conc)

    wall_x = make_bevel_box(col, "ARCH_WALL_X", (1.80, 0.16, 1.40), (0.90, 0.08, 0.70), bevel_w=0.004)
    wall_x.data.materials.append(mat_conc)

    wall_y = make_bevel_box(col, "ARCH_WALL_Y", (0.16, 1.80, 1.40), (0.08, 0.90, 0.70), bevel_w=0.004)
    wall_y.data.materials.append(mat_conc)

    # Slim dark brushed steel handrail / shadow-gap trim running diagonally along wall_x
    rail_curve = bpy.data.curves.new("STEEL_HANDRAIL_CURVE", type="CURVE")
    rail_curve.dimensions = "3D"
    rail_curve.bevel_depth = 0.014
    rail_curve.bevel_resolution = 6
    sp = rail_curve.splines.new("BEZIER")
    pts = [
        (0.18, -0.035, 0.34),
        (0.68, -0.035, 0.56),
        (1.22, -0.035, 0.78),
    ]
    sp.bezier_points.add(len(pts) - 1)
    for idx_p, co in enumerate(pts):
        bp = sp.bezier_points[idx_p]
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    rail_obj = bpy.data.objects.new("DARK_STEEL_HANDRAIL", rail_curve)
    rail_obj.data.materials.append(mat_steel)
    link_obj(col, rail_obj)

    # Window-frame shadow gobo bars placed between 4850K sun/area key and corner
    gobo_rig = bpy.data.objects.new("SHADOW_GOBO_RIG", None)
    gobo_rig.location = (-0.25, -0.55, 0.85)
    link_obj(col, gobo_rig)
    add_driver(
        gobo_rig,
        "rotation_euler",
        f"radians({cfg['shadow_sweep_deg'] * 0.5} * sin(2.0 * pi * (frame / 300.0)))",
        index=1,
    )
    for g_idx, z_off in enumerate([-0.14, 0.0, 0.14]):
        mullion = make_bevel_box(col, f"WINDOW_MULLION_{g_idx}", (0.025, 0.55, 0.025), (0.0, 0.0, z_off), bevel_w=0.001)
        mullion.parent = gobo_rig
        mullion.data.materials.append(mat_steel)

    key_light = add_area_light(
        col,
        "LIGHT_CONCRETE_KEY_4850K",
        size_x=0.65,
        size_y=0.65,
        energy=140.0,
        kelvin=cfg["key_kelvin"],
        loc_xyz=(-0.65, -1.10, 1.35),
        target_xyz=(0.35, 0.15, 0.45),
        spread_deg=55.0,
    )
    add_driver(
        key_light,
        "location",
        "-0.65 + 0.08 * sin(2.0 * pi * (frame / 300.0))",
        index=0,
    )

    cam_obj, _ = create_tracked_camera(col, "CAM_CONCRETE", cfg["cam_pos"], cfg["target"], cfg["lens_mm"], cfg["fstop"])
    scene.camera = cam_obj
    return cam_obj


BUILDERS = {
    "carbon": build_carbon_clip,
    "fibre": build_fibre_clip,
    "concrete": build_concrete_clip,
}


def main():
    args = parse_cli_args()
    out_root = Path(args.out)
    keys = list(CONFIG["clips"].keys()) if args.only == "all" else [args.only]

    for key in keys:
        scene, col = reset_scene_clean(key)
        configure_render_and_color(
            scene=scene,
            width=args.width,
            height=args.height,
            samples=args.samples,
            noise_thresh=CONFIG["noise_threshold"],
            shutter=CONFIG["motion_blur_shutter"],
            bg_hex=CONFIG["clips"][key]["bg_hex"],
        )
        cam_obj = BUILDERS[key](scene, col, args)
        validate_and_render(scene, col, cam_obj, out_root, key, args)


if __name__ == "__main__":
    main()