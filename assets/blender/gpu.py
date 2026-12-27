"""
Procedural 1:1 Blender 5.2 Model — MSI GeForce RTX 5070 Ti 16G GAMING TRIO OC (G507T-16GTC)
=========================================================================================
100% pure Blender (bpy / bmesh / mathutils) — zero external dependencies.

Scale: 1 Blender unit = 100 mm
Card dimensions: 338 mm (X) x 140 mm (Y) x 50 mm (Z) -> 3.38 x 1.40 x 0.50 BU

Orientation (matching Tower3D.tsx with glTF export_yup=True):
  Blender +X -> Three.js +X : Front end (chamfered glowing MSI Dragon Shield + 2 support holes)
  Blender -X -> Three.js -X : Rear 2-slot I/O bracket (HDMI + 3x DP 2.1b, angular vents, heatpipes)
  Blender +Z -> Three.js +Y : Top Brushed Aluminum Backplate (GEFORCE RTX, Dual BIOS, Dragon flow-through)
  Blender -Z -> Three.js -Y : Bottom Triple STORMFORCE Fan Shroud (3x 7-blade ringed fans, RGB slashes)
  Blender -Y -> Three.js +Z : Tempered-Glass Edge (msi RGB bar, recessed 16-pin 12V-2x6, GEFORCE RTX)
  Blender +Y -> Three.js -Z : Motherboard Edge (PCIe 5.0 x16 gold edge fingers)

Exports:
  - assets/blender/gpu.blend
  - public/models/gpu.glb
"""

import math
import os

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Vector

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
REPO_ROOT = r"D:\workspace\02_PYTHON\my-specifications"
BLEND_OUT = os.path.join(REPO_ROOT, "assets", "blender", "gpu.blend")
GLB_OUT = os.path.join(REPO_ROOT, "public", "models", "gpu.glb")
DRAGON_REF = os.path.join(
    REPO_ROOT,
    "assets",
    "references",
    "gpu",
    "gpu_GeForce-RTX-5070-Ti-16G-GAMING-TRIO-OC_dragon_symbol.png",
)
os.makedirs(os.path.dirname(GLB_OUT), exist_ok=True)

# Dimensions (1 BU = 100 mm)
GPU_L = 3.38   # X: -1.69 .. +1.69
GPU_W = 1.40   # Y: -0.70 .. +0.70
GPU_H = 0.50   # Z: -0.25 .. +0.25


# ---------------------------------------------------------------------------
# Scene Reset & Helpers
# ---------------------------------------------------------------------------
def reset_scene():
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light)
    for curve in list(bpy.data.curves):
        bpy.data.curves.remove(curve)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)

    scene.render.engine = "BLENDER_EEVEE"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.1  # 1 BU = 100 mm

    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    world = scene.world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.05, 0.06, 1.0)
        bg.inputs[1].default_value = 0.9


def make_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_smooth(obj, smooth=True):
    if obj.type != "MESH" or not obj.data:
        return
    for poly in obj.data.polygons:
        poly.use_smooth = smooth


def add_bevel_mod(obj, width=0.008, segments=2):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(32)
    return mod


