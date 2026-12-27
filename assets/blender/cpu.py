"""
Procedural 1:1 Blender 5.2 Model — AMD Ryzen 7 9850X3D (OPN: 100-000001973, Socket AM5)
========================================================================================
100% pure Blender (bpy / bmesh / mathutils / numpy) — zero external dependencies.

Scale: 1 Blender unit = 100 mm
Package dimensions: 40.0 mm (X) x 40.0 mm (Z) x 4.55 mm (Y thickness)
                    -> 0.40 x 0.40 x 0.0455 BU

Orientation (matching Tower3D.tsx with glTF export_yup=True):
  Blender +X -> Three.js +X : Right edge of AM5 package (keying notch)
  Blender +Z -> Three.js +Y : Top edge of AM5 package (text upright)
  Blender -Y -> Three.js +Z : Nickel-plated copper "Octopus" IHS facing out toward cooler
  Blender +Y -> Three.js -Z : Underside gold LGA1718 contact pad array facing motherboard socket

Exports:
  - assets/blender/cpu.blend
  - public/models/cpu.glb
"""

import math
import os

import bpy
import bmesh
import numpy as np
from mathutils import Vector

REPO_ROOT = r"D:\workspace\02_PYTHON\my-specifications"
BLEND_OUT = os.path.join(REPO_ROOT, "assets", "blender", "cpu.blend")
GLB_OUT = os.path.join(REPO_ROOT, "public", "models", "cpu.glb")
os.makedirs(os.path.dirname(GLB_OUT), exist_ok=True)


# ---------------------------------------------------------------------------
# Scene Reset & Collection Helpers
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
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)
    scene.render.engine = "BLENDER_EEVEE"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.1


