"""
Procedural 1:1 Blender 5.2 Model — Thermalright Phantom Spirit 120 SE ARGB
=========================================================================
100% pure Blender (bpy / bmesh / mathutils / numpy) — zero external dependencies.

Scale: 1 Blender unit = 100 mm
Heatsink dimensions: 110 mm (X) x 125 mm (Z) x 154 mm (Y height from CPU coldplate)
With front TL-C12B-S V2 120mm fan: ~135 mm (X) x 125 mm (Z) x 154 mm (Y)

Orientation (matching Tower3D.tsx with glTF export_yup=True):
  Blender +X -> Three.js +X : Front intake side (front 120mm ARGB fan over RAM)
  Blender -X -> Three.js -X : Rear exhaust side (rear fin tower toward case exhaust)
  Blender +Z -> Three.js +Y : Vertical height on motherboard (125 mm tower width)
  Blender -Y -> Three.js +Z : Top black THERMALRIGHT cover plates + 14 heatpipe tips (toward glass)
  Blender +Y -> Three.js -Z : Machined C1100 nickel-plated copper coldplate & AM5 crossbar (against CPU)

Exports:
  - assets/blender/cooler.blend
  - public/models/cooler.glb
"""

import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brand_logos import stamp_brand_logo
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

REPO_ROOT = r"D:\workspace\02_PYTHON\my-specifications"
BLEND_OUT = os.path.join(REPO_ROOT, "assets", "blender", "cooler.blend")
GLB_OUT = os.path.join(REPO_ROOT, "public", "models", "cooler.glb")
os.makedirs(os.path.dirname(GLB_OUT), exist_ok=True)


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
    for curve in list(bpy.data.curves):
        bpy.data.curves.remove(curve)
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
# Minimal 5x7 Pixel Font for THERMALRIGHT Top Cover Plate Silkscreen
# ---------------------------------------------------------------------------
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(img, text, x0, y0, sx, sy, color, spacing=1.6):
    h, w, _ = img.shape
    cx = x0
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "1":
                    px0 = int(cx + c * sx)
                    py0 = int(y0 - r * sy)
                    px1 = int(px0 + max(1, sx))
                    py1 = int(py0 - max(1, sy))
                    img[max(0, py1):min(h, py0), max(0, px0):min(w, px1), :3] = color
        cx += (5 + spacing) * sx


def make_top_plate_texture():
    """1024x512 matte-black anodized aluminum top plate with official TR logo + THERMALRIGHT wordmark."""
    from brand_logos import load_logo_mask, resize_mask_bilinear

    w, h = 1024, 512
    img = np.zeros((h, w, 4), dtype=np.float32)
    img[:, :, 0] = 0.045
    img[:, :, 1] = 0.047
    img[:, :, 2] = 0.052
    img[:, :, 3] = 1.0

    # Top cover plate physical dimensions: 125 mm along U (8.192 px/mm) x 43 mm along V (11.907 px/mm)
    px_per_mm_u = w / 125.0
    px_per_mm_v = h / 43.0
    white = np.array([0.88, 0.90, 0.92], dtype=np.float32)[None, None, :]

    def stamp_mm(filename, cx, cy, width_mm, height_mm):
        mask = load_logo_mask(filename)
        out_w = max(1, int(round(width_mm * px_per_mm_u)))
        out_h = max(1, int(round(height_mm * px_per_mm_v)))
        resized = resize_mask_bilinear(mask, out_h, out_w)
        x0 = max(0, min(w - out_w, int(round(cx - out_w * 0.5))))
        y0 = max(0, min(h - out_h, int(round(cy - out_h * 0.5))))
        a = resized[:, :, None]
        img[y0:y0 + out_h, x0:x0 + out_w, :3] = (
            img[y0:y0 + out_h, x0:x0 + out_w, :3] * (1.0 - a) + white * a
        )

    # Official geometric TR mark (1:1 square, 9 mm x 9 mm) centered above the 7 heatpipe tips
    stamp_mm("logo_thermalright.png", cx=512, cy=418, width_mm=9.0, height_mm=9.0)

    # Official THERMALRIGHT wordmark (~20:1 aspect, 102 mm x 5.2 mm) centered below the heatpipe row
    stamp_mm("text_thermalright.png", cx=512, cy=105, width_mm=102.0, height_mm=5.2)

    tex = bpy.data.images.new("Cooler_TopPlate_Tex", width=w, height=h, alpha=True)
    tex.pixels.foreach_set(img.ravel())
    tex.pack()
    return tex


