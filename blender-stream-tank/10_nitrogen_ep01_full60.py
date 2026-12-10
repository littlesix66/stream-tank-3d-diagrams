"""
EP.01 Complete 60fps Cycles Shot Suite (Remaining 9 Shots complementing hero & contrast).
Reads stream_tank_filtered.blend strictly read-only. Never modifies V3, filtered, or 07/09 files.
Clips:
  1) pit_raw       (48f @ 24fps seamless loop)  -> 03 prelude
  2) drop1_raw     (136f @ 16fps 3D whip flight) -> 04 drop1_c1
  3) tier2_raw     (48f @ 24fps seamless loop)  -> 05 case2
  4) tower_exp_raw (48f @ 24fps seamless loop)  -> 07 conflict, 08 bridge1, 09 expand, 10 macro
  5) duckbill_raw  (85f @ 20fps tower->duckbill) -> 11 cooldown
  6) emerge_raw    (85f @ 20fps underwater push) -> 12 emerge
  7) underw_raw    (48f @ 24fps seamless loop)  -> 13 pre_drop
  8) drop2_raw     (136f @ 16fps 3D breach)      -> 14 drop2_hit
  9) climax_raw    (170f @ 16fps 160-deg orbit)  -> 15 climax
Use ACTION=test_frames to inspect framing on key frames first, or ACTION=render to build & render.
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
BASE_DIR = os.path.join(OUT_DIR, "renders_nitrogen_ep01", "hq60")
TEST_DIR = os.path.join(BASE_DIR, "full60_test_frames")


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


def add_particles_and_spots(col_fx, total_frames, loop_period, tank_vis=0.60, with_detritus=True, with_pit_spot=False):
    rng = random.Random(202601)
    mat_amber = make_emissive_mat("Mat_N_Amber", (1.0, 0.45, 0.08), strength=5.5, rough=0.35)
    mat_gold = make_emissive_mat("Mat_N_Gold", (1.0, 0.82, 0.12), strength=6.0, rough=0.2)
    mat_rose = make_emissive_mat("Mat_N_Rose", (0.98, 0.22, 0.40), strength=6.0, rough=0.2)
    mat_cyan = make_emissive_mat("Mat_N_Cyan", (0.08, 0.82, 0.96), strength=5.8, rough=0.2)

    sp_mesh = bpy.data.meshes.new("TracerSphere_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bm.to_mesh(sp_mesh)
    bm.free()
    for p in sp_mesh.polygons:
        p.use_smooth = True

    if with_pit_spot:
        pump_spot_data = bpy.data.lights.new("Light_PumpPit_Spot", type="SPOT")
        pump_spot_data.energy = 8.5
        pump_spot_data.spot_size = math.radians(52)
        pump_spot_data.spot_blend = 0.55
        pump_spot_data.color = (1.0, 0.85, 0.65)
        pump_spot = bpy.data.objects.new("Light_PumpPit_Spot", pump_spot_data)
        pump_spot.location = (0.38, -0.05, 0.34)
        direction = Vector((0.54, 0.14, 0.06)) - pump_spot.location
        pump_spot.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        pump_spot.visible_camera = False
        pump_spot.visible_glossy = False
        col_fx.objects.link(pump_spot)

    if with_detritus:
        for i in range(28):
            m = bpy.data.meshes.new(f"Detritus_{i}_Mesh")
            bm_d = bmesh.new()
            bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=1.0)
            for v in bm_d.verts:
                v.co.x *= rng.uniform(0.75, 1.35)
                v.co.y *= rng.uniform(0.75, 1.35)
                v.co.z *= rng.uniform(0.55, 1.05)
            bm_d.to_mesh(m)
            bm_d.free()
            m.materials.append(mat_amber)

            obj = bpy.data.objects.new(f"Detritus_{i:02d}", m)
            col_fx.objects.link(obj)
            x0 = rng.uniform(0.455, 0.565)
            y0 = rng.uniform(0.085, 0.165)
            z0 = rng.uniform(0.042, 0.095)
            r = rng.uniform(0.0028, 0.0052)
            for f in range(1, total_frames + 1):
                u = ((i / 28.0) + (f - 1) / float(loop_period)) % 1.0
                px = x0 + (0.528 - x0) * (u ** 1.4) + math.sin(u * 6.0 + i) * 0.003
                py = y0 + (0.122 - y0) * (u ** 1.4)
                pz = z0 + (0.075 - z0) * (u ** 1.2) + 0.008 * math.sin(u * math.pi)
                obj.location = (px, py, pz)
                sc = r * math.sin(math.pi * u) * 1.25
                obj.scale = (sc, sc, sc)
                obj.keyframe_insert(data_path="location", frame=f)
                obj.keyframe_insert(data_path="scale", frame=f)

    feed_path = [
        Vector((0.540, 0.140, 0.114)),
        Vector((0.540, 0.140, 0.432)),
        Vector((0.540, 0.185, 0.432)),
        Vector((-0.200, 0.185, 0.432)),
        Vector((-0.835, 0.185, 0.432)),
        Vector((-0.835, 0.185, 0.755)),
        Vector((-0.835, 0.000, 0.755)),
    ]
    for i in range(24):
        m = sp_mesh.copy()
        m.materials.append(mat_amber if i % 2 == 0 else mat_gold)
        obj = bpy.data.objects.new(f"PipeTracer_{i:02d}", m)
        col_fx.objects.link(obj)
        r = 0.0055
        for f in range(1, total_frames + 1):
            u = ((i / 24.0) + (f - 1) / float(loop_period)) % 1.0
            obj.location = sample_poly(feed_path, u) + Vector((0, -0.012, 0))
            sc = r * (0.6 + 0.4 * math.sin(u * math.pi))
            obj.scale = (sc, sc, sc)
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="scale", frame=f)

    gyre_path = [
        Vector((-0.490, 0.105, 0.316)),
        Vector((-0.250, 0.095, 0.275)),
        Vector((0.050, 0.080, 0.235)),
        Vector((0.350, 0.060, 0.205)),
        Vector((0.460, -0.040, 0.175)),
        Vector((0.200, -0.105, 0.155)),
        Vector((-0.180, -0.095, 0.165)),
    ]
    for i in range(36):
        m = sp_mesh.copy()
        m.materials.append(mat_cyan if i % 3 != 0 else mat_rose)
        obj = bpy.data.objects.new(f"TankTracer_{i:02d}", m)
        col_fx.objects.link(obj)
        jitter = Vector((rng.uniform(-0.025, 0.025), rng.uniform(-0.025, 0.025), rng.uniform(-0.03, 0.03)))
        r = rng.uniform(0.0028, 0.0048)
        for f in range(1, total_frames + 1):
            u = ((i / 36.0) + (f - 1) / float(loop_period)) % 1.0
            obj.location = sample_poly(gyre_path, u) + jitter * math.sin(u * math.pi)
            sc = r * math.sin(math.pi * u) * tank_vis
            obj.scale = (sc, sc, sc)
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="scale", frame=f)


def build_filter_rig(col_fx):
    tier2_pivot = bpy.data.objects.new("Filter_Tier2_Pivot", None)
    tier2_pivot.location = (0.0, 0.0, 0.0)
    col_fx.objects.link(tier2_pivot)

    tier3_pivot = bpy.data.objects.new("Filter_Tier3_Pivot", None)
    tier3_pivot.location = (0.0, 0.0, 0.0)
    col_fx.objects.link(tier3_pivot)

    lid_pivot = bpy.data.objects.new("Filter_Lid_Pivot", None)
    lid_pivot.location = (0.0, 0.0, 0.0)
    col_fx.objects.link(lid_pivot)

    bpy.context.view_layer.update()

    def reparent_keep_world(obj, parent):
        obj.parent = parent
        obj.matrix_parent_inverse = parent.matrix_world.inverted()

    for obj in list(bpy.data.objects):
        n = obj.name
        if n in ("Tote_Tier3_TopDryWet", "Tier3_EggCrate", "Tier3_BlackBioSponge",
                 "Tier3_WhiteFloss", "Pipe_SprayBar_LeftArm") or n.startswith("SprayJet_"):
            reparent_keep_world(obj, tier3_pivot)
        elif n == "Tote_Tier3_HalfLid":
            reparent_keep_world(obj, lid_pivot)
        elif n == "Tote_Tier2_BioMedia" or n.startswith("BHouse_"):
            reparent_keep_world(obj, tier2_pivot)
        elif n.startswith("BioRing_") and obj.location.z > 0.48:
            reparent_keep_world(obj, tier2_pivot)

    bio_light_data = bpy.data.lights.new("Light_BioMedia_Core", type="POINT")
    bio_light_data.energy = 0.4
    bio_light_data.shadow_soft_size = 0.14
    bio_light_data.color = (1.0, 0.65, 0.06)
    bio_light = bpy.data.objects.new("Light_BioMedia_Core", bio_light_data)
    bio_light.location = (-0.835, 0.0, 0.565)
    col_fx.objects.link(bio_light)
    reparent_keep_world(bio_light, tier2_pivot)
    return tier2_pivot, tier3_pivot, lid_pivot, bio_light_data


def make_camera(col_fx):
    target = bpy.data.objects.new("Cam_Full60_Target", None)
    col_fx.objects.link(target)
    cdata = bpy.data.cameras.new("Cam_Full60_Data")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 30.0
    cdata.dof.use_dof = True
    cdata.dof.focus_object = target
    cdata.dof.aperture_fstop = 8.5
    cam = bpy.data.objects.new("Cam_Full60", cdata)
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


def keyframe_explode(t2, t3, lid, bio_l, explode_keys):
    for f, fac, eng, col in explode_keys:
        t2.location.z = fac * 0.100
        t3.location.z = fac * 0.220
        lid.location.z = fac * 0.285
        t2.keyframe_insert(data_path="location", index=2, frame=f)
        t3.keyframe_insert(data_path="location", index=2, frame=f)
        lid.keyframe_insert(data_path="location", index=2, frame=f)
        bio_l.energy = eng
        bio_l.color = col
        bio_l.keyframe_insert(data_path="energy", frame=f)
        bio_l.keyframe_insert(data_path="color", frame=f)


def render_clip(spec, test_only=False):
    name = spec["name"]
    total = spec["total"]
    fps = spec["fps"]
    raw_dir = os.path.join(BASE_DIR, f"{name}_raw")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(TEST_DIR, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    col_fx = ensure_collection("10_Nitrogen_Full60_FX")
    animate_water_plants_caustics(
        total,
        water_period=spec["water_p"],
        grass_period=spec["grass_p"],
        caustics_period=spec["caustics_p"],
    )
    add_particles_and_spots(
        col_fx,
        total,
        loop_period=spec["part_p"],
        tank_vis=spec["tank_vis"],
        with_detritus=spec["detritus"],
        with_pit_spot=spec["pit_spot"],
    )
    t2, t3, lid, bio_l = build_filter_rig(col_fx)
    if spec["explode_keys"]:
        keyframe_explode(t2, t3, lid, bio_l, spec["explode_keys"])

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
        "name": "pit", "prefix": "p", "total": 48, "fps": 24,
        "water_p": 24.0, "grass_p": 48.0, "caustics_p": 48.0, "part_p": 48.0,
        "tank_vis": 0.35, "detritus": True, "pit_spot": True,
        "explode_keys": [],
        "cam_keys": [(1, (0.50, -0.155, 0.345), (0.532, 0.138, 0.068), 23.0, 8.0)],
        "test_frames": [1],
    },
    {
        "name": "drop1", "prefix": "d1", "total": 136, "fps": 16,
        "water_p": 16.0, "grass_p": 32.0, "caustics_p": 32.0, "part_p": 32.0,
        "tank_vis": 0.40, "detritus": True, "pit_spot": True,
        "explode_keys": [],
        "cam_keys": [
            (1,   (0.48, -0.38, 0.48), (0.42, 0.14, 0.30), 27.0, 8.0),
            (48,  (0.06, -0.66, 0.66), (-0.08, 0.15, 0.44), 29.0, 8.0),
            (92,  (-0.26, -0.74, 0.84), (-0.48, 0.10, 0.58), 30.0, 8.0),
            (136, (-0.42, -0.72, 0.96), (-0.83, 0.02, 0.72), 31.0, 8.0),
        ],
        "test_frames": [1, 68, 136],
    },
    {
        "name": "tier2", "prefix": "t2", "total": 48, "fps": 24,
        "water_p": 24.0, "grass_p": 48.0, "caustics_p": 48.0, "part_p": 48.0,
        "tank_vis": 0.45, "detritus": False, "pit_spot": False,
        "explode_keys": [(1, 0.0, 4.5, (1.0, 0.65, 0.06))],
        "cam_keys": [(1, (-0.32, -0.78, 0.64), (-0.83, 0.02, 0.55), 33.0, 8.0)],
        "test_frames": [1],
    },
    {
        "name": "tower_exp", "prefix": "te", "total": 48, "fps": 24,
        "water_p": 24.0, "grass_p": 48.0, "caustics_p": 48.0, "part_p": 48.0,
        "tank_vis": 0.55, "detritus": False, "pit_spot": False,
        "explode_keys": [(1, 1.0, 54.0, (1.0, 0.65, 0.06))],
        "cam_keys": [(1, (-0.28, -1.04, 1.04), (-0.80, 0.02, 0.64), 32.0, 9.0)],
        "test_frames": [1],
    },
    {
        "name": "duckbill", "prefix": "db", "total": 85, "fps": 20,
        "water_p": 20.0, "grass_p": 40.0, "caustics_p": 40.0, "part_p": 40.0,
        "tank_vis": 0.95, "detritus": False, "pit_spot": False,
        "explode_keys": [
            (1,  0.48, 36.0, (0.12, 0.85, 1.0)),
            (45, 0.12, 12.0, (0.12, 0.85, 1.0)),
            (85, 0.00, 2.0,  (0.12, 0.85, 1.0)),
        ],
        "cam_keys": [
            (1,  (-0.34, -0.74, 0.64), (-0.76, 0.04, 0.52), 34.0, 8.5),
            (45, (-0.28, -0.62, 0.50), (-0.60, 0.08, 0.39), 34.5, 8.5),
            (85, (-0.22, -0.48, 0.45), (-0.49, 0.105, 0.316), 36.0, 7.5),
        ],
        "test_frames": [1, 85],
    },
    {
        "name": "emerge", "prefix": "em", "total": 85, "fps": 20,
        "water_p": 20.0, "grass_p": 40.0, "caustics_p": 40.0, "part_p": 40.0,
        "tank_vis": 1.0, "detritus": False, "pit_spot": False,
        "explode_keys": [],
        "cam_keys": [
            (1,  (-0.22, -0.46, 0.44), (-0.49, 0.105, 0.316), 36.0, 7.5),
            (45, (-0.11, -0.50, 0.34), (-0.20, 0.06, 0.25), 37.5, 8.0),
            (85, (-0.02, -0.34, 0.205), (0.12, 0.04, 0.185), 34.5, 7.2),
        ],
        "test_frames": [1, 85],
    },
    {
        "name": "underw", "prefix": "uw", "total": 48, "fps": 24,
        "water_p": 24.0, "grass_p": 48.0, "caustics_p": 48.0, "part_p": 48.0,
        "tank_vis": 0.20, "detritus": False, "pit_spot": False,
        "explode_keys": [],
        "cam_keys": [(1, (0.00, -0.32, 0.198), (0.16, 0.04, 0.185), 34.0, 7.0)],
        "test_frames": [1],
    },
    {
        "name": "drop2", "prefix": "d2", "total": 136, "fps": 16,
        "water_p": 16.0, "grass_p": 32.0, "caustics_p": 32.0, "part_p": 32.0,
        "tank_vis": 1.0, "detritus": False, "pit_spot": False,
        "explode_keys": [
            (1,   0.00, 2.0,  (0.12, 0.85, 1.0)),
            (28,  0.88, 52.0, (0.12, 0.85, 1.0)),
            (136, 0.92, 54.0, (0.12, 0.85, 1.0)),
        ],
        "cam_keys": [
            (1,   (-0.18, -2.35, 0.72), (-0.22, 0.02, 0.46), 34.0, 9.5),
            (136, (-0.44, -2.26, 0.80), (-0.24, 0.02, 0.46), 33.5, 9.5),
        ],
        "test_frames": [1, 68, 136],
    },
    {
        "name": "climax", "prefix": "cx", "total": 170, "fps": 16,
        "water_p": 16.0, "grass_p": 32.0, "caustics_p": 32.0, "part_p": 32.0,
        "tank_vis": 1.0, "detritus": False, "pit_spot": False,
        "explode_keys": [(1, 0.92, 56.0, (0.12, 0.85, 1.0))],
        "cam_keys": [
            (1,   (-0.46, -2.24, 0.82), (-0.24, 0.02, 0.46), 33.0, 9.5),
            (55,  (-1.45, -1.16, 1.04), (-0.36, 0.02, 0.50), 27.5, 9.5),
            (115, (0.02,  -1.98, 1.14), (-0.18, 0.02, 0.46), 28.0, 9.5),
            (170, (1.08,  -1.46, 0.88), (-0.20, 0.02, 0.49), 28.0, 9.5),
        ],
        "test_frames": [170],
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
