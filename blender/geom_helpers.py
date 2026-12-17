"""
Precision Blender bmesh geometry helpers for realistic architectural shapes,
lathed profiles, beveled cabinetry, curved pipes, ornate moldings, and organic
sculpted pizzeria props (Neapolitan pizzas, garlic braids, chilis, etc.).

Coordinate Convention:
  Three.js (Y-up):  (tx, ty, tz)
  Blender  (Z-up):  (bx, by, bz) = (tx, -tz, ty)
  Three.js rotY (ry) == Blender rotZ (ry)
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


def t2b(tx: float, ty: float, tz: float) -> Vector:
    """Convert Three.js (X, Y-up, Z) position to Blender (X, -Z, Y) position."""
    return Vector((tx, -tz, ty))


def ensure_collection(name: str, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, collection=None, parent=None):
    if collection is None:
        collection = bpy.context.scene.collection
    if obj.name not in collection.objects:
        collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_empty(name: str, loc=(0, 0, 0), rot=(0, 0, 0), collection=None, parent=None):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.25
    obj.location = loc
    obj.rotation_euler = rot
    return link_obj(obj, collection, parent)


def set_smooth(mesh, smooth: bool = True):
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()


def apply_box_uv(bm: bmesh.types.BMesh, scale: float = 1.0):
    """Tri-planar box UV projection in bmesh so textures never stretch."""
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            v = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (v.x * scale, v.y * scale)
            elif ax >= ay and ax >= az:
                loop[uv_layer].uv = (v.y * scale, v.z * scale)
            else:
                loop[uv_layer].uv = (v.x * scale, v.z * scale)


def make_mesh_obj(name: str, bm: bmesh.types.BMesh, mat=None, loc=(0, 0, 0), rot=(0, 0, 0),
                  smooth: bool = True, collection=None, parent=None, recalc_normals: bool = True):
    mesh = bpy.data.meshes.new(name)
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, smooth)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for m in mat:
                obj.data.materials.append(m)
        else:
            obj.data.materials.append(mat)
    return link_obj(obj, collection, parent)


# ---------------------------------------------------------------------------
# Basic Enhanced Primitives
# ---------------------------------------------------------------------------

def create_beveled_box(name: str, sx: float, sy: float, sz: float, bevel: float = 0.012,
                       segments: int = 2, mat=None, loc=(0, 0, 0), rot=(0, 0, 0),
                       uv_scale: float = 0.5, smooth: bool = True, collection=None, parent=None):
    """Box with real beveled edges (sizes are in Blender X, Y, Z)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        max_b = min(sx, sy, sz) * 0.42
        b_amt = min(bevel, max_b)
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=b_amt,
            offset_type="OFFSET",
            segments=segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    apply_box_uv(bm, scale=uv_scale)
    return make_mesh_obj(name, bm, mat, loc, rot, smooth, collection, parent)