def make_argb_fan_texture():
    """512x512 radial rainbow ARGB glow texture matching TL-C12B-S V2 frosted blades."""
    res = 512
    yy, xx = np.mgrid[0:res, 0:res]
    cx, cy = res * 0.5, res * 0.5
    dx = (xx - cx) / (res * 0.5)
    dy = (yy - cy) / (res * 0.5)
    ang = (np.arctan2(dy, dx) / (2.0 * np.pi)) % 1.0
    rad = np.sqrt(dx * dx + dy * dy)

    # Smooth HSV-like rich rainbow sweep around the rotor (saturated so it doesn't blow out to white)
    r = np.clip(np.abs(ang * 6.0 - 3.0) - 1.0, 0.0, 1.0)
    g = np.clip(2.0 - np.abs(ang * 6.0 - 2.0), 0.0, 1.0)
    b = np.clip(2.0 - np.abs(ang * 6.0 - 4.0), 0.0, 1.0)

    # Subtle bright diffuser core near hub (rad ~ 0.30..0.44)
    inner_glow = np.exp(-((rad - 0.34) / 0.12) ** 2) * 0.22
    img = np.ones((res, res, 4), dtype=np.float32)
    img[:, :, 0] = np.clip(r * 0.88 + 0.08 + inner_glow, 0.0, 1.0)
    img[:, :, 1] = np.clip(g * 0.88 + 0.08 + inner_glow, 0.0, 1.0)
    img[:, :, 2] = np.clip(b * 0.88 + 0.08 + inner_glow, 0.0, 1.0)

    tex = bpy.data.images.new("Cooler_ARGB_Blades_Tex", width=res, height=res, alpha=True)
    tex.pixels.foreach_set(img.ravel())
    tex.pack()
    return tex


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def make_pbr_mat(name, color, metallic=0.0, roughness=0.4):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def make_tex_mat(name, img, metallic=0.2, roughness=0.35, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------
def add_box_to_bm(bm, cx, cy, cz, sx, sy, sz):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    for v in ret["verts"]:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = v.co.z * sz + cz


def build_coldplate_and_mount(col, mat_nickel, mat_steel):
    """Machined C1100 nickel-plated copper coldplate + AM5 spring-screw mounting crossbar."""
    bm = bmesh.new()
    # Main coldplate block at Blender Y = +0.69 .. +0.77 (bottom touches CPU at +0.77)
    add_box_to_bm(bm, 0.0, 0.725, 0.0, 0.42, 0.09, 0.40)
    # Upper clamping heatpipe saddle
    add_box_to_bm(bm, 0.0, 0.655, 0.0, 0.44, 0.055, 0.42)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=2, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    m = bpy.data.meshes.new("Cooler_Coldplate")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new("Cooler_Coldplate", m)
    o.data.materials.append(mat_nickel)
    link_obj(o, col)

    # AM5 Crossbar & 2 Spring-Loaded Captive Mounting Screws (along Z = ±0.46)
    bm_m = bmesh.new()
    add_box_to_bm(bm_m, 0.0, 0.635, 0.0, 0.16, 0.022, 1.04)
    # Center alignment nut
    ret_c = bmesh.ops.create_cone(
        bm_m, cap_ends=True, cap_tris=False, segments=16,
        radius1=0.055, radius2=0.055, depth=0.045,
        matrix=Matrix.Translation((0.0, 0.605, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "X"),
    )
    # 2 captive spring screws at Z = ±0.44
    for sz in (-0.44, 0.44):
        bmesh.ops.create_cone(
            bm_m, cap_ends=True, cap_tris=False, segments=14,
            radius1=0.038, radius2=0.038, depth=0.14,
            matrix=Matrix.Translation((0.0, 0.565, sz)) @ Matrix.Rotation(math.pi / 2, 4, "X"),
        )
        # Screw head cap
        bmesh.ops.create_cone(
            bm_m, cap_ends=True, cap_tris=False, segments=14,
            radius1=0.050, radius2=0.050, depth=0.032,
            matrix=Matrix.Translation((0.0, 0.495, sz)) @ Matrix.Rotation(math.pi / 2, 4, "X"),
        )
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    m_m = bpy.data.meshes.new("Cooler_AM5_Crossbar")
    bm_m.to_mesh(m_m)
    bm_m.free()
    o_m = bpy.data.objects.new("Cooler_AM5_Crossbar", m_m)
    o_m.data.materials.append(mat_steel)
    link_obj(o_m, col)


def build_heatpipes(col, mat_nickel):
    """7x Ø6 mm U-shaped nickel-plated copper heatpipes (14 vertical legs + domed tips)."""
    # 7 pipes fan from tightly packed coldplate (Z = -0.18..+0.18) out to tower span (Z = -0.465..+0.465)
    for i in range(7):
        t = (i - 3) / 3.0  # -1.0 .. +1.0
        z_base = t * 0.165
        z_tower = t * 0.465

        # Smooth 3D poly-curve from rear tower tip (-0.34) -> coldplate (0) -> front tower tip (+0.34)
        pts = [
            (-0.34, -0.755, z_tower),
            (-0.34, 0.36, z_tower),
            (-0.33, 0.54, z_tower * 0.85),
            (-0.24, 0.67, z_base * 1.15),
            (-0.10, 0.70, z_base),
            (0.10, 0.70, z_base),
            (0.24, 0.67, z_base * 1.15),
            (0.33, 0.54, z_tower * 0.85),
            (0.34, 0.36, z_tower),
            (0.34, -0.755, z_tower),
        ]

        curve_data = bpy.data.curves.new(f"Heatpipe_{i + 1}", type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.bevel_depth = 0.030  # 6 mm diameter
        curve_data.bevel_resolution = 5
        curve_data.use_fill_caps = True

        spline = curve_data.splines.new("NURBS")
        spline.points.add(len(pts) - 1)
        for k, (px, py, pz) in enumerate(pts):
            spline.points[k].co = (px, py, pz, 1.0)
        spline.use_endpoint_u = True
        spline.order_u = 3

        obj = bpy.data.objects.new(f"Heatpipe_{i + 1}", curve_data)
        obj.data.materials.append(mat_nickel)
        link_obj(obj, col)

        # Convert curve to mesh so glTF exports cleanly without curve fallback issues
        deps = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(deps)
        mesh = bpy.data.meshes.new_from_object(eval_obj)
        mesh.name = f"Heatpipe_Mesh_{i + 1}"
        m_obj = bpy.data.objects.new(f"Heatpipe_Mesh_{i + 1}", mesh)
        link_obj(m_obj, col)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.curves.remove(curve_data)

    # 14 domed silver heatpipe tips protruding above the top black cover plates
    bm_tips = bmesh.new()
    for tx in (-0.34, 0.34):
        for i in range(7):
            t = (i - 3) / 3.0
            z_tower = t * 0.465
            bmesh.ops.create_uvsphere(
                bm_tips, u_segments=12, v_segments=8, radius=0.031,
                matrix=Matrix.Translation((tx, -0.755, z_tower)) @ Matrix.Scale(1.35, 4, (0, 1, 0)),
            )
    bmesh.ops.recalc_face_normals(bm_tips, faces=bm_tips.faces)
    m_tips = bpy.data.meshes.new("Heatpipe_Tips")
    bm_tips.to_mesh(m_tips)
    bm_tips.free()
    o_tips = bpy.data.objects.new("Heatpipe_Tips", m_tips)
    o_tips.data.materials.append(mat_nickel)
    link_obj(o_tips, col)


def build_fin_towers(col, mat_alum, mat_top_black, mat_top_tex):
    """Dual aluminum fin stacks (42 fins/tower w/ stepped lower RAM cutout) + black THERMALRIGHT top plates."""
    # Rear tower centered at X = -0.34, Front tower centered at X = +0.34
    # Each tower: X width = 0.42 (42 mm), Z span = 1.25 (125 mm), Y span = -0.68 .. +0.36 (104 mm)
    n_fins = 42
    y_top = -0.68
    y_bot = 0.36

    for tower_idx, tx in enumerate((-0.34, 0.34)):
        bm = bmesh.new()
        for k in range(n_fins):
            frac = k / float(n_fins - 1)
            fy = y_top + frac * (y_bot - y_top)
            # Lower 10 fins have stepped narrower width for RAM/VRM clearance (matching image04/06)
            fin_x = 0.42 if k < (n_fins - 10) else 0.34
            fin_x_center = tx if k < (n_fins - 10) else (tx - 0.04 if tx > 0 else tx + 0.04)
            add_box_to_bm(bm, fin_x_center, fy, 0.0, fin_x, 0.0045, 1.24)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        m_f = bpy.data.meshes.new(f"Fin_Stack_{tower_idx + 1}")
        bm.to_mesh(m_f)
        bm.free()
        o_f = bpy.data.objects.new(f"Fin_Stack_{tower_idx + 1}", m_f)
        o_f.data.materials.append(mat_alum)
        link_obj(o_f, col)

        # Matte-black anodized top cover plate with THERMALRIGHT + TR logo UV mapped on -Y top face
        bm_p = bmesh.new()
        add_box_to_bm(bm_p, tx, -0.70, 0.0, 0.43, 0.022, 1.25)
        bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.005, segments=1, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)

        uv = bm_p.loops.layers.uv.new("UVMap")
        for f in bm_p.faces:
            if f.normal.y < -0.9:
                f.material_index = 1
                for loop in f.loops:
                    # Right-handed UV on -Y top plate: (-Z) x (+X) = -Y so THERMALRIGHT reads left-to-right!
                    u = (0.625 - loop.vert.co.z) / 1.25
                    v = (loop.vert.co.x - (tx - 0.215)) / 0.43
                    loop[uv].uv = (u, v)
            else:
                f.material_index = 0
                for loop in f.loops:
                    loop[uv].uv = (0.5, 0.5)

        m_p = bpy.data.meshes.new(f"Top_Cover_Plate_{tower_idx + 1}")
        bm_p.to_mesh(m_p)
        bm_p.free()
        o_p = bpy.data.objects.new(f"Top_Cover_Plate_{tower_idx + 1}", m_p)
        o_p.data.materials.append(mat_top_black)
        o_p.data.materials.append(mat_top_tex)
        link_obj(o_p, col)


def build_sculpted_fan_shroud(bm, cx, cy, cz, size=1.20, thick=0.25, bore_r=0.565, segs=48):
    """Build a true square-outer / smooth circular-inner-bore PC fan housing in YZ plane, extruded along X."""
    half = size * 0.5
    hx = thick * 0.5
    chamfer = 0.045

    def outer_pt(theta):
        # Ray from origin to chamfered square boundary
        ct, st = math.cos(theta), math.sin(theta)
        scale = min(half / max(abs(ct), 1e-6), half / max(abs(st), 1e-6))
        y, z = ct * scale, st * scale
        # Subtle corner chamfer
        if abs(y) + abs(z) > (2 * half - chamfer):
            excess = (abs(y) + abs(z) - (2 * half - chamfer)) * 0.5
            y -= math.copysign(excess, y)
            z -= math.copysign(excess, z)
        return y, z

    ring_in_f, ring_in_b = [], []
    ring_out_f, ring_out_b = [], []

    for i in range(segs):
        th = (i * 2.0 * math.pi) / segs
        iy, iz = math.cos(th) * bore_r, math.sin(th) * bore_r
        oy, oz = outer_pt(th)
        ring_in_f.append(bm.verts.new((cx + hx, cy + iy, cz + iz)))
        ring_in_b.append(bm.verts.new((cx - hx, cy + iy, cz + iz)))
        ring_out_f.append(bm.verts.new((cx + hx, cy + oy, cz + oz)))
        ring_out_b.append(bm.verts.new((cx - hx, cy + oy, cz + oz)))

    for i in range(segs):
        j = (i + 1) % segs
        # Front annulus face (+X)
        bm.faces.new([ring_in_f[i], ring_out_f[i], ring_out_f[j], ring_in_f[j]])
        # Rear annulus face (-X)
        bm.faces.new([ring_in_b[j], ring_out_b[j], ring_out_b[i], ring_in_b[i]])
        # Smooth circular inner bore wall
        bm.faces.new([ring_in_f[i], ring_in_f[j], ring_in_b[j], ring_in_b[i]])
        # Outer square perimeter wall
        bm.faces.new([ring_out_f[j], ring_out_f[i], ring_out_b[i], ring_out_b[j]])

    # 4 curved rear stator struts supporting the motor hub (-X side)
    for k in range(4):
        ang = math.radians(45 + k * 90)
        for s in range(5):
            r0 = 0.16 + (bore_r - 0.16) * (s / 5.0)
            r1 = 0.16 + (bore_r - 0.16) * ((s + 1) / 5.0)
            a0 = ang + 0.18 * (s / 5.0)
            a1 = ang + 0.18 * ((s + 1) / 5.0)
            ym = cy + 0.5 * (r0 * math.cos(a0) + r1 * math.cos(a1))
            zm = cz + 0.5 * (r0 * math.sin(a0) + r1 * math.sin(a1))
            dy = r1 * math.cos(a1) - r0 * math.cos(a0)
            dz = r1 * math.sin(a1) - r0 * math.sin(a0)
            seg_len = math.hypot(dy, dz) + 0.015
            seg_ang = math.atan2(dz, dy)
            ret = bmesh.ops.create_cube(bm, size=1.0)
            mat_t = (
                Matrix.Translation((cx - hx + 0.022, ym, zm))
                @ Matrix.Rotation(seg_ang, 4, "X")
                @ Matrix.Diagonal((0.028, seg_len, 0.026, 1.0))
            )
            bmesh.ops.transform(bm, matrix=mat_t, verts=ret["verts"])


def build_swept_airfoil_blades(bm, cx, cy, cz, n_blades=9, hub_r=0.185, tip_r=0.555, blade_thick=0.016):
    """Loft curved, swept, cambered aerodynamic fan blades (radial stations with twist & sweep)."""
    n_rad = 8
    for b_idx in range(n_blades):
        base_ang = (b_idx * 2.0 * math.pi) / n_blades
        # Each radial station produces a 4-vertex closed airfoil cross-section (top-LE, top-TE, bot-TE, bot-LE)
        rings = []
        for s in range(n_rad + 1):
            t = s / float(n_rad)  # 0 at hub -> 1 at tip
            r = hub_r + (tip_r - hub_r) * t
            # Forward sickle sweep curve (matching TL-C12B-S V2 curved blades)
            sweep = 0.58 * (t ** 1.35) - 0.14 * t
            # Chord widens smoothly toward mid-outer span, rounds off at tip
            chord = (0.15 + 0.14 * math.sin(t * math.pi * 0.78)) * (0.78 if t > 0.92 else 1.0)
            # Blade pitch flattens from hub (44 deg) to tip (24 deg)
            pitch = math.radians(44.0 - 20.0 * t)
            # Camber bow
            camber = 0.024 * math.sin(t * math.pi)

            ang_c = base_ang + sweep
            # Local tangent unit vector in YZ plane & axial X vector
            # Blade chord goes along (-sin(ang_c), cos(ang_c)) tilted by pitch into X
            ty = -math.sin(ang_c)
            tz = math.cos(ang_c)
            ry = math.cos(ang_c)
            rz = math.sin(ang_c)

            # Half-chord offsets along local chord direction (d_ax along X, d_tan along tangent)
            hc_ax = 0.5 * chord * math.sin(pitch)
            hc_tan = 0.5 * chord * math.cos(pitch)
            # Normal to blade surface (for thickness & camber)
            nx = math.cos(pitch)
            ntan = -math.sin(pitch)
            ht = blade_thick * (1.0 - 0.35 * t) * 0.5

            # 4 corners: LE-top, mid-top, TE-top, TE-bot, mid-bot, LE-bot (6-pt cambered foil)
            pts_local = [
                (-hc_ax, -hc_tan, +ht * 0.7),
                (0.0, 0.0, +ht + camber),
                (+hc_ax, +hc_tan, +ht * 0.5),
                (+hc_ax, +hc_tan, -ht * 0.5),
                (0.0, 0.0, -ht + camber),
                (-hc_ax, -hc_tan, -ht * 0.7),
            ]
            ring = []
            for d_ax, d_tan, d_n in pts_local:
                px = cx + d_ax + nx * d_n
                py = cy + r * ry + (d_tan + ntan * d_n) * ty
                pz = cz + r * rz + (d_tan + ntan * d_n) * tz
                ring.append(bm.verts.new((px, py, pz)))
            rings.append(ring)

        m = len(rings[0])
        for s in range(n_rad):
            r0, r1 = rings[s], rings[s + 1]
            for k in range(m):
                kn = (k + 1) % m
                bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])
        # Cap blade tip
        bm.faces.new(rings[-1])


