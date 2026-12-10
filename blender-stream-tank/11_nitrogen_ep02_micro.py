"""
EP.02 Micro 3D Transparent RGBA Objects Generator & Renderer.
Renders true-Alpha transparent Cycles CUDA 3D sequences into renders_nitrogen_ep02/micro/:
  - bio_leaf_00..23 : 3D glowing aquatic leaf stroma / chloroplast cutaway (assimilation NR/NiR)
  - sand_core_00..23: 3D oxic-outer / anoxic-cobalt-inner substrate cutaway releasing N2 bubbles
  - mol_no_00..15   : NO heteronuclear radical (coral-violet N = red O + orbital ring)
  - mol_n2o_00..15  : N2O linear greenhouse molecule (N≡N-O + amber ring)
  - mol_n2_00..15   : N2 symmetrical triple-bond silver-cyan gas dumbbell + shimmer ring
"""

import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Euler

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
MICRO_BLEND = os.path.join(OUT_DIR, "nitrogen_ep02_micro.blend")
RENDER_DIR = os.path.join(OUT_DIR, "renders_nitrogen_ep02", "micro")


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type == "CUDA")
    scene.cycles.device = "GPU"
    scene.render.use_persistent_data = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.samples = 24
    scene.cycles.adaptive_threshold = 0.04
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.50

    world = bpy.data.worlds.new("MicroWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.04, 0.06, 0.09, 1.0)
    bg.inputs["Strength"].default_value = 0.40
    scene.world = world
    return scene


def make_mat(name, base, rough=0.25, metal=0.0, emit_col=None, emit_str=0.0, alpha=1.0, ior=1.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["IOR"].default_value = ior
    if alpha < 1.0:
        bsdf.inputs["Transmission Weight"].default_value = 1.0 - alpha
        bsdf.inputs["Alpha"].default_value = min(1.0, alpha + 0.35)
    if emit_col and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return mat


def make_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    col.hide_render = True
    return col


def add_studio_lights():
    col = bpy.data.collections.new("Micro_Lights")
    bpy.context.scene.collection.children.link(col)

    def area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(lo)

    area("Key",  (1.5, -1.6, 1.8), (0, 0, 0), 160.0, 1.4, (0.92, 0.98, 1.0))
    area("Rim",  (-1.8, 1.6, 1.3), (0, 0, 0), 140.0, 1.2, (0.25, 0.90, 0.85))
    area("Fill", (-1.5, -1.5, -0.9), (0, 0, 0), 45.0, 1.8, (0.20, 0.65, 1.0))


def setup_cam():
    tgt = bpy.data.objects.new("MicroCamTgt", None)
    bpy.context.scene.collection.children[0].objects.link(tgt)
    cd = bpy.data.cameras.new("MicroCamData")
    cd.lens = 52.0
    cam = bpy.data.objects.new("MicroCam", cd)
    bpy.context.scene.collection.children[0].objects.link(cam)
    cam.location = Vector((0, -1.9, 0.42))
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    return cam, tgt


def make_sphere(col, name, loc, r, mat, subs=3):
    m = bpy.data.meshes.new(name + "_M")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subs, radius=r)
    bm.to_mesh(m); bm.free()
    for p in m.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, m)
    o.location = loc
    m.materials.append(mat)
    col.objects.link(o)
    return o


def make_rod(col, name, p0, p1, r, mat, segs=16):
    p0, p1 = Vector(p0), Vector(p1)
    v = p1 - p0
    length = v.length
    m = bpy.data.meshes.new(name + "_M")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=length)
    bm.to_mesh(m); bm.free()
    for p in m.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, m)
    o.location = (p0 + p1) * 0.5
    o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    m.materials.append(mat)
    col.objects.link(o)
    return o


def make_ring(col, name, r_major, r_minor, mat, rot=(0, 0, 0)):
    m = bpy.data.meshes.new(name + "_M")
    bm = bmesh.new()
    n_u, n_v = 48, 12
    verts = []
    for i in range(n_u):
        u = 2 * math.pi * i / n_u
        row = []
        for j in range(n_v):
            v = 2 * math.pi * j / n_v
            rr = r_major + r_minor * math.cos(v)
            row.append(bm.verts.new((rr * math.cos(u), rr * math.sin(u), r_minor * math.sin(v))))
        verts.append(row)
    for i in range(n_u):
        ni = (i + 1) % n_u
        for j in range(n_v):
            nj = (j + 1) % n_v
            bm.faces.new((verts[i][j], verts[ni][j], verts[ni][nj], verts[i][nj]))
    bm.to_mesh(m); bm.free()
    for p in m.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, m)
    o.rotation_euler = Euler(rot)
    m.materials.append(mat)
    col.objects.link(o)
    return o


