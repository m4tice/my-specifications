"""
Procedural 1:1 Blender 5.2 Model — Fractal Design North Chalk White TG Clear (FD-C-NOR1C-04)
============================================================================================
100% pure Blender (bpy / bmesh / mathutils / numpy) — zero external dependencies.

Scale: 1 Blender unit = 100 mm
Case dimensions: 447 mm (L / X) x 215 mm (W / Y) x 469 mm (H / Z, incl. feet)
                 -> 4.47 x 2.15 x 4.69 BU

Orientation (matching Tower3D.tsx with glTF export_yup=True):
  Blender +X -> Three.js +X : Front Fascia (10 vertical natural Oak slats, charcoal bezel, white columns)
  Blender -X -> Three.js -X : Rear Panel (vertical pill-slot exhaust, 7 vented PCIe covers, ATX PSU frame)
  Blender +Z -> Three.js +Y : Top Panel (Chalk White perforated mesh, tan leather pull-tab, silver-accent I/O)
  Blender -Z -> Three.js -Y : Bottom Base & 4x Silver-Rimmed Rubber Feet
  Blender -Y -> Three.js +Z : Left Side (Clear Tempered Glass with Chalk White top/bottom trim rails)
  Blender +Y -> Three.js -Z : Right Side (Solid Chalk White steel panel; rear cable channel, 3x Fractal straps, 2x 2.5" SSDs)

Exports:
  - assets/blender/case.blend
  - public/models/case.glb        (Main Chassis)
  - public/models/case_glass.glb  (Toggleable/Explodable Left Tempered Glass Panel)
  - public/models/case_right.glb  (Explodable Right Solid Steel Panel)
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
BLEND_OUT = os.path.join(REPO_ROOT, "assets", "blender", "case.blend")
GLB_CHASSIS = os.path.join(REPO_ROOT, "public", "models", "case.glb")
GLB_GLASS = os.path.join(REPO_ROOT, "public", "models", "case_glass.glb")
GLB_RIGHT = os.path.join(REPO_ROOT, "public", "models", "case_right.glb")
os.makedirs(os.path.dirname(GLB_CHASSIS), exist_ok=True)

# Dimensions (1 BU = 100 mm)
CASE_L = 4.47   # X: -2.235 .. +2.235
CASE_W = 2.15   # Y: -1.075 .. +1.075
BODY_Z_BOT = -2.165
BODY_Z_TOP = 2.345
FOOT_Z_BOT = -2.345
BODY_H = BODY_Z_TOP - BODY_Z_BOT  # 4.51 BU (451 mm + 18 mm feet = 469 mm)


# ---------------------------------------------------------------------------
# Scene Reset & Helpers (MCP-safe: never calls read_factory_settings)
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
        bg.inputs[0].default_value = (0.09, 0.095, 0.105, 1.0)
        bg.inputs[1].default_value = 0.95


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


def make_mat(name, color, metallic=0.0, roughness=0.45, alpha=1.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.use_backface_culling = False
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_oak_mat(name):
    """Packed 512x512 European Oak woodgrain texture so Blender AND glTF/Three.js match 1:1."""
    w, h = 512, 512
    rng = np.random.default_rng(42)

    # Vertical wood fibers + gentle cathedrals + subtle pore streaks
    u = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    v = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]

    # Smooth low-frequency waviness along height (V)
    warp = (
        0.045 * np.sin(2.0 * math.pi * (v * 1.5 + 0.2))
        + 0.025 * np.sin(2.0 * math.pi * (v * 3.0 + u * 2.0))
    )
    rings = 0.5 + 0.5 * np.sin(2.0 * math.pi * ((u + warp) * 14.0))
    fine_grain = 0.5 + 0.5 * np.sin(2.0 * math.pi * ((u + warp * 0.4) * 68.0 + 0.5 * np.sin(v * 9.0)))
    streaks = rng.normal(0.0, 0.04, size=(1, w)).astype(np.float32)
    pores = rng.normal(0.0, 0.025, size=(h, w)).astype(np.float32)

    fac = np.clip(0.55 * rings + 0.30 * fine_grain + streaks + pores, 0.0, 1.0)

    # Warm natural European Oak sRGB palette (matching Fractal 01.png & 02.png)
    dark_oak = np.array([0.46, 0.33, 0.20], dtype=np.float32)
    light_oak = np.array([0.74, 0.58, 0.40], dtype=np.float32)
    rgb = dark_oak[None, None, :] * (1.0 - fac[:, :, None]) + light_oak[None, None, :] * fac[:, :, None]
    rgba = np.concatenate([np.clip(rgb, 0.0, 1.0), np.ones((h, w, 1), dtype=np.float32)], axis=2)

    img = bpy.data.images.new(f"{name}_Tex", width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def apply_box_uvs(mesh, scale_u=1.0, scale_v=1.0, u_offset=0.0):
    """Assign clean box-projected UVs (V along Z) so packed woodgrain maps cleanly in glTF/Three.js."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if ax >= ay and ax >= az:
                u, v = co.y * scale_u + u_offset, co.z * scale_v
            elif ay >= ax and ay >= az:
                u, v = co.x * scale_u + u_offset, co.z * scale_v
            else:
                u, v = co.x * scale_u + u_offset, co.y * scale_v
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()


