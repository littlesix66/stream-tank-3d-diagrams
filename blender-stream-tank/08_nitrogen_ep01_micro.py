"""
EP.01 Micro 3D Scientific Models & Transparent-Alpha Blender Renderer.
Builds a dedicated clean micro-studio blend (nitrogen_ep01_micro.blend) with:
  1) 3D Cutaway Porous Ceramic Bio-Ring + Biofilm + AOB (Nitrosomonas) & NOB (Nitrobacter) colonies (24f loop)
  2) 3D Ball-and-Stick Molecular Clusters: NH4+, O2, NH2OH, NO2-, NO3- (true bond angles & glowing valence cores)
  3) 3D Beveled Glass/Metal Holographic Card Frames (for 18 outro credits)
Renders true-Alpha RGBA PNGs via Cycles CUDA with Film Transparent = True.
"""

import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
MICRO_BLEND = os.path.join(OUT_DIR, "nitrogen_ep01_micro.blend")
RENDER_DIR = os.path.join(OUT_DIR, "renders_nitrogen_ep01", "micro")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col):
    col.objects.link(obj)
    return obj


def set_smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True


def make_pbr_mat(name, base_col, rough=0.28, metallic=0.0, emit_col=None, emit_str=0.0,
                 transmission=0.0, ior=1.45, subsurface=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if transmission > 0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = ior
    if subsurface > 0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        bsdf.inputs["Subsurface Scale"].default_value = 0.04
    if emit_col and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return mat


def make_porous_ceramic_mat():
    mat = bpy.data.materials.new("Mat_Micro_PorousCeramic")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.inputs["Scale"].default_value = 28.0
    vor1.feature = "F1"
    nt.links.new(tc.outputs["Object"], vor1.inputs["Vector"])

    vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor2.inputs["Scale"].default_value = 85.0
    nt.links.new(tc.outputs["Object"], vor2.inputs["Vector"])

    mix_h = nt.nodes.new("ShaderNodeMath")
    mix_h.operation = "MULTIPLY_ADD"
    mix_h.inputs[1].default_value = 0.72
    nt.links.new(vor1.outputs["Distance"], mix_h.inputs[0])
    nt.links.new(vor2.outputs["Distance"], mix_h.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.34, 0.30, 0.26, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.86, 0.82, 0.74, 1.0)
    nt.links.new(vor1.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.90
    bump.inputs["Distance"].default_value = 0.035
    nt.links.new(mix_h.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    return mat


def setup_micro_studio(col):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("MicroStudio_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.01, 0.015, 0.025, 1.0)
    bg.inputs["Strength"].default_value = 0.25

    # Key, Cool Rim, Warm Accent lights for crisp studio sculpting
    def add_area(name, loc, target, energy, color, sx, sy):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        d = Vector(target) - Vector(loc)
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        lo.visible_camera = False
        link_obj(lo, col)
        return lo

    add_area("Key_TopLeft", (-2.2, -2.0, 2.4), (0, 0, 0), 75.0, (0.95, 0.98, 1.0), 1.8, 1.4)
    add_area("Rim_BackRight", (2.4, 2.1, 1.6), (0, 0, 0), 95.0, (0.20, 0.75, 1.0), 1.6, 1.6)
    add_area("Fill_BottomWarm", (0.8, -1.8, -1.5), (0, 0, 0), 22.0, (1.0, 0.65, 0.25), 2.0, 1.2)

    cdata = bpy.data.cameras.new("MicroCam_Data")
    cdata.lens = 52.0
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.01
    cdata.clip_end = 30.0
    cam = bpy.data.objects.new("MicroCam", cdata)
    cam.location = (0.0, -3.1, 0.55)
    d = Vector((0, 0, 0)) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    link_obj(cam, col)
    scene.camera = cam
    return cam


def add_uv_sphere(bm, center, radius, segs=20, rings=12):
    ret = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.translate(bm, vec=center, verts=ret["verts"])
    return ret["verts"]


def add_cylinder_between(bm, p1, p2, r, segs=14):
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = diff.length
    if length < 1e-6:
        return
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=length)
    mid = (v1 + v2) * 0.5
    quat = diff.normalized().to_track_quat("Z", "Y")
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat, verts=ret["verts"])


def add_torus_ring(name, radius, minor_r, mat, col, parent, tilt=(0.45, 0.25, 0.0)):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    segs_u, segs_v = 48, 12
    grid = []
    for iu in range(segs_u):
        u = 2.0 * math.pi * iu / segs_u
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for iv in range(segs_v):
            v = 2.0 * math.pi * iv / segs_v
            rr = radius + minor_r * math.cos(v)
            ring.append(bm.verts.new((rr * cu, rr * su, minor_r * math.sin(v))))
        grid.append(ring)
    for iu in range(segs_u):
        iu2 = (iu + 1) % segs_u
        for iv in range(segs_v):
            iv2 = (iv + 1) % segs_v
            bm.faces.new((grid[iu][iv], grid[iu2][iv], grid[iu2][iv2], grid[iu][iv2]))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.rotation_euler = tilt
    obj.parent = parent
    set_smooth(obj)
    link_obj(obj, col)
    return obj


def build_ceramic_biofilm_ring(col):
    """Build a 3D cutaway porous ceramic ring with glowing biofilm & AOB/NOB colonies."""
    root = bpy.data.objects.new("Group_CeramicBioRing", None)
    link_obj(root, col)

    mat_cer = make_porous_ceramic_mat()
    mat_film = make_pbr_mat("Mat_Biofilm_Membrane", (0.04, 0.58, 0.45), rough=0.09,
                            emit_col=(0.04, 0.60, 0.45), emit_str=0.22,
                            transmission=0.72, ior=1.36, subsurface=0.35)
    mat_aob = make_pbr_mat("Mat_AOB_Gold", (1.0, 0.62, 0.04), rough=0.22,
                           emit_col=(1.0, 0.58, 0.02), emit_str=1.55)
    mat_nob = make_pbr_mat("Mat_NOB_RoseCyan", (0.96, 0.12, 0.34), rough=0.22,
                           emit_col=(0.96, 0.12, 0.34), emit_str=1.50)
    mat_o2 = make_pbr_mat("Mat_Micro_O2", (0.45, 0.85, 1.0), rough=0.14,
                          emit_col=(0.25, 0.75, 1.0), emit_str=1.20)

    # Cutaway cylinder sector (255 degrees around Z so internal wall & pores are clearly open!)
    mesh = bpy.data.meshes.new("CeramicCutaway_Mesh")
    bm = bmesh.new()
    segs_a = 44
    segs_z = 16
    r_in, r_out, hh = 0.24, 0.56, 0.48
    ang_start = math.radians(22)
    ang_end = math.radians(277)
    rng = random.Random(101)

    def make_ring_pts(z_val, r_val):
        pts = []
        for ia in range(segs_a + 1):
            a = ang_start + (ang_end - ang_start) * (ia / segs_a)
            # Subtle organic sintered wobble
            jit = 0.010 * math.sin(a * 11.0 + z_val * 9.0) + 0.006 * math.cos(a * 19.0 - z_val * 13.0)
            rr = r_val + jit
            pts.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z_val)))
        return pts

    outer_grid = [make_ring_pts(-hh + 2 * hh * iz / segs_z, r_out) for iz in range(segs_z + 1)]
    inner_grid = [make_ring_pts(-hh + 2 * hh * iz / segs_z, r_in) for iz in range(segs_z + 1)]

    for iz in range(segs_z):
        for ia in range(segs_a):
            bm.faces.new((outer_grid[iz][ia], outer_grid[iz][ia + 1], outer_grid[iz + 1][ia + 1], outer_grid[iz + 1][ia]))
            bm.faces.new((inner_grid[iz][ia + 1], inner_grid[iz][ia], inner_grid[iz + 1][ia], inner_grid[iz + 1][ia + 1]))

    # Top and bottom annular caps
    for ia in range(segs_a):
        bm.faces.new((outer_grid[segs_z][ia], outer_grid[segs_z][ia + 1], inner_grid[segs_z][ia + 1], inner_grid[segs_z][ia]))
        bm.faces.new((inner_grid[0][ia], inner_grid[0][ia + 1], outer_grid[0][ia + 1], outer_grid[0][ia]))

    # Two cutaway cross-section faces
    for iz in range(segs_z):
        bm.faces.new((inner_grid[iz][0], outer_grid[iz][0], outer_grid[iz + 1][0], inner_grid[iz + 1][0]))
        bm.faces.new((outer_grid[iz][segs_a], inner_grid[iz][segs_a], inner_grid[iz + 1][segs_a], outer_grid[iz + 1][segs_a]))

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    cer_obj = bpy.data.objects.new("CeramicCutaway", mesh)
    cer_obj.data.materials.append(mat_cer)
    cer_obj.parent = root
    set_smooth(cer_obj)
    link_obj(cer_obj, col)

    # Translucent biofilm sleeve hugging outer & inner surface (strictly proud of ceramic wall)
    bm_f = bmesh.new()
    segs_fa, segs_fz = 32, 8
    for r_base, sign in ((r_out + 0.024, 1.0), (r_in - 0.024, -1.0)):
        fg = []
        for iz in range(segs_fz + 1):
            zv = -hh * 0.90 + 1.80 * hh * (iz / segs_fz)
            row = []
            for ia in range(segs_fa + 1):
                a = ang_start + 0.04 + (ang_end - ang_start - 0.08) * (ia / segs_fa)
                wob = sign * (0.008 + 0.006 * math.sin(a * 8 + zv * 7))
                row.append(bm_f.verts.new(((r_base + wob) * math.cos(a), (r_base + wob) * math.sin(a), zv)))
            fg.append(row)
        for iz in range(segs_fz):
            for ia in range(segs_fa):
                bm_f.faces.new((fg[iz][ia], fg[iz][ia + 1], fg[iz + 1][ia + 1], fg[iz + 1][ia]))
    mesh_f = bpy.data.meshes.new("BiofilmLayer_Mesh")
    bm_f.normal_update()
    bm_f.to_mesh(mesh_f)
    bm_f.free()
    film_obj = bpy.data.objects.new("BiofilmLayer", mesh_f)
    film_obj.data.materials.append(mat_film)
    film_obj.parent = root
    set_smooth(film_obj)
    link_obj(film_obj, col)

    # AOB (gold cocci) & NOB (rose rods) bacterial colonies across outer & cutaway walls
    bm_aob = bmesh.new()
    bm_nob = bmesh.new()
    bm_gas = bmesh.new()
    for i in range(65):
        a = rng.uniform(ang_start + 0.05, ang_end - 0.05)
        zz = rng.uniform(-hh * 0.85, hh * 0.85)
        on_inner = (i % 3 == 0)
        rr = (r_in - 0.012) if on_inner else (r_out + 0.022)
        pos = Vector((rr * math.cos(a), rr * math.sin(a), zz))
        if i % 2 == 0:
            # AOB cluster (2-3 cocci)
            add_uv_sphere(bm_aob, pos, rng.uniform(0.022, 0.036), 12, 8)
            add_uv_sphere(bm_aob, pos + Vector((0.024, 0.014, 0.015)), 0.020, 10, 6)
        else:
            # NOB rod
            ang_rod = Vector((math.cos(a + 1.2), math.sin(a + 1.2), rng.uniform(-0.5, 0.5))).normalized() * 0.038
            add_cylinder_between(bm_nob, pos - ang_rod, pos + ang_rod, 0.018, 10)
            add_uv_sphere(bm_nob, pos - ang_rod, 0.018, 10, 6)
            add_uv_sphere(bm_nob, pos + ang_rod, 0.018, 10, 6)

    for i in range(20):
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(0.65, 0.92)
        zz = rng.uniform(-0.45, 0.55)
        add_uv_sphere(bm_gas, (rr * math.cos(a), rr * math.sin(a), zz), rng.uniform(0.016, 0.026), 10, 8)

    for name, bmm, mat in (("AOB_Colonies", bm_aob, mat_aob),
                           ("NOB_Colonies", bm_nob, mat_nob),
                           ("Micro_GasSpheres", bm_gas, mat_o2)):
        m = bpy.data.meshes.new(name + "_Mesh")
        bmm.normal_update()
        bmm.to_mesh(m)
        bmm.free()
        o = bpy.data.objects.new(name, m)
        o.data.materials.append(mat)
        o.parent = root
        set_smooth(o)
        link_obj(o, col)

    root.rotation_euler = (math.radians(24), math.radians(-12), 0.0)
    return root