def build_bio_leaf(root_col):
    """3D tilted translucent emerald aquatic chloroplast reactor with stacked thylakoid grana & glowing Fd_red."""
    piv = bpy.data.objects.new("BioLeaf_Pivot", None)
    root_col.objects.link(piv)

    mat_leaf = make_mat("Mat_LeafWall", (0.04, 0.58, 0.28), rough=0.14, emit_col=(0.05, 0.55, 0.28), emit_str=0.28, alpha=0.28)
    mat_chl = make_mat("Mat_Chloro", (0.22, 0.96, 0.36), rough=0.25, emit_col=(0.45, 1.0, 0.22), emit_str=1.40)
    mat_fd = make_mat("Mat_FdRed", (0.18, 0.96, 0.88), rough=0.18, emit_col=(0.15, 0.98, 0.90), emit_str=1.55)

    m = bpy.data.meshes.new("LeafShell_M")
    bm = bmesh.new()
    nu, nv = 40, 14
    ring_verts = []
    for j in range(nv):
        v = -0.26 + 0.52 * j / (nv - 1)
        z_curve = 0.05 * math.cos(v * 2.2) - 0.10 * (1 - abs(v / 0.26))
        row = []
        for i in range(nu):
            u = 2 * math.pi * i / nu
            rx = 0.37 * math.sqrt(max(0.20, 1.0 - (v / 0.32) ** 2))
            ry = 0.25 * math.sqrt(max(0.20, 1.0 - (v / 0.32) ** 2))
            row.append(bm.verts.new((rx * math.cos(u), ry * math.sin(u), v * 0.65 + z_curve * 0.2)))
        ring_verts.append(row)
    for j in range(nv - 1):
        for i in range(nu):
            ni = (i + 1) % nu
            bm.faces.new((ring_verts[j][i], ring_verts[j][ni], ring_verts[j + 1][ni], ring_verts[j + 1][i]))
    bm.to_mesh(m); bm.free()
    for p in m.polygons:
        p.use_smooth = True
    shell = bpy.data.objects.new("LeafShell", m)
    m.materials.append(mat_leaf)
    mod = shell.modifiers.new("Solid", "SOLIDIFY")
    mod.thickness = 0.016
    root_col.objects.link(shell)
    shell.parent = piv

    # Inner stacked grana disc piles clearly visible through cutaway
    for gx, gy in ((-0.15, 0.03), (0.00, -0.04), (0.14, 0.04), (-0.06, 0.09), (0.08, -0.10)):
        for stack_i in range(4):
            cz = -0.07 + stack_i * 0.042
            disc = make_sphere(root_col, f"Grana_{gx}_{stack_i}", (gx, gy, cz), 0.046, mat_chl, subs=2)
            disc.scale = (1.0, 1.0, 0.34)
            disc.parent = piv

    for k in range(18):
        ang = 2 * math.pi * k / 18.0
        rad = 0.14 + 0.17 * ((k % 3) / 2.0)
        z = -0.10 + 0.24 * ((k % 5) / 4.0)
        fd = make_sphere(root_col, f"FdOrb_{k}", (rad * math.cos(ang), rad * 0.72 * math.sin(ang), z), 0.015, mat_fd, subs=2)
        fd.parent = piv

    ring = make_ring(root_col, "LeafOrbRing", 0.44, 0.008, mat_fd, rot=(math.radians(52), math.radians(15), 0))
    ring.parent = piv
    piv.rotation_euler = (math.radians(44), 0, 0)
    return piv


