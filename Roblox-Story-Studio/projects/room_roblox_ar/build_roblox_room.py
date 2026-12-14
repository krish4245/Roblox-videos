"""Build the 1:1 perspective-matched 3D Roblox apartment room in Blender 5.3 Eevee using
camera_calib.json + camera_track.json, complete with ShaderNodeHoldout occlusion proxies,
pop-in overshoot scale animation, spinning ceiling fan, and screen-space target metadata.

Usage:
  blender -b -P build_roblox_room.py -- --verify-clay
  blender -b -P build_roblox_room.py -- --render-full
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

PROJ_DIR = Path(__file__).resolve().parent
CALIB_JSON = PROJ_DIR / "camera_calib.json"
TRACK_JSON = PROJ_DIR / "camera_track.json"
RENDER_DIR = PROJ_DIR / "blender_rgba"
CLAY_DIR = PROJ_DIR / "calib_debug"
TARGETS_JSON = PROJ_DIR / "targets_2d.json"

W_IN, H_IN = 576, 1024
W_OUT, H_OUT = 1080, 1920
N_FRAMES = 829

# Exact transformation snap frames (1-indexed Blender frames matching video frames 1..829)
SNAP_FRAMES = {
    "sofa": 65,
    "coffee_table": 195,
    "diwan": 330,
    "armchair": 445,
    "curtains": 558,
    "room_shell": 672,
    "chair": 784,
    "desk": 784,
}


def srgb_to_lin(c: tuple[float, float, float]) -> tuple[float, float, float, float]:
    return (pow(max(0.0, c[0]), 2.2), pow(max(0.0, c[1]), 2.2), pow(max(0.0, c[2]), 2.2), 1.0)


def make_mat(
    name: str,
    color: tuple[float, float, float],
    roughness: float = 0.45,
    metallic: float = 0.0,
    emission: float = 0.0,
    alpha: float = 1.0,
    stud_bump: float = 0.0,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    rgba = srgb_to_lin(color)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = emission
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 0.999 and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if stud_bump > 0.0:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 32.0
        tex.inputs["Detail"].default_value = 3.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = stud_bump
        bump.inputs["Distance"].default_value = 0.01
        nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_holdout_mat() -> bpy.types.Material:
    name = "Roblox_Holdout"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    mo = nt.nodes.new("ShaderNodeOutputMaterial")
    sh = nt.nodes.new("ShaderNodeHoldout")
    nt.links.new(sh.outputs["Holdout"], mo.inputs["Surface"])
    return mat


class BMeshBuilder:
    """Fast bmesh accumulator supporting multi-material Roblox boxes, cylinders, and studs."""

    def __init__(self, name: str, pivot: tuple[float, float, float]) -> None:
        self.name = name
        self.pivot = Vector(pivot)
        self.bm = bmesh.new()
        self.mats: list[bpy.types.Material] = []
        self.mat_idx: dict[str, int] = {}

    def _get_mat_i(self, mat: bpy.types.Material) -> int:
        if mat.name not in self.mat_idx:
            self.mat_idx[mat.name] = len(self.mats)
            self.mats.append(mat)
        return self.mat_idx[mat.name]

    def add_box(
        self,
        x0: float, x1: float,
        y0: float, y1: float,
        z0: float, z1: float,
        mat: bpy.types.Material,
        bevel: float = 0.012,
    ) -> None:
        mi = self._get_mat_i(mat)
        cx, cy, cz = (x0 + x1) * 0.5 - self.pivot.x, (y0 + y1) * 0.5 - self.pivot.y, (z0 + z1) * 0.5 - self.pivot.z
        sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        if sx < 1e-4 or sy < 1e-4 or sz < 1e-4:
            return
        prev_faces = set(self.bm.faces)
        mat_xform = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat_xform)
        verts = res["verts"]
        if bevel > 0.001 and min(sx, sy, sz) > bevel * 2.5:
            vset = set(verts)
            edges = [e for e in self.bm.edges if e.verts[0] in vset and e.verts[1] in vset]
            bmesh.ops.bevel(
                self.bm, geom=edges, offset=bevel, offset_type="OFFSET",
                segments=2, profile=0.5, affect="EDGES",
            )
        for f in set(self.bm.faces) - prev_faces:
            f.material_index = mi

    def add_cyl(
        self,
        cx: float, cy: float, z0: float, z1: float,
        radius: float,
        mat: bpy.types.Material,
        segments: int = 14,
        rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        mi = self._get_mat_i(mat)
        depth = abs(z1 - z0)
        mid = Vector((cx, cy, (z0 + z1) * 0.5)) - self.pivot
        from mathutils import Euler
        rmat = Matrix.Translation(mid) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segments,
            radius1=radius, radius2=radius, depth=depth, matrix=rmat,
        )
        vset = set(res["verts"])
        for f in self.bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mi

    def add_studs_grid(
        self,
        x0: float, x1: float,
        y0: float, y1: float,
        z_top: float,
        mat: bpy.types.Material,
        step: float = 0.14,
        stud_r: float = 0.026,
        stud_h: float = 0.010,
    ) -> None:
        x = x0 + step * 0.5
        while x <= x1 - step * 0.35:
            y = y0 + step * 0.5
            while y <= y1 - step * 0.35:
                self.add_cyl(x, y, z_top, z_top + stud_h, stud_r, mat, segments=10)
                y += step
            x += step

    def finalize(self, collection: bpy.types.Collection) -> bpy.types.Object:
        mesh = bpy.data.meshes.new(self.name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in self.mats:
            mesh.materials.append(m)
        for p in mesh.polygons:
            p.use_smooth = False  # Crisp flat-bevel Roblox brick look!
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = self.pivot
        collection.objects.link(obj)
        return obj


def build_all_assets(scene: bpy.types.Scene) -> tuple[dict[str, bpy.types.Object], dict[str, bpy.types.Object], bpy.types.Object]:
    """Create detailed hero Roblox objects + tight Holdout proxies + animated Fan."""
    col = scene.collection
    m_hold = make_holdout_mat()

    # Faithful Roblox-vibrant palette matched directly to room_refs/*.jpeg
    m_beige = make_mat("RB_Beige", (0.76, 0.70, 0.62), roughness=0.55, stud_bump=0.06)
    m_cream = make_mat("RB_Cream", (0.88, 0.84, 0.77), roughness=0.45)
    m_floral_sage = make_mat("RB_FloralSage", (0.64, 0.63, 0.54), roughness=0.58)
    m_espresso = make_mat("RB_Espresso", (0.16, 0.11, 0.08), roughness=0.22)
    m_brown_pil = make_mat("RB_PillowBrown", (0.34, 0.25, 0.21), roughness=0.65, stud_bump=0.08)
    m_walnut_dk = make_mat("RB_WalnutDark", (0.28, 0.18, 0.12), roughness=0.26)
    m_walnut_lt = make_mat("RB_WalnutLight", (0.52, 0.38, 0.25), roughness=0.32)
    m_diwan_leaf = make_mat("RB_DiwanLeaf", (0.46, 0.32, 0.24), roughness=0.55)
    m_chrome = make_mat("RB_Chrome", (0.82, 0.85, 0.88), roughness=0.18, metallic=0.88)
    m_black = make_mat("RB_Black", (0.07, 0.07, 0.08), roughness=0.42)
    m_plant = make_mat("RB_PlantGreen", (0.18, 0.55, 0.22), roughness=0.45)
    m_curtain_cr = make_mat("RB_CurtainCream", (0.85, 0.79, 0.70), roughness=0.52)
    m_curtain_br = make_mat("RB_CurtainBrown", (0.21, 0.15, 0.12), roughness=0.55)
    m_glass = make_mat("RB_Glass", (0.58, 0.74, 0.90), roughness=0.08, alpha=0.24)
    m_night_sky = make_mat("RB_NightSky", (0.04, 0.07, 0.16), roughness=0.9, emission=0.65)
    m_moon = make_mat("RB_Moon", (1.0, 0.93, 0.68), roughness=0.2, emission=3.5)
    m_wall_white = make_mat("RB_WallWhite", (0.86, 0.87, 0.89), roughness=0.68)
    m_wall_peach = make_mat("RB_WallPeach", (0.91, 0.78, 0.66), roughness=0.65)
    m_hall_cream = make_mat("RB_HallCream", (0.76, 0.72, 0.64), roughness=0.62)
    m_tile_base = make_mat("RB_FloorTile", (0.86, 0.83, 0.77), roughness=0.18)
    m_tile_grout = make_mat("RB_FloorGrout", (0.52, 0.49, 0.44), roughness=0.72)
    m_ceil_white = make_mat("RB_Ceiling", (0.89, 0.90, 0.92), roughness=0.75)
    m_oak = make_mat("RB_DeskOak", (0.74, 0.53, 0.28), roughness=0.35)
    m_screen_glow = make_mat("RB_ScreenGlow", (0.18, 0.76, 0.98), roughness=0.15, emission=2.6)
    m_gold = make_mat("RB_BrassGold", (0.88, 0.68, 0.24), roughness=0.24, metallic=0.82)
    m_accent_cyan = make_mat("RB_ToyCyan", (0.15, 0.78, 0.95), roughness=0.30)
    m_accent_red = make_mat("RB_ToyRed", (0.92, 0.24, 0.22), roughness=0.32)
    m_accent_blue = make_mat("RB_ArtBlue", (0.24, 0.48, 0.92), roughness=0.45)

    heroes: dict[str, bpy.types.Object] = {}
    holdouts: dict[str, bpy.types.Object] = {}

    def make_proxy(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bpy.types.Object:
        b = BMeshBuilder(f"Holdout_{name}", ((x0 + x1) * 0.5, (y0 + y1) * 0.5, z0))
        b.add_box(x0, x1, y0, y1, z0, z1, m_hold, bevel=0.0)
        return b.finalize(col)

    # =========================================================================
    # 1. SOFA (X: -3.72..-2.02, Y: -4.34..-0.86, Z: 0..0.90)
    # =========================================================================
    sb = BMeshBuilder("Roblox_Sofa", (-2.85, -2.65, 0.0))
    for fx in (-3.58, -2.10):
        for fy in (-4.26, -0.94):
            sb.add_box(fx - 0.05, fx + 0.05, fy - 0.05, fy + 0.05, 0.0, 0.06, m_espresso, 0.004)
    # Main upholstered base & armrests (wider + deeper toward far corner)
    sb.add_box(-3.68, -2.02, -4.30, -0.88, 0.06, 0.37, m_beige, 0.015)
    sb.add_box(-3.70, -3.34, -4.30, -0.88, 0.35, 0.78, m_beige, 0.015)  # backrest shell
    for ay0, ay1 in ((-4.33, -3.98), (-1.20, -0.86)):
        sb.add_box(-3.68, -2.00, ay0, ay1, 0.06, 0.58, m_beige, 0.015)
        sb.add_box(-3.69, -1.99, ay0 - 0.01, ay1 + 0.01, 0.58, 0.63, m_espresso, 0.010)
        sb.add_studs_grid(-3.62, -2.06, ay0 + 0.02, ay1 - 0.02, 0.63, m_espresso, step=0.16)
    # Seat cushions + Roblox floral leaf mosaic plates
    for idx_c in range(3):
        cy0 = -3.97 + idx_c * 0.92
        cy1 = cy0 + 0.90
        sb.add_box(-3.33, -2.04, cy0, cy1, 0.37, 0.46, m_cream, 0.014)
        for k in range(4):
            lx = -3.20 + (k % 2) * 0.48
            ly = cy0 + 0.16 + (k // 2) * 0.40
            sb.add_box(lx, lx + 0.28, ly, ly + 0.24, 0.46, 0.472, m_floral_sage, 0.003)
    # Backrest floral cover strip + 3 big brown pillows + far potted plant
    sb.add_box(-3.34, -3.18, -3.96, -1.22, 0.46, 0.82, m_cream, 0.012)
    for py_c in (-3.50, -2.60, -1.70):
        sb.add_box(-3.20, -2.76, py_c - 0.36, py_c + 0.36, 0.46, 0.88, m_brown_pil, 0.028)
    sb.add_cyl(-2.95, -1.04, 0.63, 0.76, 0.07, m_cream, 12)
    sb.add_box(-3.01, -2.89, -1.10, -0.98, 0.76, 0.84, m_plant, 0.008)
    heroes["sofa"] = sb.finalize(col)
    holdouts["sofa"] = make_proxy("sofa", -3.68, -2.02, -4.30, -0.88, 0.0, 0.86)

    # =========================================================================
    # 2. COFFEE TABLE (X: -2.26..-1.48, Y: -2.58..-1.45, Z: 0..0.48)
    # =========================================================================
    tb = BMeshBuilder("Roblox_CoffeeTable", (-1.87, -2.01, 0.0))
    for lx in (-2.18, -1.56):
        for ly in (-2.48, -1.54):
            # Stepped turned wooden Roblox table leg
            tb.add_cyl(lx, ly, 0.0, 0.15, 0.028, m_walnut_lt, 10)
            tb.add_cyl(lx, ly, 0.15, 0.28, 0.042, m_walnut_dk, 10)
            tb.add_cyl(lx, ly, 0.28, 0.43, 0.030, m_walnut_lt, 10)
    # Lower shelf + tiny bright Roblox props (tray/canister)
    tb.add_box(-2.20, -1.54, -2.50, -1.52, 0.14, 0.18, m_walnut_dk, 0.008)
    tb.add_box(-2.05, -1.78, -2.22, -1.92, 0.18, 0.26, m_accent_red, 0.006)
    tb.add_cyl(-1.72, -1.80, 0.18, 0.25, 0.05, m_gold, 10)
    # Upper rim & walnut striped top + Roblox studs
    tb.add_box(-2.26, -1.48, -2.58, -1.45, 0.43, 0.475, m_cream, 0.010)
    n_stripes = 7
    dx_s = (2.22 - 1.52) / n_stripes
    for i in range(n_stripes):
        sx0 = -2.22 + i * dx_s
        tb.add_box(sx0, sx0 + dx_s - 0.004, -2.54, -1.49, 0.472, 0.485, m_walnut_dk if i % 2 == 0 else m_walnut_lt, 0.002)
    tb.add_studs_grid(-2.20, -1.54, -2.52, -1.51, 0.485, m_walnut_lt, step=0.18, stud_r=0.022, stud_h=0.007)
    heroes["coffee_table"] = tb.finalize(col)
    holdouts["coffee_table"] = make_proxy("coffee_table", -2.24, -1.50, -2.56, -1.47, 0.0, 0.48)

    # =========================================================================
    # 3. DIWAN (X: -0.90..0.02, Y: -3.68..-1.02, Z: 0..0.55)
    # =========================================================================
    db = BMeshBuilder("Roblox_Diwan", (-0.44, -2.35, 0.0))
    for fx in (-0.82, -0.06):
        for fy in (-3.60, -2.35, -1.10):
            db.add_cyl(fx, fy, 0.0, 0.06, 0.032, m_chrome, 10)
    db.add_box(-0.87, 0.02, -3.66, -1.04, 0.06, 0.41, m_espresso, 0.012)
    # Drawer seam & 2 chrome pull handles facing -X
    db.add_box(-0.875, -0.865, -2.36, -2.34, 0.07, 0.40, m_black, 0.002)
    for hy in (-3.02, -1.72):
        db.add_box(-0.91, -0.87, hy - 0.08, hy + 0.08, 0.25, 0.275, m_chrome, 0.004)
    # Thick floral mattress cushion + brown leaf mosaic tiles on top
    db.add_box(-0.90, 0.02, -3.68, -1.02, 0.41, 0.54, m_cream, 0.016)
    for iy in range(9):
        ly0 = -3.60 + iy * 0.285
        for ix in range(3):
            lx0 = -0.82 + ix * 0.26
            if (ix + iy) % 2 == 0:
                db.add_box(lx0, lx0 + 0.16, ly0, ly0 + 0.18, 0.54, 0.552, m_diwan_leaf, 0.004)
    db.add_studs_grid(-0.84, -0.04, -3.60, -1.08, 0.54, m_cream, step=0.22, stud_r=0.024, stud_h=0.008)
    heroes["diwan"] = db.finalize(col)
    holdouts["diwan"] = make_proxy("diwan", -0.88, 0.02, -3.66, -1.04, 0.0, 0.54)

    # =========================================================================
    # 4. ARMCHAIR + BACKPACK (X: -0.95..0.02, Y: -1.04..-0.02, Z: 0..0.94)
    # =========================================================================
    ab = BMeshBuilder("Roblox_Armchair", (-0.48, -0.52, 0.0))
    for fx in (-0.88, -0.06):
        for fy in (-0.98, -0.08):
            ab.add_box(fx - 0.04, fx + 0.04, fy - 0.04, fy + 0.04, 0.0, 0.06, m_espresso, 0.004)
    ab.add_box(-0.93, 0.02, -1.02, -0.04, 0.06, 0.37, m_beige, 0.015)
    # Side armrests + espresso caps
    for ax0, ax1 in ((-0.95, -0.74), (-0.22, 0.02)):
        ab.add_box(ax0, ax1, -1.03, -0.04, 0.06, 0.57, m_beige, 0.012)
        ab.add_box(ax0 - 0.01, ax1 + 0.01, -1.04, -0.03, 0.57, 0.62, m_espresso, 0.008)
        ab.add_studs_grid(ax0 + 0.02, ax1 - 0.02, -0.98, -0.10, 0.62, m_espresso, step=0.16)
    ab.add_box(-0.90, -0.02, -0.26, -0.02, 0.37, 0.90, m_beige, 0.015)  # backrest
    ab.add_box(-0.74, -0.22, -1.00, -0.26, 0.37, 0.44, m_cream, 0.012)   # seat pad
    ab.add_box(-0.64, -0.24, -0.56, -0.20, 0.44, 0.92, m_brown_pil, 0.024)  # corner pillow
    # Iconic Roblox blocky black backpack sitting on seat!
    ab.add_box(-0.80, -0.46, -0.86, -0.54, 0.44, 0.74, m_black, 0.016)
    ab.add_box(-0.76, -0.50, -0.90, -0.84, 0.46, 0.65, m_black, 0.010)
    ab.add_box(-0.70, -0.54, -0.905, -0.895, 0.59, 0.61, m_chrome, 0.003)  # silver zipper
    ab.add_box(-0.66, -0.58, -0.73, -0.68, 0.74, 0.79, m_black, 0.005)      # top handle
    heroes["armchair"] = ab.finalize(col)
    holdouts["armchair"] = make_proxy("armchair", -0.93, 0.02, -1.02, -0.03, 0.0, 0.90)

    # =========================================================================
    # 5. CURTAINS + BALCONY DOOR & NIGHT SKY (X: -3.65..0.0, Y: -0.14..1.45)
    # =========================================================================
    cb = BMeshBuilder("Roblox_Curtains", (-1.80, -0.04, 0.0))
    # Chrome rod + brackets
    cb.add_cyl(-1.82, -0.09, 2.24, 2.27, 0.020, m_chrome, 12, rot_euler=(0.0, math.pi * 0.5, 0.0))
    # Rod fix: create horizontal cylinder directly along X via stretched box/stud brackets
    cb.add_box(-3.62, -0.02, -0.10, -0.07, 2.24, 2.27, m_chrome, 0.008)
    for bx in (-3.45, -1.95, -0.15):
        cb.add_box(bx - 0.02, bx + 0.02, -0.08, 0.02, 2.22, 2.28, m_chrome, 0.004)
    # 4 Pleated Curtain Panels (undulating vertical Roblox slats!)
    panels = [
        (-3.65, -3.02, m_curtain_cr, 7),
        (-3.02, -2.40, m_curtain_br, 7),
        (-1.58, -0.74, m_curtain_br, 9),
        (-0.74, -0.02, m_curtain_cr, 8),
    ]
    for px0, px1, pmat, n_folds in panels:
        pw = (px1 - px0) / n_folds
        for i in range(n_folds):
            fx0 = px0 + i * pw
            y_off = -0.06 if (i % 2 == 0) else -0.11
            cb.add_box(fx0, fx0 + pw - 0.005, y_off, y_off + 0.06, 0.08, 2.25, pmat, 0.008)
            cb.add_box(fx0 + pw * 0.25, fx0 + pw * 0.75, -0.10, -0.06, 2.18, 2.24, m_chrome, 0.002)
    # Sliding aluminum balcony glass door frame
    cb.add_box(-2.44, -1.54, 0.00, 0.05, 0.0, 2.26, m_glass, 0.0)
    for fx0, fx1 in ((-2.44, -2.37), (-1.92, -1.86), (-1.62, -1.55)):
        cb.add_box(fx0, fx1, -0.02, 0.06, 0.0, 2.26, m_chrome, 0.005)
    cb.add_box(-2.44, -1.54, -0.02, 0.06, 2.20, 2.27, m_chrome, 0.005)
    # Balcony exterior night backdrop strictly inside balcony window opening (X: -2.46..-1.52, Z: 0..2.24)
    cb.add_box(-2.46, -1.52, 0.06, 1.40, -0.05, 0.02, m_tile_base, 0.0)
    cb.add_box(-2.46, -1.52, 1.00, 1.15, 0.02, 1.05, m_espresso, 0.01)  # railing bar
    cb.add_box(-2.35, -1.95, 0.96, 1.02, 0.28, 0.98, m_walnut_lt, 0.01)  # hanging orange towel
    cb.add_box(-2.48, -1.50, 1.45, 1.55, -0.05, 2.24, m_night_sky, 0.0)
    cb.add_cyl(-2.05, 1.42, 1.55, 1.62, 0.16, m_moon, 16, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    heroes["curtains"] = cb.finalize(col)
    holdouts["curtains"] = make_proxy("curtains", -3.65, -0.02, -0.12, 0.05, 0.0, 2.27)

    # =========================================================================
    # 6. ROOM SHELL (Walls + Peach Header + Tiled Floor + Ceiling + Hallway)
    # =========================================================================
    rb = BMeshBuilder("Roblox_RoomShell", (-1.80, -3.00, 0.0))
    # Glossy tiled Roblox floor (10x11 squares matching ~0.58m tiles)
    rb.add_box(-3.80, 0.20, -6.50, 0.15, -0.04, -0.004, m_tile_grout, 0.0)
    tile_sz = 0.58
    tx = -3.76
    while tx < 0.10:
        ty = -6.38
        while ty < 0.05:
            rb.add_box(tx + 0.008, tx + tile_sz - 0.008, ty + 0.008, ty + tile_sz - 0.008, -0.004, 0.004, m_tile_base, 0.003)
            ty += tile_sz
        tx += tile_sz
    # Left wall & ceiling
    rb.add_box(-3.76, -3.64, -6.50, 0.15, 0.0, 3.00, m_wall_white, 0.0)
    rb.add_box(-3.80, 0.25, -6.50, 0.15, 2.95, 3.08, m_ceil_white, 0.0)
    # Back wall with open balcony window aperture (X: -2.42..-1.56, Z: 0..2.26)
    rb.add_box(-3.76, -2.42, 0.04, 0.16, 0.0, 2.26, m_wall_white, 0.0)
    rb.add_box(-1.56, 0.12, 0.04, 0.16, 0.0, 2.26, m_wall_white, 0.0)
    rb.add_box(-3.76, 0.12, 0.04, 0.16, 2.26, 2.98, m_wall_peach, 0.0)
    # Small glowing wall sconce bulb above curtains
    rb.add_cyl(-2.05, 0.01, 2.34, 2.42, 0.045, m_cream, 10, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    # Right wall with clean Doorway Cutout (Y: -4.98..-4.05, Z: 0.0..2.13)
    rb.add_box(0.00, 0.14, -4.05, 0.15, 0.0, 2.98, m_wall_white, 0.0)
    rb.add_box(0.00, 0.14, -6.50, -4.98, 0.0, 2.98, m_wall_white, 0.0)
    rb.add_box(0.00, 0.14, -4.98, -4.05, 2.13, 2.98, m_wall_white, 0.0)
    # Doorway frame trim & lit Roblox Hallway behind
    rb.add_box(-0.01, 0.15, -4.08, -4.02, 0.0, 2.14, m_hall_cream, 0.008)
    rb.add_box(-0.01, 0.15, -5.01, -4.95, 0.0, 2.14, m_hall_cream, 0.008)
    rb.add_box(0.14, 1.85, -5.60, -3.50, -0.01, 0.0, m_tile_base, 0.0)
    rb.add_box(1.70, 1.82, -5.60, -3.50, 0.0, 2.95, m_hall_cream, 0.0)
    rb.add_box(0.14, 1.82, -3.65, -3.55, 0.0, 2.95, m_hall_cream, 0.0)
    rb.add_box(0.55, 1.35, -3.66, -3.62, 0.0, 2.08, m_walnut_lt, 0.01)  # closed hall door
    rb.add_box(0.14, 1.82, -5.60, -3.50, 2.92, 3.00, m_ceil_white, 0.0)
    heroes["room_shell"] = rb.finalize(col)

    # Animated Ceiling Fan (exact position matching real ceiling lamp & fan at (-1.62, -2.88))
    fb = BMeshBuilder("Roblox_CeilingFan", (-1.62, -2.88, 2.95))
    fb.add_cyl(-1.62, -2.88, 2.86, 2.95, 0.07, m_cream, 14)
    fb.add_cyl(-1.62, -2.88, 2.58, 2.86, 0.025, m_cream, 10)
    fb.add_cyl(-1.62, -2.88, 2.48, 2.58, 0.13, m_cream, 16)
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0)
        bx = -1.62 + math.cos(ang) * 0.36
        by = -2.88 + math.sin(ang) * 0.36
        from mathutils import Euler
        mi = fb._get_mat_i(m_cream)
        rmat = Matrix.Translation(Vector((bx, by, 2.53)) - fb.pivot) @ Euler((0.12, 0.0, ang), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((0.52, 0.11, 0.018, 1.0))
        res = bmesh.ops.create_cube(fb.bm, size=1.0, matrix=rmat)
        vset = set(res["verts"])
        for f in fb.bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mi
    fan_obj = fb.finalize(col)

    # =========================================================================
    # 7. SWIVEL OFFICE CHAIR (right over real chair at (-0.92, -4.58))
    # =========================================================================
    ch = BMeshBuilder("Roblox_Chair", (-0.92, -4.58, 0.0))
    cx_c, cy_c = -0.92, -4.58
    ch.add_cyl(cx_c, cy_c, 0.08, 0.44, 0.032, m_chrome, 12)  # gas lift
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0)
        wx, wy = cx_c + math.cos(ang) * 0.28, cy_c + math.sin(ang) * 0.28
        from mathutils import Euler
        mi = ch._get_mat_i(m_chrome)
        rmat = Matrix.Translation(Vector((cx_c + math.cos(ang) * 0.14, cy_c + math.sin(ang) * 0.14, 0.09)) - ch.pivot) @ Euler((0.0, 0.0, ang), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((0.30, 0.045, 0.035, 1.0))
        res = bmesh.ops.create_cube(ch.bm, size=1.0, matrix=rmat)
        vset = set(res["verts"])
        for f in ch.bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mi
        ch.add_cyl(wx, wy, 0.0, 0.065, 0.035, m_black, 10)  # caster wheels
    ch.add_box(cx_c - 0.26, cx_c + 0.24, cy_c - 0.25, cy_c + 0.25, 0.44, 0.52, m_black, 0.018)
    for sy_off in (-0.26, 0.22):
        ch.add_box(cx_c - 0.20, cx_c + 0.16, cy_c + sy_off - 0.03, cy_c + sy_off + 0.03, 0.50, 0.67, m_black, 0.010)
    ch.add_box(cx_c - 0.24, cx_c + 0.20, cy_c - 0.29, cy_c - 0.22, 0.50, 1.06, m_black, 0.016)
    ch.add_studs_grid(cx_c - 0.18, cx_c + 0.16, cy_c - 0.18, cy_c + 0.18, 0.52, m_black, step=0.14, stud_r=0.022, stud_h=0.006)
    chair_obj = ch.finalize(col)
    chair_obj.rotation_euler = (0.0, 0.0, math.radians(-125.0))
    def make_tight_holdout(name: str, hero_obj: bpy.types.Object) -> bpy.types.Object:
        hm = hero_obj.data.copy()
        hm.name = f"HoldoutMesh_{name}"
        hm.materials.clear()
        hm.materials.append(m_hold)
        for p in hm.polygons:
            p.material_index = 0
        ho = bpy.data.objects.new(f"Holdout_{name}", hm)
        ho.location = hero_obj.location
        ho.rotation_euler = hero_obj.rotation_euler
        col.objects.link(ho)
        return ho

    heroes["chair"] = chair_obj
    holdouts["chair"] = make_tight_holdout("chair", chair_obj)

    # =========================================================================
    # 8. COMPUTER DESK + DUAL LAPTOPS + WALL DECOR (X: -0.45..0.55, Y: -6.45..-4.88)
    # =========================================================================
    dk = BMeshBuilder("Roblox_Desk", (0.05, -5.65, 0.0))
    dk.add_box(-0.45, 0.55, -6.45, -4.88, 0.72, 0.77, m_oak, 0.010)   # covers entire bottom-right foreground desk
    dk.add_box(-0.40, 0.50, -4.96, -4.90, 0.0, 0.72, m_oak, 0.008)    # far leg panel
    dk.add_box(-0.40, 0.50, -6.38, -5.35, 0.0, 0.72, m_oak, 0.008)    # drawer pedestal
    for hz in (0.34, 0.54):
        dk.add_box(-0.43, -0.39, -5.78, -5.54, hz, hz + 0.02, m_chrome, 0.004)
    # Desk mat + Laptops + Red cord/charger matching foreground real desk!
    dk.add_box(-0.32, 0.14, -5.95, -5.00, 0.77, 0.78, m_black, 0.002)
    dk.add_box(-0.28, 0.08, -5.88, -5.52, 0.78, 0.805, m_black, 0.005)
    dk.add_box(-0.28, 0.08, -5.42, -5.06, 0.78, 0.805, m_black, 0.005)
    dk.add_box(0.04, 0.07, -5.42, -5.06, 0.805, 1.02, m_screen_glow, 0.005)
    dk.add_box(-0.34, -0.10, -6.22, -5.94, 0.77, 0.80, m_black, 0.004)
    dk.add_box(-0.24, -0.12, -6.02, -5.86, 0.77, 0.79, m_accent_red, 0.002)
    # Extension block + Ganesh art frame + thin brass hanging medallions
    dk.add_box(-0.20, 0.18, -6.25, -5.98, 0.77, 0.81, m_wall_white, 0.004)
    dk.add_box(-0.04, 0.00, -5.75, -5.55, 0.84, 1.08, m_accent_blue, 0.006)
    for gy, gz in ((-5.45, 1.15), (-5.25, 1.15), (-5.35, 1.48)):
        dk.add_cyl(0.0, gy, gz - 0.012, gz + 0.012, 0.075, m_gold, 14, rot_euler=(0.0, math.pi * 0.5, 0.0))
    heroes["desk"] = dk.finalize(col)
    holdouts["desk"] = make_tight_holdout("desk", heroes["desk"])

    return heroes, holdouts, fan_obj


def setup_scene_lighting_and_cam(scene: bpy.types.Scene, calib: dict) -> bpy.types.Object:
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.film_transparent = True
    scene.render.resolution_x = W_OUT
    scene.render.resolution_y = H_OUT
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.eevee.taa_render_samples = 24
    scene.eevee.use_shadows = True
    if hasattr(scene.eevee, "use_shadow_jitter_overblur"):
        scene.eevee.use_shadow_jitter_overblur = False
    if hasattr(scene.eevee, "shadow_step_count"):
        scene.eevee.shadow_step_count = 6
    scene.eevee.use_raytracing = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.02
    scene.view_settings.gamma = 0.98

    # Clean ambient studio world
    world = bpy.data.worlds.new("RobloxRoomWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb_to_lin((0.52, 0.54, 0.58))
    bg.inputs["Strength"].default_value = 0.95

    l_main = bpy.data.lights.new("MainCeilingLight", type="POINT")
    l_main.energy = 175.0
    l_main.shadow_soft_size = 0.55
    l_main.color = (1.0, 0.96, 0.90)
    o_main = bpy.data.objects.new("MainCeilingLight", l_main)
    o_main.location = (-1.65, -2.90, 2.55)
    scene.collection.objects.link(o_main)

    l_ceil = bpy.data.lights.new("CeilingBounce", type="POINT")
    l_ceil.energy = 60.0
    l_ceil.use_shadow = False
    l_ceil.color = (0.96, 0.97, 1.0)
    o_ceil = bpy.data.objects.new("CeilingBounce", l_ceil)
    o_ceil.location = (-1.75, -2.50, 1.65)
    scene.collection.objects.link(o_ceil)

    l_fill = bpy.data.lights.new("FrontFillLight", type="AREA")
    l_fill.energy = 115.0
    l_fill.size = 2.6
    l_fill.use_shadow = False
    l_fill.color = (0.96, 0.97, 1.0)
    o_fill = bpy.data.objects.new("FrontFillLight", l_fill)
    o_fill.location = (-2.6, -5.5, 2.0)
    o_fill.rotation_euler = (math.radians(72), 0.0, math.radians(-18))
    scene.collection.objects.link(o_fill)

    # Cool blue night moonlight entering from balcony opening (+Y)
    l_moon = bpy.data.lights.new("MoonRimLight", type="AREA")
    l_moon.energy = 55.0
    l_moon.size = 1.4
    l_moon.use_shadow = False
    l_moon.color = (0.45, 0.68, 1.0)
    o_moon = bpy.data.objects.new("MoonRimLight", l_moon)
    o_moon.location = (-1.95, 0.85, 1.75)
    o_moon.rotation_euler = (math.radians(-78), 0.0, 0.0)
    scene.collection.objects.link(o_moon)

    # Exact calibrated camera
    cam_data = bpy.data.cameras.new("RoomCam")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = 36.0
    cam_data.lens = 36.0 * (float(calib["f_px"]) / float(W_IN))
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("RoomCam", cam_data)
    cam_obj.location = Vector(calib["cam_pos"])
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def animate_camera_and_objects(
    scene: bpy.types.Scene,
    cam_obj: bpy.types.Object,
    calib: dict,
    track: dict,
    heroes: dict[str, bpy.types.Object],
    holdouts: dict[str, bpy.types.Object],
    fan_obj: bpy.types.Object,
    clay_mode: bool = False,
) -> dict[str, list[dict]]:
    """Animate tracked camera across all 829 frames, pop-in scale bounces, Holdout visibility,
    spinning fan, and return projected 2D target boxes in 1080x1920 pixel space."""
    f_px = float(calib["f_px"])
    R0_cw = calib["R0_cw"]
    cam_pos = calib["cam_pos"]
    K = [[f_px, 0.0, W_IN * 0.5], [0.0, f_px, H_IN * 0.5], [0.0, 0.0, 1.0]]

    # Precompute pure numpy helpers using math/Matrix since running inside Blender python
    import numpy as np
    K_np = np.array(K, dtype=np.float64)
    K_inv = np.linalg.inv(K_np)
    R0_np = np.array(R0_cw, dtype=np.float64)
    cp_np = np.array(cam_pos, dtype=np.float64)
    Hs = [np.array(h, dtype=np.float64) for h in track["homographies"]]

    # Object 3D target bounds for crisp SelectionBox HUD in compositor
    TARGET_BOUNDS_3D = {
        "sofa": ((-3.68, -2.02), (-4.30, -0.88), (0.04, 0.86)),
        "coffee_table": ((-2.24, -1.50), (-2.56, -1.47), (0.04, 0.48)),
        "diwan": ((-0.90, 0.02), (-3.68, -1.02), (0.04, 0.55)),
        "armchair": ((-0.95, 0.02), (-1.04, -0.02), (0.04, 0.90)),
        "curtains": ((-3.62, -0.02), (-0.12, 0.05), (0.08, 2.26)),
        "room_shell": ((-3.64, 0.02), (-5.20, 0.02), (0.0, 2.95)),
        "chair": ((-1.24, -0.58), (-4.90, -4.24), (0.02, 1.06)),
        "desk": ((-0.45, 0.55), (-6.45, -4.88), (0.02, 0.78)),
    }

    targets_out: dict[str, list[dict]] = {name: [] for name in TARGET_BOUNDS_3D}

    scene.frame_start = 1
    scene.frame_end = N_FRAMES

    scale_x = W_OUT / float(W_IN)
    scale_y = H_OUT / float(H_IN)

    for t in range(N_FRAMES):
        fr = t + 1
        M = K_inv @ Hs[t] @ K_np
        U, _, Vt = np.linalg.svd(M)
        R_rel = U @ Vt
        if np.linalg.det(R_rel) < 0:
            R_rel = -R_rel
        Rt = R_rel @ R0_np

        # Convert OpenCV R_cw -> Blender camera-to-world (cols = [+X_cv, -Y_cv, -Z_cv])
        cam_mat3 = Matrix((
            (float(Rt[0, 0]), float(-Rt[1, 0]), float(-Rt[2, 0])),
            (float(Rt[0, 1]), float(-Rt[1, 1]), float(-Rt[2, 1])),
            (float(Rt[0, 2]), float(-Rt[1, 2]), float(-Rt[2, 2])),
        ))
        cam_obj.rotation_euler = cam_mat3.to_euler("XYZ")
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

        # Smooth spinning ceiling fan (-14 deg/frame = ~1.15 rev/sec)
        fan_obj.rotation_euler = (0.0, 0.0, -math.radians(14.0 * t))
        fan_obj.keyframe_insert(data_path="rotation_euler", frame=fr)

        # Project 3D bounding box corners into 1080x1920 pixel space for HUD SelectionBox
        for name, ((x0, x1), (y0, y1), (z0, z1)) in TARGET_BOUNDS_3D.items():
            corners = np.array([
                [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
            ], dtype=np.float64)
            pc = (Rt @ (corners - cp_np).T).T
            pts2d = []
            for k in range(8):
                zz = max(0.08, float(pc[k, 2]))
                u = (f_px * float(pc[k, 0]) / zz + W_IN * 0.5) * scale_x
                v = (f_px * float(pc[k, 1]) / zz + H_IN * 0.5) * scale_y
                pts2d.append([round(u, 1), round(v, 1), round(float(pc[k, 2]), 2)])
            # Center projection
            ctr = np.array([(x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5])
            pcc = Rt @ (ctr - cp_np)
            czz = max(0.08, float(pcc[2]))
            cu = (f_px * float(pcc[0]) / czz + W_IN * 0.5) * scale_x
            cv = (f_px * float(pcc[1]) / czz + H_IN * 0.5) * scale_y
            targets_out[name].append({"corners": pts2d, "center": [round(cu, 1), round(cv, 1)]})

    # Animate progressive visibility + punchy Roblox overshoot pop-in on every hero object!
    if not clay_mode:
        for name, hero in heroes.items():
            t_s = SNAP_FRAMES[name]
            # Hidden cleanly before snap frame
            hero.hide_render = True
            hero.keyframe_insert(data_path="hide_render", frame=1)
            if t_s > 1:
                hero.keyframe_insert(data_path="hide_render", frame=t_s - 1)
            hero.hide_render = False
            hero.keyframe_insert(data_path="hide_render", frame=t_s)

            # Snappy Roblox Studio overshoot bounce (0.86 -> 1.07 -> 1.00 over 7 frames)
            if name != "room_shell":
                hero.scale = (0.86, 0.86, 0.86)
                hero.keyframe_insert(data_path="scale", frame=t_s)
                hero.scale = (1.06, 1.06, 1.06)
                hero.keyframe_insert(data_path="scale", frame=t_s + 3)
                hero.scale = (1.0, 1.0, 1.0)
                hero.keyframe_insert(data_path="scale", frame=t_s + 7)

            # Holdout proxy visible BEFORE snap frame so foreground real objects occlude Roblox BG
            h_proxy = holdouts.get(name)
            if h_proxy is not None:
                h_proxy.hide_render = False
                h_proxy.keyframe_insert(data_path="hide_render", frame=1)
                h_proxy.hide_render = True
                h_proxy.keyframe_insert(data_path="hide_render", frame=t_s)

        # Ceiling fan turns visible smoothly with room_shell at frame 672
        fan_obj.hide_render = True
        fan_obj.keyframe_insert(data_path="hide_render", frame=1)
        fan_obj.hide_render = False
        fan_obj.keyframe_insert(data_path="hide_render", frame=SNAP_FRAMES["room_shell"])

    # Make hide_render interpolation constant cleanly across Blender 4.x and 5.x actions
    for obj in list(heroes.values()) + list(holdouts.values()) + [fan_obj]:
        ad = obj.animation_data
        if ad and ad.action:
            fcurves = getattr(ad.action, "fcurves", None)
            if fcurves is None and hasattr(ad.action, "layers"):
                fcurves = []
                for layer in ad.action.layers:
                    for strip in getattr(layer, "strips", []):
                        for bag in getattr(strip, "channelbags", []):
                            fcurves.extend(getattr(bag, "fcurves", []))
            if fcurves:
                for fc in fcurves:
                    if fc.data_path == "hide_render":
                        for kp in fc.keyframe_points:
                            kp.interpolation = "CONSTANT"

    return targets_out


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-clay", action="store_true")
    parser.add_argument("--render-full", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=N_FRAMES)
    args = parser.parse_args(argv)

    calib = json.loads(CALIB_JSON.read_text(encoding="utf-8"))
    track = json.loads(TRACK_JSON.read_text(encoding="utf-8"))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    heroes, holdouts, fan_obj = build_all_assets(scene)
    cam_obj = setup_scene_lighting_and_cam(scene, calib)
    targets = animate_camera_and_objects(scene, cam_obj, calib, track, heroes, holdouts, fan_obj, clay_mode=args.verify_clay)
    TARGETS_JSON.write_text(json.dumps(targets), encoding="utf-8")
    print(f"Saved {TARGETS_JSON}", flush=True)

    if args.verify_clay:
        CLAY_DIR.mkdir(parents=True, exist_ok=True)
        # Render fast 576x1024 RGBA snapshots on 4 key frames with all Roblox furniture visible
        scene.render.resolution_x = W_IN
        scene.render.resolution_y = H_IN
        scene.eevee.taa_render_samples = 8
        for h_proxy in holdouts.values():
            h_proxy.hide_render = True
        for f_test in (1, 195, 558, 780):
            scene.frame_set(f_test)
            out_rgba = CLAY_DIR / f"clay_rgba_{f_test:04d}.png"
            scene.render.filepath = str(out_rgba)
            bpy.ops.render.render(write_still=True)
            print(f"Rendered clay verify -> {out_rgba}", flush=True)
        return

    if args.render_full or args.resume:
        RENDER_DIR.mkdir(parents=True, exist_ok=True)
        start_fr = args.start
        end_fr = min(N_FRAMES, args.end)
        if args.resume:
            for fr in range(start_fr, end_fr + 1):
                if not (RENDER_DIR / f"rb_{fr:04d}.png").is_file():
                    start_fr = fr
                    break
            else:
                start_fr = end_fr + 1
        if start_fr > end_fr:
            print("All frames already rendered!", flush=True)
            return
        scene.frame_start = start_fr
        scene.frame_end = end_fr
        scene.render.filepath = str(RENDER_DIR / "rb_")
        print(f"Rendering frames {start_fr}..{end_fr} at {W_OUT}x{H_OUT} Eevee RGBA...", flush=True)
        bpy.ops.render.render(animation=True)
        print("Finished full Blender RGBA render!", flush=True)


if __name__ == "__main__":
    main()
