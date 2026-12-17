"""
Main Blender build orchestrator for Mikey's Pizzeria.
Builds the complete 3D pizzeria with realistic shapes, PBR textures & shading:
  - Saves native Blender file: blender/pizzeria.blend (textures packed)
  - Exports WebGL asset:       public/models/pizzeria.glb
  - Renders Cycles previews:   optional (--render-dir <path>)

Usage:
  blender --background --python blender/build_pizzeria.py -- [--render-dir /tmp/renders] [--samples 32]
"""

import os
import sys
import math
import argparse
import bpy
import addon_utils
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from textures import generate_all_textures, TEX_DIR
from materials import build_material_library
from geom_helpers import t2b, ensure_collection, link_obj
from stations_room import build_room
from stations_hero import (
    build_oven_station,
    build_chalkboard_station,
    build_fridge_station,
    build_counter_and_register_station,
)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def add_point_light(name: str, loc_t, energy: float, color, radius: float = 0.25, col=None):
    ldata = bpy.data.lights.new(name=name, type="POINT")
    ldata.energy = energy
    ldata.color = color
    ldata.shadow_soft_size = radius
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = t2b(*loc_t)
    return link_obj(lobj, col)


def add_spot_light(name: str, loc_t, target_t, energy: float, color, spot_deg: float = 70.0,
                   blend: float = 0.4, radius: float = 0.15, col=None):
    ldata = bpy.data.lights.new(name=name, type="SPOT")
    ldata.energy = energy
    ldata.color = color
    ldata.spot_size = math.radians(spot_deg)
    ldata.spot_blend = blend
    ldata.shadow_soft_size = radius
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    p = t2b(*loc_t)
    t = t2b(*target_t)
    lobj.location = p
    lobj.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
    return link_obj(lobj, col)


def add_area_light(name: str, loc_t, target_t, energy: float, color, size_x: float = 2.0,
                   size_y: float = 2.0, col=None):
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.color = color
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    p = t2b(*loc_t)
    t = t2b(*target_t)
    lobj.location = p
    lobj.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
    return link_obj(lobj, col)


def add_camera(name: str, loc_t, target_t, fov_deg: float = 65.0, col=None):
    cdata = bpy.data.cameras.new(name=name)
    cdata.lens_unit = "FOV"
    cdata.sensor_fit = "VERTICAL"
    cdata.angle = math.radians(fov_deg)
    cdata.clip_start = 0.1
    cdata.clip_end = 100.0
    cobj = bpy.data.objects.new(name=name, object_data=cdata)
    p = t2b(*loc_t)
    t = t2b(*target_t)
    cobj.location = p
    cobj.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
    return link_obj(cobj, col)


