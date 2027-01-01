"""
MSI MAG X870E TOMAHAWK WIFI — Reference-Accurate Procedural Blender Model & GLB Exporter.

Built directly against the official front layout of the MSI MAG X870E TOMAHAWK WIFI:
  - ATX PCB: 243.84 mm wide (X: -1.2192..+1.2192) x 304.80 mm tall (Z: -1.5240..+1.5240)
  - 1 Blender unit = 100 mm (0.1 m)
  - Front component side faces -Y in Blender so glTF export (export_yup=True) maps:
      Blender +X -> Three.js +X (right: DDR5, EZ Debug, ATX_PWR1, EZ PCIe Release, Chipset)
      Blender +Z -> Three.js +Y (up: CPU_PWR1/2, Top VRM MAG heatsink)
      Blender -Y -> Three.js +Z (front: facing tempered glass)
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

# Output paths (absolute so it works whether run via MCP socket or CLI)
REPO_ROOT = r"D:\workspace\02_PYTHON\my-specifications"
EXPORT_GLB = os.path.join(REPO_ROOT, "public", "models", "motherboard.glb")
SAVE_BLEND = os.path.join(REPO_ROOT, "assets", "blender", "motherboard.blend")

# ATX dimensions in Blender units (1 unit = 100 mm)
PCB_W = 2.4384   # 243.84 mm
PCB_H = 3.0480   # 304.80 mm
PCB_T = 0.0180   # 1.8 mm (slightly thickened for clean Z-buffer precision in WebGL)
FRONT_Y = -PCB_T / 2.0  # Component mounting plane (components extend into -Y)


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
        "pcb": make_material("PCB_MatteBlack", (0.020, 0.022, 0.025), metallic=0.06, roughness=0.56),
        "pcb_silk": make_material("PCB_Silkscreen", (0.38, 0.40, 0.42), metallic=0.10, roughness=0.50),
        "gunmetal": make_material("Heatsink_Gunmetal", (0.052, 0.056, 0.062), metallic=0.80, roughness=0.34),
        "gunmetal_dark": make_material("Heatsink_Charcoal", (0.026, 0.028, 0.032), metallic=0.72, roughness=0.40),
        "gunmetal_mid": make_material("Heatsink_MidGrey", (0.095, 0.102, 0.112), metallic=0.84, roughness=0.30),
        "steel": make_material("Steel_Armor", (0.64, 0.67, 0.71), metallic=0.95, roughness=0.22),
        "chrome": make_material("Chrome_Silver", (0.82, 0.84, 0.87), metallic=0.98, roughness=0.14),
        "gold": make_material("Gold_Plating", (0.84, 0.64, 0.18), metallic=0.96, roughness=0.24),
        "mag_lime": make_material("MAG_Chartreuse", (0.58, 0.76, 0.07), metallic=0.18, roughness=0.34),
        "plastic_black": make_material("Plastic_Black", (0.018, 0.020, 0.022), metallic=0.0, roughness=0.46),
        "plastic_cavity": make_material("Plastic_DeepCavity", (0.005, 0.005, 0.006), metallic=0.0, roughness=0.85),
        "plastic_grey": make_material("Plastic_DarkGrey", (0.075, 0.080, 0.088), metallic=0.0, roughness=0.44),
        "pcie_pwr_grey": make_material("PCIE_PWR_LightGrey", (0.48, 0.50, 0.52), metallic=0.0, roughness=0.44),
        "plastic_white": make_material("Header_White", (0.82, 0.84, 0.86), metallic=0.0, roughness=0.42),
        "choke": make_material("VRM_Choke", (0.055, 0.058, 0.064), metallic=0.42, roughness=0.52),
        "cap_silver": make_material("Cap_SolidSilver", (0.56, 0.58, 0.62), metallic=0.88, roughness=0.28),
        "cap_gold": make_material("Cap_AudioGold", (0.78, 0.56, 0.12), metallic=0.85, roughness=0.26),
        "debug_bg": make_material("Debug_Screen_BG", (0.025, 0.025, 0.028), metallic=0.05, roughness=0.20),
        "debug_seg": make_material(
            "Debug_LED_White",
            (0.92, 0.94, 0.96),
            metallic=0.0,
            roughness=0.2,
            emission=(0.85, 0.92, 1.0),
            emission_strength=1.4,
        ),
        "smd_led": make_material("Debug_SMD_LED", (0.75, 0.78, 0.80), metallic=0.1, roughness=0.25),
        "usb_red": make_material("USB_10G_Red", (0.72, 0.06, 0.06), metallic=0.0, roughness=0.38),
        "usb_blue": make_material("USB_5G_Blue", (0.04, 0.24, 0.68), metallic=0.0, roughness=0.38),
        "backplate_steel": make_material("AM5_Backplate_Steel", (0.22, 0.24, 0.27), metallic=0.90, roughness=0.32),
        "solder_trace": make_material("PCB_Back_Solder", (0.42, 0.44, 0.47), metallic=0.88, roughness=0.30),
    }


def add_box(
    col,
    name: str,
    size: tuple,
    center: tuple,
    mat,
    bevel: float = 0.0,
    segments: int = 2,
    rotation: tuple = (0.0, 0.0, 0.0),
):
    """Create a box with optional bevel, placed at center (x, y, z)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            segments=segments,
            affect="EDGES",
            clamp_overlap=True,
        )
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_box_front(
    col,
    name: str,
    w: float,
    h: float,
    depth: float,
    x: float,
    z: float,
    mat,
    y_offset: float = 0.0,
    bevel: float = 0.0,
    segments: int = 2,
    rot_y: float = 0.0,
):
    """Place a box sitting on the front PCB surface (-Y side), protruding forward by `depth`."""
    cy = FRONT_Y - y_offset - depth / 2.0
    return add_box(
        col,
        name,
        (w, depth, h),
        (x, cy, z),
        mat,
        bevel=bevel,
        segments=segments,
        rotation=(0.0, rot_y, 0.0),
    )


