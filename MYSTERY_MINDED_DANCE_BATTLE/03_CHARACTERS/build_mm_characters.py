"""Canonical Mystery Minded Dance Battle R15 character rig builder (Blender 5.3).

Builds reusable, standardized articulated R15-style characters sharing exact core
bone names (`mm_humanoid_rig`) so dance Actions and retargeted mocap clips can be
swapped across any Mystery Minded Dance Battle characters.

Usage:
    blender --background --python build_mm_characters.py -- --render-qc
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHARS_DIR = PROJECT_ROOT / "03_CHARACTERS"


def _srgb_to_linear(col: tuple[float, float, float], alpha: float = 1.0) -> tuple[float, float, float, float]:
    return (pow(max(0.0, col[0]), 2.2), pow(max(0.0, col[1]), 2.2), pow(max(0.0, col[2]), 2.2), alpha)


def make_material(
    name: str,
    col: tuple[float, float, float],
    roughness: float = 0.42,
    metallic: float = 0.0,
    emission: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        c = _srgb_to_linear(col)
        bsdf.inputs["Base Color"].default_value = c
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = c
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def _draw_disk(arr: np.ndarray, cx: float, cy: float, r: float, rgba: tuple[int, int, int, int]) -> None:
    h, w, _ = arr.shape
    yy, xx = np.ogrid[:h, :w]
    mask = (xx - cx) ** 2 + (yy - cy) ** 2 <= r ** 2
    arr[mask] = rgba


def _draw_line(
    arr: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    thickness: float,
    rgba: tuple[int, int, int, int],
) -> None:
    h, w, _ = arr.shape
    pad = int(math.ceil(thickness)) + 2
    xmin = max(0, int(min(x0, x1)) - pad)
    xmax = min(w, int(max(x0, x1)) + pad + 1)
    ymin = max(0, int(min(y0, y1)) - pad)
    ymax = min(h, int(max(y0, y1)) + pad + 1)
    if xmin >= xmax or ymin >= ymax:
        return
    yy, xx = np.mgrid[ymin:ymax, xmin:xmax]
    dx, dy = x1 - x0, y1 - y0
    l2 = dx * dx + dy * dy + 1e-8
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / l2, 0.0, 1.0)
    px = x0 + t * dx
    py = y0 + t * dy
    dist2 = (xx - px) ** 2 + (yy - py) ** 2
    sub = arr[ymin:ymax, xmin:xmax]
    sub[dist2 <= thickness ** 2] = rgba


def _draw_arc(
    arr: np.ndarray,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    a0: float,
    a1: float,
    thickness: float,
    rgba: tuple[int, int, int, int],
    fill: bool = False,
) -> None:
    steps = 48
    angles = np.linspace(a0, a1, steps)
    pts = [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in angles]
    for i in range(len(pts) - 1):
        _draw_line(arr, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], thickness, rgba)
    if fill:
        h, w, _ = arr.shape
        yy, xx = np.mgrid[:h, :w]
        mask = ((xx - cx) / max(rx, 1.0)) ** 2 + ((yy - cy) / max(ry, 1.0)) ** 2 <= 1.0
        if a1 <= math.pi + 0.05 and a0 >= -0.05:
            mask &= yy >= cy
        arr[mask] = rgba


def generate_face_sheet_image(name: str, style: str, out_path: Path) -> bpy.types.Image:
    """Create a 4x4 RGBA face texture (1024x1024) using NumPy (no external PIL needed)."""
    size = 1024
    cell = size // 4
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    ink = (20, 20, 24, 255)
    white = (248, 248, 252, 255)
    pink = (245, 130, 155, 255)
    tongue = (225, 85, 105, 255)

    # Row 0 (top in UV space -> array bottom if flip; Blender image origin is bottom-left)
    # Using standard top-to-bottom drawing then flipping vertically for Blender's bottom-up buffer.
    cells = [
        "smiling", "happy", "hype_squint", "smug",
        "surprised", "blink", "angry", "talk_wide",
        "sad", "scared", "confused", "wink",
        "happy_talk", "angry_talk", "cool", "cheer",
    ]
    for idx, expr in enumerate(cells):
        col = idx % 4
        row = idx // 4
        ox = col * cell
        oy = row * cell
        cx = ox + cell * 0.5
        ey = oy + cell * 0.38
        my = oy + cell * 0.62
        lx = ox + cell * 0.34
        rx = ox + cell * 0.66

        if style == "rabbit":
            # Rosy cheeks
            _draw_disk(arr, ox + cell * 0.22, oy + cell * 0.54, 18, (250, 165, 180, 180))
            _draw_disk(arr, ox + cell * 0.78, oy + cell * 0.54, 18, (250, 165, 180, 180))

        # Eyes
        if expr in ("hype_squint", "cheer"):
            # >< squint eyes
            _draw_line(arr, lx - 22, ey - 16, lx + 14, ey, 6, ink)
            _draw_line(arr, lx + 14, ey, lx - 22, ey + 16, 6, ink)
            _draw_line(arr, rx + 22, ey - 16, rx - 14, ey, 6, ink)
            _draw_line(arr, rx - 14, ey, rx + 22, ey + 16, 6, ink)
        elif expr in ("happy", "happy_talk"):
            _draw_arc(arr, lx, ey + 8, 22, 18, math.pi, 2 * math.pi, 6, ink)
            _draw_arc(arr, rx, ey + 8, 22, 18, math.pi, 2 * math.pi, 6, ink)
        elif expr == "blink":
            _draw_line(arr, lx - 22, ey, lx + 22, ey, 6, ink)
            _draw_line(arr, rx - 22, ey, rx + 22, ey, 6, ink)
        elif expr == "wink":
            _draw_disk(arr, lx, ey, 16, ink)
            _draw_disk(arr, lx - 5, ey - 5, 5, white)
            _draw_line(arr, rx - 20, ey, rx + 20, ey, 6, ink)
        elif expr == "cool":
            _draw_line(arr, lx - 30, ey - 8, lx + 30, ey - 8, 8, ink)
            _draw_line(arr, rx - 30, ey - 8, rx + 30, ey - 8, 8, ink)
        else:
            r_eye = 18 if style == "rabbit" else 14
            _draw_disk(arr, lx, ey, r_eye, ink)
            _draw_disk(arr, rx, ey, r_eye, ink)
            _draw_disk(arr, lx - 5, ey - 5, 5, white)
            _draw_disk(arr, rx - 5, ey - 5, 5, white)
            if expr in ("angry", "angry_talk"):
                _draw_line(arr, lx - 22, ey - 26, lx + 18, ey - 14, 6, ink)
                _draw_line(arr, rx + 22, ey - 26, rx - 18, ey - 14, 6, ink)
            elif expr == "smug":
                _draw_line(arr, lx - 20, ey - 24, lx + 18, ey - 20, 5, ink)
                _draw_line(arr, rx - 18, ey - 18, rx + 20, ey - 28, 5, ink)

        # Rabbit nose
        if style == "rabbit":
            _draw_disk(arr, cx, oy + cell * 0.51, 10, pink)

        # Mouth
        if expr in ("hype_squint", "happy", "cheer", "talk_wide", "happy_talk"):
            _draw_arc(arr, cx, my - 6, 32, 26, 0.0, math.pi, 5, ink, fill=True)
            _draw_arc(arr, cx, my + 8, 16, 10, 0.0, math.pi, 3, tongue, fill=True)
            _draw_line(arr, cx - 32, my - 6, cx + 32, my - 6, 5, ink)
        elif expr == "surprised":
            _draw_disk(arr, cx, my + 6, 18, ink)
            _draw_disk(arr, cx, my + 6, 12, tongue)
        elif expr == "smug":
            _draw_arc(arr, cx + 8, my - 4, 24, 14, 0.15 * math.pi, 0.85 * math.pi, 5, ink)
        elif expr in ("sad", "angry", "angry_talk"):
            _draw_arc(arr, cx, my + 16, 24, 14, 1.15 * math.pi, 1.85 * math.pi, 5, ink)
        else:
            _draw_arc(arr, cx, my - 4, 26, 16, 0.1 * math.pi, 0.9 * math.pi, 5, ink)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Convert top-down RGBA array to bottom-up normalized float buffer for Blender
    flipped = np.flipud(arr).astype(np.float32) / 255.0
    img = bpy.data.images.new(name=name, width=size, height=size, alpha=True)
    img.pixels.foreach_set(flipped.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()
    return img


def make_face_material(name: str, face_img: bpy.types.Image, bg_col: tuple[float, float, float]) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.45

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = face_img
    tex.extension = "CLIP"

    uv = nodes.new("ShaderNodeUVMap")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.name = "FaceMapping"
    # Each cell is 0.25 x 0.25; default top-left cell (0,0) starts at (0.0, 0.75) in bottom-up UV
    mapping.inputs["Scale"].default_value = (0.25, 0.25, 1.0)
    mapping.inputs["Location"].default_value = (0.0, 0.75, 0.0)

    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = _srgb_to_linear(bg_col)

    links.new(uv.outputs["UV"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Alpha"], mix.inputs["Factor"])
    links.new(tex.outputs["Color"], mix.inputs["B"])
    links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def _create_box(
    name: str,
    size: tuple[float, float, float],
    world_center: tuple[float, float, float],
    mat: bpy.types.Material,
    bevel: float = 0.022,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=world_center)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
        b.limit_method = "ANGLE"
    obj.data.materials.append(mat)
    return obj


def _create_face_plane(
    name: str,
    width: float,
    height: float,
    world_center: tuple[float, float, float],
    mat: bpy.types.Material,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=world_center, rotation=(math.radians(90), 0.0, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width, height, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj


def _attach_to_bone(obj: bpy.types.Object, arm: bpy.types.Object, bone_name: str) -> None:
    """Parent a rigid R15 mesh part to a specific Armature bone preserving exact world transform."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    arm.data.bones.active = arm.data.bones[bone_name]
    bpy.ops.object.parent_set(type="BONE", keep_transform=True)


