"""
Procedural 1:1 Blender 5.2 Model — Precision PC Cable Plugs & Cable Combs Kit
=============================================================================
100% pure Blender (bpy / bmesh / mathutils) — zero external dependencies.

Scale: 1 Blender unit = 100 mm
Origin & Axis Convention (with glTF export_yup=True -> Three.js):
  - Origin (0, 0, 0) is the SOCKET MATING FACE (flush with the port mouth).
  - Blender -Y -> Three.js +Z : Wire exit direction (plug extends from z = -0.02 inside socket to z = +L outside)
  - Blender +X -> Three.js +X : Plug long width axis
  - Blender +Z -> Three.js +Y : Plug thickness / latch side (+Y)

Every plug's outer dimensions match its exact Blender socket in
psu.py, gpu.py, and motherboard.py without clipping or floating.

Exports:
  - assets/blender/cables_kit.blend
  - public/models/cables_kit.glb
"""

import os

import bpy
import bmesh
from mathutils import Matrix

REPO_ROOT = r"D:\workspace\02_PYTHON\my-specifications"
BLEND_OUT = os.path.join(REPO_ROOT, "assets", "blender", "cables_kit.blend")
GLB_OUT = os.path.join(REPO_ROOT, "public", "models", "cables_kit.glb")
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


def add_box(bm, cx, cy, cz, sx, sy, sz, mat_idx=0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=ret["verts"])
    vset = set(ret["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def finalize_obj(col, name, bm, mats):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    for m in mats:
        obj.data.materials.append(m)
    col.objects.link(obj)
    return obj


def build_cables_kit():
    reset_scene()
    col = bpy.data.collections.new("Cable_Connectors_Kit")
    bpy.context.scene.collection.children.link(col)

    mat_plastic = make_pbr_mat("Plug_Matte_Black", (0.032, 0.035, 0.040), metallic=0.04, roughness=0.48)
    mat_plastic_dark = make_pbr_mat("Plug_Dark_Housing", (0.018, 0.020, 0.024), metallic=0.06, roughness=0.40)
    mat_latch = make_pbr_mat("Plug_Latch_Charcoal", (0.065, 0.070, 0.078), metallic=0.08, roughness=0.42)
    mat_steel = make_pbr_mat("Plug_Shield_Steel", (0.68, 0.70, 0.73), metallic=0.88, roughness=0.26)
    mat_amber = make_pbr_mat("Plug_12V2x6_Safety", (0.85, 0.56, 0.04), metallic=0.05, roughness=0.36)
    mat_usb_blue = make_pbr_mat("Plug_USB3_Blue", (0.02, 0.22, 0.68), metallic=0.05, roughness=0.38)
    mat_argb_cyan = make_pbr_mat("Plug_ARGB_Cyan", (0.04, 0.58, 0.74), metallic=0.05, roughness=0.35)
    mat_comb = make_pbr_mat("Cable_Comb_Black", (0.025, 0.028, 0.033), metallic=0.15, roughness=0.35)

    # Helper: In Blender, y > 0 goes INTO the socket; y < 0 extends OUT toward wire exit (= Three.js +Z)

    # 1. Plug_ATX24 — fits motherboard ATX_PWR1 (w=0.522, t=0.102, extends 0.14 outside)
    bm = bmesh.new()
    add_box(bm, 0.0, -0.055, 0.0, 0.515, 0.15, 0.098, 0)
    add_box(bm, 0.0, -0.140, 0.0, 0.490, 0.03, 0.086, 1)
    add_box(bm, 0.0, -0.065, 0.058, 0.065, 0.12, 0.020, 2)
    add_box(bm, 0.168, -0.055, 0.0, 0.008, 0.152, 0.102, 1)
    finalize_obj(col, "Plug_ATX24", bm, [mat_plastic, mat_plastic_dark, mat_latch])

    # 2. Plug_EPS8 — fits motherboard CPU_PWR1 & PCIE_PWR1 (w=0.186, t=0.102, extends 0.13 outside)
    bm = bmesh.new()
    add_box(bm, 0.0, -0.050, 0.0, 0.182, 0.14, 0.098, 0)
    add_box(bm, 0.0, -0.130, 0.0, 0.168, 0.03, 0.086, 1)
    add_box(bm, 0.0, -0.060, 0.058, 0.055, 0.11, 0.020, 2)
    add_box(bm, 0.0, -0.050, 0.0, 0.007, 0.142, 0.102, 1)
    finalize_obj(col, "Plug_EPS8", bm, [mat_plastic, mat_plastic_dark, mat_latch])

    # 3. Plug_12V2x6 — fits GPU_12V2x6 (w=0.195, t=0.092, extends 0.15 outside, amber safety collar at socket)
    bm = bmesh.new()
    add_box(bm, 0.0, 0.012, 0.0, 0.175, 0.045, 0.080, 0)
    add_box(bm, 0.0, -0.018, 0.0, 0.194, 0.018, 0.090, 3)
    add_box(bm, 0.0, -0.082, 0.0, 0.190, 0.115, 0.088, 0)
    add_box(bm, 0.0, -0.068, 0.052, 0.090, 0.095, 0.022, 1)
    add_box(bm, 0.0, -0.072, 0.068, 0.048, 0.105, 0.014, 2)
    add_box(bm, 0.0, -0.155, 0.0, 0.168, 0.040, 0.076, 1)
    finalize_obj(col, "Plug_12V2x6", bm, [mat_plastic, mat_plastic_dark, mat_latch, mat_amber])

    # 4. Plug_Type5_18Pin — fits PSU Type5_ATX_18pin (2x9 Micro-Fit: w=0.285, t=0.072)
    bm = bmesh.new()
    add_box(bm, 0.0, -0.045, 0.0, 0.282, 0.125, 0.070, 0)
    add_box(bm, 0.0, -0.118, 0.0, 0.265, 0.028, 0.062, 1)
    add_box(bm, 0.0, -0.055, 0.042, 0.055, 0.095, 0.016, 2)
    finalize_obj(col, "Plug_Type5_18Pin", bm, [mat_plastic, mat_plastic_dark, mat_latch])

    # 5. Plug_Type5_8Pin — fits PSU Type5_CPU_PCIe_1..4 (2x4 or 4x2 Micro-Fit: w=0.136, t=0.072)
    bm = bmesh.new()
    add_box(bm, 0.0, -0.045, 0.0, 0.134, 0.120, 0.070, 0)
    add_box(bm, 0.0, -0.115, 0.0, 0.122, 0.026, 0.060, 1)
    add_box(bm, 0.0, -0.055, 0.042, 0.044, 0.090, 0.016, 2)
    finalize_obj(col, "Plug_Type5_8Pin", bm, [mat_plastic, mat_plastic_dark, mat_latch])

    # 6. Plug_USB3 — fits motherboard 90° JUSB3 (w=0.250, t=0.090)
    bm = bmesh.new()
    add_box(bm, 0.0, -0.055, 0.0, 0.246, 0.140, 0.088, 0)
    add_box(bm, 0.0, -0.016, 0.0, 0.252, 0.020, 0.092, 2)
    add_box(bm, 0.0, -0.135, 0.0, 0.220, 0.032, 0.076, 1)
    finalize_obj(col, "Plug_USB3", bm, [mat_plastic, mat_plastic_dark, mat_usb_blue])

    # 7. Plug_USBC_TypeE — fits motherboard 90° JUSBC1 (w=0.130, t=0.066)
    bm = bmesh.new()
    add_box(bm, 0.0, -0.020, 0.0, 0.124, 0.075, 0.054, 1)
    add_box(bm, 0.0, -0.085, 0.0, 0.134, 0.065, 0.066, 0)
    finalize_obj(col, "Plug_USBC_TypeE", bm, [mat_plastic, mat_steel])

    # 8. Plug_PWM4 — fits motherboard 4-pin PWM fan headers (w=0.108, t=0.050)
    bm = bmesh.new()
    add_box(bm, 0.0, -0.045, 0.0, 0.106, 0.115, 0.048, 0)
    add_box(bm, -0.034, -0.040, 0.030, 0.014, 0.095, 0.014, 1)
    add_box(bm, 0.034, -0.040, 0.030, 0.014, 0.095, 0.014, 1)
    finalize_obj(col, "Plug_PWM4", bm, [mat_plastic, mat_latch])

    # 9. Plug_ARGB3 — fits motherboard 3-pin 5V ARGB header (w=0.108, t=0.050)
    bm = bmesh.new()
    add_box(bm, 0.0, -0.045, 0.0, 0.106, 0.115, 0.048, 0)
    add_box(bm, 0.0, -0.030, 0.0, 0.110, 0.022, 0.052, 1)
    finalize_obj(col, "Plug_ARGB3", bm, [mat_plastic, mat_argb_cyan])

    # 10. Plug_FPanel — fits motherboard JFP1 / JAUD1 9-pin headers (w=0.128, t=0.052)
    bm = bmesh.new()
    add_box(bm, 0.0, -0.045, 0.0, 0.126, 0.115, 0.050, 0)
    add_box(bm, 0.0, -0.108, 0.0, 0.114, 0.022, 0.044, 1)
    finalize_obj(col, "Plug_FPanel", bm, [mat_plastic, mat_plastic_dark])

    # 11. Comb_24Pin — centered at (0,0,0), wire passes along -Y/+Y (= Three.js Z)
    bm = bmesh.new()
    add_box(bm, 0.0, 0.0, 0.028, 0.22, 0.042, 0.014, 0)
    add_box(bm, 0.0, 0.0, -0.028, 0.22, 0.042, 0.014, 0)
    for k in range(5):
        x = -0.10 + k * 0.05
        add_box(bm, x, 0.0, 0.0, 0.012, 0.040, 0.048, 0)
    finalize_obj(col, "Comb_24Pin", bm, [mat_comb])

    # 12. Comb_8Pin — compact cable comb for 12V-2x6 / EPS8
    bm = bmesh.new()
    add_box(bm, 0.0, 0.0, 0.025, 0.13, 0.040, 0.013, 0)
    add_box(bm, 0.0, 0.0, -0.025, 0.13, 0.040, 0.013, 0)
    for k in range(4):
        x = -0.056 + k * (0.112 / 3.0)
        add_box(bm, x, 0.0, 0.0, 0.011, 0.038, 0.042, 0)
    finalize_obj(col, "Comb_8Pin", bm, [mat_comb])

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
    build_cables_kit()