def add_cylinder_front(
    col,
    name: str,
    radius: float,
    depth: float,
    x: float,
    z: float,
    mat,
    y_offset: float = 0.0,
    vertices: int = 16,
):
    """Place a cylinder perpendicular to the PCB (axis along Y), protruding into -Y."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=vertices,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    cy = FRONT_Y - y_offset - depth / 2.0
    obj.location = (x, cy, z)
    obj.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_text_front(
    col,
    name: str,
    body: str,
    x: float,
    z: float,
    size: float,
    mat,
    y_offset: float = 0.0,
    extrude: float = 0.002,
    rot_y: float = 0.0,
):
    """Create crisp 3D lettering converted to mesh so it exports cleanly to GLB."""
    curve = bpy.data.curves.new(name=f"{name}_curve", type="FONT")
    curve.body = body
    curve.size = size
    curve.extrude = extrude
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.resolution_u = 3

    tmp_obj = bpy.data.objects.new(f"{name}_tmp", curve)
    col.objects.link(tmp_obj)
    tmp_obj.rotation_euler = (math.pi / 2.0, rot_y, 0.0)
    tmp_obj.location = (x, FRONT_Y - y_offset - extrude, z)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj)
    mesh.name = name

    col.objects.unlink(tmp_obj)
    bpy.data.objects.remove(tmp_obj)
    bpy.data.curves.remove(curve)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (x, FRONT_Y - y_offset - extrude, z)
    obj.rotation_euler = (math.pi / 2.0, rot_y, 0.0)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_mag_hex_emblem(col, prefix: str, x: float, z: float, scale: float, y_offset: float, mat):
    """Build the iconic MSI MAG hexagonal double-chevron emblem in 3D."""
    bar_len = 0.56 * scale
    bar_w = 0.075 * scale
    r = 0.46 * scale
    depth = 0.008
    for i in range(6):
        ang = math.radians(i * 60 + 30)
        bx = x + math.cos(ang) * r
        bz = z + math.sin(ang) * r
        add_box_front(
            col,
            f"{prefix}_Hex_{i}",
            bar_len,
            bar_w,
            depth,
            bx,
            bz,
            mat,
            y_offset=y_offset,
            rot_y=-(ang + math.pi / 2.0),
        )
    for idx, dx in enumerate([-0.14, 0.0, 0.14]):
        add_box_front(
            col,
            f"{prefix}_Bar_{idx}",
            0.07 * scale,
            0.48 * scale,
            depth,
            x + dx * scale,
            z,
            mat,
            y_offset=y_offset,
            rot_y=math.radians(28),
        )


def add_dot_cluster(
    col,
    prefix: str,
    x: float,
    z: float,
    y_offset: float,
    mat,
    cols: int = 3,
    rows: int = 2,
    spacing: float = 0.042,
):
    idx = 0
    for r in range(rows):
        row_cols = cols - (r % 2)
        for c in range(row_cols):
            dx = (c - (row_cols - 1) / 2.0) * spacing
            dz = (r - (rows - 1) / 2.0) * (spacing * 0.86)
            add_cylinder_front(col, f"{prefix}_Dot_{idx}", 0.013, 0.006, x + dx, z + dz, mat, y_offset=y_offset, vertices=6)
            idx += 1


def build_pcb(col, mats):
    # Main 8-layer matte black ATX PCB
    add_box(col, "PCB_Main", (PCB_W, PCB_T, PCB_H), (0.0, 0.0, 0.0), mats["pcb"], bevel=0.004, segments=1)

    # Diagonal gold audio isolation line at bottom-left corner
    add_box_front(col, "PCB_Audio_IsoLine", 0.34, 0.010, 0.002, -1.04, -1.36, mats["gold"], rot_y=math.radians(-45))

    # 9 Standard ATX Standoff Mounting Holes (cleanly clear of headers)
    standoff_coords = [
        (-1.12, 1.42), (-0.10, 1.42), (1.13, 1.42),
        (-1.12, 0.04), (-0.10, 0.04), (1.13, 0.04),
        (-1.14, -1.36), (-0.06, -1.40), (1.14, -1.36),
    ]
    for idx, (sx, sz) in enumerate(standoff_coords, start=1):
        add_cylinder_front(col, f"Mount_Ring_{idx}", 0.034, 0.004, sx, sz, mats["steel"], vertices=16)
        add_cylinder_front(col, f"Mount_Hole_{idx}", 0.017, 0.006, sx, sz, mats["plastic_black"], vertices=12)

    # Vertical PCB silkscreen model name in clean gap between VRM caps and AM5 socket
    add_text_front(
        col,
        "PCB_Silk_ModelName",
        "MAG X870E TOMAHAWK WIFI",
        -0.23,
        0.60,
        0.040,
        mats["pcb_silk"],
        y_offset=0.002,
        extrude=0.001,
        rot_y=math.radians(-90),
    )


def add_trapezoid_front(
    col,
    name: str,
    w_bot: float,
    w_top: float,
    h: float,
    depth: float,
    x: float,
    z: float,
    mat,
    y_offset: float = 0.0,
    bevel: float = 0.0,
):
    """Create a chamfered trapezoidal prism extruded toward -Y (front of PCB)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    y0 = FRONT_Y - y_offset
    y1 = y0 - depth
    hb = w_bot / 2.0
    ht = w_top / 2.0
    hh = h / 2.0
    v_back = [
        bm.verts.new((x - hb, y0, z - hh)),
        bm.verts.new((x + hb, y0, z - hh)),
        bm.verts.new((x + ht, y0, z + hh)),
        bm.verts.new((x - ht, y0, z + hh)),
    ]
    v_front = [
        bm.verts.new((x - hb, y1, z - hh)),
        bm.verts.new((x + hb, y1, z - hh)),
        bm.verts.new((x + ht, y1, z + hh)),
        bm.verts.new((x - ht, y1, z + hh)),
    ]
    bm.faces.new(v_back[::-1])
    bm.faces.new(v_front)
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new([v_back[i], v_back[ni], v_front[ni], v_front[i]])
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def build_rear_io_panel(col, mats):
    """Build the exact Rear I/O port grid facing -X per official photo mainboard_MSI_MAG_X870E_TOMAHAWK_WIFI_04.webp."""
    px = -1.246  # Exterior face of Rear_IO_Shield (Y runs from FRONT_Y=-0.01 to FRONT_Y-0.36=-0.37)
    # 4 Y-lanes across the 0.36 shield depth: y_pcb (nearest PCB) -> y_out (outermost front)
    y_pcb = FRONT_Y - 0.075
    y_mid1 = FRONT_Y - 0.145
    y_mid2 = FRONT_Y - 0.220
    y_out = FRONT_Y - 0.295

    # Silver metallic outer bezel frame around the dark gunmetal I/O shield
    frame_t = 0.016
    add_box(col, "RearIO_Frame_Top", (0.018, 0.36, frame_t), (px, FRONT_Y - 0.18, 1.565), mats["steel"])
    add_box(col, "RearIO_Frame_Bot", (0.018, 0.36, frame_t), (px, FRONT_Y - 0.18, -0.045), mats["steel"])
    add_box(col, "RearIO_Frame_Front", (0.018, frame_t, 1.62), (px, FRONT_Y - 0.355, 0.76), mats["steel"])
    add_box(col, "RearIO_Frame_Back", (0.018, frame_t, 1.62), (px, FRONT_Y - 0.008, 0.76), mats["steel"])

    def add_io_port(name, z_pos, y_pos, h_z, d_y, shell_mat, tongue_mat=None):
        add_box(col, f"{name}_Shell", (0.018, d_y, h_z), (px, y_pos, z_pos), shell_mat, bevel=0.002, segments=1)
        add_box(
            col,
            f"{name}_Cavity",
            (0.014, max(0.012, d_y - 0.016), max(0.012, h_z - 0.016)),
            (px - 0.004, y_pos, z_pos),
            mats["plastic_cavity"],
        )
        if tongue_mat is not None:
            add_box(
                col,
                f"{name}_Tongue",
                (0.014, max(0.010, d_y - 0.024), max(0.012, h_z * 0.34)),
                (px - 0.006, y_pos + d_y * 0.08, z_pos),
                tongue_mat,
            )

    def add_io_round(name, z_pos, y_pos, radius, depth, mat):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=16, radius1=radius, radius2=radius, depth=depth
        )
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = (px - depth * 0.4, y_pos, z_pos)
        obj.rotation_euler = (0.0, math.pi / 2.0, 0.0)
        obj.data.materials.append(mat)
        col.objects.link(obj)
        return obj

    # Row 1 (Top): Flash BIOS & Clear CMOS recessed buttons (near PCB) + silver 'MAG' badge on outer half
    add_io_round("RearIO_Btn_ClearCMOS", 1.44, y_pcb + 0.02, 0.022, 0.022, mats["steel"])
    add_io_round("RearIO_Btn_FlashBIOS", 1.44, y_pcb - 0.04, 0.022, 0.022, mats["steel"])
    add_box(col, "RearIO_MAG_Badge", (0.006, 0.14, 0.065), (px - 0.006, y_out + 0.02, 1.42), mats["steel"])

    # Row 2: HDMI 2.1 (near PCB)
    add_io_port("RearIO_HDMI", 1.29, y_pcb, 0.140, 0.056, mats["steel"], tongue_mat=mats["plastic_black"])

    # Row 3: USB4 40G Type-C #1 (near PCB) + USB 10G Type-A Red / Flash BIOS (mid)
    add_io_port("RearIO_USB4_C1", 1.11, y_pcb, 0.095, 0.038, mats["chrome"], tongue_mat=mats["plastic_black"])
    add_io_port("RearIO_USB10G_Red1", 1.11, y_mid1 - 0.015, 0.135, 0.060, mats["steel"], tongue_mat=mats["usb_red"])

    # Row 4: USB4 40G Type-C #2 (near PCB) + 3x stacked USB 5G Type-A Blue
    add_io_port("RearIO_USB4_C2", 0.90, y_pcb, 0.095, 0.038, mats["chrome"], tongue_mat=mats["plastic_black"])
    for idx, yb in enumerate([y_mid1 - 0.01, y_mid2 - 0.005, y_out + 0.005], start=1):
        add_io_port(f"RearIO_USB5G_Blue{idx}", 0.90, yb, 0.135, 0.056, mats["steel"], tongue_mat=mats["usb_blue"])

    # Row 5: 4x stacked USB 2.0 Type-A Black (2x2 stack across the shield depth)
    for idx, yb in enumerate([y_pcb, y_mid1, y_mid2, y_out], start=1):
        add_io_port(f"RearIO_USB2_Black{idx}", 0.69, yb, 0.135, 0.054, mats["steel"], tongue_mat=mats["plastic_black"])

    # Row 6: USB-C 10G (near PCB) + USB 10G Type-A Red (mid) + 5G LAN RJ45 (outer)
    add_io_port("RearIO_USBC_10G", 0.47, y_pcb, 0.095, 0.038, mats["chrome"], tongue_mat=mats["plastic_black"])
    add_io_port("RearIO_USB10G_Red2", 0.47, y_mid1 - 0.01, 0.135, 0.058, mats["steel"], tongue_mat=mats["usb_red"])
    add_io_port("RearIO_LAN_5G", 0.47, y_out + 0.025, 0.155, 0.135, mats["steel"])

    # Row 7: Dual Wi-Fi 7 EZ-Antenna Quick-Connect Coaxial Jacks (gold/chrome)
    for idx, yw in enumerate([y_mid1 - 0.01, y_out + 0.01], start=1):
        add_io_round(f"RearIO_WiFi7_Nut_{idx}", 0.25, yw, 0.040, 0.038, mats["gold"])
        add_io_round(f"RearIO_WiFi7_Pin_{idx}", 0.25, yw, 0.016, 0.058, mats["chrome"])

    # Row 8 (Bottom): Optical S/PDIF Out (near PCB) + MIC-IN & L-OUT 3.5mm Audio Jacks (dark steel rings)
    add_io_port("RearIO_SPDIF", 0.08, y_pcb, 0.088, 0.088, mats["plastic_black"])
    for tag, ya in [("MicIn", y_mid2 + 0.01), ("LineOut", y_out + 0.01)]:
        add_io_round(f"RearIO_Audio_{tag}_Ring", 0.08, ya, 0.034, 0.022, mats["gunmetal_mid"])
        add_io_round(f"RearIO_Audio_{tag}_Hole", 0.08, ya, 0.018, 0.028, mats["plastic_cavity"])


