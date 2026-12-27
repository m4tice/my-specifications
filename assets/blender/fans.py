"""
Procedural 1:1 Blender 5.2 Model — Fractal Design Aspect 14 PWM (140x140x25 mm Case Fan)
========================================================================================
100% pure Blender (bpy / bmesh / mathutils) — zero external dependencies.

Scale: 1 Blender unit = 100 mm
Single fan: 140.0 mm (Y) x 140.0 mm (Z) x 25.0 mm (X thickness) -> 1.40 x 1.40 x 0.25 BU

Orientation (matching Tower3D.tsx front intake position with glTF export_yup=True):
  Blender +X -> Three.js +X : Front intake face (curved 7-blade Aspect 14 rotor)
  Blender -X -> Three.js -X : Rear exhaust face (4 curved stator struts)
  Blender +Z -> Three.js +Y : Vertical axis (140 mm)
  Blender -Y -> Three.js +Z : Lateral axis (140 mm)

Exports:
  - assets/blender/fans.blend
  - public/models/fans.glb
"""

import math
import os

import bpy
import bmesh
from mathutils import Matrix

REPO_ROOT = r"D:\workspace\02_PYTHON\my-specifications"
BLEND_OUT = os.path.join(REPO_ROOT, "assets", "blender", "fans.blend")
GLB_OUT = os.path.join(REPO_ROOT, "public", "models", "fans.glb")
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
    scene.render.engine = "BLENDER_EEVEE"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.1


def make_pbr_mat(name, color, metallic=0.0, roughness=0.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def build_shroud(bm, size=1.40, thick=0.25, bore_r=0.665, segs=56):
    half = size * 0.5
    hx = thick * 0.5
    chamfer = 0.065

    def outer_pt(theta):
        ct, st = math.cos(theta), math.sin(theta)
        scale = min(half / max(abs(ct), 1e-6), half / max(abs(st), 1e-6))
        y, z = ct * scale, st * scale
        if abs(y) + abs(z) > (2 * half - chamfer):
            excess = (abs(y) + abs(z) - (2 * half - chamfer)) * 0.5
            y -= math.copysign(excess, y)
            z -= math.copysign(excess, z)
        return y, z

    rin_f, rin_b, rout_f, rout_b = [], [], [], []
    for i in range(segs):
        th = (i * 2.0 * math.pi) / segs
        iy, iz = math.cos(th) * bore_r, math.sin(th) * bore_r
        oy, oz = outer_pt(th)
        rin_f.append(bm.verts.new((+hx, iy, iz)))
        rin_b.append(bm.verts.new((-hx, iy, iz)))
        rout_f.append(bm.verts.new((+hx, oy, oz)))
        rout_b.append(bm.verts.new((-hx, oy, oz)))

    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([rin_f[i], rout_f[i], rout_f[j], rin_f[j]])
        bm.faces.new([rin_b[j], rout_b[j], rout_b[i], rin_b[i]])
        bm.faces.new([rin_f[i], rin_f[j], rin_b[j], rin_b[i]])
        bm.faces.new([rout_f[j], rout_f[i], rout_b[i], rout_b[j]])

    # 4 curved rear stator struts (-X side)
    for k in range(4):
        ang = math.radians(45 + k * 90)
        for s in range(6):
            r0 = 0.21 + (bore_r - 0.21) * (s / 6.0)
            r1 = 0.21 + (bore_r - 0.21) * ((s + 1) / 6.0)
            a0 = ang + 0.22 * (s / 6.0)
            a1 = ang + 0.22 * ((s + 1) / 6.0)
            ym = 0.5 * (r0 * math.cos(a0) + r1 * math.cos(a1))
            zm = 0.5 * (r0 * math.sin(a0) + r1 * math.sin(a1))
            dy = r1 * math.cos(a1) - r0 * math.cos(a0)
            dz = r1 * math.sin(a1) - r0 * math.sin(a0)
            seg_len = math.hypot(dy, dz) + 0.018
            seg_ang = math.atan2(dz, dy)
            ret = bmesh.ops.create_cube(bm, size=1.0)
            mat_t = (
                Matrix.Translation((-hx + 0.025, ym, zm))
                @ Matrix.Rotation(seg_ang, 4, "X")
                @ Matrix.Diagonal((0.030, seg_len, 0.032, 1.0))
            )
            bmesh.ops.transform(bm, matrix=mat_t, verts=ret["verts"])

    # 4 corner mounting screw recesses
    for sy in (-1, 1):
        for sz in (-1, 1):
            bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=16,
                radius1=0.032, radius2=0.032, depth=thick + 0.008,
                matrix=Matrix.Translation((0.0, sy * 0.625, sz * 0.625)) @ Matrix.Rotation(math.pi / 2, 4, "Y"),
            )


