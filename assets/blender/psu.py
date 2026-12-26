"""
Corsair RM750x SHIFT 80 PLUS Gold (CP-9020251-NA / RMN: RPS0159)
Reference-Accurate Procedural Blender Model & GLB Exporter.

Built directly against the official 6-sided studio photos & installed Fractal North photos:
  - Physical Dimensions: 160 mm (L) x 150 mm (W) x 86 mm (H)
  - 1 Blender unit = 100 mm (0.1 m) -> X: 1.60, Y: 1.50, Z: 0.86
  - Orientation in Blender (for glTF export_yup=True -> Three.js Tower3D.tsx):
      Blender +X -> Three.js +X (Front blank end, toward Fractal North oak slats)
      Blender -X -> Three.js -X (Rear AC exhaust grille, rocker switch, IEC C14 inlet)
      Blender +Z -> Three.js +Y (Top solid steel panel)
      Blender -Z -> Three.js -Y (Bottom 140 mm FDB fan intake + triangular grille)
      Blender -Y -> Three.js +Z (Tempered glass side: CORSAIR / RM750x SHIFT decal)
      Blender +Y -> Three.js -Z (Rear cable-management side: Side-mounted Type-5 port panel)
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

REPO_ROOT = r"D:\workspace\02_PYTHON\my-specifications"
EXPORT_GLB = os.path.join(REPO_ROOT, "public", "models", "psu.glb")
SAVE_BLEND = os.path.join(REPO_ROOT, "assets", "blender", "psu.blend")

# PSU dimensions in Blender units (1 unit = 100 mm)
PSU_L = 1.60   # 160 mm along X (-0.80 .. +0.80)
PSU_W = 1.50   # 150 mm along Y (-0.75 .. +0.75)
PSU_H = 0.86   #  86 mm along Z (-0.43 .. +0.43)

HX = PSU_L / 2.0  # 0.80
HY = PSU_W / 2.0  # 0.75
HZ = PSU_H / 2.0  # 0.43


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in list(bpy.data.meshes):
        if block.users == 0:
            bpy.data.meshes.remove(block)
    for block in list(bpy.data.materials):
        if block.users == 0:
            bpy.data.materials.remove(block)
    for block in list(bpy.data.curves):
        if block.users == 0:
            bpy.data.curves.remove(block)


def get_or_create_collection(name: str):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def make_material(
    name: str,
    color: tuple,
    metallic: float = 0.0,
    roughness: float = 0.5,
    emission: tuple = None,
    emission_strength: float = 0.0,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def create_materials():
    return {
        "chassis_charcoal": make_material("Chassis_Charcoal", (0.048, 0.050, 0.055), metallic=0.58, roughness=0.46),
        "chassis_panel": make_material("Chassis_Panel_Mid", (0.068, 0.070, 0.076), metallic=0.52, roughness=0.42),
        "chassis_dark": make_material("Chassis_Dark_Interior", (0.012, 0.013, 0.015), metallic=0.15, roughness=0.72),
        "decal_black": make_material("Decal_Satin_Black", (0.018, 0.019, 0.021), metallic=0.08, roughness=0.28),
        "plastic_black": make_material("Plastic_Matte_Black", (0.022, 0.023, 0.026), metallic=0.02, roughness=0.52),
        "plastic_cavity": make_material("Plastic_Cavity", (0.005, 0.005, 0.006), metallic=0.0, roughness=0.88),
        "socket_wall": make_material("Type5_Socket_Wall", (0.032, 0.033, 0.037), metallic=0.04, roughness=0.45),
        "fan_frosted": make_material("Fan_Blade_Frosted_White", (0.68, 0.70, 0.73), metallic=0.02, roughness=0.36),
        "fan_hub": make_material("Fan_Hub_Black", (0.030, 0.032, 0.036), metallic=0.12, roughness=0.42),
        "screw_dark": make_material("Screw_Dark_Steel", (0.14, 0.145, 0.155), metallic=0.85, roughness=0.34),
        "screw_silver": make_material("Screw_Silver_Steel", (0.48, 0.50, 0.53), metallic=0.90, roughness=0.28),
        "pin_metal": make_material("Contact_Pin_Metal", (0.72, 0.68, 0.52), metallic=0.95, roughness=0.24),
        "ac_prong": make_material("AC_Prong_Chrome", (0.78, 0.80, 0.82), metallic=0.95, roughness=0.20),
        "silkscreen": make_material("Silkscreen_LightGrey", (0.62, 0.64, 0.67), metallic=0.0, roughness=0.42),
        "white_print": make_material("White_Brand_Print", (0.86, 0.88, 0.90), metallic=0.0, roughness=0.32),
        "copper_coil": make_material("Internal_Copper", (0.45, 0.20, 0.07), metallic=0.88, roughness=0.35),
        "pcb_green_dark": make_material("Internal_PCB", (0.025, 0.040, 0.030), metallic=0.1, roughness=0.55),
    }


def add_box(col, name, size, location, mat, bevel=0.0, segments=2, rotation=(0.0, 0.0, 0.0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segments, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_cylinder(col, name, radius, depth, location, mat, segments=20, rotation=(0.0, 0.0, 0.0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius, radius2=radius, depth=depth
    )
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_text_mesh(col, name, text, size, location, rotation, mat, extrude=0.0012, align_x="CENTER"):
    curve = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    curve.body = text
    curve.size = size
    curve.extrude = extrude
    curve.align_x = align_x
    curve.align_y = "CENTER"
    tmp_obj = bpy.data.objects.new(f"{name}_Tmp", curve)
    tmp_obj.location = location
    tmp_obj.rotation_euler = rotation
    col.objects.link(tmp_obj)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj)
    mesh.name = name

    col.objects.unlink(tmp_obj)
    bpy.data.objects.remove(tmp_obj)
    bpy.data.curves.remove(curve)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_corsair_sail(col, name, scale, location, rotation, mat, depth=0.002):
    """Build Corsair's recognizable 3-sail geometric emblem as a crisp 3D mesh in XY plane."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    # 3 curved/angled triangular sails (left small, middle tall, right medium)
    sails = [
        [(-0.46, -0.35), (-0.18, -0.35), (-0.10, 0.24), (-0.34, 0.10)],
        [(-0.14, -0.40), (0.16, -0.40), (0.24, 0.48), (-0.04, 0.28)],
        [(0.20, -0.38), (0.48, -0.32), (0.44, 0.30), (0.24, 0.16)],
    ]
    for pts in sails:
        v_back = [bm.verts.new((px * scale, py * scale, -depth * 0.5)) for px, py in pts]
        v_front = [bm.verts.new((px * scale, py * scale, depth * 0.5)) for px, py in pts]
        bm.faces.new(v_back[::-1])
        bm.faces.new(v_front)
        n = len(pts)
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new([v_back[i], v_back[ni], v_front[ni], v_front[i]])

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_hex_screw(col, name, location, rotation, mats, radius=0.024, silver=False):
    mat = mats["screw_silver"] if silver else mats["screw_dark"]
    add_cylinder(col, f"{name}_Head", radius, 0.008, location, mat, segments=16, rotation=rotation)
    # Recessed hex/phillips center dark dot
    offset = Vector((0.0, 0.0, 0.003))
    offset.rotate(bpy.data.objects[f"{name}_Head"].rotation_euler)
    add_cylinder(
        col,
        f"{name}_Recess",
        radius * 0.45,
        0.005,
        Vector(location) + offset,
        mats["plastic_cavity"],
        segments=6,
        rotation=rotation,
    )