def build_pcb_backside(col, mats):
    """Build the rear (+Y) face of the PCB: AM5 steel CPU backplate, mounting rings, and solder strips."""
    back_y = PCB_T / 2.0

    # 1. Stock AM5 Stamped Steel CPU Backplate (aligned 1:1 behind AM5 socket at x=0.06, z=0.62)
    sx, sz = 0.06, 0.62
    add_box(col, "AM5_Backplate_Steel", (0.58, 0.020, 0.84), (sx, back_y + 0.010, sz), mats["backplate_steel"], bevel=0.004)
    add_box(col, "AM5_Backplate_Insulator", (0.36, 0.006, 0.40), (sx, back_y + 0.021, sz), mats["plastic_black"], bevel=0.002)
    # 4 threaded AM5 cooler mounting standoffs aligned 1:1 with front AM5_Screw_{Top,Bot}_{L,R} (±0.22, ±0.36)
    for tag, dx, dz in [("TL", -0.22, 0.36), ("TR", 0.22, 0.36), ("BL", -0.22, -0.36), ("BR", 0.22, -0.36)]:
        mesh = bpy.data.meshes.new(f"AM5_Back_Standoff_{tag}")
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.030, radius2=0.030, depth=0.028)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"AM5_Back_Standoff_{tag}", mesh)
        obj.location = (sx + dx, back_y + 0.014, sz + dz)
        obj.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
        obj.data.materials.append(mats["chrome"])
        col.objects.link(obj)

    # 2. Rear solder-pad strips aligned 1:1 behind DIMM slots, PCIe x16 slots, and ATX_PWR1
    for i, dx in enumerate([0.60, 0.695, 0.79, 0.885], start=1):
        add_box(col, f"Back_Solder_DIMM_{i}", (0.022, 0.005, 1.32), (dx, back_y + 0.0025, 0.56), mats["solder_trace"])
    for idx, pz in enumerate([-0.29, -0.90, -1.32], start=1):
        add_box(col, f"Back_Solder_PCIE_{idx}", (1.02, 0.005, 0.032), (-0.32, back_y + 0.0025, pz), mats["solder_trace"])
    add_box(col, "Back_Solder_ATXPWR", (0.055, 0.005, 0.50), (1.13, back_y + 0.0025, 0.44), mats["solder_trace"])

    # 3. Rear ATX mounting hole silver ground rings
    standoff_coords = [
        (-1.12, 1.42), (-0.10, 1.42), (1.13, 1.42),
        (-1.12, 0.04), (-0.10, 0.04), (1.13, 0.04),
        (-1.14, -1.36), (-0.06, -1.40), (1.14, -1.36),
    ]
    for idx, (mx, mz) in enumerate(standoff_coords, start=1):
        mesh = bpy.data.meshes.new(f"Back_Mount_Ring_{idx}")
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.034, radius2=0.034, depth=0.004)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Back_Mount_Ring_{idx}", mesh)
        obj.location = (mx, back_y + 0.002, mz)
        obj.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
        obj.data.materials.append(mats["steel"])
        col.objects.link(obj)