def build_molecule(col, name, atoms, bonds, ring_color=None):
    """
    Build a 3D ball-and-stick molecule centered at (0,0,0) under an Empty root.
    atoms: list of ((x,y,z), radius, mat)
    bonds: list of (idx_a, idx_b, bond_radius, offset_vec_or_None)
    """
    root = bpy.data.objects.new(name, None)
    link_obj(root, col)

    mat_strut = make_pbr_mat(name + "_Strut", (0.72, 0.78, 0.86), rough=0.18, metallic=0.88)

    # Group atoms by material so each draws cleanly
    for idx, (pos, rad, mat) in enumerate(atoms):
        bm = bmesh.new()
        add_uv_sphere(bm, (0, 0, 0), rad, 26, 16)
        m = bpy.data.meshes.new(f"{name}_Atom{idx}_Mesh")
        bm.normal_update()
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(f"{name}_Atom{idx}", m)
        o.location = pos
        o.data.materials.append(mat)
        o.parent = root
        set_smooth(o)
        link_obj(o, col)

    bm_b = bmesh.new()
    for ia, ib, br, off in bonds:
        pa = Vector(atoms[ia][0])
        pb = Vector(atoms[ib][0])
        if off is not None:
            ov = Vector(off)
            add_cylinder_between(bm_b, pa + ov, pb + ov, br, 14)
            add_cylinder_between(bm_b, pa - ov, pb - ov, br, 14)
        else:
            add_cylinder_between(bm_b, pa, pb, br, 14)
    mb = bpy.data.meshes.new(f"{name}_Bonds_Mesh")
    bm_b.normal_update()
    bm_b.to_mesh(mb)
    bm_b.free()
    bo = bpy.data.objects.new(f"{name}_Bonds", mb)
    bo.data.materials.append(mat_strut)
    bo.parent = root
    set_smooth(bo)
    link_obj(bo, col)

    if ring_color is not None:
        mat_ring = make_pbr_mat(name + "_RingMat", ring_color, rough=0.15,
                                emit_col=ring_color, emit_str=1.65)
        add_torus_ring(name + "_OrbitalRing", 0.92, 0.018, mat_ring, col, root,
                       tilt=(math.radians(68), math.radians(18), 0.0))

    return root