def build_mm_armature(name: str, is_rabbit: bool = False) -> bpy.types.Object:
    """Create the canonical `mm_humanoid_rig` Armature facing -Y with feet soles at Z=0."""
    bpy.ops.object.armature_add(enter_editmode=True, location=(0.0, 0.0, 0.0))
    arm = bpy.context.active_object
    arm.name = name
    arm.show_in_front = True
    eb = arm.data.edit_bones
    eb.remove(eb[0])

    def add_bone(bname: str, head: tuple[float, float, float], tail: tuple[float, float, float], parent_name: str | None = None, connected: bool = False):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent_name:
            b.parent = eb[parent_name]
            b.use_connect = connected
        return b

    # Core spine (feet at Z=0, knee Z=0.40, hips Z=0.80, waist Z=1.08, chest Z=1.42, head Z=1.48..1.98)
    add_bone("root", (0.0, 0.0, 0.0), (0.0, -0.30, 0.0))
    add_bone("hips", (0.0, 0.0, 0.80), (0.0, 0.0, 0.96), "root")
    add_bone("spine_lower", (0.0, 0.0, 0.96), (0.0, 0.0, 1.18), "hips", connected=True)
    add_bone("spine_upper", (0.0, 0.0, 1.18), (0.0, 0.0, 1.44), "spine_lower", connected=True)
    add_bone("neck", (0.0, 0.0, 1.44), (0.0, 0.0, 1.52), "spine_upper", connected=True)
    add_bone("head", (0.0, 0.0, 1.52), (0.0, 0.0, 1.98), "neck", connected=True)

    # Arms (T-pose along +/-X for clean 1:1 Rokoko/motion mapping)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        add_bone(f"shoulder.{side}", (sx * 0.22, 0.0, 1.38), (sx * 0.42, 0.0, 1.38), "spine_upper")
        add_bone(f"upper_arm.{side}", (sx * 0.42, 0.0, 1.38), (sx * 0.72, 0.0, 1.38), f"shoulder.{side}", connected=True)
        add_bone(f"lower_arm.{side}", (sx * 0.72, 0.0, 1.38), (sx * 1.00, 0.0, 1.38), f"upper_arm.{side}", connected=True)
        add_bone(f"hand.{side}", (sx * 1.00, 0.0, 1.38), (sx * 1.16, 0.0, 1.38), f"lower_arm.{side}", connected=True)

    # Legs (hip X=+/-0.20, knee Z=0.43, ankle Z=0.10, foot sole Z=0.00)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        add_bone(f"thigh.{side}", (sx * 0.20, 0.0, 0.80), (sx * 0.20, 0.0, 0.43), "hips")
        add_bone(f"shin.{side}", (sx * 0.20, 0.0, 0.43), (sx * 0.20, 0.0, 0.10), f"thigh.{side}", connected=True)
        add_bone(f"foot.{side}", (sx * 0.20, 0.0, 0.10), (sx * 0.20, -0.18, 0.03), f"shin.{side}", connected=True)
        add_bone(f"toe.{side}", (sx * 0.20, -0.18, 0.03), (sx * 0.20, -0.28, 0.03), f"foot.{side}", connected=True)

    if is_rabbit:
        # Articulated 3-segment ear chains + tail
        for side, sx in (("L", 1.0), ("R", -1.0)):
            add_bone(f"ear.{side}.01", (sx * 0.16, 0.02, 1.98), (sx * 0.19, 0.03, 2.20), "head")
            add_bone(f"ear.{side}.02", (sx * 0.19, 0.03, 2.20), (sx * 0.21, 0.04, 2.42), f"ear.{side}.01", connected=True)
            add_bone(f"ear.{side}.03", (sx * 0.21, 0.04, 2.42), (sx * 0.22, 0.05, 2.62), f"ear.{side}.02", connected=True)
        add_bone("tail.01", (0.0, 0.22, 0.84), (0.0, 0.42, 0.90), "hips")

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm


def build_huss_character(out_blend: Path) -> bpy.types.Object:
    """Build the HUSS Roblox R15 dancer (cyan hoodie, grey pants, white sneakers, 4x4 face)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = build_mm_armature("Huss_Rig", is_rabbit=False)

    skin = make_material("Huss_Skin", (0.93, 0.75, 0.58), roughness=0.48)
    hoodie = make_material("Huss_Hoodie_Cyan", (0.09, 0.72, 0.83), roughness=0.52)
    hoodie_trim = make_material("Huss_Hoodie_Trim", (0.06, 0.56, 0.68), roughness=0.55)
    hair = make_material("Huss_Hair_Blonde", (0.85, 0.67, 0.28), roughness=0.55)
    pants = make_material("Huss_Pants_Grey", (0.64, 0.67, 0.71), roughness=0.58)
    shoe = make_material("Huss_Shoe_White", (0.95, 0.96, 0.98), roughness=0.32)
    sole = make_material("Huss_Sole_Dark", (0.20, 0.22, 0.25), roughness=0.65)

    face_img = generate_face_sheet_image("Huss_FaceSheet", "human", CHARS_DIR / "huss" / "huss_faces.png")
    face_mat = make_face_material("Huss_FaceMat", face_img, (0.93, 0.75, 0.58))

    parts: list[tuple[bpy.types.Object, str]] = [
        # Torso & Hips
        (_create_box("Huss_Pelvis", (0.66, 0.38, 0.24), (0.0, 0.0, 0.88), hoodie), "hips"),
        (_create_box("Huss_Waist", (0.68, 0.40, 0.26), (0.0, 0.0, 1.07), hoodie), "spine_lower"),
        (_create_box("Huss_Chest", (0.72, 0.42, 0.30), (0.0, 0.0, 1.31), hoodie), "spine_upper"),
        (_create_box("Huss_Pocket", (0.40, 0.05, 0.18), (0.0, -0.22, 1.02), hoodie_trim, 0.015), "spine_lower"),
        (_create_box("Huss_DrawL", (0.03, 0.03, 0.18), (0.09, -0.22, 1.35), hoodie_trim, 0.006), "spine_upper"),
        (_create_box("Huss_DrawR", (0.03, 0.03, 0.18), (-0.09, -0.22, 1.35), hoodie_trim, 0.006), "spine_upper"),
        # Head & Hood
        (_create_box("Huss_Head", (0.50, 0.48, 0.48), (0.0, 0.0, 1.74), skin, 0.06), "head"),
        (_create_face_plane("Huss_FacePlane", 0.42, 0.42, (0.0, -0.245, 1.74), face_mat), "head"),
        (_create_box("Huss_HairFront", (0.44, 0.14, 0.14), (0.0, -0.18, 1.92), hair, 0.025), "head"),
        (_create_box("Huss_HoodTop", (0.62, 0.56, 0.12), (0.0, 0.04, 2.00), hoodie, 0.04), "head"),
        (_create_box("Huss_HoodBack", (0.62, 0.14, 0.54), (0.0, 0.27, 1.74), hoodie, 0.04), "head"),
        (_create_box("Huss_HoodL", (0.10, 0.46, 0.52), (0.28, 0.04, 1.74), hoodie, 0.03), "head"),
        (_create_box("Huss_HoodR", (0.10, 0.46, 0.52), (-0.28, 0.04, 1.74), hoodie, 0.03), "head"),
    ]

    for side, sx in (("L", 1.0), ("R", -1.0)):
        parts.extend([
            (_create_box(f"Huss_Shoulder_{side}", (0.22, 0.30, 0.30), (sx * 0.43, 0.0, 1.36), hoodie, 0.03), f"shoulder.{side}"),
            (_create_box(f"Huss_UpperArm_{side}", (0.30, 0.28, 0.28), (sx * 0.58, 0.0, 1.38), hoodie, 0.03), f"upper_arm.{side}"),
            (_create_box(f"Huss_LowerArm_{side}", (0.28, 0.26, 0.26), (sx * 0.86, 0.0, 1.38), hoodie, 0.028), f"lower_arm.{side}"),
            (_create_box(f"Huss_Cuff_{side}", (0.07, 0.27, 0.27), (sx * 0.99, 0.0, 1.38), hoodie_trim, 0.012), f"lower_arm.{side}"),
            (_create_box(f"Huss_Hand_{side}", (0.18, 0.20, 0.20), (sx * 1.10, 0.0, 1.38), skin, 0.035), f"hand.{side}"),
            (_create_box(f"Huss_Thigh_{side}", (0.32, 0.34, 0.36), (sx * 0.20, 0.0, 0.61), pants, 0.03), f"thigh.{side}"),
            (_create_box(f"Huss_Shin_{side}", (0.31, 0.33, 0.32), (sx * 0.20, 0.0, 0.27), pants, 0.03), f"shin.{side}"),
            (_create_box(f"Huss_Shoe_{side}", (0.30, 0.42, 0.11), (sx * 0.20, -0.05, 0.065), shoe, 0.025), f"foot.{side}"),
            (_create_box(f"Huss_Sole_{side}", (0.31, 0.43, 0.025), (sx * 0.20, -0.05, 0.0125), sole, 0.005), f"foot.{side}"),
        ])

    for obj, bone_name in parts:
        _attach_to_bone(obj, arm, bone_name)

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    return arm


def build_patrick_character(out_blend: Path) -> bpy.types.Object:
    """Build the Patrick / Petryk stylized Roblox-compatible rabbit R15 dancer."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = build_mm_armature("Patrick_Rig", is_rabbit=True)

    fur = make_material("Patrick_Fur", (0.76, 0.74, 0.72), roughness=0.62)
    belly = make_material("Patrick_Belly", (0.94, 0.93, 0.90), roughness=0.65)
    ear_pink = make_material("Patrick_EarPink", (0.94, 0.62, 0.68), roughness=0.55)
    jacket = make_material("Patrick_Jacket", (0.14, 0.16, 0.24), roughness=0.48)
    accent = make_material("Patrick_Bandana_Red", (0.86, 0.22, 0.20), roughness=0.45)
    pants = make_material("Patrick_Pants", (0.20, 0.22, 0.26), roughness=0.55)
    shoe = make_material("Patrick_Shoe_White", (0.95, 0.96, 0.98), roughness=0.32)

    face_img = generate_face_sheet_image("Patrick_FaceSheet", "rabbit", CHARS_DIR / "patrick" / "patrick_faces.png")
    face_mat = make_face_material("Patrick_FaceMat", face_img, (0.76, 0.74, 0.72))

    parts: list[tuple[bpy.types.Object, str]] = [
        # Torso & Streetwear Vest + Cream Belly
        (_create_box("Pat_Pelvis", (0.62, 0.36, 0.23), (0.0, 0.0, 0.88), pants), "hips"),
        (_create_box("Pat_Waist", (0.64, 0.38, 0.25), (0.0, 0.0, 1.07), jacket), "spine_lower"),
        (_create_box("Pat_Chest", (0.68, 0.40, 0.29), (0.0, 0.0, 1.31), jacket), "spine_upper"),
        (_create_box("Pat_Belly", (0.36, 0.05, 0.44), (0.0, -0.19, 1.18), belly, 0.02), "spine_lower"),
        (_create_box("Pat_NeckBandana", (0.44, 0.40, 0.10), (0.0, -0.02, 1.46), accent, 0.02), "neck"),
        # Rabbit Head & Snout
        (_create_box("Pat_Head", (0.56, 0.50, 0.46), (0.0, 0.0, 1.74), fur, 0.08), "head"),
        (_create_box("Pat_Cheeks", (0.60, 0.28, 0.18), (0.0, -0.06, 1.64), fur, 0.06), "head"),
        (_create_box("Pat_Muzzle", (0.24, 0.06, 0.10), (0.0, -0.25, 1.60), belly, 0.025), "head"),
        (_create_box("Pat_Nose", (0.08, 0.05, 0.05), (0.0, -0.285, 1.66), ear_pink, 0.02), "head"),
        (_create_face_plane("Pat_FacePlane", 0.44, 0.40, (0.0, -0.256, 1.75), face_mat), "head"),
        # Fluffy Tail
        (_create_box("Pat_Tail", (0.22, 0.22, 0.22), (0.0, 0.28, 0.86), belly, 0.08), "tail.01"),
    ]

    # Articulated 3-segment Ears
    for side, sx in (("L", 1.0), ("R", -1.0)):
        parts.extend([
            (_create_box(f"Pat_Ear1_{side}", (0.14, 0.09, 0.22), (sx * 0.175, 0.025, 2.09), fur, 0.03), f"ear.{side}.01"),
            (_create_box(f"Pat_Ear1In_{side}", (0.08, 0.03, 0.18), (sx * 0.175, -0.015, 2.09), ear_pink, 0.01), f"ear.{side}.01"),
            (_create_box(f"Pat_Ear2_{side}", (0.13, 0.08, 0.22), (sx * 0.20, 0.035, 2.31), fur, 0.03), f"ear.{side}.02"),
            (_create_box(f"Pat_Ear2In_{side}", (0.07, 0.03, 0.18), (sx * 0.20, -0.005, 2.31), ear_pink, 0.01), f"ear.{side}.02"),
            (_create_box(f"Pat_Ear3_{side}", (0.10, 0.07, 0.20), (sx * 0.215, 0.045, 2.52), fur, 0.035), f"ear.{side}.03"),
        ])

    # Arms & Legs
    for side, sx in (("L", 1.0), ("R", -1.0)):
        parts.extend([
            (_create_box(f"Pat_Shoulder_{side}", (0.20, 0.26, 0.26), (sx * 0.40, 0.0, 1.36), jacket, 0.03), f"shoulder.{side}"),
            (_create_box(f"Pat_UpperArm_{side}", (0.28, 0.22, 0.22), (sx * 0.56, 0.0, 1.38), fur, 0.03), f"upper_arm.{side}"),
            (_create_box(f"Pat_LowerArm_{side}", (0.26, 0.20, 0.20), (sx * 0.85, 0.0, 1.38), fur, 0.03), f"lower_arm.{side}"),
            (_create_box(f"Pat_Paw_{side}", (0.18, 0.20, 0.19), (sx * 1.09, 0.0, 1.38), belly, 0.045), f"hand.{side}"),
            (_create_box(f"Pat_Thigh_{side}", (0.29, 0.31, 0.36), (sx * 0.20, 0.0, 0.61), pants, 0.03), f"thigh.{side}"),
            (_create_box(f"Pat_Shin_{side}", (0.27, 0.29, 0.32), (sx * 0.20, 0.0, 0.27), fur, 0.03), f"shin.{side}"),
            (_create_box(f"Pat_Shoe_{side}", (0.28, 0.40, 0.11), (sx * 0.20, -0.05, 0.055), shoe, 0.03), f"foot.{side}"),
        ])

    for obj, bone_name in parts:
        _attach_to_bone(obj, arm, bone_name)

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    return arm


