"""
EP.01 High-FPS 60fps Cycles Test Builder & Renderer.
Reads stream_tank_filtered.blend read-only (never alters V3 or filtered files) and renders:
  1) hero_raw (48 frames @ 24fps seamless periodic loop -> minterpolate to 120 frames @ 60fps)
  2) contrast_raw (170 frames @ 20fps continuous 8.524s 3D exploded-filter flight -> minterpolate to 60fps)
Both use Cycles CUDA (samples=14, adaptive_threshold=0.06, OIDN) to preserve full glass refraction quality.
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
HERO_BLEND = os.path.join(OUT_DIR, "stream_tank_hq60_hero.blend")
CONTRAST_BLEND = os.path.join(OUT_DIR, "stream_tank_hq60_contrast.blend")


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


def add_particles_and_lights(col_fx, total_frames, loop_period, tank_vis=0.60):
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
    target = bpy.data.objects.new("Cam_HQ_Target", None)
    col_fx.objects.link(target)
    cdata = bpy.data.cameras.new("Cam_HQ_Data")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 30.0
    cdata.dof.use_dof = True
    cdata.dof.focus_object = target
    cdata.dof.aperture_fstop = 9.0
    cam = bpy.data.objects.new("Cam_HQ", cdata)
    col_fx.objects.link(cam)
    con = cam.constraints.new(type="TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    return cam, target, cdata


def build_and_render_hero():
    total = 48  # 2.0s @ 24fps seamless periodic loop
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    col_fx = ensure_collection("09_Nitrogen_HQ60_FX")
    animate_water_plants_caustics(total, water_period=24.0, grass_period=48.0, caustics_period=48.0)
    add_particles_and_lights(col_fx, total, loop_period=48.0, tank_vis=0.65)
    cam, target, cdata = make_camera(col_fx)
    cam.location = Vector((-0.22, -2.18, 0.46))
    target.location = Vector((-0.22, 0.02, 0.36))
    cdata.lens = 37.0
    cdata.dof.aperture_fstop = 9.0
    configure_cycles_hq_fast(total, fps=24)
    bpy.ops.wm.save_as_mainfile(filepath=HERO_BLEND)

    out_dir = os.path.join(BASE_DIR, "hero_raw")
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    for f in range(1, total + 1):
        out = os.path.join(out_dir, f"h_{f:04d}.png")
        if os.path.exists(out) and os.environ.get("OVERWRITE", "0") != "1":
            continue
        scene.frame_set(f)
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        if f % 8 == 0 or f == total:
            print(f"HERO_RAW PROGRESS: {f}/{total}")
            sys.stdout.flush()


def build_and_render_contrast():
    total = 170  # 8.5s @ 20fps continuous Cycles flight
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    col_fx = ensure_collection("09_Nitrogen_HQ60_FX")
    animate_water_plants_caustics(total, water_period=20.0, grass_period=40.0, caustics_period=40.0)
    add_particles_and_lights(col_fx, total, loop_period=40.0, tank_vis=0.45)
    t2, t3, lid, bio_l = build_filter_rig(col_fx)
    cam, target, cdata = make_camera(col_fx)

    # Exploded tower surge from f=1..56, then rich glowing hover f=56..170
    explode_keys = [
        (1, 0.0),
        (14, 0.15),
        (48, 0.96),
        (65, 1.00),
        (170, 1.00),
    ]
    for f, fac in explode_keys:
        t2.location.z = fac * 0.100
        t3.location.z = fac * 0.220
        lid.location.z = fac * 0.285
        t2.keyframe_insert(data_path="location", index=2, frame=f)
        t3.keyframe_insert(data_path="location", index=2, frame=f)
        lid.keyframe_insert(data_path="location", index=2, frame=f)
        bio_l.energy = 0.4 + fac * 54.0
        bio_l.keyframe_insert(data_path="energy", frame=f)

    cam_keys = [
        (1,   (-0.32, -0.78, 0.64), (-0.83, 0.02, 0.55), 33.0, 8.5),
        (48,  (-0.16, -1.28, 1.18), (-0.78, 0.00, 0.66), 29.0, 9.5),
        (110, (-0.26, -1.12, 1.08), (-0.80, 0.02, 0.64), 31.5, 9.0),
        (170, (-0.34, -0.96, 0.95), (-0.80, 0.02, 0.62), 33.0, 9.0),
    ]
    for f, eye, tgt, lens, fstop in cam_keys:
        cam.location = Vector(eye)
        cam.keyframe_insert(data_path="location", frame=f)
        target.location = Vector(tgt)
        target.keyframe_insert(data_path="location", frame=f)
        cdata.lens = lens
        cdata.keyframe_insert(data_path="lens", frame=f)
        cdata.dof.aperture_fstop = fstop
        cdata.dof.keyframe_insert(data_path="aperture_fstop", frame=f)

    configure_cycles_hq_fast(total, fps=20)
    bpy.ops.wm.save_as_mainfile(filepath=CONTRAST_BLEND)

    out_dir = os.path.join(BASE_DIR, "contrast_raw")
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    for f in range(1, total + 1):
        out = os.path.join(out_dir, f"c_{f:04d}.png")
        if os.path.exists(out) and os.environ.get("OVERWRITE", "0") != "1":
            continue
        scene.frame_set(f)
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        if f % 10 == 0 or f == total:
            print(f"CONTRAST_RAW PROGRESS: {f}/{total}")
            sys.stdout.flush()


def main():
    clip = os.environ.get("CLIP", "both")
    if clip in ("hero", "both"):
        build_and_render_hero()
    if clip in ("contrast", "both"):
        build_and_render_contrast()


if __name__ == "__main__":
    main()