def make_mat(name, color, metallic=0.0, roughness=0.45, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_iridescent_mat(name):
    """Metallic cyan-violet-magenta holographic shader for the MSI Gaming Dragon emblem."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.18

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.45, 0.85, 0.98, 1.0)
    elems[1].position = 0.55
    elems[1].color = (0.80, 0.65, 0.98, 1.0)
    e2 = ramp.color_ramp.elements.new(0.92)
    e2.color = (0.98, 0.55, 0.82, 1.0)

    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.08
    return mat


def create_box(name, size, loc, mat, col, rot=(0, 0, 0), bevel=0.0):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    if bevel > 0:
        add_bevel_mod(obj, width=bevel, segments=2)
    return obj


def create_cyl(name, radius, depth, loc, mat, col, rot=(0, 0, 0), segs=32, smooth=True):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def add_text_mesh(col, name, text, size, location, rotation, mat, extrude=0.0018, align_x="CENTER"):
    """Creates crisp 3D mesh text directly from Blender FONT curves (safe for glTF export)."""
    curve = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    curve.body = text
    curve.size = size
    curve.align_x = align_x
    curve.align_y = "CENTER"
    curve.extrude = extrude
    curve.resolution_u = 4

    font_path = r"C:\Windows\Fonts\segoeuib.ttf"
    if os.path.exists(font_path):
        try:
            curve.font = bpy.data.fonts.load(font_path, check_existing=True)
        except Exception:
            pass

    tmp_obj = bpy.data.objects.new(f"{name}_Tmp", curve)
    col.objects.link(tmp_obj)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj)
    mesh.name = name
    col.objects.unlink(tmp_obj)
    bpy.data.objects.remove(tmp_obj)
    bpy.data.curves.remove(curve)

    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    obj.data.materials.append(mat)
    return obj


def load_dragon_alpha_mask():
    """Extracts a clean anti-aliased alpha mask from the reference MSI Dragon PNG (strips checkerboard)."""
    src = bpy.data.images.load(DRAGON_REF, check_existing=False)
    w, h = src.size
    px = np.empty(w * h * 4, dtype=np.float32)
    src.pixels.foreach_get(px)
    bpy.data.images.remove(src)

    rgba = px.reshape((h, w, 4))
    # 2x box downsample -> ~450x503 for crisp edges & compact GLB size
    h2, w2 = (h // 2) * 2, (w // 2) * 2
    rgba = rgba[:h2, :w2].reshape((h2 // 2, 2, w2 // 2, 2, 4)).mean(axis=(1, 3))
    lum = 0.299 * rgba[:, :, 0] + 0.587 * rgba[:, :, 1] + 0.114 * rgba[:, :, 2]
    alpha = np.clip((0.55 - lum) / 0.35, 0.0, 1.0).astype(np.float32)
    return alpha


def make_dragon_decal_mat(name, alpha_2d, color_fn, metallic=0.5, roughness=0.25, emission_strength=0.0):
    """Creates a packed RGBA Image Texture material with the exact MSI Dragon silhouette."""
    h, w = alpha_2d.shape
    v = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    u = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    r, g, b = color_fn(u, v)

    out = np.empty((h, w, 4), dtype=np.float32)
    out[:, :, 0] = np.clip(r, 0.0, 1.0)
    out[:, :, 1] = np.clip(g, 0.0, 1.0)
    out[:, :, 2] = np.clip(b, 0.0, 1.0)
    out[:, :, 3] = alpha_2d

    img = bpy.data.images.new(f"{name}_Tex", width=w, height=h, alpha=True)
    img.pixels.foreach_set(out.ravel())
    img.pack()

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()

    out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission_strength > 0.0:
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    return mat


def create_dragon_emblem(name, radius, thickness, loc, rot, mat, col, aspect=0.894):
    """Creates a UV-mapped MSI Gaming Dragon decal quad using the reference silhouette texture."""
    hw = radius * aspect
    hh = radius
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v0 = bm.verts.new((-hw, -hh, 0.0))
    v1 = bm.verts.new((hw, -hh, 0.0))
    v2 = bm.verts.new((hw, hh, 0.0))
    v3 = bm.verts.new((-hw, hh, 0.0))
    face = bm.faces.new((v0, v1, v2, v3))
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()

    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    return obj


def create_shield_emblem(name, width, height, thickness, loc, rot, mat_border, mat_bg, mat_dragon, col):
    """Creates the chamfered glowing MSI Dragon Shield on the +X front corner."""
    hw, hh = width * 0.5, height * 0.5
    pts = [
        (0.0, hh), (hw, hh * 0.52), (hw * 0.86, -hh * 0.36),
        (0.0, -hh), (-hw * 0.86, -hh * 0.36), (-hw, hh * 0.52),
    ]
    mesh_o = bpy.data.meshes.new(f"{name}_Border")
    obj_o = bpy.data.objects.new(f"{name}_Border", mesh_o)
    link_obj(obj_o, col)
    bm = bmesh.new()
    v = [bm.verts.new((px, py, 0.0)) for px, py in pts]
    f = bm.faces.new(v)
    bmesh.ops.solidify(bm, geom=[f], thickness=thickness)
    bm.to_mesh(mesh_o)
    bm.free()
    obj_o.location = Vector(loc)
    obj_o.rotation_euler = Euler(rot, "XYZ")
    obj_o.data.materials.append(mat_border)

    rot_m = Euler(rot, "XYZ").to_matrix()
    norm_off = rot_m @ Vector((0.0, 0.0, thickness + 0.002))
    mesh_i = bpy.data.meshes.new(f"{name}_Inner")
    obj_i = bpy.data.objects.new(f"{name}_Inner", mesh_i)
    link_obj(obj_i, col)
    bm = bmesh.new()
    vi = [bm.verts.new((px * 0.82, py * 0.82, 0.0)) for px, py in pts]
    fi = bm.faces.new(vi)
    bmesh.ops.solidify(bm, geom=[fi], thickness=0.004)
    bm.to_mesh(mesh_i)
    bm.free()
    obj_i.location = Vector(loc) + norm_off
    obj_i.rotation_euler = Euler(rot, "XYZ")
    obj_i.data.materials.append(mat_bg)

    dr_off = rot_m @ Vector((0.0, 0.0, thickness + 0.008))
    create_dragon_emblem(f"{name}_Dragon", width * 0.38, 0.004, Vector(loc) + dr_off, rot, mat_dragon, col)


# ---------------------------------------------------------------------------
# Materials Library
# ---------------------------------------------------------------------------
def build_materials():
    m = {}
    dragon_alpha = load_dragon_alpha_mask()

    m["shroud_gunmetal"] = make_mat("GPU_Shroud_Gunmetal", (0.15, 0.16, 0.18), metallic=0.52, roughness=0.40)
    m["shroud_dark"] = make_mat("GPU_Shroud_Dark", (0.055, 0.06, 0.07), metallic=0.28, roughness=0.46)
    m["shroud_smoked"] = make_mat("GPU_Shroud_Smoked", (0.032, 0.036, 0.044), metallic=0.18, roughness=0.14)
    m["backplate_brushed"] = make_mat("GPU_Backplate_Brushed", (0.11, 0.115, 0.125), metallic=0.78, roughness=0.34)
    m["backplate_matte"] = make_mat("GPU_Backplate_Matte", (0.055, 0.058, 0.065), metallic=0.68, roughness=0.42)
    m["dragon_holo"] = make_dragon_decal_mat(
        "GPU_Dragon_Holo",
        dragon_alpha,
        lambda u, v: (
            0.78 + 0.20 * np.sin((u * 1.1 + v * 0.7) * math.pi),
            0.74 + 0.22 * np.cos((u * 0.8 - v * 0.9) * math.pi),
            0.84 + 0.15 * np.sin((v * 1.3 - u * 0.6) * math.pi),
        ),
        metallic=0.82,
        roughness=0.14,
        emission_strength=0.45,
    )
    m["dragon_glow"] = make_dragon_decal_mat(
        "GPU_Dragon_Glow",
        dragon_alpha,
        lambda u, v: (np.full_like(u + v, 0.94), np.full_like(u + v, 0.96), np.full_like(u + v, 1.0)),
        metallic=0.0,
        roughness=0.18,
        emission_strength=3.0,
    )
    m["dragon_hub_dark"] = make_dragon_decal_mat(
        "GPU_Dragon_Hub_Dark",
        dragon_alpha,
        lambda u, v: (np.full_like(u + v, 0.045), np.full_like(u + v, 0.05), np.full_like(u + v, 0.06)),
        metallic=0.35,
        roughness=0.25,
    )
    m["dragon_hub_cyan"] = make_dragon_decal_mat(
        "GPU_Dragon_Hub_Cyan",
        dragon_alpha,
        lambda u, v: (
            0.34 + 0.24 * (u + v) * 0.5,
            0.76 - 0.12 * v,
            0.96,
        ),
        metallic=0.72,
        roughness=0.20,
        emission_strength=0.30,
    )
    m["fan_blade"] = make_mat("GPU_Fan_Blade", (0.042, 0.045, 0.052), metallic=0.14, roughness=0.30)
    m["fan_ring"] = make_mat("GPU_Fan_Ring", (0.09, 0.095, 0.105), metallic=0.60, roughness=0.25)
    m["hub_silver"] = make_mat("GPU_Hub_Silver", (0.78, 0.80, 0.84), metallic=0.82, roughness=0.24)
    m["hub_black"] = make_mat("GPU_Hub_Black", (0.035, 0.038, 0.045), metallic=0.35, roughness=0.25)
    m["hub_cyan"] = make_mat("GPU_Hub_Cyan", (0.38, 0.78, 0.96), metallic=0.65, roughness=0.22)
    m["heatsink_fin"] = make_mat("GPU_Heatsink_Fin", (0.50, 0.52, 0.56), metallic=0.90, roughness=0.28)
    m["heatpipe"] = make_mat("GPU_Heatpipe_Nickel", (0.74, 0.76, 0.80), metallic=0.95, roughness=0.18)
    m["pcb"] = make_mat("GPU_PCB_Black", (0.022, 0.025, 0.030), metallic=0.08, roughness=0.52)
    m["gold"] = make_mat("GPU_Gold_Contacts", (0.88, 0.68, 0.20), metallic=0.95, roughness=0.22)
    m["steel"] = make_mat("GPU_IO_Steel", (0.76, 0.78, 0.82), metallic=0.92, roughness=0.24)
    m["screw"] = make_mat("GPU_Screw_Chrome", (0.70, 0.72, 0.76), metallic=0.92, roughness=0.20)
    m["port_cavity"] = make_mat("GPU_Port_Cavity", (0.012, 0.012, 0.015), metallic=0.10, roughness=0.68)
    m["port_plastic"] = make_mat("GPU_Port_Plastic", (0.028, 0.030, 0.036), metallic=0.05, roughness=0.45)
    m["white_print"] = make_mat("GPU_White_Print", (0.92, 0.93, 0.96), metallic=0.05, roughness=0.30)
    m["white_glow"] = make_mat(
        "GPU_White_Glow",
        (0.92, 0.94, 1.0),
        metallic=0.0,
        roughness=0.20,
        emission=(0.85, 0.90, 1.0),
        emission_strength=2.4,
    )
    m["rgb_slash"] = make_mat(
        "GPU_RGB_Slash",
        (0.55, 0.62, 1.0),
        metallic=0.0,
        roughness=0.18,
        emission=(0.50, 0.45, 1.0),
        emission_strength=3.6,
    )
    m["rgb_violet"] = make_mat(
        "GPU_RGB_Violet",
        (0.68, 0.48, 1.0),
        metallic=0.0,
        roughness=0.18,
        emission=(0.68, 0.45, 1.0),
        emission_strength=3.4,
    )
    return m


# ---------------------------------------------------------------------------
# Sub-Assembly Builders
# ---------------------------------------------------------------------------
def build_pcb_and_pcie(mats, col):
    """Internal shortened black PCB (X = -1.66 .. +0.30) + PCIe 5.0 x16 gold edge fingers."""
    create_box("GPU_PCB", (1.96, 1.24, 0.022), (-0.68, 0.04, 0.175), mats["pcb"], col)

    create_box("GPU_PCIe_Tab_Short", (0.14, 0.11, 0.018), (-1.24, 0.70, 0.175), mats["pcb"], col)
    create_box("GPU_PCIe_Tab_Long", (0.76, 0.11, 0.018), (-0.75, 0.70, 0.175), mats["pcb"], col)
    create_box("GPU_PCIe_LatchHook", (0.11, 0.085, 0.018), (-0.28, 0.685, 0.175), mats["pcb"], col)

    for z_off in (-0.010, 0.010):
        create_box(f"GPU_PCIe_Gold_S_{z_off:+.2f}", (0.12, 0.068, 0.003), (-1.24, 0.715, 0.175 + z_off), mats["gold"], col)
        create_box(f"GPU_PCIe_Gold_L_{z_off:+.2f}", (0.73, 0.068, 0.003), (-0.75, 0.715, 0.175 + z_off), mats["gold"], col)

    create_box("GPU_BIOS_Switch_Base", (0.085, 0.055, 0.032), (-0.18, -0.59, 0.205), mats["port_plastic"], col)
    create_box("GPU_BIOS_Switch_Knob", (0.022, 0.035, 0.028), (-0.165, -0.615, 0.215), mats["steel"], col)


def build_12v2x6_connector(mats, col):
    """High-precision recessed 16-pin 12V-2x6 power connector facing -Y (tempered glass side)."""
    cx, cy, cz = -0.02, -0.60, 0.115
    create_box("GPU_12V2x6_Top", (0.21, 0.13, 0.016), (cx, cy, cz + 0.052), mats["port_plastic"], col)
    create_box("GPU_12V2x6_Bot", (0.21, 0.13, 0.016), (cx, cy, cz - 0.052), mats["port_plastic"], col)
    create_box("GPU_12V2x6_Left", (0.016, 0.13, 0.12), (cx - 0.097, cy, cz), mats["port_plastic"], col)
    create_box("GPU_12V2x6_Right", (0.016, 0.13, 0.12), (cx + 0.097, cy, cz), mats["port_plastic"], col)
    create_box("GPU_12V2x6_Back", (0.20, 0.02, 0.11), (cx, cy + 0.055, cz), mats["port_cavity"], col)
    create_box("GPU_12V2x6_Latch", (0.065, 0.04, 0.016), (cx, cy - 0.035, cz + 0.064), mats["port_plastic"], col)

    bm = bmesh.new()
    for col_i in range(6):
        px = cx - 0.070 + col_i * 0.028
        for row_i in range(2):
            pz = cz - 0.018 + row_i * 0.030
            res = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=Vector((0.009, 0.085, 0.009)), verts=res["verts"])
            bmesh.ops.translate(bm, vec=Vector((px, cy - 0.005, pz)), verts=res["verts"])
    for s_i in range(4):
        px = cx - 0.036 + s_i * 0.024
        res = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((0.005, 0.075, 0.005)), verts=res["verts"])
        bmesh.ops.translate(bm, vec=Vector((px, cy - 0.002, cz + 0.034)), verts=res["verts"])

    mesh = bpy.data.meshes.new("GPU_12V2x6_Pins")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("GPU_12V2x6_Pins", mesh)
    link_obj(obj, col)
    obj.data.materials.append(mats["gold"])


def build_heatsink_and_heatpipes(mats, col):
    """Dense vertical aluminum fin array + 5 nickel-plated copper heatpipes."""
    bm_fins = bmesh.new()
    num_fins = 76
    x_start, x_end = -1.60, 1.56
    for i in range(num_fins):
        fx = x_start + (x_end - x_start) * (i / (num_fins - 1))
        if -0.18 <= fx <= 0.14:
            y_len, y_ctr = 1.02, 0.11
        else:
            y_len, y_ctr = 1.24, 0.00
        if fx > 0.30:
            z_h, z_ctr = 0.33, 0.035
        else:
            z_h, z_ctr = 0.25, 0.00
        res = bmesh.ops.create_cube(bm_fins, size=1.0)
        bmesh.ops.scale(bm_fins, vec=Vector((0.011, y_len, z_h)), verts=res["verts"])
        bmesh.ops.translate(bm_fins, vec=Vector((fx, y_ctr, z_ctr)), verts=res["verts"])

    mesh_fins = bpy.data.meshes.new("GPU_Heatsink_Fins")
    bm_fins.to_mesh(mesh_fins)
    bm_fins.free()
    obj_fins = bpy.data.objects.new("GPU_Heatsink_Fins", mesh_fins)
    link_obj(obj_fins, col)
    obj_fins.data.materials.append(mats["heatsink_fin"])

    pipe_positions = [(-0.34, 0.02), (-0.12, 0.06), (0.10, 0.03), (0.32, 0.07), (0.46, 0.01)]
    for idx, (py, pz) in enumerate(pipe_positions):
        create_cyl(
            f"GPU_Heatpipe_{idx+1}",
            radius=0.030,
            depth=3.14,
            loc=(-0.02, py, pz),
            mat=mats["heatpipe"],
            col=col,
            rot=(0, math.pi / 2, 0),
            segs=16,
        )


def build_backplate(mats, col):
    """Top (+Z) two-tone diagonal backplate, GEFORCE RTX, Dual BIOS notch, and chamfered flow-through vent."""
    bp_z = 0.232
    bp_t = 0.030
    z_top = bp_z + bp_t * 0.5 + 0.0015

    # Matte aluminum left body + perimeter rails around flow-through cutout
    create_box("GPU_Backplate_Base", (2.03, GPU_W, bp_t), (-0.675, 0.0, bp_z), mats["backplate_matte"], col, bevel=0.005)
    create_box("GPU_BP_Rail_Top", (1.35, 0.15, bp_t), (1.015, 0.625, bp_z), mats["backplate_matte"], col, bevel=0.004)
    create_box("GPU_BP_Rail_Bot", (1.35, 0.15, bp_t), (1.015, -0.625, bp_z), mats["backplate_matte"], col, bevel=0.004)
    create_box("GPU_BP_Rail_Right", (0.17, GPU_W, bp_t), (1.605, 0.0, bp_z), mats["backplate_matte"], col, bevel=0.004)

    # Top-left beveled corner gusset of flow-through cutout (matches _04.png)
    mesh_gus = bpy.data.meshes.new("GPU_BP_Cutout_Gusset")
    obj_gus = bpy.data.objects.new("GPU_BP_Cutout_Gusset", mesh_gus)
    link_obj(obj_gus, col)
    bm = bmesh.new()
    gus_pts = [
        (0.33, 0.56, bp_z - bp_t * 0.5),
        (0.68, 0.56, bp_z - bp_t * 0.5),
        (0.33, 0.34, bp_z - bp_t * 0.5),
    ]
    gverts = [bm.verts.new(p) for p in gus_pts]
    gface = bm.faces.new(gverts)
    bmesh.ops.solidify(bm, geom=[gface], thickness=bp_t)
    bm.to_mesh(mesh_gus)
    bm.free()
    obj_gus.data.materials.append(mats["backplate_matte"])

    # Full-width diagonal brushed aluminum lower-left panel cutting across cutout lower-left (exact _04.png)
    mesh_tri = bpy.data.meshes.new("GPU_Backplate_BrushedSplit")
    obj_tri = bpy.data.objects.new("GPU_Backplate_BrushedSplit", mesh_tri)
    link_obj(obj_tri, col)
    bm = bmesh.new()
    tri_pts = [
        (-1.685, -0.695, z_top),
        (1.080, -0.695, z_top),
        (-1.180, 0.695, z_top),
        (-1.685, 0.695, z_top),
    ]
    v = [bm.verts.new(p) for p in tri_pts]
    f = bm.faces.new(v)
    bmesh.ops.solidify(bm, geom=[f], thickness=0.004)
    bm.to_mesh(mesh_tri)
    bm.free()
    obj_tri.data.materials.append(mats["backplate_brushed"])

    # 3 diagonal flow-through ribs angled bottom-left -> top-right (+32 deg, clipped cleanly inside cutout)
    for idx, (sx, sy, slen) in enumerate([
        (0.76, 0.24, 0.72),
        (1.02, 0.04, 1.02),
        (1.26, -0.22, 0.62),
    ]):
        create_box(
            f"GPU_BP_FlowStrut_{idx+1}",
            (slen, 0.052, 0.022),
            (sx, sy, bp_z + 0.002),
            mats["backplate_matte"],
            col,
            rot=(0, 0, math.radians(32)),
        )

    # Dual BIOS recessed edge notch exposing the toggle switch
    create_box("GPU_BP_BIOS_Notch", (0.10, 0.055, bp_t + 0.008), (-0.175, -0.675, bp_z + 0.001), mats["port_cavity"], col)

    create_dragon_emblem(
        "GPU_BP_Dragon_Holo",
        radius=0.49,
        thickness=0.008,
        loc=(1.02, -0.05, bp_z + bp_t * 0.5 + 0.007),
        rot=(0.0, 0.0, 0.0),
        mat=mats["dragon_holo"],
        col=col,
    )

    add_text_mesh(
        col,
        "GPU_BP_Text_GeForce",
        "GEFORCE RTX",
        0.115,
        (-1.02, -0.52, bp_z + bp_t * 0.5 + 0.005),
        (0.0, 0.0, 0.0),
        mats["white_print"],
    )
    add_text_mesh(
        col,
        "GPU_BP_Text_Silent",
        "SILENT",
        0.028,
        (-0.20, -0.49, bp_z + bp_t * 0.5 + 0.005),
        (0.0, 0.0, math.pi / 2),
        mats["white_print"],
    )
    add_text_mesh(
        col,
        "GPU_BP_Text_Gaming",
        "GAMING",
        0.028,
        (-0.15, -0.49, bp_z + bp_t * 0.5 + 0.005),
        (0.0, 0.0, math.pi / 2),
        mats["white_print"],
    )

    screw_coords = [
        (-1.60, 0.60), (-1.60, -0.60),
        (-0.26, -0.60), (0.04, 0.60),
        (1.60, 0.60), (1.60, -0.60),
    ]
    for i, (sx, sy) in enumerate(screw_coords):
        create_cyl(f"GPU_BP_Screw_{i+1}", 0.026, 0.012, (sx, sy, bp_z + bp_t * 0.5 + 0.004), mats["screw"], col, segs=12, smooth=False)


def build_stormforce_fan(idx, cx, mats, col):
    """Builds one 96 mm 7-blade STORMFORCE ringed fan facing -Z."""
    fz = -0.185
    r_hub = 0.145
    segs = 48

    mesh_ring = bpy.data.meshes.new(f"GPU_Fan{idx}_BezelRing")
    obj_ring = bpy.data.objects.new(f"GPU_Fan{idx}_BezelRing", mesh_ring)
    link_obj(obj_ring, col)
    bm = bmesh.new()
    r_in, r_out, h = 0.468, 0.495, 0.045
    v_bi, v_bo, v_ti, v_to = [], [], [], []
    for s in range(segs):
        a = 2.0 * math.pi * s / segs
        ca, sa = math.cos(a), math.sin(a)
        v_bi.append(bm.verts.new((cx + ca * r_in, sa * r_in, fz - h * 0.5)))
        v_bo.append(bm.verts.new((cx + ca * r_out, sa * r_out, fz - h * 0.5)))
        v_ti.append(bm.verts.new((cx + ca * r_in, sa * r_in, fz + h * 0.5)))
        v_to.append(bm.verts.new((cx + ca * r_out, sa * r_out, fz + h * 0.5)))
    for s in range(segs):
        ns = (s + 1) % segs
        bm.faces.new((v_bi[s], v_bo[s], v_bo[ns], v_bi[ns]))
        bm.faces.new((v_to[s], v_ti[s], v_ti[ns], v_to[ns]))
        bm.faces.new((v_bo[s], v_to[s], v_to[ns], v_bo[ns]))
        bm.faces.new((v_ti[s], v_bi[s], v_bi[ns], v_ti[ns]))
    bm.to_mesh(mesh_ring)
    bm.free()
    obj_ring.data.materials.append(mats["fan_ring"])
    set_smooth(obj_ring, True)

    # Parent rotor pivot at exact fan shaft (cx, 0, fz) so ring, blades, hub, and emblem spin in place
    rotor_pivot = bpy.data.objects.new(f"GPU_Fan{idx}_Rotor", None)
    rotor_pivot.location = (cx, 0.0, fz)
    link_obj(rotor_pivot, col)

    mesh_br = bpy.data.meshes.new(f"GPU_Fan{idx}_BladeRing")
    obj_br = bpy.data.objects.new(f"GPU_Fan{idx}_BladeRing", mesh_br)
    link_obj(obj_br, col)
    obj_br.parent = rotor_pivot
    bm = bmesh.new()
    r1, r2, bh = 0.440, 0.460, 0.036
    vb1, vb2, vt1, vt2 = [], [], [], []
    for s in range(segs):
        a = 2.0 * math.pi * s / segs
        ca, sa = math.cos(a), math.sin(a)
        vb1.append(bm.verts.new((ca * r1, sa * r1, -bh * 0.5)))
        vb2.append(bm.verts.new((ca * r2, sa * r2, -bh * 0.5)))
        vt1.append(bm.verts.new((ca * r1, sa * r1, +bh * 0.5)))
        vt2.append(bm.verts.new((ca * r2, sa * r2, +bh * 0.5)))
    for s in range(segs):
        ns = (s + 1) % segs
        bm.faces.new((vb1[s], vb2[s], vb2[ns], vb1[ns]))
        bm.faces.new((vt2[s], vt1[s], vt1[ns], vt2[ns]))
        bm.faces.new((vb2[s], vt2[s], vt2[ns], vb2[ns]))
        bm.faces.new((vt1[s], vb1[s], vb1[ns], vt1[ns]))
    bm.to_mesh(mesh_br)
    bm.free()
    obj_br.data.materials.append(mats["fan_blade"])
    set_smooth(obj_br, True)

    mesh_bl = bpy.data.meshes.new(f"GPU_Fan{idx}_Blades")
    obj_bl = bpy.data.objects.new(f"GPU_Fan{idx}_Blades", mesh_bl)
    link_obj(obj_bl, col)
    obj_bl.parent = rotor_pivot
    bm = bmesh.new()
    n_blades, r_steps = 7, 6
    for b in range(n_blades):
        base_a = 2.0 * math.pi * b / n_blades
        prev_le = prev_te = None
        for step in range(r_steps + 1):
            t = step / r_steps
            rad = r_hub + (r1 - r_hub) * t
            sweep = 0.55 * (t ** 1.35)
            chord_ang = 0.44 - 0.10 * t
            a_le = base_a + sweep - chord_ang * 0.5
            a_te = base_a + sweep + chord_ang * 0.5
            z_le = -0.022 * (0.6 + 0.4 * t)
            z_te = +0.022 * (0.6 + 0.4 * t)
            v_le = bm.verts.new((math.cos(a_le) * rad, math.sin(a_le) * rad, z_le))
            v_te = bm.verts.new((math.cos(a_te) * rad, math.sin(a_te) * rad, z_te))
            if prev_le is not None:
                bm.faces.new((prev_le, v_le, v_te, prev_te))
            prev_le, prev_te = v_le, v_te
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.009)
    bm.to_mesh(mesh_bl)
    bm.free()
    obj_bl.data.materials.append(mats["fan_blade"])
    set_smooth(obj_bl, True)

    hub_mat = mats["hub_silver"] if idx == 2 else mats["hub_black"]
    dr_mat = mats["dragon_hub_dark"] if idx == 2 else mats["dragon_hub_cyan"]
    hub_obj = create_cyl(f"GPU_Fan{idx}_Hub", r_hub, 0.055, (0.0, 0.0, 0.0), mats["fan_blade"], col, segs=32)
    hub_obj.parent = rotor_pivot
    cap_obj = create_cyl(f"GPU_Fan{idx}_BadgeCap", r_hub * 0.86, 0.008, (0.0, 0.0, -0.029), hub_mat, col, segs=32)
    cap_obj.parent = rotor_pivot
    dr_obj = create_dragon_emblem(
        f"GPU_Fan{idx}_BadgeDragon",
        radius=r_hub * 0.72,
        thickness=0.004,
        loc=(0.0, 0.0, -0.036),
        rot=(math.pi, 0.0, 0.0),
        mat=dr_mat,
        col=col,
    )
    dr_obj.parent = rotor_pivot


def build_fan_shroud_and_edges(mats, col):
    """Gunmetal sculpted shroud, smoked diagonal accents, 3+3 RGB claw slashes, TG edge & front Dragon Shield."""
    sh_z, sh_h = -0.195, 0.085
    create_box("GPU_Shroud_Rail_Glass", (GPU_L - 0.08, 0.24, sh_h), (-0.02, -0.58, sh_z), mats["shroud_gunmetal"], col, bevel=0.010)
    create_box("GPU_Shroud_Rail_Mobo", (GPU_L - 0.08, 0.24, sh_h), (-0.02, 0.58, sh_z), mats["shroud_gunmetal"], col, bevel=0.010)
    create_box("GPU_Shroud_End_Left", (0.19, GPU_W, sh_h), (-1.595, 0.0, sh_z), mats["shroud_gunmetal"], col, bevel=0.010)
    create_box("GPU_Shroud_End_Right", (0.24, GPU_W - 0.04, sh_h), (1.55, 0.0, sh_z), mats["shroud_gunmetal"], col, bevel=0.012)
    create_box("GPU_Shroud_Bridge_12", (0.12, GPU_W - 0.04, sh_h * 0.85), (-0.515, 0.0, sh_z + 0.006), mats["shroud_dark"], col, bevel=0.006)
    create_box("GPU_Shroud_Bridge_23", (0.12, GPU_W - 0.04, sh_h * 0.85), (0.515, 0.0, sh_z + 0.006), mats["shroud_dark"], col, bevel=0.006)

    create_box("GPU_Shroud_Smoked_Top", (1.48, 0.23, 0.030), (0.06, -0.575, -0.232), mats["shroud_smoked"], col, bevel=0.006)
    create_box("GPU_Shroud_Smoked_Bot", (1.48, 0.23, 0.030), (-0.06, 0.575, -0.232), mats["shroud_smoked"], col, bevel=0.006)

    for i in range(3):
        sl_mat = mats["rgb_slash"] if i != 1 else mats["rgb_violet"]
        create_box(
            f"GPU_RGB_Slash_Top_{i+1}",
            (0.055, 0.26, 0.018),
            (0.32 + i * 0.115, -0.575, -0.244),
            sl_mat,
            col,
            rot=(0, 0, math.radians(-42)),
        )
        create_box(
            f"GPU_RGB_Slash_Bot_{i+1}",
            (0.055, 0.26, 0.018),
            (-0.55 + i * 0.115, 0.575, -0.244),
            sl_mat,
            col,
            rot=(0, 0, math.radians(-42)),
        )

    for idx, cx in enumerate([-1.03, 0.0, 1.03], start=1):
        build_stormforce_fan(idx, cx, mats, col)

    # Tempered-Glass Edge (-Y face)
    create_box("GPU_Edge_TopLip_Right", (1.30, 0.048, 0.150), (0.72, -0.682, 0.145), mats["shroud_dark"], col, bevel=0.006)
    add_text_mesh(
        col,
        "GPU_Edge_Text_GeForce",
        "GEFORCE RTX",
        0.138,
        (0.68, -0.710, 0.142),
        (math.pi / 2, 0.0, 0.0),
        mats["white_print"],
    )

    create_box("GPU_Edge_TopLip_Left", (1.42, 0.045, 0.085), (-0.95, -0.682, 0.175), mats["shroud_dark"], col, bevel=0.005)

    create_box("GPU_Edge_MSI_Bar", (1.34, 0.055, 0.145), (-0.64, -0.682, -0.145), mats["shroud_smoked"], col, bevel=0.006)
    create_dragon_emblem(
        "GPU_Edge_MSI_Dragon",
        radius=0.058,
        thickness=0.005,
        loc=(-1.12, -0.713, -0.145),
        rot=(math.pi / 2, 0.0, 0.0),
        mat=mats["dragon_glow"],
        col=col,
    )
    add_text_mesh(
        col,
        "GPU_Edge_Text_MSI",
        "msi",
        0.105,
        (-0.88, -0.712, -0.148),
        (math.pi / 2, 0.0, 0.0),
        mats["white_glow"],
    )
    for i in range(3):
        create_box(
            f"GPU_Edge_RGB_Slash_{i+1}",
            (0.056, 0.016, 0.072),
            (-0.36 + i * 0.115, -0.712, -0.165),
            mats["rgb_slash"] if i < 2 else mats["rgb_violet"],
            col,
            rot=(0.0, math.radians(-12), 0.0),
        )

    create_box("GPU_Edge_LowerRight", (0.76, 0.055, 0.145), (1.06, -0.680, -0.145), mats["shroud_gunmetal"], col, bevel=0.008)

    # Front End (+X face) + 45-degree Chamfered Corner with Glowing MSI Dragon Shield (matches _03.png)
    create_box("GPU_Front_EndPlate", (0.06, 1.12, 0.44), (1.655, 0.12, 0.0), mats["shroud_gunmetal"], col, bevel=0.010)
    create_box(
        "GPU_Front_CornerChamfer",
        (0.36, 0.06, 0.44),
        (1.545, -0.555, 0.0),
        mats["shroud_gunmetal"],
        col,
        rot=(0.0, 0.0, math.radians(45)),
        bevel=0.008,
    )
    create_box("GPU_Front_Bracket", (0.025, 0.58, 0.13), (1.682, 0.28, 0.12), mats["shroud_dark"], col, bevel=0.004)
    for idx, hy in enumerate([0.12, 0.44]):
        create_cyl(f"GPU_Front_MountHole_{idx+1}", 0.024, 0.032, (1.685, hy, 0.12), mats["port_cavity"], col, rot=(0, math.pi / 2, 0), segs=16)

    create_shield_emblem(
        "GPU_Front_Shield",
        width=0.21,
        height=0.26,
        thickness=0.012,
        loc=(1.572, -0.582, -0.01),
        rot=(math.pi / 2, 0.0, math.radians(45)),
        mat_border=mats["rgb_violet"],
        mat_bg=mats["shroud_smoked"],
        mat_dragon=mats["dragon_glow"],
        col=col,
    )


def create_io_port(name, shape, py, pz, pw, ph, bx, mats, col):
    """Builds a true-profile HDMI (symmetric 2-chamfer trapezoid) or DisplayPort (asymmetric 1-chamfer D-shape) port."""
    def profile_pts(w, h, cham):
        hw, hh = w * 0.5, h * 0.5
        if shape == "HDMI":
            # Both +Z (backplate-side) corners chamfered 45 deg
            return [
                (-hw, -hh), (hw, -hh),
                (hw, hh - cham), (hw - cham, hh),
                (-hw + cham, hh), (-hw, hh - cham),
            ]
        # DisplayPort: 3 square corners, only (-Y, +Z) corner chamfered 45 deg (matches _05.png)
        return [
            (-hw, -hh), (hw, -hh), (hw, hh),
            (-hw + cham, hh), (-hw, hh - cham),
        ]

    def make_extruded(obj_name, pts_yz, x_start, depth, mat):
        mesh = bpy.data.meshes.new(obj_name)
        obj = bpy.data.objects.new(obj_name, mesh)
        link_obj(obj, col)
        bm = bmesh.new()
        v_front = [bm.verts.new((x_start, py + y, pz + z)) for y, z in pts_yz]
        v_back = [bm.verts.new((x_start + depth, py + y, pz + z)) for y, z in pts_yz]
        n = len(pts_yz)
        bm.faces.new(v_front)
        bm.faces.new(list(reversed(v_back)))
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((v_front[i], v_front[ni], v_back[ni], v_back[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mesh)
        bm.free()
        obj.data.materials.append(mat)
        return obj

    cham_out = 0.017 if shape == "HDMI" else 0.015
    cham_in = 0.013 if shape == "HDMI" else 0.012
    # Outer steel shell proud of I/O plate, recessed dark cavity, and visible inner contact tongue
    make_extruded(f"GPU_Port_{name}_Shell", profile_pts(pw, ph, cham_out), bx - 0.014, 0.032, mats["steel"])
    make_extruded(f"GPU_Port_{name}_Cavity", profile_pts(pw - 0.020, ph - 0.016, cham_in), bx - 0.0148, 0.028, mats["port_cavity"])
    tongue_z = pz + (0.001 if shape == "HDMI" else -0.006)
    create_box(f"GPU_Port_{name}_Tongue", (0.006, pw - 0.044, 0.010), (bx - 0.0155, py, tongue_z), mats["port_plastic"], col)
    create_box(f"GPU_Port_{name}_Pins", (0.004, pw - 0.052, 0.004), (bx - 0.0165, py, tongue_z + 0.004), mats["gold"], col)


def build_rear_io_bracket(mats, col):
    """Exact 2-slot brushed stainless rear I/O bracket (-X) with HDMI + 3x DP 2.1b & 5-rib shroud overhang."""
    bx = -1.695
    create_box("GPU_IO_Plate_Ports", (0.018, 1.12, 0.135), (bx, 0.14, 0.165), mats["steel"], col)
    create_box("GPU_IO_Plate_BotRail", (0.018, 1.12, 0.048), (bx, 0.14, -0.095), mats["steel"], col)
    create_box("GPU_IO_Plate_PostGlass", (0.018, 0.085, 0.34), (bx, -0.38, 0.055), mats["steel"], col)
    create_box("GPU_IO_Plate_PostMobo", (0.018, 0.11, 0.34), (bx, 0.645, 0.055), mats["steel"], col)

    strut_specs = [
        ((bx, -0.12, 0.00), math.radians(38), 0.24),
        ((bx, 0.14, 0.00), math.radians(-42), 0.24),
        ((bx, 0.38, 0.01), math.radians(40), 0.22),
        ((bx, 0.10, 0.01), 0.0, 0.86),
    ]
    for i, (loc, ang, length) in enumerate(strut_specs):
        create_box(f"GPU_IO_VentStrut_{i+1}", (0.018, length, 0.026), loc, mats["steel"], col, rot=(ang, 0, 0))

    # Two-prong V-notched 2-slot mounting tab (+Y) matching _05.png
    create_box("GPU_IO_MountTab_Top", (0.018, 0.20, 0.125), (bx, 0.78, 0.175), mats["steel"], col)
    create_box("GPU_IO_MountTab_Bot", (0.018, 0.20, 0.125), (bx, 0.78, -0.055), mats["steel"], col)
    create_box("GPU_IO_MountTab_Bridge", (0.018, 0.10, 0.355), (bx, 0.71, 0.06), mats["steel"], col)
    create_box("GPU_IO_MountFlange", (0.11, 0.022, 0.355), (bx + 0.048, 0.87, 0.06), mats["steel"], col)

    create_cyl("GPU_IO_Screw_1", 0.026, 0.012, (bx - 0.008, -0.36, -0.02), mats["screw"], col, rot=(0, math.pi / 2, 0), segs=14)
    create_cyl("GPU_IO_Screw_2", 0.026, 0.012, (bx - 0.008, 0.56, -0.02), mats["screw"], col, rot=(0, math.pi / 2, 0), segs=14)

    create_box("GPU_IO_Overhang_Block", (0.04, 0.28, 0.38), (-1.675, -0.56, 0.02), mats["shroud_gunmetal"], col, bevel=0.005)
    for r_i in range(5):
        create_box(
            f"GPU_IO_Overhang_Rib_{r_i+1}",
            (0.015, 0.30, 0.018),
            (-1.696, -0.56, -0.11 + r_i * 0.062),
            mats["shroud_dark"],
            col,
            rot=(math.radians(38), 0, 0),
        )

    ports = [
        ("HDMI", "HDMI", "HDMI", 0.44, 0.142, 0.050),
        ("DP_3", "DP", "D", 0.19, 0.166, 0.054),
        ("DP_2", "DP", "D", -0.04, 0.166, 0.054),
        ("DP_1", "DP", "D", -0.27, 0.166, 0.054),
    ]
    for pname, shape, label, py, pw, ph in ports:
        create_io_port(pname, shape, py, 0.168, pw, ph, bx, mats, col)
        add_text_mesh(
            col,
            f"GPU_Port_{pname}_Label",
            label,
            0.032,
            (bx - 0.012, py, 0.110),
            (math.pi / 2, 0.0, -math.pi / 2),
            mats["shroud_dark"],
            extrude=0.001,
        )


def add_studio_lights():
    col = make_collection("StudioLights")
    lights = [
        ("KeyLight", "AREA", (3.5, -4.5, 4.0), (math.radians(52), 0, math.radians(38)), 420.0, 3.0),
        ("FillLight", "AREA", (-4.0, -3.0, -3.5), (math.radians(128), 0, math.radians(-52)), 280.0, 3.5),
        ("RimLight", "AREA", (0.0, 4.5, 3.0), (math.radians(-55), 0, 0), 260.0, 3.5),
        ("RearIOLight", "AREA", (-4.5, -0.5, 0.8), (math.radians(80), 0, math.radians(-90)), 220.0, 2.0),
    ]
    for name, ltype, loc, rot, energy, size in lights:
        ld = bpy.data.lights.new(name, type=ltype)
        ld.energy = energy
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = Euler(rot, "XYZ")
        link_obj(lo, col)


def select_only_collection(col):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.all_objects:
        obj.select_set(True)


# ---------------------------------------------------------------------------
# Main Build & Export
# ---------------------------------------------------------------------------
def main():
    reset_scene()
    mats = build_materials()

    gpu_col = make_collection("RTX_5070_Ti_GAMING_TRIO_OC")
    build_pcb_and_pcie(mats, gpu_col)
    build_12v2x6_connector(mats, gpu_col)
    build_heatsink_and_heatpipes(mats, gpu_col)
    build_backplate(mats, gpu_col)
    build_fan_shroud_and_edges(mats, gpu_col)
    build_rear_io_bracket(mats, gpu_col)

    add_studio_lights()

    # Export GPU GLB
    select_only_collection(gpu_col)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )

    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)

    gpu_kb = os.path.getsize(GLB_OUT) / 1024.0
    print(f"SUCCESS: Built {len(gpu_col.all_objects)} GPU objects")
    print(f"  Saved: {BLEND_OUT}")
    print(f"  Exported: {GLB_OUT} ({gpu_kb:.1f} KB)")


if __name__ == "__main__":
    main()
