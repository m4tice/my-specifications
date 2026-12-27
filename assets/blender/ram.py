"""
Procedural 1:1 Blender 5.2 Model — Corsair Vengeance RGB DDR5 32GB (2x16GB, 2x CMH16GX5M1E6000Z36)
===================================================================================================
100% pure Blender (bpy / bmesh / mathutils / numpy) — zero external dependencies.

Scale: 1 Blender unit = 100 mm
Single module: 138.0 mm (L) x 45.0 mm (H) x 7.2 mm (T) -> 1.38 x 0.45 x 0.072 BU
Dual-channel pair spaced at DIMMA2 / DIMMB2 pitch (19 mm = 0.19 BU center-to-center: X = -0.095, +0.095)

Orientation (matching Tower3D.tsx with glTF export_yup=True):
  Blender +X -> Three.js +X : Stick thickness & DIMM slot pitch (DIMMA2 at -0.095, DIMMB2 at +0.095)
  Blender +Z -> Three.js +Y : Module length (138 mm vertical on ATX motherboard)
  Blender -Y -> Three.js +Z : Top 10-zone panoramic RGB lightbar facing glass panel
  Blender +Y -> Three.js -Z : Bottom 288-pin gold DDR5 edge connector facing motherboard slots

Exports:
  - assets/blender/ram.blend
  - public/models/ram.glb
"""

import os
import sys

import bpy
import bmesh
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brand_logos import load_logo_mask, resize_mask_bilinear

REPO_ROOT = r"D:\workspace\02_PYTHON\my-specifications"
BLEND_OUT = os.path.join(REPO_ROOT, "assets", "blender", "ram.blend")
GLB_OUT = os.path.join(REPO_ROOT, "public", "models", "ram.glb")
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
# Crisp 5x7 Pixel Font for VENGEANCE, DDR5, and //RGB Markings
# ---------------------------------------------------------------------------
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(img, text, x0, y0, sx, sy, color, spacing=1.5, accent_e_color=None):
    h, w, _ = img.shape
    cx = x0
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "1":
                    px0 = int(round(cx + c * sx))
                    py0 = int(round(y0 - r * sy))
                    px1 = int(round(px0 + max(1, sx)))
                    py1 = int(round(py0 - max(1, sy)))
                    col = accent_e_color if (accent_e_color is not None and ch == "E" and r == 3) else color
                    img[max(0, py1):min(h, py0), max(0, px0):min(w, px1), :3] = col
        cx += (5 + spacing) * sx


