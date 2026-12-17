"""
Room architecture, storefront, gallery frames, ceiling fan, pendant lamps,
Italian bunting, garlic & chili ristras, HOT SLICES neon sign, and Secret Sourdough Codex.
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
    create_garlic_bulb,
    create_chili_pepper,
)


def build_room(mats: dict):
    col = ensure_collection("01_Room_Architecture")

    # 1. Checkered Tile Floor (16m x 16m at z=0 in Blender)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    v0 = bm.verts.new((-8, -8, 0))
    v1 = bm.verts.new(( 8, -8, 0))
    v2 = bm.verts.new(( 8,  8, 0))
    v3 = bm.verts.new((-8,  8, 0))
    f = bm.faces.new((v0, v1, v2, v3))
    f.loops[0][uv].uv = (0, 0)
    f.loops[1][uv].uv = (1, 0)
    f.loops[2][uv].uv = (1, 1)
    f.loops[3][uv].uv = (0, 1)
    make_mesh_obj("Room_Floor", bm, mats["floor"], smooth=False, collection=col)

    # 2. Four Rustic Brick Walls (16m wide x 10m tall)
    # Back Wall (Three.js z=-8 -> Blender y=+8, facing -Y)
    create_uv_plane_front("Wall_Back", 16.0, 10.0, mats["brick"], loc=t2b(0, 5, -8), rot=(0, 0, 0), collection=col)
    # Left Wall (Three.js x=-8 -> Blender x=-8, facing +X)
    create_uv_plane_front("Wall_Left", 16.0, 10.0, mats["brick"], loc=t2b(-8, 5, 0), rot=(0, 0, math.pi / 2), collection=col)
    # Right Wall (Three.js x=+8 -> Blender x=+8, facing -X)
    create_uv_plane_front("Wall_Right", 16.0, 10.0, mats["brick"], loc=t2b(8, 5, 0), rot=(0, 0, -math.pi / 2), collection=col)

    # Front Wall (Three.js z=+8 -> Blender y=-8, facing +Y) — 100% solid enclosed brick wall!
    create_uv_plane_front("Wall_Front", 16.0, 10.0, mats["brick"], loc=t2b(0, 5, 8), rot=(0, 0, math.pi), collection=col)

    # Architectural Corner Brick Pilasters (give the room corners real structural depth!)
    for cx, cz in ((-7.88, -7.88), (7.88, -7.88), (-7.88, 7.88), (7.88, 7.88)):
        create_beveled_box(
            f"Room_Pilaster_{int(cx)}_{int(cz)}", 0.30, 0.30, 10.0, bevel=0.02,
            mat=mats["brick"], loc=t2b(cx, 5.0, cz), uv_scale=0.22, collection=col,
        )

    # 3. Enclosed Solid Dark-Walnut Paneled Entrance Double Doors & Framed "MIKEY'S PIZZERIA" Signboard
    door_root = make_empty("FrontEntrance_Assembly", loc=t2b(0, 0, 7.92), collection=col)
    # Heavy molded walnut door casing surrounding solid double wood entrance doors
    create_beveled_box("Entrance_HeaderTrim", 3.60, 0.22, 0.24, bevel=0.02, mat=mats["walnut_dark"],
                       loc=(0, 0, 4.32), uv_scale=0.4, collection=col, parent=door_root)
    for side, sx in (("L", -1.68), ("R", 1.68)):
        create_beveled_box(f"Entrance_Jamb_{side}", 0.24, 0.22, 4.30, bevel=0.02, mat=mats["walnut_dark"],
                           loc=(sx, 0, 2.15), uv_scale=0.4, collection=col, parent=door_root)
    # Two solid raised-panel dark walnut entrance doors (no glass windows!)
    for side, dx in (("L", -0.78), ("R", 0.78)):
        create_beveled_box(f"Entrance_DoorLeaf_{side}", 1.50, 0.12, 4.18, bevel=0.015, mat=mats["walnut"],
                           loc=(dx, 0.02, 2.10), uv_scale=0.45, collection=col, parent=door_root)
        # Upper & lower raised bevel panels on each door leaf
        create_beveled_box(f"Entrance_PanelTop_{side}", 1.06, 0.06, 1.58, bevel=0.022, segments=2,
                           mat=mats["walnut_dark"], loc=(dx, 0.08, 3.02), uv_scale=0.5,
                           collection=col, parent=door_root)
        create_beveled_box(f"Entrance_PanelBot_{side}", 1.06, 0.06, 1.24, bevel=0.022, segments=2,
                           mat=mats["walnut_dark"], loc=(dx, 0.08, 1.30), uv_scale=0.5,
                           collection=col, parent=door_root)
        # Polished brass kickplate at door bottom
        create_beveled_box(f"Entrance_Kickplate_{side}", 1.44, 0.025, 0.36, bevel=0.005, mat=mats["brass"],
                           loc=(dx, 0.09, 0.20), collection=col, parent=door_root)
        # Vertical brass pull handle near center meeting stile
        hx = -0.18 if side == "L" else 0.18
        create_cylinder(f"Entrance_HandleBar_{side}", 0.022, 0.022, 0.56, segs=12, mat=mats["brass"],
                        loc=(dx + hx, 0.18, 1.95), collection=col, parent=door_root)
        for sz in (1.72, 2.18):
            create_cylinder(f"Entrance_HandlePost_{side}_{sz:.2f}", 0.016, 0.016, 0.12, segs=10, mat=mats["brass"],
                            loc=(dx + hx, 0.12, sz), rot=(math.pi / 2, 0, 0), collection=col, parent=door_root)

    # Ornate framed vintage dark-walnut & gold-fillet "MIKEY'S PIZZERIA" signboard above the entrance doors
    sign_root = make_empty("Entrance_Signboard", loc=t2b(0, 6.15, 7.94), rot=(0, 0, math.pi), collection=col)
    create_ornate_frame(
        "Entrance_SignFrame", inner_w=6.4, inner_h=1.9, frame_w=0.16, depth=0.14, gold_w=0.055,
        wood_mat=mats["walnut_dark"], gold_mat=mats["gold_fillet"],
        loc=(0, 0, 0), collection=col, parent=sign_root,
    )
    create_uv_plane_front(
        "Storefront_WindowGlass", 6.4, 1.9, mats["dyn_storefront"],
        loc=(0, -0.072, 0), collection=col, parent=sign_root,
    )

    # 4. Profiled Perimeter Baseboards & Crown Molding
    def add_trim_strip(name, length, height, depth, loc_t, rot_z, mat):
        # Stepped baseboard/crown profile
        create_beveled_box(name, length, depth, height, bevel=0.015, mat=mat,
                           loc=t2b(*loc_t), rot=(0, 0, rot_z), uv_scale=0.5, collection=col)
        create_beveled_box(f"{name}_Cap", length, depth * 1.28, height * 0.24, bevel=0.012, mat=mats["walnut_dark"],
                           loc=t2b(loc_t[0], loc_t[1] + height * 0.44, loc_t[2]),
                           rot=(0, 0, rot_z), uv_scale=0.5, collection=col)

    add_trim_strip("Baseboard_Back", 16.0, 0.42, 0.11, (0, 0.21, -7.94), 0.0, mats["walnut"])
    add_trim_strip("Baseboard_Left", 16.0, 0.42, 0.11, (-7.94, 0.21, 0), math.pi / 2, mats["walnut"])
    add_trim_strip("Baseboard_Right", 16.0, 0.42, 0.11, (7.94, 0.21, 0), -math.pi / 2, mats["walnut"])
    add_trim_strip("Baseboard_FrontL", 6.2, 0.42, 0.11, (-4.9, 0.21, 7.94), math.pi, mats["walnut"])
    add_trim_strip("Baseboard_FrontR", 6.2, 0.42, 0.11, (4.9, 0.21, 7.94), math.pi, mats["walnut"])

    # Crown molding at top of walls (y = 9.75)
    for cname, l, lt, rz in (
        ("Crown_Back", 16.0, (0, 9.80, -7.90), 0.0),
        ("Crown_Left", 16.0, (-7.90, 9.80, 0), math.pi / 2),
        ("Crown_Right", 16.0, (7.90, 9.80, 0), -math.pi / 2),
        ("Crown_Front", 16.0, (0, 9.80, 7.90), math.pi),
    ):
        create_beveled_box(cname, l, 0.18, 0.28, bevel=0.025, mat=mats["walnut_dark"],
                           loc=t2b(*lt), rot=(0, 0, rz), uv_scale=0.5, collection=col)

    # 5. Right Wall Raised-Panel Wainscoting (x = 8, height 3.2m)
    wain_root = make_empty("RightWall_Wainscoting", loc=t2b(7.94, 0, 0), collection=col)
    # Main backing board
    create_beveled_box("Wainscot_Back", 0.08, 15.8, 3.20, bevel=0.01, mat=mats["walnut"],
                       loc=(0, 0, 1.60), uv_scale=0.4, collection=col, parent=wain_root)
    # Chair rail top cap with stepped ledge (z: 3.12..3.28)
    create_beveled_box("Wainscot_ChairRail", 0.20, 15.8, 0.16, bevel=0.02, mat=mats["walnut_dark"],
                       loc=(-0.06, 0, 3.20), uv_scale=0.4, collection=col, parent=wain_root)
    # Top rail meeting chair rail cleanly (z: 2.86..3.14) and bottom rail (z: 0.36..0.60)
    create_beveled_box("Wainscot_TopRail", 0.12, 15.8, 0.28, bevel=0.01, mat=mats["walnut_dark"],
                       loc=(-0.03, 0, 3.00), uv_scale=0.4, collection=col, parent=wain_root)
    create_beveled_box("Wainscot_BotRail", 0.12, 15.8, 0.24, bevel=0.01, mat=mats["walnut_dark"],
                       loc=(-0.03, 0, 0.48), uv_scale=0.4, collection=col, parent=wain_root)
    # 7 beveled raised wainscot panels along the 16m wall (flush between bottom & top rails)
    for i in range(7):
        py = -6.3 + i * 2.1
        # Vertical stile divider (z: 0.56..2.90, completely flush inside rails!)
        create_beveled_box(f"Wainscot_Stile_{i}", 0.115, 0.18, 2.34, bevel=0.008, mat=mats["walnut_dark"],
                           loc=(-0.03, py - 1.05, 1.73), uv_scale=0.4, collection=col, parent=wain_root)
        # Beveled raised inner panel
        create_beveled_box(f"Wainscot_Panel_{i}", 0.06, 1.68, 1.98, bevel=0.028, segments=2, mat=mats["walnut"],
                           loc=(-0.055, py, 1.73), uv_scale=0.5, collection=col, parent=wain_root)
    # Final end stile
    create_beveled_box("Wainscot_Stile_End", 0.115, 0.18, 2.34, bevel=0.008, mat=mats["walnut_dark"],
                       loc=(-0.03, 7.35, 1.73), uv_scale=0.4, collection=col, parent=wain_root)

    # 6. Right Wall Ornate Framed Posters (Jellyfin, Jellyseerr, Tools) + Curved Brass Status Sconces
    wall_frames = [
        ("jellyfin", -3.8, "Art_Jellyfin", mats["dyn_art_jellyfin"]),
        ("jellyseerr", -1.2, "Art_Jellyseerr", mats["dyn_art_jellyseerr"]),
        ("tools", 1.4, "Art_Tools", mats["dyn_art_tools"]),
    ]
    for key, tz, canvas_name, art_mat in wall_frames:
        f_root = make_empty(f"GalleryFrame_{key}", loc=t2b(7.96, 5.6, tz), rot=(0, 0, -math.pi / 2), collection=col)
        create_ornate_frame(
            f"PosterFrame_{key}", inner_w=1.46, inner_h=2.06, frame_w=0.11, depth=0.11, gold_w=0.04,
            wood_mat=mats["walnut_dark"], gold_mat=mats["gold_fillet"],
            loc=(0, 0, 0), collection=col, parent=f_root,
        )
        # UV Canvas plane positioned cleanly inside the gold fillet facing room (-Y local -> -X world)
        create_uv_plane_front(
            canvas_name, 1.46, 2.06, art_mat,
            loc=(0, -0.052, 0), collection=col, parent=f_root,
        )

        # Curved Brass Gallery Sconce above artwork with status indicator bulb
        sc_root = make_empty(f"Sconce_{key}", loc=t2b(7.96, 7.0, tz), rot=(0, 0, -math.pi / 2), collection=col)
        # Turned brass wall rosette
        create_lathe(
            f"SconceRosette_{key}",
            [(0.0, 0.0), (0.075, 0.0), (0.075, 0.015), (0.055, 0.032), (0.028, 0.04), (0.0, 0.04)],
            segs=20, mat=mats["brass"], rot=(math.pi / 2, 0, 0), collection=col, parent=sc_root,
        )
        # Curved brass gooseneck arm extending forward (-Y local)
        arm_pts = [
            (0, -0.02, 0.0),
            (0, -0.14, 0.04),
            (0, -0.26, 0.05),
            (0, -0.34, 0.00),
        ]
        create_tube(f"SconceArm_{key}", arm_pts, radius=0.016, segs=12, mat=mats["brass"],
                    collection=col, parent=sc_root)
        # Brass socket cup
        create_cylinder(f"SconceSocket_{key}", 0.032, 0.024, 0.05, segs=16, mat=mats["brass"],
                        loc=(0, -0.34, -0.01), collection=col, parent=sc_root)
        # Status indicator bulb (named for live Green/Red online status!)
        bm_b = bmesh.new()
        bmesh.ops.create_uvsphere(bm_b, u_segments=18, v_segments=12, radius=0.092)
        make_mesh_obj(f"SconceBulb_{key}", bm_b, mats[f"sconce_bulb_{key}"],
                      loc=(0, -0.34, -0.09), collection=col, parent=sc_root)
        # Soft status halo sphere
        bm_h = bmesh.new()
        bmesh.ops.create_uvsphere(bm_h, u_segments=14, v_segments=10, radius=0.165)
        make_mesh_obj(f"SconceHalo_{key}", bm_h, mats[f"sconce_halo_{key}"],
                      loc=(0, -0.34, -0.09), collection=col, parent=sc_root)

    # 7. Coffered Wood Plank Ceiling (y = 10) & Chamfered Timber Beams with Iron Brackets
    bm_c = bmesh.new()
    uv_c = bm_c.loops.layers.uv.verify()
    vc0 = bm_c.verts.new((-8, -8, 10))
    vc1 = bm_c.verts.new((-8,  8, 10))
    vc2 = bm_c.verts.new(( 8,  8, 10))
    vc3 = bm_c.verts.new(( 8, -8, 10))
    fc = bm_c.faces.new((vc0, vc1, vc2, vc3))
    fc.loops[0][uv_c].uv = (0, 0)
    fc.loops[1][uv_c].uv = (0, 1)
    fc.loops[2][uv_c].uv = (1, 1)
    fc.loops[3][uv_c].uv = (1, 0)
    make_mesh_obj("Room_Ceiling", bm_c, mats["ceiling"], smooth=False, collection=col)

    # Heavy beveled dark oak rafters & cross beams
    for tz in (-7.0, -3.5, 0.0, 3.5, 7.0):
        create_beveled_box(f"CeilingRafter_Z_{tz:.1f}", 16.0, 0.36, 0.38, bevel=0.025,
                           mat=mats["wood_beam"], loc=t2b(0, 9.80, tz), uv_scale=0.35, collection=col)
    for tx in (-7.0, -3.5, 0.0, 3.5, 7.0):
        create_beveled_box(f"CeilingBeam_X_{tx:.1f}", 0.36, 16.0, 0.38, bevel=0.025,
                           mat=mats["wood_beam"], loc=t2b(tx, 9.80, 0), uv_scale=0.35, collection=col)
    # Forged iron tie-plates at beam intersections
    for tx in (-3.5, 0.0, 3.5):
        for tz in (-3.5, 0.0, 3.5):
            create_beveled_box(f"BeamBracket_{tx:.1f}_{tz:.1f}", 0.46, 0.46, 0.06, bevel=0.008,
                               mat=mats["wrought_iron"], loc=t2b(tx, 9.60, tz), collection=col)

    # 8. Italian Flag Pennant Bunting on a Real Catenary Cord (y=9.1, z=-2.5)
    bunt_root = make_empty("Italian_Bunting", loc=t2b(0, 9.15, -2.5), collection=col)
    cord_pts = []
    for i in range(25):
        t = i / 24.0
        x = -6.8 + t * 13.6
        sag = -0.45 * math.sin(t * math.pi)
        cord_pts.append((x, 0.0, sag))
    create_tube("Bunting_Cord", cord_pts, radius=0.012, segs=8, mat=mats["twine"], collection=col, parent=bunt_root)

    bunt_mats = [mats["bunting_green"], mats["bunting_white"], mats["bunting_red"]]
    for idx in range(24):
        t = (idx + 0.5) / 24.0
        x = -6.5 + t * 13.0
        sag = -0.45 * math.sin(t * math.pi)
        # Draped triangular fabric pennant with subtle natural curve
        bm_p = bmesh.new()
        w_half = 0.21
        h = 0.44
        p_tl = bm_p.verts.new((-w_half, 0.0, 0.0))
        p_tr = bm_p.verts.new(( w_half, 0.0, 0.0))
        p_ml = bm_p.verts.new((-w_half * 0.5, 0.025, -h * 0.5))
        p_mr = bm_p.verts.new(( w_half * 0.5, 0.025, -h * 0.5))
        p_tip = bm_p.verts.new((0.0, -0.02, -h))
        bm_p.faces.new((p_tl, p_tr, p_mr, p_ml))
        bm_p.faces.new((p_ml, p_mr, p_tip))
        apply_box_uv(bm_p, scale=2.0)
        make_mesh_obj(
            f"Bunting_Pennant_{idx}", bm_p, bunt_mats[idx % 3],
            loc=(x, 0.0, sag), rot=(0.06 * math.sin(idx), 0, 0.08 * math.cos(idx)),
            collection=col, parent=bunt_root,
        )

    # 9. Sculpted Hanging Garlic Braid & Red Chili Ristra from Rafters
    rng = random.Random(77)
    garlic_root = make_empty("Hanging_GarlicBraid", loc=t2b(-4.0, 9.6, -4.5), collection=col)
    # Braided twine stem from rafter down
    create_tube("Garlic_Twine", [(0, 0, 0), (0, 0, -1.75)], radius=0.018, segs=8,
                mat=mats["twine"], collection=col, parent=garlic_root)
    for i in range(7):
        ang = i * 2.1
        rad_off = 0.055
        create_garlic_bulb(
            f"Garlic_Bulb_{i}", radius=0.085 + rng.uniform(-0.01, 0.01),
            mat=mats["garlic"],
            loc=(math.cos(ang) * rad_off, math.sin(ang) * rad_off, -0.78 - i * 0.145),
            rot=(rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), ang),
            collection=col, parent=garlic_root,
        )

    chili_root = make_empty("Hanging_ChiliRistra", loc=t2b(-3.68, 9.6, -4.5), collection=col)
    create_tube("Chili_Twine", [(0, 0, 0), (0, 0, -1.70)], radius=0.014, segs=8,
                mat=mats["twine"], collection=col, parent=chili_root)
    for i in range(10):
        ang = i * 1.9
        create_chili_pepper(
            f"Chili_Pod_{i}", length=0.22 + rng.uniform(-0.03, 0.03),
            mat=mats["chili"],
            loc=(math.cos(ang) * 0.03, math.sin(ang) * 0.03, -0.76 - i * 0.095),
            rot=(rng.uniform(0.15, 0.45), rng.uniform(-0.2, 0.2), ang),
            collection=col, parent=chili_root,
        )

    # 10. Detailed Vintage Ceiling Fan (x=0, y=9.4, z=0) with named rotating pivot `CeilingFan_Blades`
    fan_root = make_empty("CeilingFan_Assembly", loc=t2b(0, 9.4, 0), collection=col)
    # Ceiling canopy bell
    create_lathe(
        "CeilingFan_Canopy",
        [(0.03, 0.58), (0.09, 0.56), (0.16, 0.52), (0.18, 0.60), (0.03, 0.60)],
        segs=24, mat=mats["black_steel"], collection=col, parent=fan_root,
    )
    # Downrod
    create_cylinder("CeilingFan_Rod", 0.028, 0.028, 0.62, segs=16, mat=mats["black_steel"],
                    loc=(0, 0, 0.30), collection=col, parent=fan_root)
    # Sculpted motor housing with brass vent band & finial cap
    create_lathe(
        "CeilingFan_MotorHousing",
        [
            (0.0, -0.14), (0.06, -0.13), (0.14, -0.10), (0.31, -0.07),
            (0.34, -0.02), (0.34, 0.06), (0.28, 0.11), (0.12, 0.13), (0.03, 0.14),
        ],
        segs=32, mat=mats["black_steel"], collection=col, parent=fan_root,
    )
    create_torus("CeilingFan_BrassBand", 0.34, 0.015, major_segs=32, minor_segs=10,
                 mat=mats["brass"], loc=(0, 0, 0.02), collection=col, parent=fan_root)

    # Rotating Blade Hub Pivot (Three.js rotates this node around its vertical axis!)
    blades_pivot = make_empty("CeilingFan_Blades", loc=(0, 0, -0.02), collection=col, parent=fan_root)
    for i in range(4):
        ang = i * (math.pi / 2)
        b_arm = make_empty(f"CeilingFan_BladeArm_{i}", rot=(0, 0, ang), collection=col, parent=blades_pivot)
        # Cast-brass blade bracket iron
        create_beveled_box(f"CeilingFan_Bracket_{i}", 0.42, 0.16, 0.022, bevel=0.006,
                           mat=mats["brass"], loc=(0.45, 0, 0.015), rot=(0.14, 0, 0),
                           collection=col, parent=b_arm)
        # Sculpted tapered wood fan blade with authentic aerodynamic pitch (8 degrees)
        bm_bl = bmesh.new()
        # Tapered paddle shape along +X from x=0.42 to x=2.25
        xs = [0.42, 0.70, 1.40, 2.08, 2.25]
        ws = [0.11, 0.145, 0.185, 0.195, 0.14]
        top_l, top_r, bot_l, bot_r = [], [], [], []
        th = 0.015
        for xx, ww in zip(xs, ws):
            top_l.append(bm_bl.verts.new((xx, -ww,  th)))
            top_r.append(bm_bl.verts.new((xx,  ww,  th)))
            bot_l.append(bm_bl.verts.new((xx, -ww, -th)))
            bot_r.append(bm_bl.verts.new((xx,  ww, -th)))
        for k in range(len(xs) - 1):
            bm_bl.faces.new((top_l[k], top_l[k + 1], top_r[k + 1], top_r[k]))
            bm_bl.faces.new((bot_r[k], bot_r[k + 1], bot_l[k + 1], bot_l[k]))
            bm_bl.faces.new((bot_l[k], bot_l[k + 1], top_l[k + 1], top_l[k]))
            bm_bl.faces.new((top_r[k], top_r[k + 1], bot_r[k + 1], bot_r[k]))
        bm_bl.faces.new((top_l[0], top_r[0], bot_r[0], bot_l[0]))
        bm_bl.faces.new((top_r[-1], top_l[-1], bot_l[-1], bot_r[-1]))
        bmesh.ops.bevel(bm_bl, geom=list(bm_bl.edges), offset=0.008, segments=2, affect="EDGES", clamp_overlap=True)
        apply_box_uv(bm_bl, scale=0.8)
        make_mesh_obj(f"CeilingFan_Blade_{i}", bm_bl, mats["walnut"], rot=(0.14, 0, 0),
                      collection=col, parent=b_arm)

    # 11. Hanging Industrial Spun-Metal Pendant Lamps over Marble Counter (x = -3, 0, 3; z = 2.0)
    pend_col = ensure_collection("06_Lighting_Fixtures")
    for idx, px in enumerate((-3.0, 0.0, 3.0)):
        p_root = make_empty(f"PendantLamp_{idx}", loc=t2b(px, 7.0, 2.0), collection=pend_col)
        # Ceiling canopy rose at y = 10 (local z = +3.0)
        create_lathe(
            f"Pendant_Canopy_{idx}",
            [(0.02, 2.94), (0.09, 2.95), (0.11, 3.00), (0.02, 3.00)],
            segs=20, mat=mats["black_steel"], collection=pend_col, parent=p_root,
        )
        # Braided suspension cord
        create_cylinder(f"Pendant_Cord_{idx}", 0.014, 0.014, 2.74, segs=10, mat=mats["rubber"],
                        loc=(0, 0, 1.62), collection=pend_col, parent=p_root)
        # Turned brass lamp holder neck
        create_lathe(
            f"Pendant_Socket_{idx}",
            [(0.02, 0.30), (0.045, 0.28), (0.065, 0.20), (0.075, 0.14), (0.05, 0.14)],
            segs=20, mat=mats["brass"], collection=pend_col, parent=p_root,
        )
        # Outer spun-metal industrial bell dome shade
        create_lathe(
            f"Pendant_ShadeOuter_{idx}",
            [
                (0.065, 0.18), (0.10, 0.16), (0.20, 0.11), (0.34, 0.00),
                (0.42, -0.14), (0.45, -0.17), (0.44, -0.19), (0.41, -0.17),
            ],
            segs=32, mat=mats["black_steel"], collection=pend_col, parent=p_root,
        )
        # Warm reflective spun-brass interior lining of shade
        create_lathe(
            f"Pendant_ShadeInner_{idx}",
            [(0.41, -0.17), (0.33, -0.01), (0.19, 0.10), (0.07, 0.15)],
            segs=32, mat=mats["pendant_inner"], collection=pend_col, parent=p_root,
        )
        # Visible glowing Edison teardrop filament bulb inside shade
        create_lathe(
            f"Pendant_EdisonBulb_{idx}",
            [(0.0, -0.16), (0.042, -0.145), (0.056, -0.10), (0.046, -0.04), (0.028, 0.04), (0.025, 0.12)],
            segs=18, mat=mats["edison_bulb"], collection=pend_col, parent=p_root,
        )

    # 12. Vibrant "HOT SLICES" 3D Neon Sign on Left Wall (-7.92, 6.8, -3.2)
    neon_root = make_empty("NeonSign_Assembly", loc=t2b(-7.92, 6.8, -3.2), rot=(0, 0, math.pi / 2), collection=pend_col)
    # Glossy beveled black acrylic backing box
    create_beveled_box("Neon_Backing", 3.64, 0.10, 1.24, bevel=0.02, mat=mats["pos_plastic"],
                       loc=(0, -0.05, 0), collection=pend_col, parent=neon_root)
    # Chrome mounting standoffs
    for sx in (-1.65, 1.65):
        for sz in (-0.48, 0.48):
            create_cylinder(f"Neon_Standoff_{sx:.1f}_{sz:.1f}", 0.024, 0.024, 0.09, segs=12,
                            mat=mats["chrome"], loc=(sx, -0.02, sz), rot=(math.pi / 2, 0, 0),
                            collection=pend_col, parent=neon_root)
    # Electrical conduit pipe + junction box running up to ceiling
    create_beveled_box("Neon_JunctionBox", 0.24, 0.14, 0.24, bevel=0.015, mat=mats["black_steel"],
                       loc=(0, -0.04, 0.78), collection=pend_col, parent=neon_root)
    create_cylinder("Neon_Conduit", 0.024, 0.024, 2.4, segs=12, mat=mats["black_steel"],
                    loc=(0, -0.03, 1.98), collection=pend_col, parent=neon_root)
    # 3D Amber Glass Neon Border Tube around perimeter of sign!
    bw, bh = 1.68, 0.50
    tube_pts = [
        (-bw, -0.12, -bh), ( bw, -0.12, -bh), ( bw, -0.12,  bh),
        (-bw, -0.12,  bh), (-bw, -0.12, -bh),
    ]
    create_tube("Neon_AmberBorderTube", tube_pts, radius=0.020, segs=10,
                mat=mats["neon_tube_amber"], cap_ends=False, collection=pend_col, parent=neon_root)
    # Crisp dynamic Neon Face plane (`Neon_SignFace` for Three.js canvas binding)
    create_uv_plane_front("Neon_SignFace", 3.40, 1.05, mats["dyn_neon_face"],
                          loc=(0, -0.105, 0), collection=pend_col, parent=neon_root)

    # 13. Secret In-World Item: Nonna Rosa's 1924 Sourdough Codex (Left Wall: -7.92, 4.45, -1.2)
    codex_root = make_empty("SecretCodex_Assembly", loc=t2b(-7.96, 4.45, -1.2), rot=(0, 0, math.pi / 2), collection=col)
    create_ornate_frame(
        "SecretCodex_Frame", inner_w=0.72, inner_h=1.04, frame_w=0.095, depth=0.09, gold_w=0.032,
        wood_mat=mats["walnut_dark"], gold_mat=mats["brass"],
        loc=(0, 0, 0), collection=col, parent=codex_root,
    )
    # Leather mounting board
    create_beveled_box("SecretCodex_LeatherMat", 0.72, 0.02, 1.04, bevel=0.004, mat=mats["leather_mat"],
                       loc=(0, -0.035, 0), collection=col, parent=codex_root)
    # 4 Sculpted Burnished Brass Corner Filigree Brackets
    for bx, bz in ((-0.35, 0.51), (0.35, 0.51), (-0.35, -0.51), (0.35, -0.51)):
        create_beveled_box(f"Codex_Bracket_{bx:.2f}_{bz:.2f}", 0.11, 0.025, 0.11, bevel=0.008,
                           mat=mats["brass"], loc=(bx, -0.075, bz), collection=col, parent=codex_root)
    # UV-mapped Aged Parchment (`Secret_CodexParchment` — bound & animated in Three.js!)
    create_uv_plane_front(
        "Secret_CodexParchment", 0.68, 1.00, mats["dyn_codex"],
        loc=(0, -0.056, 0), collection=col, parent=codex_root,
    )
    # Curved Brass Gooseneck Picture Lamp above Codex
    create_lathe(
        "Codex_SconceRosette",
        [(0, 0), (0.065, 0), (0.065, 0.014), (0.045, 0.03), (0.022, 0.038), (0, 0.038)],
        segs=18, mat=mats["brass"], loc=(0, 0, 0.76), rot=(math.pi / 2, 0, 0),
        collection=col, parent=codex_root,
    )
    create_tube(
        "Codex_SconceArm",
        [(0, -0.02, 0.76), (0, -0.14, 0.82), (0, -0.25, 0.80), (0, -0.30, 0.71)],
        radius=0.015, segs=12, mat=mats["brass"], collection=col, parent=codex_root,
    )
    create_lathe(
        "Codex_SconceHood",
        [(0.025, 0.08), (0.055, 0.06), (0.125, -0.04), (0.135, -0.06), (0.12, -0.06)],
        segs=22, mat=mats["brass"], loc=(0, -0.30, 0.68), rot=(-0.38, 0, 0),
        collection=col, parent=codex_root,
    )
    create_lathe(
        "Codex_SconceBulb",
        [(0, -0.05), (0.028, -0.035), (0.032, 0.0), (0.018, 0.04)],
        segs=14, mat=mats["edison_bulb"], loc=(0, -0.30, 0.66), rot=(-0.38, 0, 0),
        collection=col, parent=codex_root,
    )