def build_chassis_shell(col, mats):
    """Build the 160x150x86 mm matte charcoal steel enclosure with authentic chamfered top/bottom rails."""
    wall_t = 0.032

    # Dark internal cavity core (raised above fan blade clearance so all 7 blades show cleanly)
    add_box(col, "PSU_Interior_Core", (PSU_L - 0.14, PSU_W - 0.14, PSU_H - 0.28), (0.0, 0.0, 0.10), mats["chassis_dark"])
    # Subtle internal copper transformer & dark PCB hints visible behind the 140mm fan blades
    add_box(col, "PSU_Internal_PCB", (1.28, 1.24, 0.03), (0.0, 0.0, 0.24), mats["pcb_green_dark"])
    add_cylinder(col, "PSU_Internal_Cap1", 0.12, 0.26, (0.35, -0.35, 0.12), mats["plastic_black"], segments=18)
    add_cylinder(col, "PSU_Internal_Cap2", 0.12, 0.26, (0.35, -0.05, 0.12), mats["plastic_black"], segments=18)
    add_cylinder(col, "PSU_Internal_Coil", 0.11, 0.16, (-0.28, 0.30, 0.12), mats["copper_coil"], segments=16)

    # Top solid plate (+Z)
    add_box(col, "PSU_Top_Plate", (PSU_L, PSU_W, wall_t), (0.0, 0.0, HZ - wall_t / 2.0), mats["chassis_charcoal"], bevel=0.012, segments=2)

    # Front blank solid end plate (+X)
    add_box(col, "PSU_Front_Plate", (wall_t, PSU_W, PSU_H), (HX - wall_t / 2.0, 0.0, 0.0), mats["chassis_charcoal"], bevel=0.012, segments=2)
    # 2 small corner case screws on front blank face
    for y_s in (-0.64, 0.64):
        add_hex_screw(col, f"Front_Screw_{'P' if y_s > 0 else 'N'}", (HX + 0.001, y_s, HZ - 0.08), (0.0, math.pi / 2.0, 0.0), mats, radius=0.016)

    # Tempered-glass side plate (-Y)
    add_box(col, "PSU_Brand_Side_Plate", (PSU_L, wall_t, PSU_H), (0.0, -HY + wall_t / 2.0, 0.0), mats["chassis_charcoal"], bevel=0.012, segments=2)

    # Side Type-5 panel upper & lower bevel rails (+Y) + recessed center panel plate
    rail_h = 0.095
    add_box(col, "PSU_Type5_Rail_Top", (PSU_L, 0.042, rail_h), (0.0, HY - 0.021, HZ - rail_h / 2.0), mats["chassis_charcoal"], bevel=0.012, segments=2)
    add_box(col, "PSU_Type5_Rail_Bot", (PSU_L, 0.042, rail_h), (0.0, HY - 0.021, -HZ + rail_h / 2.0), mats["chassis_charcoal"], bevel=0.012, segments=2)
    # Recessed mid plate where Type-5 sockets sit (slightly lighter satin gunmetal like _03.png & _13.png)
    add_box(col, "PSU_Type5_Panel_Plate", (PSU_L - 0.02, 0.026, PSU_H - 2 * rail_h + 0.01), (0.0, HY - 0.020, 0.0), mats["chassis_panel"], bevel=0.004, segments=1)
    # Characteristic bottom-center rectangular notch/tab in the Type-5 panel edge
    add_box(col, "PSU_Type5_BotNotch", (0.20, 0.022, 0.055), (0.0, HY - 0.016, -HZ + rail_h + 0.018), mats["chassis_charcoal"], bevel=0.006, segments=1)

    # Top/Bottom corner structural frame strips for Rear (-X) and Bottom (-Z) openings
    # Bottom perimeter frame around the 140 mm fan opening (-Z)
    frame_w = 0.135
    add_box(col, "PSU_Bot_Frame_Front", (frame_w, PSU_W, wall_t), (HX - frame_w / 2.0, 0.0, -HZ + wall_t / 2.0), mats["chassis_charcoal"], bevel=0.008)
    add_box(col, "PSU_Bot_Frame_Rear", (frame_w, PSU_W, wall_t), (-HX + frame_w / 2.0, 0.0, -HZ + wall_t / 2.0), mats["chassis_charcoal"], bevel=0.008)
    add_box(col, "PSU_Bot_Frame_SideP", (PSU_L, frame_w, wall_t), (0.0, HY - frame_w / 2.0, -HZ + wall_t / 2.0), mats["chassis_charcoal"], bevel=0.008)
    add_box(col, "PSU_Bot_Frame_SideN", (PSU_L, frame_w, wall_t), (0.0, -HY + frame_w / 2.0, -HZ + wall_t / 2.0), mats["chassis_charcoal"], bevel=0.008)

    # Top spec label plate (+Z face)
    add_box(col, "PSU_Top_Spec_Decal", (1.28, 1.12, 0.004), (0.0, 0.0, HZ + 0.001), mats["decal_black"], bevel=0.002)
    add_text_mesh(col, "PSU_Top_Title", "CORSAIR RM750x SHIFT", 0.075, (0.0, 0.34, HZ + 0.004), (0.0, 0.0, 0.0), mats["white_print"])
    add_text_mesh(col, "PSU_Top_SKU", "CP-9020251-NA  |  RMN: RPS0159  |  750W 80 PLUS GOLD", 0.036, (0.0, 0.16, HZ + 0.004), (0.0, 0.0, 0.0), mats["silkscreen"])
    add_text_mesh(col, "PSU_Top_Rails", "+3.3V 20A  |  +5V 20A  |  +12V 62.5A (750W)  |  +5Vsb 3A", 0.032, (0.0, -0.04, HZ + 0.004), (0.0, 0.0, 0.0), mats["silkscreen"])


