"""
Shared brand logo loader & compositing helpers for Blender 5.2 hardware models.

Loads official brand PNGs from assets/references/brands/, auto-crops tight
bounding boxes, cleanly strips checkerboard backgrounds when alpha is absent,
and supports both 2D texture stamping and 3D alpha-blended PBR decal quads.
"""

import os
import bpy
import bmesh
import numpy as np

BRANDS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "brands")
)


def load_logo_mask(filename):
    """
    Load a brand logo PNG and return a tightly cropped 2D float32 mask in [0, 1]
    using Blender's bottom-up (H, W) row convention (row 0 = bottom, row H-1 = top).
    """
    path = os.path.join(BRANDS_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Brand logo not found: {path}")

    img = bpy.data.images.load(path, check_existing=True)
    w, h = img.size
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    bpy.data.images.remove(img)

    alpha = arr[:, :, 3]
    if float(alpha.min()) < 0.95:
        mask = np.clip(alpha, 0.0, 1.0)
    else:
        # Opaque RGB logo (e.g. dark wordmark on light/checkerboard background)
        gray = arr[:, :, :3].mean(axis=2)
        mask = np.clip((0.70 - gray) / 0.55, 0.0, 1.0)

    ys, xs = np.where(mask > 0.05)
    if len(xs) == 0:
        return np.zeros((1, 1), dtype=np.float32)

    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    return mask[y0:y1, x0:x1].copy()


def resize_mask_bilinear(mask, out_h, out_w):
    """Pure-NumPy bilinear resize for a 2D float32 mask."""
    in_h, in_w = mask.shape
    if out_h <= 0 or out_w <= 0:
        return np.zeros((max(1, out_h), max(1, out_w)), dtype=np.float32)

    y = np.linspace(0.0, in_h - 1.0, out_h, dtype=np.float32)
    x = np.linspace(0.0, in_w - 1.0, out_w, dtype=np.float32)

    y0 = np.floor(y).astype(np.int32)
    x0 = np.floor(x).astype(np.int32)
    y1 = np.minimum(y0 + 1, in_h - 1)
    x1 = np.minimum(x0 + 1, in_w - 1)

    wy = (y - y0)[:, None]
    wx = (x - x0)[None, :]

    top = mask[y0[:, None], x0[None, :]] * (1.0 - wx) + mask[y0[:, None], x1[None, :]] * wx
    bot = mask[y1[:, None], x0[None, :]] * (1.0 - wx) + mask[y1[:, None], x1[None, :]] * wx
    return np.clip(top * (1.0 - wy) + bot * wy, 0.0, 1.0)


def stamp_brand_logo(canvas, filename, cx, cy, max_w, max_h, color, opacity=1.0):
    """
    Alpha-composite a brand logo onto an (H, W, 4) float32 canvas (Blender bottom-up),
    aspect-preserving inside (max_w, max_h) and centered at (cx, cy).
    """
    mask = load_logo_mask(filename)
    mh, mw = mask.shape
    scale = min(max_w / float(mw), max_h / float(mh))
    out_w = max(1, int(round(mw * scale)))
    out_h = max(1, int(round(mh * scale)))

    resized = resize_mask_bilinear(mask, out_h, out_w) * float(opacity)

    ch, cw, _ = canvas.shape
    x0 = int(round(cx - out_w * 0.5))
    y0 = int(round(cy - out_h * 0.5))

    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    dx0 = max(0, x0)
    dy0 = max(0, y0)
    dx1 = min(cw, x0 + out_w)
    dy1 = min(ch, y0 + out_h)
    if dx1 <= dx0 or dy1 <= dy0:
        return

    a = resized[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0), None]
    col_arr = np.array(color[:3], dtype=np.float32)[None, None, :]
    region = canvas[dy0:dy1, dx0:dx1, :3]
    canvas[dy0:dy1, dx0:dx1, :3] = region * (1.0 - a) + col_arr * a


def make_brand_decal_material(name, filename, color=(0.92, 0.93, 0.95), tex_size=512, metallic=0.10, roughness=0.35):
    """Create a packed alpha-blended PBR material from a brand logo PNG."""
    mask = load_logo_mask(filename)
    mh, mw = mask.shape
    aspect = mw / float(mh)

    # Fit into square texture with small margin so UVs never clip
    pad = int(tex_size * 0.04)
    inner = tex_size - 2 * pad
    scale = min(inner / float(mw), inner / float(mh))
    out_w = max(1, int(round(mw * scale)))
    out_h = max(1, int(round(mh * scale)))
    resized = resize_mask_bilinear(mask, out_h, out_w)

    rgba = np.zeros((tex_size, tex_size, 4), dtype=np.float32)
    rgba[:, :, 0] = color[0]
    rgba[:, :, 1] = color[1]
    rgba[:, :, 2] = color[2]

    ox = (tex_size - out_w) // 2
    oy = (tex_size - out_h) // 2
    rgba[oy:oy + out_h, ox:ox + out_w, 3] = resized

    img = bpy.data.images.new(f"{name}_Img", width=tex_size, height=tex_size, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.blend_method = "BLEND"
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat, aspect


def add_brand_decal_quad(col, name, scale, location, rotation, mat):
    """Create a UV-mapped square quad in the local XY plane facing +Z with alpha-blended logo."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    h = scale * 0.5
    v0 = bm.verts.new((-h, -h, 0.0))
    v1 = bm.verts.new((h, -h, 0.0))
    v2 = bm.verts.new((h, h, 0.0))
    v3 = bm.verts.new((-h, h, 0.0))
    face = bm.faces.new((v0, v1, v2, v3))

    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj
