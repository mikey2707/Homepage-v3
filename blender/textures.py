"""
High-resolution procedural PBR texture generator for Mikey's Pizzeria.
Generates physically plausible Albedo (BaseColor), Roughness, and Normal maps
using numpy + Pillow so both Blender Cycles and Three.js glTF 2.0 look realistic.
"""

import os
import math
import numpy as np
from PIL import Image, ImageFilter

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Fast tileable procedural noise & normal-map helpers
# ---------------------------------------------------------------------------

def tileable_value_noise(h: int, w: int, grid_y: int, grid_x: int, seed: int = 0) -> np.ndarray:
    """Smooth tileable bilinear/quintic value noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    grid = rng.random((grid_y, grid_x), dtype=np.float32)

    ys = np.linspace(0, grid_y, h, endpoint=False, dtype=np.float32)
    xs = np.linspace(0, grid_x, w, endpoint=False, dtype=np.float32)

    y0 = np.floor(ys).astype(np.int32) % grid_y
    x0 = np.floor(xs).astype(np.int32) % grid_x
    y1 = (y0 + 1) % grid_y
    x1 = (x0 + 1) % grid_x

    fy = ys - np.floor(ys)
    fx = xs - np.floor(xs)
    # Quintic smoothstep
    fy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10)

    c00 = grid[y0[:, None], x0[None, :]]
    c10 = grid[y0[:, None], x1[None, :]]
    c01 = grid[y1[:, None], x0[None, :]]
    c11 = grid[y1[:, None], x1[None, :]]

    top = c00 * (1.0 - fx[None, :]) + c10 * fx[None, :]
    bot = c01 * (1.0 - fx[None, :]) + c11 * fx[None, :]
    return top * (1.0 - fy[:, None]) + bot * fy[:, None]


def tileable_fbm(h: int, w: int, base_y: int, base_x: int, octaves: int = 4, seed: int = 0) -> np.ndarray:
    """Multi-octave tileable fractal Brownian motion in [0, 1]."""
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for i in range(octaves):
        gy = min(h, base_y * (2 ** i))
        gx = min(w, base_x * (2 ** i))
        acc += amp * tileable_value_noise(h, w, gy, gx, seed + i * 97)
        norm += amp
        amp *= 0.5
    return acc / norm


def height_to_normal(height: np.ndarray, strength: float = 3.0) -> np.ndarray:
    """Convert a [0,1] heightmap (tileable) into an OpenGL tangent-space normal map (uint8 RGB)."""
    # Wrap-around Sobel derivatives
    dx = (
        np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    ) * 0.5 * strength
    dy = (
        np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    ) * 0.5 * strength

    # Note: image row 0 is top (V=1 in OpenGL), so +dy is -V => invert Y for OpenGL normal
    nx = -dx
    ny = dy
    nz = np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx /= length
    ny /= length
    nz /= length

    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_rgb(arr: np.ndarray, name: str) -> str:
    path = os.path.join(TEX_DIR, name)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(path, optimize=True)
    return path


def save_gray(arr: np.ndarray, name: str) -> str:
    path = os.path.join(TEX_DIR, name)
    Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="L").save(path, optimize=True)
    return path


# ---------------------------------------------------------------------------
# 1. Checkered Pizzeria Marble/Slate Tile Floor
# ---------------------------------------------------------------------------

def gen_checkered_floor(size: int = 1024):
    tiles = 4  # 4x4 tiles per repeat -> tiled 4x across 16m => 1m per 2 tiles (0.5m tiles)
    cell = size // tiles
    y, x = np.mgrid[0:size, 0:size]
    ty = (y // cell)
    tx = (x // cell)
    ly = (y % cell) / float(cell)
    lx = (x % cell) / float(cell)

    is_cream = ((tx + ty) % 2 == 0)

    # Grout & subtle chamfered tile edge
    edge_dist = np.minimum(np.minimum(lx, 1.0 - lx), np.minimum(ly, 1.0 - ly))
    grout_w = 0.022
    bevel_w = 0.048
    grout_mask = edge_dist < grout_w
    tile_h = np.clip((edge_dist - grout_w) / (bevel_w - grout_w), 0.0, 1.0)
    tile_h = tile_h * tile_h * (3.0 - 2.0 * tile_h)

    # Subtle marble & slate veining
    n1 = tileable_fbm(size, size, 6, 6, 4, seed=11)
    n2 = tileable_fbm(size, size, 12, 12, 4, seed=23)
    vein = np.abs(np.sin((x / size * 6.0 + y / size * 4.0 + n1 * 4.0) * math.pi))
    vein = np.power(vein, 0.35)

    # Slight per-tile tonal variation
    rng = np.random.default_rng(101)
    tile_var = rng.uniform(-0.035, 0.035, (tiles, tiles))[ty, tx]

    # Cream honed marble tile
    cream_r = 238 - (1.0 - vein) * 26 + tile_var * 120 + (n2 - 0.5) * 10
    cream_g = 228 - (1.0 - vein) * 28 + tile_var * 115 + (n2 - 0.5) * 10
    cream_b = 212 - (1.0 - vein) * 30 + tile_var * 105 + (n2 - 0.5) * 10

    # Deep charcoal honed slate tile
    dark_r = 34 + (1.0 - vein) * 14 + tile_var * 60 + (n2 - 0.5) * 8
    dark_g = 32 + (1.0 - vein) * 14 + tile_var * 60 + (n2 - 0.5) * 8
    dark_b = 31 + (1.0 - vein) * 15 + tile_var * 60 + (n2 - 0.5) * 8

    r = np.where(is_cream, cream_r, dark_r)
    g = np.where(is_cream, cream_g, dark_g)
    b = np.where(is_cream, cream_b, dark_b)

    # Grout color (warm dusty dark mortar)
    grout_noise = (n2 - 0.5) * 14
    r = np.where(grout_mask, 52 + grout_noise, r)
    g = np.where(grout_mask, 48 + grout_noise, g)
    b = np.where(grout_mask, 44 + grout_noise, b)

    # Subtle grime/wear AO in tile bevel edges
    ao = 0.85 + 0.15 * tile_h
    albedo = np.stack([r * ao, g * ao, b * ao], axis=-1)

    # Roughness: polished/satin tiles (0.18-0.30) with subtle foot-traffic micro-scuffing, matte grout (0.88)
    rough = np.where(is_cream, 0.22 + (n1 - 0.5) * 0.10, 0.26 + (n1 - 0.5) * 0.12)
    rough = np.where(grout_mask, 0.88, np.clip(rough, 0.14, 0.45))

    # Height for normal map
    height = tile_h * 0.85 + n2 * 0.06
    height = np.where(grout_mask, 0.05 + n2 * 0.08, height)

    return {
        "color": save_rgb(albedo, "floor_color.png"),
        "rough": save_gray(rough, "floor_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=4.5), "floor_normal.png"),
    }


# ---------------------------------------------------------------------------
# 2. Rustic NYC / Neapolitan Red Brick Wall
# ---------------------------------------------------------------------------

def gen_brick_wall(size: int = 1024):
    rows = 16
    cols = 8
    bh = size / rows
    bw = size / cols

    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    row_i = np.floor(y / bh).astype(np.int32)
    x_off = (row_i % 2) * (bw * 0.5)
    x_shifted = (x + x_off) % size
    col_i = np.floor(x_shifted / bw).astype(np.int32)

    ly = (y % bh) / bh
    lx = (x_shifted % bw) / bw

    # Wavy hand-laid brick irregularity
    warp_n = tileable_fbm(size, size, 16, 16, 3, seed=31)
    edge_y = np.minimum(ly, 1.0 - ly) + (warp_n - 0.5) * 0.045
    edge_x = np.minimum(lx, 1.0 - lx) + (warp_n - 0.5) * 0.025

    mortar_y = 0.10
    mortar_x = 0.055
    is_mortar = (edge_y < mortar_y) | (edge_x < mortar_x)

    # Rounded weathered brick edge profile
    by = np.clip((edge_y - mortar_y) / 0.12, 0.0, 1.0)
    bx = np.clip((edge_x - mortar_x) / 0.06, 0.0, 1.0)
    brick_profile = np.minimum(by, bx)
    brick_profile = np.sqrt(brick_profile)

    # Per-brick color & kiln variation (terracotta, deep crimson, burnt sienna, occasional dark clinker brick)
    rng = np.random.default_rng(202)
    b_r = rng.uniform(128, 178, (rows, cols))
    b_g = rng.uniform(48, 76, (rows, cols))
    b_b = rng.uniform(34, 54, (rows, cols))
    # 12% darker kiln-fired bricks for realism
    clinker = rng.random((rows, cols)) < 0.14
    b_r = np.where(clinker, b_r * 0.65, b_r)
    b_g = np.where(clinker, b_g * 0.65, b_g)
    b_b = np.where(clinker, b_b * 0.68, b_b)

    idx_r = row_i % rows
    idx_c = col_i % cols

    fine = tileable_fbm(size, size, 24, 24, 4, seed=41)
    macro = tileable_fbm(size, size, 4, 4, 3, seed=47)
    pitting = tileable_fbm(size, size, 64, 64, 2, seed=53)

    # Efflorescence / lime dust streaks
    dust = np.clip((macro - 0.62) * 1.4, 0.0, 0.35)

    r = b_r[idx_r, idx_c] * (0.85 + 0.30 * fine) + dust * 95
    g = b_g[idx_r, idx_c] * (0.85 + 0.30 * fine) + dust * 88
    b = b_b[idx_r, idx_c] * (0.85 + 0.30 * fine) + dust * 78

    # Mortar: aged sandy grey-brown lime mortar
    m_base = 88 + (fine - 0.5) * 34 + (macro - 0.5) * 20
    r = np.where(is_mortar, m_base * 1.04, r)
    g = np.where(is_mortar, m_base * 0.94, g)
    b = np.where(is_mortar, m_base * 0.84, b)

    # Mortar recess AO
    ao = np.where(is_mortar, 0.72, 0.82 + 0.18 * brick_profile)
    albedo = np.stack([r * ao, g * ao, b * ao], axis=-1)

    # Heightmap
    height = np.where(is_mortar, 0.18 + fine * 0.12, 0.38 + brick_profile * 0.45 + (fine - 0.5) * 0.14 - (pitting < 0.25) * 0.08)
    rough = np.where(is_mortar, 0.95, np.clip(0.76 + (fine - 0.5) * 0.18, 0.62, 0.94))

    return {
        "color": save_rgb(albedo, "brick_color.png"),
        "rough": save_gray(rough, "brick_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=7.5), "brick_normal.png"),
    }


# ---------------------------------------------------------------------------
# 3. Dark Walnut Wood (Wainscoting, Counter, Beams, Frames)
# ---------------------------------------------------------------------------

def gen_walnut_wood(size: int = 1024, planks: bool = False, prefix: str = "walnut"):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    # Stretched grain along X
    n_warp = tileable_fbm(size, size, 4, 16, 4, seed=61 if not planks else 67)
    n_fine = tileable_fbm(size, size, 8, 64, 3, seed=71)

    ring_coord = (y / size * 18.0) + n_warp * 5.2
    grain = 0.5 + 0.5 * np.sin(ring_coord * math.pi * 2.0)
    grain = np.power(grain, 0.6) * 0.65 + n_fine * 0.35

    if planks:
        # 8 horizontal wood planks for ceiling
        num_p = 8
        ph = size / num_p
        pi = (y // ph).astype(np.int32)
        ly = (y % ph) / ph
        rng = np.random.default_rng(77)
        p_tone = rng.uniform(0.82, 1.15, num_p)[pi % num_p]
        seam = np.minimum(ly, 1.0 - ly) < 0.018
        seam_ao = np.where(seam, 0.35, np.clip(np.minimum(ly, 1.0 - ly) / 0.06, 0.65, 1.0))
        r = (36 + grain * 32) * p_tone * seam_ao
        g = (22 + grain * 19) * p_tone * seam_ao
        b = (14 + grain * 12) * p_tone * seam_ao
        height = np.where(seam, 0.05, 0.5 + grain * 0.25 + (n_fine - 0.5) * 0.12)
        rough = np.where(seam, 0.92, np.clip(0.58 + (1.0 - grain) * 0.20, 0.45, 0.85))
    else:
        r = 46 + grain * 44
        g = 25 + grain * 26
        b = 14 + grain * 14
        height = 0.4 + grain * 0.35 + (n_fine - 0.5) * 0.15
        rough = np.clip(0.36 + (1.0 - grain) * 0.22, 0.26, 0.65)

    albedo = np.stack([r, g, b], axis=-1)
    return {
        "color": save_rgb(albedo, f"{prefix}_color.png"),
        "rough": save_gray(rough, f"{prefix}_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=3.0 if not planks else 4.5), f"{prefix}_normal.png"),
    }


# ---------------------------------------------------------------------------
# 4. Artisanal Neapolitan Oven Mosaic Dome Tiles (with realistic soot gradient)
# ---------------------------------------------------------------------------

def gen_oven_mosaic(size: int = 1024):
    rows = 28
    cols = 36
    th = size / rows
    tw = size / cols

    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    row_i = np.floor(y / th).astype(np.int32)
    x_off = (row_i % 2) * (tw * 0.5)
    x_s = (x + x_off) % size
    col_i = np.floor(x_s / tw).astype(np.int32)

    ly = (y % th) / th
    lx = (x_s % tw) / tw

    grout = (np.minimum(ly, 1.0 - ly) < 0.085) | (np.minimum(lx, 1.0 - lx) < 0.075)
    bevel = np.minimum(
        np.clip((np.minimum(ly, 1.0 - ly) - 0.085) / 0.12, 0.0, 1.0),
        np.clip((np.minimum(lx, 1.0 - lx) - 0.075) / 0.10, 0.0, 1.0),
    )

    rng = np.random.default_rng(303)
    # Rich glazed terracotta, burnt ochre, copper-red mosaic ceramic tiles
    palette = np.array([
        [168, 56, 30],
        [142, 42, 24],
        [188, 74, 34],
        [124, 36, 22],
        [156, 66, 36],
        [102, 32, 20],
    ], dtype=np.float32)
    pick = rng.integers(0, len(palette), (rows, cols))
    tile_col = palette[pick[row_i % rows, col_i % cols]]

    fine = tileable_fbm(size, size, 16, 16, 4, seed=81)
    # Natural subtle darkening at very top (V=1 -> y=0) near copper flue and near bottom lip
    v_norm = y / float(size)
    top_soot = np.exp(-((v_norm) / 0.16) ** 2) * 0.35
    shade_var = (0.88 + 0.24 * fine) * (1.0 - top_soot)

    r = tile_col[:, :, 0] * shade_var
    g = tile_col[:, :, 1] * shade_var
    b = tile_col[:, :, 2] * shade_var

    # Warm sandy grout
    gm = (68 + fine * 22) * (1.0 - top_soot * 0.7)
    r = np.where(grout, gm * 1.05, r)
    g = np.where(grout, gm * 0.90, g)
    b = np.where(grout, gm * 0.78, b)

    height = np.where(grout, 0.15 + fine * 0.05, 0.45 + bevel * 0.40 + (fine - 0.5) * 0.08)
    # Glazed artisanal ceramic mosaic tiles have glossy sheen (0.24-0.38), matte grout (0.90)
    rough = np.where(grout, 0.90, np.clip(0.28 + (fine - 0.5) * 0.14 + top_soot * 0.35, 0.18, 0.75))

    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "oven_mosaic_color.png"),
        "rough": save_gray(rough, "oven_mosaic_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=6.5), "oven_mosaic_normal.png"),
    }


# ---------------------------------------------------------------------------
# 5. Carrara White Marble (Countertop & Hearth)
# ---------------------------------------------------------------------------

def gen_carrara_marble(size: int = 1024):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    n1 = tileable_fbm(size, size, 4, 4, 5, seed=91)
    n2 = tileable_fbm(size, size, 8, 8, 4, seed=97)
    n3 = tileable_fbm(size, size, 16, 16, 3, seed=103)

    # Flowing diagonal marble veins using domain warping
    phase1 = (x / size * 2.5 + y / size * 1.6 + n1 * 2.8) * math.pi * 2.0
    vein1 = np.power(1.0 - np.abs(np.sin(phase1)), 7.0)

    phase2 = (x / size * 5.0 - y / size * 3.0 + n2 * 3.4) * math.pi * 2.0
    vein2 = np.power(1.0 - np.abs(np.sin(phase2)), 11.0)

    cloud = (n1 - 0.5) * 16.0 + (n3 - 0.5) * 6.0
    vein_strength = np.clip(vein1 * 0.65 + vein2 * 0.45, 0.0, 1.0)

    r = 242 + cloud - vein_strength * 88
    g = 240 + cloud - vein_strength * 86
    b = 236 + cloud - vein_strength * 78

    albedo = np.stack([r, g, b], axis=-1)
    # Polished marble: glossy with slightly softer veins
    rough = np.clip(0.11 + vein_strength * 0.08 + (n3 - 0.5) * 0.04, 0.07, 0.24)
    height = 0.5 - vein_strength * 0.08 + (n3 - 0.5) * 0.03

    return {
        "color": save_rgb(albedo, "marble_color.png"),
        "rough": save_gray(rough, "marble_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=1.2), "marble_normal.png"),
    }


# ---------------------------------------------------------------------------
# 6. Brushed Commercial Stainless Steel (Fridge, Peel, Risers)
# ---------------------------------------------------------------------------

def gen_brushed_steel(size: int = 512):
    # Fine horizontal brushed streaks
    streaks = tileable_fbm(size, size, 64, 4, 4, seed=111)
    fine_grain = tileable_value_noise(size, size, size // 2, 16, seed=117)
    brushed = streaks * 0.65 + fine_grain * 0.35

    base = 198 + (brushed - 0.5) * 26
    albedo = np.stack([base * 0.99, base * 1.00, base * 1.02], axis=-1)
    rough = np.clip(0.28 + (brushed - 0.5) * 0.14, 0.18, 0.42)
    height = brushed

    return {
        "color": save_rgb(albedo, "stainless_color.png"),
        "rough": save_gray(rough, "stainless_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=1.5), "stainless_normal.png"),
    }


# ---------------------------------------------------------------------------
# 7. Tuscan Stone / Lime Plaster (Oven Pedestal Base & Arch Jambs)
# ---------------------------------------------------------------------------

def gen_stone_plaster(size: int = 512, tint=(105, 92, 80), prefix="stone_base"):
    n1 = tileable_fbm(size, size, 6, 6, 5, seed=121 if prefix == "stone_base" else 131)
    n2 = tileable_fbm(size, size, 24, 24, 3, seed=127)
    r = tint[0] * (0.80 + 0.40 * n1) + (n2 - 0.5) * 14
    g = tint[1] * (0.80 + 0.40 * n1) + (n2 - 0.5) * 12
    b = tint[2] * (0.80 + 0.40 * n1) + (n2 - 0.5) * 10

    rough = np.clip(0.74 + (n2 - 0.5) * 0.20, 0.55, 0.95)
    height = n1 * 0.6 + n2 * 0.4
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), f"{prefix}_color.png"),
        "rough": save_gray(rough, f"{prefix}_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=4.0), f"{prefix}_normal.png"),
    }


# ---------------------------------------------------------------------------
# 8. Biscotto di Sorrento Oven Floor & Refractory Firebrick Arch
# ---------------------------------------------------------------------------

def gen_biscotto_floor(size: int = 512):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    cx = cy = size * 0.5
    dx = (x - cx) / (size * 0.5)
    dy = (y - cy) / (size * 0.5)
    rad = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)

    n1 = tileable_fbm(size, size, 8, 8, 4, seed=141)
    n2 = tileable_fbm(size, size, 32, 32, 3, seed=149)

    # Radial clay tile seams
    ring_seam = np.abs((rad * 4.0) % 1.0 - 0.5) > 0.475
    spoke_seam = (np.abs(((ang / math.pi * 4.0) % 1.0) - 0.5) > 0.48) & (rad > 0.22)
    seam = ring_seam | spoke_seam

    # Center scorch & ash glow where fire burns
    scorch = np.exp(-((rad / 0.52) ** 2)) * 0.72

    r = (162 + (n1 - 0.5) * 32) * (1.0 - scorch) + scorch * 38
    g = (92 + (n1 - 0.5) * 24) * (1.0 - scorch) + scorch * 26
    b = (62 + (n1 - 0.5) * 18) * (1.0 - scorch) + scorch * 22

    # Flour dust near the front (dy > 0.3)
    flour = np.clip((dy - 0.2) * 1.4, 0.0, 1.0) * np.clip((n2 - 0.55) * 3.0, 0.0, 0.45)
    r = r * (1.0 - flour) + 235 * flour
    g = g * (1.0 - flour) + 226 * flour
    b = b * (1.0 - flour) + 210 * flour

    r = np.where(seam, r * 0.55, r)
    g = np.where(seam, g * 0.55, g)
    b = np.where(seam, b * 0.55, b)

    height = np.where(seam, 0.2, 0.6 + n1 * 0.25 + n2 * 0.15)
    rough = np.clip(0.84 + (n2 - 0.5) * 0.14, 0.70, 0.96)
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "biscotto_color.png"),
        "rough": save_gray(rough, "biscotto_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=4.0), "biscotto_normal.png"),
    }


def gen_firebrick(size: int = 512):
    n1 = tileable_fbm(size, size, 8, 8, 4, seed=157)
    n2 = tileable_fbm(size, size, 32, 32, 3, seed=163)
    y, _ = np.mgrid[0:size, 0:size].astype(np.float32)
    soot = np.clip(1.0 - (y / size) * 2.4, 0.0, 0.45) * (0.6 + 0.4 * n1)
    r = (168 + (n1 - 0.5) * 44) * (1.0 - soot) + 18 * soot
    g = (72 + (n1 - 0.5) * 26) * (1.0 - soot) + 14 * soot
    b = (44 + (n1 - 0.5) * 18) * (1.0 - soot) + 12 * soot
    height = n1 * 0.55 + n2 * 0.45
    rough = np.clip(0.80 + (n2 - 0.5) * 0.18, 0.65, 0.96)
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "firebrick_color.png"),
        "rough": save_gray(rough, "firebrick_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=5.0), "firebrick_normal.png"),
    }


# ---------------------------------------------------------------------------
# 9. Oak Firewood Bark & End-Grain Growth Rings
# ---------------------------------------------------------------------------

def gen_oak_bark(size: int = 512):
    # Vertical furrowed oak bark
    furrows = tileable_fbm(size, size, 4, 28, 4, seed=173)
    cracks = np.power(furrows, 1.5)
    fine = tileable_fbm(size, size, 16, 64, 3, seed=179)

    r = 56 + cracks * 46 + (fine - 0.5) * 14
    g = 38 + cracks * 32 + (fine - 0.5) * 10
    b = 25 + cracks * 20 + (fine - 0.5) * 8
    height = cracks * 0.75 + fine * 0.25
    rough = np.clip(0.86 + (1.0 - cracks) * 0.12, 0.75, 0.98)
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "oak_bark_color.png"),
        "rough": save_gray(rough, "oak_bark_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=6.5), "oak_bark_normal.png"),
    }


def gen_oak_endgrain(size: int = 256):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    dx = (x - size * 0.5) / (size * 0.5)
    dy = (y - size * 0.5) / (size * 0.5)
    rad = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)

    n = tileable_fbm(size, size, 8, 8, 3, seed=181)
    rings = 0.5 + 0.5 * np.sin((rad * 14.0 + n * 0.6) * math.pi * 2.0)
    # Radial seasoning cracks
    crack = (np.abs(np.sin(ang * 2.5 + 0.4)) < 0.045) & (rad < 0.85) & (rad > 0.08)

    bark_rim = rad > 0.88
    r = 188 + rings * 30 - (1.0 - rad) * 18
    g = 148 + rings * 24 - (1.0 - rad) * 18
    b = 98 + rings * 16 - (1.0 - rad) * 14

    r = np.where(bark_rim, 58, np.where(crack, 42, r))
    g = np.where(bark_rim, 38, np.where(crack, 28, g))
    b = np.where(bark_rim, 24, np.where(crack, 18, b))

    height = np.where(crack, 0.1, 0.5 + rings * 0.18 + (n - 0.5) * 0.15)
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "oak_end_color.png"),
        "normal": save_rgb(height_to_normal(height, strength=3.0), "oak_end_normal.png"),
    }


# ---------------------------------------------------------------------------
# 10. Hammered / Burnished Copper (Oven Flue Hood)
# ---------------------------------------------------------------------------

def gen_hammered_copper(size: int = 512):
    n1 = tileable_fbm(size, size, 12, 12, 4, seed=191)
    dimples = tileable_value_noise(size, size, 24, 24, seed=197)
    # Warm aged copper with subtle patina variation
    r = 196 + (n1 - 0.5) * 32
    g = 114 + (n1 - 0.5) * 24
    b = 76 + (n1 - 0.5) * 18
    rough = np.clip(0.24 + (n1 - 0.5) * 0.14, 0.16, 0.42)
    height = dimples * 0.55 + n1 * 0.45
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "copper_color.png"),
        "rough": save_gray(rough, "copper_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=2.2), "copper_normal.png"),
    }


# ---------------------------------------------------------------------------
# 11. Kraft Cardboard (Pizza Takeout Boxes)
# ---------------------------------------------------------------------------

def gen_cardboard(size: int = 512):
    n1 = tileable_fbm(size, size, 16, 16, 4, seed=211)
    y, _ = np.mgrid[0:size, 0:size].astype(np.float32)
    flute = 0.5 + 0.5 * np.sin(y / size * 48.0 * math.pi * 2.0)
    r = 196 + (n1 - 0.5) * 22 + (flute - 0.5) * 6
    g = 158 + (n1 - 0.5) * 18 + (flute - 0.5) * 5
    b = 104 + (n1 - 0.5) * 14 + (flute - 0.5) * 4
    height = n1 * 0.7 + flute * 0.3
    rough = np.clip(0.84 + (n1 - 0.5) * 0.12, 0.72, 0.96)
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "cardboard_color.png"),
        "rough": save_gray(rough, "cardboard_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=1.8), "cardboard_normal.png"),
    }


# ---------------------------------------------------------------------------
# 12. Pizza Crust / Baked Dough (Charred Neapolitan Leopard Spotting)
# ---------------------------------------------------------------------------

def gen_pizza_crust(size: int = 512):
    n1 = tileable_fbm(size, size, 8, 8, 4, seed=223)
    n2 = tileable_fbm(size, size, 24, 24, 3, seed=227)
    # Leopard blistering spots
    blister = np.clip((n2 - 0.67) * 5.0, 0.0, 1.0)
    r = (218 + (n1 - 0.5) * 34) * (1.0 - blister * 0.78) + 28 * blister
    g = (152 + (n1 - 0.5) * 32) * (1.0 - blister * 0.82) + 18 * blister
    b = (84 + (n1 - 0.5) * 24) * (1.0 - blister * 0.85) + 12 * blister
    height = n1 * 0.5 + n2 * 0.5
    rough = np.clip(0.72 + (1.0 - blister) * 0.10, 0.55, 0.90)
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "pizza_crust_color.png"),
        "rough": save_gray(rough, "pizza_crust_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=4.2), "pizza_crust_normal.png"),
    }


# ---------------------------------------------------------------------------
# 13. Exterior Night Street Textures (Asphalt, Sidewalk, Brownstone, Moon)
# ---------------------------------------------------------------------------

def gen_asphalt_road(size: int = 1024):
    """Realistic dark moonlit asphalt with fine aggregate, subtle damp sheen, and double yellow road lines."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    n1 = tileable_fbm(size, size, 8, 8, 4, seed=311)
    n2 = tileable_fbm(size, size, 48, 48, 3, seed=317)
    grit = tileable_value_noise(size, size, 256, 256, seed=331)

    base = 24 + n1 * 18 + (n2 - 0.5) * 14 + (grit - 0.5) * 12
    r = base * 1.00
    g = base * 1.01
    b = base * 1.05

    # Road runs along X (U); V runs across road width (0=near curb, 1=far curb)
    v = y / float(size)
    # Double yellow center lines near v = 0.5
    yellow_line = (np.abs(v - 0.482) < 0.009) | (np.abs(v - 0.518) < 0.009)
    # White edge lines near curbs
    white_edge = (np.abs(v - 0.06) < 0.008) | (np.abs(v - 0.94) < 0.008)
    # Subtle wear/fade on painted road lines
    paint_wear = np.clip(0.70 + (n2 - 0.3) * 0.65, 0.35, 1.0)

    r = np.where(yellow_line, r * (1.0 - paint_wear) + 205 * paint_wear, r)
    g = np.where(yellow_line, g * (1.0 - paint_wear) + 158 * paint_wear, g)
    b = np.where(yellow_line, b * (1.0 - paint_wear) + 34 * paint_wear, b)

    r = np.where(white_edge, r * (1.0 - paint_wear * 0.85) + 195 * paint_wear * 0.85, r)
    g = np.where(white_edge, g * (1.0 - paint_wear * 0.85) + 195 * paint_wear * 0.85, g)
    b = np.where(white_edge, b * (1.0 - paint_wear * 0.85) + 190 * paint_wear * 0.85, b)

    # Subtle moonlit damp patches in asphalt roughness (0.35 damp -> 0.82 dry)
    damp = np.clip((n1 - 0.42) * 2.2, 0.0, 1.0)
    rough = np.clip(0.82 - damp * 0.44 + (grit - 0.5) * 0.10, 0.30, 0.92)
    height = n2 * 0.55 + grit * 0.45

    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "asphalt_color.png"),
        "rough": save_gray(rough, "asphalt_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=4.5), "asphalt_normal.png"),
    }


def gen_sidewalk_concrete(size: int = 512):
    """Concrete sidewalk slabs with realistic expansion joints and subtle grit."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    n1 = tileable_fbm(size, size, 6, 6, 4, seed=347)
    n2 = tileable_fbm(size, size, 28, 28, 3, seed=353)

    # 2x2 concrete sidewalk slab grid per tile
    lx = (x / (size / 2.0)) % 1.0
    ly = (y / (size / 2.0)) % 1.0
    seam = (np.minimum(lx, 1.0 - lx) < 0.018) | (np.minimum(ly, 1.0 - ly) < 0.018)

    base = 76 + (n1 - 0.5) * 26 + (n2 - 0.5) * 14
    r = np.where(seam, base * 0.45, base * 1.02)
    g = np.where(seam, base * 0.45, base * 1.00)
    b = np.where(seam, base * 0.45, base * 0.96)
    rough = np.where(seam, 0.95, np.clip(0.76 + (n1 - 0.5) * 0.18, 0.58, 0.92))
    height = np.where(seam, 0.12, 0.60 + n2 * 0.25 + n1 * 0.15)
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "sidewalk_color.png"),
        "rough": save_gray(rough, "sidewalk_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=4.5), "sidewalk_normal.png"),
    }


def gen_brownstone_masonry(size: int = 512, tint=(118, 86, 68), prefix="brownstone"):
    """Cut ashlar brownstone / limestone townhouse blocks for exterior buildings."""
    rows, cols = 10, 5
    bh, bw = size / rows, size / cols
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    ri = np.floor(y / bh).astype(np.int32)
    xs = (x + (ri % 2) * (bw * 0.5)) % size
    ci = np.floor(xs / bw).astype(np.int32)
    ly = (y % bh) / bh
    lx = (xs % bw) / bw

    mortar = (np.minimum(ly, 1.0 - ly) < 0.055) | (np.minimum(lx, 1.0 - lx) < 0.030)
    n1 = tileable_fbm(size, size, 8, 8, 4, seed=367 if prefix == "brownstone" else 379)
    n2 = tileable_fbm(size, size, 32, 32, 3, seed=373)

    rng = np.random.default_rng(383 if prefix == "brownstone" else 389)
    var = rng.uniform(0.86, 1.14, (rows, cols))[ri % rows, ci % cols]

    r = tint[0] * var * (0.85 + 0.30 * n1)
    g = tint[1] * var * (0.85 + 0.30 * n1)
    b = tint[2] * var * (0.85 + 0.30 * n1)

    r = np.where(mortar, tint[0] * 0.48, r)
    g = np.where(mortar, tint[1] * 0.48, g)
    b = np.where(mortar, tint[2] * 0.48, b)

    height = np.where(mortar, 0.18, 0.58 + n2 * 0.28 + n1 * 0.14)
    rough = np.where(mortar, 0.94, np.clip(0.76 + (n2 - 0.5) * 0.16, 0.62, 0.92))
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), f"{prefix}_color.png"),
        "rough": save_gray(rough, f"{prefix}_rough.png"),
        "normal": save_rgb(height_to_normal(height, strength=5.5), f"{prefix}_normal.png"),
    }


def gen_full_moon(size: int = 512):
    """Realistic lunar surface with dark basalt maria, bright highlands, and crater rings."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    n_macro = tileable_fbm(size, size, 4, 4, 5, seed=401)
    n_mid = tileable_fbm(size, size, 12, 12, 4, seed=409)
    n_fine = tileable_fbm(size, size, 32, 32, 3, seed=419)

    # Maria (dark lunar seas)
    maria = np.clip((n_macro - 0.46) * 3.2, 0.0, 1.0)
    lum = 228 - maria * 82 + (n_mid - 0.5) * 36 + (n_fine - 0.5) * 18

    # Subtle crater rims
    rng = np.random.default_rng(421)
    for _ in range(18):
        cx = rng.uniform(0.1, 0.9) * size
        cy = rng.uniform(0.1, 0.9) * size
        cr = rng.uniform(10.0, 42.0)
        dist = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
        rim = np.exp(-((dist - cr) / (cr * 0.18)) ** 2) * 22.0
        bowl = np.where(dist < cr, -14.0 * (1.0 - (dist / cr) ** 2), 0.0)
        lum = lum + rim + bowl

    r = np.clip(lum * 1.02, 70, 255)
    g = np.clip(lum * 1.00, 70, 255)
    b = np.clip(lum * 0.95, 65, 245)
    return {
        "color": save_rgb(np.stack([r, g, b], axis=-1), "moon_color.png"),
    }


def generate_all_textures() -> dict:
    print("Generating procedural PBR textures into", TEX_DIR)
    mats = {
        "floor": gen_checkered_floor(1024),
        "brick": gen_brick_wall(1024),
        "walnut": gen_walnut_wood(1024, planks=False, prefix="walnut"),
        "ceiling": gen_walnut_wood(1024, planks=True, prefix="ceiling"),
        "oven_mosaic": gen_oven_mosaic(1024),
        "marble": gen_carrara_marble(1024),
        "stainless": gen_brushed_steel(512),
        "stone_base": gen_stone_plaster(512, tint=(86, 76, 68), prefix="stone_base"),
        "stone_trim": gen_stone_plaster(512, tint=(154, 134, 114), prefix="stone_trim"),
        "biscotto": gen_biscotto_floor(512),
        "firebrick": gen_firebrick(512),
        "oak_bark": gen_oak_bark(512),
        "oak_end": gen_oak_endgrain(256),
        "copper": gen_hammered_copper(512),
        "cardboard": gen_cardboard(512),
        "pizza_crust": gen_pizza_crust(512),
    }
    print("Generated", len(mats), "PBR texture sets.")
    return mats


if __name__ == "__main__":
    generate_all_textures()
