"""
Blender 4.3 Principled BSDF PBR Material Library for Mikey's Pizzeria.
Every material is built with clean glTF-2.0-compatible node graphs so both
Blender Cycles renders and Three.js WebGL look genuinely photorealistic.
"""

import os
import bpy

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")


def _load_img(filename: str, colorspace: str = "sRGB"):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def make_pbr_mat(
    name: str,
    color=None,
    color_tex: str = None,
    rough: float = 0.5,
    rough_tex: str = None,
    normal_tex: str = None,
    normal_strength: float = 1.0,
    metallic: float = 0.0,
    coat: float = 0.0,
    coat_rough: float = 0.1,
    alpha: float = 1.0,
    ior: float = 1.45,
    emission_color=None,
    emission_strength: float = 0.0,
    uv_scale=(1.0, 1.0),
    backface_culling: bool = False,
):
    """Create a glTF-compatible Principled BSDF PBR material."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = backface_culling
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # UV mapping if needed
    use_mapping = (uv_scale[0] != 1.0 or uv_scale[1] != 1.0)
    tex_coord_out = None
    if use_mapping:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-720, 0)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-520, 0)
        mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        tex_coord_out = mp.outputs["Vector"]

    # Base Color
    if color_tex:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-260, 260)
        tex.image = _load_img(color_tex, "sRGB")
        if tex_coord_out:
            nt.links.new(tex_coord_out, tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    elif color is not None:
        if len(color) == 3:
            color = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Base Color"].default_value = color

    # Metallic
    bsdf.inputs["Metallic"].default_value = metallic

    # Roughness
    if rough_tex:
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.location = (-260, -20)
        rtex.image = _load_img(rough_tex, "Non-Color")
        if tex_coord_out:
            nt.links.new(tex_coord_out, rtex.inputs["Vector"])
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = rough

    # Normal Map
    if normal_tex:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.location = (-360, -300)
        ntex.image = _load_img(normal_tex, "Non-Color")
        if tex_coord_out:
            nt.links.new(tex_coord_out, ntex.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-60, -300)
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Clearcoat
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough

    # IOR & Alpha (for glass)
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if alpha < 0.999:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    # Emission
    if emission_color is not None and emission_strength > 0.0:
        if len(emission_color) == 3:
            emission_color = (emission_color[0], emission_color[1], emission_color[2], 1.0)
        bsdf.inputs["Emission Color"].default_value = emission_color
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    return mat


def build_material_library() -> dict:
    """Build and return the complete dictionary of named PBR materials."""
    m = {}

    # Architectural surfaces
    m["floor"] = make_pbr_mat(
        "Mat_CheckeredFloor",
        color_tex="floor_color.png",
        rough_tex="floor_rough.png",
        normal_tex="floor_normal.png",
        normal_strength=0.65,
        coat=0.18,
        coat_rough=0.12,
        uv_scale=(4.0, 4.0),
    )
    m["brick"] = make_pbr_mat(
        "Mat_BrickWall",
        color_tex="brick_color.png",
        rough_tex="brick_rough.png",
        normal_tex="brick_normal.png",
        normal_strength=1.15,
        uv_scale=(3.0, 2.0),
    )
    m["ceiling"] = make_pbr_mat(
        "Mat_CeilingWood",
        color_tex="ceiling_color.png",
        rough_tex="ceiling_rough.png",
        normal_tex="ceiling_normal.png",
        normal_strength=0.8,
        uv_scale=(3.0, 3.0),
    )
    m["walnut"] = make_pbr_mat(
        "Mat_DarkWalnut",
        color_tex="walnut_color.png",
        rough_tex="walnut_rough.png",
        normal_tex="walnut_normal.png",
        normal_strength=0.55,
        coat=0.15,
        coat_rough=0.22,
    )
    m["walnut_dark"] = make_pbr_mat(
        "Mat_WalnutTrim",
        color=(0.045, 0.020, 0.011),
        rough_tex="walnut_rough.png",
        normal_tex="walnut_normal.png",
        normal_strength=0.45,
        coat=0.12,
    )
    m["wood_beam"] = make_pbr_mat(
        "Mat_WoodBeam",
        color_tex="walnut_color.png",
        rough_tex="walnut_rough.png",
        normal_tex="walnut_normal.png",
        normal_strength=0.85,
    )
    m["ash_wood"] = make_pbr_mat(
        "Mat_AshWood",
        color=(0.56, 0.36, 0.18),
        rough=0.45,
        normal_tex="walnut_normal.png",
        normal_strength=0.35,
    )

    # Oven materials
    m["oven_base"] = make_pbr_mat(
        "Mat_OvenStoneBase",
        color_tex="stone_base_color.png",
        rough_tex="stone_base_rough.png",
        normal_tex="stone_base_normal.png",
        normal_strength=0.9,
        uv_scale=(3.0, 1.5),
    )
    m["oven_trim_stone"] = make_pbr_mat(
        "Mat_OvenTrimStone",
        color_tex="stone_trim_color.png",
        rough_tex="stone_trim_rough.png",
        normal_tex="stone_trim_normal.png",
        normal_strength=0.8,
    )
    m["oven_keystone"] = make_pbr_mat(
        "Mat_OvenKeystone",
        color=(0.52, 0.43, 0.35),
        rough_tex="stone_trim_rough.png",
        normal_tex="stone_trim_normal.png",
        normal_strength=0.65,
    )
    m["oven_mosaic"] = make_pbr_mat(
        "Mat_OvenDomeMosaic",
        color_tex="oven_mosaic_color.png",
        rough_tex="oven_mosaic_rough.png",
        normal_tex="oven_mosaic_normal.png",
        normal_strength=1.15,
        coat=0.25,
        coat_rough=0.22,
    )
    m["biscotto"] = make_pbr_mat(
        "Mat_BiscottoFloor",
        color_tex="biscotto_color.png",
        rough_tex="biscotto_rough.png",
        normal_tex="biscotto_normal.png",
        normal_strength=0.9,
    )
    m["firebrick"] = make_pbr_mat(
        "Mat_Firebrick",
        color_tex="firebrick_color.png",
        rough_tex="firebrick_rough.png",
        normal_tex="firebrick_normal.png",
        normal_strength=1.05,
    )
    m["oven_inner_glow"] = make_pbr_mat(
        "Mat_OvenInnerVault",
        color=(0.14, 0.05, 0.025),
        rough=0.92,
        normal_tex="firebrick_normal.png",
        normal_strength=0.9,
        emission_color=(0.95, 0.28, 0.04),
        emission_strength=0.85,
    )
    m["hearth_granite"] = make_pbr_mat(
        "Mat_HearthGranite",
        color=(0.24, 0.21, 0.19),
        rough=0.34,
        metallic=0.05,
        normal_tex="stone_base_normal.png",
        normal_strength=0.35,
    )
    m["landing_stone"] = make_pbr_mat(
        "Mat_LandingBiscotto",
        color=(0.35, 0.16, 0.09),
        rough=0.62,
        normal_tex="stone_trim_normal.png",
        normal_strength=0.55,
    )
    m["niche_dark"] = make_pbr_mat(
        "Mat_NicheInterior",
        color=(0.04, 0.03, 0.025),
        rough=0.95,
        normal_tex="stone_base_normal.png",
        normal_strength=0.7,
    )
    m["oak_bark"] = make_pbr_mat(
        "Mat_OakBark",
        color_tex="oak_bark_color.png",
        rough_tex="oak_bark_rough.png",
        normal_tex="oak_bark_normal.png",
        normal_strength=1.2,
    )
    m["oak_end"] = make_pbr_mat(
        "Mat_OakEndGrain",
        color_tex="oak_end_color.png",
        rough=0.78,
        normal_tex="oak_end_normal.png",
        normal_strength=0.7,
    )
    m["charred_log"] = make_pbr_mat(
        "Mat_CharredLog",
        color=(0.04, 0.025, 0.018),
        rough=0.95,
        normal_tex="oak_bark_normal.png",
        normal_strength=1.3,
        emission_color=(1.0, 0.22, 0.02),
        emission_strength=0.25,
    )
    m["ember_bed"] = make_pbr_mat(
        "Mat_EmberBed",
        color=(0.18, 0.03, 0.01),
        rough=0.92,
        normal_tex="stone_base_normal.png",
        normal_strength=1.4,
        emission_color=(1.0, 0.24, 0.02),
        emission_strength=3.5,
    )

    # Metals
    m["copper"] = make_pbr_mat(
        "Mat_BurnishedCopper",
        color_tex="copper_color.png",
        rough_tex="copper_rough.png",
        normal_tex="copper_normal.png",
        normal_strength=0.55,
        metallic=0.92,
    )
    m["brass"] = make_pbr_mat(
        "Mat_PolishedBrass",
        color=(0.82, 0.62, 0.22),
        rough=0.22,
        metallic=0.94,
    )
    m["gold_fillet"] = make_pbr_mat(
        "Mat_GoldFillet",
        color=(0.86, 0.66, 0.20),
        rough=0.24,
        metallic=0.92,
    )
    m["black_steel"] = make_pbr_mat(
        "Mat_BlackSteel",
        color=(0.045, 0.045, 0.050),
        rough=0.34,
        metallic=0.88,
    )
    m["wrought_iron"] = make_pbr_mat(
        "Mat_WroughtIron",
        color=(0.035, 0.035, 0.038),
        rough=0.48,
        metallic=0.85,
        normal_tex="stone_base_normal.png",
        normal_strength=0.2,
    )
    m["stainless"] = make_pbr_mat(
        "Mat_BrushedStainless",
        color_tex="stainless_color.png",
        rough_tex="stainless_rough.png",
        normal_tex="stainless_normal.png",
        normal_strength=0.35,
        metallic=0.88,
    )
    m["dark_stainless"] = make_pbr_mat(
        "Mat_DarkStainless",
        color=(0.10, 0.11, 0.13),
        rough_tex="stainless_rough.png",
        normal_tex="stainless_normal.png",
        normal_strength=0.25,
        metallic=0.85,
    )
    m["chrome"] = make_pbr_mat(
        "Mat_Chrome",
        color=(0.92, 0.94, 0.96),
        rough=0.10,
        metallic=0.98,
    )
    m["aluminum_peel"] = make_pbr_mat(
        "Mat_AluminumPeel",
        color_tex="stainless_color.png",
        rough=0.22,
        metallic=0.92,
        normal_tex="stainless_normal.png",
        normal_strength=0.25,
    )
    m["galvanized"] = make_pbr_mat(
        "Mat_GalvanizedSteel",
        color=(0.32, 0.33, 0.35),
        rough=0.42,
        metallic=0.82,
        normal_tex="stone_base_normal.png",
        normal_strength=0.25,
    )
    m["red_enamel"] = make_pbr_mat(
        "Mat_RedEnamelMetal",
        color=(0.68, 0.04, 0.02),
        rough=0.24,
        metallic=0.45,
        coat=0.35,
    )

    # Counter & Props
    m["marble"] = make_pbr_mat(
        "Mat_CarraraMarble",
        color_tex="marble_color.png",
        rough_tex="marble_rough.png",
        normal_tex="marble_normal.png",
        normal_strength=0.25,
        coat=0.35,
        coat_rough=0.08,
        uv_scale=(2.0, 1.0),
    )
    m["glass_display"] = make_pbr_mat(
        "Mat_DisplayGlass",
        color=(0.90, 0.97, 1.0),
        rough=0.03,
        metallic=0.04,
        alpha=0.14,
        ior=1.52,
    )
    m["glass_jar"] = make_pbr_mat(
        "Mat_JarGlass",
        color=(0.92, 0.97, 0.98),
        rough=0.07,
        metallic=0.04,
        alpha=0.34,
        ior=1.52,
    )
    m["rubber"] = make_pbr_mat(
        "Mat_RubberGasket",
        color=(0.025, 0.025, 0.028),
        rough=0.92,
    )
    m["pos_chassis"] = make_pbr_mat(
        "Mat_POSChassis",
        color=(0.04, 0.045, 0.042),
        rough=0.32,
        metallic=0.72,
    )
    m["pos_plastic"] = make_pbr_mat(
        "Mat_POSPlastic",
        color=(0.032, 0.035, 0.034),
        rough=0.42,
        metallic=0.12,
    )
    m["olive_tin"] = make_pbr_mat(
        "Mat_OliveOilTin",
        color=(0.08, 0.24, 0.07),
        rough=0.28,
        metallic=0.68,
        coat=0.25,
    )
    m["cardboard"] = make_pbr_mat(
        "Mat_Cardboard",
        color_tex="cardboard_color.png",
        rough_tex="cardboard_rough.png",
        normal_tex="cardboard_normal.png",
        normal_strength=0.45,
    )
    m["dollar_bill"] = make_pbr_mat(
        "Mat_DollarBill",
        color=(0.24, 0.42, 0.16),
        rough=0.82,
    )
    m["paper_label"] = make_pbr_mat(
        "Mat_PaperLabel",
        color=(0.92, 0.88, 0.80),
        rough=0.85,
    )
    m["parmesan"] = make_pbr_mat(
        "Mat_Parmesan",
        color=(0.92, 0.84, 0.58),
        rough=0.92,
    )
    m["red_pepper_flakes"] = make_pbr_mat(
        "Mat_RedPepperFlakes",
        color=(0.58, 0.07, 0.03),
        rough=0.85,
    )

    # Pizza Food Materials
    m["pizza_crust"] = make_pbr_mat(
        "Mat_PizzaCrust",
        color_tex="pizza_crust_color.png",
        rough_tex="pizza_crust_rough.png",
        normal_tex="pizza_crust_normal.png",
        normal_strength=0.95,
    )
    m["pizza_sauce"] = make_pbr_mat(
        "Mat_PizzaSauce",
        color=(0.52, 0.045, 0.025),
        rough=0.24,
        coat=0.45,
        coat_rough=0.12,
    )
    m["pizza_cheese"] = make_pbr_mat(
        "Mat_PizzaCheese",
        color=(0.96, 0.82, 0.44),
        rough=0.28,
        coat=0.4,
        coat_rough=0.16,
        normal_tex="stone_base_normal.png",
        normal_strength=0.25,
    )
    m["mozzarella"] = make_pbr_mat(
        "Mat_FreshMozzarella",
        color=(0.98, 0.96, 0.89),
        rough=0.22,
        coat=0.45,
        coat_rough=0.14,
    )
    m["pepperoni"] = make_pbr_mat(
        "Mat_Pepperoni",
        color=(0.48, 0.055, 0.038),
        rough=0.26,
        coat=0.5,
        coat_rough=0.14,
    )
    m["basil"] = make_pbr_mat(
        "Mat_BasilLeaf",
        color=(0.06, 0.28, 0.065),
        rough=0.38,
    )

    # Bunting, Garlic, Chili, Chalk, Magnets
    m["bunting_green"] = make_pbr_mat("Mat_BuntingGreen", color=(0.00, 0.34, 0.11), rough=0.88)
    m["bunting_white"] = make_pbr_mat("Mat_BuntingWhite", color=(0.94, 0.92, 0.88), rough=0.88)
    m["bunting_red"] = make_pbr_mat("Mat_BuntingRed", color=(0.68, 0.05, 0.07), rough=0.88)
    m["twine"] = make_pbr_mat("Mat_Twine", color=(0.52, 0.41, 0.26), rough=0.92)
    m["garlic"] = make_pbr_mat("Mat_Garlic", color=(0.92, 0.88, 0.80), rough=0.68)
    m["chili"] = make_pbr_mat("Mat_Chili", color=(0.72, 0.025, 0.015), rough=0.22, coat=0.4)
    m["chalk"] = make_pbr_mat("Mat_Chalk", color=(0.96, 0.96, 0.94), rough=0.95)
    m["felt"] = make_pbr_mat("Mat_Felt", color=(0.12, 0.12, 0.14), rough=0.98)
    m["magnet_red"] = make_pbr_mat("Mat_MagnetRed", color=(0.78, 0.02, 0.06), rough=0.16, coat=0.5)
    m["magnet_yellow"] = make_pbr_mat("Mat_MagnetYellow", color=(0.95, 0.62, 0.02), rough=0.16, coat=0.5)
    m["magnet_cyan"] = make_pbr_mat("Mat_MagnetCyan", color=(0.02, 0.56, 0.78), rough=0.16, coat=0.5)
    m["polaroid_frame"] = make_pbr_mat("Mat_PolaroidFrame", color=(0.96, 0.95, 0.93), rough=0.32)
    m["polaroid_photo"] = make_pbr_mat("Mat_PolaroidPhoto", color=(0.08, 0.16, 0.28), rough=0.25)
    m["leather_mat"] = make_pbr_mat("Mat_LeatherMat", color=(0.10, 0.035, 0.02), rough=0.72)

    # Emissive / Lamp / LED / Dynamic placeholders
    m["edison_bulb"] = make_pbr_mat(
        "Mat_EdisonBulb",
        color=(1.0, 0.86, 0.58),
        rough=0.1,
        emission_color=(1.0, 0.72, 0.32),
        emission_strength=8.0,
    )
    m["pendant_inner"] = make_pbr_mat(
        "Mat_PendantInnerBrass",
        color=(0.88, 0.68, 0.28),
        rough=0.25,
        metallic=0.9,
        emission_color=(1.0, 0.72, 0.32),
        emission_strength=0.4,
    )
    m["led_green"] = make_pbr_mat(
        "Mat_LedGreen",
        color=(0.1, 1.0, 0.4),
        rough=0.15,
        emission_color=(0.0, 1.0, 0.45),
        emission_strength=4.0,
    )
    m["neon_tube_amber"] = make_pbr_mat(
        "Mat_NeonTubeAmber",
        color=(1.0, 0.65, 0.1),
        rough=0.1,
        emission_color=(1.0, 0.55, 0.05),
        emission_strength=6.0,
    )
    m["neon_tube_red"] = make_pbr_mat(
        "Mat_NeonTubeRed",
        color=(1.0, 0.15, 0.25),
        rough=0.1,
        emission_color=(1.0, 0.08, 0.22),
        emission_strength=7.0,
    )
    m["night_backdrop"] = make_pbr_mat(
        "Mat_NightSkyBackdrop",
        color=(0.012, 0.020, 0.042),
        rough=1.0,
        emission_color=(0.012, 0.022, 0.048),
        emission_strength=0.6,
    )

    # Dynamic Texture Target Placeholders (overridden at runtime in Three.js with live CanvasTextures,
    # while still looking great in standalone Blender Cycles renders!)
    m["dyn_chalkboard"] = make_pbr_mat(
        "Mat_Dyn_Chalkboard",
        color=(0.045, 0.068, 0.052),
        rough=0.78,
        normal_tex="stone_base_normal.png",
        normal_strength=0.12,
    )
    m["dyn_fridge_led"] = make_pbr_mat(
        "Mat_Dyn_FridgeLED",
        color=(0.02, 0.06, 0.05),
        rough=0.2,
        emission_color=(0.0, 0.95, 0.75),
        emission_strength=1.4,
    )
    m["dyn_todo_paper"] = make_pbr_mat(
        "Mat_Dyn_TodoPaper",
        color=(0.88, 0.85, 0.78),
        rough=0.92,
    )
    m["dyn_reg_cust"] = make_pbr_mat(
        "Mat_Dyn_RegCustScreen",
        color=(0.03, 0.06, 0.05),
        rough=0.18,
        emission_color=(0.12, 0.75, 0.52),
        emission_strength=0.9,
    )
    m["dyn_reg_cashier"] = make_pbr_mat(
        "Mat_Dyn_RegCashierScreen",
        color=(0.05, 0.09, 0.07),
        rough=0.22,
        emission_color=(0.0, 0.85, 0.55),
        emission_strength=0.35,
    )
    m["dyn_receipt"] = make_pbr_mat(
        "Mat_Dyn_ReceiptPaper",
        color=(0.94, 0.93, 0.89),
        rough=0.75,
    )
    m["dyn_storefront"] = make_pbr_mat(
        "Mat_Dyn_StorefrontGlass",
        color=(0.86, 0.92, 0.98),
        rough=0.06,
        metallic=0.1,
        alpha=0.18,
        ior=1.52,
    )
    m["dyn_neon_face"] = make_pbr_mat(
        "Mat_Dyn_NeonFace",
        color=(0.02, 0.02, 0.03),
        rough=0.25,
        emission_color=(1.0, 0.14, 0.28),
        emission_strength=2.2,
    )
    m["dyn_codex"] = make_pbr_mat(
        "Mat_Dyn_CodexParchment",
        color=(0.88, 0.76, 0.55),
        rough=0.65,
        emission_color=(1.0, 0.82, 0.52),
        emission_strength=0.45,
    )
    m["dyn_art_jellyfin"] = make_pbr_mat(
        "Mat_Dyn_ArtJellyfin",
        color=(0.04, 0.10, 0.24),
        rough=0.45,
        emission_color=(0.15, 0.55, 0.85),
        emission_strength=0.35,
    )
    m["dyn_art_jellyseerr"] = make_pbr_mat(
        "Mat_Dyn_ArtJellyseerr",
        color=(0.86, 0.80, 0.68),
        rough=0.48,
        emission_color=(0.65, 0.45, 0.75),
        emission_strength=0.25,
    )
    m["dyn_art_tools"] = make_pbr_mat(
        "Mat_Dyn_ArtTools",
        color=(0.05, 0.10, 0.12),
        rough=0.45,
        emission_color=(0.10, 0.72, 0.48),
        emission_strength=0.35,
    )

    # Status indicator bulbs on right wall sconces (unique materials per bookmark)
    for key in ("jellyfin", "jellyseerr", "tools"):
        m[f"sconce_bulb_{key}"] = make_pbr_mat(
            f"Mat_SconceBulb_{key}",
            color=(0.35, 1.0, 0.58),
            rough=0.14,
            emission_color=(0.0, 1.0, 0.4),
            emission_strength=3.0,
        )
        m[f"sconce_halo_{key}"] = make_pbr_mat(
            f"Mat_SconceHalo_{key}",
            color=(0.0, 1.0, 0.4),
            rough=0.5,
            alpha=0.28,
            emission_color=(0.0, 1.0, 0.4),
            emission_strength=1.5,
        )

    return m