def build_vrm_and_io(col, mats):
    # === 1. LEFT TWO-TIER EXTENDED VRM HEATSINK & INTEGRATED I/O SHROUD ===
    add_box_front(col, "Rear_IO_Shield", 0.03, 1.62, 0.36, -1.23, 0.76, mats["gunmetal_dark"], bevel=0.004)
    build_rear_io_panel(col, mats)

    # Tier 1: Outer Left Tall I/O Armor Cover (rises slightly above top PCB edge like the real board)
    add_box_front(col, "VRM_IO_OuterBody", 0.44, 1.64, 0.34, -0.99, 0.76, mats["gunmetal"], bevel=0.016, segments=2)
    add_box_front(col, "VRM_IO_FacePlate", 0.36, 1.52, 0.025, -0.98, 0.76, mats["gunmetal_dark"], y_offset=0.33, bevel=0.006)
    add_box_front(col, "VRM_IO_DiagGroove", 0.42, 0.018, 0.015, -0.98, 0.86, mats["gunmetal_mid"], y_offset=0.35, rot_y=math.radians(-38))
    add_mag_hex_emblem(col, "IO_MAG", -0.97, 1.15, scale=0.28, y_offset=0.355, mat=mats["mag_lime"])
    add_text_front(col, "IO_MSI_Text", "msi", -0.98, 0.56, 0.078, mats["gunmetal_mid"], y_offset=0.355, extrude=0.003, rot_y=math.radians(-90))
    add_dot_cluster(col, "IO_Dots", -0.98, 0.24, y_offset=0.355, mat=mats["plastic_black"], cols=3, rows=3, spacing=0.036)
    add_text_front(col, "IO_Arsenal_Text", "MSI ARSENAL GAMING", -0.84, 0.24, 0.030, mats["gunmetal_mid"], y_offset=0.355, extrude=0.002, rot_y=math.radians(-90))

    # Tier 2: Inner Right Stepped VRM Fin Block (diagonal louver vents + mounting screws)
    add_box_front(col, "VRM_Inner_Body", 0.34, 1.24, 0.25, -0.62, 0.68, mats["gunmetal"], bevel=0.012, segments=2)
    add_box_front(col, "VRM_Inner_Step", 0.14, 1.16, 0.21, -0.49, 0.68, mats["gunmetal_mid"], bevel=0.008)
    for i in range(12):
        lz = 0.16 + i * 0.092
        add_box_front(
            col,
            f"VRM_Inner_Louver_{i}",
            0.12,
            0.022,
            0.020,
            -0.68,
            lz,
            mats["plastic_black"],
            y_offset=0.24,
            rot_y=math.radians(-35),
        )
    add_cylinder_front(col, "VRM_Inner_ScrewTop", 0.020, 0.012, -0.52, 0.96, mats["plastic_black"], y_offset=0.21, vertices=8)
    add_cylinder_front(col, "VRM_Inner_ScrewBot", 0.020, 0.012, -0.52, 0.32, mats["plastic_black"], y_offset=0.21, vertices=8)

    # === 2. TOP EXTENDED VRM HEATSINK (angled trapezoidal MAG cap centered over AM5) ===
    add_box_front(col, "VRM_Top_Main", 0.86, 0.24, 0.26, 0.06, 1.38, mats["gunmetal"], bevel=0.012, segments=2)
    add_trapezoid_front(col, "VRM_Top_UpperCap", 0.78, 0.62, 0.14, 0.042, 0.06, 1.47, mats["gunmetal_dark"], y_offset=0.25, bevel=0.006)
    for i in range(4):
        add_box_front(col, f"VRM_Top_Rib_{i}", 0.84, 0.016, 0.030, 0.06, 1.29 + i * 0.026, mats["gunmetal_mid"], y_offset=0.235)
    add_text_front(col, "VRM_Top_MAG", "MAG", 0.06, 1.475, 0.072, mats["mag_lime"], y_offset=0.294, extrude=0.003)

    # === 3. 14+2+1 VRM CHOKES & SOLID SILVER CAPACITORS ===
    for i in range(9):
        cz = 0.22 + i * 0.095
        add_box_front(col, f"VRM_Choke_L_{i}", 0.065, 0.065, 0.060, -0.39, cz, mats["choke"], bevel=0.004)
        add_cylinder_front(col, f"VRM_Cap_L_{i}", 0.024, 0.068, -0.31, cz, mats["cap_silver"], vertices=12)
    for i in range(8):
        cx = -0.28 + i * 0.096
        add_box_front(col, f"VRM_Choke_T_{i}", 0.065, 0.065, 0.060, cx, 1.19, mats["choke"], bevel=0.004)
        add_cylinder_front(col, f"VRM_Cap_T_{i}", 0.024, 0.068, cx, 1.11, mats["cap_silver"], vertices=12)


def build_am5_socket(col, mats):
    sx, sz = 0.06, 0.62

    add_box_front(col, "AM5_Base", 0.50, 0.50, 0.036, sx, sz, mats["plastic_grey"], bevel=0.006)
    add_box_front(col, "AM5_PinBed", 0.40, 0.40, 0.014, sx, sz, mats["gold"], y_offset=0.030)
    rail_t = 0.046
    add_box_front(col, "AM5_ILM_Top", 0.48, rail_t, 0.032, sx, sz + 0.22, mats["steel"], y_offset=0.035, bevel=0.004)
    add_box_front(col, "AM5_ILM_Bot", 0.48, rail_t, 0.032, sx, sz - 0.22, mats["steel"], y_offset=0.035, bevel=0.004)
    add_box_front(col, "AM5_ILM_Left", rail_t, 0.48, 0.032, sx - 0.22, sz, mats["steel"], y_offset=0.035, bevel=0.004)
    add_box_front(col, "AM5_ILM_Right", rail_t, 0.48, 0.032, sx + 0.22, sz, mats["steel"], y_offset=0.035, bevel=0.004)
    add_box_front(col, "AM5_Lever_Rod", 0.016, 0.48, 0.016, sx + 0.275, sz, mats["chrome"], y_offset=0.040, bevel=0.004)
    add_box_front(col, "AM5_Lever_Hook", 0.055, 0.022, 0.022, sx + 0.295, sz + 0.23, mats["chrome"], y_offset=0.045, bevel=0.004)

    for tag, dz in [("Top", 0.36), ("Bot", -0.36)]:
        add_box_front(col, f"AM5_Bracket_{tag}", 0.56, 0.088, 0.068, sx, sz + dz, mats["plastic_black"], bevel=0.006)
        add_cylinder_front(col, f"AM5_Screw_{tag}_L", 0.030, 0.076, sx - 0.22, sz + dz, mats["chrome"], vertices=14)
        add_cylinder_front(col, f"AM5_Screw_{tag}_R", 0.030, 0.076, sx + 0.22, sz + dz, mats["chrome"], vertices=14)


def build_ddr5_slots(col, mats):
    # 4 all-black DDR5 DIMM slots with single-sided TOP latches only
    slot_xs = [0.60, 0.695, 0.79, 0.885]
    slot_names = ["DIMMA1", "DIMMA2", "DIMMB1", "DIMMB2"]
    slot_z = 0.56
    slot_h = 1.38

    for sx, sname in zip(slot_xs, slot_names):
        add_box_front(col, f"DDR5_{sname}_Body", 0.056, slot_h, 0.088, sx, slot_z, mats["plastic_black"], bevel=0.004)
        add_box_front(col, f"DDR5_{sname}_Groove", 0.018, slot_h - 0.08, 0.012, sx, slot_z, mats["plastic_grey"], y_offset=0.080)
        add_box_front(col, f"DDR5_{sname}_Key", 0.026, 0.030, 0.090, sx, slot_z - 0.04, mats["plastic_black"])
        add_box_front(col, f"DDR5_{sname}_LatchTop", 0.062, 0.058, 0.108, sx, slot_z + slot_h / 2.0 + 0.022, mats["plastic_grey"], bevel=0.005)
        add_box_front(col, f"DDR5_{sname}_CapBot", 0.060, 0.038, 0.090, sx, slot_z - slot_h / 2.0 - 0.012, mats["plastic_black"], bevel=0.004)


