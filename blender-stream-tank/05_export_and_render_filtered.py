"""
Export stream_tank_filtered.blend to:
1) stream_tank_filtered.glb
2) webgl_filtered_data.json (including tank + trickle filter tower + pipes + media)
3) Render 4 Cycles CUDA views into renders_filtered/
"""

import importlib.util
import json
import os
import sys
import bpy

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_BASE = os.path.join(OUT_DIR, "03_export_360.py")
FILTERED_BLEND_PATH = os.path.join(OUT_DIR, "stream_tank_filtered.blend")
FILTERED_GLB_PATH = os.path.join(OUT_DIR, "stream_tank_filtered.glb")
FILTERED_WEBGL_PATH = os.path.join(OUT_DIR, "webgl_filtered_data.json")
RENDER_DIR = os.path.join(OUT_DIR, "renders_filtered")

_spec = importlib.util.spec_from_file_location("exp_base", EXPORT_BASE)
exp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(exp)


def classify_filter_obj(obj):
    """Map filter object material/name to color & opacity for WebGL shader."""
    mname = obj.data.materials[0].name if (obj.data.materials and obj.data.materials[0]) else ""
    if "ToteBox" in mname:
        return [0.38, 0.46, 0.54], 0.42  # Semi-translucent PP tote
    if "BoxWater" in mname or "WaterStream" in mname:
        return [0.35, 0.68, 0.78], 0.35
    if "RedValve" in mname:
        return [0.72, 0.08, 0.08], 1.0
    if "Ceramic" in mname:
        return [0.78, 0.74, 0.66], 1.0
    if "Floss" in mname:
        return [0.88, 0.90, 0.92], 1.0
    if "BioSponge" in mname:
        return [0.08, 0.09, 0.10], 1.0
    if "UPVC" in mname:
        return [0.28, 0.32, 0.36], 1.0
    if "DarkSlateTable" in mname:
        return [0.09, 0.09, 0.10], 1.0
    if "BlackAluminum" in mname or "PumpBody" in mname or "Duckbill" in mname or "EggCrate" in mname:
        return [0.10, 0.11, 0.13], 1.0
    return [0.35, 0.38, 0.42], 1.0


def export_filtered_webgl():
    # Reuse base payload pieces from 03_export_360
    rocks_out = []
    col_rocks = bpy.data.collections.get("03_Hardscape_Boulders")
    for obj in col_rocks.objects:
        if obj.type != "MESH":
            continue
        mat_name = obj.data.materials[0].name if obj.data.materials else "Mat_Rock_Slate"
        kind = 1 if "Ochre" in mat_name else (2 if "DarkMoss" in mat_name else 0)
        q = exp.triangulate_mesh_quantized(obj, decimate_ratio=0.09)
        q["name"] = obj.name
        q["kind"] = kind
        rocks_out.append(q)

    bed_q = exp.triangulate_mesh_quantized(bpy.data.objects["Substrate_Bed"], decimate_ratio=0.22)
    val_q = exp.triangulate_mesh_quantized(bpy.data.objects["Vallisneria_Curtain"], decimate_ratio=0.65)
    water_q = exp.triangulate_mesh_quantized(bpy.data.objects["Water_Surface"], decimate_ratio=0.14)

    # Pebbles
    col_bed = bpy.data.collections.get("02_Substrate_Pebbles")
    proto_map = {}
    protos_out = []
    instances = []
    import random
    rng = random.Random(42)
    for obj in col_bed.objects:
        if obj.name == "Substrate_Bed" or obj.type != "MESH":
            continue
        if obj.name.startswith("Grit_") and rng.random() > 0.25:
            continue
        if obj.name.startswith("Gravel_") and rng.random() > 0.70:
            continue
        mname = obj.data.name
        if mname not in proto_map:
            proto_map[mname] = len(protos_out)
            tmp = bpy.data.objects.new("_tmp_p", obj.data)
            bpy.context.scene.collection.objects.link(tmp)
            pq = exp.triangulate_mesh_quantized(tmp, decimate_ratio=0.32)
            bpy.data.objects.remove(tmp)
            protos_out.append(pq)
        instances.extend([
            proto_map[mname],
            round(obj.location.x, 4),
            round(obj.location.y, 4),
            round(obj.location.z, 4),
            round(obj.scale.x, 4),
            round(obj.scale.y, 4),
            round(obj.scale.z, 4),
            round(obj.rotation_euler.z, 2),
            rng.randint(0, 6),
        ])

    # Export filter tower, stand, pipes, pump, and media (converting CURVE pipes via evaluated_get!)
    filter_parts = []
    col_filt = bpy.data.collections.get("06_Trickle_Filter_System")
    for obj in col_filt.objects:
        if obj.type not in ("MESH", "CURVE"):
            continue
        # Curve objects cannot take a mesh DECIMATE modifier and already have low face counts
        q = exp.triangulate_mesh_quantized(obj, decimate_ratio=1.0)
        col_rgb, alpha = classify_filter_obj(obj)
        q["name"] = obj.name
        q["color"] = col_rgb
        q["alpha"] = alpha
        filter_parts.append(q)

    payload = {
        "rocks": rocks_out,
        "bed": bed_q,
        "vallisneria": val_q,
        "water": water_q,
        "pebbleProtos": protos_out,
        "pebbleInstances": instances,
        "filterParts": filter_parts,
    }
    with open(FILTERED_WEBGL_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    print("FILTERED WEBGL BYTES:", os.path.getsize(FILTERED_WEBGL_PATH))


def render_filtered_views():
    os.makedirs(RENDER_DIR, exist_ok=True)
    scene = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type == "CUDA")
    scene.cycles.device = "GPU"
    scene.cycles.samples = int(os.environ.get("RENDER_SAMPLES", "80"))
    scene.render.resolution_x = int(os.environ.get("RENDER_W", "1600"))
    scene.render.resolution_y = int(os.environ.get("RENDER_H", "900"))

    for cname in ("Cam1_FrontWide", "Cam2_FilterDetail", "Cam3_RightIntake", "Cam4_TopOverview"):
        cam_obj = bpy.data.objects.get(cname)
        if not cam_obj:
            continue
        scene.camera = cam_obj
        out_path = os.path.join(RENDER_DIR, f"{cname}.png")
        scene.render.filepath = out_path
        print(f"RENDERING {cname} -> {out_path}...")
        sys.stdout.flush()
        bpy.ops.render.render(write_still=True)
        print(f"DONE {cname}")


def main():
    bpy.ops.wm.open_mainfile(filepath=FILTERED_BLEND_PATH)
    bg = bpy.data.objects.get("Tank_Backdrop")
    if bg:
        bg.hide_set(True)
    bpy.ops.export_scene.gltf(filepath=FILTERED_GLB_PATH, export_format="GLB", use_visible=True, export_apply=True)
    print("EXPORTED GLB:", FILTERED_GLB_PATH, os.path.getsize(FILTERED_GLB_PATH))
    export_filtered_webgl()
    if bg:
        bg.hide_set(False)
    render_filtered_views()


if __name__ == "__main__":
    main()