def create_box(name, size, loc, mat, col, rot=(0, 0, 0), bevel=0.0):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    return obj


def create_cyl(name, radius, depth, loc, mat, col, rot=(0, 0, 0), segs=28, smooth=True):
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


def add_text_mesh(col, name, text, size, location, rotation, mat, extrude=0.002):
    curve = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    curve.body = text
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.extrude = extrude
    curve.resolution_u = 3

    tmp_obj = bpy.data.objects.new(f"{name}_Tmp", curve)
    bpy.context.scene.collection.objects.link(tmp_obj)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj)
    bpy.data.objects.remove(tmp_obj)
    bpy.data.curves.remove(curve)

    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    obj.data.materials.append(mat)
    return obj


def add_bm_box(bm, size, center):
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=res["verts"])
    bmesh.ops.translate(bm, vec=Vector(center), verts=res["verts"])


# ---------------------------------------------------------------------------
# Materials Library (FD-C-NOR1C-04 Chalk White + Dark Charcoal Interior + Oak)
# ---------------------------------------------------------------------------
def build_materials():
    m = {}
    m["chalk_white"] = make_mat("Case_Chalk_White", (0.87, 0.875, 0.88), metallic=0.12, roughness=0.38)
    m["white_mesh"] = make_mat("Case_White_Mesh", (0.78, 0.79, 0.80), metallic=0.22, roughness=0.48)
    m["charcoal"] = make_mat("Case_Interior_Charcoal", (0.115, 0.12, 0.13), metallic=0.32, roughness=0.48)
    m["dark_steel"] = make_mat("Case_Dark_Steel", (0.065, 0.068, 0.075), metallic=0.35, roughness=0.44)
    m["rubber"] = make_mat("Case_Black_Rubber", (0.028, 0.030, 0.035), metallic=0.04, roughness=0.68)
    m["silver"] = make_mat("Case_Brushed_Silver", (0.78, 0.80, 0.83), metallic=0.92, roughness=0.22)
    m["oak"] = make_oak_mat("Case_Oak_Slats")
    m["leather"] = make_mat("Case_Tan_Leather", (0.64, 0.46, 0.28), metallic=0.02, roughness=0.62)
    m["velcro"] = make_mat("Case_Fractal_Velcro", (0.16, 0.165, 0.175), metallic=0.05, roughness=0.72)
    m["ssd_label"] = make_mat("Case_SSD_Print", (0.28, 0.29, 0.31), metallic=0.15, roughness=0.45)
    m["port_cavity"] = make_mat("Case_Port_Cavity", (0.015, 0.015, 0.018), metallic=0.10, roughness=0.70)
    m["usb_blue"] = make_mat("Case_USB3_Blue", (0.08, 0.28, 0.65), metallic=0.05, roughness=0.40)
    m["front_mesh"] = make_mat("Case_Front_DustMesh", (0.04, 0.042, 0.048), metallic=0.15, roughness=0.75, alpha=0.82)
    m["glass_clear"] = make_mat("Case_TG_Clear", (0.88, 0.94, 0.98), metallic=0.05, roughness=0.06, alpha=0.16)
    return m