def build_pcie_and_m2_armor(col, mats):
    # === 1. M2_1 EZ SHIELD FROZR II ('01.' + 'TOMAHAWK') ===
    add_box_front(col, "M2_1_Body", 1.34, 0.21, 0.115, -0.28, -0.09, mats["gunmetal"], bevel=0.010, segments=2)
    add_box_front(col, "M2_1_TopRib", 1.30, 0.045, 0.022, -0.28, -0.02, mats["gunmetal_mid"], y_offset=0.105, bevel=0.004)
    add_box_front(col, "M2_1_Face", 1.28, 0.11, 0.018, -0.28, -0.11, mats["gunmetal_dark"], y_offset=0.108, bevel=0.004)
    add_box_front(col, "M2_1_LimeTab", 0.028, 0.045, 0.010, -0.90, -0.11, mats["mag_lime"], y_offset=0.122)
    add_text_front(col, "M2_1_Num01", "01.", -0.82, -0.11, 0.042, mats["gunmetal_mid"], y_offset=0.124, extrude=0.002)
    add_text_front(col, "M2_1_TOMAHAWK", "TOMAHAWK", -0.06, -0.11, 0.056, mats["mag_lime"], y_offset=0.124, extrude=0.002)
    add_dot_cluster(col, "M2_1_Dots", 0.26, -0.11, y_offset=0.122, mat=mats["plastic_black"], cols=3, rows=2, spacing=0.030)

    # === 2. PCI_E1 — ARMORED PCIe 5.0 x16 (Steel Armor II) ===
    add_box_front(col, "PCIE1_SteelArmor", 1.08, 0.105, 0.095, -0.32, -0.29, mats["steel"], bevel=0.006)
    add_box_front(col, "PCIE1_InnerSlot", 1.02, 0.040, 0.018, -0.32, -0.29, mats["plastic_black"], y_offset=0.082)
    add_box_front(col, "PCIE1_Key", 0.024, 0.048, 0.098, -0.68, -0.29, mats["plastic_black"])
    add_box_front(col, "PCIE1_EZLatch", 0.14, 0.085, 0.085, 0.29, -0.29, mats["steel"], bevel=0.005)

    # === 3. M2_2 + M2_3 DOUBLE-HEIGHT SHIELD FROZR ('02.' / '03.') ===
    add_box_front(col, "M2_23_Body", 1.02, 0.42, 0.10, -0.18, -0.60, mats["gunmetal"], bevel=0.012, segments=2)
    add_box_front(col, "M2_23_FacePlate", 0.96, 0.30, 0.020, -0.18, -0.60, mats["gunmetal_dark"], y_offset=0.095, bevel=0.005)
    add_box_front(col, "M2_23_UpperBar", 0.98, 0.045, 0.025, -0.18, -0.43, mats["gunmetal_mid"], y_offset=0.095, bevel=0.004)
    add_box_front(col, "M2_23_LowerBar", 0.98, 0.055, 0.028, -0.18, -0.76, mats["gunmetal_mid"], y_offset=0.095, bevel=0.004)
    add_text_front(col, "M2_23_Num02", "02.", -0.56, -0.54, 0.038, mats["gunmetal_mid"], y_offset=0.115, extrude=0.002)
    add_text_front(col, "M2_23_Num03", "03.", -0.56, -0.64, 0.038, mats["gunmetal_mid"], y_offset=0.115, extrude=0.002)
    add_text_front(col, "M2_23_Serial", "AUG 1986 2FSP-3X", 0.02, -0.68, 0.028, mats["gunmetal_mid"], y_offset=0.115, extrude=0.0015)
    add_dot_cluster(col, "M2_23_Dots", -0.38, -0.58, y_offset=0.115, mat=mats["plastic_black"], cols=3, rows=2, spacing=0.030)

    # === 4. PCI_E2 — FULL-LENGTH BLACK x16-SIZED SLOT ===
    add_box_front(col, "PCIE2_Body", 1.08, 0.095, 0.088, -0.32, -0.90, mats["plastic_black"], bevel=0.004)
    add_box_front(col, "PCIE2_Inner", 1.02, 0.036, 0.015, -0.32, -0.90, mats["plastic_grey"], y_offset=0.078)

    # === 5. M2_4 SHIELD FROZR ('04.' + diagonal groove seam) ===
    add_box_front(col, "M2_4_Body", 1.10, 0.20, 0.095, -0.22, -1.10, mats["gunmetal"], bevel=0.010, segments=2)
    add_box_front(col, "M2_4_Face", 1.04, 0.13, 0.018, -0.22, -1.10, mats["gunmetal_dark"], y_offset=0.090, bevel=0.004)
    add_box_front(col, "M2_4_DiagSeam", 0.18, 0.012, 0.008, -0.34, -1.10, mats["plastic_black"], y_offset=0.106, rot_y=math.radians(42))
    add_box_front(col, "M2_4_LimeTab", 0.025, 0.042, 0.010, -0.73, -1.07, mats["mag_lime"], y_offset=0.108)
    add_text_front(col, "M2_4_Num04", "04.", -0.64, -1.07, 0.040, mats["gunmetal_mid"], y_offset=0.108, extrude=0.002)
    add_dot_cluster(col, "M2_4_Dots", -0.49, -1.07, y_offset=0.108, mat=mats["plastic_black"], cols=3, rows=2, spacing=0.028)

    # === 6. PCI_E3 — FULL-LENGTH BLACK x16-SIZED SLOT ===
    add_box_front(col, "PCIE3_Body", 1.08, 0.095, 0.088, -0.32, -1.32, mats["plastic_black"], bevel=0.004)
    add_box_front(col, "PCIE3_Inner", 1.02, 0.036, 0.015, -0.32, -1.32, mats["plastic_grey"], y_offset=0.078)

    # === 7. X870E CHIPSET HEATSINK (Tall 3-Section Vertical Armor Block) ===
    cx = 0.72
    add_box_front(col, "Chipset_Base", 0.68, 1.08, 0.125, cx, -0.76, mats["gunmetal"], bevel=0.014, segments=2)
    add_box_front(col, "Chipset_TopSection", 0.64, 0.21, 0.025, cx, -0.33, mats["gunmetal_dark"], y_offset=0.12, bevel=0.005)
    for i in range(7):
        lx = cx - 0.21 + i * 0.070
        add_box_front(col, f"Chipset_Louver_{i}", 0.024, 0.11, 0.018, lx, -0.33, mats["plastic_black"], y_offset=0.138, rot_y=math.radians(32))
    add_box_front(col, "Chipset_CenterSection", 0.64, 0.54, 0.030, cx, -0.74, mats["gunmetal_dark"], y_offset=0.12, bevel=0.006)
    add_mag_hex_emblem(col, "Chipset_MAG", cx, -0.69, scale=0.34, y_offset=0.152, mat=mats["mag_lime"])
    add_text_front(col, "Chipset_Arsenal", "MSI ARSENAL GAMING", cx, -0.92, 0.036, mats["mag_lime"], y_offset=0.152, extrude=0.002)
    add_box_front(col, "Chipset_BotSection", 0.64, 0.21, 0.025, cx, -1.16, mats["gunmetal_dark"], y_offset=0.12, bevel=0.005)
    add_dot_cluster(col, "Chipset_BotDots", cx, -1.16, y_offset=0.145, mat=mats["plastic_black"], cols=4, rows=2, spacing=0.046)

    # === 8. REALTEK ALC4080 AUDIO ZONE (2x2 Gold Nichicon Caps on lower-left) ===
    add_box_front(col, "Audio_Codec_IC", 0.11, 0.11, 0.022, -1.06, -0.36, mats["plastic_black"], bevel=0.002)
    for idx, (ax, az) in enumerate([(-1.14, -0.80), (-1.04, -0.80), (-1.14, -0.90), (-1.04, -0.90)]):
        add_cylinder_front(col, f"Audio_GoldCap_{idx}", 0.034, 0.088, ax, az, mats["cap_gold"], vertices=14)


