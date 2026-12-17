"""
The 4 Hero Interactive Stations of Mikey's Pizzeria modeled with realistic Blender geometry:
  1. Wood-Fired Neapolitan Brick Pizza Oven (with real carved legnaia, radial stone voussoirs,
     smooth igloo mosaic dome, firebrick tunnel, Biscotto hearth, oak logs, peel & pepperoni pizza,
     spun-copper flue, spoked damper wheel, wrought-iron rack, turning peel & ash bucket)
  2. Ornate Chalkboard Specials Menu (mitered walnut/gold frame, linked brass chains, chalk tray, gooseneck lamp)
  3. Commercial Walk-In Stainless Fridge (swivel casters, beveled stainless carcass, recessed louvers,
     LED controller, rubber gasket, chrome hinges & tubular handle, curled to-do list, 3D pizza magnet & Polaroid)
  4. Marble Service Counter & POS Register (raised-panel wainscot base, brass foot rail, bullnose Carrara marble,
     curved-front glass display case with Pepperoni & Margherita pizzas, dual-screen POS, thermal printer with
     draped receipt, NFC puck, threaded Mason tip jar, 4 folded pizza boxes, fluted shakers & olive oil tin)
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector

from geom_helpers import (
    t2b,
    ensure_collection,
    make_empty,
    make_mesh_obj,
    apply_box_uv,
    create_beveled_box,
    create_cylinder,
    create_lathe,
    create_uv_plane_front,
    create_tube,
    create_torus,
    create_ornate_frame,
    create_neapolitan_pizza,
    create_oak_log,
)


# ---------------------------------------------------------------------------
# STATION 1: WOOD-FIRED NEAPOLITAN BRICK PIZZA OVEN
# ---------------------------------------------------------------------------

def build_oven_station(mats: dict):
    col = ensure_collection("02_Station_BrickOven")
    # Three.js (-5.5, 0, -5.5), rotY = +pi/4 -> Blender (-5.5, +5.5, 0), rotZ = +pi/4
    # Note: local front (+Z_three) is -Y_blender!
    oven = make_empty("Station_BrickOven", loc=t2b(-5.5, 0, -5.5), rot=(0, 0, math.pi / 4), collection=col)

    # 1. Cylindrical Masonry Pedestal Base with REAL Carved Arched Firewood Niche (Legnaia)
    # Build the cylindrical pedestal from angle phi where front is -pi/2 (-Y_blender).
    # We leave an arched cutout opening at the front (x in [-0.74, +0.74], z in [0, 1.18 + arch])
    # by constructing a sculpted recessed cylindrical wall & interior arch cavity!
    segs = 48
    r_base_bot = 2.20
    r_base_top = 2.15
    h_base = 2.20

    # Rear & side 285-degree cylindrical shell (excluding front legnaia portal arc)
    portal_half_ang = 0.36  # ~20.6 deg each side -> chord ~ 1.54m
    # Angle -pi/2 is front (-Y). Start at -pi/2 + portal_half_ang, span tau - 2*portal_half_ang
    create_lathe(
        "Oven_PedestalShell",
        [(r_base_bot, 0.0), (r_base_top, h_base), (1.30, h_base), (1.30, 0.0)],
        segs=40,
        angle_start=-math.pi / 2 + portal_half_ang,
        angle_span=math.tau - 2.0 * portal_half_ang,
        mat=mats["oven_base"],
        uv_u_scale=3.0,
        uv_v_scale=1.2,
        collection=col,
        parent=oven,
    )
    # Spandrel masonry face seamlessly filling around the semicircular firewood arch up to z=2.20
    # Built as a curved solid spandrel hugging the exact arch curve (r_arch = 0.78 centered at z=1.15)
    bm_sp = bmesh.new()
    n_sp = 20
    for i in range(n_sp):
        a0 = (i / float(n_sp)) * math.pi
        a1 = ((i + 1) / float(n_sp)) * math.pi
        x0 = math.cos(a0) * 0.80
        z0 = 1.15 + math.sin(a0) * 0.72
        x1 = math.cos(a1) * 0.80
        z1 = 1.15 + math.sin(a1) * 0.72
        # Curve front face onto cylinder radius r=2.16
        y0_f = -math.sqrt(max(0.01, 2.16 * 2.16 - x0 * x0))
        y1_f = -math.sqrt(max(0.01, 2.16 * 2.16 - x1 * x1))
        y_b = -1.45
        # Front face from arch curve up to z=2.20
        vf0 = bm_sp.verts.new((x0, y0_f, z0))
        vf1 = bm_sp.verts.new((x1, y1_f, z1))
        vf2 = bm_sp.verts.new((x1, y1_f, h_base))
        vf3 = bm_sp.verts.new((x0, y0_f, h_base))
        bm_sp.faces.new((vf0, vf1, vf2, vf3))
        # Underside soffit thickness into niche
        vb0 = bm_sp.verts.new((x0, y_b, z0))
        vb1 = bm_sp.verts.new((x1, y_b, z1))
        bm_sp.faces.new((vf0, vb0, vb1, vf1))
    apply_box_uv(bm_sp, scale=0.45)
    make_mesh_obj("Oven_PedestalSpandrel", bm_sp, mats["oven_base"], collection=col, parent=oven)

    # Recessed Legnaia Interior Cavity (dark stone back wall, side walls, floor & curved barrel ceiling)
    create_beveled_box("Oven_LegnaiaBack", 1.58, 0.16, 1.92, bevel=0.01, mat=mats["niche_dark"],
                       loc=(0, -1.02, 0.96), collection=col, parent=oven)
    for sx in (-0.75, 0.75):
        create_beveled_box(f"Oven_LegnaiaSide_{sx:.1f}", 0.16, 1.12, 1.24, bevel=0.01, mat=mats["niche_dark"],
                           loc=(sx, -1.56, 0.62), collection=col, parent=oven)
    # Curved vaulted ceiling of legnaia niche
    bm_nv = bmesh.new()
    n_arc = 18
    for i in range(n_arc):
        a0 = (i / float(n_arc)) * math.pi
        a1 = ((i + 1) / float(n_arc)) * math.pi
        r_in = 0.74
        p00 = bm_nv.verts.new((math.cos(a0) * r_in, -1.02, 1.15 + math.sin(a0) * 0.68))
        p10 = bm_nv.verts.new((math.cos(a1) * r_in, -1.02, 1.15 + math.sin(a1) * 0.68))
        p11 = bm_nv.verts.new((math.cos(a1) * r_in, -2.14, 1.15 + math.sin(a1) * 0.68))
        p01 = bm_nv.verts.new((math.cos(a0) * r_in, -2.14, 1.15 + math.sin(a0) * 0.68))
        bm_nv.faces.new((p00, p01, p11, p10))
    apply_box_uv(bm_nv, scale=0.8)
    make_mesh_obj("Oven_LegnaiaVault", bm_nv, mats["niche_dark"], collection=col, parent=oven)

    def _build_wedge_voussoir_arch(prefix, n_stones, cx, cy, cz, rx_in, rz_in, rx_out, rz_out, depth,
                                   stone_mat, key_mat, mortar_mat):
        """Build a true gapless architectural arch of tapered trapezoidal wedge voussoirs + mortar bed."""
        # Continuous recessed mortar ring behind the stones so zero dark gaps ever appear
        bm_m = bmesh.new()
        steps = n_stones * 2
        for i in range(steps):
            a0 = (i / float(steps)) * math.pi
            a1 = ((i + 1) / float(steps)) * math.pi
            pts_f = [
                bm_m.verts.new((cx + math.cos(a0) * rx_in,  cy + 0.02, cz + math.sin(a0) * rz_in)),
                bm_m.verts.new((cx + math.cos(a1) * rx_in,  cy + 0.02, cz + math.sin(a1) * rz_in)),
                bm_m.verts.new((cx + math.cos(a1) * rx_out, cy + 0.02, cz + math.sin(a1) * rz_out)),
                bm_m.verts.new((cx + math.cos(a0) * rx_out, cy + 0.02, cz + math.sin(a0) * rz_out)),
            ]
            bm_m.faces.new(pts_f)
        apply_box_uv(bm_m, scale=0.8)
        make_mesh_obj(f"{prefix}_MortarRing", bm_m, mortar_mat, collection=col, parent=oven)

        # True trapezoidal wedge voussoir stones
        for i in range(n_stones):
            is_key = (i == n_stones // 2)
            a0 = (i / float(n_stones)) * math.pi + 0.012
            a1 = ((i + 1) / float(n_stones)) * math.pi - 0.012
            r_x_i = rx_in - (0.015 if is_key else 0.0)
            r_z_i = rz_in - (0.015 if is_key else 0.0)
            r_x_o = rx_out + (0.065 if is_key else 0.0)
            r_z_o = rz_out + (0.065 if is_key else 0.0)
            yf = cy - depth * 0.5 - (0.032 if is_key else 0.0)
            yb = cy + depth * 0.5

            bm_v = bmesh.new()
            f_verts = [
                bm_v.verts.new((cx + math.cos(a0) * r_x_i, yf, cz + math.sin(a0) * r_z_i)),
                bm_v.verts.new((cx + math.cos(a1) * r_x_i, yf, cz + math.sin(a1) * r_z_i)),
                bm_v.verts.new((cx + math.cos(a1) * r_x_o, yf, cz + math.sin(a1) * r_z_o)),
                bm_v.verts.new((cx + math.cos(a0) * r_x_o, yf, cz + math.sin(a0) * r_z_o)),
            ]
            b_verts = [
                bm_v.verts.new((cx + math.cos(a0) * r_x_i, yb, cz + math.sin(a0) * r_z_i)),
                bm_v.verts.new((cx + math.cos(a1) * r_x_i, yb, cz + math.sin(a1) * r_z_i)),
                bm_v.verts.new((cx + math.cos(a1) * r_x_o, yb, cz + math.sin(a1) * r_z_o)),
                bm_v.verts.new((cx + math.cos(a0) * r_x_o, yb, cz + math.sin(a0) * r_z_o)),
            ]
            bm_v.faces.new(f_verts)
            bm_v.faces.new(list(reversed(b_verts)))
            for k in range(4):
                k2 = (k + 1) % 4
                bm_v.faces.new((f_verts[k], b_verts[k], b_verts[k2], f_verts[k2]))
            bmesh.ops.bevel(bm_v, geom=list(bm_v.edges), offset=0.014, segments=2, affect="EDGES", clamp_overlap=True)
            apply_box_uv(bm_v, scale=0.85)
            make_mesh_obj(
                f"{prefix}_Voussoir_{i}", bm_v,
                key_mat if is_key else stone_mat,
                collection=col, parent=oven,
            )

    # Carved Stone Portal Jambs + Tapered Wedge Voussoirs framing Legnaia
    for side, sx in (("L", -0.82), ("R", 0.82)):
        for block_i in range(4):
            bz = 0.145 + block_i * 0.29
            create_beveled_box(f"Oven_NicheJamb_{side}_{block_i}", 0.24, 0.30, 0.275, bevel=0.016,
                               mat=mats["oven_trim_stone"], loc=(sx, -2.06, bz), uv_scale=0.8,
                               collection=col, parent=oven)
    _build_wedge_voussoir_arch(
        "Oven_NicheArch", 9, 0.0, -2.06, 1.15,
        rx_in=0.70, rz_in=0.62, rx_out=0.94, rz_out=0.84, depth=0.30,
        stone_mat=mats["oven_trim_stone"], key_mat=mats["oven_keystone"], mortar_mat=mats["oven_base"],
    )

    # 14 Organic Stacked Split Oak Firewood Logs inside the Legnaia
    log_positions = [
        # Tier 1
        (-0.50, 0.14, 1.66), (-0.25, 0.14, 1.69), (0.00, 0.14, 1.67),
        ( 0.25, 0.14, 1.68), ( 0.50, 0.14, 1.66),
        # Tier 2
        (-0.38, 0.35, 1.68), (-0.13, 0.35, 1.71), (0.13, 0.35, 1.70), (0.38, 0.35, 1.68),
        # Tier 3
        (-0.25, 0.56, 1.70), (0.00, 0.56, 1.72), (0.25, 0.56, 1.70),
        # Tier 4
        (-0.13, 0.77, 1.71), (0.13, 0.77, 1.71),
    ]
    for idx, (lx, ly_t, lz_t) in enumerate(log_positions):
        # Convert local Three.js (lx, ly_t, lz_t) -> Blender (lx, -lz_t, ly_t)
        create_oak_log(
            f"Oven_FirewoodLog_{idx}", radius=0.112 + (idx % 3 - 1) * 0.005, length=0.92,
            bark_mat=mats["oak_bark"], end_mat=mats["oak_end"],
            loc=(lx, -lz_t, ly_t),
            rot=(math.pi / 2 + (0.02 if idx % 2 == 0 else -0.02), 0.0, (idx % 5 - 2) * 0.015),
            seed=500 + idx, collection=col, parent=oven,
        )

    # 2. Lathed Bullnose Carrara Granite Hearth Slab + Riveted Iron Band + Biscotto Landing Shelf
    create_lathe(
        "Oven_HearthSlab",
        [
            (0.0, 2.20), (2.28, 2.20), (2.36, 2.24), (2.39, 2.31),
            (2.36, 2.38), (2.28, 2.42), (0.0, 2.42),
        ],
        segs=48, mat=mats["hearth_granite"], uv_u_scale=3.0, uv_v_scale=0.5,
        collection=col, parent=oven,
    )
    # Dark wrought-iron tension lip ring around hearth
    create_torus("Oven_HearthIronBand", 2.38, 0.032, major_segs=48, minor_segs=10,
                 mat=mats["wrought_iron"], loc=(0, 0, 2.31), collection=col, parent=oven)

    # Forward Biscotto Stone Landing Shelf under Oven Mouth + Two Carved Stone Support Corbels
    create_beveled_box("Oven_LandingShelf", 1.74, 0.68, 0.19, bevel=0.025, segments=3,
                       mat=mats["landing_stone"], loc=(0, -2.06, 2.315), uv_scale=0.7,
                       collection=col, parent=oven)
    for side, cx in (("L", -0.66), ("R", 0.66)):
        create_beveled_box(f"Oven_Corbel_{side}", 0.18, 0.36, 0.28, bevel=0.025,
                           mat=mats["oven_trim_stone"], loc=(cx, -2.14, 2.08),
                           rot=(0.35, 0, 0), collection=col, parent=oven)

    # 3. Seamless Neapolitan Igloo Mosaic Brick Dome with CLEAN Unobstructed Front Mouth Opening!
    # Build the dome in one unified mesh and omit ONLY the front faces inside the semicircular
    # mouth opening (y < -0.6 and inside arch x^2 + max(0, z-3.10)^2 < 0.72^2) so the arch throat
    # opens cleanly straight into the glowing fire chamber with ZERO blocking bricks!
    bm_dome = bmesh.new()
    uv_d = bm_dome.loops.layers.uv.verify()
    segs_u = 56
    prof_dome = [
        (1.96, 2.42),
        (1.98, 2.68),
        (1.96, 2.96),
    ]
    for i in range(1, 20):
        t = i / 19.0
        phi = t * (math.pi * 0.485)
        r = 1.95 * math.cos(phi)
        z = 3.04 + 1.74 * math.sin(phi)
        prof_dome.append((max(0.24, r), z))
    prof_dome.append((0.0, 4.78))

    # Precompute profile arc length for crisp tile UVs
    arc_d = [0.0]
    for i in range(1, len(prof_dome)):
        arc_d.append(arc_d[-1] + math.hypot(prof_dome[i][0] - prof_dome[i - 1][0], prof_dome[i][1] - prof_dome[i - 1][1]))
    tot_arc_d = max(arc_d[-1], 1e-6)

    d_rings = []
    for ai in range(segs_u):
        ang = (ai / float(segs_u)) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        ring = [bm_dome.verts.new((r * ca, r * sa, z)) for r, z in prof_dome]
        d_rings.append(ring)

    for ai in range(segs_u):
        r0 = d_rings[ai]
        r1 = d_rings[(ai + 1) % segs_u]
        u0 = (ai / float(segs_u)) * 3.2
        u1 = ((ai + 1) / float(segs_u)) * 3.2
        for pi in range(len(prof_dome) - 1):
            verts = [r0[pi], r1[pi], r1[pi + 1], r0[pi + 1]]
            if (verts[0].co - verts[1].co).length < 1e-6 and (verts[2].co - verts[3].co).length < 1e-6:
                continue
            # Face centroid check: skip faces inside front mouth tunnel opening!
            c = (verts[0].co + verts[1].co + verts[2].co + verts[3].co) * 0.25
            if c.y < -0.5:
                dz_arch = max(0.0, c.z - 3.10)
                if (c.z <= 3.10 and abs(c.x) < 0.72) or (c.z > 3.10 and (c.x * c.x + dz_arch * dz_arch) < 0.72 * 0.72):
                    continue
            v0 = (arc_d[pi] / tot_arc_d) * 1.45
            v1 = (arc_d[pi + 1] / tot_arc_d) * 1.45
            try:
                f = bm_dome.faces.new(verts)
                f.loops[0][uv_d].uv = (u0, v0)
                f.loops[1][uv_d].uv = (u1, v0)
                f.loops[2][uv_d].uv = (u1, v1)
                f.loops[3][uv_d].uv = (u0, v1)
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm_dome, verts=bm_dome.verts, dist=1e-5)
    make_mesh_obj("Oven_MosaicCupola", bm_dome, mats["oven_mosaic"], collection=col, parent=oven)

    # 4. Cavernous Glowing Refractory Interior (Biscotto Floor + Radiant Vault Lining)
    create_cylinder("Oven_BiscottoFloor", 1.88, 1.88, 0.06, segs=36,
                    mat=mats["biscotto"], loc=(0, 0, 2.44), uv_scale=0.27,
                    collection=col, parent=oven)

    # Inner curved dome vault with matching mouth cutout & inward-facing glowing refractory brick!
    bm_in = bmesh.new()
    uv_in = bm_in.loops.layers.uv.verify()
    in_rings = []
    in_prof = []
    for i in range(18):
        t = i / 17.0
        phi = t * (math.pi * 0.49)
        in_prof.append((max(0.02, 1.82 * math.cos(phi)), 2.46 + 1.72 * math.sin(phi)))
    for ai in range(40):
        ang = (ai / 40.0) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        in_rings.append([bm_in.verts.new((r * ca, r * sa, z)) for r, z in in_prof])
    for ai in range(40):
        r0 = in_rings[ai]
        r1 = in_rings[(ai + 1) % 40]
        for pi in range(len(in_prof) - 1):
            verts = [r0[pi], r0[pi + 1], r1[pi + 1], r1[pi]]  # reversed -> inward normals!
            c = (verts[0].co + verts[1].co + verts[2].co + verts[3].co) * 0.25
            if c.y < -0.5:
                dz_arch = max(0.0, c.z - 3.10)
                if (c.z <= 3.10 and abs(c.x) < 0.72) or (c.z > 3.10 and (c.x * c.x + dz_arch * dz_arch) < 0.72 * 0.72):
                    continue
            try:
                f = bm_in.faces.new(verts)
                for l in f.loops:
                    l[uv_in].uv = (ai / 20.0, pi / 10.0)
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm_in, verts=bm_in.verts, dist=1e-5)
    make_mesh_obj("Oven_InnerVault", bm_in, mats["oven_inner_glow"], collection=col, parent=oven)

    # 5. Sculpted Refractory Firebrick Arch Portal Tunnel (Gapless Tapered Wedge Voussoirs + Keystone!)
    # Deep masonry tunnel jamb walls (left & right, extending from z=2.42 up to arch springline z=3.14)
    for side, sx in (("L", -0.80), ("R", 0.80)):
        create_beveled_box(f"Oven_MouthJamb_{side}", 0.34, 0.78, 0.74, bevel=0.020,
                           mat=mats["firebrick"], loc=(sx, -1.66, 2.79), uv_scale=0.8,
                           collection=col, parent=oven)
    # Deep arched barrel vault throat connecting front arch into oven dome
    bm_tv = bmesh.new()
    n_tv = 24
    r_inner_t = 0.65
    r_outer_t = 0.94
    for i in range(n_tv):
        a0 = (i / float(n_tv)) * math.pi
        a1 = ((i + 1) / float(n_tv)) * math.pi
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        # Inner ceiling surface
        vi0 = bm_tv.verts.new((c0 * r_inner_t, -1.24, 3.10 + s0 * r_inner_t))
        vi1 = bm_tv.verts.new((c1 * r_inner_t, -1.24, 3.10 + s1 * r_inner_t))
        vi2 = bm_tv.verts.new((c1 * r_inner_t, -2.04, 3.10 + s1 * r_inner_t))
        vi3 = bm_tv.verts.new((c0 * r_inner_t, -2.04, 3.10 + s0 * r_inner_t))
        bm_tv.faces.new((vi0, vi3, vi2, vi1))
        # Outer hood surface (arched hood instead of blocky square pediment!)
        vo0 = bm_tv.verts.new((c0 * r_outer_t, -1.24, 3.10 + s0 * r_outer_t))
        vo1 = bm_tv.verts.new((c1 * r_outer_t, -1.24, 3.10 + s1 * r_outer_t))
        vo2 = bm_tv.verts.new((c1 * r_outer_t, -2.04, 3.10 + s1 * r_outer_t))
        vo3 = bm_tv.verts.new((c0 * r_outer_t, -2.04, 3.10 + s0 * r_outer_t))
        bm_tv.faces.new((vo0, vo1, vo2, vo3))
    apply_box_uv(bm_tv, scale=0.8)
    make_mesh_obj("Oven_ArchTunnelVault", bm_tv, mats["firebrick"], collection=col, parent=oven)

    # 11 Individual Tapered Wedge Firebrick Voussoir Stones + Proud Keystone framing the Oven Mouth!
    _build_wedge_voussoir_arch(
        "Oven_MouthArch", 11, 0.0, -1.96, 3.10,
        rx_in=0.64, rz_in=0.64, rx_out=0.96, rz_out=0.96, depth=0.30,
        stone_mat=mats["firebrick"], key_mat=mats["oven_keystone"], mortar_mat=mats["oven_base"],
    )

    # 6. Live Burning Oak Logs & Sculpted Glowing Charcoal Ember Bed inside Hearth
    # Named empty `Oven_FireOrigin` so Three.js attaches the animated GLSL flame planes & point light!
    make_empty("Oven_FireOrigin", loc=(0.0, -0.05, 2.90), collection=col, parent=oven)

    # Sculpted bumpy charcoal ember mound (`Oven_EmberBed` — emissive animated in Three.js!)
    bm_em = bmesh.new()
    bmesh.ops.create_icosphere(bm_em, subdivisions=3, radius=0.48)
    rng_em = random.Random(99)
    for v in bm_em.verts:
        v.co.z = max(0.0, v.co.z * 0.24) + rng_em.uniform(0.0, 0.035)
        v.co.x *= 1.15 + rng_em.uniform(-0.06, 0.06)
        v.co.y *= 0.95 + rng_em.uniform(-0.06, 0.06)
    apply_box_uv(bm_em, scale=2.0)
    make_mesh_obj("Oven_EmberBed", bm_em, mats["ember_bed"], loc=(0.0, -0.05, 2.47),
                  collection=col, parent=oven)

    # 3 Charred burning logs stacked criss-cross over the embers
    for idx, (lx, ly, lz, rx, ry, rz) in enumerate((
        (-0.22, -0.05, 2.55, 0.2, 1.35, 0.4),
        ( 0.22, -0.05, 2.55, -0.2, 1.45, -0.45),
        ( 0.00, -0.02, 2.66, 1.50, 0.15, 0.15),
    )):
        create_oak_log(
            f"Oven_BurningLog_{idx}", radius=0.085, length=0.72,
            bark_mat=mats["charred_log"], end_mat=mats["ember_bed"],
            loc=(lx, ly, lz), rot=(rx, ry, rz), seed=600 + idx,
            collection=col, parent=oven,
        )

    # 7. Handcrafted Aluminum Pizza Peel + Turned Ash Handle + Fresh Neapolitan Pepperoni Pizza!
    peel = make_empty("Oven_PizzaPeel", loc=(0, 0, 0), collection=col, parent=oven)
    # Sculpted tapered-shoulder brushed aluminum paddle resting cleanly on the Biscotto landing
    bm_pad = bmesh.new()
    hw = 0.45
    hd = 0.46
    # Rounded front nose + tapered rear shoulder
    outline = [
        (-hw * 0.35, -hd),
        ( hw * 0.35, -hd),
        ( hw,        -hd * 0.45),
        ( hw,         hd * 0.72),
        ( hw * 0.85,  hd),
        (-hw * 0.85,  hd),
        (-hw,         hd * 0.72),
        (-hw,        -hd * 0.45),
    ]
    bot_v = [bm_pad.verts.new((px, py, 0.0)) for px, py in outline]
    top_v = [bm_pad.verts.new((px, py, 0.016)) for px, py in outline]
    bm_pad.faces.new(list(reversed(bot_v)))
    bm_pad.faces.new(top_v)
    for k in range(len(outline)):
        k2 = (k + 1) % len(outline)
        bm_pad.faces.new((bot_v[k], bot_v[k2], top_v[k2], top_v[k]))
    bmesh.ops.bevel(bm_pad, geom=list(bm_pad.edges), offset=0.005, segments=2, affect="EDGES", clamp_overlap=True)
    apply_box_uv(bm_pad, scale=1.2)
    make_mesh_obj("Oven_PeelBlade", bm_pad, mats["aluminum_peel"], loc=(0, -1.55, 2.45),
                  collection=col, parent=peel)

    # Riveted handle socket + turned ergonomic ash-wood handle extending toward -Y
    create_lathe(
        "Oven_PeelHandle",
        [
            (0.0, 0.0), (0.026, 0.0), (0.036, 0.04), (0.030, 0.25),
            (0.034, 0.75), (0.032, 1.18), (0.038, 1.26), (0.022, 1.32), (0.0, 1.33),
        ],
        segs=18, mat=mats["ash_wood"], loc=(0, -1.92, 2.462), rot=(math.pi / 2, 0, 0),
        collection=col, parent=peel,
    )
    # Fresh Neapolitan Pepperoni Pizza resting right on the peel blade!
    create_neapolitan_pizza(
        "Oven_PeelPizza", radius=0.41, style="pepperoni", mats=mats,
        loc=(0, -1.55, 2.468), collection=col, parent=peel, seed=101,
    )

    # 8. Burnished Spun-Copper Flue Collar & Matte-Black Steel Exhaust Chimney
    create_lathe(
        "Oven_CopperFlueHood",
        [
            (0.58, 4.54), (0.56, 4.62), (0.48, 4.76), (0.37, 4.94),
            (0.32, 5.06), (0.35, 5.09), (0.32, 5.12), (0.24, 5.12),
        ],
        segs=36, mat=mats["copper"], uv_u_scale=2.0, uv_v_scale=1.0,
        collection=col, parent=oven,
    )
    # Matte black heavy steel chimney pipe rising cleanly into ceiling
    create_cylinder("Oven_ChimneyPipe", 0.24, 0.24, 4.92, segs=32, mat=mats["black_steel"],
                    loc=(0, 0, 7.56), collection=col, parent=oven)
    # Ceiling penetration stepped collar
    create_lathe(
        "Oven_ChimneyCeilingTrim",
        [(0.24, 9.86), (0.36, 9.88), (0.38, 9.98), (0.24, 9.98)],
        segs=28, mat=mats["black_steel"], collection=col, parent=oven,
    )
    # Riveted structural reinforcing band
    create_cylinder("Oven_ChimneyBand", 0.262, 0.262, 0.10, segs=28, bevel=0.01,
                    mat=mats["black_steel"], loc=(0, 0, 6.30), collection=col, parent=oven)
    # Spoked Cast-Iron Red Rotary Damper Wheel!
    damper = make_empty("Oven_DamperWheel", loc=(0.30, 0, 6.30), rot=(0, 0, math.pi / 4), collection=col, parent=oven)
    create_cylinder("Oven_DamperSpindle", 0.020, 0.020, 0.24, segs=12, mat=mats["black_steel"],
                    loc=(-0.09, 0, 0), rot=(0, math.pi / 2, 0), collection=col, parent=damper)
    create_torus("Oven_DamperRim", 0.18, 0.022, major_segs=24, minor_segs=10,
                 mat=mats["red_enamel"], rot=(0, math.pi / 2, 0), collection=col, parent=damper)
    for si in range(4):
        create_cylinder(f"Oven_DamperSpoke_{si}", 0.012, 0.012, 0.34, segs=8, mat=mats["red_enamel"],
                        rot=(si * math.pi / 4, 0, 0), collection=col, parent=damper)

    # 9. Forged Wrought-Iron Tool Stand, Hanging Turning Peel & Ribbed Galvanized Ash Bucket
    # Placed clearly to the right of the oven (radius > 3.0m from oven center, zero hearth overlap!)
    rack = make_empty("Oven_ToolRack", loc=(2.95, -0.75, 0.0), collection=col, parent=oven)
    create_lathe(
        "Oven_RackBase",
        [(0.0, 0.0), (0.40, 0.0), (0.39, 0.035), (0.26, 0.075), (0.09, 0.11), (0.045, 0.16)],
        segs=24, mat=mats["wrought_iron"], collection=col, parent=rack,
    )
    create_cylinder("Oven_RackPole", 0.036, 0.030, 3.50, segs=16, mat=mats["wrought_iron"],
                    loc=(0, 0, 1.80), collection=col, parent=rack)
    # Top wrought-iron hook ring + finial
    create_torus("Oven_RackHookRing", 0.16, 0.016, major_segs=20, minor_segs=8,
                 mat=mats["wrought_iron"], loc=(0, 0, 3.38), collection=col, parent=rack)
    # Hanging Brass Turning Peel
    create_cylinder("Oven_TurningPeelShaft", 0.022, 0.022, 2.95, segs=12, mat=mats["ash_wood"],
                    loc=(-0.08, 0.12, 1.65), collection=col, parent=rack)
    create_cylinder("Oven_TurningPeelHead", 0.19, 0.19, 0.014, segs=24, bevel=0.004,
                    mat=mats["brass"], loc=(-0.08, 0.12, 3.16), rot=(math.pi / 2, 0, 0),
                    collection=col, parent=rack)

    # Ribbed Galvanized Metal Ash Bucket with Curved Wire Bail Handle (cleanly right of oven!)
    bucket = make_empty("Oven_AshBucket", loc=(2.65, -1.65, 0.0), collection=col, parent=oven)
    create_lathe(
        "Oven_AshBucketBody",
        [
            (0.0, 0.0), (0.21, 0.0), (0.22, 0.02), (0.24, 0.16), (0.248, 0.18),
            (0.242, 0.20), (0.262, 0.34), (0.270, 0.36), (0.265, 0.38),
            (0.285, 0.48), (0.296, 0.50), (0.275, 0.50), (0.262, 0.46), (0.20, 0.04), (0.0, 0.04),
        ],
        segs=28, mat=mats["galvanized"], collection=col, parent=bucket,
    )
    # Wire bail handle draped over rim
    bail_pts = []
    for i in range(15):
        a = (i / 14.0) * math.pi
        bail_pts.append((math.cos(a) * 0.295, -0.08 * math.sin(a), 0.47 + math.sin(a) * 0.22))
    create_tube("Oven_AshBucketHandle", bail_pts, radius=0.009, segs=8,
                mat=mats["wrought_iron"], collection=col, parent=bucket)


# ---------------------------------------------------------------------------
# STATION 2: ORNATE CHALKBOARD SPECIALS MENU
# ---------------------------------------------------------------------------

def build_chalkboard_station(mats: dict):
    col = ensure_collection("03_Station_Chalkboard")
    # Three.js (1.5, 5.2, -7.88) -> Blender (1.5, +7.88, 5.2)
    cb = make_empty("Station_Chalkboard", loc=t2b(1.5, 5.2, -7.94), collection=col)

    # 1. Ornate Mitered Dark Walnut Frame + Gold Inner Bevel Fillet
    create_ornate_frame(
        "Chalkboard_Frame", inner_w=5.00, inner_h=3.80, frame_w=0.22, depth=0.18, gold_w=0.085,
        wood_mat=mats["walnut"], gold_mat=mats["gold_fillet"],
        loc=(0, 0, 0), collection=col, parent=cb,
    )

    # 2. Chalkboard Surface (`Chalkboard_Surface` — bound to live 2048x1536 ChalkboardManager!)
    create_uv_plane_front(
        "Chalkboard_Surface", 5.00, 3.80, mats["dyn_chalkboard"],
        loc=(0, -0.095, 0), collection=col, parent=cb,
    )

    # 3. Real Interlocking Brass Hanging Chains from Top of Frame to Ceiling Rafters!
    for cx in (-2.2, 2.2):
        # Brass eyelet on frame top
        create_torus(f"Chalk_Eyelet_{cx:.1f}", 0.045, 0.012, major_segs=16, minor_segs=8,
                     mat=mats["brass"], loc=(cx, -0.08, 2.22), rot=(math.pi / 2, 0, 0),
                     collection=col, parent=cb)
        # Interlocking oval chain links rising to rafters (z local 2.26 to 4.52)
        n_links = 24
        for li in range(n_links):
            lz = 2.28 + li * 0.095
            rot_z = (math.pi / 2) if (li % 2 == 1) else 0.0
            link = create_torus(
                f"Chalk_Chain_{cx:.1f}_{li}", 0.042, 0.011, major_segs=14, minor_segs=6,
                mat=mats["brass"], loc=(cx, -0.08, lz), rot=(math.pi / 2, 0, rot_z),
                collection=col, parent=cb,
            )
            link.scale = (0.72, 1.0, 1.38)

    # 4. Profiled Molded Chalk Tray Ledge + Wooden/Felt Eraser + Chalk Sticks
    create_beveled_box("Chalk_Tray", 5.26, 0.32, 0.11, bevel=0.018, mat=mats["walnut"],
                       loc=(0, -0.22, -2.14), collection=col, parent=cb)
    create_beveled_box("Chalk_TrayLip", 5.26, 0.045, 0.065, bevel=0.01, mat=mats["walnut_dark"],
                       loc=(0, -0.36, -2.09), collection=col, parent=cb)
    # Two-tone Wooden + Felt Chalkboard Eraser
    create_beveled_box("Chalk_EraserWood", 0.40, 0.14, 0.055, bevel=0.012, mat=mats["ash_wood"],
                       loc=(1.78, -0.24, -2.02), rot=(0, 0, 0.08), collection=col, parent=cb)
    create_beveled_box("Chalk_EraserFelt", 0.39, 0.135, 0.032, bevel=0.005, mat=mats["felt"],
                       loc=(1.78, -0.24, -2.06), rot=(0, 0, 0.08), collection=col, parent=cb)
    # Tapered white chalk sticks
    for i, (kx, ka) in enumerate(((-1.05, 0.08), (-0.62, -0.14), (-0.22, 0.04))):
        create_cylinder(f"Chalk_Stick_{i}", 0.019, 0.016, 0.15, segs=12, mat=mats["chalk"],
                        loc=(kx, -0.23, -2.06), rot=(0, math.pi / 2, ka), collection=col, parent=cb)

    # 5. Curved Gooseneck Gallery Spot Lamp above Chalkboard with Spun Metal Shade & Edison Bulb
    lamp = make_empty("Chalkboard_SpotLamp", loc=(0, 0, 2.38), collection=col, parent=cb)
    create_lathe(
        "Chalk_LampRosette",
        [(0, 0), (0.09, 0), (0.09, 0.02), (0.055, 0.05), (0.025, 0.06)],
        segs=20, mat=mats["black_steel"], rot=(math.pi / 2, 0, 0), collection=col, parent=lamp,
    )
    create_tube(
        "Chalk_LampGooseneck",
        [(0, -0.04, 0.0), (0, -0.28, 0.24), (0, -0.58, 0.28), (0, -0.78, 0.12)],
        radius=0.024, segs=14, mat=mats["black_steel"], collection=col, parent=lamp,
    )
    create_lathe(
        "Chalk_LampShade",
        [(0.04, 0.16), (0.08, 0.14), (0.20, 0.05), (0.34, -0.12), (0.37, -0.15), (0.34, -0.16), (0.19, 0.03), (0.05, 0.13)],
        segs=28, mat=mats["black_steel"], loc=(0, -0.78, 0.04), rot=(-0.55, 0, 0),
        collection=col, parent=lamp,
    )
    create_lathe(
        "Chalk_LampBulb",
        [(0, -0.10), (0.045, -0.08), (0.052, -0.02), (0.028, 0.06)],
        segs=16, mat=mats["edison_bulb"], loc=(0, -0.75, 0.02), rot=(-0.55, 0, 0),
        collection=col, parent=lamp,
    )


# ---------------------------------------------------------------------------
# STATION 3: COMMERCIAL WALK-IN / REACH-IN STAINLESS FRIDGE
# ---------------------------------------------------------------------------

def build_fridge_station(mats: dict):
    col = ensure_collection("04_Station_WalkInFridge")
    # Three.js (5.8, 0, -5.2), rotY = -pi/4 -> Blender (5.8, +5.2, 0), rotZ = -pi/4
    fridge = make_empty("Station_WalkInFridge", loc=t2b(5.8, 0, -5.2), rot=(0, 0, -math.pi / 4), collection=col)

    # 1. Heavy Commercial Swivel Caster Wheels & Tapered Stainless Legs
    for idx, (lx, ly) in enumerate(((-0.95, 0.75), (0.95, 0.75), (-0.95, -0.75), (0.95, -0.75))):
        # Mounting plate + tapered leg post
        create_cylinder(f"Fridge_LegPlate_{idx}", 0.08, 0.08, 0.025, segs=16, mat=mats["chrome"],
                        loc=(lx, ly, 0.34), collection=col, parent=fridge)
        create_cylinder(f"Fridge_LegPost_{idx}", 0.048, 0.062, 0.18, segs=16, mat=mats["chrome"],
                        loc=(lx, ly, 0.25), collection=col, parent=fridge)
        # Caster fork bracket
        create_beveled_box(f"Fridge_CasterFork_{idx}", 0.09, 0.11, 0.12, bevel=0.008, mat=mats["chrome"],
                           loc=(lx, ly, 0.12), collection=col, parent=fridge)
        # Rubber-tread wheel with steel hub
        create_cylinder(f"Fridge_CasterWheel_{idx}", 0.082, 0.082, 0.056, segs=20, bevel=0.01,
                        mat=mats["rubber"], loc=(lx, ly, 0.082), rot=(0, math.pi / 2, 0),
                        collection=col, parent=fridge)
        create_cylinder(f"Fridge_CasterHub_{idx}", 0.036, 0.036, 0.064, segs=14, mat=mats["chrome"],
                        loc=(lx, ly, 0.082), rot=(0, math.pi / 2, 0), collection=col, parent=fridge)

    # 2. Main Insulated Brushed Stainless Steel Carcass (Smoothly Beveled Commercial Cabinet)
    create_beveled_box("Fridge_CabinetBody", 2.30, 1.95, 5.20, bevel=0.045, segments=3,
                       mat=mats["stainless"], loc=(0, 0, 2.95), uv_scale=0.35,
                       collection=col, parent=fridge)
    # Vertical chrome corner bumper guards on front edges
    for side, rx in (("L", -1.145), ("R", 1.145)):
        create_beveled_box(f"Fridge_CornerRail_{side}", 0.042, 0.042, 5.14, bevel=0.01,
                           mat=mats["chrome"], loc=(rx, -0.97, 2.95), collection=col, parent=fridge)

    # 3. Top Condenser / Compressor Louvered Shroud
    create_beveled_box("Fridge_TopShroud", 2.33, 1.98, 0.84, bevel=0.028, segments=2,
                       mat=mats["dark_stainless"], loc=(0, 0, 5.16), uv_scale=0.5,
                       collection=col, parent=fridge)
    # Recessed dark louver backing cavity + 8 angled stamped ventilation slats
    create_beveled_box("Fridge_LouverRecess", 1.24, 0.04, 0.62, bevel=0.005, mat=mats["rubber"],
                       loc=(-0.40, -0.985, 5.14), collection=col, parent=fridge)
    for i in range(8):
        create_beveled_box(f"Fridge_LouverSlat_{i}", 1.18, 0.045, 0.026, bevel=0.005,
                           mat=mats["dark_stainless"], loc=(-0.40, -1.00, 4.89 + i * 0.072),
                           rot=(-0.38, 0, 0), collection=col, parent=fridge)

    # 4. Digital Temperature Controller Bezel + Dynamic LED Screen (`Fridge_LedScreen`)
    create_beveled_box("Fridge_LedBezel", 0.72, 0.055, 0.34, bevel=0.012, mat=mats["pos_plastic"],
                       loc=(0.65, -1.00, 5.15), collection=col, parent=fridge)
    create_uv_plane_front(
        "Fridge_LedScreen", 0.62, 0.26, mats["dyn_fridge_led"],
        loc=(0.65, -1.032, 5.15), collection=col, parent=fridge,
    )

    # 5. Heavy Reach-In Insulated Door + Ribbed Magnetic Rubber Gasket + Commercial Hinges + Tubular Handle
    create_beveled_box("Fridge_DoorGasket", 2.18, 0.06, 4.28, bevel=0.012, mat=mats["rubber"],
                       loc=(0, -0.99, 2.50), collection=col, parent=fridge)
    create_beveled_box("Fridge_DoorPanel", 2.14, 0.13, 4.22, bevel=0.032, segments=3,
                       mat=mats["stainless"], loc=(0, -1.065, 2.50), uv_scale=0.38,
                       collection=col, parent=fridge)

    # Commercial Chrome Strap Hinges with Fastener Bolts on Right Side (+X)
    for idx, hz in enumerate((0.72, 2.50, 4.28)):
        create_beveled_box(f"Fridge_HingeBody_{idx}", 0.14, 0.18, 0.28, bevel=0.015, mat=mats["chrome"],
                           loc=(1.08, -1.06, hz), collection=col, parent=fridge)
        create_cylinder(f"Fridge_HingePin_{idx}", 0.024, 0.024, 0.32, segs=14, mat=mats["chrome"],
                        loc=(1.13, -1.11, hz), collection=col, parent=fridge)

    # Swept Curved-Elbow Commercial Tubular Chrome Door Handle on Left Side (-X)
    handle_pts = [
        (-0.92, -1.13, 0.96),
        (-0.92, -1.24, 0.98),
        (-0.92, -1.27, 1.06),
        (-0.92, -1.27, 3.94),
        (-0.92, -1.24, 4.02),
        (-0.92, -1.13, 4.04),
    ]
    create_tube("Fridge_DoorHandle", handle_pts, radius=0.032, segs=16, mat=mats["chrome"],
                collection=col, parent=fridge)
    for idx, sz in enumerate((0.96, 4.04)):
        create_cylinder(f"Fridge_HandleFlange_{idx}", 0.055, 0.055, 0.024, segs=16, mat=mats["chrome"],
                        loc=(-0.92, -1.135, sz), rot=(math.pi / 2, 0, 0), collection=col, parent=fridge)

    # 6. Subtly Curled Ruled Paper To-Do List (`Fridge_TodoPaper` — bound to live Homelab Ops sheet!)
    def paper_curl(u, v):
        # Gentle organic bottom-right corner lift & subtle wave (negative Y lifts off door toward viewer)
        lift = -0.018 * ((1.0 - v) ** 2.2) * (u ** 1.6)
        wave = -0.004 * math.sin(v * math.pi * 2.0) * math.sin(u * math.pi)
        return lift + wave

    create_uv_plane_front(
        "Fridge_TodoPaper", 1.36, 1.94, mats["dyn_todo_paper"],
        loc=(0.08, -1.138, 2.65), rot=(0, -0.012, 0),
        subdiv_x=8, subdiv_y=12, curl_fn=paper_curl,
        collection=col, parent=fridge,
    )

    # 7. Detailed 3D Fridge Magnets & Pinned Polaroid
    # Magnet 1: Miniature Sculpted 3D Pizza Slice Magnet (Top-Left corner)
    pmag = make_empty("Fridge_PizzaMagnet", loc=(-0.54, -1.148, 3.58), rot=(0, 0.25, 0), collection=col, parent=fridge)
    bm_pm = bmesh.new()
    # Triangular cheese wedge
    v_bl = bm_pm.verts.new((-0.085, 0, -0.10))
    v_br = bm_pm.verts.new(( 0.085, 0, -0.10))
    v_tp = bm_pm.verts.new(( 0.000, 0,  0.12))
    v_bl2 = bm_pm.verts.new((-0.085, -0.026, -0.10))
    v_br2 = bm_pm.verts.new(( 0.085, -0.026, -0.10))
    v_tp2 = bm_pm.verts.new(( 0.000, -0.026,  0.12))
    bm_pm.faces.new((v_bl, v_br, v_tp))
    bm_pm.faces.new((v_bl2, v_tp2, v_br2))
    bm_pm.faces.new((v_bl, v_bl2, v_br2, v_br))
    bm_pm.faces.new((v_br, v_br2, v_tp2, v_tp))
    bm_pm.faces.new((v_tp, v_tp2, v_bl2, v_bl))
    bmesh.ops.bevel(bm_pm, geom=list(bm_pm.edges), offset=0.006, segments=2, affect="EDGES", clamp_overlap=True)
    apply_box_uv(bm_pm, scale=4.0)
    make_mesh_obj("Fridge_PizzaMagWedge", bm_pm, mats["pizza_cheese"], collection=col, parent=pmag)
    # Puffed crust roll along bottom edge
    create_cylinder("Fridge_PizzaMagCrust", 0.024, 0.024, 0.19, segs=12, bevel=0.008,
                    mat=mats["pizza_crust"], loc=(0, -0.020, -0.105), rot=(0, math.pi / 2, 0),
                    collection=col, parent=pmag)
    # Miniature pepperoni dots
    for idx, (px, pz) in enumerate(((-0.025, -0.03), (0.028, 0.015), (-0.005, 0.055))):
        create_cylinder(f"Fridge_PizzaMagPep_{idx}", 0.022, 0.022, 0.012, segs=12, mat=mats["pepperoni"],
                        loc=(px, -0.030, pz), rot=(math.pi / 2, 0, 0), collection=col, parent=pmag)

    # Glossy Domed Button Magnets (Red, Yellow, Cyan)
    def add_domed_magnet(mname, r, mat, loc):
        create_lathe(
            mname,
            [(0, 0), (r, 0), (r, 0.012), (r * 0.85, 0.026), (r * 0.45, 0.034), (0, 0.036)],
            segs=20, mat=mat, loc=loc, rot=(math.pi / 2, 0, 0), collection=col, parent=fridge,
        )

    add_domed_magnet("Fridge_MagnetRed", 0.052, mats["magnet_red"], (0.70, -1.142, 3.58))
    add_domed_magnet("Fridge_MagnetYellow", 0.048, mats["magnet_yellow"], (-0.52, -1.142, 1.78))
    add_domed_magnet("Fridge_MagnetCyan", 0.038, mats["magnet_cyan"], (0.76, -1.164, 2.08))

    # Pinned Polaroid Photo overlapping cleanly on top of bottom-right paper corner
    create_beveled_box("Fridge_PolaroidFrame", 0.38, 0.008, 0.46, bevel=0.002, mat=mats["polaroid_frame"],
                       loc=(0.76, -1.156, 1.88), rot=(0, -0.09, 0), collection=col, parent=fridge)
    create_beveled_box("Fridge_PolaroidPhoto", 0.32, 0.004, 0.32, bevel=0.001, mat=mats["polaroid_photo"],
                       loc=(0.76, -1.161, 1.92), rot=(0, -0.09, 0), collection=col, parent=fridge)


# ---------------------------------------------------------------------------
# STATION 4: MARBLE SERVICE COUNTER, DISPLAY CASE & MODERN POS REGISTER
# ---------------------------------------------------------------------------

def build_counter_and_register_station(mats: dict):
    col = ensure_collection("05_Station_Counter_Register")
    # Three.js (-1.0, 0, 2.0) -> Blender (-1.0, -2.0, 0.0)
    counter = make_empty("Station_Counter", loc=t2b(-1.0, 0, 2.0), collection=col)

    # 1. Wainscoted Dark Walnut Service Counter Base
    create_beveled_box("Counter_BaseBody", 8.20, 1.80, 2.18, bevel=0.02, mat=mats["walnut"],
                       loc=(0, 0, 1.11), uv_scale=0.35, collection=col, parent=counter)
    # Recessed black toe kickplate at base
    create_beveled_box("Counter_Kickplate", 8.10, 1.72, 0.16, bevel=0.008, mat=mats["walnut_dark"],
                       loc=(0, 0, 0.08), collection=col, parent=counter)
    # Under-counter crown trim molding around all 4 sides
    create_beveled_box("Counter_CrownTrim", 8.42, 2.02, 0.12, bevel=0.02, mat=mats["walnut_dark"],
                       loc=(0, 0, 2.16), uv_scale=0.4, collection=col, parent=counter)

    # Raised beveled wainscot panels & dividing pilasters across front face (-Y local = +Z_three)
    for px in (-3.0, -1.0, 1.0, 3.0):
        # Outer recessed molding frame + beveled raised center panel
        create_beveled_box(f"Counter_PanelFrame_{px:.0f}", 1.66, 0.06, 1.48, bevel=0.015,
                           mat=mats["walnut_dark"], loc=(px, -0.91, 1.12), uv_scale=0.5,
                           collection=col, parent=counter)
        create_beveled_box(f"Counter_PanelCenter_{px:.0f}", 1.44, 0.06, 1.24, bevel=0.026, segments=2,
                           mat=mats["walnut"], loc=(px, -0.93, 1.12), uv_scale=0.5,
                           collection=col, parent=counter)
    for sx in (-4.0, -2.0, 0.0, 2.0, 4.0):
        create_beveled_box(f"Counter_Pilaster_{sx:.0f}", 0.16, 0.10, 1.98, bevel=0.015,
                           mat=mats["walnut_dark"], loc=(sx, -0.92, 1.12), uv_scale=0.5,
                           collection=col, parent=counter)

    # Kitchen-side (back face +Y local) Stainless Steel Prep Drawers & Cabinet Doors
    for idx, bx in enumerate((-2.8, -0.95, 0.95, 2.8)):
        create_beveled_box(f"Counter_BackDoor_{idx}", 1.56, 0.05, 1.18, bevel=0.012,
                           mat=mats["stainless"], loc=(bx, 0.91, 0.82), uv_scale=0.5,
                           collection=col, parent=counter)
        create_cylinder(f"Counter_BackDoorHandle_{idx}", 0.014, 0.014, 0.34, segs=10,
                        mat=mats["chrome"], loc=(bx - 0.56, 0.96, 0.92), collection=col, parent=counter)
        create_beveled_box(f"Counter_BackDrawer_{idx}", 1.56, 0.05, 0.36, bevel=0.012,
                           mat=mats["stainless"], loc=(bx, 0.91, 1.72), uv_scale=0.5,
                           collection=col, parent=counter)
        create_cylinder(f"Counter_BackDrawerHandle_{idx}", 0.014, 0.014, 0.38, segs=10,
                        mat=mats["chrome"], loc=(bx, 0.96, 1.72), rot=(0, math.pi / 2, 0),
                        collection=col, parent=counter)

    # Polished Brass Foot Rail with Floor & Counter Mounting Brackets
    create_cylinder("Counter_BrassFootRail", 0.038, 0.038, 8.30, segs=18, mat=mats["brass"],
                    loc=(0, -1.16, 0.26), rot=(0, math.pi / 2, 0), collection=col, parent=counter)
    for bx in (-3.8, -1.9, 0.0, 1.9, 3.8):
        # Vertical floor post + flanged base + horizontal tie into counter
        create_cylinder(f"FootRail_FloorBase_{bx:.1f}", 0.065, 0.055, 0.025, segs=14, mat=mats["brass"],
                        loc=(bx, -1.16, 0.012), collection=col, parent=counter)
        create_cylinder(f"FootRail_Post_{bx:.1f}", 0.022, 0.022, 0.25, segs=12, mat=mats["brass"],
                        loc=(bx, -1.16, 0.135), collection=col, parent=counter)
        create_cylinder(f"FootRail_Brace_{bx:.1f}", 0.020, 0.020, 0.28, segs=12, mat=mats["brass"],
                        loc=(bx, -1.03, 0.26), rot=(math.pi / 2, 0, 0), collection=col, parent=counter)
    for ex in (-4.16, 4.16):
        bm_cap = bmesh.new()
        bmesh.ops.create_uvsphere(bm_cap, u_segments=14, v_segments=10, radius=0.044)
        make_mesh_obj(f"FootRail_EndCap_{ex:.1f}", bm_cap, mats["brass"],
                      loc=(ex, -1.16, 0.26), collection=col, parent=counter)

    # 2. Polished Carrara White Marble Countertop with True Rounded Bullnose Edge!
    create_beveled_box("Counter_MarbleTop", 8.64, 2.24, 0.18, bevel=0.055, segments=4,
                       mat=mats["marble"], loc=(0, 0, 2.29), uv_scale=0.14,
                       collection=col, parent=counter)

    # 3. Commercial Curved-Front Glass Pizza Display Case / Sneeze Guard (Right Zone: x in [0.9, 4.0])
    disp = make_empty("Counter_DisplayCase", loc=(2.45, -0.05, 2.38), collection=col, parent=counter)
    # Brushed stainless steel base pan & side chrome support frames
    create_beveled_box("Display_BaseTrim", 3.12, 1.38, 0.035, bevel=0.008, mat=mats["stainless"],
                       loc=(0, 0, 0.018), collection=col, parent=disp)
    for side, gx in (("L", -1.53), ("R", 1.53)):
        # Tubular stainless frame curving cleanly over the front glass
        frame_pts = [
            (gx, -0.66, 0.02),
            (gx, -0.66, 0.68),
            (gx, -0.58, 0.88),
            (gx, -0.40, 0.96),
            (gx,  0.64, 0.96),
            (gx,  0.64, 0.02),
        ]
        create_tube(f"Display_FrameTube_{side}", frame_pts, radius=0.022, segs=12,
                    mat=mats["chrome"], collection=col, parent=disp)
    # Top horizontal chrome cross-rails
    for ry in (-0.42, 0.62):
        create_cylinder(f"Display_TopRail_{ry:.2f}", 0.018, 0.018, 3.08, segs=12, mat=mats["chrome"],
                        loc=(0, ry, 0.96), rot=(0, math.pi / 2, 0), collection=col, parent=disp)

    # Curved-front transparent sneeze-guard glass hood (real curved profile!)
    bm_gl = bmesh.new()
    glass_prof = [
        (-0.65, 0.03),
        (-0.65, 0.67),
        (-0.57, 0.87),
        (-0.40, 0.95),
        ( 0.63, 0.95),
    ]
    gl_l = [bm_gl.verts.new((-1.52, py, pz)) for py, pz in glass_prof]
    gl_r = [bm_gl.verts.new(( 1.52, py, pz)) for py, pz in glass_prof]
    for k in range(len(glass_prof) - 1):
        bm_gl.faces.new((gl_l[k], gl_r[k], gl_r[k + 1], gl_l[k + 1]))
    # Left & right side glass cheeks
    bm_gl.faces.new([bm_gl.verts.new((-1.52, py, pz)) for py, pz in (glass_prof + [(0.63, 0.03)])])
    bm_gl.faces.new([bm_gl.verts.new(( 1.52, py, pz)) for py, pz in reversed(glass_prof + [(0.63, 0.03)])])
    apply_box_uv(bm_gl, scale=0.5)
    make_mesh_obj("Display_CurvedGlass", bm_gl, mats["glass_display"], collection=col, parent=disp)

    # Two Turned Stainless Steel Pizza Risers + Freshly Sculpted Pepperoni & Margherita Pizzas!
    riser_prof = [
        (0.0, 0.0), (0.34, 0.0), (0.34, 0.016), (0.28, 0.03), (0.24, 0.095),
        (0.49, 0.115), (0.51, 0.132), (0.48, 0.136), (0.46, 0.125), (0.0, 0.125),
    ]
    create_lathe("Display_Riser1", riser_prof, segs=32, mat=mats["stainless"],
                 loc=(-0.75, 0.0, 0.035), collection=col, parent=disp)
    create_neapolitan_pizza(
        "Display_PepperoniPizza", radius=0.45, style="pepperoni", mats=mats,
        loc=(-0.75, 0.0, 0.162), rot=(0, 0, 0.4), collection=col, parent=disp, seed=202,
    )

    create_lathe("Display_Riser2", riser_prof, segs=32, mat=mats["stainless"],
                 loc=(0.75, 0.0, 0.035), collection=col, parent=disp)
    create_neapolitan_pizza(
        "Display_MargheritaPizza", radius=0.45, style="margherita", mats=mats,
        loc=(0.75, 0.0, 0.162), rot=(0, 0, 1.85), collection=col, parent=disp, seed=303,
    )

    # 4. Sleek Modern Pizzeria Dual-Screen POS & Cash Register System (local Three.js (-2.65, 2.38, 0.15))
    reg = make_empty("Station_POSRegister", loc=(-2.65, -0.15, 2.38), collection=col, parent=counter)

    # a. Beveled Heavy-Gauge Steel Cash Drawer Base with Rubber Feet & Brass Cylinder Lock
    for fx in (-0.48, 0.48):
        for fy in (-0.46, 0.46):
            create_cylinder(f"POS_Foot_{fx:.1f}_{fy:.1f}", 0.035, 0.04, 0.022, segs=12, mat=mats["rubber"],
                            loc=(fx, fy, 0.011), collection=col, parent=reg)
    create_beveled_box("POS_CashDrawer", 1.15, 1.10, 0.21, bevel=0.018, segments=2,
                       mat=mats["pos_chassis"], loc=(0, 0, 0.125), collection=col, parent=reg)
    create_beveled_box("POS_DrawerFace", 1.08, 0.035, 0.155, bevel=0.008, mat=mats["pos_plastic"],
                       loc=(0, -0.555, 0.125), collection=col, parent=reg)
    # Recessed finger pull slot & brass keyhole cylinder
    create_beveled_box("POS_DrawerSlot", 0.36, 0.02, 0.025, bevel=0.004, mat=mats["rubber"],
                       loc=(0, -0.572, 0.155), collection=col, parent=reg)
    create_cylinder("POS_BrassLock", 0.024, 0.024, 0.032, segs=16, bevel=0.004, mat=mats["brass"],
                    loc=(0.42, -0.57, 0.125), rot=(math.pi / 2, 0, 0), collection=col, parent=reg)

    # b. Sculpted Cast-Aluminum Swivel Pedestal Stand & Tilt Hinge
    create_lathe(
        "POS_StandPedestal",
        [(0, 0.23), (0.16, 0.23), (0.15, 0.26), (0.085, 0.31), (0.068, 0.56), (0.082, 0.62), (0, 0.64)],
        segs=24, mat=mats["dark_stainless"], collection=col, parent=reg,
    )
    create_cylinder("POS_TiltHinge", 0.055, 0.055, 0.24, segs=18, mat=mats["dark_stainless"],
                    loc=(0, 0, 0.64), rot=(0, math.pi / 2, 0), collection=col, parent=reg)

    # c. Dual Chamfered Slim Touchscreens
    # (1) Customer-Facing Display (facing -Y local = +Z_three toward customer)
    cust_grp = make_empty("POS_CustScreenGroup", loc=(0, -0.10, 0.72), rot=(-0.22, 0, 0), collection=col, parent=reg)
    create_beveled_box("POS_CustBezel", 0.88, 0.042, 0.60, bevel=0.014, segments=2,
                       mat=mats["pos_plastic"], collection=col, parent=cust_grp)
    create_uv_plane_front("Register_CustScreen", 0.82, 0.54, mats["dyn_reg_cust"],
                          loc=(0, -0.024, 0), collection=col, parent=cust_grp)

    # (2) Cashier-Facing Touchscreen (facing +Y local = -Z_three toward kitchen)
    cash_grp = make_empty("POS_CashierScreenGroup", loc=(0, 0.10, 0.76), rot=(0.32, 0, 0), collection=col, parent=reg)
    create_beveled_box("POS_CashierBezel", 0.90, 0.042, 0.62, bevel=0.014, segments=2,
                       mat=mats["pos_plastic"], collection=col, parent=cash_grp)
    create_uv_plane_front("Register_CashierScreen", 0.84, 0.56, mats["dyn_reg_cashier"],
                          loc=(0, 0.024, 0), rot=(0, 0, math.pi), collection=col, parent=cash_grp)

    # d. Rounded Cube Thermal Receipt Printer with Naturally Curved Draped Receipt Tape!
    prn = make_empty("POS_ReceiptPrinter", loc=(-0.85, -0.10, 0.0), collection=col, parent=reg)
    create_beveled_box("POS_PrinterBody", 0.40, 0.42, 0.34, bevel=0.028, segments=3,
                       mat=mats["pos_plastic"], loc=(0, 0, 0.17), collection=col, parent=prn)
    create_beveled_box("POS_PrinterSlot", 0.28, 0.035, 0.016, bevel=0.004, mat=mats["rubber"],
                       loc=(0, -0.04, 0.342), collection=col, parent=prn)
    create_cylinder("POS_PrinterLed", 0.014, 0.014, 0.012, segs=12, mat=mats["led_green"],
                    loc=(-0.14, -0.16, 0.344), collection=col, parent=prn)

    # Naturally curved paper receipt curling gracefully forward out of the printer slot!
    def receipt_curl(u, v):
        # v=0 emerges from printer slot, v=1 curls forward toward customer (-Y)
        return -0.14 * (v ** 1.7)

    create_uv_plane_front(
        "Register_ReceiptTape", 0.24, 0.50, mats["dyn_receipt"],
        loc=(0, -0.05, 0.56), rot=(0, 0, 0),
        subdiv_x=4, subdiv_y=12, curl_fn=receipt_curl,
        collection=col, parent=prn,
    )

    # e. Sculpted Angled Contactless NFC Tap-To-Pay Reader Puck
    puck = make_empty("POS_NFCPuck", loc=(0.82, -0.28, 0.0), collection=col, parent=reg)
    create_beveled_box("POS_PuckBase", 0.28, 0.38, 0.075, bevel=0.022, segments=3,
                       mat=mats["pos_chassis"], loc=(0, 0, 0.04), rot=(-0.18, 0, 0),
                       collection=col, parent=puck)
    for i in range(4):
        bm_l = bmesh.new()
        bmesh.ops.create_uvsphere(bm_l, u_segments=10, v_segments=8, radius=0.011)
        make_mesh_obj(f"POS_NFCLed_{i}", bm_l, mats["led_green"],
                      loc=(-0.06 + i * 0.04, -0.08, 0.085), collection=col, parent=puck)

    # 5. Classic Lathed Threaded-Neck Glass Mason Tip Jar with Folded Dollar Bills!
    jar = make_empty("Counter_TipJar", loc=(-1.85, -0.20, 2.38), collection=col, parent=counter)
    create_lathe(
        "TipJar_Glass",
        [
            (0.0, 0.0), (0.135, 0.0), (0.155, 0.03), (0.162, 0.25),
            (0.148, 0.30), (0.128, 0.32), (0.132, 0.34), (0.125, 0.365),
            (0.114, 0.365), (0.118, 0.31), (0.148, 0.25), (0.142, 0.025), (0.0, 0.02),
        ],
        segs=28, mat=mats["glass_jar"], collection=col, parent=jar,
    )
    # Brushed metal Mason collar ring
    create_lathe(
        "TipJar_MetalBand",
        [(0.128, 0.315), (0.138, 0.32), (0.138, 0.358), (0.128, 0.362)],
        segs=24, mat=mats["galvanized"], collection=col, parent=jar,
    )
    # Curved cream paper "CHEF TIPS" front label
    create_lathe(
        "TipJar_Label",
        [(0.164, 0.11), (0.164, 0.24)],
        segs=18, angle_start=-math.pi * 0.85, angle_span=math.pi * 0.70,
        mat=mats["paper_label"], collection=col, parent=jar,
    )
    # Naturally folded green dollar bills tucked inside the Mason jar
    rng_b = random.Random(404)
    for b in range(6):
        create_beveled_box(
            f"TipJar_Bill_{b}", 0.12, 0.065, 0.018, bevel=0.004, mat=mats["dollar_bill"],
            loc=(rng_b.uniform(-0.045, 0.045), rng_b.uniform(-0.045, 0.045), 0.06 + b * 0.036),
            rot=(rng_b.uniform(-0.5, 0.5), rng_b.uniform(-0.5, 0.5), rng_b.uniform(0, math.tau)),
            collection=col, parent=jar,
        )

    # 6. Stack of 4 Realistic Folded Corrugated Pizza Takeout Boxes (with lid lip & top graphic planes!)
    for i in range(4):
        bz = 2.38 + i * 0.155
        rot_z = (i * 0.05) - 0.07
        box_grp = make_empty(f"Counter_PizzaBox_{i}", loc=(-1.05, -0.20, bz), rot=(0, 0, rot_z),
                             collection=col, parent=counter)
        # Bottom tray & slightly overhanging chamfered lid
        create_beveled_box(f"PizzaBox_Base_{i}", 1.00, 1.00, 0.12, bevel=0.012, mat=mats["cardboard"],
                           loc=(0, 0, 0.06), uv_scale=0.6, collection=col, parent=box_grp)
        create_beveled_box(f"PizzaBox_Lid_{i}", 1.03, 1.03, 0.038, bevel=0.008, mat=mats["cardboard"],
                           loc=(0, 0, 0.132), uv_scale=0.6, collection=col, parent=box_grp)
        # Top printed logo plane (`PizzaBox_Top_0..3` — bound to createPizzaBoxTexture() in Three.js!)
        bm_bt = bmesh.new()
        uv_bt = bm_bt.loops.layers.uv.verify()
        s = 0.505
        f = bm_bt.faces.new((
            bm_bt.verts.new((-s, -s, 0.153)),
            bm_bt.verts.new(( s, -s, 0.153)),
            bm_bt.verts.new(( s,  s, 0.153)),
            bm_bt.verts.new((-s,  s, 0.153)),
        ))
        f.loops[0][uv_bt].uv = (0, 0)
        f.loops[1][uv_bt].uv = (1, 0)
        f.loops[2][uv_bt].uv = (1, 1)
        f.loops[3][uv_bt].uv = (0, 1)
        make_mesh_obj(f"PizzaBox_Top_{i}", bm_bt, mats["cardboard"], smooth=False,
                      collection=col, parent=box_grp)

    # 7. Classic Fluted Glass Shakers (Parmesan & Crushed Red Pepper) + Vintage Olive Oil Tin
    def build_fluted_shaker(sname, fill_mat, loc):
        sh = make_empty(sname, loc=loc, collection=col, parent=counter)
        # Fluted/ribbed glass jar body
        bm_s = bmesh.new()
        segs = 32
        flutes = 12
        prof = [
            (0.0, 0.0), (0.068, 0.0), (0.076, 0.025), (0.076, 0.18),
            (0.062, 0.215), (0.056, 0.235), (0.056, 0.25),
        ]
        rings = []
        for r, z in prof:
            ring = []
            flute_amp = 0.055 if (0.02 <= z <= 0.19) else 0.0
            for ai in range(segs):
                a = (ai / float(segs)) * math.tau
                rr = r * (1.0 + flute_amp * math.cos(a * flutes))
                ring.append(bm_s.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
            rings.append(ring)
        for pi in range(len(prof) - 1):
            for ai in range(segs):
                a2 = (ai + 1) % segs
                if (rings[pi][ai].co - rings[pi][a2].co).length < 1e-6:
                    continue
                try:
                    bm_s.faces.new((rings[pi][ai], rings[pi][a2], rings[pi + 1][a2], rings[pi + 1][ai]))
                except ValueError:
                    pass
        apply_box_uv(bm_s, scale=3.0)
        make_mesh_obj(f"{sname}_Glass", bm_s, mats["glass_jar"], collection=col, parent=sh)
        # Visible grated parmesan or red pepper flakes inside!
        create_cylinder(f"{sname}_Contents", 0.062, 0.060, 0.15, segs=18, mat=fill_mat,
                        loc=(0, 0, 0.09), collection=col, parent=sh)
        # Domed perforated chrome screw-cap
        create_lathe(
            f"{sname}_ChromeCap",
            [(0.056, 0.23), (0.064, 0.235), (0.064, 0.268), (0.054, 0.292), (0.028, 0.305), (0.0, 0.308)],
            segs=22, mat=mats["chrome"], collection=col, parent=sh,
        )

    build_fluted_shaker("Counter_RedPepperShaker", mats["red_pepper_flakes"], (-3.50, -0.35, 2.38))
    build_fluted_shaker("Counter_ParmesanShaker", mats["parmesan"], (-3.78, -0.35, 2.38))

    # Vintage Green Italian Olive Oil Tin with Rolled Rim, Curved Handle & Tapered Pour Spout
    oil = make_empty("Counter_OliveOilTin", loc=(-3.65, 0.25, 2.38), collection=col, parent=counter)
    create_beveled_box("OliveOil_Body", 0.24, 0.16, 0.42, bevel=0.016, segments=2,
                       mat=mats["olive_tin"], loc=(0, 0, 0.21), collection=col, parent=oil)
    create_beveled_box("OliveOil_TopSeam", 0.252, 0.172, 0.022, bevel=0.006, mat=mats["chrome"],
                       loc=(0, 0, 0.415), collection=col, parent=oil)
    # Tapered gooseneck-style pour spout + brass cap
    create_tube(
        "OliveOil_Spout",
        [(0.04, 0, 0.42), (0.055, 0, 0.49), (0.09, 0, 0.56)],
        radius=0.014, segs=12, radius_fn=lambda t: 0.018 * (1.0 - 0.35 * t),
        mat=mats["chrome"], collection=col, parent=oil,
    )
    # Curved tin handle on opposite side
    create_tube(
        "OliveOil_Handle",
        [(-0.11, 0, 0.36), (-0.18, 0, 0.34), (-0.19, 0, 0.20), (-0.11, 0, 0.14)],
        radius=0.012, segs=10, mat=mats["chrome"], collection=col, parent=oil,
    )