def build_sand_core(root_col):
    """3D cutaway substrate micro-granule: dark-umber porous shell -> glowing cobalt anoxic core + rising N2 bubbles."""
    piv = bpy.data.objects.new("SandCore_Pivot", None)
    root_col.objects.link(piv)

    mat_oxic = make_mat("Mat_SandOxic", (0.38, 0.28, 0.16), rough=0.88, emit_col=(0.24, 0.16, 0.05), emit_str=0.12)
    mat_anox = make_mat("Mat_SandAnox", (0.04, 0.38, 0.72), rough=0.35, emit_col=(0.06, 0.68, 0.98), emit_str=1.25, alpha=0.85)
    mat_n2b = make_mat("Mat_SandN2", (0.78, 0.95, 1.0), rough=0.08, emit_col=(0.75, 0.96, 1.0), emit_str=1.60)

    # Outer rocky crescent facing front-right cutaway directly toward camera
    m = bpy.data.meshes.new("SandOuterShell_M")
    bm = bmesh.new()
    nu, nv = 36, 18
    rng = random.Random(77)
    ring_verts = []
    for j in range(nv):
        phi = math.pi * j / (nv - 1)
        row = []
        for i in range(nu):
            theta = math.radians(-20) + math.radians(230) * i / (nu - 1)
            r = 0.35 + 0.025 * math.sin(phi * 6 + theta * 5) + rng.uniform(-0.009, 0.009)
            x = r * math.sin(phi) * math.cos(theta)
            y = r * math.sin(phi) * math.sin(theta)
            z = r * math.cos(phi)
            row.append(bm.verts.new((x, y, z)))
        ring_verts.append(row)
    for j in range(nv - 1):
        for i in range(nu - 1):
            bm.faces.new((ring_verts[j][i], ring_verts[j][i + 1], ring_verts[j + 1][i + 1], ring_verts[j + 1][i]))
    bm.to_mesh(m); bm.free()
    for p in m.polygons:
        p.use_smooth = True
    sh = bpy.data.objects.new("SandOuterShell", m)
    m.materials.append(mat_oxic)
    mod = sh.modifiers.new("Solid", "SOLIDIFY")
    mod.thickness = 0.045
    root_col.objects.link(sh)
    sh.parent = piv

    core = make_sphere(root_col, "SandAnoxCore", (0, 0, 0), 0.21, mat_anox, subs=3)
    core.parent = piv

    bpts = [
        (0.05, -0.22, -0.06, 0.022), (-0.06, -0.24, 0.03, 0.028), (0.09, -0.20, 0.12, 0.030),
        (-0.02, -0.25, 0.21, 0.034), (0.07, -0.18, 0.29, 0.028), (-0.05, -0.15, 0.36, 0.024),
        (0.03, -0.12, 0.42, 0.018), (-0.12, -0.19, -0.08, 0.020), (0.14, -0.16, 0.02, 0.020),
    ]
    for idx, (bx, by, bz, br) in enumerate(bpts):
        sp = make_sphere(root_col, f"SandN2Bubble_{idx}", (bx, by, bz), br, mat_n2b, subs=2)
        sp.parent = piv

    ring = make_ring(root_col, "SandOrbRing", 0.43, 0.008, mat_n2b, rot=(math.radians(70), math.radians(-14), 0))
    ring.parent = piv
    piv.rotation_euler = (math.radians(16), 0, math.radians(12))
    return piv