# ---------------------------------------------------------------------------
# Sub-Assembly Builders
# ---------------------------------------------------------------------------
def build_bottom_and_feet(mats, col):
    """Chalk White bottom skirt (flush to front edge), dark interior floor, dust filter, and 4x silver-rimmed feet."""
    # Bottom outer Chalk White trim rails (extending all the way to X = +2.235 so zero black shows from side!)
    create_box("Case_Bottom_Skirt_Left", (CASE_L, 0.18, 0.115), (0.0, -0.985, BODY_Z_BOT + 0.058), mats["chalk_white"], col, bevel=0.012)
    create_box("Case_Bottom_Skirt_Right", (CASE_L, 0.18, 0.115), (0.0, 0.985, BODY_Z_BOT + 0.058), mats["chalk_white"], col, bevel=0.012)
    create_box("Case_Bottom_Skirt_Front", (0.955, CASE_W, 0.045), (1.758, 0.0, BODY_Z_BOT + 0.022), mats["chalk_white"], col, bevel=0.010)
    create_box("Case_Bottom_Floor", (CASE_L - 0.14, CASE_W - 0.16, 0.045), (-0.03, 0.0, BODY_Z_BOT + 0.045), mats["charcoal"], col)

    # Removable PSU dust filter lip at rear bottom
    create_box("Case_Bottom_PSU_Filter", (1.65, 1.38, 0.022), (-1.22, 0.0, BODY_Z_BOT + 0.012), mats["dark_steel"], col)

    # 4x Iconic Fractal North cylindrical rubber feet with brushed silver bottom rings (18 mm tall, prominent per 03.png)
    foot_coords = [(-1.82, -0.78), (-1.82, 0.78), (1.82, -0.78), (1.82, 0.78)]
    for i, (fx, fy) in enumerate(foot_coords, start=1):
        create_cyl(f"Case_Foot_{i}_Body", 0.175, 0.130, (fx, fy, BODY_Z_BOT - 0.065), mats["rubber"], col, segs=32)
        create_cyl(f"Case_Foot_{i}_SilverRing", 0.168, 0.052, (fx, fy, FOOT_Z_BOT + 0.026), mats["silver"], col, segs=32)


def build_front_fascia(mats, col):
    """True Fractal North Chalk White front: full-wrap Chalk White outer shell + INSET dark bezel + 10 Oak slats."""
    # Full-height Chalk White front wrap-around side columns (X = +1.28 .. +2.235 -> ZERO black visible from side!)
    cheek_len = 0.955
    cheek_x = 2.235 - cheek_len * 0.5  # +1.7575
    z_mid = (BODY_Z_TOP + BODY_Z_BOT) * 0.5
    create_box("Case_Front_WhiteCheek_Left", (cheek_len, 0.042, BODY_H), (cheek_x, -CASE_W * 0.5 + 0.021, z_mid), mats["chalk_white"], col, bevel=0.014)
    create_box("Case_Front_WhiteCheek_Right", (cheek_len, 0.042, BODY_H), (cheek_x, CASE_W * 0.5 - 0.021, z_mid), mats["chalk_white"], col, bevel=0.014)

    # Dark charcoal front bezel INSET INSIDE the Chalk White shell (visible ONLY from the front, never from side!)
    fx = 2.165
    inner_w = CASE_W - 0.084   # 2.066 BU (sits cleanly inside Left/Right Chalk White cheeks!)
    inner_h = BODY_H - 0.084   # 4.426 BU (sits cleanly inside Top I/O deck & Bottom Chalk White skirt!)
    frame_t = 0.085
    create_box("Case_Front_Bezel_Left", (0.12, frame_t, inner_h), (fx, -inner_w * 0.5 + frame_t * 0.5, z_mid), mats["dark_steel"], col, bevel=0.012)
    create_box("Case_Front_Bezel_Right", (0.12, frame_t, inner_h), (fx, inner_w * 0.5 - frame_t * 0.5, z_mid), mats["dark_steel"], col, bevel=0.012)
    create_box("Case_Front_Bezel_Top", (0.12, inner_w, 0.11), (fx, 0.0, BODY_Z_TOP - 0.097), mats["dark_steel"], col, bevel=0.012)
    create_box("Case_Front_Bezel_Bot", (0.12, inner_w, 0.11), (fx, 0.0, BODY_Z_BOT + 0.097), mats["dark_steel"], col, bevel=0.012)

    # 4 horizontal dark structural ribs + recessed dark fine-mesh front dust filter behind the oak slats (01.png / 02.png)
    for idx, rz in enumerate([-1.42, -0.46, 0.50, 1.46], start=1):
        create_box(f"Case_Front_Rib_{idx}", (0.045, inner_w - 0.16, 0.045), (fx - 0.050, 0.0, rz), mats["dark_steel"], col)
    create_box("Case_Front_DustFilter", (0.014, inner_w - 0.18, inner_h - 0.20), (fx - 0.088, 0.0, z_mid), mats["front_mesh"], col)

    # Internal front fan-mount rail frame (supports 2x 140 mm or 3x 120 mm fans)
    create_box("Case_Front_FanRail_L", (0.05, 0.18, BODY_H - 0.30), (1.96, -0.84, z_mid), mats["charcoal"], col)
    create_box("Case_Front_FanRail_R", (0.05, 0.18, BODY_H - 0.30), (1.96, 0.84, z_mid), mats["charcoal"], col)

    # 10 vertical natural European Oak slats (exact count & proud depth from 01.png, with packed-texture UVs!)
    n_slats = 10
    span_y = inner_w - 0.28  # 1.786 BU span inside dark bezel
    for i in range(n_slats):
        t = i / (n_slats - 1)
        sy = -span_y * 0.5 + t * span_y
        slat = create_box(
            f"Case_Front_OakSlat_{i+1:02d}",
            (0.145, 0.102, inner_h - 0.20),
            (fx + 0.005, sy, z_mid),
            mats["oak"],
            col,
            bevel=0.010,
        )
        apply_box_uvs(slat.data, scale_u=2.6, scale_v=0.22, u_offset=i * 0.137)