def build_brand_side_face(col, mats):
    """Build the -Y face (facing tempered glass) matching _12.png and _14.png: CORSAIR + RM750x SHIFT."""
    y_face = -HY - 0.002
    rot_front = (math.pi / 2.0, 0.0, 0.0)  # Local +Z -> -Y, +X -> +X, +Y -> +Z

    # Gloss/satin black recessed side decal plate
    add_box(col, "BrandSide_Decal_Plate", (PSU_L - 0.04, 0.006, 0.64), (0.0, y_face + 0.001, 0.0), mats["decal_black"], bevel=0.002)
    # Subtle metallic accent pinstripe lines top & bottom
    add_box(col, "BrandSide_Line_Top", (PSU_L - 0.06, 0.004, 0.006), (0.0, y_face - 0.001, 0.31), mats["chassis_panel"])
    add_box(col, "BrandSide_Line_Bot", (PSU_L - 0.06, 0.004, 0.006), (0.0, y_face - 0.001, -0.31), mats["chassis_panel"])

    # Left (-X): Corsair sail logo + CORSAIR text
    add_corsair_sail(col, "BrandSide_Sail", 0.085, (-0.64, y_face - 0.003, -0.04), rot_front, mats["white_print"])
    add_text_mesh(col, "BrandSide_CORSAIR", "CORSAIR", 0.068, (-0.43, y_face - 0.003, -0.045), rot_front, mats["white_print"])

    # Right (+X): Bold RM750x + vertical SHIFT
    add_text_mesh(col, "BrandSide_RM750x", "RM750x", 0.165, (0.34, y_face - 0.003, -0.03), rot_front, mats["white_print"], extrude=0.002)
    add_text_mesh(
        col,
        "BrandSide_SHIFT",
        "SHIFT",
        0.046,
        (0.685, y_face - 0.003, -0.03),
        (math.pi / 2.0, -math.pi / 2.0, 0.0),
        mats["silkscreen"],
        extrude=0.0015,
    )


