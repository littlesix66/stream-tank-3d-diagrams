"""
Filtered Native Stream Tank (120 x 40 x 40 cm + Left 3-Tier Tote-Box Trickle Filter).
Keeps V3 stream_tank.blend untouched and saves a new complete system as stream_tank_filtered.blend.
Hydraulic loop:
- Right-rear corner inside tank: Submersible pump + intake grille draws water up over the right-back rim.
- Back-rim UPVC feed pipe runs right -> left behind the tank, through a red ball valve up into the
  top tier of the left-side 3-tier stacked tote-box trickle filter (周转箱滴滤).
- Trickle cascade: Top box (perforated PVC spray bar + white floss + black sponge + egg-crate)
  -> Middle box (bacteria houses + porous ceramic bio-rings)
  -> Bottom box (reservoir water + bio media) -> bulkhead return pipe over left tank rim
  -> submerged flared duckbill nozzle returning water into the left side of the tank with L->R current bubbles!
"""

import importlib.util
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_SCRIPT = os.path.join(OUT_DIR, "01_generate_tank.py")
FILTERED_BLEND_PATH = os.path.join(OUT_DIR, "stream_tank_filtered.blend")
FILTERED_RENDER_DIR = os.path.join(OUT_DIR, "renders_filtered")

# Load V3 base generator module cleanly without duplicating any code
_spec = importlib.util.spec_from_file_location("v3_base", BASE_SCRIPT)
v3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v3)


# ---------------------------------------------------------------------------
# Filter Materials
# ---------------------------------------------------------------------------
def make_simple_pbr(name, color, roughness=0.45, metallic=0.0, specular=0.45, transmission=0.0, ior=1.48):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Specular IOR Level"].default_value = specular
    if transmission > 0.0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = ior
    return mat