def setup_lighting_and_cameras():
    lcol = ensure_collection("07_Cycles_Lights")
    ccol = ensure_collection("08_Cameras")

    # Warm ambient world bounce
    world = bpy.data.worlds.new("PizzeriaWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.04, 0.028, 0.020, 1.0)
        bg.inputs["Strength"].default_value = 0.45

    # Overhead warm pendant lights over marble service counter
    for idx, px in enumerate((-3.0, 0.0, 3.0)):
        add_point_light(f"Light_Pendant_{idx}", (px, 6.55, 2.0), energy=260.0,
                        color=(1.0, 0.78, 0.50), radius=0.28, col=lcol)

    # Cozy dining room ceiling fill area light
    add_area_light("Light_DiningFill", (0.5, 8.6, 2.5), (0.0, 1.5, -1.5),
                   energy=380.0, color=(1.0, 0.88, 0.72), size_x=5.0, size_y=4.0, col=lcol)

    # Blazing Wood-Fired Brick Oven interior firelight + warm spill onto hearth
    add_point_light("Light_OvenFire", (-5.5, 2.95, -5.5), energy=650.0,
                    color=(1.0, 0.38, 0.06), radius=0.35, col=lcol)
    add_point_light("Light_OvenFrontSpill", (-4.1, 3.2, -4.1), energy=180.0,
                    color=(1.0, 0.58, 0.24), radius=0.5, col=lcol)

    # Chalkboard Menu Gallery Spot Lamp
    add_spot_light("Light_ChalkboardSpot", (1.5, 7.6, -7.1), (1.5, 5.1, -7.9),
                   energy=360.0, color=(1.0, 0.94, 0.82), spot_deg=78.0, blend=0.45, col=lcol)

    # Right Wall Gallery Sconce Warm Accent
    add_point_light("Light_Gallery", (6.8, 6.8, -1.2), energy=220.0,
                    color=(1.0, 0.76, 0.40), radius=0.4, col=lcol)

    # Left Wall "HOT SLICES" Red Neon Spill
    add_point_light("Light_NeonRed", (-6.9, 6.8, -3.2), energy=160.0,
                    color=(1.0, 0.14, 0.28), radius=0.4, col=lcol)

    # Walk-In Fridge soft cool kitchen light
    add_point_light("Light_FridgeCool", (4.1, 4.4, -3.5), energy=190.0,
                    color=(0.86, 0.94, 1.0), radius=0.45, col=lcol)

    # Cameras matching exact Three.js presets in src/lib/pizza/camera.ts
    cams = {
        "default":   add_camera("Cam_Default",   (0.0, 3.6, 6.7),   (0.0, 2.9, -0.4),   65.0, ccol),
        "oven":      add_camera("Cam_Oven",      (-1.8, 2.7, -1.8), (-5.5, 2.3, -5.5),  65.0, ccol),
        "menu":      add_camera("Cam_Menu",      (1.5, 5.2, -3.2),  (1.5, 5.2, -7.76),  65.0, ccol),
        "fridge":    add_camera("Cam_Fridge",    (3.5, 2.75, -2.8), (5.1, 2.65, -4.3),  65.0, ccol),
        "register":  add_camera("Cam_Register",  (-1.8, 3.2, 4.0),  (-3.65, 2.7, 2.15), 65.0, ccol),
        "front_wall": add_camera("Cam_FrontWall", (0.0, 3.6, -1.5), (0.0, 3.6, 7.9),    65.0, ccol),
    }
    bpy.context.scene.camera = cams["default"]
    return cams


def export_glb(filepath: str):
    """Export scene geometry & PBR materials cleanly to glTF 2.0 (.glb) for Three.js."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    # Deselect Cycles-only lights & cameras so Three.js owns dynamic lighting & cameras cleanly
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.data.objects:
        if obj.type in ("MESH", "EMPTY"):
            obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=88,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
    )
    size_mb = os.path.getsize(filepath) / (1024 * 1024)
    print(f"Exported {filepath} ({size_mb:.2f} MB)")


def render_previews(cams: dict, out_dir: str, samples: int = 24, width: int = 960, height: int = 540):
    os.makedirs(out_dir, exist_ok=True)
    addon_utils.enable("cycles")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = 0.25

    for name, cam in cams.items():
        scene.camera = cam
        out_path = os.path.join(out_dir, f"view_{name}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print("Rendered:", out_path)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--regen-textures", action="store_true")
    p.add_argument("--render-dir", type=str, default="")
    p.add_argument("--render-only", type=str, default="")
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--res-x", type=int, default=960)
    p.add_argument("--res-y", type=int, default=540)
    return p.parse_args(argv)


def main():
    args = parse_args()

    # 1. Ensure PBR textures exist
    if args.regen_textures or not os.path.exists(os.path.join(TEX_DIR, "floor_color.png")):
        generate_all_textures()

    # 2. Build clean Blender scene
    clear_scene()
    mats = build_material_library()

    print("Building Room Architecture...")
    build_room(mats)
    print("Building Brick Pizza Oven Station...")
    build_oven_station(mats)
    print("Building Chalkboard Menu Station...")
    build_chalkboard_station(mats)
    print("Building Walk-In Fridge Station...")
    build_fridge_station(mats)
    print("Building Marble Counter & POS Register Station...")
    build_counter_and_register_station(mats)

    print("Configuring Cycles Lighting & Cameras...")
    cams = setup_lighting_and_cameras()

    # Stats
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    total_verts = sum(len(o.data.vertices) for o in meshes)
    total_polys = sum(len(o.data.polygons) for o in meshes)
    print(f"Scene built: {len(meshes)} meshes, {total_verts:,} verts, {total_polys:,} faces, {len(bpy.data.materials)} materials.")

    # 3. Pack all textures & save native .blend file
    blend_path = os.path.join(SCRIPT_DIR, "pizzeria.blend")
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved native Blender scene: {blend_path}")

    # 4. Export glTF 2.0 binary for Three.js
    glb_path = os.path.join(REPO_ROOT, "public", "models", "pizzeria.glb")
    export_glb(glb_path)

    # 5. Optional Cycles verification renders
    if args.render_dir:
        sel = cams
        if args.render_only:
            keys = [k.strip() for k in args.render_only.split(",") if k.strip()]
            sel = {k: v for k, v in cams.items() if k in keys}
        render_previews(sel, args.render_dir, samples=args.samples, width=args.res_x, height=args.res_y)


if __name__ == "__main__":
    main()