def make_heatspreader_texture():
    """
    1024x512 matte-black aluminum with Corsair embossed micro-triangle wings,
    brushed gunmetal-silver inverted-trapezoid VENGEANCE plaque (yellow E accents),
    centered DDR5 lower badge, and subtle //RGB edge mark.
    """
    w, h = 1024, 512
    img = np.zeros((h, w, 4), dtype=np.float32)
    img[:, :, 0] = 0.048
    img[:, :, 1] = 0.050
    img[:, :, 2] = 0.056
    img[:, :, 3] = 1.0

    yy, xx = np.mgrid[0:h, 0:w]
    u = xx / float(w)
    v = yy / float(h)

    # 1. Corsair geometric micro-triangle embossed pattern across lower wings
    cell = 20
    cu = (xx % cell) / float(cell)
    cv = (yy % cell) / float(cell)
    tri_up = (cu + cv < 0.78) & (cu > 0.12) & (cv > 0.12)
    tri_dn = (cu + cv > 1.22) & (cu < 0.88) & (cv < 0.88)
    tri = tri_up | tri_dn
    wing_mask = (v > 0.06) & (v < 0.74) & (u > 0.03) & (u < 0.94)
    img[tri & wing_mask, 0] = 0.072
    img[tri & wing_mask, 1] = 0.075
    img[tri & wing_mask, 2] = 0.084

    # 2. Clean dark upper trim band beneath the sculpted RGB diffuser
    upper_band = v >= 0.74
    img[upper_band, 0] = 0.042
    img[upper_band, 1] = 0.044
    img[upper_band, 2] = 0.050

    # 3. Inverted-trapezoid dark bevel frame + brushed gunmetal-silver centerpiece
    t_frac = np.clip((v - 0.33) / (1.0 - 0.33), 0.0, 1.0)
    half_w_outer = 0.158 + 0.082 * t_frac
    half_w_inner = 0.136 + 0.080 * t_frac

    in_frame = (v >= 0.28) & (np.abs(u - 0.5) <= half_w_outer)
    in_plaque = (v >= 0.34) & (np.abs(u - 0.5) <= half_w_inner)

    img[in_frame, 0] = 0.032
    img[in_frame, 1] = 0.034
    img[in_frame, 2] = 0.040

    rng = np.random.default_rng(77)
    row_grain = rng.uniform(-0.014, 0.014, size=(h, 1)).astype(np.float32)
    fine_grain = rng.uniform(-0.006, 0.006, size=(h, w)).astype(np.float32)
    sheen = 0.165 + 0.065 * np.sin((v - 0.34) * np.pi * 1.15) + 0.035 * (1.0 - np.abs(u - 0.5) * 3.0)
    metal_val = np.clip(sheen + row_grain + fine_grain, 0.09, 0.28)
    img[in_plaque, 0] = metal_val[in_plaque] * 0.96
    img[in_plaque, 1] = metal_val[in_plaque] * 0.98
    img[in_plaque, 2] = metal_val[in_plaque] * 1.04

    plaque_edge = in_plaque & (
        (v < 0.352) | (np.abs(np.abs(u - 0.5) - half_w_inner) < 0.004)
    )
    img[plaque_edge, 0] = 0.30
    img[plaque_edge, 1] = 0.31
    img[plaque_edge, 2] = 0.34

    # 4. Wide-tracked white/silver "VENGEANCE" with Corsair yellow E-bar accents
    silver = np.array([0.90, 0.92, 0.95], dtype=np.float32)
    yellow = np.array([0.96, 0.84, 0.14], dtype=np.float32)
    draw_text(img, "VENGEANCE", 392, 345, 3.6, 5.0, silver, spacing=2.3, accent_e_color=yellow)

    # 5. Centered matte-silver "DDR5" below the inverted trapezoid
    muted_silver = np.array([0.46, 0.48, 0.52], dtype=np.float32)
    draw_text(img, "DDR5", 464, 108, 3.6, 4.8, muted_silver, spacing=1.6)

    # 6. Subtle vertical "//RGB" along right edge
    subtle = np.array([0.28, 0.30, 0.34], dtype=np.float32)
    for idx_c, ch in enumerate(["/", "/", "R", "G", "B"]):
        draw_text(img, ch, 968, 320 - idx_c * 28, 2.0, 2.2, subtle, spacing=1.0)

    tex = bpy.data.images.new("RAM_Heatspreader_Tex", width=w, height=h, alpha=True)
    tex.pixels.foreach_set(img.ravel())
    tex.pack()
    return tex