def build_all_molecules(col):
    m_o = make_pbr_mat("Mat_Atom_O", (0.86, 0.06, 0.14), rough=0.16, emit_col=(0.88, 0.06, 0.14), emit_str=0.45)
    m_h = make_pbr_mat("Mat_Atom_H", (0.78, 0.90, 1.00), rough=0.14, emit_col=(0.45, 0.78, 1.0), emit_str=0.30)
    m_n_nh4 = make_pbr_mat("Mat_Atom_N_NH4", (0.98, 0.28, 0.02), rough=0.18, emit_col=(0.98, 0.26, 0.02), emit_str=1.35)
    m_n_nh2oh = make_pbr_mat("Mat_Atom_N_NH2OH", (0.98, 0.65, 0.02), rough=0.18, emit_col=(0.98, 0.62, 0.02), emit_str=1.45)
    m_n_no2 = make_pbr_mat("Mat_Atom_N_NO2", (0.92, 0.08, 0.30), rough=0.18, emit_col=(0.92, 0.08, 0.30), emit_str=1.45)
    m_n_no3 = make_pbr_mat("Mat_Atom_N_NO3", (0.02, 0.68, 0.92), rough=0.18, emit_col=(0.02, 0.68, 0.94), emit_str=1.55)

    models = {}

    # 1) NH4+ Tetrahedral (exact 109.47 deg)
    d = 0.56 / math.sqrt(3)
    models["mol_nh4"] = build_molecule(col, "Mol_NH4", [
        ((0, 0, 0), 0.30, m_n_nh4),
        ((d, d, d), 0.17, m_h),
        ((d, -d, -d), 0.17, m_h),
        ((-d, d, -d), 0.17, m_h),
        ((-d, -d, d), 0.17, m_h),
    ], [(0, 1, 0.045, None), (0, 2, 0.045, None), (0, 3, 0.045, None), (0, 4, 0.045, None)],
       ring_color=(1.0, 0.48, 0.12))

    # 2) O2 Double bond
    models["mol_o2"] = build_molecule(col, "Mol_O2", [
        ((-0.34, 0, 0), 0.27, m_o),
        ((0.34, 0, 0), 0.27, m_o),
    ], [(0, 1, 0.036, (0, 0, 0.065))], ring_color=(0.75, 0.92, 1.0))

    # 3) NH2OH Hydroxylamine
    models["mol_nh2oh"] = build_molecule(col, "Mol_NH2OH", [
        ((-0.26, 0, 0.04), 0.27, m_n_nh2oh),
        ((-0.55, 0.34, -0.18), 0.16, m_h),
        ((-0.55, -0.34, -0.18), 0.16, m_h),
        ((0.32, 0.0, 0.12), 0.24, m_o),
        ((0.62, 0.14, -0.22), 0.16, m_h),
    ], [(0, 1, 0.040, None), (0, 2, 0.040, None), (0, 3, 0.048, None), (3, 4, 0.040, None)],
       ring_color=(1.0, 0.80, 0.12))

    # 4) NO2- Bent 115 deg
    ang = math.radians(57.5)
    models["mol_no2"] = build_molecule(col, "Mol_NO2", [
        ((0, 0, 0.12), 0.28, m_n_no2),
        ((-0.56 * math.sin(ang), 0, 0.12 - 0.56 * math.cos(ang)), 0.24, m_o),
        ((0.56 * math.sin(ang), 0, 0.12 - 0.56 * math.cos(ang)), 0.24, m_o),
    ], [(0, 1, 0.038, (0, 0.05, 0)), (0, 2, 0.038, (0, 0.05, 0))],
       ring_color=(0.98, 0.25, 0.45))

    # 5) NO3- Trigonal Planar 120 deg
    no3_atoms = [((0, 0, 0), 0.28, m_n_no3)]
    no3_bonds = []
    for k in range(3):
        a = k * (2.0 * math.pi / 3.0)
        no3_atoms.append(((0.60 * math.cos(a), 0.60 * math.sin(a), 0), 0.23, m_o))
        no3_bonds.append((0, k + 1, 0.038, (0, 0, 0.045)))
    models["mol_no3"] = build_molecule(col, "Mol_NO3", no3_atoms, no3_bonds,
                                       ring_color=(0.06, 0.82, 0.98))

    return models