def create_cylinder(name: str, r_bot: float, r_top: float, height: float, segs: int = 24,
                    bevel: float = 0.0, mat=None, loc=(0, 0, 0), rot=(0, 0, 0),
                    uv_scale: float = 1.0, smooth: bool = True, cap_ends: bool = True,
                    collection=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segs,
        radius1=r_bot,
        radius2=r_top,
        depth=height,
    )
    if bevel > 0.0 and cap_ends:
        cap_edges = [e for e in bm.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if cap_edges:
            bmesh.ops.bevel(
                bm,
                geom=cap_edges,
                offset=min(bevel, min(r_bot, r_top, height) * 0.35),
                segments=2,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
    apply_box_uv(bm, scale=uv_scale)
    return make_mesh_obj(name, bm, mat, loc, rot, smooth, collection, parent)


def create_lathe(name: str, profile_rz, segs: int = 36, angle_start: float = 0.0,
                 angle_span: float = math.tau, close_ends: bool = False,
                 mat=None, loc=(0, 0, 0), rot=(0, 0, 0), uv_u_scale: float = 1.0,
                 uv_v_scale: float = 1.0, smooth: bool = True, collection=None, parent=None):
    """
    Revolve a list of (radius, z) profile points around the Z axis.
    Generates clean cylindrical UVs (u along angle, v along profile arc length).
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    full_circle = abs(angle_span - math.tau) < 1e-4
    n_ang = segs if full_circle else segs + 1
    n_prof = len(profile_rz)

    # Compute cumulative arc length for clean V mapping
    arc = [0.0]
    for i in range(1, n_prof):
        dr = profile_rz[i][0] - profile_rz[i - 1][0]
        dz = profile_rz[i][1] - profile_rz[i - 1][1]
        arc.append(arc[-1] + math.hypot(dr, dz))
    total_arc = max(arc[-1], 1e-6)

    rings = []
    for ai in range(n_ang):
        t = ai / float(segs)
        ang = angle_start + t * angle_span
        ca, sa = math.cos(ang), math.sin(ang)
        ring = []
        for r, z in profile_rz:
            v = bm.verts.new((r * ca, r * sa, z))
            ring.append(v)
        rings.append(ring)

    for ai in range(segs):
        r0 = rings[ai]
        r1 = rings[(ai + 1) % n_ang] if full_circle else rings[ai + 1]
        u0 = (ai / float(segs)) * uv_u_scale
        u1 = ((ai + 1) / float(segs)) * uv_u_scale
        for pi in range(n_prof - 1):
            v0 = (arc[pi] / total_arc) * uv_v_scale
            v1 = (arc[pi + 1] / total_arc) * uv_v_scale
            verts = [r0[pi], r1[pi], r1[pi + 1], r0[pi + 1]]
            # Skip degenerate zero-area pole quads if both radii are 0
            if (verts[0].co - verts[1].co).length < 1e-6 and (verts[2].co - verts[3].co).length < 1e-6:
                continue
            try:
                f = bm.faces.new(verts)
                f.loops[0][uv_layer].uv = (u0, v0)
                f.loops[1][uv_layer].uv = (u1, v0)
                f.loops[2][uv_layer].uv = (u1, v1)
                f.loops[3][uv_layer].uv = (u0, v1)
            except ValueError:
                pass

    if close_ends and full_circle:
        if profile_rz[0][0] > 1e-4:
            try:
                f = bm.faces.new([r[0] for r in reversed(rings)])
                for l in f.loops:
                    l[uv_layer].uv = (l.vert.co.x * 0.5 + 0.5, l.vert.co.y * 0.5 + 0.5)
            except ValueError:
                pass
        if profile_rz[-1][0] > 1e-4:
            try:
                f = bm.faces.new([r[-1] for r in rings])
                for l in f.loops:
                    l[uv_layer].uv = (l.vert.co.x * 0.5 + 0.5, l.vert.co.y * 0.5 + 0.5)
            except ValueError:
                pass

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return make_mesh_obj(name, bm, mat, loc, rot, smooth, collection, parent)


def create_uv_plane_front(name: str, width: float, height: float, mat=None,
                          loc=(0, 0, 0), rot=(0, 0, 0), subdiv_x: int = 1, subdiv_y: int = 1,
                          curl_fn=None, collection=None, parent=None):
    """
    Create a vertical UV-mapped plane facing -Y in Blender (which exports to +Z in Three.js!).
    UV (0,0) = bottom-left, (1,0) = bottom-right, (1,1) = top-right, (0,1) = top-left.
    Optional curl_fn(u, v) returns a Y offset for subtle natural paper curl.
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    grid = []
    for iy in range(subdiv_y + 1):
        v_coord = iy / float(subdiv_y)
        z = (v_coord - 0.5) * height
        row = []
        for ix in range(subdiv_x + 1):
            u_coord = ix / float(subdiv_x)
            x = (u_coord - 0.5) * width
            y = curl_fn(u_coord, v_coord) if curl_fn else 0.0
            row.append((bm.verts.new((x, y, z)), u_coord, v_coord))
        grid.append(row)

    for iy in range(subdiv_y):
        for ix in range(subdiv_x):
            v00, u00, w00 = grid[iy][ix]
            v10, u10, w10 = grid[iy][ix + 1]
            v11, u11, w11 = grid[iy + 1][ix + 1]
            v01, u01, w01 = grid[iy + 1][ix]
            f = bm.faces.new((v00, v10, v11, v01))
            f.loops[0][uv_layer].uv = (u00, w00)
            f.loops[1][uv_layer].uv = (u10, w10)
            f.loops[2][uv_layer].uv = (u11, w11)
            f.loops[3][uv_layer].uv = (u01, w01)

    return make_mesh_obj(name, bm, mat, loc, rot, True, collection, parent, recalc_normals=False)


def create_tube(name: str, points, radius: float = 0.02, segs: int = 12,
                radius_fn=None, cap_ends: bool = True, mat=None,
                loc=(0, 0, 0), rot=(0, 0, 0), collection=None, parent=None):
    """Sweep a circular tube smoothly along a sequence of 3D Vector points."""
    pts = [Vector(p) for p in points]
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    rings = []
    prev_up = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        if i == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[i + 1] - pts[i - 1]).normalized()
        if tangent.length < 1e-6:
            tangent = Vector((0, 0, 1))

        # Parallel transport frame to prevent twisting
        if abs(tangent.dot(prev_up)) > 0.96:
            ref = Vector((1, 0, 0))
        else:
            ref = prev_up
        side = tangent.cross(ref).normalized()
        up = side.cross(tangent).normalized()
        prev_up = up

        t = i / max(1, len(pts) - 1)
        r = radius_fn(t) if radius_fn else radius
        ring = []
        for s in range(segs):
            ang = (s / float(segs)) * math.tau
            offset = (side * math.cos(ang) + up * math.sin(ang)) * r
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        v0 = i / max(1, len(rings) - 1)
        v1 = (i + 1) / max(1, len(rings) - 1)
        for s in range(segs):
            s2 = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
            u0 = s / float(segs)
            u1 = (s + 1) / float(segs)
            f.loops[0][uv_layer].uv = (u0, v0)
            f.loops[1][uv_layer].uv = (u1, v0)
            f.loops[2][uv_layer].uv = (u1, v1)
            f.loops[3][uv_layer].uv = (u0, v1)

    if cap_ends and len(rings) >= 2:
        try:
            bm.faces.new(list(reversed(rings[0])))
            bm.faces.new(rings[-1])
        except ValueError:
            pass

    return make_mesh_obj(name, bm, mat, loc, rot, True, collection, parent)


def create_torus(name: str, major_r: float, minor_r: float, major_segs: int = 32,
                 minor_segs: int = 12, arc_span: float = math.tau, arc_start: float = 0.0,
                 mat=None, loc=(0, 0, 0), rot=(0, 0, 0), collection=None, parent=None):
    """Torus or partial torus arc in the XY plane."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    full = abs(arc_span - math.tau) < 1e-4
    n_maj = major_segs if full else major_segs + 1

    rings = []
    for i in range(n_maj):
        ang = arc_start + (i / float(major_segs)) * arc_span
        ca, sa = math.cos(ang), math.sin(ang)
        center = Vector((major_r * ca, major_r * sa, 0))
        radial = Vector((ca, sa, 0))
        up = Vector((0, 0, 1))
        ring = []
        for j in range(minor_segs):
            phi = (j / float(minor_segs)) * math.tau
            pt = center + (radial * math.cos(phi) + up * math.sin(phi)) * minor_r
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    for i in range(major_segs):
        r0 = rings[i]
        r1 = rings[(i + 1) % n_maj] if full else rings[i + 1]
        for j in range(minor_segs):
            j2 = (j + 1) % minor_segs
            f = bm.faces.new((r0[j], r1[j], r1[j2], r0[j2]))
            for l in f.loops:
                l[uv_layer].uv = (i / float(major_segs), j / float(minor_segs))

    if not full:
        try:
            bm.faces.new(list(reversed(rings[0])))
            bm.faces.new(rings[-1])
        except ValueError:
            pass

    return make_mesh_obj(name, bm, mat, loc, rot, True, collection, parent)


def create_ornate_frame(name: str, inner_w: float, inner_h: float, frame_w: float = 0.14,
                        depth: float = 0.12, gold_w: float = 0.045,
                        wood_mat=None, gold_mat=None,
                        loc=(0, 0, 0), rot=(0, 0, 0), collection=None, parent=None):
    """
    Create a genuinely mitered stepped architectural picture frame with:
      - Outer profiled dark walnut molding (beveled stepped rabbet)
      - Inner beveled burnished gold fillet molding
    Frame lies in XZ plane facing -Y (Three.js +Z).
    """
    root = make_empty(name, loc=loc, rot=rot, collection=collection, parent=parent)

    def _build_mitered_ring(part_name, w_in, h_in, prof_xy, mat):
        """
        Sweep a 2D molding cross-section (offset_outward, depth_toward_-Y) around
        a rectangular perimeter with crisp 45-degree mitered corners.
        """
        bm = bmesh.new()
        hw, hh = w_in * 0.5, h_in * 0.5
        # 4 corners counter-clockwise looking from -Y
        corners = [
            (-hw, -hh, -1, -1),
            ( hw, -hh,  1, -1),
            ( hw,  hh,  1,  1),
            (-hw,  hh, -1,  1),
        ]
        rings = []
        for cx, cz, sx, sz in corners:
            ring = []
            for d_out, d_front in prof_xy:
                ring.append(bm.verts.new((cx + sx * d_out, -d_front, cz + sz * d_out)))
            rings.append(ring)

        n_p = len(prof_xy)
        for ci in range(4):
            r0 = rings[ci]
            r1 = rings[(ci + 1) % 4]
            for pi in range(n_p):
                p2 = (pi + 1) % n_p
                try:
                    bm.faces.new((r0[pi], r1[pi], r1[p2], r0[p2]))
                except ValueError:
                    pass
        apply_box_uv(bm, scale=0.8)
        return make_mesh_obj(part_name, bm, mat, collection=collection, parent=root)

    # Outer walnut stepped ogee-inspired profile (outward offset, forward projection along -Y)
    g = gold_w
    fw = frame_w
    d = depth
    wood_prof = [
        (g, 0.0),
        (g + fw, 0.0),
        (g + fw, d * 0.72),
        (g + fw * 0.85, d * 0.92),
        (g + fw * 0.58, d * 1.00),
        (g + fw * 0.38, d * 0.80),
        (g + fw * 0.18, d * 0.86),
        (g, d * 0.68),
    ]
    _build_mitered_ring(f"{name}_WalnutMolding", inner_w, inner_h, wood_prof, wood_mat)

    # Inner gold beveled fillet
    gold_prof = [
        (0.0, 0.0),
        (g + 0.005, 0.0),
        (g + 0.005, d * 0.72),
        (g * 0.45, d * 0.76),
        (0.0, d * 0.56),
    ]
    _build_mitered_ring(f"{name}_GoldFillet", inner_w, inner_h, gold_prof, gold_mat)

    # Solid wooden backplate behind the canvas
    create_beveled_box(
        f"{name}_Backplate",
        inner_w + g * 2 + fw * 1.4,
        depth * 0.28,
        inner_h + g * 2 + fw * 1.4,
        bevel=0.005,
        mat=wood_mat,
        loc=(0, -depth * 0.14, 0),
        collection=collection,
        parent=root,
    )
    return root


# ---------------------------------------------------------------------------
# Organic Sculpted Pizzeria Props
# ---------------------------------------------------------------------------

def create_neapolitan_pizza(name: str, radius: float = 0.44, style: str = "pepperoni",
                            mats: dict = None, loc=(0, 0, 0), rot=(0, 0, 0),
                            collection=None, parent=None, seed: int = 42):
    """
    Sculpt a truly appetizing 3D Neapolitan wood-fired pizza:
      - Organic blistered puffed cornicione rim (uneven handcrafted dough height!)
      - Rich San Marzano tomato sauce base
      - Melted cheese layer (or fresh fior-di-latte mozzarella medallions for Margherita)
      - Cupped charred pepperoni slices (for pepperoni style)
      - Curved fresh 3D basil leaves
    """
    rng = random.Random(seed)
    root = make_empty(name, loc=loc, rot=rot, collection=collection, parent=parent)

    # 1. Organic Puffed Dough & Cornicione Crust (revolved + organic hand-stretched bumps)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    segs = 36
    # Cross section from center bottom -> outer edge -> puffed cornicione rim -> inner sauce well
    prof = [
        (0.0, 0.0),
        (radius * 0.85, 0.0),
        (radius * 0.97, 0.008),
        (radius * 1.02, 0.024),
        (radius * 0.99, 0.044),
        (radius * 0.91, 0.052),
        (radius * 0.82, 0.036),
        (radius * 0.76, 0.020),
        (0.0, 0.018),
    ]
    rings = []
    for ai in range(segs):
        ang = (ai / float(segs)) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        # Subtle organic hand-tossed radius & blister variation
        r_var = 1.0 + 0.028 * math.sin(ang * 3.0 + seed) + 0.018 * math.cos(ang * 7.0 - seed)
        z_puff = 1.0 + 0.14 * math.sin(ang * 5.0 + seed * 1.7) + 0.08 * math.cos(ang * 9.0)
        ring = []
        for pi, (r, z) in enumerate(prof):
            rr = r * (r_var if r > radius * 0.75 else 1.0)
            zz = z * (z_puff if (pi in (4, 5)) else 1.0)
            ring.append(bm.verts.new((rr * ca, rr * sa, zz)))
        rings.append(ring)

    for ai in range(segs):
        r0 = rings[ai]
        r1 = rings[(ai + 1) % segs]
        for pi in range(len(prof) - 1):
            verts = [r0[pi], r1[pi], r1[pi + 1], r0[pi + 1]]
            if (verts[0].co - verts[1].co).length < 1e-6 and (verts[2].co - verts[3].co).length < 1e-6:
                continue
            try:
                f = bm.faces.new(verts)
                for l in f.loops:
                    l[uv_layer].uv = (l.vert.co.x / (radius * 2) + 0.5, l.vert.co.y / (radius * 2) + 0.5)
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    make_mesh_obj(f"{name}_Crust", bm, mats["pizza_crust"], collection=collection, parent=root)

    # 2. Tomato Sauce Disc
    create_cylinder(
        f"{name}_Sauce", radius * 0.80, radius * 0.79, 0.008, segs=32,
        mat=mats["pizza_sauce"], loc=(0, 0, 0.021), collection=collection, parent=root,
    )

    # 3. Cheese Layer
    if style == "pepperoni":
        # Melted golden mozzarella blanket with subtle organic undulation
        bm_c = bmesh.new()
        bmesh.ops.create_cone(bm_c, cap_ends=True, segments=32, radius1=radius * 0.77, radius2=radius * 0.75, depth=0.008)
        for v in bm_c.verts:
            if v.co.z > 0:
                ang = math.atan2(v.co.y, v.co.x)
                dist = math.hypot(v.co.x, v.co.y)
                v.co.z += 0.004 * math.sin(dist * 22.0 + ang * 3.0)
        apply_box_uv(bm_c, scale=2.0)
        make_mesh_obj(f"{name}_Cheese", bm_c, mats["pizza_cheese"], loc=(0, 0, 0.027), collection=collection, parent=root)

        # Cupped crispy pepperoni slices (slight concave cup shape!)
        pep_prof = [
            (0.0, 0.0),
            (0.046, 0.0),
            (0.056, 0.004),
            (0.058, 0.009),
            (0.048, 0.008),
            (0.036, 0.004),
            (0.0, 0.0035),
        ]
        pep_positions = []
        # Outer ring (9 slices) + inner ring (5 slices) + 1 center
        for i in range(9):
            a = (i / 9.0) * math.tau + rng.uniform(-0.12, 0.12)
            d = radius * rng.uniform(0.50, 0.62)
            pep_positions.append((math.cos(a) * d, math.sin(a) * d))
        for i in range(5):
            a = (i / 5.0) * math.tau + 0.3 + rng.uniform(-0.15, 0.15)
            d = radius * rng.uniform(0.22, 0.34)
            pep_positions.append((math.cos(a) * d, math.sin(a) * d))
        pep_positions.append((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)))

        for idx, (px, py) in enumerate(pep_positions):
            s = rng.uniform(0.88, 1.08) * (radius / 0.44)
            scaled_prof = [(r * s, z * s) for r, z in pep_prof]
            create_lathe(
                f"{name}_Pep_{idx}", scaled_prof, segs=16,
                mat=mats["pepperoni"], loc=(px, py, 0.031),
                rot=(rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), rng.uniform(0, math.tau)),
                collection=collection, parent=root,
            )
    else:
        # Artisanal Margherita: pools of melted fresh fior-di-latte mozzarella medallions
        medallions = [(0.0, 0.0, 0.11)]
        for i in range(7):
            a = (i / 7.0) * math.tau + rng.uniform(-0.15, 0.15)
            d = radius * rng.uniform(0.36, 0.56)
            medallions.append((math.cos(a) * d, math.sin(a) * d, rng.uniform(0.085, 0.115)))
        for idx, (mx, my, mr) in enumerate(medallions):
            mr_s = mr * (radius / 0.44)
            bm_m = bmesh.new()
            bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=1.0)
            for v in bm_m.verts:
                ang = math.atan2(v.co.y, v.co.x)
                wobble = 1.0 + 0.16 * math.sin(ang * 3.0 + idx) + 0.09 * math.cos(ang * 5.0 - idx)
                v.co.x *= mr_s * wobble
                v.co.y *= mr_s * wobble
                v.co.z = max(0.0, (v.co.z * 0.5 + 0.5)) * 0.014
            apply_box_uv(bm_m, scale=3.0)
            make_mesh_obj(f"{name}_Mozz_{idx}", bm_m, mats["mozzarella"], loc=(mx, my, 0.024), collection=collection, parent=root)

    # 4. Fresh Curled 3D Basil Leaves
    basil_count = 7 if style == "margherita" else 5
    for idx in range(basil_count):
        a = (idx / float(basil_count)) * math.tau + rng.uniform(-0.25, 0.25)
        d = radius * rng.uniform(0.14, 0.54)
        bx, by = math.cos(a) * d, math.sin(a) * d
        bm_b = bmesh.new()
        # Curved diamond/teardrop leaf mesh
        ls = 0.055 * (radius / 0.44)
        ws = 0.028 * (radius / 0.44)
        pts = [
            bm_b.verts.new((-ls, 0, 0.002)),
            bm_b.verts.new((-ls * 0.2, -ws, 0.011)),
            bm_b.verts.new((-ls * 0.2,  ws, 0.011)),
            bm_b.verts.new(( ls * 0.4, -ws * 0.7, 0.014)),
            bm_b.verts.new(( ls * 0.4,  ws * 0.7, 0.014)),
            bm_b.verts.new(( ls, 0, 0.006)),
            bm_b.verts.new((0.0, 0, 0.006)),
        ]
        bm_b.faces.new((pts[0], pts[1], pts[6]))
        bm_b.faces.new((pts[0], pts[6], pts[2]))
        bm_b.faces.new((pts[1], pts[3], pts[6]))
        bm_b.faces.new((pts[6], pts[4], pts[2]))
        bm_b.faces.new((pts[3], pts[5], pts[6]))
        bm_b.faces.new((pts[6], pts[5], pts[4]))
        apply_box_uv(bm_b, scale=4.0)
        make_mesh_obj(
            f"{name}_Basil_{idx}", bm_b, mats["basil"],
            loc=(bx, by, 0.036 if style == "pepperoni" else 0.035),
            rot=(rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0, math.tau)),
            collection=collection, parent=root,
        )

    return root


def create_garlic_bulb(name: str, radius: float = 0.085, mat=None, loc=(0, 0, 0),
                       rot=(0, 0, 0), collection=None, parent=None):
    """Sculpt a ribbed multi-clove garlic bulb with pointed stem neck."""
    bm = bmesh.new()
    segs = 28
    rings_n = 12
    cloves = 7
    rings = []
    for ri in range(rings_n + 1):
        t = ri / float(rings_n)  # 0 = bottom, 1 = top stem tip
        # Garlic teardrop profile
        if t < 0.72:
            u = t / 0.72
            r_base = radius * math.sin(u * math.pi * 0.88 + 0.18)
            z = (t - 0.35) * radius * 2.1
        else:
            u = (t - 0.72) / 0.28
            r_base = radius * (0.28 * (1.0 - u) + 0.06 * u)
            z = (0.37 + u * 0.55) * radius * 2.1
        clove_amp = 0.16 * math.sin(min(1.0, t / 0.75) * math.pi)
        ring = []
        for si in range(segs):
            ang = (si / float(segs)) * math.tau
            r = r_base * (1.0 + clove_amp * abs(math.cos(ang * cloves * 0.5)))
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        rings.append(ring)

    for ri in range(rings_n):
        for si in range(segs):
            s2 = (si + 1) % segs
            bm.faces.new((rings[ri][si], rings[ri][s2], rings[ri + 1][s2], rings[ri + 1][si]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    apply_box_uv(bm, scale=4.0)
    return make_mesh_obj(name, bm, mat, loc, rot, True, collection, parent)


def create_chili_pepper(name: str, length: float = 0.24, mat=None, stem_mat=None,
                        loc=(0, 0, 0), rot=(0, 0, 0), collection=None, parent=None):
    """Curved tapered glossy Italian red chili pepper."""
    pts = []
    steps = 10
    for i in range(steps):
        t = i / float(steps - 1)
        curve_x = 0.032 * math.sin(t * math.pi * 1.15)
        pts.append((curve_x, 0.0, -t * length))

    def rad_fn(t):
        if t < 0.12:
            return 0.018 + (t / 0.12) * 0.016
        return max(0.0025, 0.034 * ((1.0 - (t - 0.12) / 0.88) ** 0.78))

    return create_tube(name, pts, segs=10, radius_fn=rad_fn, cap_ends=True,
                       mat=mat, loc=loc, rot=rot, collection=collection, parent=parent)


def create_oak_log(name: str, radius: float = 0.11, length: float = 0.92,
                   bark_mat=None, end_mat=None, loc=(0, 0, 0), rot=(0, 0, 0),
                   seed: int = 0, collection=None, parent=None):
    """Organic firewood oak log with slight gnarly taper, bark texture on sides & end-grain on caps."""
    rng = random.Random(seed)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    segs = 14
    slices = 5

    rings = []
    for si in range(slices + 1):
        t = si / float(slices)
        z = (t - 0.5) * length
        bend_x = math.sin(t * math.pi) * rng.uniform(-0.012, 0.012)
        bend_y = math.sin(t * math.pi) * rng.uniform(-0.012, 0.012)
        ring = []
        for ai in range(segs):
            ang = (ai / float(segs)) * math.tau
            flute = 1.0 + 0.06 * math.sin(ang * 3.0 + seed) + 0.04 * math.cos(ang * 5.0 + t * 4.0)
            r = radius * flute * (1.0 + (t - 0.5) * 0.06)
            ring.append(bm.verts.new((bend_x + r * math.cos(ang), bend_y + r * math.sin(ang), z)))
        rings.append(ring)

    # Bark side faces (material index 0)
    for si in range(slices):
        for ai in range(segs):
            a2 = (ai + 1) % segs
            f = bm.faces.new((rings[si][ai], rings[si][a2], rings[si + 1][a2], rings[si + 1][ai]))
            f.material_index = 0
            u0, u1 = ai / float(segs), (ai + 1) / float(segs)
            v0, v1 = si / float(slices), (si + 1) / float(slices)
            f.loops[0][uv_layer].uv = (u0, v0)
            f.loops[1][uv_layer].uv = (u1, v0)
            f.loops[2][uv_layer].uv = (u1, v1)
            f.loops[3][uv_layer].uv = (u0, v1)

    # Cut end-grain faces (material index 1)
    for cap_verts, flip in ((list(reversed(rings[0])), True), (rings[-1], False)):
        f = bm.faces.new(cap_verts)
        f.material_index = 1
        for l in f.loops:
            l[uv_layer].uv = (l.vert.co.x / (radius * 2.1) + 0.5, l.vert.co.y / (radius * 2.1) + 0.5)

    mats = [bark_mat, end_mat] if end_mat is not None else [bark_mat]
    return make_mesh_obj(name, bm, mats, loc, rot, True, collection, parent)