def build_mol(root_col, kind):
    piv = bpy.data.objects.new(f"Mol_{kind}_Pivot", None)
    root_col.objects.link(piv)

    mat_o = make_mat(f"MatO_{kind}", (0.85, 0.12, 0.18), rough=0.18, emit_col=(0.95, 0.16, 0.22), emit_str=1.30)
    mat_bond = make_mat(f"MatBond_{kind}", (0.80, 0.88, 0.98), rough=0.25, metal=0.6)

    if kind == "no":
        mat_n = make_mat("MatN_NO", (0.76, 0.45, 0.98), rough=0.18, emit_col=(0.76, 0.45, 0.98), emit_str=1.40)
        make_sphere(root_col, "NO_N", (-0.17, 0, 0), 0.13, mat_n).parent = piv
        make_sphere(root_col, "NO_O", (0.17, 0, 0), 0.125, mat_o).parent = piv
        make_rod(root_col, "NO_B1", (-0.15, 0, 0.035), (0.15, 0, 0.035), 0.020, mat_bond).parent = piv
        make_rod(root_col, "NO_B2", (-0.15, 0, -0.035), (0.15, 0, -0.035), 0.020, mat_bond).parent = piv
        make_ring(root_col, "NO_Ring", 0.36, 0.008, mat_n, rot=(math.radians(72), math.radians(18), 0)).parent = piv
    elif kind == "n2o":
        mat_n = make_mat("MatN_N2O", (0.96, 0.72, 0.14), rough=0.18, emit_col=(0.98, 0.72, 0.12), emit_str=1.35)
        make_sphere(root_col, "N2O_N1", (-0.27, 0, 0), 0.115, mat_n).parent = piv
        make_sphere(root_col, "N2O_N2", (0.00, 0, 0), 0.120, mat_n).parent = piv
        make_sphere(root_col, "N2O_O",  (0.28, 0, 0), 0.120, mat_o).parent = piv
        make_rod(root_col, "N2O_B1", (-0.24, 0, 0.03), (-0.02, 0, 0.03), 0.018, mat_bond).parent = piv
        make_rod(root_col, "N2O_B2", (-0.24, 0, -0.03), (-0.02, 0, -0.03), 0.018, mat_bond).parent = piv
        make_rod(root_col, "N2O_B3", (0.02, 0, 0), (0.25, 0, 0), 0.022, mat_bond).parent = piv
        make_ring(root_col, "N2O_Ring", 0.42, 0.008, mat_n, rot=(math.radians(74), math.radians(-16), 0)).parent = piv
    elif kind == "n2":
        mat_n2 = make_mat("MatN_N2", (0.78, 0.94, 1.0), rough=0.10, emit_col=(0.45, 0.88, 1.0), emit_str=1.55)
        make_sphere(root_col, "N2_L", (-0.16, 0, 0), 0.135, mat_n2).parent = piv
        make_sphere(root_col, "N2_R", (0.16, 0, 0), 0.135, mat_n2).parent = piv
        for off in ((0, 0.044), (0.038, -0.022), (-0.038, -0.022)):
            make_rod(root_col, f"N2_T_{off[0]}", (-0.14, off[0], off[1]), (0.14, off[0], off[1]), 0.016, mat_bond).parent = piv
        make_ring(root_col, "N2_Ring", 0.38, 0.009, mat_n2, rot=(math.radians(70), math.radians(14), 0)).parent = piv

    piv.rotation_euler = (math.radians(16), 0, 0)
    return piv


def render_seq(scene, col, piv, prefix, count, res):
    col.hide_render = False
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    base_rx = piv.rotation_euler.x
    base_rz = piv.rotation_euler.z
    for i in range(count):
        ang = 2 * math.pi * i / count
        piv.rotation_euler = (base_rx, math.sin(ang) * 0.10, base_rz + ang)
        out = os.path.join(RENDER_DIR, f"{prefix}_{i:02d}.png")
        if os.path.exists(out) and os.environ.get("OVERWRITE", "1") != "1":
            continue
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
    col.hide_render = True


def main():
    os.makedirs(RENDER_DIR, exist_ok=True)
    scene = reset_scene()
    add_studio_lights()
    setup_cam()

    cols = {
        "bio_leaf":  (make_collection("Col_BioLeaf"),  24, 512),
        "sand_core": (make_collection("Col_SandCore"), 24, 512),
        "mol_no":    (make_collection("Col_MolNO"),    16, 420),
        "mol_n2o":   (make_collection("Col_MolN2O"),   16, 420),
        "mol_n2":    (make_collection("Col_MolN2"),    16, 420),
    }
    pivs = {
        "bio_leaf":  build_bio_leaf(cols["bio_leaf"][0]),
        "sand_core": build_sand_core(cols["sand_core"][0]),
        "mol_no":    build_mol(cols["mol_no"][0], "no"),
        "mol_n2o":   build_mol(cols["mol_n2o"][0], "n2o"),
        "mol_n2":    build_mol(cols["mol_n2"][0], "n2"),
    }
    bpy.ops.wm.save_as_mainfile(filepath=MICRO_BLEND)
    print("SAVED EP02 MICRO BLEND:", MICRO_BLEND)

    action = os.environ.get("ACTION", "render_all")
    if action == "test":
        for key in ("bio_leaf", "sand_core", "mol_n2"):
            col, _, res = cols[key]
            col.hide_render = False
            scene.render.resolution_x = res
            scene.render.resolution_y = res
            scene.render.filepath = os.path.join(RENDER_DIR, f"test_{key}.png")
            bpy.ops.render.render(write_still=True)
            col.hide_render = True
        return

    for key, (col, cnt, res) in cols.items():
        render_seq(scene, col, pivs[key], key, cnt, res)
        print(f"EP02 MICRO DONE: {key} ({cnt} frames)")


if __name__ == "__main__":
    main()
