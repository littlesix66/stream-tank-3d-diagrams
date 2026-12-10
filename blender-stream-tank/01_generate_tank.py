"""
High-detail Native Stream Tank V3 (120 x 40 x 40 cm) — Pure Underwater Ecology.
V3 Fixes per user visual review:
- Left bank boulders tightly interlocked with bridging/wedging stones (no loose gaps).
- Rock geometry rebuilt with Bisect Planes -> Voxel Remesh (3.2 mm uniform manifold, NO pinched
  bevel creases/wrinkles!) -> Multi-scale stony crag displacement.
- Physically accurate underwater Fresnel (Specular IOR Level = 0.12, Roughness 0.72-0.90) to
  eliminate weird glossy/plastic reflections on submerged stones.
- Darker, moodier aquascape exposure & damp river-sand value (no blown-out brightness).
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Euler

# ---------------------------------------------------------------------------
# Constants (meters, real-world scale)
# ---------------------------------------------------------------------------
TANK_W = 1.20
TANK_D = 0.40
TANK_H = 0.40
GLASS_T = 0.008
WATER_Z = 0.360
GOLDEN_X = 0.142  # 61.8% from left

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(OUT_DIR, "stream_tank.blend")


# ---------------------------------------------------------------------------
# Spatial Layout Functions (matching user's top-down sketch)
# ---------------------------------------------------------------------------
def arch_y(x: float) -> float:
    """Sweeping crescent boundary separating the open front-right bay from the rock banks."""
    if x <= GOLDEN_X:
        t = max(0.0, min(1.0, (x - (-0.58)) / (GOLDEN_X - (-0.58))))
        return -0.165 + 0.280 * (math.sin(t * math.pi * 0.5) ** 1.15)
    t = max(0.0, min(1.0, (x - GOLDEN_X) / (0.58 - GOLDEN_X)))
    return 0.115 - 0.255 * (t ** 1.35)


def bed_z(x: float, y: float) -> float:
    """Substrate elevation: smooth low sandy bay in front, rising gently behind arch & flanks."""
    ay = arch_y(x)
    behind = max(0.0, (y - ay) / 0.22)
    yn = (y + 0.20) / 0.40
    flank_lift = (abs(x) / 0.60) ** 1.8 * 0.014
    ripple = 0.0018 * math.sin(x * 24.0 + y * 14.0) + 0.0010 * math.cos(x * 46.0 - y * 20.0)
    return 0.030 + yn * 0.020 + behind * 0.052 + flank_lift + ripple


# ---------------------------------------------------------------------------
# Deterministic Noise & Geometry Helpers
# ---------------------------------------------------------------------------
def hash3(ix: int, iy: int, iz: int, seed: int = 0) -> float:
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1597334677) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777215.0


def value_noise3(p: Vector, seed: int = 0) -> float:
    ix, iy, iz = math.floor(p.x), math.floor(p.y), math.floor(p.z)
    fx, fy, fz = p.x - ix, p.y - iy, p.z - iz
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    uz = fz * fz * (3.0 - 2.0 * fz)
    c000 = hash3(ix, iy, iz, seed)
    c100 = hash3(ix + 1, iy, iz, seed)
    c010 = hash3(ix, iy + 1, iz, seed)
    c110 = hash3(ix + 1, iy + 1, iz, seed)
    c001 = hash3(ix, iy, iz + 1, seed)
    c101 = hash3(ix + 1, iy, iz + 1, seed)
    c011 = hash3(ix, iy + 1, iz + 1, seed)
    c111 = hash3(ix + 1, iy + 1, iz + 1, seed)
    x00 = c000 + (c100 - c000) * ux
    x10 = c010 + (c110 - c010) * ux
    x01 = c001 + (c101 - c001) * ux
    x11 = c011 + (c111 - c011) * ux
    y0 = x00 + (x10 - x00) * uy
    y1 = x01 + (x11 - x01) * uy
    return (y0 + (y1 - y0) * uz) * 2.0 - 1.0


def fbm3(p: Vector, seed: int = 0, octaves: int = 4) -> float:
    val, amp, freq = 0.0, 0.5, 1.0
    for o in range(octaves):
        val += amp * value_noise3(p * freq, seed + o * 31)
        freq *= 2.07
        amp *= 0.5
    return val


def ensure_collection(name: str, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def link_obj(obj, col):
    col.objects.link(obj)
    return obj


def set_smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------------------
# Shader & Material Builders (Physically accurate underwater Fresnel & tone)
# ---------------------------------------------------------------------------
def make_glass_material():
    mat = bpy.data.materials.new("Mat_UltraClearGlass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.985, 0.995, 0.99, 1.0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.99, 0.97, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.01
    bsdf.inputs["IOR"].default_value = 1.50
    bsdf.inputs["Transmission Weight"].default_value = 0.99

    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_backdrop_material():
    mat = bpy.data.materials.new("Mat_DarkBackdrop")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.003, 0.005, 0.007, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.98
    bsdf.inputs["Specular IOR Level"].default_value = 0.01
    return mat


def make_water_surface_material():
    mat = bpy.data.materials.new("Mat_WaterSurface")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lp = nt.nodes.new("ShaderNodeLightPath")

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 44.0
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.48
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.11
    bump.inputs["Distance"].default_value = 0.0035
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])

    top_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    top_bsdf.inputs["Base Color"].default_value = (0.94, 0.99, 0.985, 1.0)
    top_bsdf.inputs["Roughness"].default_value = 0.014
    top_bsdf.inputs["IOR"].default_value = 1.333
    top_bsdf.inputs["Transmission Weight"].default_value = 0.98
    nt.links.new(bump.outputs["Normal"], top_bsdf.inputs["Normal"])

    trans_up = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_up.inputs["Color"].default_value = (0.18, 0.26, 0.30, 1.0)

    mirror = nt.nodes.new("ShaderNodeBsdfGlossy")
    mirror.inputs["Color"].default_value = (0.64, 0.76, 0.72, 1.0)
    mirror.inputs["Roughness"].default_value = 0.020
    nt.links.new(bump.outputs["Normal"], mirror.inputs["Normal"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    nt.links.new(bump.outputs["Normal"], lw.inputs["Normal"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (0.22, 0.22, 0.22, 1.0)
    ramp.color_ramp.elements[1].position = 0.38
    ramp.color_ramp.elements[1].color = (0.96, 0.96, 0.96, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    mix_under = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp.outputs["Color"], mix_under.inputs["Fac"])
    nt.links.new(trans_up.outputs["BSDF"], mix_under.inputs[1])
    nt.links.new(mirror.outputs["BSDF"], mix_under.inputs[2])

    mix_side = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geom.outputs["Backfacing"], mix_side.inputs["Fac"])
    nt.links.new(top_bsdf.outputs["BSDF"], mix_side.inputs[1])
    nt.links.new(mix_under.outputs["Shader"], mix_side.inputs[2])

    trans_shad = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_shad.inputs["Color"].default_value = (0.94, 0.98, 0.97, 1.0)
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_side.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(trans_shad.outputs["BSDF"], mix_shad.inputs[2])

    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_sand_substrate_material():
    """
    Damp submerged multi-mineral river sand bed with realistic low underwater Fresnel.
    """
    mat = bpy.data.materials.new("Mat_RiverSand")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor_fine = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_fine.inputs["Scale"].default_value = 680.0
    vor_fine.inputs["Randomness"].default_value = 0.95
    nt.links.new(tc.outputs["Object"], vor_fine.inputs["Vector"])

    vor_med = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_med.inputs["Scale"].default_value = 220.0
    vor_med.inputs["Randomness"].default_value = 0.92
    nt.links.new(tc.outputs["Object"], vor_med.inputs["Vector"])

    mix_vor = nt.nodes.new("ShaderNodeMix")
    mix_vor.data_type = "FLOAT"
    mix_vor.inputs["Factor"].default_value = 0.45
    nt.links.new(vor_fine.outputs["Color"], mix_vor.inputs[2])
    nt.links.new(vor_med.outputs["Color"], mix_vor.inputs[3])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.14
    elems[0].color = (0.016, 0.014, 0.012, 1.0)   # Dark wet basalt grit
    e1 = elems.new(0.38)
    e1.color = (0.052, 0.044, 0.050, 1.0)         # Subtle slate-purple grain
    e2 = elems.new(0.64)
    e2.color = (0.095, 0.078, 0.054, 1.0)         # Damp river sand
    elems[1].position = 0.88
    elems[1].color = (0.145, 0.125, 0.096, 1.0)   # Muted quartz fleck
    nt.links.new(mix_vor.outputs[0], ramp.inputs["Fac"])

    bump_mix = nt.nodes.new("ShaderNodeMath")
    bump_mix.operation = "MULTIPLY_ADD"
    bump_mix.inputs[1].default_value = 0.65
    nt.links.new(vor_fine.outputs["Distance"], bump_mix.inputs[0])
    nt.links.new(vor_med.outputs["Distance"], bump_mix.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.78
    bump.inputs["Distance"].default_value = 0.0025
    nt.links.new(bump_mix.outputs["Value"], bump.inputs["Height"])

    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Specular IOR Level"].default_value = 0.12  # Underwater rock-water Fresnel
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_pebble_material():
    """
    Natural speckled river gravel/shingle material with low underwater Fresnel & rough stone surface.
    """
    mat = bpy.data.materials.new("Mat_RiverPebbles")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    pal = nt.nodes.new("ShaderNodeValToRGB")
    pal.color_ramp.interpolation = "CONSTANT"
    stops = [
        (0.00, (0.048, 0.040, 0.062, 1.0)),  # Muted slate-purple shale
        (0.18, (0.095, 0.068, 0.038, 1.0)),  # Earthy sandstone ochre
        (0.36, (0.018, 0.019, 0.021, 1.0)),  # Charcoal basalt
        (0.52, (0.118, 0.105, 0.086, 1.0)),  # Weathered quartz
        (0.66, (0.068, 0.040, 0.030, 1.0)),  # Ironstone brown
        (0.80, (0.038, 0.048, 0.032, 1.0)),  # Olive greywacke
        (0.90, (0.065, 0.062, 0.058, 1.0)),  # Wet river grey
    ]
    pal.color_ramp.elements[0].position = stops[0][0]
    pal.color_ramp.elements[0].color = stops[0][1]
    pal.color_ramp.elements[1].position = stops[-1][0]
    pal.color_ramp.elements[1].color = stops[-1][1]
    for pos, col in stops[1:-1]:
        e = pal.color_ramp.elements.new(pos)
        e.color = col
    nt.links.new(obj_info.outputs["Random"], pal.inputs["Fac"])

    speck = nt.nodes.new("ShaderNodeTexNoise")
    speck.inputs["Scale"].default_value = 180.0
    speck.inputs["Detail"].default_value = 8.0
    speck.inputs["Roughness"].default_value = 0.74
    nt.links.new(tc.outputs["Object"], speck.inputs["Vector"])

    speck_ramp = nt.nodes.new("ShaderNodeValToRGB")
    speck_ramp.color_ramp.elements[0].position = 0.30
    speck_ramp.color_ramp.elements[0].color = (0.36, 0.34, 0.32, 1.0)
    speck_ramp.color_ramp.elements[1].position = 0.72
    speck_ramp.color_ramp.elements[1].color = (1.30, 1.26, 1.20, 1.0)
    nt.links.new(speck.outputs["Fac"], speck_ramp.inputs["Fac"])

    var_mix = nt.nodes.new("ShaderNodeMix")
    var_mix.data_type = "RGBA"
    var_mix.blend_type = "MULTIPLY"
    var_mix.inputs["Factor"].default_value = 0.85
    nt.links.new(pal.outputs["Color"], var_mix.inputs["A"])
    nt.links.new(speck_ramp.outputs["Color"], var_mix.inputs["B"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    alg_mul = nt.nodes.new("ShaderNodeMath")
    alg_mul.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Z"], alg_mul.inputs[0])
    nt.links.new(speck.outputs["Fac"], alg_mul.inputs[1])

    alg_ramp = nt.nodes.new("ShaderNodeValToRGB")
    alg_ramp.color_ramp.elements[0].position = 0.56
    alg_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    alg_ramp.color_ramp.elements[1].position = 0.76
    alg_ramp.color_ramp.elements[1].color = (0.30, 0.30, 0.30, 1.0)
    nt.links.new(alg_mul.outputs["Value"], alg_ramp.inputs["Fac"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["B"].default_value = (0.020, 0.045, 0.009, 1.0)
    nt.links.new(alg_ramp.outputs["Color"], mix_col.inputs["Factor"])
    nt.links.new(var_mix.outputs["Result"], mix_col.inputs["A"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(speck.outputs["Fac"], bump.inputs["Height"])

    bsdf.inputs["Roughness"].default_value = 0.72
    bsdf.inputs["Specular IOR Level"].default_value = 0.12
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_boulder_material(name: str, rock_dark: tuple, rock_light: tuple, algae_strength: float):
    """
    Matte-rough underwater river boulder shader:
    - Underwater dielectric Fresnel (Specular IOR Level = 0.12) eliminates plastic/weird reflections!
    - Roughness 0.74 - 0.90 driven by high-frequency mineral grain.
    - Strong micro-grit + Voronoi crack bump so faces look genuinely stony, never smooth.
    - Pinched patchy dark-olive algae film letting >55% of mineral stone show through.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 2.4)
    mapping.inputs["Rotation"].default_value = (0.16, -0.22, 0.0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    noise_rock = nt.nodes.new("ShaderNodeTexNoise")
    noise_rock.inputs["Scale"].default_value = 38.0
    noise_rock.inputs["Detail"].default_value = 15.0
    noise_rock.inputs["Roughness"].default_value = 0.78
    noise_rock.inputs["Distortion"].default_value = 0.45
    nt.links.new(mapping.outputs["Vector"], noise_rock.inputs["Vector"])

    noise_micro = nt.nodes.new("ShaderNodeTexNoise")
    noise_micro.inputs["Scale"].default_value = 210.0
    noise_micro.inputs["Detail"].default_value = 12.0
    noise_micro.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], noise_micro.inputs["Vector"])

    rock_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rock_ramp.color_ramp.elements[0].position = 0.28
    rock_ramp.color_ramp.elements[0].color = (*rock_dark, 1.0)
    rock_ramp.color_ramp.elements[1].position = 0.74
    rock_ramp.color_ramp.elements[1].color = (*rock_light, 1.0)
    nt.links.new(noise_rock.outputs["Fac"], rock_ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.080
    nt.links.new(rock_ramp.outputs["Color"], ao.inputs["Color"])

    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Factor"].default_value = 0.90
    nt.links.new(rock_ramp.outputs["Color"], ao_mix.inputs["A"])
    nt.links.new(ao.outputs["AO"], ao_mix.inputs["B"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    algae_patch = nt.nodes.new("ShaderNodeTexNoise")
    algae_patch.inputs["Scale"].default_value = 46.0
    algae_patch.inputs["Detail"].default_value = 10.0
    algae_patch.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], algae_patch.inputs["Vector"])

    alg_sum = nt.nodes.new("ShaderNodeMath")
    alg_sum.operation = "MULTIPLY_ADD"
    alg_sum.inputs[1].default_value = 0.42
    nt.links.new(sep.outputs["Z"], alg_sum.inputs[0])
    nt.links.new(algae_patch.outputs["Fac"], alg_sum.inputs[2])

    alg_ramp = nt.nodes.new("ShaderNodeValToRGB")
    thresh = max(0.54, 1.06 - algae_strength * 0.46)
    alg_ramp.color_ramp.elements[0].position = thresh
    alg_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    alg_ramp.color_ramp.elements[1].position = min(0.99, thresh + 0.11)
    s_col = min(0.84, algae_strength * 0.88)
    alg_ramp.color_ramp.elements[1].color = (s_col, s_col, s_col, 1.0)
    nt.links.new(alg_sum.outputs["Value"], alg_ramp.inputs["Fac"])

    algae_col = nt.nodes.new("ShaderNodeValToRGB")
    algae_col.color_ramp.elements[0].position = 0.32
    algae_col.color_ramp.elements[0].color = (0.010, 0.032, 0.004, 1.0)
    algae_col.color_ramp.elements[1].position = 0.72
    algae_col.color_ramp.elements[1].color = (0.032, 0.075, 0.009, 1.0)
    nt.links.new(algae_patch.outputs["Fac"], algae_col.inputs["Fac"])

    final_col = nt.nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    nt.links.new(alg_ramp.outputs["Color"], final_col.inputs["Factor"])
    nt.links.new(ao_mix.outputs["Result"], final_col.inputs["A"])
    nt.links.new(algae_col.outputs["Color"], final_col.inputs["B"])

    # High roughness across both mineral rock (0.74-0.84) and algae (0.90) -> no weird glossy blobs
    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.25
    rough_map.inputs["From Max"].default_value = 0.75
    rough_map.inputs["To Min"].default_value = 0.70
    rough_map.inputs["To Max"].default_value = 0.86
    nt.links.new(noise_micro.outputs["Fac"], rough_map.inputs["Value"])

    rough_mix = nt.nodes.new("ShaderNodeMix")
    rough_mix.data_type = "FLOAT"
    rough_mix.inputs[3].default_value = 0.91
    nt.links.new(alg_ramp.outputs["Color"], rough_mix.inputs["Factor"])
    nt.links.new(rough_map.outputs["Result"], rough_mix.inputs[2])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 34.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    bump_m1 = nt.nodes.new("ShaderNodeMath")
    bump_m1.operation = "MULTIPLY_ADD"
    bump_m1.inputs[1].default_value = 0.65
    nt.links.new(noise_micro.outputs["Fac"], bump_m1.inputs[0])
    nt.links.new(vor.outputs["Distance"], bump_m1.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.95
    bump.inputs["Distance"].default_value = 0.0065
    nt.links.new(bump_m1.outputs["Value"], bump.inputs["Height"])

    bsdf.inputs["Specular IOR Level"].default_value = 0.12
    nt.links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(rough_mix.outputs[0], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_vallisneria_material():
    mat = bpy.data.materials.new("Mat_Vallisneria")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    translucent = nt.nodes.new("ShaderNodeBsdfTranslucent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (28.0, 2.2, 1.0)
    nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.05
    col_ramp.color_ramp.elements[0].color = (0.014, 0.068, 0.009, 1.0)
    e_mid = col_ramp.color_ramp.elements.new(0.55)
    e_mid.color = (0.044, 0.160, 0.017, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.96
    col_ramp.color_ramp.elements[1].color = (0.095, 0.225, 0.026, 1.0)
    nt.links.new(sep.outputs["Y"], col_ramp.inputs["Fac"])

    vein_mix = nt.nodes.new("ShaderNodeMix")
    vein_mix.data_type = "RGBA"
    vein_mix.blend_type = "OVERLAY"
    vein_mix.inputs["Factor"].default_value = 0.35
    nt.links.new(col_ramp.outputs["Color"], vein_mix.inputs["A"])
    nt.links.new(noise.outputs["Color"], vein_mix.inputs["B"])

    bsdf.inputs["Roughness"].default_value = 0.38
    bsdf.inputs["Specular IOR Level"].default_value = 0.15
    bsdf.inputs["Subsurface Weight"].default_value = 0.30
    bsdf.inputs["Subsurface Scale"].default_value = 0.004
    nt.links.new(vein_mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(vein_mix.outputs["Result"], translucent.inputs["Color"])

    mix_sh.inputs["Fac"].default_value = 0.25
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(translucent.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_bubble_material():
    mat = bpy.data.materials.new("Mat_Bubble")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.95, 0.99, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.01
    bsdf.inputs["IOR"].default_value = 1.04
    bsdf.inputs["Transmission Weight"].default_value = 0.95
    bsdf.inputs["Specular IOR Level"].default_value = 0.95
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Geometry Builders
# ---------------------------------------------------------------------------
def build_tank_and_water(col):
    glass_mat = make_glass_material()
    back_mat = make_backdrop_material()
    water_mat = make_water_surface_material()

    panels = [
        ("Tank_Glass_Bottom", (0.0, 0.0, GLASS_T * 0.5), (TANK_W, TANK_D, GLASS_T)),
        ("Tank_Glass_Front", (0.0, -TANK_D * 0.5 + GLASS_T * 0.5, TANK_H * 0.5 + GLASS_T * 0.5), (TANK_W - 2 * GLASS_T, GLASS_T, TANK_H - GLASS_T)),
        ("Tank_Glass_Back", (0.0, TANK_D * 0.5 - GLASS_T * 0.5, TANK_H * 0.5 + GLASS_T * 0.5), (TANK_W - 2 * GLASS_T, GLASS_T, TANK_H - GLASS_T)),
        ("Tank_Glass_Left", (-TANK_W * 0.5 + GLASS_T * 0.5, 0.0, TANK_H * 0.5 + GLASS_T * 0.5), (GLASS_T, TANK_D, TANK_H - GLASS_T)),
        ("Tank_Glass_Right", (TANK_W * 0.5 - GLASS_T * 0.5, 0.0, TANK_H * 0.5 + GLASS_T * 0.5), (GLASS_T, TANK_D, TANK_H - GLASS_T)),
    ]
    for name, loc, dim in panels:
        mesh = bpy.data.meshes.new(name + "_Mesh")
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=dim, verts=bm.verts)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = loc
        obj.data.materials.append(glass_mat)
        if name in ("Tank_Glass_Front", "Tank_Glass_Back"):
            obj.visible_shadow = False
        link_obj(obj, col)

    mesh_bg = bpy.data.meshes.new("Tank_Backdrop_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(TANK_W + 0.04, 0.004, TANK_H + 0.04), verts=bm.verts)
    bm.to_mesh(mesh_bg)
    bm.free()
    obj_bg = bpy.data.objects.new("Tank_Backdrop", mesh_bg)
    obj_bg.location = (0.0, TANK_D * 0.5 + 0.008, TANK_H * 0.5)
    obj_bg.data.materials.append(back_mat)
    link_obj(obj_bg, col)

    nx, ny = 240, 80
    mesh_w = bpy.data.meshes.new("Water_Surface_Mesh")
    bm = bmesh.new()
    verts_grid = []
    hw = TANK_W * 0.5 - GLASS_T - 0.001
    hd = TANK_D * 0.5 - GLASS_T - 0.001
    for iy in range(ny + 1):
        row = []
        v = -hd + (iy / ny) * (2.0 * hd)
        for ix in range(nx + 1):
            u = -hw + (ix / nx) * (2.0 * hw)
            flow_env = 0.65 + 0.55 * math.exp(-((u + 0.25) ** 2) / 0.25)
            w1 = 0.0038 * math.sin(u * 24.0 + v * 12.0)
            w2 = 0.0024 * math.cos(u * 41.0 - v * 28.0)
            w3 = 0.0015 * math.sin(math.hypot(u + 0.52, v) * 48.0)
            z = WATER_Z + flow_env * (w1 + w2 + w3)
            row.append(bm.verts.new((u, v, z)))
        verts_grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((
                verts_grid[iy][ix],
                verts_grid[iy][ix + 1],
                verts_grid[iy + 1][ix + 1],
                verts_grid[iy + 1][ix],
            ))
    bm.normal_update()
    bm.to_mesh(mesh_w)
    bm.free()
    obj_w = bpy.data.objects.new("Water_Surface", mesh_w)
    obj_w.data.materials.append(water_mat)
    set_smooth(obj_w)
    link_obj(obj_w, col)


def build_substrate_bed(col):
    sand_mat = make_sand_substrate_material()
    nx, ny = 180, 64
    hw = TANK_W * 0.5 - GLASS_T - 0.0005
    hd = TANK_D * 0.5 - GLASS_T - 0.0005
    z_bot = GLASS_T + 0.0005

    mesh = bpy.data.meshes.new("Substrate_Bed_Mesh")
    bm = bmesh.new()
    top_grid = []
    for iy in range(ny + 1):
        row = []
        v = -hd + (iy / ny) * (2.0 * hd)
        for ix in range(nx + 1):
            u = -hw + (ix / nx) * (2.0 * hw)
            z = bed_z(u, v) + 0.0022 * fbm3(Vector((u * 12.0, v * 12.0, 1.3)), seed=11, octaves=3)
            row.append(bm.verts.new((u, v, z)))
        top_grid.append(row)

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix]))

    front_bot = [bm.verts.new((top_grid[0][ix].co.x, top_grid[0][ix].co.y, z_bot)) for ix in range(nx + 1)]
    for ix in range(nx):
        bm.faces.new((front_bot[ix], front_bot[ix + 1], top_grid[0][ix + 1], top_grid[0][ix]))

    back_bot = [bm.verts.new((top_grid[ny][ix].co.x, top_grid[ny][ix].co.y, z_bot)) for ix in range(nx + 1)]
    for ix in range(nx):
        bm.faces.new((top_grid[ny][ix], top_grid[ny][ix + 1], back_bot[ix + 1], back_bot[ix]))

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Substrate_Bed", mesh)
    obj.data.materials.append(sand_mat)
    set_smooth(obj)
    link_obj(obj, col)


def create_voxel_sculpted_rock(
    name: str, rx: float, ry: float, rz: float, seed: int, n_cuts: int = 16, voxel_size: float = 0.0032
):
    """
    Create a crease-free, naturally weathered fractured river boulder:
    1) Bisect-plane macro polyhedron scaled to real proportions (no bevel pinches!).
    2) Voxel Remesh (3.2 mm isotropic manifold) -> naturally rounds cut junctions slightly
       without any folded slivers or overly smooth triangles.
    3) Multi-scale stony crag & chipping displacement across the uniform 3 mm mesh.
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.55)

    for c_idx in range(n_cuts):
        if c_idx < 3:
            nx = rng.uniform(-0.42, 0.42)
            ny = rng.uniform(-0.42, 0.42)
            nz = rng.uniform(0.68, 1.0) if c_idx == 0 else rng.uniform(-0.9, -0.5)
            dist = rng.uniform(0.55, 0.85)
        else:
            theta = rng.uniform(0, math.tau)
            phi = rng.uniform(-0.55, 0.95)
            nx = math.cos(phi) * math.cos(theta)
            ny = math.cos(phi) * math.sin(theta)
            nz = math.sin(phi)
            dist = rng.uniform(0.60, 0.94)
        no = Vector((nx, ny, nz)).normalized()
        co = no * dist
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, clear_outer=True)
        open_edges = [e for e in bm.edges if e.is_boundary]
        if open_edges:
            bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)

    # Scale to real-world dimensions BEFORE voxel remesh so voxel size is physical (3.2 mm)
    for v in bm.verts:
        v.co.x *= rx
        v.co.y *= ry
        v.co.z *= rz

    raw_mesh = bpy.data.meshes.new(name + "_Raw")
    bm.normal_update()
    bm.to_mesh(raw_mesh)
    bm.free()

    tmp_obj = bpy.data.objects.new(name + "_Tmp", raw_mesh)
    bpy.context.scene.collection.objects.link(tmp_obj)
    mod = tmp_obj.modifiers.new("VoxelRemesh", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel_size
    mod.use_smooth_shade = True

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(depsgraph)
    remeshed_mesh = bpy.data.meshes.new_from_object(eval_obj)
    remeshed_mesh.name = name + "_Mesh"

    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.meshes.remove(raw_mesh)

    # Apply uniform multi-scale stony crag & chip displacement on the crease-free 3 mm mesh
    bm2 = bmesh.new()
    bm2.from_mesh(remeshed_mesh)
    bm2.normal_update()
    amp_base = min(rx, ry, rz)
    for v in bm2.verts:
        p = v.co
        # Macro irregularity (breaks flat planes slightly without making waves)
        med = fbm3(p * 32.0, seed=seed + 19, octaves=3) * (amp_base * 0.085)
        # Sharp ridge/chip fractures
        chip = (0.5 - abs(value_noise3(p * 65.0, seed=seed + 53))) * (amp_base * 0.055)
        # High-frequency gritty rock texture
        grit = fbm3(p * 160.0, seed=seed + 91, octaves=2) * (amp_base * 0.024)
        v.co += v.normal * (med + chip + grit)
        if v.co.z < -rz * 0.48:
            v.co.z = -rz * 0.48 + (v.co.z + rz * 0.48) * 0.25

    bm2.normal_update()
    bm2.to_mesh(remeshed_mesh)
    bm2.free()

    for poly in remeshed_mesh.polygons:
        poly.use_smooth = True
    return remeshed_mesh


def create_pebble_prototypes(pebble_mat):
    """Create 12 small faceted flat river chips/shingles (no bevel creases)."""
    protos = []
    for idx in range(12):
        is_flat = idx < 9
        rx = 1.0
        ry = 0.65 + (idx % 4) * 0.12
        rz = 0.22 + (idx % 3) * 0.07 if is_flat else 0.42 + (idx % 3) * 0.08
        rng = random.Random(900 + idx * 23)
        mesh = bpy.data.meshes.new(f"Pebble_Proto_{idx}_Mesh")
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.35)
        for c_idx in range(10):
            if c_idx < 2:
                no = Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), 1.0 if c_idx == 0 else -1.0)).normalized()
                dist = rng.uniform(0.45, 0.72) if is_flat else rng.uniform(0.65, 0.85)
            else:
                th = rng.uniform(0, math.tau)
                ph = rng.uniform(-0.5, 0.9)
                no = Vector((math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th), math.sin(ph))).normalized()
                dist = rng.uniform(0.62, 0.94)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=no * dist, plane_no=no, clear_outer=True)
            oe = [e for e in bm.edges if e.is_boundary]
            if oe:
                bmesh.ops.holes_fill(bm, edges=oe, sides=0)
        if len(bm.faces) < 160 and bm.edges:
            bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
        for v in bm.verts:
            p = v.co.copy()
            d = 1.0 + fbm3(p * 3.5, seed=950 + idx * 17, octaves=2) * 0.08
            v.co.x = p.x * rx * d
            v.co.y = p.y * ry * d
            v.co.z = p.z * rz * d
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(pebble_mat)
        for poly in mesh.polygons:
            poly.use_smooth = True
        protos.append(mesh)
    return protos


def scatter_pebbles(col):
    """Smooth sand-to-stone foreground gradient."""
    pebble_mat = make_pebble_material()
    protos = create_pebble_prototypes(pebble_mat)
    rng = random.Random(20261204)

    hw = TANK_W * 0.5 - GLASS_T - 0.008
    hd = TANK_D * 0.5 - GLASS_T - 0.008

    # 1. Fine mineral sand-grit (1.6 - 4.0 mm)
    for i in range(4200):
        x = rng.uniform(-hw, hw)
        max_y = min(hd, arch_y(x) + 0.04)
        y = rng.uniform(-hd, max_y)
        r = rng.uniform(0.0016, 0.0040)
        z = bed_z(x, y) + r * 0.04
        obj = bpy.data.objects.new(f"Grit_{i:04d}", protos[i % len(protos)])
        obj.location = (x, y, z)
        obj.scale = (r, r * rng.uniform(0.85, 1.25), r * rng.uniform(0.7, 1.0))
        obj.rotation_euler = (rng.uniform(-0.15, 0.15), rng.uniform(-0.18, 0.10), rng.uniform(0, math.tau))
        col.objects.link(obj)

    # 2. Size-graded river gravel (3.8 - 13.5 mm): smoothly increases toward crescent boundary
    for i in range(1650):
        x = rng.uniform(-hw + 0.008, hw - 0.008)
        ay = arch_y(x)
        max_y = min(hd - 0.008, ay + 0.03)
        y = rng.uniform(-hd + 0.006, max_y)

        dist_to_arch = max(0.0, ay - y)
        prox = math.exp(-(dist_to_arch / 0.11) ** 1.4)
        if prox < 0.25 and rng.random() > 0.28:
            continue

        r = rng.uniform(0.0036, 0.0064) + prox * rng.uniform(0.0024, 0.0082)
        z = bed_z(x, y) + r * 0.05
        obj = bpy.data.objects.new(f"Gravel_{i:04d}", protos[(i * 5) % len(protos)])
        obj.location = (x, y, z)
        obj.scale = (r * rng.uniform(0.9, 1.3), r * rng.uniform(0.8, 1.15), r * rng.uniform(0.65, 0.95))
        obj.rotation_euler = (rng.uniform(-0.14, 0.14), rng.uniform(-0.18, 0.06), rng.uniform(0, math.tau))
        col.objects.link(obj)

    # 3. Transitional toe stones (13 - 25 mm) tucked tightly along boulder toes
    for i in range(180):
        x = rng.uniform(-0.55, 0.55)
        ay = arch_y(x)
        y = max(-hd + 0.015, min(hd - 0.015, ay + rng.gauss(0.0, 0.024)))
        r = rng.uniform(0.013, 0.025)
        z = bed_z(x, y) + r * 0.08
        obj = bpy.data.objects.new(f"ToeStone_{i:03d}", protos[(i * 3) % len(protos)])
        obj.location = (x, y, z)
        obj.scale = (r, r * rng.uniform(0.8, 1.15), r * rng.uniform(0.65, 0.95))
        obj.rotation_euler = (rng.uniform(-0.18, 0.18), rng.uniform(-0.22, 0.12), rng.uniform(0, math.tau))
        col.objects.link(obj)


def build_hardscape_boulders(col):
    """
    Build tightly interlocked left bank cluster + golden-ratio small rear apex + heavy mossy right bank.
    """
    mat_slate = make_boulder_material("Mat_Rock_Slate", (0.016, 0.015, 0.020), (0.068, 0.064, 0.074), 0.24)
    mat_ochre = make_boulder_material("Mat_Rock_Ochre", (0.042, 0.028, 0.012), (0.165, 0.115, 0.052), 0.28)
    mat_dark_algae = make_boulder_material("Mat_Rock_DarkMoss", (0.011, 0.012, 0.010), (0.044, 0.042, 0.034), 0.68)

    boulders = [
        # --- Left Bank: Tightly interlocked & overlapping cluster (no loose gaps!) ---
        ("Rock_L1_FrontLeft",  -0.50, -0.108, 0.075, 0.102, 0.084, 0.064, 0.42, 0.14, mat_slate, 1101, 18, 0.0032),
        ("Rock_L1b_Bridge",    -0.46, -0.025, 0.086, 0.090, 0.080, 0.062, -0.18, 0.12, mat_slate, 1106, 17, 0.0032),
        ("Rock_L2_BackLeft",   -0.45,  0.065, 0.118, 0.124, 0.095, 0.084, 0.18, 0.10, mat_slate, 1102, 18, 0.0034),
        ("Rock_L3_MidStep",    -0.36, -0.078, 0.066, 0.096, 0.078, 0.052, -0.28, 0.08, mat_ochre, 1103, 16, 0.0032),
        ("Rock_L3b_Wedge",     -0.31,  0.002, 0.092, 0.086, 0.074, 0.062, 0.24, 0.15, mat_ochre, 1107, 16, 0.0032),
        ("Rock_L4_LeftOchre",  -0.23,  0.070, 0.114, 0.114, 0.086, 0.080, -0.15, 0.16, mat_ochre, 1104, 18, 0.0034),
        ("Rock_L5_CenterDark", -0.14,  0.042, 0.074, 0.080, 0.064, 0.052, 0.35, -0.10, mat_dark_algae, 1105, 16, 0.0030),

        # --- Center-Right Golden-Ratio Apex: Smaller, tucked strictly in the back ---
        ("Rock_M1_ApexLeft",   -0.03,  0.118, 0.084, 0.062, 0.048, 0.042, 0.22, 0.08, mat_ochre, 1201, 15, 0.0028),
        ("Rock_M2_GoldenApex",  0.09,  0.142, 0.088, 0.058, 0.045, 0.038, -0.30, 0.10, mat_ochre, 1202, 15, 0.0028),
        ("Rock_M3_ApexLow",     0.20,  0.136, 0.080, 0.056, 0.044, 0.036, 0.15, -0.08, mat_dark_algae, 1203, 15, 0.0028),
        ("Rock_M4_ApexRight",   0.30,  0.102, 0.082, 0.066, 0.050, 0.042, -0.20, 0.12, mat_dark_algae, 1204, 16, 0.0028),

        # --- Right Bank: Tightly interlocked & advancing forward ---
        ("Rock_R1_MidMoss",     0.35,  0.008, 0.074, 0.086, 0.066, 0.050, 0.30, -0.15, mat_dark_algae, 1301, 17, 0.0030),
        ("Rock_R2_BackRight",   0.47,  0.065, 0.114, 0.108, 0.082, 0.074, -0.22, -0.14, mat_dark_algae, 1302, 18, 0.0034),
        ("Rock_R3_FrontSlope",  0.46, -0.065, 0.084, 0.112, 0.078, 0.062, -0.38, -0.22, mat_dark_algae, 1303, 18, 0.0032),
        ("Rock_R4_FrontCorner", 0.54, -0.132, 0.058, 0.064, 0.050, 0.040, 0.25, -0.08, mat_slate, 1304, 16, 0.0028),

        # --- Small inner-curve transitional stones ---
        ("Rock_t1", -0.43, -0.126, 0.040, 0.028, 0.022, 0.015, 0.40, 0.02, mat_slate, 1401, 12, 0.0022),
        ("Rock_t2", -0.28, -0.105, 0.041, 0.026, 0.021, 0.014, -0.20, 0.05, mat_ochre, 1402, 12, 0.0022),
        ("Rock_t3", -0.21, -0.040, 0.045, 0.030, 0.023, 0.016, 0.20, 0.00, mat_dark_algae, 1403, 12, 0.0022),
        ("Rock_t4", -0.08,  0.025, 0.050, 0.027, 0.022, 0.015, 0.50, 0.00, mat_dark_algae, 1404, 12, 0.0022),
        ("Rock_t5",  0.26,  0.045, 0.048, 0.028, 0.022, 0.014, -0.40, 0.00, mat_dark_algae, 1405, 12, 0.0022),
        ("Rock_t6",  0.37, -0.075, 0.044, 0.031, 0.024, 0.016, 0.15, -0.05, mat_slate, 1406, 12, 0.0022),
        ("Rock_t7",  0.45, -0.142, 0.038, 0.025, 0.020, 0.013, -0.30, 0.00, mat_slate, 1407, 12, 0.0022),
    ]

    for name, x, y, z, rx, ry, rz, yaw, tilt, mat, seed, cuts, vs in boulders:
        mesh = create_voxel_sculpted_rock(name, rx, ry, rz, seed=seed, n_cuts=cuts, voxel_size=vs)
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        obj.location = (x, y, z)
        obj.rotation_euler = (0.0, tilt, yaw)
        link_obj(obj, col)


def build_vallisneria_curtain(col):
    """Build ~310 lush 3D Vallisneria blades sweeping L -> R behind the crescent arch."""
    val_mat = make_vallisneria_material()
    rng = random.Random(202607)

    clusters = [
        (-0.48, 0.150, 10, 0.11, 0.032, 0.25, 0.34, 0.16),
        (-0.25, 0.160, 11, 0.12, 0.028, 0.27, 0.36, 0.21),
        ( 0.08, 0.174,  9, 0.14, 0.018, 0.24, 0.33, 0.23),
        ( 0.41, 0.152, 12, 0.13, 0.032, 0.27, 0.36, 0.25),
    ]

    mesh = bpy.data.meshes.new("Vallisneria_Curtain_Mesh")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    for cx, cy, n_crowns, sx, sy, h_min, h_max, bend_base in clusters:
        for _ in range(n_crowns):
            rx = max(-0.57, min(0.57, cx + rng.uniform(-sx, sx)))
            min_y = max(0.06, arch_y(rx) + 0.020)
            ry = max(min_y, min(0.186, cy + rng.uniform(-sy, sy)))
            rz = bed_z(rx, ry) - 0.008

            blades_in_crown = rng.randint(6, 8)
            for _ in range(blades_in_crown):
                height = rng.uniform(h_min, h_max)
                width = rng.uniform(0.0068, 0.0115)
                bend = bend_base * rng.uniform(0.68, 1.32)
                sway_y = rng.uniform(-0.048, 0.038)
                twist_ang = rng.uniform(-0.75, 0.75)
                segs = 18

                rows = []
                for s in range(segs + 1):
                    t = s / segs
                    px = min(0.584, rx + bend * (t ** 1.55))
                    py = ry + sway_y * math.sin(t * math.pi * 0.85) + 0.004 * math.sin(t * 9.0)
                    pz = min(WATER_Z - 0.005, rz + height * (t - 0.21 * (t ** 2.35)))
                    center = Vector((px, py, pz))

                    w_fac = math.sin(min(1.0, t * 1.15) * math.pi * 0.88 + 0.15) * (1.0 - 0.72 * (t ** 3.2))
                    half_w = width * 0.5 * max(0.14, w_fac)
                    ruffle = 0.0009 * math.sin(t * 22.0 + twist_ang * 4.0)

                    ang = twist_ang + t * 0.85
                    side = Vector((math.sin(ang) * 0.45, math.cos(ang), 0.0)).normalized()
                    mid_offset = Vector((0.0, 0.0, -0.0008))

                    vl = bm.verts.new(center - side * half_w + Vector((0, 0, ruffle)))
                    vm = bm.verts.new(center + mid_offset)
                    vr = bm.verts.new(center + side * half_w - Vector((0, 0, ruffle)))
                    rows.append((vl, vm, vr, t))

                for s in range(segs):
                    l0, m0, r0, t0 = rows[s]
                    l1, m1, r1, t1 = rows[s + 1]
                    f1 = bm.faces.new((l0, m0, m1, l1))
                    f2 = bm.faces.new((m0, r0, r1, m1))
                    for f, u0, u1 in ((f1, 0.0, 0.5), (f2, 0.5, 1.0)):
                        f.loops[0][uv_layer].uv = (u0, t0)
                        f.loops[1][uv_layer].uv = (u1, t0)
                        f.loops[2][uv_layer].uv = (u1, t1)
                        f.loops[3][uv_layer].uv = (u0, t1)

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Vallisneria_Curtain", mesh)
    obj.data.materials.append(val_mat)
    set_smooth(obj)
    link_obj(obj, col)


def build_bubbles(col):
    bub_mat = make_bubble_material()
    proto = bpy.data.meshes.new("Bubble_Proto")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0)
    bm.to_mesh(proto)
    bm.free()
    proto.materials.append(bub_mat)
    for p in proto.polygons:
        p.use_smooth = True

    rng = random.Random(8842)
    for i in range(110):
        t = rng.uniform(0.0, 1.0)
        x = -0.52 + t * 0.96 + rng.gauss(0.0, 0.04)
        y = rng.uniform(-0.14, 0.14)
        z = min(WATER_Z - 0.004, 0.308 + 0.040 * math.sin(t * math.pi * 0.8) + rng.uniform(-0.012, 0.018))
        r = rng.uniform(0.0007, 0.0018)
        obj = bpy.data.objects.new(f"Bubble_{i:03d}", proto)
        obj.location = (x, y, z)
        obj.scale = (r, r * rng.uniform(0.9, 1.15), r * rng.uniform(0.75, 0.95))
        col.objects.link(obj)


# ---------------------------------------------------------------------------
# Lighting & Cameras (Darker, moody aquascape contrast)
# ---------------------------------------------------------------------------
def setup_lighting_and_world(col):
    world = bpy.data.worlds.new("StreamTank_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.002, 0.004, 0.006, 1.0)
    bg.inputs["Strength"].default_value = 0.03

    # Focused overhead aquarium LED bar (lowered from 21 W -> 14 W for moody depth)
    led_data = bpy.data.lights.new("Light_Aquarium_LED", type="AREA")
    led_data.shape = "RECTANGLE"
    led_data.size = 1.06
    led_data.size_y = 0.12
    led_data.energy = 14.0
    led_data.color = (0.91, 0.97, 1.0)
    led_data.spread = math.radians(62)
    led_data.use_nodes = True
    nt = led_data.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputLight")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.91, 0.97, 1.0, 1.0)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 30.0
    nt.links.new(tc.outputs["Normal"], vor.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = (1.40, 1.40, 1.40, 1.0)
    ramp.color_ramp.elements[1].position = 0.34
    ramp.color_ramp.elements[1].color = (0.62, 0.62, 0.62, 1.0)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Strength"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    led_obj = bpy.data.objects.new("Light_Aquarium_LED", led_data)
    led_obj.location = (0.0, 0.02, 0.50)
    led_obj.rotation_euler = (math.radians(-6.0), 0.0, 0.0)
    led_obj.visible_camera = False
    led_obj.visible_glossy = False
    led_obj.visible_transmission = False
    link_obj(led_obj, col)

    # Gentle directional top caustic key
    sun_data = bpy.data.lights.new("Light_Caustic_Sun", type="SUN")
    sun_data.energy = 1.15
    sun_data.color = (0.96, 0.99, 1.0)
    sun_data.angle = math.radians(5.5)
    sun_obj = bpy.data.objects.new("Light_Caustic_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(-14.0), math.radians(10.0), 0.0)
    link_obj(sun_obj, col)

    # Minimal front fill (0.35 W) so shadow undersides remain deep & natural
    fill_data = bpy.data.lights.new("Light_Front_Fill", type="AREA")
    fill_data.shape = "RECTANGLE"
    fill_data.size = 1.00
    fill_data.size_y = 0.16
    fill_data.energy = 0.35
    fill_data.color = (1.0, 0.97, 0.92)
    fill_data.spread = math.radians(110)
    fill_obj = bpy.data.objects.new("Light_Front_Fill", fill_data)
    fill_obj.location = (0.0, -0.34, 0.36)
    fill_obj.rotation_euler = (math.radians(52.0), 0.0, 0.0)
    fill_obj.visible_camera = False
    fill_obj.visible_glossy = False
    fill_obj.visible_transmission = False
    link_obj(fill_obj, col)


def aim_camera(cam_obj, eye, target, roll=0.0):
    cam_obj.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()
    cam_obj.rotation_euler.rotate_axis("Z", roll)


def setup_cameras(col):
    specs = [
        ("Cam1_Front",       ( 0.00, -1.32, 0.210), ( 0.00,  0.00, 0.180), 40.0, 5.6, 1.28),
        ("Cam2_LeftLow",     (-0.26, -0.165, 0.105), ( 0.12,  0.04, 0.180), 21.0, 11.0, 0.44),
        ("Cam3_RightLow",    ( 0.08, -0.168, 0.082), ( 0.29,  0.01, 0.165), 21.0, 9.0, 0.40),
        ("Cam4_TopOverview", ( 0.00, -0.02, 1.480), ( 0.00,  0.00, 0.080), 42.0, 11.0, 1.40),
    ]
    cams = []
    for name, eye, target, lens, fstop, dof_dist in specs:
        cdata = bpy.data.cameras.new(name + "_Data")
        cdata.lens = lens
        cdata.sensor_width = 36.0
        cdata.clip_start = 0.005
        cdata.clip_end = 25.0
        cdata.dof.use_dof = True
        cdata.dof.focus_distance = dof_dist
        cdata.dof.aperture_fstop = fstop
        cobj = bpy.data.objects.new(name, cdata)
        aim_camera(cobj, eye, target)
        link_obj(cobj, col)
        cams.append(cobj)
    bpy.context.scene.camera = cams[0]


def configure_cycles():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type == "CUDA")

    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8

    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.35


def main():
    clear_scene()
    col_tank = ensure_collection("01_Tank_Water")
    col_bed = ensure_collection("02_Substrate_Pebbles")
    col_rocks = ensure_collection("03_Hardscape_Boulders")
    col_plants = ensure_collection("04_Vallisneria")
    col_fx = ensure_collection("05_Bubbles_Lighting_Cams")

    build_tank_and_water(col_tank)
    build_substrate_bed(col_bed)
    scatter_pebbles(col_bed)
    build_hardscape_boulders(col_rocks)
    build_vallisneria_curtain(col_plants)
    build_bubbles(col_fx)
    setup_lighting_and_world(col_fx)
    setup_cameras(col_fx)
    configure_cycles()

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("SAVED:", BLEND_PATH)


if __name__ == "__main__":
    main()
