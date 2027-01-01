"""
Master 1:1 Blender 5.2 PC Assembly & Precision Cable Harness Generator
======================================================================
100% pure Blender (bpy / bmesh / mathutils) — zero external dependencies.

What this script does:
  1. Appends all 1:1 hardware models (case, motherboard, cpu, ram, cooler,
     gpu, psu, 2x front fans) at their exact Tower3D.tsx world coordinates
     into a single master assembly: assets/blender/pc_assembly.blend.
  2. Builds a clean, collision-free, zero-crossing 3D cable harness routed
     through the Fractal Design North's actual rear cable channel, 3x Fractal
     Velcro straps (X=+1.46), rubber grommets (X=+1.08, Z=+0.96/-0.36), and
     PSU shroud cutouts — with beveled plugs seated flush into every port.
  3. Exports ONLY the `Cable_Harness` collection (11 named cable objects,
     one per wire.id) to public/models/cables_harness.glb for Tower3D.tsx.

Coordinate mapping (glTF export_yup=True):
  Three.js (X, Y, Z)  <-->  Blender (X, -Z, Y)
"""

import math
import os

import bpy
import bmesh
from mathutils import Matrix, Vector

REPO_ROOT = r"D:\workspace\02_PYTHON\my-specifications"
BLENDER_DIR = os.path.join(REPO_ROOT, "assets", "blender")
ASSEMBLY_BLEND = os.path.join(BLENDER_DIR, "pc_assembly.blend")
HARNESS_GLB = os.path.join(REPO_ROOT, "public", "models", "cables_harness.glb")
os.makedirs(os.path.dirname(HARNESS_GLB), exist_ok=True)


def t2b(x, y, z):
    """Convert Three.js (x, y, z) -> Blender (x, -z, y)."""
    return Vector((x, -z, y))


def reset_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    bpy.context.scene.render.engine = "BLENDER_EEVEE"
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.1


def append_blend_at(filename, collection_name, three_pos, parent_col, scale=(1.0, 1.0, 1.0)):
    """Append all objects from a component .blend file and offset them to three_pos."""
    path = os.path.join(BLENDER_DIR, filename)
    if not os.path.exists(path):
        print(f"WARNING: missing {path}")
        return
    with bpy.data.libraries.load(path, link=False) as (data_from, data_to):
        data_to.objects = [name for name in data_from.objects]

    sub = bpy.data.collections.new(collection_name)
    parent_col.children.link(sub)
    offset = t2b(*three_pos)
    sx, sy, sz = scale[0], scale[2], scale[1]  # Three.js (X, Y, Z) -> Blender (X, Z, Y) scale axes
    for obj in data_to.objects:
        if obj is None or obj.type in ("LIGHT", "CAMERA"):
            continue
        # Only transform top-level objects (children inherit parent transform)
        if obj.parent is None:
            obj.scale = (obj.scale.x * sx, obj.scale.y * sy, obj.scale.z * sz)
            obj.location = Vector((obj.location.x * sx, obj.location.y * sy, obj.location.z * sz)) + offset
        sub.objects.link(obj)