def make_rgb_lightbar_textures():
    """
    Generate two 1024x128 panoramic 10-zone RGB textures matching the Vengeance RGB DDR5 photo:
      1) Side/edge lightbar (pure glowing cyan -> yellow -> cyan -> magenta spectrum)
      2) Top crown lightbar (same glowing spectrum + jet-black official Corsair Sails centered on top!)
    """
    w, h = 1024, 128
    t = np.linspace(0.0, 1.0, w, dtype=np.float32)

    stops_t = np.array([0.00, 0.16, 0.36, 0.56, 0.78, 0.92, 1.00], dtype=np.float32)
    stops_r = np.array([0.24, 0.72, 0.98, 0.88, 0.32, 0.95, 0.96], dtype=np.float32)
    stops_g = np.array([0.92, 0.98, 0.96, 0.96, 0.88, 0.36, 0.22], dtype=np.float32)
    stops_b = np.array([1.00, 0.98, 0.36, 0.82, 1.00, 0.92, 0.72], dtype=np.float32)

    r = np.interp(t, stops_t, stops_r)
    g = np.interp(t, stops_t, stops_g)
    b = np.interp(t, stops_t, stops_b)

    vy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    core = np.clip(1.0 - 0.18 * (vy ** 2), 0.82, 1.0)

    base = np.ones((h, w, 4), dtype=np.float32)
    base[:, :, 0] = np.clip(r[None, :] * core + 0.06, 0.0, 1.0)
    base[:, :, 1] = np.clip(g[None, :] * core + 0.06, 0.0, 1.0)
    base[:, :, 2] = np.clip(b[None, :] * core + 0.06, 0.0, 1.0)

    tex_side = bpy.data.images.new("RAM_RGB_Side_Tex", width=w, height=h, alpha=True)
    tex_side.pixels.foreach_set(base.ravel())
    tex_side.pack()

    # Top crown texture: stamp crisp black Corsair Sails in exact center
    # Top crown physical size is 138 mm along U (1024 px -> 7.42 px/mm)
    # by 6.6 mm along V (128 px -> 19.39 px/mm); compensate UV aspect so logo is true 1:1!
    top_img = base.copy()
    mask = load_logo_mask("logo_corsair.png")
    mh, mw = mask.shape
    aspect = float(mw) / float(mh)
    logo_mm = 4.6
    out_w = max(1, int(round(logo_mm * aspect * (w / 138.0))))
    out_h = max(1, int(round(logo_mm * (h / 6.6))))
    resized = resize_mask_bilinear(mask, out_h, out_w)

    x0 = (w - out_w) // 2
    y0 = (h - out_h) // 2
    a = resized[:, :, None]
    dark_ink = np.array([0.02, 0.022, 0.026], dtype=np.float32)[None, None, :]
    top_img[y0:y0 + out_h, x0:x0 + out_w, :3] = (
        top_img[y0:y0 + out_h, x0:x0 + out_w, :3] * (1.0 - a) + dark_ink * a
    )

    tex_top = bpy.data.images.new("RAM_RGB_Top_Tex", width=w, height=h, alpha=True)
    tex_top.pixels.foreach_set(top_img.ravel())
    tex_top.pack()
    return tex_side, tex_top


def make_gold_pins_texture():
    """512x64 288-pin DDR5 gold edge connector finger pattern."""
    w, h = 512, 64
    img = np.zeros((h, w, 4), dtype=np.float32)
    img[:, :, :3] = [0.04, 0.045, 0.05]
    img[:, :, 3] = 1.0

    gold = np.array([0.88, 0.70, 0.22], dtype=np.float32)
    for x in range(8, w - 8, 4):
        # Leave DDR5 off-center key notch gap around 54% along length
        if 266 <= x <= 286:
            continue
        img[6:56, x:x + 2, :3] = gold

    tex = bpy.data.images.new("RAM_Gold_Pins_Tex", width=w, height=h, alpha=True)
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


def make_tex_mat(name, img, metallic=0.45, roughness=0.36, emission_strength=0.0):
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


def extrude_yz_profile(bm, pts_yz, x_center, half_x):
    """Extrude a closed 2D (y, z) polygon symmetrically along X around x_center."""
    v_l = [bm.verts.new((x_center - half_x, y, z)) for (y, z) in pts_yz]
    v_r = [bm.verts.new((x_center + half_x, y, z)) for (y, z) in pts_yz]
    n = len(pts_yz)
    bm.faces.new(v_l)
    bm.faces.new(list(reversed(v_r)))
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new([v_l[k], v_l[kn], v_r[kn], v_r[k]])