def build_bottom_fan_and_grille(col, mats):
    """Build the -Z bottom 140mm FDB fan + signature Corsair triangular stamped grille (_01, _07)."""
    z_grille = -HZ + 0.012
    fan_r = 0.64  # ~128 mm visible opening for 140 mm fan

    # 1. Triangular-pattern stamped steel grille (3 sets of intersecting ribs at 0, +60, -60 deg)
    mesh = bpy.data.meshes.new("PSU_Fan_TriGrille")
    bm = bmesh.new()
    rib_w = 0.022
    rib_h = 0.022
    spacing = 0.155
    angles = [0.0, math.pi / 3.0, -math.pi / 3.0]

    for ang in angles:
        ca, sa = math.cos(ang), math.sin(ang)
        for k in range(-6, 7):
            d = k * spacing
            if abs(d) > fan_r + 0.06:
                continue
            half_len = math.sqrt(max(0.01, (fan_r + 0.06) ** 2 - d * d))
            # Bar along direction (ca, sa), shifted by perpendicular (-sa, ca) * d
            cx = -sa * d
            cy = ca * d
            b_verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
            bmesh.ops.scale(bm, vec=(half_len * 2.0, rib_w, rib_h), verts=b_verts)
            bmesh.ops.rotate(
                bm,
                cent=(0.0, 0.0, 0.0),
                matrix=Vector((0, 0, 1)).rotation_difference(Vector((0, 0, 1))).to_matrix(),
                verts=b_verts,
            )
            # Rotate around Z by ang
            for v in b_verts:
                rx = v.co.x * ca - v.co.y * sa + cx
                ry = v.co.x * sa + v.co.y * ca + cy
                v.co.x = rx
                v.co.y = ry
                v.co.z += z_grille

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    grille_obj = bpy.data.objects.new("PSU_Fan_TriGrille", mesh)
    grille_obj.data.materials.append(mats["chassis_charcoal"])
    col.objects.link(grille_obj)

    # Dark interior backing behind the 140mm fan blades
    add_cylinder(col, "PSU_Fan_Cavity", fan_r - 0.02, 0.04, (0.0, 0.0, -HZ + 0.14), mats["chassis_dark"], segments=36)

    # 2. Central hexagonal Corsair hub (visible through center of triangular grille)
    add_cylinder(col, "PSU_Fan_Hub", 0.19, 0.045, (0.0, 0.0, -HZ + 0.056), mats["fan_hub"], segments=6)
    add_corsair_sail(
        col,
        "PSU_Fan_Hub_Sail",
        0.13,
        (0.0, 0.0, -HZ + 0.030),
        (math.pi, 0.0, 0.0),
        mats["silkscreen"],
        depth=0.004,
    )

    # 3. 7 frosted-white curved/angled FDB fan blades (matching _01.png & _07.png)
    blade_mesh = bpy.data.meshes.new("PSU_Fan_Blades")
    bm_b = bmesh.new()
    num_blades = 7
    for i in range(num_blades):
        ang = (i * 2.0 * math.pi) / num_blades
        ca, sa = math.cos(ang), math.sin(ang)
        bv = bmesh.ops.create_cube(bm_b, size=1.0)["verts"]
        bmesh.ops.scale(bm_b, vec=(0.44, 0.21, 0.016), verts=bv)
        # Pitch blade 22 deg around X so it catches studio light realistically
        pitch = math.radians(22)
        cp, sp = math.cos(pitch), math.sin(pitch)
        for v in bv:
            # Shift radially outward from hub
            x0 = v.co.x + 0.37
            y0 = v.co.y * cp - v.co.z * sp
            z0 = v.co.y * sp + v.co.z * cp
            # Rotate around Z by blade angle
            v.co.x = x0 * ca - y0 * sa
            v.co.y = x0 * sa + y0 * ca
            v.co.z = z0 + (-HZ + 0.064)
    bm_b.normal_update()
    bm_b.to_mesh(blade_mesh)
    bm_b.free()
    blades_obj = bpy.data.objects.new("PSU_Fan_Blades", blade_mesh)
    blades_obj.data.materials.append(mats["fan_frosted"])
    col.objects.link(blades_obj)

    # 4 corner recessed fan mounting screws on -Z face
    for sx in (-0.63, 0.63):
        for sy in (-0.61, 0.61):
            add_hex_screw(
                col,
                f"Fan_Screw_{'P' if sx > 0 else 'N'}_{'P' if sy > 0 else 'N'}",
                (sx, sy, -HZ - 0.001),
                (math.pi, 0.0, 0.0),
                mats,
                radius=0.042,
            )