def render_character_qc(huss_blend: Path, patrick_blend: Path, out_png: Path) -> None:
    """Render both characters side by side in 16:9 to verify silhouette, colors, and Z=0 contact."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    avail = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in avail else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"

    # World
    world = bpy.data.worlds.new("QC_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = _srgb_to_linear((0.06, 0.08, 0.12))
        bg.inputs["Strength"].default_value = 0.8

    # Floor grid
    floor_mat = make_material("QC_Floor", (0.14, 0.16, 0.20), roughness=0.35)
    _create_box("QC_Floor", (10.0, 8.0, 0.1), (0.0, 0.0, -0.05), floor_mat, bevel=0.0)

    # Append both armatures + children
    for blend_path, offset_x in ((huss_blend, -1.35), (patrick_blend, 1.35)):
        with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
            data_to.objects = list(data_from.objects)
        for obj in data_to.objects:
            scene.collection.objects.link(obj)
            if obj.type == "ARMATURE":
                obj.location.x = offset_x
                # Relax arms down slightly for readable portrait QC
                for side, s in (("L", -1.0), ("R", 1.0)):
                    if f"upper_arm.{side}" in obj.pose.bones:
                        obj.pose.bones[f"upper_arm.{side}"].rotation_euler = (0.0, s * math.radians(65), 0.0)

    # Lights
    bpy.ops.object.light_add(type="AREA", location=(2.5, -4.5, 4.0))
    key = bpy.context.active_object
    key.data.energy = 600
    key.data.size = 3.0
    key.rotation_euler = (math.radians(55), 0.0, math.radians(28))

    bpy.ops.object.light_add(type="AREA", location=(-3.0, 2.5, 3.2))
    rim = bpy.context.active_object
    rim.data.energy = 450
    rim.data.color = (0.4, 0.85, 1.0)
    rim.data.size = 2.5
    rim.rotation_euler = (math.radians(-55), 0.0, math.radians(145))

    # Camera
    bpy.ops.object.camera_add(location=(0.0, -5.6, 1.45), rotation=(math.radians(86), 0.0, 0.0))
    cam = bpy.context.active_object
    cam.data.lens = 40
    scene.camera = cam

    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render-qc", action="store_true")
    args = p.parse_args(argv)

    huss_blend = CHARS_DIR / "huss" / "huss_rig.blend"
    patrick_blend = CHARS_DIR / "patrick" / "patrick_rig.blend"
    build_huss_character(huss_blend)
    build_patrick_character(patrick_blend)
    print(f"BUILT_RIGS: {huss_blend}, {patrick_blend}")
    if args.render_qc:
        qc_png = CHARS_DIR / "characters_qc.png"
        render_character_qc(huss_blend, patrick_blend, qc_png)
        print(f"RENDERED_QC: {qc_png}")


if __name__ == "__main__":
    main()