def add_power_socket(
    col,
    prefix: str,
    cols_x: int,
    rows_z: int,
    x: float,
    z: float,
    depth: float,
    mats,
    housing_mat=None,
    latch_side: str = "top",
):
    """Build a realistic hollow Molex/ATX power socket with recessed pin walls, metal pins, and locking clip."""
    hmat = housing_mat or mats["plastic_black"]
    pitch = 0.042
    wall = 0.009
    w = cols_x * pitch + wall * 2.0
    h = rows_z * pitch + wall * 2.0
    base_d = depth * 0.35
    shroud_d = depth - base_d

    # Solid lower base
    add_box_front(col, f"{prefix}_Base", w, h, base_d, x, z, hmat, bevel=0.002)
    # Dark cavity floor
    add_box_front(col, f"{prefix}_Floor", w - wall * 1.6, h - wall * 1.6, 0.004, x, z, mats["plastic_cavity"], y_offset=base_d)
    # Outer perimeter walls (forms true hollow socket opening)
    add_box_front(col, f"{prefix}_WallT", w, wall, shroud_d, x, z + h / 2.0 - wall / 2.0, hmat, y_offset=base_d)
    add_box_front(col, f"{prefix}_WallB", w, wall, shroud_d, x, z - h / 2.0 + wall / 2.0, hmat, y_offset=base_d)
    add_box_front(col, f"{prefix}_WallL", wall, h, shroud_d, x - w / 2.0 + wall / 2.0, z, hmat, y_offset=base_d)
    add_box_front(col, f"{prefix}_WallR", wall, h, shroud_d, x + w / 2.0 - wall / 2.0, z, hmat, y_offset=base_d)

    # Internal grid dividers separating every pin cavity
    for c in range(1, cols_x):
        dx = x - (cols_x * pitch) / 2.0 + c * pitch
        add_box_front(col, f"{prefix}_DivX_{c}", 0.007, h - wall, shroud_d * 0.96, dx, z, hmat, y_offset=base_d)
    for r in range(1, rows_z):
        dz = z - (rows_z * pitch) / 2.0 + r * pitch
        add_box_front(col, f"{prefix}_DivZ_{r}", w - wall, 0.007, shroud_d * 0.96, x, dz, hmat, y_offset=base_d)

    # Metal contact pin inside each recessed cavity
    for c in range(cols_x):
        for r in range(rows_z):
            px = x + (c - (cols_x - 1) / 2.0) * pitch
            pz = z + (r - (rows_z - 1) / 2.0) * pitch
            add_box_front(col, f"{prefix}_Pin_{c}_{r}", 0.011, 0.011, shroud_d * 0.68, px, pz, mats["steel"], y_offset=base_d)

    # Locking retention clip tab on the correct side
    if latch_side == "top":
        add_box_front(col, f"{prefix}_Latch", w * 0.36, 0.018, depth * 0.85, x, z + h / 2.0 + 0.009, hmat)
    elif latch_side == "bottom":
        add_box_front(col, f"{prefix}_Latch", w * 0.36, 0.018, depth * 0.85, x, z - h / 2.0 - 0.009, hmat)
    elif latch_side == "right":
        add_box_front(col, f"{prefix}_Latch", 0.020, h * 0.24, depth * 0.85, x + w / 2.0 + 0.010, z, hmat)


def add_fan_header(
    col,
    name: str,
    x: float,
    z: float,
    mats,
    base_mat=None,
    tab_side: str = "top",
    vertical: bool = False,
):
    """Build a realistic 4-pin PWM fan header: plastic base + keying tab + 4 metal pins."""
    bmat = base_mat or mats["plastic_black"]
    pitch = 0.0254
    span = 4 * pitch + 0.016
    thick = 0.036
    base_d = 0.026
    if not vertical:
        add_box_front(col, f"{name}_Base", span, thick, base_d, x, z, bmat, bevel=0.002)
        tab_z = z + (thick / 2.0 - 0.005) if tab_side == "top" else z - (thick / 2.0 - 0.005)
        add_box_front(col, f"{name}_KeyTab", 3 * pitch + 0.008, 0.011, 0.078, x - pitch * 0.5, tab_z, bmat, y_offset=base_d)
        for i in range(4):
            px = x + (i - 1.5) * pitch
            add_box_front(col, f"{name}_Pin_{i}", 0.007, 0.007, 0.068, px, z, mats["chrome"], y_offset=base_d)
    else:
        add_box_front(col, f"{name}_Base", thick, span, base_d, x, z, bmat, bevel=0.002)
        tab_x = x - (thick / 2.0 - 0.005) if tab_side == "left" else x + (thick / 2.0 - 0.005)
        add_box_front(col, f"{name}_KeyTab", 0.011, 3 * pitch + 0.008, 0.078, tab_x, z + pitch * 0.5, bmat, y_offset=base_d)
        for i in range(4):
            pz = z + (i - 1.5) * pitch
            add_box_front(col, f"{name}_Pin_{i}", 0.007, 0.007, 0.068, x, pz, mats["chrome"], y_offset=base_d)


def add_pin_header(
    col,
    name: str,
    cols_x: int,
    rows_z: int,
    x: float,
    z: float,
    mats,
    base_mat=None,
    missing_cells: tuple = (),
    shrouded: bool = False,
    notch_side: str = "bottom",
):
    """Build an unshrouded or shrouded pin header (RGB, ARGB, JAUD1, JUSB1/2, JFP1/2, jumpers)."""
    bmat = base_mat or mats["plastic_black"]
    pitch = 0.0254
    wall = 0.010 if shrouded else 0.006
    w = cols_x * pitch + wall * 2.0
    h = rows_z * pitch + wall * 2.0
    base_d = 0.024

    add_box_front(col, f"{name}_Base", w, h, base_d, x, z, bmat, bevel=0.002)
    if shrouded:
        shroud_d = 0.065
        add_box_front(col, f"{name}_WallL", wall, h, shroud_d, x - w / 2.0 + wall / 2.0, z, bmat, y_offset=base_d)
        add_box_front(col, f"{name}_WallR", wall, h, shroud_d, x + w / 2.0 - wall / 2.0, z, bmat, y_offset=base_d)
        if notch_side == "bottom":
            add_box_front(col, f"{name}_WallT", w, wall, shroud_d, x, z + h / 2.0 - wall / 2.0, bmat, y_offset=base_d)
            # Split bottom wall for center alignment notch
            seg_w = (w - 0.036) / 2.0
            add_box_front(col, f"{name}_WallBL", seg_w, wall, shroud_d, x - w / 2.0 + seg_w / 2.0, z - h / 2.0 + wall / 2.0, bmat, y_offset=base_d)
            add_box_front(col, f"{name}_WallBR", seg_w, wall, shroud_d, x + w / 2.0 - seg_w / 2.0, z - h / 2.0 + wall / 2.0, bmat, y_offset=base_d)
        else:
            add_box_front(col, f"{name}_WallB", w, wall, shroud_d, x, z - h / 2.0 + wall / 2.0, bmat, y_offset=base_d)
            seg_w = (w - 0.036) / 2.0
            add_box_front(col, f"{name}_WallTL", seg_w, wall, shroud_d, x - w / 2.0 + seg_w / 2.0, z + h / 2.0 - wall / 2.0, bmat, y_offset=base_d)
            add_box_front(col, f"{name}_WallTR", seg_w, wall, shroud_d, x + w / 2.0 - seg_w / 2.0, z + h / 2.0 - wall / 2.0, bmat, y_offset=base_d)

    for c in range(cols_x):
        for r in range(rows_z):
            if (c, r) in missing_cells:
                continue
            px = x + (c - (cols_x - 1) / 2.0) * pitch
            pz = z + (r - (rows_z - 1) / 2.0) * pitch
            add_box_front(col, f"{name}_Pin_{c}_{r}", 0.0065, 0.0065, 0.058, px, pz, mats["gold"], y_offset=base_d)