def build_argb_fan(col, name, cx, cy, cz, mat_frame, mat_blades, mat_hub, mat_clip):
    """Thermalright TL-C12B-S V2 120x120x25 mm ARGB Fan with sculpted circular shroud & 9 swept blades."""
    bm = bmesh.new()
    build_sculpted_fan_shroud(bm, cx, cy, cz, size=1.20, thick=0.25, bore_r=0.565, segs=48)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    m_f = bpy.data.meshes.new(f"{name}_Frame")
    bm.to_mesh(m_f)
    bm.free()
    o_f = bpy.data.objects.new(f"{name}_Frame", m_f)
    o_f.data.materials.append(mat_frame)
    link_obj(o_f, col)

    # Frosted ARGB Rotor Hub + 9 Swept Curved Airfoil Blades (local origin at shaft for true in-place spin!)
    bm_b = bmesh.new()
    bmesh.ops.create_cone(
        bm_b, cap_ends=True, cap_tris=False, segments=32,
        radius1=0.19, radius2=0.19, depth=0.185,
        matrix=Matrix.Rotation(math.pi / 2, 4, "Y"),
    )
    build_swept_airfoil_blades(bm_b, 0.0, 0.0, 0.0, n_blades=9, hub_r=0.182, tip_r=0.550, blade_thick=0.016)
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)

    uv = bm_b.loops.layers.uv.new("UVMap")
    for f in bm_b.faces:
        for loop in f.loops:
            u = loop.vert.co.y / 1.14 + 0.5
            v = loop.vert.co.z / 1.14 + 0.5
            loop[uv].uv = (u, v)

    m_b = bpy.data.meshes.new(f"{name}_ARGB_Blades")
    bm_b.to_mesh(m_b)
    bm_b.free()
    o_b = bpy.data.objects.new(f"{name}_ARGB_Blades", m_b)
    o_b.location = (cx, cy, cz)
    o_b.data.materials.append(mat_blades)
    link_obj(o_b, col)

    # Dark center hub cap parented to rotor so hub and blades spin together
    bm_h = bmesh.new()
    bmesh.ops.create_cone(
        bm_h, cap_ends=True, cap_tris=False, segments=32,
        radius1=0.145, radius2=0.138, depth=0.205,
        matrix=Matrix.Translation((0.006, 0.0, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Y"),
    )
    bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
    m_h = bpy.data.meshes.new(f"{name}_Hub")
    bm_h.to_mesh(m_h)
    bm_h.free()
    o_h = bpy.data.objects.new(f"{name}_Hub", m_h)
    o_h.parent = o_b
    o_h.data.materials.append(mat_hub)
    link_obj(o_h, col)

    # 2 Stainless-Steel Wire Fan Retention Clips (top & bottom Z sides hooking onto adjacent tower)
    for sz in (-1, 1):
        z_wire = cz + sz * 0.615
        pts = [
            (cx + 0.12, cy - 0.52, z_wire),
            (cx - 0.08, cy - 0.52, z_wire),
            (cx - 0.34, cy - 0.24, z_wire),
            (cx - 0.34, cy + 0.24, z_wire),
            (cx - 0.08, cy + 0.52, z_wire),
            (cx + 0.12, cy + 0.52, z_wire),
        ]
        c_data = bpy.data.curves.new(f"{name}_Clip_{sz}", type="CURVE")
        c_data.dimensions = "3D"
        c_data.bevel_depth = 0.008
        c_data.bevel_resolution = 3
        sp = c_data.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for k, (px, py, pz) in enumerate(pts):
            sp.points[k].co = (px, py, pz, 1.0)
        c_obj = bpy.data.objects.new(f"{name}_Clip_{sz}", c_data)
        c_obj.data.materials.append(mat_clip)
        link_obj(c_obj, col)

        deps = bpy.context.evaluated_depsgraph_get()
        eval_o = c_obj.evaluated_get(deps)
        mesh = bpy.data.meshes.new_from_object(eval_o)
        mesh.name = f"{name}_Clip_Mesh_{sz}"
        mo = bpy.data.objects.new(f"{name}_Clip_Mesh_{sz}", mesh)
        link_obj(mo, col)
        bpy.data.objects.remove(c_obj, do_unlink=True)
        bpy.data.curves.remove(c_data)


def build_cooler():
    reset_scene()
    col = make_col("Thermalright_Phantom_Spirit_120_SE_ARGB")

    img_top = make_top_plate_texture()
    img_argb = make_argb_fan_texture()

    mat_nickel = make_pbr_mat("Cooler_Nickel_Copper", (0.82, 0.83, 0.85), metallic=0.92, roughness=0.18)
    mat_steel = make_pbr_mat("Cooler_Stainless_Steel", (0.76, 0.78, 0.80), metallic=0.88, roughness=0.25)
    mat_alum = make_pbr_mat("Cooler_Aluminum_Fins", (0.80, 0.82, 0.85), metallic=0.86, roughness=0.28)
    mat_top_black = make_pbr_mat("Cooler_TopPlate_Black", (0.045, 0.047, 0.052), metallic=0.35, roughness=0.42)
    mat_top_tex = make_tex_mat("Cooler_TopPlate_Logo", img_top, metallic=0.30, roughness=0.40)
    mat_frame = make_pbr_mat("Cooler_Fan_Frame", (0.035, 0.038, 0.042), metallic=0.10, roughness=0.45)
    mat_blades = make_tex_mat("Cooler_Fan_ARGB_Blades", img_argb, metallic=0.04, roughness=0.28, emission_strength=0.65)
    mat_hub = make_pbr_mat("Cooler_Fan_Hub", (0.05, 0.055, 0.062), metallic=0.42, roughness=0.30)

    build_coldplate_and_mount(col, mat_nickel, mat_steel)
    build_heatpipes(col, mat_nickel)
    build_fin_towers(col, mat_alum, mat_top_black, mat_top_tex)

    # Middle 120mm ARGB fan sandwiched between towers (X = 0.0, Y = -0.10, Z = 0.0)
    build_argb_fan(col, "Fan_Middle", 0.0, -0.10, 0.0, mat_frame, mat_blades, mat_hub, mat_steel)
    # Front 120mm ARGB fan on +X intake side (raised slightly +0.06 in Z/Three.js +Y for 45mm RAM clearance)
    build_argb_fan(col, "Fan_Front", 0.675, -0.16, 0.04, mat_frame, mat_blades, mat_hub, mat_steel)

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
    build_cooler()
