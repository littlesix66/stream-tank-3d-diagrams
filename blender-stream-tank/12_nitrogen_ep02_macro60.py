"""
EP.02 Complete 60fps Cycles Macro Shot Suite (Assimilation + Anaerobic Denitrification).
Reads stream_tank_filtered.blend strictly read-only. Zero 3D fish.
Adds:
  - Photonic emerald-lime shimmer particles rising along sunlit Vallisneria canopy
  - Luminous silver-cyan N2 gas micro-bubbles rising seamlessly from front-center deep sand bed
  - Soft deep-substrate cobalt anoxic accent glow + clean 60fps periodic/continuous Cycles clips:
      ep2_hero (48f loop), ep2_canopy (48f loop), ep2_drop1 (128f), ep2_contrast (128f),
      ep2_sand_deep (48f loop), ep2_rise (120f), ep2_n2_calm (48f loop), ep2_drop2 (136f), ep2_climax (170f)
"""

import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_BLEND = os.path.join(OUT_DIR, "stream_tank_filtered.blend")
BASE_DIR = os.path.join(OUT_DIR, "renders_nitrogen_ep02", "hq60")
TEST_DIR = os.path.join(BASE_DIR, "ep2_test_frames")


def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def make_emissive_mat(name, color, strength=4.0, rough=0.25):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def configure_cycles_hq_fast(total_frames, fps):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.fps = fps

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type == "CUDA")

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.render.use_persistent_data = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.06
    scene.cycles.samples = 14
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.30


def animate_water_plants_caustics(total_frames, water_period=24.0, grass_period=48.0, caustics_period=48.0):
    water = bpy.data.objects.get("Water_Surface")
    if water:
        if water.data.shape_keys is None:
            water.shape_key_add(name="Basis", from_mix=False)
        sk_sin = water.shape_key_add(name="Wave_Sin", from_mix=False)
        sk_cos = water.shape_key_add(name="Wave_Cos", from_mix=False)
        sk_sin.slider_min, sk_sin.slider_max = -1.0, 1.0
        sk_cos.slider_min, sk_cos.slider_max = -1.0, 1.0
        for i, bv in enumerate(water.data.shape_keys.key_blocks["Basis"].data):
            co = bv.co
            d = math.hypot(co.x - (-0.49), co.y - 0.105)
            env = math.exp(-d * 1.35)
            amp_r = 0.0038 * env
            amp_s = 0.0018
            k_r = 42.0
            k_s = 20.0 * co.x + 12.0 * co.y
            sk_sin.data[i].co = co + Vector((0, 0, amp_r * math.sin(d * k_r) + amp_s * math.sin(k_s)))
            sk_cos.data[i].co = co + Vector((0, 0, amp_r * math.cos(d * k_r) + amp_s * math.cos(k_s)))
        for f in range(1, total_frames + 1):
            ph = 2.0 * math.pi * (f - 1) / water_period
            sk_sin.value = math.cos(ph)
            sk_cos.value = -math.sin(ph)
            sk_sin.keyframe_insert(data_path="value", frame=f)
            sk_cos.keyframe_insert(data_path="value", frame=f)

    grass = bpy.data.objects.get("Vallisneria_Curtain")
    if grass:
        if grass.data.shape_keys is None:
            grass.shape_key_add(name="Basis", from_mix=False)
        sk_sin = grass.shape_key_add(name="Wave_Sin", from_mix=False)
        sk_cos = grass.shape_key_add(name="Wave_Cos", from_mix=False)
        sk_sin.slider_min, sk_sin.slider_max = -1.0, 1.0
        sk_cos.slider_min, sk_cos.slider_max = -1.0, 1.0
        for i, bv in enumerate(grass.data.shape_keys.key_blocks["Basis"].data):
            co = bv.co
            h = max(0.0, min(1.0, (co.z - 0.045) / 0.30))
            hp = h ** 1.55
            ph = co.x * 8.2 + co.y * 10.0
            ax, ay, az = 0.017 * hp, 0.007 * hp, -0.004 * hp
            sk_sin.data[i].co = co + Vector((ax * math.sin(ph), ay * math.cos(ph), az * abs(math.sin(ph))))
            sk_cos.data[i].co = co + Vector((ax * math.cos(ph), -ay * math.sin(ph), az * abs(math.cos(ph))))
        for f in range(1, total_frames + 1):
            ph = 2.0 * math.pi * (f - 1) / grass_period
            sk_sin.value = math.cos(ph)
            sk_cos.value = -math.sin(ph)
            sk_sin.keyframe_insert(data_path="value", frame=f)
            sk_cos.keyframe_insert(data_path="value", frame=f)

    led = bpy.data.lights.get("Light_Aquarium_LED")
    if led and led.node_tree:
        vor = next((n for n in led.node_tree.nodes if n.type == "TEX_VORONOI"), None)
        if vor:
            vor.voronoi_dimensions = "4D"
            w_in = vor.inputs["W"]
            for f in range(1, total_frames + 1):
                ph = 2.0 * math.pi * (f - 1) / caustics_period
                w_in.default_value = 0.45 * math.sin(ph)
                w_in.keyframe_insert(data_path="default_value", frame=f)


