"""
EP.01 Macro One-Take Blender Scene & Animation Builder / Renderer.
Reads stream_tank_filtered.blend WITHOUT modifying any V3 or filtered files,
adds:
  1) Organic N detritus crumbs in the right-rear pump sand pit (strictly NO 3D fish)
  2) Valence-colored nitrogen flow tracer beads along Pump -> Back Pipe -> 3-Tier Filter -> Duckbill -> Tank Gyre
  3) Animated 3D Exploded View of the 3-tier tote filter tower + internal BioMedia core lighting
  4) Smooth 140-frame One-Take camera rig (Cam_OneTake + Cam_Target) covering all key shots & callback loop
Saves stream_tank_nitrogen_ep01.blend and renders to renders_nitrogen_ep01/macro/.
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
EP01_BLEND = os.path.join(OUT_DIR, "stream_tank_nitrogen_ep01.blend")
RENDER_DIR = os.path.join(OUT_DIR, "renders_nitrogen_ep01", "macro")

TOTAL_FRAMES = 140
FPS = 24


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


def animate_water_and_plants():
    """Keep water ripples, Vallisneria sway, and caustics gently alive over 140 frames."""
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
            amp_r = 0.0036 * env
            amp_s = 0.0018
            k_r = 42.0
            k_s = 20.0 * co.x + 12.0 * co.y
            sk_sin.data[i].co = co + Vector((0, 0, amp_r * math.sin(d * k_r) + amp_s * math.sin(k_s)))
            sk_cos.data[i].co = co + Vector((0, 0, amp_r * math.cos(d * k_r) + amp_s * math.cos(k_s)))
        for f in range(1, TOTAL_FRAMES + 1):
            ph = 2.0 * math.pi * (f - 1) / 28.0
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
        for f in range(1, TOTAL_FRAMES + 1):
            ph = 2.0 * math.pi * (f - 1) / 36.0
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
            for f in range(1, TOTAL_FRAMES + 1):
                ph = 2.0 * math.pi * (f - 1) / 32.0
                w_in.default_value = 0.45 * math.sin(ph)
                w_in.keyframe_insert(data_path="default_value", frame=f)


def build_exploded_filter_rig(col_fx):
    """
    Parent Tier 2 & Tier 3 filter components to empties at (0,0,0) so world transforms
    never shift at rest (fac=0), while keyframing clean Z explosion offsets!
    Also add an internal bio-media core light inside Tier 2.
    """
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
        elif n.startswith("BioRing_"):
            if obj.location.z > 0.48:
                reparent_keep_world(obj, tier2_pivot)

    # Internal glowing bio-factory core light in Tier 2 (ignites during 06-C & climax!)
    bio_light_data = bpy.data.lights.new("Light_BioMedia_Core", type="POINT")
    bio_light_data.energy = 0.2
    bio_light_data.shadow_soft_size = 0.14
    bio_light_data.color = (1.0, 0.74, 0.18)
    bio_light = bpy.data.objects.new("Light_BioMedia_Core", bio_light_data)
    bio_light.location = (-0.835, 0.0, 0.565)
    col_fx.objects.link(bio_light)
    reparent_keep_world(bio_light, tier2_pivot)

    # Secondary right-rear pump pit spotlight so residual food & pump intake pop clearly
    pump_spot_data = bpy.data.lights.new("Light_PumpPit_Spot", type="SPOT")
    pump_spot_data.energy = 7.5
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

    explode_keys = [
        (1, 0.0), (52, 0.0),
        (56, 1.0), (65, 1.0),
        (66, 0.45), (74, 0.25),
        (78, 0.0), (102, 0.0),
        (105, 0.78), (116, 0.92), (132, 0.92),
        (136, 0.0), (140, 0.0),
    ]
    for f, fac in explode_keys:
        tier2_pivot.location.z = fac * 0.100
        tier3_pivot.location.z = fac * 0.220
        lid_pivot.location.z = fac * 0.285
        tier2_pivot.keyframe_insert(data_path="location", index=2, frame=f)
        tier3_pivot.keyframe_insert(data_path="location", index=2, frame=f)
        lid_pivot.keyframe_insert(data_path="location", index=2, frame=f)

        bio_light_data.energy = 0.4 + fac * 52.0
        bio_light_data.color = (1.0, 0.65, 0.06) if f < 100 else (0.12, 0.85, 1.0)
        bio_light_data.keyframe_insert(data_path="energy", frame=f)
        bio_light_data.keyframe_insert(data_path="color", frame=f)


def build_nitrogen_particles(col_fx):
    """
    Create:
    1) Glowing amber organic food crumbs in the right-rear pump pit (NO 3D fish)
    2) Continuous valence-colored tracer spheres flowing through the whole loop
    3) Underwater luminous cyan NO3- particles for climax & callback
    """
    rng = random.Random(202601)

    mat_amber = make_emissive_mat("Mat_N_Amber", (1.0, 0.45, 0.08), strength=5.5, rough=0.35)
    mat_gold = make_emissive_mat("Mat_N_Gold", (1.0, 0.82, 0.12), strength=6.0, rough=0.2)
    mat_rose = make_emissive_mat("Mat_N_Rose", (0.98, 0.22, 0.40), strength=6.0, rough=0.2)
    mat_cyan = make_emissive_mat("Mat_N_Cyan", (0.08, 0.82, 0.96), strength=5.8, rough=0.2)

    # Shared low-poly sphere mesh
    sp_mesh = bpy.data.meshes.new("TracerSphere_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bm.to_mesh(sp_mesh)
    bm.free()
    for p in sp_mesh.polygons:
        p.use_smooth = True

    # 1) Detritus crumbs in right-rear sand pit (x~0.49..0.56, y~0.09..0.17, z~0.045..0.11)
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
        obj.scale = (r, r, r)
        # Gentle suction pull toward pump grille (0.525, 0.125, 0.08)
        for f in range(1, TOTAL_FRAMES + 1, 2):
            u = ((i / 28.0) + (f - 1) / 36.0) % 1.0
            px = x0 + (0.528 - x0) * (u ** 1.4) + math.sin(u * 6.0 + i) * 0.003
            py = y0 + (0.122 - y0) * (u ** 1.4)
            pz = z0 + (0.075 - z0) * (u ** 1.2) + 0.008 * math.sin(u * math.pi)
            obj.location = (px, py, pz)
            sc = r * math.sin(math.pi * u) * 1.25
            obj.scale = (sc, sc, sc)
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="scale", frame=f)

    # 2) Hydraulic pipe & gyre loop nitrogen tracers (from pump -> pipe -> tank gyre)
    # Path points: Pump -> back rim -> red valve -> spray bar (amber->gold); duckbill -> tank gyre (cyan)
    feed_path = [
        Vector((0.540, 0.140, 0.114)),
        Vector((0.540, 0.140, 0.432)),
        Vector((0.540, 0.185, 0.432)),
        Vector((-0.200, 0.185, 0.432)),
        Vector((-0.835, 0.185, 0.432)),
        Vector((-0.835, 0.185, 0.755)),
        Vector((-0.835, 0.000, 0.755)),
    ]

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

    for i in range(24):
        m = sp_mesh.copy()
        m.materials.append(mat_amber if i % 2 == 0 else mat_gold)
        obj = bpy.data.objects.new(f"PipeTracer_{i:02d}", m)
        col_fx.objects.link(obj)
        r = 0.0055
        for f in range(1, TOTAL_FRAMES + 1, 2):
            u = ((i / 24.0) + (f - 1) / 40.0) % 1.0
            pos = sample_poly(feed_path, u)
            # Offset slightly in front of pipe or glowing along pipe outer surface so visible!
            obj.location = pos + Vector((0, -0.012, 0))
            sc = r * (0.6 + 0.4 * math.sin(u * math.pi))
            obj.scale = (sc, sc, sc)
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="scale", frame=f)

    # 3) Duckbill -> Back wall -> Front right gyre cyan NO3- tracers inside tank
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
        for f in range(1, TOTAL_FRAMES + 1, 2):
            u = ((i / 36.0) + (f - 1) / 48.0) % 1.0
            pos = sample_poly(gyre_path, u) + jitter * math.sin(u * math.pi)
            obj.location = pos
            # Calm minimal particles during 13 pre_drop (f 91..103), bright during drop2 & climax
            if 91 <= f <= 103:
                vis = 0.12
            elif f < 75:
                vis = 0.35
            else:
                vis = 1.0
            sc = r * math.sin(math.pi * u) * vis
            obj.scale = (sc, sc, sc)
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="scale", frame=f)


def build_one_take_camera(col_fx):
    """Build smooth Cam_OneTake tracking Cam_Target across 140 continuous frames."""
    # Remove legacy cameras as active scene camera (keep objects or ignore)
    target = bpy.data.objects.new("Cam_OneTake_Target", None)
    target.empty_display_type = "PLAIN_AXES"
    col_fx.objects.link(target)

    cdata = bpy.data.cameras.new("Cam_OneTake_Data")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 30.0
    cdata.dof.use_dof = True
    cdata.dof.focus_object = target
    cdata.dof.aperture_fstop = 8.0

    cam = bpy.data.objects.new("Cam_OneTake", cdata)
    col_fx.objects.link(cam)
    con = cam.constraints.new(type="TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    bpy.context.scene.camera = cam

    # (frame, eye, target, lens_mm, fstop)
    keyframes = [
        # 01 hook -> 02 title
        (1,   (-0.22, -2.18, 0.46), (-0.22, 0.02, 0.36), 37.0, 9.0),
        (10,  ( 0.06, -1.26, 0.29), ( 0.14, 0.02, 0.21), 42.0, 8.0),
        # 03 prelude: right-rear pump sand pit close-up (clear over front boulders into pit)
        (16,  ( 0.44, -0.16, 0.35), ( 0.53, 0.135, 0.070), 23.0, 8.0),
        (27,  ( 0.58, -0.15, 0.34), ( 0.535, 0.14, 0.068), 23.0, 8.0),
        # 04 drop1_c1: rise & R->L whip pan along back pipe into Tier 3 white floss
        (30,  ( 0.48, -0.44, 0.54), ( 0.34, 0.16, 0.42), 30.0, 8.0),
        (35,  (-0.18, -0.72, 0.72), (-0.25, 0.15, 0.48), 29.0, 8.0),
        (42,  (-0.42, -0.72, 0.98), (-0.83, 0.02, 0.72), 31.0, 8.0),
        # 05 case2: descend from Tier 3 sponge to Tier 2 bio-media
        (48,  (-0.34, -0.76, 0.76), (-0.83, 0.02, 0.58), 32.0, 8.0),
        (53,  (-0.32, -0.78, 0.64), (-0.83, 0.02, 0.55), 33.0, 8.0),
        # 06-C contrast: Roll 1 Exploded View high angle looking into glowing Tier 2 bacteria houses!
        (57,  (-0.16, -1.28, 1.18), (-0.78, 0.00, 0.66), 29.0, 9.5),
        (65,  (-0.28, -1.04, 1.04), (-0.80, 0.02, 0.64), 32.0, 9.0),
        # 10 macro -> 11 cooldown: Tier 2 down to Tier 1 bulkhead & rim
        (66,  (-0.36, -0.78, 0.72), (-0.83, 0.02, 0.60), 34.0, 8.5),
        (72,  (-0.32, -0.70, 0.52), (-0.72, 0.05, 0.44), 34.0, 8.5),
        (76,  (-0.24, -0.58, 0.48), (-0.54, 0.10, 0.35), 35.0, 8.5),
        # 12 emerge: 7-beat push along duckbill outflow & gyre
        (79,  (-0.22, -0.46, 0.44), (-0.49, 0.105, 0.316), 36.0, 7.5),
        (85,  (-0.10, -0.54, 0.40), (-0.25, 0.06, 0.27), 38.0, 8.0),
        (92,  ( 0.02, -0.44, 0.30), (-0.02, 0.04, 0.21), 38.0, 8.0),
        # 13 pre_drop: ultra-serene glass-front underwater glide
        (94,  (-0.04, -0.32, 0.20), ( 0.12, 0.04, 0.18), 34.0, 7.0),
        (103, ( 0.04, -0.32, 0.195), ( 0.20, 0.04, 0.18), 34.0, 7.0),
        # 14 drop2_hit: explosive breach to wide 3/4 exploded hero (full tower + full tank fit inside!)
        (105, (-0.18, -2.35, 0.72), (-0.22, 0.02, 0.46), 34.0, 9.5),
        (115, (-0.42, -2.28, 0.80), (-0.24, 0.02, 0.46), 34.0, 9.5),
        # 15 climax: Sweeping 160-deg Grand Orbital Fly-Around
        (118, (-1.52, -1.06, 1.06), (-0.38, 0.02, 0.52), 27.0, 9.5),
        (124, ( 0.00, -1.96, 1.14), (-0.18, 0.02, 0.46), 28.0, 9.5),
        (132, ( 1.12, -1.24, 0.76), (-0.12, 0.02, 0.40), 29.0, 9.5),
        # 16 axioms -> 17 callback: smooth return to exact Frame 1 framing
        (136, ( 0.10, -1.96, 0.50), (-0.20, 0.02, 0.35), 36.0, 9.0),
        (140, (-0.22, -2.18, 0.46), (-0.22, 0.02, 0.36), 37.0, 9.0),
    ]

    for f, eye, tgt, lens, fstop in keyframes:
        cam.location = Vector(eye)
        cam.keyframe_insert(data_path="location", frame=f)
        target.location = Vector(tgt)
        target.keyframe_insert(data_path="location", frame=f)
        cdata.lens = lens
        cdata.keyframe_insert(data_path="lens", frame=f)
        cdata.dof.aperture_fstop = fstop
        cdata.dof.keyframe_insert(data_path="aperture_fstop", frame=f)


def configure_render(mode):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.fps = FPS

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type == "CUDA")

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.render.use_persistent_data = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6

    if mode == "final":
        scene.cycles.samples = 48
        scene.cycles.adaptive_threshold = 0.025
        scene.render.resolution_x = 1600
        scene.render.resolution_y = 900
    else:
        scene.cycles.samples = 18
        scene.cycles.adaptive_threshold = 0.05
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720

    scene.render.resolution_percentage = 100
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.30


def main():
    action = os.environ.get("ACTION", "build_test")
    quality = os.environ.get("QUALITY", "preview")

    if action in ("build_only", "build_test", "build_and_render"):
        bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
        col_fx = ensure_collection("07_Nitrogen_EP01_FX")
        animate_water_and_plants()
        build_exploded_filter_rig(col_fx)
        build_nitrogen_particles(col_fx)
        build_one_take_camera(col_fx)
        configure_render(quality)
        bpy.ops.wm.save_as_mainfile(filepath=EP01_BLEND)
        print("SAVED EP01 MACRO BLEND:", EP01_BLEND)
    else:
        bpy.ops.wm.open_mainfile(filepath=EP01_BLEND)
        configure_render(quality)

    os.makedirs(RENDER_DIR, exist_ok=True)
    scene = bpy.context.scene

    if action == "build_test":
        test_frames = [22, 58, 124]
        for f in test_frames:
            scene.frame_set(f)
            scene.render.filepath = os.path.join(RENDER_DIR, f"test_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
            print("TEST RENDERED:", f)
    elif action in ("render_all", "build_and_render"):
        f_start = int(os.environ.get("F_START", "1"))
        f_end = int(os.environ.get("F_END", str(TOTAL_FRAMES)))
        for f in range(f_start, f_end + 1):
            out = os.path.join(RENDER_DIR, f"m_{f:04d}.png")
            if os.path.exists(out) and os.environ.get("OVERWRITE", "0") != "1":
                continue
            scene.frame_set(f)
            scene.render.filepath = out
            bpy.ops.render.render(write_still=True)
            if f % 10 == 0 or f == f_end:
                print(f"MACRO PROGRESS: {f}/{f_end}")
                sys.stdout.flush()


if __name__ == "__main__":
    main()