def build_rear_ac_exhaust_face(col, mats):
    """
    Build the -X Rear AC Exhaust Face matching _15.png & _01.png (Fan DOWN orientation):
      - Left (+Y, Type-5 side): Triangular exhaust vent mesh
      - Mid-Right (-Y side): Vertical O/I rocker switch + white Corsair sail logo below
      - Far Right (-Y side): IEC C14 3-prong AC power inlet + 2 mounting screws
      - 4 ATX case mounting screw holes at corners
    """
    x_face = -HX
    wall_t = 0.028

    # Solid steel perimeter + right-side AC/switch mounting plate
    # Right solid half (Y: -0.75 .. -0.10)
    add_box(col, "Rear_Solid_Right", (wall_t, 0.65, PSU_H), (x_face + wall_t / 2.0, -0.425, 0.0), mats["chassis_charcoal"], bevel=0.010)
    # Top/Bottom/Left frame strips framing the triangular exhaust vent (Y: -0.10 .. +0.75)
    add_box(col, "Rear_Frame_Top", (wall_t, 0.90, 0.095), (x_face + wall_t / 2.0, 0.30, HZ - 0.0475), mats["chassis_charcoal"], bevel=0.008)
    add_box(col, "Rear_Frame_Bot", (wall_t, 0.90, 0.115), (x_face + wall_t / 2.0, 0.30, -HZ + 0.0575), mats["chassis_charcoal"], bevel=0.008)
    add_box(col, "Rear_Frame_Left", (wall_t, 0.105, PSU_H), (x_face + wall_t / 2.0, HY - 0.0525, 0.0), mats["chassis_charcoal"], bevel=0.008)

    # Triangular exhaust mesh across Y in [-0.08, +0.64], Z in [-0.31, +0.33]
    mesh = bpy.data.meshes.new("Rear_Exhaust_TriMesh")
    bm = bmesh.new()
    y_min, y_max = -0.09, 0.65
    z_min, z_max = -0.32, 0.34
    yc = (y_min + y_max) / 2.0
    zc = (z_min + z_max) / 2.0
    rib_w = 0.011
    rib_t = 0.016
    spacing = 0.058

    for ang in (0.0, math.pi / 3.0, -math.pi / 3.0):
        ca, sa = math.cos(ang), math.sin(ang)
        for k in range(-12, 13):
            d = k * spacing
            # Clip line segment to rectangle [y_min..y_max] x [z_min..z_max]
            # Line: p(t) = (yc - sa*d + ca*t, zc + ca*d + sa*t)
            t_lo, t_hi = -1.0, 1.0
            y0, z0 = yc - sa * d, zc + ca * d
            valid = True
            for p0, dir_c, lo, hi in [(y0, ca, y_min, y_max), (z0, sa, z_min, z_max)]:
                if abs(dir_c) < 1e-6:
                    if p0 < lo or p0 > hi:
                        valid = False
                        break
                else:
                    t1 = (lo - p0) / dir_c
                    t2 = (hi - p0) / dir_c
                    if t1 > t2:
                        t1, t2 = t2, t1
                    t_lo = max(t_lo, t1)
                    t_hi = min(t_hi, t2)
            if not valid or t_hi - t_lo < 0.02:
                continue
            tm = (t_lo + t_hi) / 2.0
            seg_len = t_hi - t_lo
            ym = y0 + ca * tm
            zm = z0 + sa * tm
            bv = bmesh.ops.create_cube(bm, size=1.0)["verts"]
            bmesh.ops.scale(bm, vec=(rib_t, seg_len, rib_w), verts=bv)
            for v in bv:
                # Rotate (v.co.y, v.co.z) by ang
                ry = v.co.y * ca - v.co.z * sa + ym
                rz = v.co.y * sa + v.co.z * ca + zm
                v.co.x += x_face + 0.010
                v.co.y = ry
                v.co.z = rz

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    vent_obj = bpy.data.objects.new("Rear_Exhaust_TriMesh", mesh)
    vent_obj.data.materials.append(mats["chassis_charcoal"])
    col.objects.link(vent_obj)

    # Vertical O / I Rocker Switch (mid-right: Y = -0.27, Z = 0.02)
    sw_y, sw_z = -0.27, 0.02
    add_box(col, "Rear_Switch_Frame", (0.032, 0.145, 0.215), (x_face - 0.008, sw_y, sw_z), mats["plastic_black"], bevel=0.005)
    add_box(col, "Rear_Switch_Recess", (0.020, 0.105, 0.175), (x_face - 0.016, sw_y, sw_z), mats["plastic_cavity"])
    # Tilted rocker paddle (switched ON)
    add_box(
        col,
        "Rear_Switch_Paddle",
        (0.036, 0.095, 0.155),
        (x_face - 0.024, sw_y, sw_z),
        mats["plastic_black"],
        bevel=0.004,
        rotation=(0.0, math.radians(-10), 0.0),
    )
    rot_rear = (math.pi / 2.0, 0.0, -math.pi / 2.0)  # Local +Z -> -X, +X -> -Y, +Y -> +Z
    add_text_mesh(col, "Rear_Switch_I", "I", 0.042, (x_face - 0.052, sw_y, sw_z + 0.042), rot_rear, mats["white_print"])
    add_text_mesh(col, "Rear_Switch_O", "O", 0.040, (x_face - 0.046, sw_y, sw_z - 0.040), rot_rear, mats["white_print"])

    # White Corsair sail logo directly below the rocker switch (matching _15.png)
    add_corsair_sail(col, "Rear_Corsair_Sail", 0.12, (x_face - 0.003, sw_y, -0.21), rot_rear, mats["white_print"])

    # IEC C14 3-Prong AC Power Inlet (far right: Y = -0.52, Z = 0.02)
    ac_y, ac_z = -0.52, 0.02
    add_box(col, "Rear_AC_Flange", (0.030, 0.21, 0.34), (x_face - 0.008, ac_y, ac_z), mats["plastic_black"], bevel=0.012)
    add_box(col, "Rear_AC_Cavity", (0.035, 0.155, 0.235), (x_face - 0.010, ac_y, ac_z), mats["plastic_cavity"], bevel=0.006)
    # 3 metallic C14 blades (top-center ground, bottom-left & bottom-right live/neutral)
    add_box(col, "Rear_AC_Prong_Gnd", (0.045, 0.018, 0.042), (x_face - 0.006, ac_y - 0.034, ac_z), mats["ac_prong"])
    add_box(col, "Rear_AC_Prong_L", (0.045, 0.018, 0.042), (x_face - 0.006, ac_y + 0.032, ac_z + 0.056), mats["ac_prong"])
    add_box(col, "Rear_AC_Prong_N", (0.045, 0.018, 0.042), (x_face - 0.006, ac_y + 0.032, ac_z - 0.056), mats["ac_prong"])
    # 2 small flange mounting screws above & below AC inlet
    add_hex_screw(col, "Rear_AC_Screw_Top", (x_face - 0.021, ac_y, ac_z + 0.145), (0.0, -math.pi / 2.0, 0.0), mats, radius=0.016)
    add_hex_screw(col, "Rear_AC_Screw_Bot", (x_face - 0.021, ac_y, ac_z - 0.145), (0.0, -math.pi / 2.0, 0.0), mats, radius=0.016)

    # 4 ATX case mounting screw holes at corners of rear panel
    for sy, sz in [(0.68, 0.36), (-0.68, 0.36), (0.68, -0.36), (-0.68, -0.36)]:
        add_cylinder(col, f"Rear_ATX_Mount_{sy:.2f}_{sz:.2f}", 0.024, 0.016, (x_face + 0.002, sy, sz), mats["plastic_cavity"], segments=14, rotation=(0.0, math.pi / 2.0, 0.0))