def build_top_panel_and_io(mats, col):
    """Chalk White top deck (flush to front edge), perforated mesh top lid, tan leather pull-tab, and exact silver I/O."""
    zt = BODY_Z_TOP - 0.055

    # Front solid Chalk White I/O deck (X = +1.28 .. +2.235, flush with side cheeks per 01.png & 03.png!)
    create_box("Case_Top_IO_Deck", (0.955, CASE_W, 0.090), (1.758, 0.0, BODY_Z_TOP - 0.045), mats["chalk_white"], col, bevel=0.014)

    # Top perforated white mesh panel (removable lid, rear 3.51 BU — flush fine perforated Chalk White steel, 04.png)
    create_box("Case_Top_Mesh_Frame", (3.51, CASE_W - 0.01, 0.090), (-0.48, 0.0, BODY_Z_TOP - 0.045), mats["chalk_white"], col, bevel=0.012)
    create_box("Case_Top_Mesh_Surface", (3.36, CASE_W - 0.16, 0.016), (-0.48, 0.0, BODY_Z_TOP - 0.006), mats["white_mesh"], col)

    # Subtle recessed seam around the removable top mesh insert
    create_box("Case_Top_Mesh_Seam", (3.40, CASE_W - 0.12, 0.008), (-0.48, 0.0, BODY_Z_TOP - 0.008), mats["charcoal"], col)

    # Dark structural top fan/radiator mounting frame underneath the mesh lid
    create_box("Case_Top_Rail_Left", (3.55, 0.16, 0.065), (-0.46, -0.96, zt - 0.075), mats["charcoal"], col)
    create_box("Case_Top_Rail_Right", (3.55, 0.16, 0.065), (-0.46, 0.96, zt - 0.075), mats["charcoal"], col)
    create_box("Case_Top_CrossBar", (0.14, 1.80, 0.045), (-0.46, 0.0, zt - 0.075), mats["charcoal"], col)

    # Iconic Tan Faux-Leather rear pull-tab (04.png, 05.png, 09.png)
    create_box("Case_Top_LeatherTab", (0.16, 0.24, 0.038), (-2.265, 0.0, zt + 0.02), mats["leather"], col, bevel=0.008)

    # Exact Top-Front I/O Layout (left-to-right when facing front +X -> -Y to +Y, matches 04.png):
    # Silver Power Ring -> 3.5mm Headphone -> 3.5mm Mic -> USB 3.0 A -> USB 3.0 A -> USB-C -> silver accent line
    io_x = 1.62
    io_z = zt + 0.058

    # Silver accent bar running behind the I/O ports
    create_box("Case_IO_AccentBar", (0.012, 1.48, 0.004), (io_x, 0.02, io_z - 0.002), mats["silver"], col)

    # Power Button (silver ring + white recessed center)
    create_cyl("Case_IO_Power_Ring", 0.078, 0.016, (io_x, -0.62, io_z), mats["silver"], col, segs=28)
    create_cyl("Case_IO_Power_Btn", 0.058, 0.018, (io_x, -0.62, io_z + 0.001), mats["chalk_white"], col, segs=28)

    # 3.5 mm Headphone & Mic jacks (silver rings + dark bore)
    for jname, jy in [("Headphone", -0.42), ("Mic", -0.28)]:
        create_cyl(f"Case_IO_{jname}_Ring", 0.034, 0.012, (io_x, jy, io_z), mats["silver"], col, segs=20)
        create_cyl(f"Case_IO_{jname}_Hole", 0.020, 0.016, (io_x, jy, io_z + 0.001), mats["port_cavity"], col, segs=16)

    # 2x USB 3.0 Type-A ports
    for idx, uy in enumerate([-0.08, 0.14], start=1):
        create_box(f"Case_IO_USBA_{idx}_Shell", (0.058, 0.135, 0.014), (io_x, uy, io_z), mats["silver"], col)
        create_box(f"Case_IO_USBA_{idx}_Cavity", (0.044, 0.115, 0.016), (io_x, uy, io_z + 0.001), mats["port_cavity"], col)
        create_box(f"Case_IO_USBA_{idx}_Tongue", (0.016, 0.105, 0.015), (io_x + 0.010, uy, io_z + 0.001), mats["usb_blue"], col)

    # 1x USB 3.1 Gen 2 Type-C port
    create_box("Case_IO_USBC_Shell", (0.038, 0.095, 0.014), (io_x, 0.36, io_z), mats["silver"], col, bevel=0.008)
    create_box("Case_IO_USBC_Cavity", (0.024, 0.078, 0.016), (io_x, 0.36, io_z + 0.001), mats["port_cavity"], col, bevel=0.004)


def build_motherboard_tray_and_shroud(mats, col):
    """Dark charcoal motherboard tray, CPU cutout, 2x rubber grommets, 3x Fractal Velcro straps, 2x 2.5" SSDs, PSU shroud."""
    ty = 0.74  # Matches Tower3D.tsx motherboard at Three.js Z = -0.66 (Blender +Y = +0.66)

    # Motherboard tray built from 4 panels around the large CPU backplate cutout (X: -0.98..+0.34, Z: +0.34..+1.52)
    create_box("Case_Tray_Left", (1.22, 0.036, 3.55), (-1.59, ty, 0.48), mats["charcoal"], col)
    create_box("Case_Tray_Right", (1.56, 0.036, 3.55), (1.12, ty, 0.48), mats["charcoal"], col)
    create_box("Case_Tray_Top", (1.36, 0.036, 0.74), (-0.32, ty, 1.89), mats["charcoal"], col)
    create_box("Case_Tray_Bot", (1.36, 0.036, 1.62), (-0.32, ty, -0.47), mats["charcoal"], col)

    # 9x Brass/Black ATX Motherboard Standoffs on -Y (interior) side of tray
    for sx in (-1.42, -0.38, 0.66):
        for sz in (-0.98, 0.36, 1.70):
            create_cyl(f"Case_Standoff_{sx:+.1f}_{sz:+.1f}", 0.022, 0.065, (sx, ty - 0.045, sz), mats["silver"], col, rot=(math.pi / 2, 0, 0), segs=12, smooth=False)

    # 2x Vertical Black Rubber Cable-Routing Grommets (right of motherboard, X = +1.08, matches 03.png & 07.png)
    for idx, gz in enumerate([0.96, -0.36], start=1):
        create_box(f"Case_Grommet_{idx}_Outer", (0.28, 0.075, 1.06), (1.08, ty, gz), mats["rubber"], col, bevel=0.04)
        create_box(f"Case_Grommet_{idx}_Slit", (0.12, 0.082, 0.88), (1.08, ty, gz), mats["port_cavity"], col)

    # Rear-side (+Y) cable management: 3x Fractal Velcro Straps + 2x 2.5" SSD Brackets (matches 07.png!)
    for idx, vz in enumerate([1.42, 0.25, -0.92], start=1):
        create_box(f"Case_VelcroStrap_{idx}", (0.42, 0.055, 0.14), (1.46, ty + 0.042, vz), mats["velcro"], col, bevel=0.008)
        add_text_mesh(
            col,
            f"Case_VelcroStrap_{idx}_Text",
            "Fractal",
            0.055,
            (1.46, ty + 0.073, vz),
            (math.pi / 2, 0.0, math.pi),
            mats["ssd_label"],
            extrude=0.001,
        )

    for idx, sx in enumerate([-0.68, -0.02], start=1):
        create_box(f"Case_SSD_Bracket_{idx}", (0.62, 0.045, 0.86), (sx, ty + 0.040, -0.44), mats["dark_steel"], col, bevel=0.008)
        add_text_mesh(
            col,
            f"Case_SSD_Bracket_{idx}_Text",
            '2.5"',
            0.16,
            (sx, ty + 0.066, -0.58),
            (math.pi / 2, 0.0, math.pi),
            mats["ssd_label"],
            extrude=0.001,
        )

    # 2x Bottom 3.5"/2.5" HDD/SSD Drive Trays inside PSU basement (visible in 07.png)
    for idx, hx in enumerate([0.36, 1.18], start=1):
        create_box(f"Case_DriveTray_{idx}", (0.68, 1.15, 0.22), (hx, 0.18, BODY_Z_BOT + 0.18), mats["dark_steel"], col, bevel=0.01)

    # PSU Shroud Basement (dark charcoal steel, with front radiator cutout + top PSU vent + Fractal badge)
    shroud_z = -1.26
    create_box("Case_Shroud_Top", (3.72, 1.82, 0.045), (-0.34, -0.14, shroud_z), mats["charcoal"], col)
    create_box("Case_Shroud_Side", (3.72, 0.045, 0.88), (-0.34, -1.03, -1.72), mats["charcoal"], col)
    create_box("Case_Shroud_FrontCap", (0.045, 1.82, 0.88), (1.50, -0.14, -1.72), mats["charcoal"], col)

    # Perforated ventilation grid on PSU shroud top deck (above PSU)
    bm_sv = bmesh.new()
    for ix in range(8):
        for iy in range(6):
            add_bm_box(bm_sv, (0.085, 0.12, 0.052), (-1.78 + ix * 0.13, -0.52 + iy * 0.16, shroud_z))
    mesh_sv = bpy.data.meshes.new("Case_Shroud_VentGrid")
    bm_sv.to_mesh(mesh_sv)
    bm_sv.free()
    obj_sv = bpy.data.objects.new("Case_Shroud_VentGrid", mesh_sv)
    link_obj(obj_sv, col)
    obj_sv.data.materials.append(mats["port_cavity"])

    # Subtle embossed Fractal text on shroud (-Y tempered glass side)
    add_text_mesh(
        col,
        "Case_Shroud_FractalText",
        "Fractal",
        0.085,
        (-1.62, -1.056, -1.38),
        (math.pi / 2, 0.0, 0.0),
        mats["ssd_label"],
        extrude=0.002,
    )