# ---------------------------------------------------------------------------
# Single Vengeance RGB DDR5 Stick Builder
# ---------------------------------------------------------------------------
def build_stick(col, x_center, idx, mat_body, mat_side_tex, mat_rgb_side, mat_rgb_top, mat_pcb, mat_pins):
    """Build one photo-matched 138 x 45 x 7.2 mm Corsair Vengeance RGB DDR5 stick."""
    L_half = 0.69     # Z: -0.69 .. +0.69 (138 mm)
    y_bot = 0.168
    y_crown = -0.162
    y_shoulder = -0.106
    z_knee = 0.435
    z_step = 0.640

    # 1) Sculpted Aluminum Heatspreader Shell (chamfered top shoulders + stepped lower corners)
    bm = bmesh.new()
    hs_pts_yz = [
        (y_bot, -z_step),
        (y_bot, z_step),
        (0.030, z_step),
        (0.015, L_half),
        (y_shoulder, L_half),
        (y_crown, z_knee),
        (y_crown, -z_knee),
        (y_shoulder, -L_half),
        (0.015, -L_half),
        (0.030, -z_step),
    ]
    extrude_yz_profile(bm, hs_pts_yz, x_center, half_x=0.036)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0045, segments=2, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        if abs(f.normal.x) > 0.85:
            f.material_index = 1
            for loop in f.loops:
                u = (loop.vert.co.z + L_half) / (2.0 * L_half)
                if f.normal.x < 0:
                    u = 1.0 - u
                v = (y_bot - loop.vert.co.y) / (y_bot - y_crown)
                loop[uv_layer].uv = (u, v)
        else:
            f.material_index = 0
            for loop in f.loops:
                loop[uv_layer].uv = (0.5, 0.5)

    m_hs = bpy.data.meshes.new(f"RAM_Heatspreader_{idx}")
    bm.to_mesh(m_hs)
    bm.free()
    o_hs = bpy.data.objects.new(f"RAM_Heatspreader_{idx}", m_hs)
    o_hs.data.materials.append(mat_body)
    o_hs.data.materials.append(mat_side_tex)
    link_obj(o_hs, col)

    # 2) Panoramic 10-Zone Chamfered-Shoulder RGB Lightbar with Black Corsair Sails on Top Crown
    bm_r = bmesh.new()
    rx = 0.033
    y_r_top = -0.225
    y_r_end_top = -0.158
    rgb_pts_yz = [
        (y_shoulder + 0.004, -L_half),
        (y_crown + 0.004, -z_knee),
        (y_crown + 0.004, z_knee),
        (y_shoulder + 0.004, L_half),
        (y_r_end_top, L_half - 0.010),
        (y_r_top, z_knee - 0.015),
        (y_r_top, -z_knee + 0.015),
        (y_r_end_top, -L_half + 0.010),
    ]
    extrude_yz_profile(bm_r, rgb_pts_yz, x_center, half_x=rx)
    bmesh.ops.bevel(bm_r, geom=list(bm_r.edges), offset=0.005, segments=2, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)

    uv_r = bm_r.loops.layers.uv.new("UVMap")
    for f in bm_r.faces:
        if f.normal.y < -0.92:
            f.material_index = 1
        else:
            f.material_index = 0
        for loop in f.loops:
            # Right-handed UV on -Y top crown: (+Z) x (-X) = -Y (matches VENGEANCE left-to-right!)
            u = (loop.vert.co.z + L_half) / (2.0 * L_half)
            v = (x_center + rx - loop.vert.co.x) / (2.0 * rx)
            loop[uv_r].uv = (u, v)

    m_rgb = bpy.data.meshes.new(f"RAM_RGB_Lightbar_{idx}")
    bm_r.to_mesh(m_rgb)
    bm_r.free()
    o_rgb = bpy.data.objects.new(f"RAM_RGB_Lightbar_{idx}", m_rgb)
    o_rgb.data.materials.append(mat_rgb_side)
    o_rgb.data.materials.append(mat_rgb_top)
    link_obj(o_rgb, col)

    # 3) Exposed Dark PCB with Stepped Side Retention Notches + 288-Pin Gold Edge Connector
    pcb_len = 1.3335
    z_min = -pcb_len * 0.5
    z_max = pcb_len * 0.5
    notch_z0 = 0.032
    notch_z1 = 0.068

    for end_sign in (-1.0, 1.0):
        bm_ear = bmesh.new()
        za = end_sign * z_step
        zb = end_sign * (pcb_len * 0.5)
        z0, z1 = min(za, zb), max(za, zb)
        outer_z = z1 if end_sign > 0 else z0
        inner_z = z0 if end_sign > 0 else z1
        ear_pts = [
            (0.168, inner_z),
            (0.168, outer_z),
            (0.105, outer_z),
            (0.095, outer_z - end_sign * 0.014),
            (0.075, outer_z - end_sign * 0.014),
            (0.065, outer_z),
            (0.025, outer_z),
            (0.025, inner_z),
        ]
        extrude_yz_profile(bm_ear, ear_pts, x_center, half_x=0.008)
        bmesh.ops.recalc_face_normals(bm_ear, faces=bm_ear.faces)
        m_ear = bpy.data.meshes.new(f"RAM_PCB_Ear_{idx}_{int(end_sign)}")
        bm_ear.to_mesh(m_ear)
        bm_ear.free()
        o_ear = bpy.data.objects.new(f"RAM_PCB_Ear_{idx}_{int(end_sign)}", m_ear)
        o_ear.data.materials.append(mat_pcb)
        link_obj(o_ear, col)

    for seg_i, (za, zb) in enumerate([(z_min, notch_z0), (notch_z1, z_max)]):
        bm_p = bmesh.new()
        bmesh.ops.create_cube(bm_p, size=1.0)
        for v in bm_p.verts:
            v.co.x = v.co.x * 0.014 + x_center
            v.co.y = v.co.y * 0.062 + 0.194
            v.co.z = (v.co.z + 0.5) * (zb - za) + za
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)

        uv_p = bm_p.loops.layers.uv.new("UVMap")
        for f in bm_p.faces:
            if abs(f.normal.x) > 0.85:
                f.material_index = 1
                for loop in f.loops:
                    u = (loop.vert.co.z - z_min) / pcb_len
                    v = (0.225 - loop.vert.co.y) / 0.062
                    loop[uv_p].uv = (u, v)
            else:
                f.material_index = 0
                for loop in f.loops:
                    loop[uv_p].uv = (0.5, 0.5)

        m_p = bpy.data.meshes.new(f"RAM_PCB_Pins_{idx}_{seg_i}")
        bm_p.to_mesh(m_p)
        bm_p.free()
        o_p = bpy.data.objects.new(f"RAM_PCB_Pins_{idx}_{seg_i}", m_p)
        o_p.data.materials.append(mat_pcb)
        o_p.data.materials.append(mat_pins)
        link_obj(o_p, col)