def add_type5_socket(col, name, cols, rows, cx, cz, mats, latch_side="top"):
    """
    Build a true hollow Corsair Type 5 Micro-Fit modular socket on the +Y panel:
      - cols along X, rows along Z
      - Micro-Fit 3.0 mm pitch (0.030 Blender units per cell)
      - Outer housing wall + latch cutout + recessed dark cavity + individual pin cells & metallic pins
    """
    pitch = 0.032
    cell_w = 0.024
    wall = 0.010
    w = cols * pitch + wall * 2.0
    h = rows * pitch + wall * 2.0
    y_panel = HY - 0.006

    # Panel cutout dark recess behind socket
    cut_w = w + 0.016
    cut_h = h + 0.016
    add_box(col, f"{name}_Cutout", (cut_w, 0.024, cut_h), (cx, y_panel - 0.006, cz), mats["plastic_cavity"])

    # Latch notch cutout on the specified side (+X = left on +Y view, -X = right, +Z = top, -Z = bottom)
    if latch_side == "left":
        add_box(col, f"{name}_LatchCut", (0.036, 0.022, 0.064), (cx + w / 2.0 + 0.014, y_panel - 0.005, cz), mats["plastic_cavity"])
    elif latch_side == "right":
        add_box(col, f"{name}_LatchCut", (0.036, 0.022, 0.064), (cx - w / 2.0 - 0.014, y_panel - 0.005, cz), mats["plastic_cavity"])
    elif latch_side == "top":
        add_box(col, f"{name}_LatchCut", (0.064, 0.022, 0.036), (cx, y_panel - 0.005, cz + h / 2.0 + 0.014), mats["plastic_cavity"])
    elif latch_side == "bottom":
        add_box(col, f"{name}_LatchCut", (0.064, 0.022, 0.036), (cx, y_panel - 0.005, cz - h / 2.0 - 0.014), mats["plastic_cavity"])

    # Outer socket shroud housing (4 perimeter walls around hollow interior, slightly proud of panel)
    depth = 0.032
    y_mid = y_panel - 0.002
    add_box(col, f"{name}_Wall_T", (w, depth, wall), (cx, y_mid, cz + h / 2.0 - wall / 2.0), mats["socket_wall"])
    add_box(col, f"{name}_Wall_B", (w, depth, wall), (cx, y_mid, cz - h / 2.0 + wall / 2.0), mats["socket_wall"])
    add_box(col, f"{name}_Wall_L", (wall, depth, h), (cx + w / 2.0 - wall / 2.0, y_mid, cz), mats["socket_wall"])
    add_box(col, f"{name}_Wall_R", (wall, depth, h), (cx - w / 2.0 + wall / 2.0, y_mid, cz), mats["socket_wall"])

    # Individual pin cell dividers + metallic contact pins combined into 2 lightweight meshes per socket
    grid_mesh = bpy.data.meshes.new(f"{name}_Grid")
    bm_g = bmesh.new()
    pins_mesh = bpy.data.meshes.new(f"{name}_Pins")
    bm_p = bmesh.new()

    x_start = cx - (cols - 1) * pitch / 2.0
    z_start = cz - (rows - 1) * pitch / 2.0

    # Internal grid ribs between columns and rows
    for ci in range(cols - 1):
        rx = x_start + (ci + 0.5) * pitch
        bv = bmesh.ops.create_cube(bm_g, size=1.0)["verts"]
        bmesh.ops.scale(bm_g, vec=(0.006, depth - 0.004, h - wall * 2.0), verts=bv)
        bmesh.ops.translate(bm_g, vec=(rx, y_mid, cz), verts=bv)

    for ri in range(rows - 1):
        rz = z_start + (ri + 0.5) * pitch
        bv = bmesh.ops.create_cube(bm_g, size=1.0)["verts"]
        bmesh.ops.scale(bm_g, vec=(w - wall * 2.0, depth - 0.004, 0.006), verts=bv)
        bmesh.ops.translate(bm_g, vec=(cx, y_mid, rz), verts=bv)

    # Metallic Micro-Fit pins inside every cell
    for ci in range(cols):
        for ri in range(rows):
            px = x_start + ci * pitch
            pz = z_start + ri * pitch
            pv = bmesh.ops.create_cube(bm_p, size=1.0)["verts"]
            bmesh.ops.scale(bm_p, vec=(0.007, 0.024, 0.007), verts=pv)
            bmesh.ops.translate(bm_p, vec=(px, y_mid + 0.002, pz), verts=pv)

    bm_g.normal_update()
    bm_g.to_mesh(grid_mesh)
    bm_g.free()
    g_obj = bpy.data.objects.new(f"{name}_Grid", grid_mesh)
    g_obj.data.materials.append(mats["socket_wall"])
    col.objects.link(g_obj)

    bm_p.normal_update()
    bm_p.to_mesh(pins_mesh)
    bm_p.free()
    p_obj = bpy.data.objects.new(f"{name}_Pins", pins_mesh)
    p_obj.data.materials.append(mats["pin_metal"])
    col.objects.link(p_obj)


