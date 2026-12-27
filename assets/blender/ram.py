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

import bpy
import bmesh
import numpy as np
from mathutils import Vector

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
# Crisp 5x7 Pixel Font for //VENGEANCE and DDR5 Markings
# ---------------------------------------------------------------------------
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "V": ["10001", "10001", "10001", "10001", "01010", "01010", "00100"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(img, text, x0, y0, sx, sy, color, spacing=1.3):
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


def make_heatspreader_texture():
    """1024x384 matte-black aluminum with Corsair micro-triangle pattern + //VENGEANCE & DDR5."""
    w, h = 1024, 384
    img = np.zeros((h, w, 4), dtype=np.float32)
    # Matte anodized charcoal-black base
    img[:, :, 0] = 0.055
    img[:, :, 1] = 0.058
    img[:, :, 2] = 0.065
    img[:, :, 3] = 1.0

    # Corsair geometric micro-triangle pattern on left & right wings
    yy, xx = np.mgrid[0:h, 0:w]
    cell = 18
    u = (xx % cell) / float(cell)
    v = (yy % cell) / float(cell)
    tri = (u + v < 0.72) & (u > 0.14) & (v > 0.14)
    # Mask triangles onto the textured wings (leaving clean center band for //VENGEANCE)
    wing_mask = ((xx < 340) | (xx > 684)) & (yy > 64) & (yy < 318)
    pattern = tri & wing_mask
    img[pattern, 0] = 0.088
    img[pattern, 1] = 0.092
    img[pattern, 2] = 0.102

    # Subtle horizontal brushed metallic accent stripe along top & bottom edges
    img[320:334, :, :3] = 0.085
    img[42:54, :, :3] = 0.042

    # Center brushed dark-silver nameplate band
    img[118:266, 355:669, :3] = 0.046

    # Crisp white/silver "//VENGEANCE" text
    silver = np.array([0.86, 0.88, 0.92], dtype=np.float32)
    draw_text(img, "//VENGEANCE", 374, 212, 4.0, 5.2, silver, spacing=1.2)

    # "DDR5" badge near top-right corner
    draw_text(img, "DDR5", 856, 300, 3.8, 4.4, silver, spacing=1.2)

    tex = bpy.data.images.new("RAM_Heatspreader_Tex", width=w, height=h, alpha=True)
    tex.pixels.foreach_set(img.ravel())
    tex.pack()
    return tex


def make_rgb_lightbar_texture():
    """512x64 vibrant 10-zone panoramic ARGB gradient matching Corsair Vengeance RGB DDR5."""
    w, h = 512, 64
    img = np.ones((h, w, 4), dtype=np.float32)
    t = np.linspace(0.0, 1.0, w, dtype=np.float32)

    # Smooth cyan -> electric blue -> violet -> magenta -> warm coral-gold spectrum
    stops_t = np.array([0.0, 0.22, 0.45, 0.68, 0.86, 1.0], dtype=np.float32)
    stops_r = np.array([0.10, 0.18, 0.56, 0.96, 0.98, 0.20], dtype=np.float32)
    stops_g = np.array([0.88, 0.52, 0.24, 0.22, 0.62, 0.90], dtype=np.float32)
    stops_b = np.array([0.98, 0.98, 0.96, 0.68, 0.20, 0.85], dtype=np.float32)

    r = np.interp(t, stops_t, stops_r)
    g = np.interp(t, stops_t, stops_g)
    b = np.interp(t, stops_t, stops_b)

    # Soft diffused white core along vertical center of lightbar
    vy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    core = np.clip(1.0 - 0.35 * (vy ** 2), 0.65, 1.0)
    img[:, :, 0] = np.clip(r[None, :] * core + 0.12, 0.0, 1.0)
    img[:, :, 1] = np.clip(g[None, :] * core + 0.12, 0.0, 1.0)
    img[:, :, 2] = np.clip(b[None, :] * core + 0.12, 0.0, 1.0)

    tex = bpy.data.images.new("RAM_RGB_Lightbar_Tex", width=w, height=h, alpha=True)
    tex.pixels.foreach_set(img.ravel())
    tex.pack()
    return tex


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


# ---------------------------------------------------------------------------
# Single Vengeance RGB DDR5 Stick Builder
# ---------------------------------------------------------------------------
def build_stick(col, x_center, idx, mat_body, mat_side_tex, mat_rgb, mat_pcb, mat_pins):
    """Build one 138 x 45 x 7.2 mm Corsair Vengeance RGB DDR5 stick centered at x_center."""
    L_half = 0.69     # Z: -0.69 .. +0.69 (138 mm)
    # Height along Y: bottom gold edge at Y = +0.225, top RGB diffuser at Y = -0.225 (45 mm)
    # 1) Main aluminum heatspreader shell (Y = -0.155 .. +0.165, thickness X = 0.072)
    bm = bmesh.new()
    tx = 0.036
    # Cross-section in YZ with beveled top shoulders
    y_bot = 0.165
    y_top = -0.155
    z_top_in = L_half - 0.025

    # Build rectangular prism with UV-mapped ±X faces for //VENGEANCE + triangles
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * (2 * tx) + x_center
        v.co.y = v.co.y * (y_bot - y_top) + (y_bot + y_top) * 0.5
        v.co.z = v.co.z * (2 * L_half)

    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.006, segments=2, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        if abs(f.normal.x) > 0.85:
            f.material_index = 1  # Textured side panel
            for loop in f.loops:
                u = (loop.vert.co.z + L_half) / (2 * L_half)
                if f.normal.x < 0:
                    u = 1.0 - u
                v = (y_bot - loop.vert.co.y) / (y_bot - y_top)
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

    # 2) Panoramic 10-zone tapered RGB Lightbar (Y = -0.225 .. -0.150, beveled ends)
    bm_r = bmesh.new()
    rx = 0.031
    y_r_bot = -0.150
    y_r_top = -0.225
    # Tapered trapezoid profile in YZ plane (matching angled Vengeance RGB lightbar ends)
    pts_yz = [
        (y_r_bot, -L_half + 0.005),
        (y_r_bot, L_half - 0.005),
        (y_r_top + 0.012, L_half - 0.022),
        (y_r_top, L_half - 0.060),
        (y_r_top, -L_half + 0.060),
        (y_r_top + 0.012, -L_half + 0.022),
    ]
    v_l = [bm_r.verts.new((x_center - rx, y, z)) for (y, z) in pts_yz]
    v_r = [bm_r.verts.new((x_center + rx, y, z)) for (y, z) in pts_yz]
    n = len(pts_yz)
    bm_r.faces.new(v_l)
    bm_r.faces.new(list(reversed(v_r)))
    for k in range(n):
        kn = (k + 1) % n
        bm_r.faces.new([v_l[k], v_l[kn], v_r[kn], v_r[k]])
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)

    uv_r = bm_r.loops.layers.uv.new("UVMap")
    for f in bm_r.faces:
        for loop in f.loops:
            u = (loop.vert.co.z + L_half) / (2 * L_half)
            v = (loop.vert.co.x - (x_center - rx)) / (2 * rx)
            loop[uv_r].uv = (u, v)

    m_rgb = bpy.data.meshes.new(f"RAM_RGB_Lightbar_{idx}")
    bm_r.to_mesh(m_rgb)
    bm_r.free()
    o_rgb = bpy.data.objects.new(f"RAM_RGB_Lightbar_{idx}", m_rgb)
    o_rgb.data.materials.append(mat_rgb)
    link_obj(o_rgb, col)

    # 3) Exposed Black PCB & 288-pin Gold Edge Connector with off-center DDR5 Key Notch
    # Split into two segments around the off-center notch at Z = +0.055 (54% from one end)
    pcb_len = 1.3335  # Standard 133.35 mm DDR5 PCB
    z_min = -pcb_len * 0.5
    z_max = pcb_len * 0.5
    notch_z0 = 0.032
    notch_z1 = 0.068

    for seg_i, (za, zb) in enumerate([(z_min, notch_z0), (notch_z1, z_max)]):
        bm_p = bmesh.new()
        bmesh.ops.create_cube(bm_p, size=1.0)
        for v in bm_p.verts:
            v.co.x = v.co.x * 0.014 + x_center
            v.co.y = v.co.y * 0.065 + 0.1925  # Y: 0.160 .. 0.225
            v.co.z = (v.co.z + 0.5) * (zb - za) + za
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)

        uv_p = bm_p.loops.layers.uv.new("UVMap")
        for f in bm_p.faces:
            if abs(f.normal.x) > 0.85:
                f.material_index = 1
                for loop in f.loops:
                    u = (loop.vert.co.z - z_min) / pcb_len
                    v = (0.225 - loop.vert.co.y) / 0.065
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
    img_rgb = make_rgb_lightbar_texture()
    img_pins = make_gold_pins_texture()

    mat_body = make_pbr_mat("RAM_Black_Anodized", (0.055, 0.058, 0.064), metallic=0.62, roughness=0.34)
    mat_side_tex = make_tex_mat("RAM_Heatspreader_Side", img_hs, metallic=0.52, roughness=0.36)
    mat_rgb = make_tex_mat("RAM_Panoramic_RGB", img_rgb, metallic=0.05, roughness=0.18, emission_strength=1.4)
    mat_pcb = make_pbr_mat("RAM_Black_PCB", (0.03, 0.032, 0.036), metallic=0.12, roughness=0.45)
    mat_pins = make_tex_mat("RAM_288Pin_Gold", img_pins, metallic=0.88, roughness=0.22)

    # Dual-channel pair spaced at 19 mm (0.19 BU) DIMMA2 & DIMMB2 pitch
    build_stick(col, -0.095, 1, mat_body, mat_side_tex, mat_rgb, mat_pcb, mat_pins)
    build_stick(col, +0.095, 2, mat_body, mat_side_tex, mat_rgb, mat_pcb, mat_pins)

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