def make_tote_plastic_material():
    """Industrial semi-translucent frosted grey-blue PP tote box plastic."""
    mat = bpy.data.materials.new("Mat_ToteBox_PP")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.72, 0.78, 0.84, 1.0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.54, 0.60, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Transmission Weight"].default_value = 0.68  # Clearer frosted PP so internal media shows through!
    bsdf.inputs["IOR"].default_value = 1.49
    bsdf.inputs["Subsurface Weight"].default_value = 0.12
    bsdf.inputs["Subsurface Scale"].default_value = 0.005

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_porous_ceramic_material():
    """Porous white/cream ceramic bio-ring & bacteria house media."""
    mat = bpy.data.materials.new("Mat_CeramicMedia")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 260.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    bsdf.inputs["Base Color"].default_value = (0.76, 0.73, 0.66, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_filter_floss_material():
    """Fibrous white filter wool pad with slight damp translucency."""
    mat = bpy.data.materials.new("Mat_FilterFloss")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 120.0
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    bsdf.inputs["Base Color"].default_value = (0.86, 0.88, 0.90, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.94
    bsdf.inputs["Subsurface Weight"].default_value = 0.45
    bsdf.inputs["Subsurface Scale"].default_value = 0.01
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_sponge_material():
    """Coarse reticulated black biochemical filter sponge."""
    mat = bpy.data.materials.new("Mat_BioSponge")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 280.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.85
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    bsdf.inputs["Base Color"].default_value = (0.025, 0.027, 0.030, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# ---------------------------------------------------------------------------
# Filter Geometry Builders
# ---------------------------------------------------------------------------
def add_box(name, loc, size, mat, col, bevel_w=0.0):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.data.materials.append(mat)
    if bevel_w > 0.0:
        v3.set_smooth(obj)
    v3.link_obj(obj, col)
    return obj


def create_pipe_polyline(name, points, radius, mat, col, elbows=True):
    """Build a crisp UPVC pipe with smooth 90-degree bends along polyline points."""
    curve_data = bpy.data.curves.new(name + "_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 6
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("POLY")
    expanded = []
    if elbows and len(points) >= 3:
        expanded.append(Vector(points[0]))
        bend_r = radius * 2.0
        for i in range(1, len(points) - 1):
            p_prev = Vector(points[i - 1])
            p_curr = Vector(points[i])
            p_next = Vector(points[i + 1])
            d1 = (p_prev - p_curr)
            d2 = (p_next - p_curr)
            l1, l2 = d1.length, d2.length
            off = min(bend_r, l1 * 0.42, l2 * 0.42)
            expanded.append(p_curr + d1.normalized() * off)
            expanded.append(p_curr + d1.normalized() * (off * 0.32) + d2.normalized() * (off * 0.32))
            expanded.append(p_curr + d2.normalized() * off)
        expanded.append(Vector(points[-1]))
    else:
        expanded = [Vector(p) for p in points]

    spline.points.add(len(expanded) - 1)
    for idx, pt in enumerate(expanded):
        spline.points[idx].co = (pt.x, pt.y, pt.z, 1.0)

    obj = bpy.data.objects.new(name, curve_data)
    obj.data.materials.append(mat)
    v3.link_obj(obj, col)
    return obj


def build_tote_box(name, center_x, center_y, z_bottom, w, d, h, wall_t, mat_pp, col):
    """
    Build a detailed ribbed industrial PP tote box (hollow interior, flared top collar lip,
    corner reinforcement columns, and side ribs).
    """
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()

    def add_part(cx, cy, cz, sx, sy, sz):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=verts)
        bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=verts)

    # Bottom floor
    add_part(0, 0, wall_t * 0.5, w, d, wall_t)
    # 4 Side walls
    add_part(0, -d * 0.5 + wall_t * 0.5, h * 0.5, w, wall_t, h)
    add_part(0,  d * 0.5 - wall_t * 0.5, h * 0.5, w, wall_t, h)
    add_part(-w * 0.5 + wall_t * 0.5, 0, h * 0.5, wall_t, d - 2 * wall_t, h)
    add_part( w * 0.5 - wall_t * 0.5, 0, h * 0.5, wall_t, d - 2 * wall_t, h)

    # Top stacking collar lip
    lip_h = 0.014
    lip_out = 0.010
    add_part(0, -d * 0.5 - lip_out * 0.3, h - lip_h * 0.5, w + lip_out * 1.4, wall_t + lip_out, lip_h)
    add_part(0,  d * 0.5 + lip_out * 0.3, h - lip_h * 0.5, w + lip_out * 1.4, wall_t + lip_out, lip_h)
    add_part(-w * 0.5 - lip_out * 0.3, 0, h - lip_h * 0.5, wall_t + lip_out, d + lip_out * 1.4, lip_h)
    add_part( w * 0.5 + lip_out * 0.3, 0, h - lip_h * 0.5, wall_t + lip_out, d + lip_out * 1.4, lip_h)

    # Exterior vertical reinforcement ribs (classic turnover crate detail!)
    for rx in (-w * 0.32, 0.0, w * 0.32):
        add_part(rx, -d * 0.5 - 0.002, h * 0.48, 0.010, 0.005, h * 0.82)
        add_part(rx,  d * 0.5 + 0.002, h * 0.48, 0.010, 0.005, h * 0.82)
    for ry in (-d * 0.28, d * 0.28):
        add_part(-w * 0.5 - 0.002, ry, h * 0.48, 0.005, 0.010, h * 0.82)
        add_part( w * 0.5 + 0.002, ry, h * 0.48, 0.005, 0.010, h * 0.82)

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (center_x, center_y, z_bottom)
    obj.data.materials.append(mat_pp)
    v3.link_obj(obj, col)
    return obj


def build_filter_media_and_stand(col):
    """Build tabletop, gunmetal 2020 aluminum side stand, 3 stacked PP tote boxes, and internal media."""
    mat_table = v3.make_boulder_material("Mat_DarkSlateTable", (0.045, 0.048, 0.052), (0.080, 0.082, 0.088), 0.0)
    mat_alu = make_simple_pbr("Mat_BlackAluminum", (0.16, 0.18, 0.21), roughness=0.32, metallic=0.85, specular=0.60)
    mat_pp = make_tote_plastic_material()
    mat_ceramic = make_porous_ceramic_material()
    mat_floss = make_filter_floss_material()
    mat_sponge = make_sponge_material()
    mat_grid = make_simple_pbr("Mat_EggCrate", (0.08, 0.09, 0.10), roughness=0.5)
    mat_box_water = make_simple_pbr("Mat_BoxWater", (0.85, 0.96, 0.98), roughness=0.02, transmission=0.95, ior=1.333)

    # 1. Ground tabletop slab spanning under both tank & left filter tower
    add_box("Stand_Tabletop", (-0.23, 0.0, -0.015), (1.76, 0.52, 0.030), mat_table, col, bevel_w=0.003)

    # 2. Left-side 2020 black aluminum stand (x: -1.04..-0.63, y: -0.18..+0.18, z: 0.0..0.345)
    sx0, sx1 = -1.035, -0.635
    sy0, sy1 = -0.17, 0.17
    sh = 0.345
    prof = 0.022
    for px in (sx0, sx1):
        for py in (sy0, sy1):
            add_box(f"Stand_Leg_{px:.2f}_{py:.2f}", (px, py, sh * 0.5), (prof, prof, sh), mat_alu, col)
    for bz in (0.06, sh - prof * 0.5):
        add_box(f"Stand_BarF_{bz:.2f}", ((sx0 + sx1) * 0.5, sy0, bz), (sx1 - sx0 + prof, prof, prof), mat_alu, col)
        add_box(f"Stand_BarB_{bz:.2f}", ((sx0 + sx1) * 0.5, sy1, bz), (sx1 - sx0 + prof, prof, prof), mat_alu, col)
        add_box(f"Stand_BarL_{bz:.2f}", (sx0, 0.0, bz), (prof, sy1 - sy0 - prof, prof), mat_alu, col)
        add_box(f"Stand_BarR_{bz:.2f}", (sx1, 0.0, bz), (prof, sy1 - sy0 - prof, prof), mat_alu, col)

    # 3. Three stacked industrial PP tote boxes (41 x 34 x 15.5 cm)
    tx, ty = -0.835, 0.0
    tw, td, th = 0.41, 0.34, 0.155
    wall = 0.006
    z1 = sh
    z2 = z1 + th - 0.006
    z3 = z2 + th - 0.006

    build_tote_box("Tote_Tier1_Reservoir", tx, ty, z1, tw, td, th, wall, mat_pp, col)
    build_tote_box("Tote_Tier2_BioMedia", tx, ty, z2, tw, td, th, wall, mat_pp, col)
    build_tote_box("Tote_Tier3_TopDryWet", tx, ty, z3, tw, td, th - 0.015, wall, mat_pp, col)

    # Partial translucent lid on back half of Tier 3 so spray bar & floss remain visible!
    add_box("Tote_Tier3_HalfLid", (tx, ty + td * 0.23, z3 + th - 0.012), (tw + 0.016, td * 0.54, 0.006), mat_pp, col, bevel_w=0.002)

    # 4. Internal Filter Media Details
    # Tier 1: Reservoir water volume + bottom bio-ceramic layer
    add_box("Tier1_Water", (tx, ty, z1 + 0.048), (tw - 0.02, td - 0.02, 0.080), mat_box_water, col)

    # Tier 2: Ceramic bio-rings & square bacteria houses packed neatly
    ring_proto = bpy.data.meshes.new("CeramicRing_Proto")
    bm_r = bmesh.new()
    bmesh.ops.create_cone(bm_r, cap_ends=True, segments=12, radius1=0.011, radius2=0.011, depth=0.022)
    bm_r.to_mesh(ring_proto)
    bm_r.free()
    ring_proto.materials.append(mat_ceramic)

    bhouse_proto = bpy.data.meshes.new("BacteriaHouse_Proto")
    bm_b = bmesh.new()
    bmesh.ops.create_cube(bm_b, size=1.0)
    bmesh.ops.scale(bm_b, vec=(0.036, 0.140, 0.036), verts=bm_b.verts)
    bm_b.to_mesh(bhouse_proto)
    bm_b.free()
    bhouse_proto.materials.append(mat_ceramic)

    # Stack 2 rows of square bacteria houses in Tier 2
    for row_z in (z2 + 0.030, z2 + 0.070):
        for bx_i in range(7):
            bx = tx - 0.145 + bx_i * 0.048
            for by_off in (-0.078, 0.078):
                bobj = bpy.data.objects.new(f"BHouse_{row_z:.2f}_{bx_i}_{by_off:.2f}", bhouse_proto)
                bobj.location = (bx, ty + by_off, row_z)
                v3.link_obj(bobj, col)

    # Scatter loose ceramic rings on top of Tier 2 & inside Tier 1
    rng = random.Random(7731)
    for idx in range(90):
        rx = tx + rng.uniform(-0.17, 0.17)
        ry = ty + rng.uniform(-0.13, 0.13)
        rz = (z2 + 0.105) if idx < 65 else (z1 + 0.022)
        robj = bpy.data.objects.new(f"BioRing_{idx:03d}", ring_proto)
        robj.location = (rx, ry, rz)
        robj.rotation_euler = (rng.uniform(0, math.tau), rng.uniform(0, math.tau), rng.uniform(0, math.tau))
        v3.link_obj(robj, col)

    # Tier 3: Egg-crate diffuser -> Black Bio-Sponge -> White Filter Floss
    add_box("Tier3_EggCrate", (tx, ty, z3 + 0.015), (tw - 0.022, td - 0.022, 0.008), mat_grid, col)
    add_box("Tier3_BlackBioSponge", (tx, ty, z3 + 0.036), (tw - 0.024, td - 0.024, 0.030), mat_sponge, col)
    add_box("Tier3_WhiteFloss", (tx, ty, z3 + 0.068), (tw - 0.026, td - 0.026, 0.028), mat_floss, col, bevel_w=0.005)

    return tx, ty, z1, z2, z3, tw, td, th


def excavate_pump_sand_pit(px: float, py: float, floor_z: float = 0.036, r_inner: float = 0.062, r_outer: float = 0.138):
    """
    Dig out a smooth sand/gravel pocket around the right-rear pump so the entire pump
    sits visibly above the substrate surface without being buried, and clear colliding
    pebbles/rocks/grass blades around the pump cove.
    """
    def pit_z(x: float, y: float, orig_z: float) -> float:
        d = math.hypot(x - px, y - py)
        if d >= r_outer:
            return orig_z
        if d <= r_inner:
            return min(orig_z, floor_z)
        t = (d - r_inner) / (r_outer - r_inner)
        smooth = t * t * (3.0 - 2.0 * t)
        return floor_z + (orig_z - floor_z) * smooth

    # 1. Sculpt Substrate_Bed vertices into a clean crater around (px, py)
    bed = bpy.data.objects.get("Substrate_Bed")
    if bed and bed.type == "MESH":
        bm = bmesh.new()
        bm.from_mesh(bed.data)
        for v in bm.verts:
            if v.co.z > 0.014:  # Don't pull down bottom glass skirt verts
                v.co.z = pit_z(v.co.x, v.co.y, v.co.z)
        bm.normal_update()
        bm.to_mesh(bed.data)
        bm.free()

    # 2. Remove pebbles inside the pump footprint and lower rim pebbles to the crater slope
    col_bed = bpy.data.collections.get("02_Substrate_Pebbles")
    if col_bed:
        for obj in list(col_bed.objects):
            if obj.name == "Substrate_Bed" or obj.type != "MESH":
                continue
            ox, oy, oz = obj.location.x, obj.location.y, obj.location.z
            if abs(ox - px) < 0.050 and abs(oy - py) < 0.042:
                bpy.data.objects.remove(obj, do_unlink=True)
            elif math.hypot(ox - px, oy - py) < r_outer:
                obj.location.z = pit_z(ox, oy, oz)

    # 3. Nudge Rock_R2_BackRight slightly left-forward to open a clean cove for the pump
    r2 = bpy.data.objects.get("Rock_R2_BackRight")
    if r2:
        r2.location.x = 0.425
        r2.location.y = 0.052
        r2.location.z = 0.110

    # 4. Deflect Vallisneria blades slightly away from the pump housing so none clip inside
    grass = bpy.data.objects.get("Vallisneria_Curtain")
    if grass and grass.type == "MESH":
        bm_g = bmesh.new()
        bm_g.from_mesh(grass.data)
        for v in bm_g.verts:
            dx, dy = v.co.x - px, v.co.y - py
            dist = math.hypot(dx, dy)
            if dist < 0.068 and v.co.z < 0.24:
                push = (0.068 - dist) * 1.15
                ang = math.atan2(dy, dx) if dist > 1e-4 else math.pi
                # Bias pushing left/forward away from corner
                v.co.x -= push * 0.85
                v.co.y -= push * 0.45
                if v.co.x > px - 0.048 and v.co.y > py - 0.042:
                    v.co.x = px - 0.052
        bm_g.normal_update()
        bm_g.to_mesh(grass.data)
        bm_g.free()


def build_pump_and_plumbing(col, tx, ty, z1, z2, z3, tw, td, th):
    """
    Build complete R -> L -> Tote -> L-Back Tank gyre hydraulic loop:
    - Exposed right-rear submersible pump sitting in a dug-out sand cove
    - UPVC feed pipe up right corner -> along rear tank rim -> red ball valve -> Tier 3 spray bar
    - Tier 1 right bulkhead -> return pipe over left-back tank rim (y = +0.105) -> submerged duckbill
      driving a natural circular gyre flow L->R along the back Vallisneria curtain!
    """
    mat_upvc = make_simple_pbr("Mat_UPVC_Grey", (0.18, 0.21, 0.24), roughness=0.35, specular=0.45)
    mat_pump = make_simple_pbr("Mat_PumpBody", (0.032, 0.036, 0.042), roughness=0.42, specular=0.40)
    mat_valve = make_simple_pbr("Mat_RedValve", (0.58, 0.04, 0.04), roughness=0.32, specular=0.50)
    mat_duckbill = make_simple_pbr("Mat_Duckbill_Black", (0.020, 0.022, 0.025), roughness=0.38)
    mat_stream = make_simple_pbr("Mat_WaterStream", (0.85, 0.96, 1.0), roughness=0.04, transmission=0.92, ior=1.333)

    # 1. Exposed Submersible Pump resting cleanly in the dug-out sand pit (floor z = 0.036 m)
    px, py = 0.540, 0.140
    floor_z = 0.036
    excavate_pump_sand_pit(px, py, floor_z=floor_z)

    # 4 rubber suction-cup feet on dug-out sand floor + exposed motor body (z = 0.044..0.116)
    for fx in (-0.026, 0.026):
        for fy in (-0.020, 0.020):
            add_box(f"Pump_Foot_{fx:.3f}_{fy:.3f}", (px + fx, py + fy, floor_z + 0.004), (0.014, 0.014, 0.008), mat_duckbill, col, bevel_w=0.002)

    pz = floor_z + 0.044  # 0.080 center -> bottom at 0.044, top at 0.116 (fully exposed!)
    add_box("Pump_MainBody", (px, py, pz), (0.072, 0.056, 0.072), mat_pump, col, bevel_w=0.006)
    # Front & side intake grille slats clearly visible above the dug-out pit
    for gz in (-0.020, -0.007, 0.007, 0.020):
        add_box(f"Pump_Grille_{gz:.3f}", (px, py - 0.029, pz + gz), (0.054, 0.004, 0.006), mat_upvc, col)
    # Left-side intake cage slots facing the tank center
    for gz in (-0.018, 0.0, 0.018):
        add_box(f"Pump_SideGrille_{gz:.3f}", (px - 0.037, py, pz + gz), (0.004, 0.038, 0.006), mat_upvc, col)

    # 2. Feed Pipe: Pump top -> over right-back rim -> runs R to L along back -> rises into Tier 3 spray bar!
    spray_z = z3 + 0.112
    feed_pts = [
        (px, py, pz + 0.034),
        (px, py, 0.432),
        (px, 0.185, 0.432),
        (tx, 0.185, 0.432),
        (tx, 0.185, spray_z),
        (tx, 0.0, spray_z),
        (tx + 0.16, 0.0, spray_z),
    ]
    create_pipe_polyline("Pipe_Feed_RightToLeft", feed_pts, radius=0.010, mat=mat_upvc, col=col, elbows=True)
    create_pipe_polyline("Pipe_SprayBar_LeftArm", [(tx, 0.0, spray_z), (tx - 0.16, 0.0, spray_z)], radius=0.009, mat=mat_upvc, col=col, elbows=False)

    add_box("Valve_Body", (tx, 0.185, 0.56), (0.032, 0.032, 0.040), mat_upvc, col, bevel_w=0.003)
    add_box("Valve_RedHandle", (tx + 0.022, 0.185, 0.56), (0.048, 0.014, 0.010), mat_valve, col, bevel_w=0.002)

    for sx in range(-4, 5):
        jx = tx + sx * 0.034
        mesh_j = bpy.data.meshes.new(f"SprayJet_{sx}_Mesh")
        bm_j = bmesh.new()
        bmesh.ops.create_cone(bm_j, cap_ends=True, segments=8, radius1=0.0018, radius2=0.0012, depth=0.034)
        bm_j.to_mesh(mesh_j)
        bm_j.free()
        jobj = bpy.data.objects.new(f"SprayJet_{sx}", mesh_j)
        jobj.location = (jx, 0.0, spray_z - 0.022)
        jobj.data.materials.append(mat_stream)
        v3.link_obj(jobj, col)

    # 3. Return Pipe: Bottom Tote Box (Tier 1) right-back bulkhead (y = +0.105) -> over left-back rim -> duckbill!
    bulk_x = tx + tw * 0.5  # -0.630
    bulk_y = 0.105          # Shifted back to drive circular gyre circulation (环流)!
    bulk_z = z1 + 0.052     # 0.397
    ret_pts = [
        (bulk_x - 0.015, bulk_y, bulk_z),
        (bulk_x + 0.065, bulk_y, bulk_z),
        (bulk_x + 0.095, bulk_y, 0.425),
        (-0.540, bulk_y, 0.425),
        (-0.540, bulk_y, 0.335),
        (-0.505, bulk_y, 0.322),
    ]
    create_pipe_polyline("Pipe_Return_LeftToTank", ret_pts, radius=0.012, mat=mat_upvc, col=col, elbows=True)

    add_box("Bulkhead_Flange", (bulk_x + 0.004, bulk_y, bulk_z), (0.016, 0.046, 0.046), mat_duckbill, col, bevel_w=0.003)

    mesh_db = bpy.data.meshes.new("Duckbill_Nozzle_Mesh")
    bm_db = bmesh.new()
    bmesh.ops.create_cone(bm_db, cap_ends=True, segments=14, radius1=0.013, radius2=0.022, depth=0.038)
    for v in bm_db.verts:
        if v.co.z > 0:
            v.co.y *= 1.35
            v.co.x *= 0.55
    bm_db.normal_update()
    bm_db.to_mesh(mesh_db)
    bm_db.free()
    db_obj = bpy.data.objects.new("Duckbill_Nozzle", mesh_db)
    db_obj.location = (-0.492, bulk_y, 0.316)
    db_obj.rotation_euler = (0.0, math.radians(108.0), 0.0)
    db_obj.data.materials.append(mat_duckbill)
    v3.set_smooth(db_obj)
    v3.link_obj(db_obj, col)

    # 4. Directional micro-bubbles fanning out along the back-wall gyre stream
    bub_mat = v3.make_bubble_material()
    bproto = bpy.data.meshes.new("InflowBubble_Proto")
    bm_b = bmesh.new()
    bmesh.ops.create_uvsphere(bm_b, u_segments=8, v_segments=6, radius=1.0)
    bm_b.to_mesh(bproto)
    bm_b.free()
    bproto.materials.append(bub_mat)
    rng = random.Random(9012)
    for i in range(95):
        t = rng.random() ** 0.85
        bx = -0.475 + t * 0.54
        by = bulk_y - t * 0.03 + rng.gauss(0.0, 0.014 + t * 0.035)
        bz = min(v3.WATER_Z - 0.004, 0.310 - t * 0.022 + (t ** 1.6) * 0.058 + rng.gauss(0.0, 0.010))
        r = rng.uniform(0.0007, 0.0020)
        bobj = bpy.data.objects.new(f"InflowBubble_{i:03d}", bproto)
        bobj.location = (bx, by, bz)
        bobj.scale = (r, r, r * 0.85)
        col.objects.link(bobj)


def setup_filtered_lighting_and_cameras(col):
    # Add a soft studio overhead fill for the left external filter tower so its tote boxes & media read clearly!
    filt_light = bpy.data.lights.new("Light_FilterTower_Soft", type="AREA")
    filt_light.shape = "RECTANGLE"
    filt_light.size = 0.65
    filt_light.size_y = 0.45
    filt_light.energy = 11.0
    filt_light.color = (0.96, 0.98, 1.0)
    filt_obj = bpy.data.objects.new("Light_FilterTower_Soft", filt_light)
    filt_obj.location = (-0.82, -0.42, 0.95)
    filt_obj.rotation_euler = (math.radians(38.0), math.radians(-10.0), 0.0)
    filt_obj.visible_camera = False
    filt_obj.visible_glossy = False
    v3.link_obj(filt_obj, col)

    # Subtle back-left rim light to separate the aluminum stand & back plumbing from dark background
    rim_light = bpy.data.lights.new("Light_FilterTower_Rim", type="AREA")
    rim_light.shape = "RECTANGLE"
    rim_light.size = 0.80
    rim_light.size_y = 0.40
    rim_light.energy = 8.0
    rim_light.color = (0.90, 0.95, 1.0)
    rim_obj = bpy.data.objects.new("Light_FilterTower_Rim", rim_light)
    rim_obj.location = (-0.95, 0.55, 0.85)
    rim_obj.rotation_euler = (math.radians(-48.0), math.radians(-18.0), 0.0)
    rim_obj.visible_camera = False
    rim_obj.visible_glossy = False
    v3.link_obj(rim_obj, col)

    # Clear old V3 cameras and install 4 full-system cameras
    for obj in list(bpy.data.objects):
        if obj.type == "CAMERA":
            bpy.data.objects.remove(obj, do_unlink=True)

    specs = [
        # Wide front shot framing BOTH the 120cm tank & the left 3-tier trickle tower
        ("Cam1_FrontWide",    (-0.22, -2.15, 0.44), (-0.22,  0.00, 0.36), 38.0, 8.0, 2.12),
        # Elevated 3/4 hero view showing Tier 3 spray bar/floss, media through tote, red valve & duckbill
        ("Cam2_FilterDetail", (-0.32, -0.88, 0.92), (-0.80,  0.02, 0.54), 32.0, 8.0, 1.08),
        # Right-side elevated 3/4 view showing the exposed pump sitting cleanly in the dug-out sand pit
        ("Cam3_RightIntake",  ( 0.28, -0.145, 0.285), ( 0.52,  0.13, 0.075), 24.0, 9.0, 0.45),
        # Top overview verifying the full R -> back rim -> L tote -> L duckbill loop with margin
        ("Cam4_TopOverview",  (-0.24, -0.02, 2.30), (-0.24,  0.00, 0.25), 38.0, 11.0, 2.05),
    ]
    cams = []
    for name, eye, target, lens, fstop, dof_dist in specs:
        cdata = bpy.data.cameras.new(name + "_Data")
        cdata.lens = lens
        cdata.sensor_width = 36.0
        cdata.clip_start = 0.005
        cdata.clip_end = 30.0
        cdata.dof.use_dof = True
        cdata.dof.focus_distance = dof_dist
        cdata.dof.aperture_fstop = fstop
        cobj = bpy.data.objects.new(name, cdata)
        v3.aim_camera(cobj, eye, target)
        v3.link_obj(cobj, col)
        cams.append(cobj)
    bpy.context.scene.camera = cams[0]


def main():
    v3.clear_scene()
    col_tank = v3.ensure_collection("01_Tank_Water")
    col_bed = v3.ensure_collection("02_Substrate_Pebbles")
    col_rocks = v3.ensure_collection("03_Hardscape_Boulders")
    col_plants = v3.ensure_collection("04_Vallisneria")
    col_fx = v3.ensure_collection("05_Bubbles_Lighting_Cams")
    col_filt = v3.ensure_collection("06_Trickle_Filter_System")

    v3.build_tank_and_water(col_tank)
    v3.build_substrate_bed(col_bed)
    v3.scatter_pebbles(col_bed)
    v3.build_hardscape_boulders(col_rocks)
    v3.build_vallisneria_curtain(col_plants)
    v3.build_bubbles(col_fx)
    v3.setup_lighting_and_world(col_fx)

    tx, ty, z1, z2, z3, tw, td, th = build_filter_media_and_stand(col_filt)
    build_pump_and_plumbing(col_filt, tx, ty, z1, z2, z3, tw, td, th)
    setup_filtered_lighting_and_cameras(col_fx)
    v3.configure_cycles()

    # Keep Tank_Backdrop aligned behind tank only (not covering tote filter)
    bpy.ops.wm.save_as_mainfile(filepath=FILTERED_BLEND_PATH)
    print("SAVED FILTERED BLEND:", FILTERED_BLEND_PATH)


if __name__ == "__main__":
    main()