def build_holo_card(col):
    """Build a 3D beveled dark smoked-glass + rim-lit frame for 18 outro credits."""
    root = bpy.data.objects.new("HoloCard_Root", None)
    link_obj(root, col)

    mat_glass = make_pbr_mat("Mat_HoloGlass", (0.04, 0.06, 0.10), rough=0.14, metallic=0.15, transmission=0.25)
    mat_rim = make_pbr_mat("Mat_HoloRim", (0.20, 0.82, 0.98), rough=0.18, metallic=0.85,
                           emit_col=(0.20, 0.82, 0.98), emit_str=3.2)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(1.22, 0.06, 1.65), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.04, segments=3, affect="EDGES", clamp_overlap=True)
    m = bpy.data.meshes.new("HoloCard_Body_Mesh")
    bm.normal_update()
    bm.to_mesh(m)
    bm.free()
    body = bpy.data.objects.new("HoloCard_Body", m)
    body.data.materials.append(mat_glass)
    body.parent = root
    set_smooth(body)
    link_obj(body, col)

    # Outer glowing frame rails
    bm_r = bmesh.new()
    # Left/Right/Top/Bottom rails
    for cx, cz, sx, sz in (
        (-0.625, 0, 0.025, 1.66),
        (0.625, 0, 0.025, 1.66),
        (0, 0.84, 1.27, 0.025),
        (0, -0.84, 1.27, 0.025),
    ):
        ret = bmesh.ops.create_cube(bm_r, size=1.0)
        bmesh.ops.scale(bm_r, vec=(sx, 0.08, sz), verts=ret["verts"])
        bmesh.ops.translate(bm_r, vec=(cx, 0, cz), verts=ret["verts"])
    mr = bpy.data.meshes.new("HoloCard_Rim_Mesh")
    bm_r.normal_update()
    bm_r.to_mesh(mr)
    bm_r.free()
    rim = bpy.data.objects.new("HoloCard_Rim", mr)
    rim.data.materials.append(mat_rim)
    rim.parent = root
    link_obj(rim, col)
    return root, mat_rim