def make_pbr_mat(name, color, metallic=0.0, roughness=0.48):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def add_box_local(bm, mat_xform, cx, cy, cz, sx, sy, sz, mat_idx=0):
    """Add a box in plug-local coordinates transformed by mat_xform.
    Plug-local convention:
      +X : plug long width
      +Y : plug thickness / latch side
      +Z : wire exit normal (z=0 is socket mating face; z>0 extends outside)
    """
    ret = bmesh.ops.create_cube(bm, size=1.0)
    local_m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat_xform @ local_m, verts=ret["verts"])
    vset = set(ret["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def basis_matrix(origin, long_axis, normal):
    """Orthonormal 4x4 matrix where local +X = long_axis, local +Z = normal."""
    z = Vector(normal).normalized()
    x = Vector(long_axis).normalized()
    y = z.cross(x).normalized()
    x = y.cross(z).normalized()
    m = Matrix((
        (x.x, y.x, z.x, origin.x),
        (x.y, y.y, z.y, origin.y),
        (x.z, y.z, z.z, origin.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    return m


def add_plug_geometry(bm, plug_kind, origin, long_axis, normal, mat_map):
    """Add a crisp, socket-matched connector plug into `bm`."""
    m = basis_matrix(origin, long_axis, normal)
    # mat indices: 0=cable_sleeve, 1=plug_body, 2=plug_boot, 3=latch, 4=accent_amber, 5=accent_blue, 6=accent_cyan, 7=steel
    if plug_kind == "ATX24":
        add_box_local(bm, m, 0.0, 0.0, 0.055, 0.515, 0.098, 0.145, 1)
        add_box_local(bm, m, 0.0, 0.0, 0.140, 0.490, 0.086, 0.032, 2)
        add_box_local(bm, m, 0.0, 0.058, 0.062, 0.065, 0.022, 0.120, 3)
        add_box_local(bm, m, 0.168, 0.0, 0.055, 0.008, 0.102, 0.148, 2)
    elif plug_kind == "EPS8":
        add_box_local(bm, m, 0.0, 0.0, 0.050, 0.182, 0.098, 0.135, 1)
        add_box_local(bm, m, 0.0, 0.0, 0.130, 0.168, 0.086, 0.030, 2)
        add_box_local(bm, m, 0.0, 0.058, 0.058, 0.055, 0.020, 0.108, 3)
        add_box_local(bm, m, 0.0, 0.0, 0.050, 0.007, 0.102, 0.138, 2)
    elif plug_kind == "12V2x6":
        add_box_local(bm, m, 0.0, 0.0, -0.010, 0.174, 0.080, 0.040, 1)
        add_box_local(bm, m, 0.0, 0.0, 0.018, 0.194, 0.092, 0.020, 4)  # Amber zero-gap band
        add_box_local(bm, m, 0.0, 0.0, 0.084, 0.190, 0.090, 0.118, 1)
        add_box_local(bm, m, 0.0, 0.054, 0.070, 0.092, 0.024, 0.095, 2)  # 4-pin sense hood
        add_box_local(bm, m, 0.0, 0.070, 0.074, 0.050, 0.015, 0.105, 3)  # Latch clip
        add_box_local(bm, m, 0.0, 0.0, 0.158, 0.168, 0.078, 0.038, 2)
    elif plug_kind == "Type5_18Pin":
        add_box_local(bm, m, 0.0, 0.0, 0.058, 0.285, 0.074, 0.140, 1)
        add_box_local(bm, m, 0.0, 0.0, 0.138, 0.268, 0.064, 0.030, 2)
        add_box_local(bm, m, 0.0, 0.044, 0.065, 0.058, 0.018, 0.105, 3)
    elif plug_kind == "Type5_10Pin":
        add_box_local(bm, m, 0.0, 0.0, 0.056, 0.168, 0.074, 0.138, 1)
        add_box_local(bm, m, 0.0, 0.0, 0.135, 0.154, 0.064, 0.028, 2)
        add_box_local(bm, m, 0.0, 0.044, 0.063, 0.048, 0.018, 0.100, 3)
    elif plug_kind == "Type5_8Pin":
        add_box_local(bm, m, 0.0, 0.0, 0.055, 0.138, 0.074, 0.135, 1)
        add_box_local(bm, m, 0.0, 0.0, 0.132, 0.124, 0.064, 0.028, 2)
        add_box_local(bm, m, 0.0, 0.044, 0.062, 0.046, 0.018, 0.098, 3)
    elif plug_kind == "Type5_6Pin":
        add_box_local(bm, m, 0.0, 0.0, 0.052, 0.106, 0.074, 0.130, 1)
        add_box_local(bm, m, 0.0, 0.0, 0.126, 0.094, 0.064, 0.026, 2)
        add_box_local(bm, m, 0.0, 0.044, 0.058, 0.040, 0.018, 0.092, 3)
    elif plug_kind == "Molex4":
        # Chunky 4-pin PATA Molex connector (~21 mm wide) with side pinch tabs
        add_box_local(bm, m, 0.0, 0.0, 0.060, 0.210, 0.088, 0.145, 1)
        add_box_local(bm, m, -0.118, 0.0, 0.052, 0.026, 0.058, 0.095, 3)
        add_box_local(bm, m, 0.118, 0.0, 0.052, 0.026, 0.058, 0.095, 3)
        add_box_local(bm, m, 0.0, 0.0, 0.140, 0.188, 0.074, 0.030, 2)
    elif plug_kind == "USB3":
        add_box_local(bm, m, 0.0, 0.0, 0.055, 0.246, 0.088, 0.140, 1)
        add_box_local(bm, m, 0.0, 0.0, 0.016, 0.252, 0.092, 0.022, 5)  # USB 3.0 blue collar
        add_box_local(bm, m, 0.0, 0.0, 0.136, 0.220, 0.076, 0.032, 2)
    elif plug_kind == "USBC_TypeE":
        add_box_local(bm, m, 0.0, 0.0, 0.025, 0.124, 0.054, 0.075, 7)  # Metallic steel shield
        add_box_local(bm, m, 0.0, 0.0, 0.090, 0.134, 0.066, 0.068, 1)
    elif plug_kind == "PWM4":
        add_box_local(bm, m, 0.0, 0.0, 0.048, 0.106, 0.048, 0.115, 1)
        add_box_local(bm, m, -0.034, 0.030, 0.042, 0.014, 0.014, 0.095, 3)
        add_box_local(bm, m, 0.034, 0.030, 0.042, 0.014, 0.014, 0.095, 3)
    elif plug_kind == "ARGB3":
        add_box_local(bm, m, 0.0, 0.0, 0.048, 0.106, 0.048, 0.115, 1)
        add_box_local(bm, m, 0.0, 0.0, 0.032, 0.112, 0.052, 0.024, 6)  # 5V cyan accent
    elif plug_kind == "FPanel":
        add_box_local(bm, m, 0.0, 0.0, 0.048, 0.126, 0.050, 0.115, 1)
        add_box_local(bm, m, 0.0, 0.0, 0.110, 0.114, 0.044, 0.024, 2)


def add_comb_geometry(bm, comb_kind, origin, side, tangent):
    """Add a closed-slot cable comb centered on the ribbon at `origin`."""
    m = basis_matrix(origin, side, tangent)
    if comb_kind == "Comb_24Pin":
        add_box_local(bm, m, 0.0, 0.026, 0.0, 0.19, 0.013, 0.042, 2)
        add_box_local(bm, m, 0.0, -0.026, 0.0, 0.19, 0.013, 0.042, 2)
        for k in range(5):
            x = -0.088 + k * 0.044
            add_box_local(bm, m, x, 0.0, 0.0, 0.011, 0.044, 0.040, 2)
    elif comb_kind == "Comb_8Pin":
        add_box_local(bm, m, 0.0, 0.024, 0.0, 0.115, 0.012, 0.038, 2)
        add_box_local(bm, m, 0.0, -0.024, 0.0, 0.115, 0.012, 0.038, 2)
        for k in range(4):
            x = -0.050 + k * (0.100 / 3.0)
            add_box_local(bm, m, x, 0.0, 0.0, 0.010, 0.040, 0.036, 2)


def fillet_polyline(points, corner_radius=0.14, arc_steps=6):
    """Convert an orthogonal/polygonal routing path into a smooth rounded polyline."""
    pts = [Vector(p) for p in points]
    if len(pts) < 3:
        return pts

    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p_prev, p_curr, p_next = pts[i - 1], pts[i], pts[i + 1]
        v1 = p_prev - p_curr
        v2 = p_next - p_curr
        len1, len2 = v1.length, v2.length
        if len1 < 1e-4 or len2 < 1e-4:
            out.append(p_curr)
            continue
        u1 = v1 / len1
        u2 = v2 / len2
        dot = max(-0.999, min(0.999, u1.dot(u2)))
        if dot < -0.995:  # Nearly straight
            out.append(p_curr)
            continue
        # Clamp trim distance to 42% of shorter adjacent segment
        d = min(corner_radius, len1 * 0.42, len2 * 0.42)
        a = p_curr + u1 * d
        b = p_curr + u2 * d
        # Quadratic Bezier fillet from a -> p_curr -> b
        for step in range(arc_steps + 1):
            t = step / arc_steps
            mt = 1.0 - t
            pt = mt * mt * a + 2.0 * mt * t * p_curr + t * t * b
            out.append(pt)
    out.append(pts[-1])
    return out


def resample_polyline(pts, step_size=0.06):
    """Uniformly resample polyline so tube rings are smooth and evenly spaced."""
    if len(pts) < 2:
        return pts
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + (pts[i] - pts[i - 1]).length)
    total = cum[-1]
    if total < 1e-5:
        return pts
    n = max(12, int(total / step_size))
    res = []
    seg = 0
    for k in range(n + 1):
        target = total * (k / n)
        while seg < len(cum) - 2 and cum[seg + 1] < target:
            seg += 1
        d0, d1 = cum[seg], cum[seg + 1]
        frac = 0.0 if d1 - d0 < 1e-6 else (target - d0) / (d1 - d0)
        res.append(pts[seg].lerp(pts[seg + 1], frac))
    return res


def add_tube_to_bm(bm, pts, radius, radial_segs=8, mat_idx=0):
    """Sweep a smooth circular tube along `pts` directly into `bm`."""
    n = len(pts)
    if n < 2:
        return

    tangents = []
    for i in range(n):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if t.length_squared < 1e-8:
            t = Vector((0.0, 0.0, 1.0))
        tangents.append(t)

    # Parallel-transport frame along the curve to avoid sudden twists
    ref = Vector((0.0, 0.0, 1.0)) if abs(tangents[0].z) < 0.9 else Vector((1.0, 0.0, 0.0))
    normal = tangents[0].cross(ref).normalized()
    rings = []

    for i in range(n):
        t = tangents[i]
        if i > 0:
            # Project previous normal perpendicular to new tangent
            normal = normal - t * normal.dot(t)
            if normal.length_squared < 1e-8:
                ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                normal = t.cross(ref).normalized()
            else:
                normal.normalize()
        binorm = t.cross(normal).normalized()
        ring = []
        for s in range(radial_segs):
            ang = 2.0 * math.pi * s / radial_segs
            offset = (math.cos(ang) * normal + math.sin(ang) * binorm) * radius
            ring.append(bm.verts.new(pts[i] + offset))
        rings.append(ring)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(radial_segs):
            sn = (s + 1) % radial_segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
            f.smooth = True

    # End caps
    f0 = bm.faces.new(list(reversed(rings[0])))
    f0.material_index = mat_idx
    f1 = bm.faces.new(rings[-1])
    f1.material_index = mat_idx


def build_cable_object(col, wire_id, spec, mats):
    """Build one complete named cable object (plugs + braided strands + combs)."""
    bm = bmesh.new()

    start = spec["start"]
    end = spec["end"]
    s_pos = t2b(*start["pos"])
    s_norm = t2b(*start["normal"]).normalized()
    s_long = t2b(*start["longAxis"]).normalized()

    e_pos = t2b(*end["pos"])
    e_norm = t2b(*end["normal"]).normalized()
    e_long = t2b(*end["longAxis"]).normalized()

    # 1. Add socket plugs seated flush at exact socket mouths
    if start.get("plug"):
        add_plug_geometry(bm, start["plug"], s_pos, s_long, s_norm, mats)
    if end.get("plug"):
        add_plug_geometry(bm, end["plug"], e_pos, e_long, e_norm, mats)

    # 2. Build smooth rounded routing centerline starting from back of start plug to back of end plug
    s_back = s_pos + s_norm * start["plugLength"]
    s_lead = s_back + s_norm * start["leadOut"]
    e_back = e_pos + e_norm * end["plugLength"]
    e_lead = e_back + e_norm * end["leadOut"]

    raw_pts = [s_back, s_lead] + [t2b(*p) for p in spec.get("via", [])] + [e_lead, e_back]
    smooth_pts = resample_polyline(fillet_polyline(raw_pts, corner_radius=spec.get("cornerRadius", 0.14)), step_size=0.055)

    # Helper: compute ribbon width vector at normalized parameter u along smooth_pts
    def ribbon_side_at(idx):
        u = idx / max(1, len(smooth_pts) - 1)
        if idx == 0:
            tan = (smooth_pts[1] - smooth_pts[0]).normalized()
        elif idx == len(smooth_pts) - 1:
            tan = (smooth_pts[-1] - smooth_pts[-2]).normalized()
        else:
            tan = (smooth_pts[idx + 1] - smooth_pts[idx - 1]).normalized()
        target = s_long.lerp(e_long, u)
        target = target - tan * target.dot(tan)
        if target.length_squared < 1e-4:
            fallback = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            return tan.cross(fallback).normalized(), tan
        return target.normalized(), tan

    # 3. Sweep braided multi-strand tubes
    strands = spec.get("strands", 1)
    radius = spec.get("strandRadius", 0.013)
    spacing = spec.get("strandSpacing", 0.032)

    if strands == 1:
        add_tube_to_bm(bm, smooth_pts, radius, radial_segs=8, mat_idx=0)
    else:
        for s_idx in range(strands):
            off = (s_idx - (strands - 1) / 2.0) * spacing
            s_pts = []
            for i, p in enumerate(smooth_pts):
                side, _ = ribbon_side_at(i)
                s_pts.append(p + side * off)
            add_tube_to_bm(bm, s_pts, radius, radial_segs=8, mat_idx=0)

    # 4. Add cable combs along visible ribbon sections
    if spec.get("comb"):
        for frac in spec.get("combPositions", []):
            idx = max(1, min(len(smooth_pts) - 2, int(frac * (len(smooth_pts) - 1))))
            side, tan = ribbon_side_at(idx)
            add_comb_geometry(bm, spec["comb"], smooth_pts[idx], side, tan)

    # 5. Add any extra Y-split PSU plugs & branch strands (e.g. ATX 10-pin, 12VHPWR 2nd 8-pin)
    for ex in spec.get("extraStarts", []):
        ex_pos = t2b(*ex["pos"])
        ex_norm = t2b(*ex["normal"]).normalized()
        ex_long = t2b(*ex["longAxis"]).normalized()
        if ex.get("plug"):
            add_plug_geometry(bm, ex["plug"], ex_pos, ex_long, ex_norm, mats)
        ex_back = ex_pos + ex_norm * ex["plugLength"]
        ex_lead = ex_back + ex_norm * ex["leadOut"]
        ex_raw = [ex_back, ex_lead] + [t2b(*p) for p in ex.get("via", [])]
        ex_smooth = resample_polyline(
            fillet_polyline(ex_raw, corner_radius=ex.get("cornerRadius", 0.08)),
            step_size=0.045,
        )
        ex_strands = ex.get("strands", 2)
        ex_radius = ex.get("strandRadius", radius)
        ex_spacing = ex.get("strandSpacing", spacing)
        if ex_strands == 1:
            add_tube_to_bm(bm, ex_smooth, ex_radius, radial_segs=8, mat_idx=0)
        else:
            for s_idx in range(ex_strands):
                off = (s_idx - (ex_strands - 1) / 2.0) * ex_spacing
                s_pts = []
                for i, p in enumerate(ex_smooth):
                    if i == 0:
                        tan = (ex_smooth[1] - ex_smooth[0]).normalized()
                    elif i == len(ex_smooth) - 1:
                        tan = (ex_smooth[-1] - ex_smooth[-2]).normalized()
                    else:
                        tan = (ex_smooth[i + 1] - ex_smooth[i - 1]).normalized()
                    side = ex_long - tan * ex_long.dot(tan)
                    if side.length_squared < 1e-4:
                        fb = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                        side = tan.cross(fb).normalized()
                    else:
                        side.normalize()
                    s_pts.append(p + side * off)
                add_tube_to_bm(bm, s_pts, ex_radius, radial_segs=8, mat_idx=0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"Cable_{wire_id}")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(f"Cable_{wire_id}", mesh)
    for m in mats:
        obj.data.materials.append(m)
    col.objects.link(obj)
    return obj


def build_assembly():
    reset_scene()

    # 1. Append all hardware components at exact Tower3D.tsx positions (explode = 0)
    hw_col = bpy.data.collections.new("PC_Hardware")
    bpy.context.scene.collection.children.link(hw_col)

    append_blend_at("case.blend", "Case_North", (0.0, 0.0, 0.0), hw_col)
    append_blend_at("motherboard.blend", "Motherboard_X870E", (-0.38, 0.36, -0.66), hw_col)
    append_blend_at("cpu.blend", "CPU_9850X3D", (-0.32, 0.98, -0.59), hw_col)
    append_blend_at("ram.blend", "RAM_DDR5", (0.41, 0.92, -0.44), hw_col)
    append_blend_at("cooler.blend", "Cooler_PS120SE", (-0.32, 0.98, 0.18), hw_col)
    append_blend_at("gpu.blend", "GPU_RTX5070Ti", (-0.12, -0.18, 0.08), hw_col)
    append_blend_at("psu.blend", "PSU_RM750x_SHIFT", (-1.18, -1.82, -0.05), hw_col)
    append_blend_at("fans.blend", "FrontFan_Top", (1.88, 0.98, 0.05), hw_col)
    append_blend_at("fans.blend", "FrontFan_Bot", (1.88, -0.48, 0.05), hw_col)
    append_blend_at("fans.blend", "RearFan_KENOO_120_Temp", (-2.06, 1.05, 0.30), hw_col, scale=(1.0, 0.857, 0.857))

    # 2. Shared cable & plug PBR materials (clearly readable satin charcoal against dark PSU/mobo)
    mat_sleeve = make_pbr_mat("Cable_Braided_Charcoal", (0.045, 0.050, 0.060), metallic=0.10, roughness=0.68)
    mat_plug = make_pbr_mat("Plug_Satin_Charcoal", (0.070, 0.076, 0.088), metallic=0.06, roughness=0.44)
    mat_boot = make_pbr_mat("Plug_Boot_Dark", (0.032, 0.036, 0.044), metallic=0.08, roughness=0.40)
    mat_latch = make_pbr_mat("Plug_Latch_Grey", (0.140, 0.150, 0.165), metallic=0.10, roughness=0.38)
    mat_amber = make_pbr_mat("Plug_12V2x6_Amber", (0.90, 0.56, 0.03), metallic=0.04, roughness=0.34)
    mat_blue = make_pbr_mat("Plug_USB3_Blue", (0.03, 0.28, 0.80), metallic=0.05, roughness=0.36)
    mat_cyan = make_pbr_mat("Plug_ARGB_Cyan", (0.04, 0.68, 0.85), metallic=0.05, roughness=0.34)
    mat_steel = make_pbr_mat("Plug_Shield_Steel", (0.68, 0.70, 0.74), metallic=0.88, roughness=0.25)
    mats = [mat_sleeve, mat_plug, mat_boot, mat_latch, mat_amber, mat_blue, mat_cyan, mat_steel]

    # 3. Clean, Zero-Crossing Cable Routing Table (Three.js world coordinates!)
    # Rear cable channel behind motherboard tray: Z = -0.88 .. -0.96
    # Fractal Velcro strap vertical trunk: X = +1.46
    # Upper Rubber Grommet: X = +1.08, Y = +0.80 | Lower Rubber Grommet: X = +1.08, Y = -0.36
    # SHIFT PSU Side Type-5 ports (Z = -0.794, normal = [0, 0, -1]) sorted Front(+X) -> Rear(-X):
    #   ATX_18pin  : [-0.62, -1.71,  -0.794] \__ wire-atx24 (Box #1: 18+10-pin -> ATX_PWR1)
    #   ATX_10pin  : [-0.77, -1.645, -0.794] /
    #   CPU_PCIe_1 : [-0.77, -1.86,  -0.794] \__ wire-gpu-12v2x6 (Box #3: 2x 8-pin -> 12V-2x6 GPU)
    #   CPU_PCIe_2 : [-0.95, -1.86,  -0.794] /
    #   CPU_PCIe_3 : [-1.39, -1.87,  -0.794] --> wire-eps2 (Box #2 #2: EPS 8-pin -> CPU_PWR2)
    #   CPU_PCIe_4 : [-1.59, -1.87,  -0.794] --> wire-eps1 (Box #2 #1: EPS 8-pin -> CPU_PWR1)
    CABLES = {
        "wire-atx24": {
            "start": {
                "pos": (-0.62, -1.71, -0.794),
                "normal": (0, 0, -1),
                "longAxis": (0, 1, 0),
                "plug": "Type5_18Pin",
                "plugLength": 0.14,
                "leadOut": 0.08,
            },
            "extraStarts": [
                {
                    "pos": (-0.77, -1.645, -0.794),
                    "normal": (0, 0, -1),
                    "longAxis": (0, 1, 0),
                    "plug": "Type5_10Pin",
                    "plugLength": 0.138,
                    "leadOut": 0.06,
                    "via": [
                        (-0.77, -1.645, -0.99),
                        (-0.62, -1.71, -0.99),
                    ],
                    "cornerRadius": 0.06,
                    "strands": 2,
                    "strandRadius": 0.014,
                    "strandSpacing": 0.032,
                }
            ],
            "end": {
                "pos": (0.75, 0.80, -0.525),
                "normal": (0, 0, 1),
                "longAxis": (0, 1, 0),
                "plug": "ATX24",
                "plugLength": 0.145,
                "leadOut": 0.10,
            },
            "via": [
                (-0.62, -1.71, -0.99),
                (1.44, -1.71, -0.99),   # Outer rear plane (Z = -0.99) cleanly clears inner cables
                (1.44, 0.80, -0.99),    # Straight UP through all 3 Fractal Velcro straps!
                (1.08, 0.80, -0.92),    # Align with Upper Rubber Grommet
                (1.08, 0.80, -0.36),    # Emerge cleanly through Upper Rubber Grommet
            ],
            "cornerRadius": 0.14,
            "comb": "Comb_24Pin",
            "combPositions": [0.89],
            "strands": 4,
            "strandRadius": 0.015,
            "strandSpacing": 0.036,
        },
        "wire-gpu-12v2x6": {
            # Both vertical 8-pin PCIe/CPU ports (#1 & #2) -> merge & rise on inner Z = -0.91 plane (ZERO clipping!)
            "start": {
                "pos": (-0.77, -1.86, -0.794),
                "normal": (0, 0, -1),
                "longAxis": (0, 1, 0),
                "plug": "Type5_8Pin",
                "plugLength": 0.135,
                "leadOut": 0.06,
            },
            "extraStarts": [
                {
                    "pos": (-0.95, -1.86, -0.794),
                    "normal": (0, 0, -1),
                    "longAxis": (0, 1, 0),
                    "plug": "Type5_8Pin",
                    "plugLength": 0.135,
                    "leadOut": 0.06,
                    "via": [
                        (-0.95, -1.96, -0.91),
                        (-0.77, -1.96, -0.91),
                    ],
                    "cornerRadius": 0.06,
                    "strands": 2,
                    "strandRadius": 0.013,
                    "strandSpacing": 0.026,
                }
            ],
            "end": {
                "pos": (-0.14, -0.065, 0.745),
                "normal": (0, 0, 1),
                "longAxis": (1, 0, 0),
                "plug": "12V2x6",
                "plugLength": 0.16,
                "leadOut": 0.18,
            },
            "via": [
                (-0.77, -1.96, -0.91),  # Drop cleanly below ATX_18pin row on inner Z = -0.91 plane
                (-0.14, -1.96, -0.91),
                (-0.14, -1.36, -0.91),  # Rise past wire-atx24 (Z = -0.99) with 8 mm physical Z clearance
                (-0.14, -1.16, 0.62),   # Forward over PSU shroud deck
                (-0.14, -0.82, 1.06),   # Clean vertical rise into GPU 12V-2x6 (35 mm straight bend clearance)
                (-0.14, -0.065, 1.06),
            ],
            "cornerRadius": 0.16,
            "comb": "Comb_8Pin",
            "combPositions": [0.82],
            "strands": 3,
            "strandRadius": 0.014,
            "strandSpacing": 0.028,
        },
        "wire-eps2": {
            # Rear-middle horizontal 8-pin (#3) -> straight UP parallel rear trunk -> top-left CPU_PWR2 (left socket on MS-7E59 VER 2.2)
            "start": {
                "pos": (-1.39, -1.87, -0.794),
                "normal": (0, 0, -1),
                "longAxis": (1, 0, 0),
                "plug": "Type5_8Pin",
                "plugLength": 0.135,
                "leadOut": 0.08,
            },
            "end": {
                "pos": (-1.06, 1.81, -0.535),
                "normal": (0, 0, 1),
                "longAxis": (1, 0, 0),
                "plug": "EPS8",
                "plugLength": 0.135,
                "leadOut": 0.08,
            },
            "via": [
                (-1.39, -1.87, -0.95),
                (-1.39, 1.98, -0.95),   # Parallel vertical rear trunk (clears wire-eps1 at X=-1.59, Z=-0.98)
                (-1.06, 1.98, -0.95),   # Top-left CPU cutout -> CPU_PWR2 (left)
                (-1.06, 1.98, -0.38),
            ],
            "cornerRadius": 0.13,
            "comb": "Comb_8Pin",
            "combPositions": [0.90],
            "strands": 2,
            "strandRadius": 0.015,
            "strandSpacing": 0.034,
        },
        "wire-eps1": {
            # Far-rear horizontal 8-pin (#4) -> straight UP far-rear vertical trunk -> top-left CPU_PWR1 (right socket on MS-7E59 VER 2.2)
            "start": {
                "pos": (-1.59, -1.87, -0.794),
                "normal": (0, 0, -1),
                "longAxis": (1, 0, 0),
                "plug": "Type5_8Pin",
                "plugLength": 0.135,
                "leadOut": 0.08,
            },
            "end": {
                "pos": (-0.85, 1.81, -0.535),
                "normal": (0, 0, 1),
                "longAxis": (1, 0, 0),
                "plug": "EPS8",
                "plugLength": 0.135,
                "leadOut": 0.08,
            },
            "via": [
                (-1.59, -1.87, -0.98),
                (-1.59, 2.04, -0.98),   # Straight vertical rear trunk (clears wire-eps2 on Z=-0.95, Y=1.98)
                (-0.85, 2.04, -0.98),   # Top-left CPU cutout -> CPU_PWR1 (right)
                (-0.85, 2.04, -0.38),
            ],
            "cornerRadius": 0.14,
            "comb": "Comb_8Pin",
            "combPositions": [0.90],
            "strands": 2,
            "strandRadius": 0.015,
            "strandSpacing": 0.034,
        },
        "wire-pata-rear-fan": {
            # Box #7 PATA (4-pin Molex): top-row 6-pin SATA/PATA port #4 -> outer Z=-1.03 far-rear channel -> top-rear cutout -> KENOO 120mm rear exhaust fan
            "start": {
                "pos": (-1.43, -1.61, -0.794),
                "normal": (0, 0, -1),
                "longAxis": (1, 0, 0),
                "plug": "Type5_6Pin",
                "plugLength": 0.130,
                "leadOut": 0.04,
            },
            "end": {
                "pos": (-2.04, 1.62, -0.24),
                "normal": (0, 1, 0),
                "longAxis": (0, 0, 1),
                "plug": "Molex4",
                "plugLength": 0.145,
                "leadOut": 0.05,
            },
            "via": [
                (-1.43, -1.61, -1.03),  # Steps cleanly past s_lead (Z=-0.964) & clears wire-eps1 (Z=-0.98) & wire-eps2 (Z=-0.95)
                (-1.82, -1.61, -1.03),
                (-1.82, 1.92, -1.03),   # Straight up far-rear channel behind motherboard tray
                (-2.04, 1.92, -0.45),   # Clean pass through top-rear cutout above rear I/O shield
            ],
            "cornerRadius": 0.10,
            "strands": 2,
            "strandRadius": 0.012,
            "strandSpacing": 0.026,
        },
        "wire-cpu-fan": {
            "start": {
                "pos": (-0.12, 1.48, -0.18),
                "normal": (0, 0, -1),
                "longAxis": (1, 0, 0),
                "plugLength": 0.0,
                "leadOut": 0.06,
            },
            "end": {
                "pos": (0.24, 1.82, -0.58),
                "normal": (0, 0, 1),
                "longAxis": (1, 0, 0),
                "plug": "PWM4",
                "plugLength": 0.115,
                "leadOut": 0.06,
            },
            "via": [
                (-0.12, 1.82, -0.36),
                (0.24, 1.82, -0.36),
            ],
            "cornerRadius": 0.09,
            "strands": 1,
            "strandRadius": 0.012,
        },
        "wire-cpu-argb": {
            # Cooler 5V ARGB daisy-chain -> JARGB_V2_3 on upper-right edge (vertical header above POST1)
            "start": {
                "pos": (0.08, 1.45, -0.15),
                "normal": (0, 0, -1),
                "longAxis": (1, 0, 0),
                "plugLength": 0.0,
                "leadOut": 0.06,
            },
            "end": {
                "pos": (0.76, 1.46, -0.58),
                "normal": (0, 0, 1),
                "longAxis": (0, 1, 0),
                "plug": "ARGB3",
                "plugLength": 0.115,
                "leadOut": 0.06,
            },
            "via": [
                (0.08, 1.46, -0.34),
                (0.76, 1.46, -0.34),
            ],
            "cornerRadius": 0.09,
            "strands": 1,
            "strandRadius": 0.012,
        },
        "wire-front-fans": {
            # Front fans daisy-chain -> SYS_FAN1 on top-right edge (mx = 0.94 -> world X = 0.56)
            "start": {
                "pos": (1.74, 0.96, -0.55),
                "normal": (-1, 0, 0),
                "longAxis": (0, 1, 0),
                "plugLength": 0.0,
                "leadOut": 0.06,
            },
            "end": {
                "pos": (0.56, 1.82, -0.58),
                "normal": (0, 0, 1),
                "longAxis": (1, 0, 0),
                "plug": "PWM4",
                "plugLength": 0.115,
                "leadOut": 0.06,
            },
            "via": [
                (1.52, 0.96, -0.88),
                (1.52, 2.00, -0.88),
                (0.56, 2.00, -0.88),
                (0.56, 2.00, -0.40),
            ],
            "cornerRadius": 0.11,
            "strands": 1,
            "strandRadius": 0.012,
        },
        "wire-usbc": {
            # Top-front I/O -> Velcro trunk -> Lower Grommet -> 90° JUSBC1
            "start": {
                "pos": (1.60, 2.10, -0.36),
                "normal": (0, -1, 0),
                "longAxis": (1, 0, 0),
                "plugLength": 0.0,
                "leadOut": 0.08,
            },
            "end": {
                "pos": (0.825, 0.12, -0.607),
                "normal": (1, 0, 0),
                "longAxis": (0, 1, 0),
                "plug": "USBC_TypeE",
                "plugLength": 0.125,
                "leadOut": 0.08,
            },
            "via": [
                (1.52, 1.90, -0.86),
                (1.52, 0.12, -0.86),
                (1.08, 0.12, -0.86),
                (1.08, 0.12, -0.607),
            ],
            "cornerRadius": 0.10,
            "strands": 1,
            "strandRadius": 0.016,
        },
        "wire-usb3": {
            # Top-front I/O -> Velcro trunk -> Lower Grommet -> 90° JUSB3
            "start": {
                "pos": (1.60, 2.10, -0.52),
                "normal": (0, -1, 0),
                "longAxis": (1, 0, 0),
                "plugLength": 0.0,
                "leadOut": 0.08,
            },
            "end": {
                "pos": (0.835, -0.60, -0.598),
                "normal": (1, 0, 0),
                "longAxis": (0, 1, 0),
                "plug": "USB3",
                "plugLength": 0.145,
                "leadOut": 0.09,
            },
            "via": [
                (1.56, 1.90, -0.90),
                (1.56, -0.60, -0.90),
                (1.08, -0.60, -0.90),
                (1.08, -0.60, -0.598),
            ],
            "cornerRadius": 0.11,
            "strands": 1,
            "strandRadius": 0.020,
        },
        "wire-jfp1": {
            # Top-front I/O -> Velcro trunk -> bottom-right cutout -> JFP1 (far bottom-right corner: mx=1.07 -> world X=0.69)
            "start": {
                "pos": (1.60, 2.10, -0.66),
                "normal": (0, -1, 0),
                "longAxis": (1, 0, 0),
                "plugLength": 0.0,
                "leadOut": 0.08,
            },
            "end": {
                "pos": (0.69, -1.10, -0.58),
                "normal": (0, 0, 1),
                "longAxis": (1, 0, 0),
                "plug": "FPanel",
                "plugLength": 0.115,
                "leadOut": 0.06,
            },
            "via": [
                (1.40, 1.90, -0.90),
                (1.40, -1.32, -0.90),
                (0.69, -1.32, -0.90),
                (0.69, -1.32, -0.40),
            ],
            "cornerRadius": 0.10,
            "strands": 1,
            "strandRadius": 0.012,
        },
        "wire-jaud1": {
            # Top-front I/O -> Velcro trunk -> horizontal lower rear trunk -> bottom-left JAUD1 (mx=-1.04 -> world X=-1.42)
            "start": {
                "pos": (1.60, 2.10, -0.76),
                "normal": (0, -1, 0),
                "longAxis": (1, 0, 0),
                "plugLength": 0.0,
                "leadOut": 0.08,
            },
            "end": {
                "pos": (-1.42, -1.10, -0.58),
                "normal": (0, 0, 1),
                "longAxis": (1, 0, 0),
                "plug": "FPanel",
                "plugLength": 0.115,
                "leadOut": 0.06,
            },
            "via": [
                (1.36, 1.90, -0.92),
                (1.36, -1.42, -0.92),
                (-1.42, -1.42, -0.92),
                (-1.42, -1.32, -0.40),
            ],
            "cornerRadius": 0.10,
            "strands": 1,
            "strandRadius": 0.012,
        },
    }

    cable_col = bpy.data.collections.new("Cable_Harness")
    bpy.context.scene.collection.children.link(cable_col)
    cable_objs = []
    for wire_id, spec in CABLES.items():
        cable_objs.append(build_cable_object(cable_col, wire_id, spec, mats))

    # 4. Save full master assembly (all hardware + clean cable harness)
    bpy.ops.wm.save_as_mainfile(filepath=ASSEMBLY_BLEND)
    print(f"Saved master assembly: {ASSEMBLY_BLEND}")

    # 5. Export ONLY the Cable_Harness collection to public/models/cables_harness.glb
    bpy.ops.object.select_all(action="DESELECT")
    for obj in cable_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = cable_objs[0]

    bpy.ops.export_scene.gltf(
        filepath=HARNESS_GLB,
        export_format="GLB",
        export_yup=True,
        use_selection=True,
        export_materials="EXPORT",
    )
    print(f"Exported cable harness: {HARNESS_GLB} ({os.path.getsize(HARNESS_GLB) / 1024:.1f} KB)")


if __name__ == "__main__":
    build_assembly()