def build_rear_panel(mats, col):
    """Exact Fractal North rear panel (-X): vertical pill-slot exhaust, I/O cutout, 7 vented PCIe covers, ATX PSU frame."""
    rx = -2.215

    # Outer dark charcoal rear steel perimeter frame
    create_box("Case_Rear_TopBar", (0.045, CASE_W - 0.06, 0.24), (rx, 0.0, BODY_Z_TOP - 0.22), mats["charcoal"], col)
    create_box("Case_Rear_BotBar", (0.045, CASE_W - 0.06, 0.16), (rx, 0.0, BODY_Z_BOT + 0.12), mats["charcoal"], col)
    create_box("Case_Rear_PostLeft", (0.045, 0.14, BODY_H - 0.20), (rx, -0.99, 0.06), mats["charcoal"], col)
    create_box("Case_Rear_PostRight", (0.045, 0.16, BODY_H - 0.20), (rx, 0.98, 0.06), mats["charcoal"], col)

    # Vertical divider between Motherboard I/O (+Y) and Rear 120 mm Exhaust (-Y)
    create_box("Case_Rear_IODivider", (0.045, 0.09, 1.85), (rx, 0.36, 1.15), mats["charcoal"], col)
    # Horizontal shelf between upper exhaust/I/O and 7 PCIe slots
    create_box("Case_Rear_MidShelf", (0.045, CASE_W - 0.20, 0.12), (rx, 0.0, 0.24), mats["charcoal"], col)
    # Horizontal shelf between PCIe slots and bottom ATX PSU opening
    create_box("Case_Rear_PSUShelf", (0.045, CASE_W - 0.20, 0.18), (rx, 0.0, -1.25), mats["charcoal"], col)

    # Rear 120 mm Exhaust & Side Vertical Pill-Slot Vent Grill (merged into 1 mesh, matches 09.png)
    bm_g = bmesh.new()
    # Vertical grill bars across rear exhaust (-Y = -0.92 .. +0.30, Z = +0.30 .. +2.10)
    for iy in range(11):
        gy = -0.84 + iy * 0.11
        add_bm_box(bm_g, (0.030, 0.032, 1.76), (rx, gy, 1.20))
    for iz in range(7):
        gz = 0.40 + iz * 0.26
        add_bm_box(bm_g, (0.030, 1.16, 0.032), (rx, -0.30, gz))
    # Vertical grill strip beside PCIe slots (Y = -0.92 .. -0.34, Z = -1.16 .. +0.18)
    for iy in range(5):
        gy = -0.84 + iy * 0.11
        add_bm_box(bm_g, (0.030, 0.032, 1.32), (rx, gy, -0.50))
    for iz in range(5):
        gz = -1.04 + iz * 0.26
        add_bm_box(bm_g, (0.030, 0.50, 0.032), (rx, -0.62, gz))
    mesh_g = bpy.data.meshes.new("Case_Rear_ExhaustGrill")
    bm_g.to_mesh(mesh_g)
    bm_g.free()
    obj_g = bpy.data.objects.new("Case_Rear_ExhaustGrill", mesh_g)
    link_obj(obj_g, col)
    obj_g.data.materials.append(mats["charcoal"])

    # 7x Vented Reusable PCIe Expansion Slot Covers with dark vent slots (matches 01.png, 05.png, 09.png)
    bm_pv = bmesh.new()
    for slot_i in range(7):
        sz = 0.08 - slot_i * 0.195
        create_box(f"Case_PCIe_Cover_{slot_i+1}", (0.025, 1.12, 0.145), (rx + 0.015, 0.28, sz), mats["dark_steel"], col)
        for vi in range(10):
            vy = -0.18 + vi * 0.095
            add_bm_box(bm_pv, (0.030, 0.052, 0.088), (rx + 0.015, vy, sz))
        # Thumbscrew on right (+Y) bracket tab
        create_cyl(f"Case_PCIe_Screw_{slot_i+1}", 0.026, 0.035, (rx - 0.018, 0.88, sz), mats["silver"], col, rot=(0, math.pi / 2, 0), segs=12, smooth=False)
    mesh_pv = bpy.data.meshes.new("Case_PCIe_VentSlots")
    bm_pv.to_mesh(mesh_pv)
    bm_pv.free()
    obj_pv = bpy.data.objects.new("Case_PCIe_VentSlots", mesh_pv)
    link_obj(obj_pv, col)
    obj_pv.data.materials.append(mats["port_cavity"])

    # Bottom ATX PSU Removable Mounting Bracket (around opening Y = -0.78..+0.78, Z = -2.10..-1.34)
    create_box("Case_Rear_PSUFrame_L", (0.040, 0.16, 0.82), (rx, -0.86, -1.72), mats["charcoal"], col)
    create_box("Case_Rear_PSUFrame_R", (0.040, 0.16, 0.82), (rx, 0.86, -1.72), mats["charcoal"], col)
    for idx, (py, pz) in enumerate([(-0.84, -1.38), (0.84, -1.38), (-0.84, -2.04), (0.84, -2.04)], start=1):
        create_cyl(f"Case_Rear_PSUScrew_{idx}", 0.032, 0.040, (rx - 0.024, py, pz), mats["rubber"], col, rot=(0, math.pi / 2, 0), segs=14)


