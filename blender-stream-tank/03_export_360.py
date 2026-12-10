"""
Export stream_tank.blend to:
1) stream_tank.glb (full-detail glTF binary for external 3D viewers)
2) Compact quantized JSON/base64 payload for the real-time 360 WebGL viewer.
"""

import base64
import json
import os
import random
import struct
import bpy
import bmesh

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(OUT_DIR, "stream_tank.blend")
GLB_PATH = os.path.join(OUT_DIR, "stream_tank.glb")
WEBGL_DATA_PATH = os.path.join(OUT_DIR, "webgl_scene_data.json")


def triangulate_mesh_quantized(obj, decimate_ratio=1.0):
    """Evaluate object mesh to world space (with optional temp decimation), triangulate, and pack Int16/Int8."""
    mod = None
    if decimate_ratio < 0.99:
        mod = obj.modifiers.new("TempDecimate", "DECIMATE")
        mod.ratio = decimate_ratio

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.transform(obj.matrix_world)

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    bm.verts.ensure_lookup_table()

    verts_pos = []
    verts_norm = []
    indices = []
    for v in bm.verts:
        verts_pos.extend((
            max(-32767, min(32767, int(round(v.co.x * 20000.0)))),
            max(-32767, min(32767, int(round(v.co.y * 20000.0)))),
            max(-32767, min(32767, int(round(v.co.z * 20000.0)))),
        ))
        verts_norm.extend((
            max(-127, min(127, int(round(v.normal.x * 127.0)))),
            max(-127, min(127, int(round(v.normal.y * 127.0)))),
            max(-127, min(127, int(round(v.normal.z * 127.0)))),
        ))

    for f in bm.faces:
        if len(f.verts) == 3:
            indices.extend((f.verts[0].index, f.verts[1].index, f.verts[2].index))

    bm.free()
    eval_obj.to_mesh_clear()
    if mod is not None:
        obj.modifiers.remove(mod)

    use_u32 = (len(verts_pos) // 3) > 65535
    fmt = "I" if use_u32 else "H"
    return {
        "nVerts": len(verts_pos) // 3,
        "nIdx": len(indices),
        "u32": use_u32,
        "pos": base64.b64encode(struct.pack(f"<{len(verts_pos)}h", *verts_pos)).decode("ascii"),
        "norm": base64.b64encode(struct.pack(f"<{len(verts_norm)}b", *verts_norm)).decode("ascii"),
        "idx": base64.b64encode(struct.pack(f"<{len(indices)}{fmt}", *indices)).decode("ascii"),
    }


def export_webgl_payload():
    rocks_out = []
    col_rocks = bpy.data.collections.get("03_Hardscape_Boulders")
    for obj in col_rocks.objects:
        if obj.type != "MESH":
            continue
        mat_name = obj.data.materials[0].name if obj.data.materials else "Mat_Rock_Slate"
        kind = 1 if "Ochre" in mat_name else (2 if "DarkMoss" in mat_name else 0)
        # Voxel-remeshed rocks have ~12-16k faces; 0.09 decimate -> ~1,200 clean tris for 60fps WebGL
        q = triangulate_mesh_quantized(obj, decimate_ratio=0.09)
        q["name"] = obj.name
        q["kind"] = kind
        rocks_out.append(q)

    bed_q = triangulate_mesh_quantized(bpy.data.objects["Substrate_Bed"], decimate_ratio=0.22)
    val_q = triangulate_mesh_quantized(bpy.data.objects["Vallisneria_Curtain"], decimate_ratio=0.65)
    water_q = triangulate_mesh_quantized(bpy.data.objects["Water_Surface"], decimate_ratio=0.14)

    col_bed = bpy.data.collections.get("02_Substrate_Pebbles")
    proto_map = {}
    protos_out = []
    instances = []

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
            # Lightweight local-space prototype
            tmp = bpy.data.objects.new("_tmp_p", obj.data)
            bpy.context.scene.collection.objects.link(tmp)
            pq = triangulate_mesh_quantized(tmp, decimate_ratio=0.32)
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

    payload = {
        "rocks": rocks_out,
        "bed": bed_q,
        "vallisneria": val_q,
        "water": water_q,
        "pebbleProtos": protos_out,
        "pebbleInstances": instances,
    }
    with open(WEBGL_DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    print("WEBGL_DATA_BYTES:", os.path.getsize(WEBGL_DATA_PATH))


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    bg = bpy.data.objects.get("Tank_Backdrop")
    if bg:
        bg.hide_set(True)
        bg.select_set(False)
    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format="GLB",
        use_visible=True,
        export_apply=True,
    )
    print("EXPORTED GLB:", GLB_PATH, os.path.getsize(GLB_PATH))
    export_webgl_payload()


if __name__ == "__main__":
    main()