def build_ram():
    reset_scene()
    col = make_col("Corsair_Vengeance_RGB_DDR5")

    img_hs = make_heatspreader_texture()
    img_rgb_side, img_rgb_top = make_rgb_lightbar_textures()
    img_pins = make_gold_pins_texture()

    mat_body = make_pbr_mat("RAM_Black_Anodized", (0.045, 0.047, 0.052), metallic=0.60, roughness=0.34)
    mat_side_tex = make_tex_mat("RAM_Heatspreader_Side", img_hs, metallic=0.55, roughness=0.34)
    mat_rgb_side = make_tex_mat("RAM_Panoramic_RGB_Side", img_rgb_side, metallic=0.05, roughness=0.18, emission_strength=1.35)
    mat_rgb_top = make_tex_mat("RAM_Panoramic_RGB_Top", img_rgb_top, metallic=0.05, roughness=0.18, emission_strength=1.35)
    mat_pcb = make_pbr_mat("RAM_Black_PCB", (0.028, 0.034, 0.030), metallic=0.12, roughness=0.45)
    mat_pins = make_tex_mat("RAM_288Pin_Gold", img_pins, metallic=0.88, roughness=0.22)

    # Dual-channel pair spaced at 19 mm (0.19 BU) DIMMA2 & DIMMB2 pitch
    build_stick(col, -0.095, 1, mat_body, mat_side_tex, mat_rgb_side, mat_rgb_top, mat_pcb, mat_pins)
    build_stick(col, +0.095, 2, mat_body, mat_side_tex, mat_rgb_side, mat_rgb_top, mat_pcb, mat_pins)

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
    build_ram()