def add_right_angle_type_e(col, name: str, x: float, z: float, mats):
    """Build a 90-degree outward-facing (+X) hollow metallic USB-C Type-E internal header."""
    w, h, d = 0.105, 0.145, 0.088
    wall = 0.011
    # Back, top, bottom, and front walls leaving +X side completely open & hollow!
    add_box_front(col, f"{name}_Back", wall, h, d, x - w / 2.0 + wall / 2.0, z, mats["steel"])
    add_box_front(col, f"{name}_Top", w, wall, d, x, z + h / 2.0 - wall / 2.0, mats["steel"])
    add_box_front(col, f"{name}_Bot", w, wall, d, x, z - h / 2.0 + wall / 2.0, mats["steel"])
    add_box_front(col, f"{name}_Front", w, h, wall, x, z, mats["steel"], y_offset=d - wall)
    add_box_front(col, f"{name}_Cavity", w - wall * 1.4, h - wall * 2.0, d - wall * 2.0, x + 0.004, z, mats["plastic_cavity"], y_offset=wall)
    # Center Type-E connector tongue visible inside the +X opening
    add_box_front(col, f"{name}_Tongue", w * 0.72, h * 0.62, 0.014, x + 0.010, z, mats["plastic_black"], y_offset=d / 2.0 - 0.007)


def add_right_angle_sata_pair(col, name: str, x: float, z: float, mats):
    """Build a stacked pair (2x) of 90-degree right-facing (+X) hollow SATA 6Gbps ports with L-key cavities."""
    w, h, d = 0.135, 0.210, 0.125
    wall = 0.013
    # Outer shell open on +X side
    add_box_front(col, f"{name}_Back", wall, h, d, x - w / 2.0 + wall / 2.0, z, mats["plastic_black"])
    add_box_front(col, f"{name}_Top", w, wall, d, x, z + h / 2.0 - wall / 2.0, mats["plastic_black"])
    add_box_front(col, f"{name}_Bot", w, wall, d, x, z - h / 2.0 + wall / 2.0, mats["plastic_black"])
    add_box_front(col, f"{name}_Front", w, h, wall, x, z, mats["plastic_black"], y_offset=d - wall)
    # Horizontal shelf dividing the stacked upper/lower SATA ports
    add_box_front(col, f"{name}_MidShelf", w, h, 0.012, x, z, mats["plastic_black"], y_offset=d / 2.0 - 0.006)
    # Dark cavities + L-shaped contact tongues for both stacked ports
    for idx, y_off in enumerate([0.018, d / 2.0 + 0.010]):
        slot_d = d / 2.0 - 0.024
        add_box_front(col, f"{name}_Cav_{idx}", w - wall * 1.3, h - wall * 2.2, slot_d, x + 0.004, z, mats["plastic_cavity"], y_offset=y_off)
        add_box_front(col, f"{name}_TongueMain_{idx}", w * 0.70, h * 0.58, 0.010, x + 0.012, z, mats["plastic_grey"], y_offset=y_off + slot_d * 0.45)
        add_box_front(col, f"{name}_TongueL_{idx}", w * 0.70, 0.014, 0.022, x + 0.012, z + h * 0.28, mats["plastic_grey"], y_offset=y_off + slot_d * 0.28)


def add_right_angle_usb3(col, name: str, x: float, z: float, mats):
    """Build a 90-degree right-facing (+X) hollow 19-pin USB 3.2 Gen 1 shrouded header with center notch."""
    w, h, d = 0.130, 0.270, 0.105
    wall = 0.012
    add_box_front(col, f"{name}_Back", wall, h, d, x - w / 2.0 + wall / 2.0, z, mats["plastic_black"])
    add_box_front(col, f"{name}_Top", w, wall, d, x, z + h / 2.0 - wall / 2.0, mats["plastic_black"])
    add_box_front(col, f"{name}_Bot", w, wall, d, x, z - h / 2.0 + wall / 2.0, mats["plastic_black"])
    # Split front wall on +X edge to show the iconic USB 3.0 center keying notch
    seg_h = (h - 0.045) / 2.0
    add_box_front(col, f"{name}_FrontT", w, seg_h, wall, x, z + h / 2.0 - seg_h / 2.0, mats["plastic_black"], y_offset=d - wall)
    add_box_front(col, f"{name}_FrontB", w, seg_h, wall, x, z - h / 2.0 + seg_h / 2.0, mats["plastic_black"], y_offset=d - wall)
    add_box_front(col, f"{name}_Cav", w - wall * 1.4, h - wall * 2.0, d - wall * 2.0, x + 0.004, z, mats["plastic_cavity"], y_offset=wall)
    # Visible double row of pins extending toward +X inside the shroud
    for r in range(10):
        pz = z + (r - 4.5) * 0.020
        for row_y in [0.032, 0.062]:
            if r == 9 and row_y > 0.05:
                continue  # Pin 20 missing key
            add_box_front(col, f"{name}_Pin_{r}_{int(row_y*100)}", w * 0.55, 0.006, 0.006, x + 0.015, pz, mats["gold"], y_offset=row_y)


def build_headers_and_connectors(col, mats):
    # === 1. TOP EDGE (Left -> Right, exact MS-7E59 VER 2.2 order) ===
    # Dual 8-pin EPS12V: CPU_PWR2 (left) & CPU_PWR1 (right)
    add_power_socket(col, "CPU_PWR2", 4, 2, -0.68, 1.45, 0.125, mats, latch_side="top")
    add_power_socket(col, "CPU_PWR1", 4, 2, -0.47, 1.45, 0.125, mats, latch_side="top")

    # CPU_FAN1, PUMP_SYS1, SYS_FAN1 (top-right edge; JARGB_V2_3 sits on right edge)
    add_fan_header(col, "CPU_FAN1", 0.62, 1.46, mats, base_mat=mats["plastic_black"], tab_side="top")
    add_fan_header(col, "PUMP_SYS1", 0.78, 1.46, mats, base_mat=mats["plastic_black"], tab_side="top")
    add_fan_header(col, "SYS_FAN1", 0.94, 1.46, mats, base_mat=mats["plastic_black"], tab_side="top")

    # === 2. RIGHT EDGE (Top -> Bottom, exact MS-7E59 VER 2.2 order) ===
    # SYS_FAN6 (vertical 4-pin PWM) & JARGB_V2_3 (vertical 3-pin 5V ARGB white) above POST1
    add_fan_header(col, "SYS_FAN6", 1.14, 1.28, mats, base_mat=mats["plastic_black"], tab_side="left", vertical=True)
    add_pin_header(col, "JARGB_V2_3_5V", 1, 4, 1.14, 1.10, mats, base_mat=mats["plastic_white"], missing_cells=((0, 1),))

    # EZ Digi-Debug 2-digit 7-segment display ('88' / POST1) + 4 tiny EZ Debug SMD LEDs (CPU, DRAM, VGA, BOOT)
    add_box_front(col, "EZ_DigiDebug_Body", 0.165, 0.120, 0.065, 1.08, 0.88, mats["debug_bg"], bevel=0.004)
    add_text_front(col, "EZ_DigiDebug_Digits", "88", 1.08, 0.88, 0.078, mats["debug_seg"], y_offset=0.066, extrude=0.002)
    for idx, tag in enumerate(["CPU", "DRAM", "VGA", "BOOT"]):
        add_box_front(col, f"EZ_Debug_LED_{tag}", 0.018, 0.014, 0.012, 0.97, 0.94 - idx * 0.036, mats["smd_led"])

    # ATX_PWR1 (24-pin hollow socket with outward-facing right retention clip)
    add_power_socket(col, "ATX_PWR1", 2, 12, 1.13, 0.44, 0.135, mats, latch_side="right")

    # JAF_2 (MSI EZ Conn-Header V2 — compact white vertical shrouded header next to EZ PCIe Release)
    add_pin_header(col, "JAF_2_EZConn", 1, 5, 1.145, 0.01, mats, base_mat=mats["plastic_white"], shrouded=True, notch_side="top")

    # MSI EZ PCIe Release Push-Button
    add_box_front(col, "EZ_PCIE_Release_Housing", 0.135, 0.135, 0.085, 1.02, -0.06, mats["plastic_black"], bevel=0.008)
    add_cylinder_front(col, "EZ_PCIE_Release_Button", 0.048, 0.032, 1.02, -0.06, mats["gunmetal_mid"], y_offset=0.078, vertices=20)

    # JUSBC1 (90-degree outward-facing hollow metallic Type-E USB 20Gbps header)
    add_right_angle_type_e(col, "JUSBC1_TypeE", 1.15, -0.24, mats)

    # SATA1-SATA4 (2 stacked right-angled pairs facing right with L-shaped cavities)
    add_right_angle_sata_pair(col, "SATA_1_2", 1.15, -0.45, mats)
    add_right_angle_sata_pair(col, "SATA_3_4", 1.15, -0.69, mats)

    # JUSB3 & JUSB4 (Right-angled 19-pin USB 5Gbps shrouded headers facing right)
    add_right_angle_usb3(col, "JUSB3_USB3", 1.15, -0.96, mats)
    add_right_angle_usb3(col, "JUSB4_USB3", 1.15, -1.24, mats)

    # === 3. BOTTOM EDGE — UPPER MICRO-ROW (sits right above main bottom row on MS-7E59 VER 2.2) ===
    # JCI1 (above JDP1), JFP2 (above SYS_FAN5), JBAT1 (above JARGB_V2_2)
    add_pin_header(col, "JCI1", 2, 1, -0.60, -1.395, mats, base_mat=mats["plastic_black"])
    add_pin_header(col, "JFP2_Speaker", 4, 1, 0.64, -1.36, mats, base_mat=mats["plastic_black"])
    add_pin_header(col, "JBAT1", 2, 1, 0.78, -1.36, mats, base_mat=mats["plastic_black"])

    # === 4. BOTTOM EDGE — MAIN ROW (Exact MS-7E59 VER 2.2 Left -> Right Sequence) ===
    # 1. JAUD1 (9-pin 2x5, pin 8 missing — unshrouded)
    add_pin_header(col, "JAUD1", 5, 2, -1.04, -1.46, mats, base_mat=mats["plastic_black"], missing_cells=((3, 1),))
    # 2. JRGB1 (12V 4-pin white)
    add_pin_header(col, "JRGB1_12V", 4, 1, -0.88, -1.46, mats, base_mat=mats["plastic_white"])
    # 3. JARGB_V2_1 (5V 3-pin white, pin 3 missing)
    add_pin_header(col, "JARGB_V2_1_5V", 4, 1, -0.74, -1.46, mats, base_mat=mats["plastic_white"], missing_cells=((2, 0),))
    # 4. JDP1 (4-pin MSI debug/factory header, directly below JCI1)
    add_pin_header(col, "JDP1", 4, 1, -0.60, -1.46, mats, base_mat=mats["plastic_black"])
    # 5. SYS_FAN2 (4-pin PWM)
    add_fan_header(col, "SYS_FAN2", -0.45, -1.46, mats, base_mat=mats["plastic_black"], tab_side="top")
    # 6. PCIE_PWR1 (Light-gray 8-pin supplemental PCIe power with bottom latch)
    add_power_socket(col, "PCIE_PWR1", 4, 2, -0.26, -1.45, 0.125, mats, housing_mat=mats["pcie_pwr_grey"], latch_side="bottom")
    # 7. JDD1 (2-pin factory diagnostic header, right of PCIE_PWR1)
    add_pin_header(col, "JDD1", 2, 1, -0.11, -1.46, mats, base_mat=mats["plastic_black"])
    # 8. JUSB1 & JUSB2 (Dual 9-pin shrouded USB 2.0 headers, pin 9 missing)
    add_pin_header(col, "JUSB1_USB2", 5, 2, 0.05, -1.46, mats, base_mat=mats["plastic_black"], missing_cells=((4, 0),), shrouded=True, notch_side="bottom")
    add_pin_header(col, "JUSB2_USB2", 5, 2, 0.22, -1.46, mats, base_mat=mats["plastic_black"], missing_cells=((4, 0),), shrouded=True, notch_side="bottom")
    # 9. SYS_FAN3, SYS_FAN4, SYS_FAN5 (Three 4-pin PWM fan headers)
    add_fan_header(col, "SYS_FAN3", 0.38, -1.46, mats, base_mat=mats["plastic_black"], tab_side="top")
    add_fan_header(col, "SYS_FAN4", 0.51, -1.46, mats, base_mat=mats["plastic_black"], tab_side="top")
    add_fan_header(col, "SYS_FAN5", 0.64, -1.46, mats, base_mat=mats["plastic_black"], tab_side="top")
    # 10. JARGB_V2_2 (5V 3-pin white, pin 3 missing, below JBAT1)
    add_pin_header(col, "JARGB_V2_2_5V", 4, 1, 0.78, -1.46, mats, base_mat=mats["plastic_white"], missing_cells=((2, 0),))
    # 11. JOCFS1 (2-pin OC safe boot jumper, left of JFP1)
    add_pin_header(col, "JOCFS1", 2, 1, 0.91, -1.46, mats, base_mat=mats["plastic_black"])
    # 12. JFP1 (9-pin front panel header at far bottom-right corner)
    add_pin_header(col, "JFP1_FrontPanel", 5, 2, 1.07, -1.46, mats, base_mat=mats["plastic_black"], missing_cells=((4, 1),))


def setup_studio_preview():
    """Add clean studio lighting & camera for Blender viewport inspection (not exported to GLB)."""
    light_col = get_or_create_collection("Studio_Preview")

    def add_light(name, ltype, loc, rot, energy, size=2.0):
        ldata = bpy.data.lights.new(name=name, type=ltype)
        ldata.energy = energy
        if ltype == "AREA":
            ldata.size = size
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = loc
        lobj.rotation_euler = rot
        light_col.objects.link(lobj)

    add_light("Key_Light", "AREA", (2.8, -3.5, 2.6), (math.radians(55), 0.0, math.radians(38)), 160.0, size=2.5)
    add_light("Fill_Light", "AREA", (-3.0, -2.8, 1.2), (math.radians(72), 0.0, math.radians(-45)), 80.0, size=3.0)
    add_light("Rim_Light", "AREA", (0.0, 2.5, 3.2), (math.radians(135), 0.0, 0.0), 110.0, size=2.0)

    cam_data = bpy.data.cameras.new("Preview_Camera")
    cam_obj = bpy.data.objects.new("Preview_Camera", cam_data)
    cam_obj.location = (1.6, -4.4, 0.8)
    direction = Vector((0.0, 0.0, 0.0)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    light_col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj


def export_glb(mobo_col):
    os.makedirs(os.path.dirname(EXPORT_GLB), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in mobo_col.objects:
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
    mobo_col = get_or_create_collection("MSI_MAG_X870E_TOMAHAWK_WIFI")

    build_pcb(mobo_col, mats)
    build_pcb_backside(mobo_col, mats)
    build_vrm_and_io(mobo_col, mats)
    build_am5_socket(mobo_col, mats)
    build_ddr5_slots(mobo_col, mats)
    build_pcie_and_m2_armor(mobo_col, mats)
    build_headers_and_connectors(mobo_col, mats)

    setup_studio_preview()

    # Save .blend source and export .glb for React Three Fiber
    os.makedirs(os.path.dirname(SAVE_BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=SAVE_BLEND)
    export_glb(mobo_col)

    print(
        f"Built MSI MAG X870E TOMAHAWK WIFI ({len(mobo_col.objects)} objects). "
        f"Saved {SAVE_BLEND} and exported {EXPORT_GLB}."
    )


main()