def build_side_type5_panel(col, mats):
    """
    Build the exact 10-port RM750x SHIFT Type-5 Micro-Fit Side Panel (+Y face) matching _03.png & _13.png:
      Viewing +Y from outside (+Z UP): +X is LEFT (front of case), -X is RIGHT (rear AC end).
      - MOTHERBOARD (Left):
          1) 18-pin (2x9) vertical at X=+0.55, Z=+0.11 (latch left/+X)
          2) 10-pin (2x5) vertical at X=+0.41, Z=+0.17 (latch left/+X)
      - SATA / PATA (Top Row, 4x 6-pin horizontal, latches top/+Z):
          X = +0.26, +0.09, -0.08, -0.25 at Z=+0.205
      - PCIe / CPU (Lower Row, 4x 8-pin):
          1) Vertical 8-pin (2x4) at X=+0.41, Z=-0.04 (latch left/+X)
          2) Vertical 8-pin (2x4) at X=+0.23, Z=-0.04 (latch left/+X)
          3) Horizontal 8-pin (4x2) at X=-0.18, Z=-0.05 (latch bottom/-Z)
          4) Horizontal 8-pin (4x2) at X=-0.37, Z=-0.05 (latch bottom/-Z)
    """
    # 1. MOTHERBOARD (18-pin + 10-pin)
    add_type5_socket(col, "Type5_ATX_18pin", 2, 9, 0.56, 0.11, mats, latch_side="left")
    add_type5_socket(col, "Type5_ATX_10pin", 2, 5, 0.41, 0.175, mats, latch_side="left")

    # 2. SATA / PATA (4x 6-pin horizontal)
    for idx, sx in enumerate([0.26, 0.09, -0.08, -0.25], start=1):
        add_type5_socket(col, f"Type5_SATA_PATA_{idx}", 3, 2, sx, 0.21, mats, latch_side="top")

    # 3. PCIe / CPU (2x vertical 8-pin + 2x horizontal 8-pin)
    add_type5_socket(col, "Type5_CPU_PCIe_1", 2, 4, 0.41, -0.04, mats, latch_side="left")
    add_type5_socket(col, "Type5_CPU_PCIe_2", 2, 4, 0.23, -0.04, mats, latch_side="left")
    add_type5_socket(col, "Type5_CPU_PCIe_3", 4, 2, -0.21, -0.05, mats, latch_side="bottom")
    add_type5_socket(col, "Type5_CPU_PCIe_4", 4, 2, -0.41, -0.05, mats, latch_side="bottom")

    # Silkscreen labels on +Y panel (facing +Y, +Z up -> rot = (pi/2, 0, pi))
    y_txt = HY - 0.0055
    rot_type5 = (math.pi / 2.0, 0.0, math.pi)
    add_text_mesh(col, "Label_MOTHERBOARD", "MOTHERBOARD", 0.032, (0.49, y_txt, -0.22), rot_type5, mats["silkscreen"])
    add_text_mesh(col, "Label_SATA_PATA", "SATA / PATA", 0.032, (0.01, y_txt, 0.075), rot_type5, mats["silkscreen"])
    add_text_mesh(col, "Label_PCIe_CPU", "PCIe / CPU", 0.032, (0.01, y_txt, -0.22), rot_type5, mats["silkscreen"])
    add_text_mesh(
        col,
        "Label_Type5_Warning",
        "DESIGNED FOR USE WITH GENUINE CORSAIR TYPE 5 CABLE SETS ONLY",
        0.018,
        (0.0, y_txt, -0.295),
        rot_type5,
        mats["silkscreen"],
    )

    # Panel screws matching _03.png & _13.png:
    # 4 corner dark hex screws + 2 mid-lower silver Phillips screws
    rot_y_pos = (-math.pi / 2.0, 0.0, 0.0)
    for sx, sz in [(0.72, 0.26), (-0.72, 0.26), (0.72, -0.24), (-0.72, -0.24)]:
        add_hex_screw(col, f"Type5_CornerScrew_{sx:.2f}_{sz:.2f}", (sx, HY - 0.005, sz), rot_y_pos, mats, radius=0.024)
    for sx in (0.64, -0.64):
        add_hex_screw(col, f"Type5_MidScrew_{'L' if sx > 0 else 'R'}", (sx, HY - 0.004, -0.14), rot_y_pos, mats, radius=0.028, silver=True)