def build_side_panels(mats, col_glass, col_right):
    """Separate collections for Left Clear Tempered Glass (case_glass.glb) and Right Solid Steel (case_right.glb)."""
    # Left Side (-Y): Clear Tempered Glass Panel spanning X = -2.23 .. +1.275 (meets Chalk White front column with crisp 1 mm seam!)
    gx_ctr = -0.478
    gx_len = 3.505
    gy = -1.058

    # Chalk White top & bottom metal trim rails on TG panel (exact 24 mm proportion from 03.png!)
    create_box("Case_TG_TopRail", (gx_len, 0.036, 0.24), (gx_ctr, gy, BODY_Z_TOP - 0.21), mats["chalk_white"], col_glass, bevel=0.006)
    create_box("Case_TG_BotRail", (gx_len, 0.036, 0.24), (gx_ctr, gy, BODY_Z_BOT + 0.245), mats["chalk_white"], col_glass, bevel=0.006)
    create_box("Case_TG_RearStrip", (0.075, 0.032, BODY_H - 0.42), (-2.195, gy, 0.06), mats["dark_steel"], col_glass)
    # Clear Tempered Glass pane
    create_box("Case_TG_GlassPane", (gx_len - 0.075, 0.026, BODY_H - 0.68), (gx_ctr + 0.035, gy, 0.06), mats["glass_clear"], col_glass)
    # 2x Rear Captive Black Thumbscrews
    for idx, tz in enumerate([BODY_Z_TOP - 0.26, BODY_Z_BOT + 0.26], start=1):
        create_cyl(f"Case_TG_Thumbscrew_{idx}", 0.038, 0.075, (-2.255, gy + 0.03, tz), mats["rubber"], col_glass, rot=(0, math.pi / 2, 0), segs=16)

    # Right Side (+Y): Full Solid Chalk White Steel Side Panel (16.png)
    ry = 1.058
    create_box("Case_Right_SteelPanel", (3.51, 0.038, BODY_H - 0.16), (-0.478, ry, 0.07), mats["chalk_white"], col_right, bevel=0.008)
    for idx, tz in enumerate([BODY_Z_TOP - 0.26, BODY_Z_BOT + 0.26], start=1):
        create_cyl(f"Case_Right_Thumbscrew_{idx}", 0.038, 0.075, (-2.255, ry - 0.03, tz), mats["rubber"], col_right, rot=(0, math.pi / 2, 0), segs=16)