def configure_micro_cycles(quality="preview"):
    scene = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type == "CUDA")

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.render.use_persistent_data = True
    scene.render.film_transparent = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.transmission_bounces = 4
    scene.cycles.samples = 40 if quality == "final" else 24
    scene.cycles.adaptive_threshold = 0.025 if quality == "final" else 0.04

    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.50


def hide_all(objs):
    for o in objs:
        o.hide_render = True
        for ch in o.children:
            ch.hide_render = True


def show_obj(o):
    o.hide_render = False
    for ch in o.children:
        ch.hide_render = False


def main():
    action = os.environ.get("ACTION", "render_all")
    quality = os.environ.get("QUALITY", "preview")

    clear_scene()
    col = ensure_collection("MicroStudio")
    cam = setup_micro_studio(col)
    ceramic = build_ceramic_biofilm_ring(col)
    mols = build_all_molecules(col)
    holo, mat_rim = build_holo_card(col)

    all_groups = [ceramic, holo] + list(mols.values())
    configure_micro_cycles(quality)
    bpy.ops.wm.save_as_mainfile(filepath=MICRO_BLEND)
    print("SAVED MICRO BLEND:", MICRO_BLEND)

    os.makedirs(RENDER_DIR, exist_ok=True)
    scene = bpy.context.scene

    if action == "build_test":
        # Render 1 frame of ceramic cutaway + 1 frame of mol_nh4 + 1 frame of holo card
        hide_all(all_groups)
        show_obj(ceramic)
        ceramic.rotation_euler = (math.radians(24), math.radians(-12), math.radians(25))
        scene.render.filepath = os.path.join(RENDER_DIR, "test_ceramic.png")
        bpy.ops.render.render(write_still=True)

        hide_all(all_groups)
        show_obj(mols["mol_nh4"])
        mols["mol_nh4"].rotation_euler = (math.radians(15), math.radians(25), math.radians(35))
        scene.render.filepath = os.path.join(RENDER_DIR, "test_mol_nh4.png")
        bpy.ops.render.render(write_still=True)
        print("MICRO TEST RENDERED")
        return

    # Full render of all micro sequences
    # 1) Ceramic Biofilm Ring (24 frames seamless orbit)
    hide_all(all_groups)
    show_obj(ceramic)
    cam.location = (0.0, -2.55, 0.55)
    cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    for i in range(24):
        out = os.path.join(RENDER_DIR, f"ceramic_{i:02d}.png")
        if os.path.exists(out) and os.environ.get("OVERWRITE", "0") != "1":
            continue
        ang = 2.0 * math.pi * i / 24.0
        ceramic.rotation_euler = (math.radians(22) + 0.15 * math.sin(ang), math.radians(-10), ang)
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
    print("DONE ceramic_00..23")

    # 2) Molecules (each 12 or 16 frames seamless spin)
    cam.location = (0.0, -2.85, 0.35)
    cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    mol_counts = {
        "mol_nh4": 16,
        "mol_o2": 12,
        "mol_nh2oh": 16,
        "mol_no2": 16,
        "mol_no3": 16,
    }
    for mkey, nf in mol_counts.items():
        hide_all(all_groups)
        mobj = mols[mkey]
        show_obj(mobj)
        for i in range(nf):
            out = os.path.join(RENDER_DIR, f"{mkey}_{i:02d}.png")
            if os.path.exists(out) and os.environ.get("OVERWRITE", "0") != "1":
                continue
            ang = 2.0 * math.pi * i / float(nf)
            mobj.rotation_euler = (0.28 * math.sin(ang), 0.22 * math.cos(ang), ang)
            scene.render.filepath = out
            bpy.ops.render.render(write_still=True)
        print("DONE", mkey)

    # 3) Holo Card Frames (3 color variants for 18 outro)
    hide_all(all_groups)
    show_obj(holo)
    cam.location = (0.0, -2.90, 0.08)
    cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    holo.rotation_euler = (math.radians(4), math.radians(-5), 0.0)
    scene.render.resolution_x = 520
    scene.render.resolution_y = 680
    bsdf_rim = mat_rim.node_tree.nodes["Principled BSDF"]
    for cname, rgb in (("cyan", (0.06, 0.82, 0.96)),
                       ("ice", (0.45, 0.78, 1.00)),
                       ("gold", (1.00, 0.78, 0.16))):
        out = os.path.join(RENDER_DIR, f"holo_{cname}.png")
        bsdf_rim.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf_rim.inputs["Emission Color"].default_value = (*rgb, 1.0)
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
    print("DONE holo cards")


if __name__ == "__main__":
    main()