def setup_studio_preview():
    light_col = get_or_create_collection("Studio_Lighting")

    def add_area(name, loc, target, energy, size, color=(1.0, 1.0, 1.0)):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        light_col.objects.link(lobj)

    add_area("Key_Light", (2.8, 3.6, 2.2), (0, 0, 0), 220, 3.0, (1.0, 0.98, 0.96))
    add_area("Fill_Light", (-3.2, -2.8, -1.8), (0, 0, 0), 140, 3.5, (0.88, 0.94, 1.0))
    add_area("Rim_Light", (-2.6, 2.2, 2.5), (0, 0, 0), 110, 2.5, (1.0, 1.0, 1.0))

    cam_data = bpy.data.cameras.new("Preview_Camera")
    cam_obj = bpy.data.objects.new("Preview_Camera", cam_data)
    cam_obj.location = (-2.0, 2.6, 1.4)
    direction = Vector((0.0, 0.0, 0.0)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    light_col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj


def export_glb(psu_col):
    os.makedirs(os.path.dirname(EXPORT_GLB), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in psu_col.objects:
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=EXPORT_GLB,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )


def main():
    clear_scene()
    mats = create_materials()
    psu_col = get_or_create_collection("Corsair_RM750x_SHIFT")

    build_chassis_shell(psu_col, mats)
    build_brand_side_face(psu_col, mats)
    build_bottom_fan_and_grille(psu_col, mats)
    build_rear_ac_exhaust_face(psu_col, mats)
    build_side_type5_panel(psu_col, mats)

    setup_studio_preview()

    os.makedirs(os.path.dirname(SAVE_BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=SAVE_BLEND)
    export_glb(psu_col)

    print(
        f"Built Corsair RM750x SHIFT ({len(psu_col.objects)} objects). "
        f"Saved {SAVE_BLEND} and exported {EXPORT_GLB}."
    )


main()