def build_aspect14_blades(bm, n_blades=7, hub_r=0.22, tip_r=0.648, blade_thick=0.018):
    """7 deeply swept curved Aspect 14 PWM aerodynamic fan blades."""
    n_rad = 9
    for b_idx in range(n_blades):
        base_ang = (b_idx * 2.0 * math.pi) / n_blades
        rings = []
        for s in range(n_rad + 1):
            t = s / float(n_rad)
            r = hub_r + (tip_r - hub_r) * t
            # Signature Fractal Aspect sweeping sickle arc
            sweep = 0.72 * (t ** 1.32) - 0.16 * t
            chord = (0.20 + 0.18 * math.sin(t * math.pi * 0.76)) * (0.76 if t > 0.92 else 1.0)
            pitch = math.radians(46.0 - 22.0 * t)
            camber = 0.030 * math.sin(t * math.pi)

            ang_c = base_ang + sweep
            ty, tz = -math.sin(ang_c), math.cos(ang_c)
            ry, rz = math.cos(ang_c), math.sin(ang_c)

            hc_ax = 0.5 * chord * math.sin(pitch)
            hc_tan = 0.5 * chord * math.cos(pitch)
            nx = math.cos(pitch)
            ntan = -math.sin(pitch)
            ht = blade_thick * (1.0 - 0.35 * t) * 0.5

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
                px = d_ax + nx * d_n
                py = r * ry + (d_tan + ntan * d_n) * ty
                pz = r * rz + (d_tan + ntan * d_n) * tz
                ring.append(bm.verts.new((px, py, pz)))
            rings.append(ring)

        m = len(rings[0])
        for s in range(n_rad):
            r0, r1 = rings[s], rings[s + 1]
            for k in range(m):
                kn = (k + 1) % m
                bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])
        bm.faces.new(rings[-1])


def build_fans():
    reset_scene()
    col = bpy.data.collections.new("Fractal_Aspect_14_PWM")
    bpy.context.scene.collection.children.link(col)

    mat_frame = make_pbr_mat("Aspect14_Frame", (0.045, 0.048, 0.055), metallic=0.10, roughness=0.46)
    mat_blade = make_pbr_mat("Aspect14_Blades", (0.065, 0.070, 0.080), metallic=0.14, roughness=0.34)
    mat_hub_cap = make_pbr_mat("Aspect14_Hub_Cap", (0.14, 0.15, 0.17), metallic=0.58, roughness=0.28)

    bm_f = bmesh.new()
    build_shroud(bm_f)
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    m_f = bpy.data.meshes.new("Aspect14_Frame")
    bm_f.to_mesh(m_f)
    bm_f.free()
    o_f = bpy.data.objects.new("Aspect14_Frame", m_f)
    o_f.data.materials.append(mat_frame)
    col.objects.link(o_f)

    bm_r = bmesh.new()
    bmesh.ops.create_cone(
        bm_r, cap_ends=True, cap_tris=False, segments=36,
        radius1=0.225, radius2=0.225, depth=0.195,
        matrix=Matrix.Rotation(math.pi / 2, 4, "Y"),
    )
    build_aspect14_blades(bm_r)
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    m_r = bpy.data.meshes.new("Aspect14_Rotor")
    bm_r.to_mesh(m_r)
    bm_r.free()
    o_r = bpy.data.objects.new("Aspect14_Rotor", m_r)
    o_r.data.materials.append(mat_blade)
    col.objects.link(o_r)

    bm_c = bmesh.new()
    bmesh.ops.create_cone(
        bm_c, cap_ends=True, cap_tris=False, segments=32,
        radius1=0.155, radius2=0.145, depth=0.025,
        matrix=Matrix.Translation((0.105, 0.0, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Y"),
    )
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    m_c = bpy.data.meshes.new("Aspect14_HubCap")
    bm_c.to_mesh(m_c)
    bm_c.free()
    o_c = bpy.data.objects.new("Aspect14_HubCap", m_c)
    o_c.data.materials.append(mat_hub_cap)
    col.objects.link(o_c)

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
    build_fans()