def make_col(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col):
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Minimal Crisp 5x7 Pixel Bitmap Font (for laser-etched IHS markings)
# ---------------------------------------------------------------------------
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    "n": ["00000", "00000", "10110", "11001", "10001", "10001", "10001"],
    "y": ["00000", "00000", "10001", "10001", "01111", "00001", "01110"],
    "z": ["00000", "00000", "11111", "00010", "00100", "01000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "©": ["01110", "10001", "10110", "10100", "10110", "10001", "01110"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(img, text, x0, y0, scale_x, scale_y, color, spacing=1, bold=False):
    h, w, _ = img.shape
    cx = x0
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "1":
                    px0 = int(cx + c * scale_x)
                    py0 = int(y0 - r * scale_y)
                    px1 = int(px0 + max(1, scale_x + (1 if bold else 0)))
                    py1 = int(py0 - max(1, scale_y))
                    img[max(0, py1):min(h, py0), max(0, px0):min(w, px1), :3] = color
        cx += (5 + spacing) * scale_x


def make_ihs_texture():
    """Generate 1024x1024 brushed nickel IHS texture with exact Ryzen 7 9850X3D markings."""
    res = 1024
    rng = np.random.default_rng(9850)
    # Subtle matte bead-blasted nickel surface
    base = np.full((res, res, 4), 1.0, dtype=np.float32)
    grain = rng.normal(0.0, 0.016, (res, res)).astype(np.float32)
    # Slight fine brushed streaks
    streaks = np.repeat(rng.normal(0.0, 0.008, (res, 1)), res, axis=1).astype(np.float32)
    val = np.clip(0.68 + grain + streaks, 0.56, 0.78)
    base[:, :, 0] = val * 0.99
    base[:, :, 1] = val * 0.99
    base[:, :, 2] = val * 1.00

    ink = np.array([0.07, 0.08, 0.09], dtype=np.float32)
    ink_light = np.array([0.11, 0.12, 0.14], dtype=np.float32)

    # Top "AMD" wordmark + AMD arrow square logo
    draw_text(base, "AMD", 300, 790, 14, 15, ink, spacing=1.3, bold=True)
    # AMD corner arrow logo (right of AMD)
    lx, ly, ls = 595, 682, 106
    base[ly:ly + ls, lx:lx + ls, :3] = ink
    # Cut interior L-shaped cavity for authentic AMD logo
    base[ly + 28:ly + ls - 28, lx + 28:lx + ls - 28, :3] = 0.76
    base[ly:ly + 42, lx:lx + 42, :3] = 0.76
    # Diagonal inner notch
    for d in range(28):
        base[ly + 28 + d:ly + 32 + d, lx + 28 + d:lx + 44 + d, :3] = 0.76

    # "RYZEN"
    draw_text(base, "RYZEN", 275, 640, 13, 12, ink, spacing=1.8, bold=True)

    # "AMD Ryzen 7 9850X3D"
    draw_text(base, "AMD Ryzen 7 9850X3D", 232, 505, 4.6, 5.4, ink, spacing=1.1, bold=True)

    # 2D DataMatrix barcode on left (18x18 modules with L-shaped finder border)
    dm_x, dm_y, dm_mod = 250, 290, 7
    dm_n = 18
    for r in range(dm_n):
        for c in range(dm_n):
            filled = False
            if c == 0 or r == 0:
                filled = True  # Solid left & bottom finder L
            elif r == dm_n - 1:
                filled = (c % 2 == 0)  # Top alternating clock track
            elif c == dm_n - 1:
                filled = (r % 2 == 0)  # Right alternating clock track
            else:
                filled = bool(rng.integers(0, 2))
            if filled:
                x0 = dm_x + c * dm_mod
                y0 = dm_y + r * dm_mod
                base[y0:y0 + dm_mod, x0:x0 + dm_mod, :3] = ink

    # OPN / Batch / Serial lines to the right of DataMatrix
    draw_text(base, "100-000001973", 412, 412, 3.8, 4.4, ink_light, spacing=1.1)
    draw_text(base, "CF 2623PGE", 412, 368, 3.8, 4.4, ink_light, spacing=1.1)
    draw_text(base, "9MZ1162S60065", 412, 324, 3.8, 4.4, ink_light, spacing=1.1)

    # Copyright line
    draw_text(base, "© 2024 AMD", 422, 245, 3.2, 3.6, ink_light, spacing=1.1)

    img = bpy.data.images.new("CPU_IHS_9850X3D", width=res, height=res, alpha=True)
    img.pixels.foreach_set(base.ravel())
    img.pack()
    return img


def make_lga_pads_texture():
    """Generate 1024x1024 underside AM5 LGA1718 gold contact pad grid texture."""
    res = 1024
    # Deep saturated ocean blue-teal AM5 solder mask
    base = np.zeros((res, res, 4), dtype=np.float32)
    base[:, :, 0] = 0.015
    base[:, :, 1] = 0.13
    base[:, :, 2] = 0.19
    base[:, :, 3] = 1.0

    gold = np.array([0.85, 0.68, 0.22], dtype=np.float32)
    gold_hi = np.array([0.94, 0.78, 0.30], dtype=np.float32)
    smd_body = np.array([0.52, 0.38, 0.24], dtype=np.float32)
    smd_cap = np.array([0.78, 0.79, 0.80], dtype=np.float32)

    # 44x44 LGA pad array with central rectangular capacitor island
    margin = 52
    grid_n = 44
    step = (res - 2 * margin) / grid_n
    pad_r = int(step * 0.34)
    for r in range(grid_n):
        for c in range(grid_n):
            # Central capacitor island cutout
            if 15 <= r <= 28 and 15 <= c <= 28:
                continue
            # Corner keep-outs
            if (r < 2 or r >= grid_n - 2) and (c < 2 or c >= grid_n - 2):
                continue
            cx = int(margin + (c + 0.5) * step)
            cy = int(margin + (r + 0.5) * step)
            base[cy - pad_r:cy + pad_r, cx - pad_r:cx + pad_r, :3] = gold
            base[cy - pad_r + 1:cy + pad_r - 1, cx - pad_r + 1:cx + pad_r - 1, :3] = gold_hi

    # Tiny center decoupling SMD capacitors
    for r in range(4):
        for c in range(6):
            cx = int(res * 0.38 + c * 46)
            cy = int(res * 0.40 + r * 58)
            base[cy - 7:cy + 7, cx - 14:cx + 14, :3] = smd_cap
            base[cy - 7:cy + 7, cx - 8:cx + 8, :3] = smd_body

    # Orientation gold triangle at bottom-left corner
    for i in range(42):
        base[24 + i:26 + i, 24:24 + (42 - i), :3] = gold_hi

    img = bpy.data.images.new("CPU_LGA1718_Pads", width=res, height=res, alpha=True)
    img.pixels.foreach_set(base.ravel())
    img.pack()
    return img


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def make_pbr_mat(name, color, metallic=0.0, roughness=0.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def make_textured_mat(name, img, metallic=0.82, roughness=0.30):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


# ---------------------------------------------------------------------------
# Geometry Builders
# ---------------------------------------------------------------------------
def build_pcb(col, mat_pcb, mat_lga, mat_gold):
    """40 x 40 x 1.15 mm AM5 substrate with side keying notches & gold corner triangle."""
    bm = bmesh.new()
    # Substrate sits from Y = +0.011 to Y = +0.0225 (back is +Y, front is -Y)
    # Center of full CPU thickness around Y = 0
    w, h = 0.20, 0.20
    notch_d = 0.010
    notch_z0, notch_z1 = 0.055, 0.090

    # 2D outline in XZ plane (clockwise)
    pts = [
        (-w, -h),
        (w, -h),
        (w, notch_z0),
        (w - notch_d, notch_z0 + 0.004),
        (w - notch_d, notch_z1 - 0.004),
        (w, notch_z1),
        (w, h),
        (-w, h),
        (-w, notch_z1),
        (-w + notch_d, notch_z1 - 0.004),
        (-w + notch_d, notch_z0 + 0.004),
        (-w, notch_z0),
    ]

    y_front = 0.0105
    y_back = 0.0225

    v_front = [bm.verts.new((x, y_front, z)) for (x, z) in pts]
    v_back = [bm.verts.new((x, y_back, z)) for (x, z) in pts]

    n = len(pts)
    bm.faces.new(v_front)
    bm.faces.new(list(reversed(v_back)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_front[i], v_front[j], v_back[j], v_back[i]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Assign UV map for back face (LGA pads)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        if f.normal.y > 0.8:
            f.material_index = 1  # LGA pad material on +Y back face
            for loop in f.loops:
                u = (loop.vert.co.x + w) / (2 * w)
                v = (loop.vert.co.z + h) / (2 * h)
                loop[uv_layer].uv = (u, v)
        else:
            f.material_index = 0
            for loop in f.loops:
                loop[uv_layer].uv = (0.5, 0.5)

    mesh = bpy.data.meshes.new("AM5_Substrate_PCB")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("AM5_Substrate_PCB", mesh)
    obj.data.materials.append(mat_pcb)
    obj.data.materials.append(mat_lga)
    link_obj(obj, col)

    # Extruded 3D gold alignment triangle on front TOP-LEFT corner (guaranteed -Y front-facing normal)
    bm_t = bmesh.new()
    y_t0 = y_front - 0.0014
    y_t1 = y_front + 0.0002
    tri_2d = [(-0.193, 0.193), (-0.193, 0.156), (-0.156, 0.193)]
    vf = [bm_t.verts.new((x, y_t0, z)) for (x, z) in tri_2d]
    vb = [bm_t.verts.new((x, y_t1, z)) for (x, z) in tri_2d]
    bm_t.faces.new(vf)
    bm_t.faces.new(list(reversed(vb)))
    for i in range(3):
        j = (i + 1) % 3
        bm_t.faces.new([vf[i], vf[j], vb[j], vb[i]])
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    m_tri = bpy.data.meshes.new("AM5_Pin1_Triangle")
    bm_t.to_mesh(m_tri)
    bm_t.free()
    o_tri = bpy.data.objects.new("AM5_Pin1_Triangle", m_tri)
    o_tri.data.materials.append(mat_gold)
    link_obj(o_tri, col)


def build_ihs(col, mat_ihs_side, mat_ihs_top):
    """Signature AM5 8-leg 'Octopus' Integrated Heat Spreader with soft rounded corners and laser markings."""
    bm = bmesh.new()

    # Outer half-size = 0.184 BU (36.8 mm). 8 symmetric cutouts + smooth rounded outer corners (r = 0.052 BU)
    o = 0.184     # outer leg reach
    i_d = 0.148   # cutout recessed depth
    r_c = 0.052   # smooth corner fillet radius (matches soft curved corners of real AM5 IHS)
    c_off = o - r_c

    def corner_arc(cx, cz, a_start_deg, a_end_deg, steps=12):
        arc = []
        for s in range(steps + 1):
            a = math.radians(a_start_deg + (a_end_deg - a_start_deg) * (s / steps))
            arc.append((cx + r_c * math.cos(a), cz + r_c * math.sin(a)))
        return arc

    # Trace 2D octopus perimeter in XZ plane (CCW) with soft rounded 4 outer corners
    pts = []
    # Bottom edge (left to right, 2 cutouts separated by center tab)
    pts += [
        (-0.095, -o), (-0.088, -i_d), (-0.028, -i_d), (-0.022, -o),
        (0.022, -o), (0.028, -i_d), (0.088, -i_d), (0.095, -o),
    ]
    # Bottom-right soft rounded corner (-90 deg -> 0 deg)
    pts += corner_arc(c_off, -c_off, -90, 0)
    # Right edge (bottom to top, 2 cutouts)
    pts += [
        (o, -0.095), (i_d, -0.088), (i_d, -0.028), (o, -0.022),
        (o, 0.022), (i_d, 0.028), (i_d, 0.088), (o, 0.095),
    ]
    # Top-right soft rounded corner (0 deg -> 90 deg)
    pts += corner_arc(c_off, c_off, 0, 90)
    # Top edge (right to left, 2 cutouts)
    pts += [
        (0.095, o), (0.088, i_d), (0.028, i_d), (0.022, o),
        (-0.022, o), (-0.028, i_d), (-0.088, i_d), (-0.095, o),
    ]
    # Top-left soft rounded corner (90 deg -> 180 deg)
    pts += corner_arc(-c_off, c_off, 90, 180)
    # Left edge (top to bottom, 2 cutouts)
    pts += [
        (-o, 0.095), (-i_d, 0.088), (-i_d, 0.028), (-o, 0.022),
        (-o, -0.022), (-i_d, -0.028), (-i_d, -0.088), (-o, -0.095),
    ]
    # Bottom-left soft rounded corner (180 deg -> 270 deg)
    pts += corner_arc(-c_off, -c_off, 180, 270)

    # Extrude IHS from PCB front (Y = +0.0105) out to Y = -0.0235 (3.4 mm thick)
    # Add slight top chamfer by creating a second slightly inset ring at Y = -0.0235
    y_base = 0.0105
    y_shoulder = -0.0185
    y_top = -0.0235

    v_base = [bm.verts.new((x, y_base, z)) for (x, z) in pts]
    v_sh = [bm.verts.new((x, y_shoulder, z)) for (x, z) in pts]
    v_top = [bm.verts.new((x * 0.945, y_top, z * 0.945)) for (x, z) in pts]

    n = len(pts)
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new([v_base[k], v_base[kn], v_sh[kn], v_sh[k]])
        bm.faces.new([v_sh[k], v_sh[kn], v_top[kn], v_top[k]])

    # Top flat face (material 1 = textured laser-etched IHS)
    f_top = bm.faces.new(list(reversed(v_top)))
    # Bottom hidden face
    bm.faces.new(v_base)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        if f.normal.y < -0.95:
            f.material_index = 1
            for loop in f.loops:
                u = (loop.vert.co.x + o) / (2 * o)
                v = (loop.vert.co.z + o) / (2 * o)
                loop[uv_layer].uv = (u, v)
        else:
            f.material_index = 0
            for loop in f.loops:
                loop[uv_layer].uv = (0.5, 0.5)

    mesh = bpy.data.meshes.new("AM5_Octopus_IHS")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("AM5_Octopus_IHS", mesh)
    obj.data.materials.append(mat_ihs_side)
    obj.data.materials.append(mat_ihs_top)
    link_obj(obj, col)


def build_smd_banks(col, mat_smd, mat_epoxy):
    """Photo-matched Zen 5 X3D SMD capacitor clusters sealed in dark resin inside cutouts."""
    # Left & right cutouts + bottom cutouts (top cutouts clean per 9850X3D photo)
    bm = bmesh.new()
    bm_e = bmesh.new()

    y_pcb = 0.0105

    def add_box(target_bm, cx, cy, cz, sx, sy, sz):
        mat = Vector((cx, cy, cz))
        bmesh.ops.create_cube(target_bm, size=1.0)
        verts = target_bm.verts[-8:]
        for v in verts:
            v.co.x = v.co.x * sx + mat.x
            v.co.y = v.co.y * sy + mat.y
            v.co.z = v.co.z * sz + mat.z

    # Left & right side SMD banks (4 tiny caps per cutout)
    for sx_sign in (-1.0, 1.0):
        for sz_sign in (-1.0, 1.0):
            # Epoxy seal bed
            add_box(bm_e, sx_sign * 0.168, y_pcb - 0.004, sz_sign * 0.058, 0.024, 0.008, 0.048)
            for k in range(4):
                z_pos = sz_sign * (0.038 + k * 0.013)
                add_box(bm, sx_sign * 0.168, y_pcb - 0.005, z_pos, 0.014, 0.007, 0.007)

    # Bottom two cutouts: row of 5 tiny SMDs each
    for sx_sign in (-1.0, 1.0):
        add_box(bm_e, sx_sign * 0.058, y_pcb - 0.004, -0.168, 0.048, 0.008, 0.022)
        for k in range(5):
            x_pos = sx_sign * (0.036 + k * 0.011)
            add_box(bm, x_pos, y_pcb - 0.005, -0.168, 0.006, 0.007, 0.013)

    m_smd = bpy.data.meshes.new("AM5_SMD_Capacitors")
    bm.to_mesh(m_smd)
    bm.free()
    o_smd = bpy.data.objects.new("AM5_SMD_Capacitors", m_smd)
    o_smd.data.materials.append(mat_smd)
    link_obj(o_smd, col)

    m_ep = bpy.data.meshes.new("AM5_SMD_Epoxy")
    bm_e.to_mesh(m_ep)
    bm_e.free()
    o_ep = bpy.data.objects.new("AM5_SMD_Epoxy", m_ep)
    o_ep.data.materials.append(mat_epoxy)
    link_obj(o_ep, col)


def build_cpu():
    reset_scene()
    col = make_col("Ryzen_7_9850X3D")

    img_ihs = make_ihs_texture()
    img_lga = make_lga_pads_texture()

    mat_pcb = make_pbr_mat("AM5_Teal_PCB", (0.001, 0.016, 0.034), metallic=0.0, roughness=0.55)
    mat_lga = make_textured_mat("AM5_LGA1718_Gold", img_lga, metallic=0.78, roughness=0.28)
    mat_gold = make_pbr_mat("AM5_Gold_Accent", (0.90, 0.72, 0.22), metallic=0.92, roughness=0.22)
    mat_ihs_side = make_pbr_mat("AM5_Nickel_IHS_Side", (0.76, 0.76, 0.77), metallic=0.86, roughness=0.26)
    mat_ihs_top = make_textured_mat("AM5_Nickel_IHS_Top", img_ihs, metallic=0.84, roughness=0.28)
    mat_smd = make_pbr_mat("AM5_SMD_Ceramic", (0.48, 0.36, 0.24), metallic=0.35, roughness=0.35)
    mat_epoxy = make_pbr_mat("AM5_Resin_Seal", (0.05, 0.08, 0.10), metallic=0.05, roughness=0.18)

    build_pcb(col, mat_pcb, mat_lga, mat_gold)
    build_ihs(col, mat_ihs_side, mat_ihs_top)
    build_smd_banks(col, mat_smd, mat_epoxy)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT,
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
    )
    print(f"Saved {BLEND_OUT}")
    print(f"Exported {GLB_OUT} ({os.path.getsize(GLB_OUT) / 1024:.1f} KB)")


if __name__ == "__main__":
    build_cpu()