def sample_poly(pts, u):
    u = max(0.0, min(0.9999, u))
    segs = [((pts[k + 1] - pts[k]).length, pts[k], pts[k + 1]) for k in range(len(pts) - 1)]
    tot = sum(s[0] for s in segs)
    target = u * tot
    acc = 0.0
    for slen, a, b in segs:
        if acc + slen >= target:
            lt = (target - acc) / max(1e-6, slen)
            return a.lerp(b, lt)
        acc += slen
    return pts[-1]


def add_ep02_fx(col_fx, total_frames, loop_period, photon_vis=1.0, bubble_vis=1.0, gyre_vis=0.65, sand_glow=0.0):
    rng = random.Random(202602)
    mat_emerald = make_emissive_mat("Mat_EP2_Emerald", (0.14, 0.92, 0.42), strength=5.2, rough=0.25)
    mat_lime = make_emissive_mat("Mat_EP2_Lime", (0.58, 0.98, 0.18), strength=5.5, rough=0.22)
    mat_n2 = make_emissive_mat("Mat_EP2_N2Silver", (0.72, 0.94, 1.0), strength=5.8, rough=0.10)
    mat_cyan = make_emissive_mat("Mat_EP2_Cyan", (0.06, 0.80, 0.96), strength=5.2, rough=0.20)
    mat_amber = make_emissive_mat("Mat_EP2_Amber", (1.0, 0.56, 0.12), strength=4.8, rough=0.28)

    sp_mesh = bpy.data.meshes.new("EP2Sphere_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bm.to_mesh(sp_mesh)
    bm.free()
    for p in sp_mesh.polygons:
        p.use_smooth = True

    # Deep substrate anoxic glow light (strictly diffuse-only, invisible to camera/transmission/glossy)
    if sand_glow > 0:
        slight_d = bpy.data.lights.new("Light_SandAnox_Accent", type="POINT")
        slight_d.energy = sand_glow * 5.0
        slight_d.shadow_soft_size = 0.22
        slight_d.color = (0.10, 0.72, 1.0)
        slight = bpy.data.objects.new("Light_SandAnox_Accent", slight_d)
        slight.location = (0.06, -0.06, 0.12)
        slight.visible_camera = False
        slight.visible_glossy = False
        slight.visible_transmission = False
        slight.visible_volume_scatter = False
        col_fx.objects.link(slight)

    # 1) Emerald/Lime canopy photon & assimilation particles drifting through Vallisneria leaves
    if photon_vis > 0.01:
        for i in range(30):
            m = sp_mesh.copy()
            m.materials.append(mat_emerald if i % 2 == 0 else mat_lime)
            obj = bpy.data.objects.new(f"LeafPhoton_{i:02d}", m)
            col_fx.objects.link(obj)
            x0 = rng.uniform(-0.36, 0.44)
            y0 = rng.uniform(0.04, 0.125)
            z0 = rng.uniform(0.14, 0.25)
            r = rng.uniform(0.0024, 0.0040) * photon_vis
            for f in range(1, total_frames + 1):
                u = ((i / 30.0) + (f - 1) / float(loop_period)) % 1.0
                px = x0 + 0.055 * math.sin(u * math.pi * 2 + i)
                py = y0 + 0.014 * math.cos(u * math.pi * 2 + i)
                pz = z0 + 0.11 * u
                obj.location = (px, py, pz)
                sc = r * math.sin(math.pi * u)
                obj.scale = (sc, sc, sc)
                obj.keyframe_insert(data_path="location", frame=f)
                obj.keyframe_insert(data_path="scale", frame=f)

    # 2) Luminous silver-cyan N2 gas bubbles rising cleanly from the front sandy bay floor -> surface
    if bubble_vis > 0.01:
        for i in range(36):
            m = sp_mesh.copy()
            m.materials.append(mat_n2 if i % 3 != 0 else mat_cyan)
            obj = bpy.data.objects.new(f"N2Bubble_{i:02d}", m)
            col_fx.objects.link(obj)
            x0 = rng.uniform(-0.14, 0.34)
            y0 = rng.uniform(-0.11, 0.02)
            z0 = rng.uniform(0.030, 0.046)
            r = rng.uniform(0.0020, 0.0038) * bubble_vis
            for f in range(1, total_frames + 1):
                u = ((i / 36.0) + (f - 1) / float(loop_period)) % 1.0
                px = x0 + 0.012 * math.sin(u * math.pi * 4 + i * 1.3) + 0.025 * u
                py = y0 + 0.008 * math.cos(u * math.pi * 4 + i)
                pz = z0 + (0.346 - z0) * u
                obj.location = (px, py, pz)
                sc = r * (0.45 + 0.55 * math.sin(math.pi * u))
                obj.scale = (sc, sc, sc)
                obj.keyframe_insert(data_path="location", frame=f)
                obj.keyframe_insert(data_path="scale", frame=f)

    # 3) Horizontal gyre & return-pipe subtle nitrogen circulation beads
    if gyre_vis > 0.01:
        gyre_path = [
            Vector((-0.490, 0.105, 0.316)),
            Vector((-0.250, 0.095, 0.275)),
            Vector((0.050, 0.080, 0.235)),
            Vector((0.350, 0.060, 0.205)),
            Vector((0.460, -0.040, 0.175)),
            Vector((0.200, -0.105, 0.155)),
            Vector((-0.180, -0.095, 0.165)),
        ]
        for i in range(24):
            m = sp_mesh.copy()
            m.materials.append(mat_cyan if i % 3 != 0 else (mat_emerald if i % 3 == 1 else mat_amber))
            obj = bpy.data.objects.new(f"EP2Gyre_{i:02d}", m)
            col_fx.objects.link(obj)
            jitter = Vector((rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), rng.uniform(-0.025, 0.025)))
            r = rng.uniform(0.0025, 0.0042) * gyre_vis
            for f in range(1, total_frames + 1):
                u = ((i / 24.0) + (f - 1) / float(loop_period)) % 1.0
                obj.location = sample_poly(gyre_path, u) + jitter * math.sin(u * math.pi)
                sc = r * math.sin(math.pi * u)
                obj.scale = (sc, sc, sc)
                obj.keyframe_insert(data_path="location", frame=f)
                obj.keyframe_insert(data_path="scale", frame=f)


