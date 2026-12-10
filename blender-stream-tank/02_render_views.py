"""Render all 4 camera angles of the stream tank scene using Cycles CUDA."""

import os
import sys
import bpy

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(OUT_DIR, "stream_tank.blend")
RENDER_DIR = os.path.join(OUT_DIR, "renders")


def main():
    os.makedirs(RENDER_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

    scene = bpy.context.scene
    # Ensure CUDA GPU enabled on load
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type == "CUDA")
    scene.cycles.device = "GPU"

    # Allow passing --samples N or --res WxH via env vars for fast preview vs final
    samples = int(os.environ.get("RENDER_SAMPLES", "96"))
    res_x = int(os.environ.get("RENDER_W", "1600"))
    res_y = int(os.environ.get("RENDER_H", "900"))
    scene.cycles.samples = samples
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y

    cam_names = ["Cam1_Front", "Cam2_LeftLow", "Cam3_RightLow", "Cam4_TopOverview"]
    only = os.environ.get("RENDER_ONLY", "")
    if only:
        cam_names = [c.strip() for c in only.split(",") if c.strip()]

    for cname in cam_names:
        cam_obj = bpy.data.objects.get(cname)
        if cam_obj is None:
            print(f"SKIP missing camera: {cname}")
            continue
        scene.camera = cam_obj
        out_path = os.path.join(RENDER_DIR, f"{cname}.png")
        scene.render.filepath = out_path
        print(f"RENDERING {cname} -> {out_path} ({res_x}x{res_y}, {samples} spp)...")
        sys.stdout.flush()
        bpy.ops.render.render(write_still=True)
        print(f"DONE {cname}")


if __name__ == "__main__":
    main()