def add_studio_lights():
    col = make_collection("StudioLights")
    lights = [
        ("KeyLight", "AREA", (5.5, -6.5, 5.5), (math.radians(52), 0, math.radians(40)), 900.0, 4.5),
        ("FillLight", "AREA", (-5.5, -4.5, 2.5), (math.radians(72), 0, math.radians(-50)), 450.0, 4.5),
        ("RimLight", "AREA", (1.0, 6.5, 4.5), (math.radians(-55), 0, 0), 550.0, 4.5),
        ("RearLight", "AREA", (-6.0, 0.0, 1.5), (math.radians(80), 0, math.radians(-90)), 400.0, 3.5),
    ]
    for name, ltype, loc, rot, energy, size in lights:
        ld = bpy.data.lights.new(name, type=ltype)
        ld.energy = energy
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = Euler(rot, "XYZ")
        link_obj(lo, col)


def export_collection_glb(col, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.all_objects:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
    )


# ---------------------------------------------------------------------------
# Main Build & Export
# ---------------------------------------------------------------------------
def main():
    reset_scene()
    mats = build_materials()

    col_chassis = make_collection("CaseChassis")
    col_glass = make_collection("CaseGlassPanel")
    col_right = make_collection("CaseRightPanel")

    build_bottom_and_feet(mats, col_chassis)
    build_front_fascia(mats, col_chassis)
    build_top_panel_and_io(mats, col_chassis)
    build_motherboard_tray_and_shroud(mats, col_chassis)
    build_rear_panel(mats, col_chassis)
    build_side_panels(mats, col_glass, col_right)

    add_studio_lights()

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    export_collection_glb(col_chassis, GLB_CHASSIS)
    export_collection_glb(col_glass, GLB_GLASS)
    export_collection_glb(col_right, GLB_RIGHT)

    print(f"SUCCESS: Built {len(col_chassis.all_objects)} chassis + {len(col_glass.all_objects)} glass + {len(col_right.all_objects)} right-panel objects")
    print(f"  Saved: {BLEND_OUT}")
    for p in (GLB_CHASSIS, GLB_GLASS, GLB_RIGHT):
        print(f"  Exported: {p} ({os.path.getsize(p) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