def make_camera(col_fx):
    target = bpy.data.objects.new("Cam_EP2_Target", None)
    col_fx.objects.link(target)
    cdata = bpy.data.cameras.new("Cam_EP2_Data")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 30.0
    cdata.dof.use_dof = True
    cdata.dof.focus_object = target
    cdata.dof.aperture_fstop = 8.5
    cam = bpy.data.objects.new("Cam_EP2", cdata)
    col_fx.objects.link(cam)
    con = cam.constraints.new(type="TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    return cam, target, cdata


def keyframe_cam(cam, target, cdata, cam_keys):
    for f, eye, tgt, lens, fstop in cam_keys:
        cam.location = Vector(eye)
        cam.keyframe_insert(data_path="location", frame=f)
        target.location = Vector(tgt)
        target.keyframe_insert(data_path="location", frame=f)
        cdata.lens = lens
        cdata.keyframe_insert(data_path="lens", frame=f)
        cdata.dof.aperture_fstop = fstop
        cdata.dof.keyframe_insert(data_path="aperture_fstop", frame=f)


def render_clip(spec, test_only=False):
    name = spec["name"]
    total = spec["total"]
    fps = spec["fps"]
    raw_dir = os.path.join(BASE_DIR, f"{name}_raw")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(TEST_DIR, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    col_fx = ensure_collection("12_Nitrogen_EP02_FX")
    animate_water_plants_caustics(
        total,
        water_period=spec["water_p"],
        grass_period=spec["grass_p"],
        caustics_period=spec["caustics_p"],
    )
    add_ep02_fx(
        col_fx,
        total,
        loop_period=spec["part_p"],
        photon_vis=spec["photon_vis"],
        bubble_vis=spec["bubble_vis"],
        gyre_vis=spec["gyre_vis"],
        sand_glow=spec["sand_glow"],
    )
    cam, target, cdata = make_camera(col_fx)
    keyframe_cam(cam, target, cdata, spec["cam_keys"])
    configure_cycles_hq_fast(total, fps=fps)

    scene = bpy.context.scene
    if test_only:
        for tf in spec["test_frames"]:
            scene.frame_set(tf)
            scene.render.filepath = os.path.join(TEST_DIR, f"{name}_f{tf:04d}.png")
            bpy.ops.render.render(write_still=True)
            print(f"TEST_FRAME [{name}] f={tf} OK")
            sys.stdout.flush()
        return

    overwrite = os.environ.get("OVERWRITE", "0") == "1"
    for f in range(1, total + 1):
        out = os.path.join(raw_dir, f"{spec['prefix']}_{f:04d}.png")
        if os.path.exists(out) and not overwrite:
            continue
        scene.frame_set(f)
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        if f % 10 == 0 or f == total:
            print(f"[{name.upper()}_RAW] {f}/{total}")
            sys.stdout.flush()


CLIPS = [
    {
        "name": "ep2_hero", "prefix": "h", "total": 48, "fps": 24,
        "water_p": 24.0, "grass_p": 48.0, "caustics_p": 48.0, "part_p": 48.0,
        "photon_vis": 0.90, "bubble_vis": 0.95, "gyre_vis": 0.70, "sand_glow": 1.2,
        "cam_keys": [(1, (-0.22, -2.18, 0.46), (-0.22, 0.02, 0.36), 37.0, 9.0)],
        "test_frames": [1],
    },
    {
        "name": "ep2_canopy", "prefix": "cn", "total": 48, "fps": 24,
        "water_p": 24.0, "grass_p": 48.0, "caustics_p": 48.0, "part_p": 48.0,
        "photon_vis": 1.20, "bubble_vis": 0.35, "gyre_vis": 0.55, "sand_glow": 0.0,
        "cam_keys": [(1, (0.06, -0.52, 0.355), (0.14, 0.11, 0.255), 30.0, 8.0)],
        "test_frames": [1],
    },
    {
        "name": "ep2_drop1", "prefix": "d1", "total": 128, "fps": 15,
        "water_p": 16.0, "grass_p": 32.0, "caustics_p": 32.0, "part_p": 32.0,
        "photon_vis": 1.25, "bubble_vis": 0.35, "gyre_vis": 0.65, "sand_glow": 0.0,
        "cam_keys": [
            (1,   (0.28, -0.46, 0.15), (0.18, 0.10, 0.17), 30.0, 7.5),
            (64,  (0.08, -0.48, 0.22), (0.06, 0.11, 0.22), 31.0, 8.0),
            (128, (-0.12, -0.50, 0.30), (-0.06, 0.11, 0.27), 31.0, 8.0),
        ],
        "test_frames": [1, 128],
    },
    {
        "name": "ep2_contrast", "prefix": "ct", "total": 128, "fps": 15,
        "water_p": 16.0, "grass_p": 32.0, "caustics_p": 32.0, "part_p": 32.0,
        "photon_vis": 1.05, "bubble_vis": 0.55, "gyre_vis": 0.70, "sand_glow": 0.6,
        "cam_keys": [
            (1,   (0.24, -0.46, 0.15), (0.16, 0.08, 0.13), 31.0, 7.5),
            (128, (-0.10, -1.65, 0.44), (-0.08, 0.02, 0.24), 35.0, 9.0),
        ],
        "test_frames": [1, 128],
    },
    {
        "name": "ep2_sand_deep", "prefix": "sd", "total": 48, "fps": 24,
        "water_p": 24.0, "grass_p": 48.0, "caustics_p": 48.0, "part_p": 48.0,
        "photon_vis": 0.25, "bubble_vis": 1.25, "gyre_vis": 0.30, "sand_glow": 1.8,
        "cam_keys": [(1, (0.08, -0.50, 0.095), (0.08, 0.02, 0.075), 32.0, 7.5)],
        "test_frames": [1],
    },
    {
        "name": "ep2_rise", "prefix": "rs", "total": 120, "fps": 18,
        "water_p": 20.0, "grass_p": 40.0, "caustics_p": 40.0, "part_p": 40.0,
        "photon_vis": 0.60, "bubble_vis": 1.30, "gyre_vis": 0.45, "sand_glow": 1.4,
        "cam_keys": [
            (1,   (0.08, -0.45, 0.095), (0.08, 0.02, 0.095), 32.0, 7.5),
            (60,  (0.05, -0.47, 0.215), (0.09, 0.04, 0.195), 33.0, 7.5),
            (120, (0.02, -0.48, 0.335), (0.10, 0.06, 0.290), 33.0, 7.8),
        ],
        "test_frames": [1, 60, 120],
    },
    {
        "name": "ep2_n2_calm", "prefix": "nc", "total": 48, "fps": 24,
        "water_p": 24.0, "grass_p": 48.0, "caustics_p": 48.0, "part_p": 48.0,
        "photon_vis": 0.35, "bubble_vis": 1.05, "gyre_vis": 0.25, "sand_glow": 0.9,
        "cam_keys": [(1, (0.02, -0.34, 0.205), (0.14, 0.04, 0.185), 34.0, 7.0)],
        "test_frames": [1],
    },
    {
        "name": "ep2_drop2", "prefix": "d2", "total": 136, "fps": 16,
        "water_p": 16.0, "grass_p": 32.0, "caustics_p": 32.0, "part_p": 32.0,
        "photon_vis": 1.15, "bubble_vis": 1.25, "gyre_vis": 0.90, "sand_glow": 1.8,
        "cam_keys": [
            (1,   (-0.18, -2.25, 0.60), (-0.20, 0.02, 0.35), 34.0, 9.5),
            (136, (-0.42, -2.16, 0.72), (-0.20, 0.02, 0.36), 34.0, 9.5),
        ],
        "test_frames": [1, 136],
    },
    {
        "name": "ep2_climax", "prefix": "cx", "total": 170, "fps": 16,
        "water_p": 16.0, "grass_p": 32.0, "caustics_p": 32.0, "part_p": 32.0,
        "photon_vis": 1.25, "bubble_vis": 1.35, "gyre_vis": 1.00, "sand_glow": 2.0,
        "cam_keys": [
            (1,   (-0.44, -2.14, 0.74), (-0.20, 0.02, 0.36), 33.5, 9.5),
            (55,  (-1.38, -1.16, 0.90), (-0.28, 0.02, 0.38), 28.0, 9.5),
            (115, (0.02,  -1.94, 0.96), (-0.16, 0.02, 0.36), 28.5, 9.5),
            (170, (1.06,  -1.38, 0.76), (-0.16, 0.02, 0.36), 29.0, 9.5),
        ],
        "test_frames": [55, 170],
    },
]


def main():
    action = os.environ.get("ACTION", "test_frames")
    only = os.environ.get("CLIP", "all").strip()
    test_only = (action == "test_frames")

    for spec in CLIPS:
        if only != "all" and spec["name"] not in only.split(","):
            continue
        render_clip(spec, test_only=test_only)


if __name__ == "__main__":
    main()
