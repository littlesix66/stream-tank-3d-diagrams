"""
Create a true animated Blender scene (stream_tank_filtered_animated.blend) and render
a seamless 48-frame (24 fps, 2.0s loop) MP4 video showing:
1) Traveling water surface ripples radiating from the left duckbill inflow
2) Hydrodynamic L->R swaying Vallisneria blades via periodic Sin/Cos Shape Keys
3) Moving underwater caustic light shimmer
4) Streaming micro-bubbles erupting from the left duckbill nozzle & rising to the surface
5) Falling trickle droplets inside the left 3-tier tote filter (spray bar -> floss -> media -> reservoir)
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_BLEND = os.path.join(OUT_DIR, "stream_tank_filtered.blend")
ANIM_BLEND = os.path.join(OUT_DIR, "stream_tank_filtered_animated.blend")
VIDEO_PATH = os.path.join(OUT_DIR, "renders_filtered", "stream_tank_dynamic.mp4")

N_FRAMES = 48
FPS = 24


def add_periodic_shape_keys(obj, delta_fn):
    """
    Add Basis + Wave_Sin + Wave_Cos Shape Keys and keyframe cos(phase), -sin(phase)
    over frames 1..N_FRAMES+1 to produce an exact seamless traveling wave loop.
    """
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    sk_sin = obj.shape_key_add(name="Wave_Sin", from_mix=False)
    sk_cos = obj.shape_key_add(name="Wave_Cos", from_mix=False)
    sk_sin.slider_min = -1.0
    sk_sin.slider_max = 1.0
    sk_cos.slider_min = -1.0
    sk_cos.slider_max = 1.0

    basis_verts = obj.data.shape_keys.key_blocks["Basis"].data
    for i, bv in enumerate(basis_verts):
        ds, dc = delta_fn(bv.co)
        sk_sin.data[i].co = bv.co + ds
        sk_cos.data[i].co = bv.co + dc

    for f in range(1, N_FRAMES + 2):
        phase = 2.0 * math.pi * (f - 1) / float(N_FRAMES)
        sk_sin.value = math.cos(phase)
        sk_cos.value = -math.sin(phase)
        sk_sin.keyframe_insert(data_path="value", frame=f)
        sk_cos.keyframe_insert(data_path="value", frame=f)


def animate_water_surface():
    water = bpy.data.objects.get("Water_Surface")
    if not water:
        return

    def water_delta(co: Vector):
        d = math.hypot(co.x - (-0.49), co.y - 0.105)
        env = math.exp(-d * 1.35)
        amp_r = 0.0036 * env
        amp_s = 0.0018
        k_r = 42.0
        k_s = 20.0 * co.x + 12.0 * co.y
        dz_sin = amp_r * math.sin(d * k_r) + amp_s * math.sin(k_s)
        dz_cos = amp_r * math.cos(d * k_r) + amp_s * math.cos(k_s)
        return Vector((0.0, 0.0, dz_sin)), Vector((0.0, 0.0, dz_cos))

    add_periodic_shape_keys(water, water_delta)


def animate_vallisneria():
    grass = bpy.data.objects.get("Vallisneria_Curtain")
    if not grass:
        return

    def grass_delta(co: Vector):
        h = max(0.0, min(1.0, (co.z - 0.045) / 0.30))
        hp = h ** 1.55
        ph = co.x * 8.2 + co.y * 10.0
        ax = 0.017 * hp
        ay = 0.007 * hp
        az = -0.004 * hp
        ds = Vector((ax * math.sin(ph), ay * math.cos(ph), az * abs(math.sin(ph))))
        dc = Vector((ax * math.cos(ph), -ay * math.sin(ph), az * abs(math.cos(ph))))
        return ds, dc

    add_periodic_shape_keys(grass, grass_delta)


def animate_caustic_light():
    led = bpy.data.lights.get("Light_Aquarium_LED")
    if not led or not led.node_tree:
        return
    nt = led.node_tree
    vor = next((n for n in nt.nodes if n.type == "TEX_VORONOI"), None)
    if vor is None:
        return
    vor.voronoi_dimensions = "4D"
    w_in = vor.inputs["W"]
    for f in range(1, N_FRAMES + 2):
        phase = 2.0 * math.pi * (f - 1) / float(N_FRAMES)
        w_in.default_value = 0.45 * math.sin(phase)
        w_in.keyframe_insert(data_path="default_value", frame=f)


def animate_bubbles_and_droplets():
    col = bpy.data.collections.get("06_Trickle_Filter_System") or bpy.data.collections.get("05_Bubbles_Lighting_Cams")

    # 1. Animate existing InflowBubbles smoothly along the L -> R jet arc
    rng = random.Random(202612)
    inflow_bubbles = [o for o in bpy.data.objects if o.name.startswith("InflowBubble_")]
    for idx, b in enumerate(inflow_bubbles):
        base_r = max(0.0008, b.scale.x)
        phase0 = (idx / max(1, len(inflow_bubbles)))
        y_off = rng.uniform(-0.02, 0.02)
        z_jit = rng.uniform(-0.012, 0.015)
        span_x = rng.uniform(0.32, 0.58)
        for f in range(1, N_FRAMES + 2):
            t = (phase0 + (f - 1) / float(N_FRAMES)) % 1.0
            bx = -0.48 + t * span_x
            by = 0.105 - t * 0.03 + y_off * (0.5 + t * 2.0) + math.sin(t * 9.0 + idx) * 0.008
            bz = min(0.357, 0.316 - 0.032 * math.sin(t * math.pi * 0.65) + (t * t) * 0.075 + z_jit * t)
            b.location = (bx, by, bz)
            # Smooth fade-in and fade-out at surface burst so wrapping is invisible!
            sc = base_r * math.sin(math.pi * t) * 1.4
            b.scale = (sc, sc, sc * 0.85)
            b.keyframe_insert(data_path="location", frame=f)
            b.keyframe_insert(data_path="scale", frame=f)

    # 2. Create and animate 42 falling water droplets inside the left 3-tier tote filter!
    drop_mat = bpy.data.materials.get("Mat_WaterStream") or bpy.data.materials.get("Mat_Bubble")
    d_mesh = bpy.data.meshes.new("TrickleDrop_Proto")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.z *= 1.55  # Teardrop elongation!
    bm.to_mesh(d_mesh)
    bm.free()
    if drop_mat:
        d_mesh.materials.append(drop_mat)
    for p in d_mesh.polygons:
        p.use_smooth = True

    tx = -0.835
    for k in range(42):
        d_obj = bpy.data.objects.new(f"TrickleDrop_{k:02d}", d_mesh)
        col.objects.link(d_obj)
        tier = k % 3  # 0: Tier3 spray bar->floss, 1: Tier3->Tier2 media, 2: Tier2->Tier1 water
        dx = tx + (((k % 9) - 4) * 0.034 if tier == 0 else rng.uniform(-0.14, 0.14))
        dy = (rng.uniform(-0.008, 0.008) if tier == 0 else rng.uniform(-0.11, 0.11))
        z0 = 0.752 if tier == 0 else (0.650 if tier == 1 else 0.500)
        z_drop = 0.046 if tier == 0 else (0.068 if tier == 1 else 0.078)
        phase0 = rng.random()
        base_r = rng.uniform(0.0022, 0.0034)
        for f in range(1, N_FRAMES + 2):
            # 2 cycles per 48 frames (every 1.0s) for brisk gravity fall
            u = (phase0 + 2.0 * (f - 1) / float(N_FRAMES)) % 1.0
            dz = z0 - (u * u) * z_drop
            sc = base_r * math.sin(math.pi * u) * 1.35
            d_obj.location = (dx, dy, dz)
            d_obj.scale = (sc, sc, sc * 1.35)
            d_obj.keyframe_insert(data_path="location", frame=f)
            d_obj.keyframe_insert(data_path="scale", frame=f)


def configure_animation_render():
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = N_FRAMES
    scene.frame_step = 1
    scene.render.fps = FPS

    # Slightly elevated dynamic camera framing both tank & translucent trickle filter
    cam = bpy.data.objects.get("Cam1_FrontWide")
    if cam:
        scene.camera = cam

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type == "CUDA")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 28
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    os.makedirs(os.path.dirname(VIDEO_PATH), exist_ok=True)
    scene.render.filepath = VIDEO_PATH
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    animate_water_surface()
    animate_vallisneria()
    animate_caustic_light()
    animate_bubbles_and_droplets()
    configure_animation_render()

    bpy.ops.wm.save_as_mainfile(filepath=ANIM_BLEND)
    print("SAVED ANIMATED BLEND:", ANIM_BLEND)

    if os.environ.get("RENDER_VIDEO", "1") == "1":
        print("RENDERING MP4:", VIDEO_PATH)
        bpy.ops.render.render(animation=True)
        print("FINISHED MP4:", VIDEO_PATH)


if __name__ == "__main__":
    main()
